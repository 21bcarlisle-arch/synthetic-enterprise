"""Phase QD -- shared payment-outcome and arrears-escalation engine.

Single source of truth for "does this invoice get paid, and if not, does the
arrears case eventually resolve or get written off" -- consumed by both:

  - `tools.generate_billing_ledger` (per-customer invoice/payment ledger), and
  - `simulation.run_phase4c_on_phase2b` (emergent bad debt fed into the board
    P&L's `bad_debt_gbp` / `net_margin_gbp`, replacing the flat
    `saas.cost_to_serve.get_bad_debt_rate()` formula that previously stood in
    for simulated payment behaviour).

Before this phase these were two independently-calibrated RNG-driven models
that happened to use similar probabilities. Moving the primitives here made
them one model; what makes the ledger and the P&L bad-debt figure the same
source of truth is that every consumer resolves a given bill's outcome to the
same value.

RNG SUBSTREAM ISOLATION (C-S2, W2_16, 2026-08-08). That agreement used to rest
on every consumer advancing ONE shared `random.Random(seed)` over the same
`bills` in the same sorted order -- so a bill's outcome depended on how many
draws every alphabetically-earlier bill happened to consume. Two things were
wrong with it:

  - It was FRAGILE: improving any one segment's model silently rewrote every
    later customer's history (the W2_sme_segment_case_normalisation fix moved
    resi C7's longest undischarged credit from 1224 days to 32 -- C5/C6 sort
    before C7 and changed their draw count). A baseline that moves whenever an
    unrelated segment improves is one no control can rest on.
  - It was already BROKEN: lockstep is an obligation every consumer had to
    hand-maintain, and `tools.generate_billing_ledger` does not -- it skips
    `payment_outcome` entirely for credit invoices (`amount <= 0`). The real
    run has 24 such bills, the first at sorted index 138 of 1557, so the
    ledger and the P&L drew from streams offset from each other across the
    remaining 91% of bills, and disagreed on the failed/dispute decision for
    42 of them. "Provably the same source of truth" was false.

So a bill's outcome is now drawn from its OWN named, sha256-seeded substream,
keyed by `(customer_id, period_end, commodity)` -- `bill_substream()`. The
outcome is a
pure function of (seed, customer_id, period_end): independent of iteration
order, of how many bills precede it, and of how many draws any other bill or
subsystem consumes. Every consumer therefore agrees BY CONSTRUCTION rather
than by discipline, and a consumer that legitimately skips bills (the ledger's
credit invoices) or filters them (its held-bill validation gate) can no longer
desynchronise anything. Agreeing on each bill's draw is not agreeing on WHICH bills: until
2026-09-28 the engine still resolved held bills and credits the ledger never collects, and wrote
off 6 held bills and two negative credits (£19,135 vs the ledger's £17,359). It now skips both.

Payment method / outcome probabilities:
  I&C / SME (BACS/CHAPS) -- 92% on-time, 7.3% late, 0.7% formal dispute.
  Residential (direct debit) -- driven by income_stress_trajectory:
    LOW -> 92% on-time, 3% DD failure; MODERATE -> 50% / 12%; HIGH -> 10% / 35%.

Arrears escalation (opened the day payment fails):
  Residential:  DD_FAILED -> FIRST_NOTICE(+7d) -> SECOND_NOTICE(+21d)
                -> BALANCE_OPEN | WRITTEN_OFF (the balance-at-close date)
  I&C dispute:  INVOICE_DISPUTED -> DISPUTE_NOTICE(+14d)
                -> BALANCE_OPEN | WRITTEN_OFF (the balance-at-close date)

WHAT IS WRITTEN OFF, AND WHEN (2026-09-27, the balance-at-close rule,
`docs/staging/SEAT_DESIGN_THE_WRITE_OFF_RULE_RE_KEYED_TO_THE_BALANCE_AT_CLOSE_2026-09-27.md`).
A failed or disputed bill is not a terminal case. It adds to the account's
running unpaid balance (`balance_write_offs`). At close -- a churned account's
final bill -- whatever is still unpaid is written off on the company's own write-off date, a
year after that bill (`WRITE_OFF_DATE_CONVENTION`). A live balance with no payment for
six years is statute-barred (leg 4a). The P&L charges the close leg in the
account's exit year whatever that date (`_row_for`): an expected loss at close,
not the write-off (debt_and_collections.md s.7.4). A stayer's aged arrears cost money
through PROVISION (leg 4b), off by default because its bucket turns on C1
(`BAD_DEBT_BASIS`). The rule this replaced wrote off
every failed bill of an eventual leaver at due+90 while it was still on supply.

Phase [debt-branch, docs/design/PROCESS_MODEL.md Section 4] -- debt as a
process past write-off. Every WRITTEN_OFF case is further classified by a
hidden (SIM-side only) behavioural archetype derived from the customer's
income_stress_trajectory shape, then followed through a DCA placement /
recovery-or-sale terminal stage:
  WRITTEN_OFF -> PLACED_WITH_DCA(+30d) -> RECOVERED(+180d)
                                        -> SOLD(+90d)  [when the SUPPLIER chooses to sell]
`debt_archetype()` is never exposed to company/ code -- only its exhaust (the
stage notes' GBP figures) is company-observable, same epistemic split as the
rest of this engine. Since 2026-11-19 (KNIFE3) it decides nothing past the write-off: whether a
debt is sold or worked is the supplier's `sells_written_off_debt`, asked through its door with the
price on offer. It used to be `archetype == "AVOIDANT"`, a label no supplier can see
(debt_and_collections.md s.7.7). The recovery share and the sale price are READ from
docs/market_research/assumption_toggles.yaml (`post_write_off_recovery_share`,
`debt_sale_price_share`). Until 2026-10-08 they were typed here as 25.5p / 17.0p / 12.0p
per GBP, above every published signal for the sale and at the top of it for the DCA
(docs/staging/SEAT_FINDING_THE_FOUR_PRACTITIONER_POINTS_CONTRADICT_FOUR_LEVERS_2026-10-08.md).
"""
from __future__ import annotations

import os
import random
from datetime import date, timedelta
from pathlib import Path

import yaml

from company.interfaces.collections_communication import (
    bill_falls_due,
    bill_issued_for,
    closed_account_write_off_date,
    closing_write_off_by_bill,
    dca_placement_date,
    ledger_notice_wording,
    ledger_notices,
    ledger_write_off_fallback,
    sells_written_off_debt,
    statute_barred_write_off_date,
)
from simulation.bacs_processing_day import collected_on
from simulation.meter_reads import assumption_toggle
from simulation.rng_substream import substream
from simulation.segment_vocabulary import (
    INDUSTRIAL_AND_COMMERCIAL,
    SME,
    normalise_segment,
)
from simulation.sme_payment_behaviour import sme_payment_outcome

# Phase 3 (CORE_FIDELITY_PHASES.md item 3, unhappy-path audit finding #2):
# "issue_date = period_end -- the bill is issued the same calendar day the
# billing period ends, with no generation or postal delay and zero chance
# of a late bill." Real supplier billing runs process a batch some days
# after period-end before a bill is issued (paperless/portal delivery is
# then near-instant, so the delay is dominated by the internal generation
# run, not post). Provisional distribution pending a dedicated discovery-
# agent anchor (no DESNZ/Ofgem billing-cycle-latency benchmark registered
# yet in docs/market_research/ASSUMPTIONS.md) -- a small mean with an
# occasional longer tail (batch-run slippage / a postal fallback for the
# minority of customers not on paperless billing).
BILL_GENERATION_DELAY_MEAN_DAYS = 3.0


def bill_generation_delay_days(customer_id: str, period_end: str) -> int:
    delay_rng = random.Random(f"billgen_{customer_id}_{period_end}")
    return max(0, round(delay_rng.expovariate(1.0 / BILL_GENERATION_DELAY_MEAN_DAYS)))


#: How many earlier monthly periods a bill's issue day is held behind. A month's run would have to
#: slip more than ~28 days per period skipped to bind, and P(delay > 84) at mean 3 is ~e^-28.
_ISSUE_ORDER_LOOKBACK_PERIODS = 3


def _own_issue_date(customer_id: str, period_end: date) -> date:
    return period_end + timedelta(days=bill_generation_delay_days(customer_id, period_end.isoformat()))


def bill_issue_date(customer_id: str, period_end: str) -> date:
    """The day this leg's bill for the period ending `period_end` is issued: after the period's
    generation run. The ledger prints it, billing caps a catch-up at it (SLC 21BA.1), and GSoP reg 6D's
    refund clock starts on it for a final bill (home_moves.md s.8.8 choice 2, corrected 2026-11-12).

    A LEG'S BILLS ARE ISSUED IN PERIOD ORDER, so no bill comes out before the leg's bill for an
    earlier period (home_moves.md s.8.8h choice 32). Each delay is drawn on its own, so a 1-day stub
    final bill could beat the regular bill before it out of the door: SYN-2016-099's final bill for 1
    Mar 2017 was issued 2 Mar and its February bill 5 Mar. The world then netted the final bill against
    a level surplus February had not yet been billed against, while the page and desk billed both.
    Periods are calendar months, so the earlier periods end at the preceding month-ends."""
    pe = date.fromisoformat(period_end[:10])
    issued = _own_issue_date(customer_id, pe)
    month_end = pe.replace(day=1) - timedelta(days=1)
    for _ in range(_ISSUE_ORDER_LOOKBACK_PERIODS):
        issued = max(issued, _own_issue_date(customer_id, month_end))
        month_end = month_end.replace(day=1) - timedelta(days=1)
    return issued


def bill_due_date(customer_id: str, period_end: str) -> date:
    """The day this leg's bill for the period ending `period_end` falls due: issued after the
    period's generation run, payable on the supplier's own terms (`bill_falls_due`, through its
    door; the world kept its own 14 days until KNIFE3, 2026-11-19). The one home for it. The billing
    ledger, this engine and the run's posting to the company's own ledger (which the collections
    desk walks) each kept their own: the run's said the 28th of the month being billed, before the
    period had even ended, so on the 2eeb3f0b3 book 1,987 of 7,151 journeys opened on a bill the
    billing ledger had not yet made due."""
    return bill_falls_due(bill_issue_date(customer_id, period_end))


def paid_on(due_date: date, days_late: int, method: str | None) -> date:
    """The day a bill's payment moves: `days_late` after it falls due, and for a direct debit the
    first Bacs processing day on or after that (`bacs_processing_day.collected_on`). A bill can fall
    due on a Sunday; a DD cannot be collected on one. The engine's walk and the page ledger both
    date a payment here. On the af31e73fa7 ledger 2,484 bill-sized DD collections were dated on a
    weekend or bank holiday (N22)."""
    on = due_date + timedelta(days=days_late)
    return collected_on(on) if method == "direct_debit" else on


#: This subsystem's own RNG namespace (C-S2). Baked into every derived seed so
#: a substream here can never collide with an identically-named substream in
#: another subsystem, even at the same base seed.
STREAM_NAMESPACE = "W2_16_payment_outcome"

#: Substream name for the per-bill payment-outcome draw. A future mechanism in
#: this module gets its outcome by ADDING a name here, never by threading an
#: extra draw through this one -- that is what keeps existing outputs stable.
_PAYMENT_OUTCOME_SUBSTREAM = "payment_outcome"


def _substream(base_seed: int, name: str) -> random.Random:
    """Return an ISOLATED ``random.Random`` for a named mechanism substream.

    Seed is a STABLE sha256 of ``W2_16_payment_outcome::<name>::<base_seed>``
    (never Python's per-process-salted ``hash()``), so the same (base_seed,
    name) yields the same stream in every process -- the hard C-S2 replay
    requirement. Each name seeds an independent generator; a draw here can
    never consume from, or shift, any other substream of this or any other
    subsystem.
    """
    return substream(STREAM_NAMESPACE, name, base_seed)


def bill_substream(base_seed: int, customer_id: str, period_end: str,
                   commodity: str) -> random.Random:
    """The payment-outcome substream for ONE bill, keyed by the bill's own
    identity rather than by its position in an iteration.

    PUBLIC by design: it is the contract every consumer of this engine's
    payment outcomes (`compute_emergent_bad_debt`, `compute_debt_recovery`,
    `tools.generate_billing_ledger`, `simulation.dd_collection_book`) uses to
    resolve a bill. Because the stream is a pure function of
    ``(base_seed, customer_id, period_end, commodity)``, those consumers agree
    on a bill without iterating it in the same order, without visiting the same
    set of bills, and without consuming the same number of draws -- the
    lockstep obligation the shared-stream design imposed on each of them is
    gone.

    `commodity` is REQUIRED, deliberately with no default. It is part of a
    bill's identity: today gas is modelled as its own account (`C1g` beside
    `C1`), so `(customer_id, period_end)` alone is unique across all 1557 real
    bills -- but the moment one account is billed for both fuels in the same
    period, a defaulted/omitted commodity would silently collapse those two
    bills onto ONE stream and tie their outcomes together. That is precisely
    the silent coupling this atom exists to remove, so an un-migrated caller
    fails loudly here instead (the same reasoning that made `method` required
    in `arrears_stages`).
    """
    return _substream(
        base_seed,
        f"{_PAYMENT_OUTCOME_SUBSTREAM}::{customer_id}::{period_end}::{commodity}",
    )


#: P(a domestic credit-meter payment fails on its FIRST presentation), per bill, by income-stress
#: tier. The LOW tier's LEVEL is sourced: register `dd_return_rate_first_presentation` (Octopus
#: Energy via GoCardless, by value, an ESTIMATE; gb_domestic_bill_payment_failure_and_arrears_
#: prevalence.md s.(e) item 1). It was 3%, unsourced, 1.7-5x above that bracket. It is GROSS of
#: re-presentation: the cure inside the 28 days is drawn on its own substream in
#: `payment_behaviour_source.later_settlement_date`.
#: NAMED SIMPLIFICATION, the RELATIVITIES: MODERATE = 4x LOW and HIGH = 11.7x LOW are the old
#: 12%/3% and 35%/3% ratios, kept because nothing published segments a return rate by income
#: (s.(b)); only the level moved. To do properly: a supplier's returns by arrears or vulnerability
#: flag (practitioner knowledge). Direction of error unknown.
#: Unchanged simplification: every domestic credit method (DD, standing order, card, standard
#: credit) fails at this one DD-derived tier, and only a DD is re-presented.
_DD_TIER_RATIO_TO_LOW = {"LOW": 1.0, "MODERATE": 0.12 / 0.03, "HIGH": 0.35 / 0.03}
DD_RETURN_RATE_FIRST_PRESENTATION = assumption_toggle("dd_return_rate_first_presentation")
_DD_FAILURE_PROB = {tier: DD_RETURN_RATE_FIRST_PRESENTATION * ratio
                    for tier, ratio in _DD_TIER_RATIO_TO_LOW.items()}
_ON_TIME_PROB = {"LOW": 0.92, "MODERATE": 0.50, "HIGH": 0.10}
_LATE_DAYS = {"LOW": (3, 14), "MODERATE": (14, 45), "HIGH": (30, 90)}

#: A DD IS COLLECTED ON ITS DATE OR RETURNED (2026-10-28). ON, a world correction made before any
#: supplier result was seen: a DD that is not returned is never late (`payment_outcome`). Off brings
#: back the book where a DD took the pay-on-receipt payer's 3-90 day delay.
A_DD_IS_NEVER_LATE = True

_CORP_BACS_ON_TIME_PROB = 0.92
_CORP_BACS_LATE_PROB = 0.073
_CORP_BACS_DISPUTE_PROB = 0.007
_CORP_LATE_DAYS = (14, 45)

#: The corporate payment rails. A segment reaching one of these is a business
#: customer, but WHICH business segment still decides the outcome model --
#: I&C and SME are not interchangeable (see `payment_outcome`).
_CORPORATE_METHODS = ("bacs", "chaps")

#: Segment identity is decided by `simulation.segment_vocabulary`, never by a
#: string literal compared here (W2_sme_segment_case_normalisation, completed
#: 2026-08-08). The tuple this replaces -- `_IC_SEGMENTS = ("ic", "I&C")` --
#: was case-SENSITIVE, so a real I&C bill spelled "IC" (the spelling
#: `saas/smart_meter_rollout` uses) matched nothing and was billed as a
#: household; the same defect routed every "SME" bill to the residential rail.
#: Both readers below (`payment_method`, `payment_outcome`) are migrated
#: together and route through the normaliser -- the previous attempt deleted
#: this definition while leaving the readers pointing at it, which killed every
#: run with `NameError: _IC_SEGMENTS` ~180s in. `tools/segment_case_guard.py`
#: fails the commit if a raw segment literal is reintroduced anywhere in
#: `simulation/`, which is what closes the CLASS rather than this instance.

# Phase [debt-branch] -- post-write-off DCA placement / recovery / sale. The stage gaps are
# illustrative and unbenchmarked (docs/market_research/ASSUMPTIONS.md "Customer & Portfolio").
# WRITTEN_OFF -> PLACED_WITH_DCA is the supplier's placement decision: `dca_placement_date`, through its
# door (KNIFE3, 2026-11-19). What the agency then does, and when, stays the world's.
DCA_OUTCOME_DAYS = 180           # PLACED_WITH_DCA -> RECOVERED (illustrative)
DEBT_SALE_DAYS = 90              # PLACED_WITH_DCA -> SOLD (illustrative)

ASSUMPTION_TOGGLES_PATH = (
    Path(__file__).resolve().parent.parent / "docs" / "market_research" / "assumption_toggles.yaml")


def _toggle_row(toggle_id: str) -> dict:
    for row in yaml.safe_load(ASSUMPTION_TOGGLES_PATH.read_text())["toggles"]:
        if row["id"] == toggle_id:
            return row
    raise KeyError(f"{toggle_id} is not in {ASSUMPTION_TOGGLES_PATH.name}")


def post_write_off_recovery_share(convention: str | None = None) -> tuple[float, str]:
    """GBP recovered per GBP written off, read from the register for WHEN the world writes off.

    The share depends on the write-off date. A late write-off (six to twelve months after the final
    bill) has already had its collection, and q3_post_write_off_recovery_share (~5p) is what is left
    after it. The world now writes off on the company's date, a year after the final bill, but its
    walk applies no payment in that year, so no collection has run in the world either. The
    comparator stays the complement of the final-bill >90-day coverage, the whole expected recovery
    of a closed balance, booked after the write-off. That figure is "expected recovery", so no
    commission is deducted from it. q3 is wired only once the world's chase year collects.
    """
    convention = convention or WRITE_OFF_DATE_CONVENTION
    # The company's write-off comes a year after the final bill, but the world's walk applies no
    # payment to a closed balance in that year (no household responds to a leaver's dunning yet). So
    # the whole of a closed balance's expected recovery is booked after the write-off: reading
    # q3 (~5p, what is left AFTER a year's chase) would assert the chase recovers nothing (K2).
    if convention in ("final_bill_due_date", "company_closed_account_write_off"):
        row = _toggle_row("prov_coverage_final_bill_over_90d")
        return (round(1.0 - float(row["default"]), 6),
                "1 - prov_coverage_final_bill_over_90d: " + row["basis_default"])
    raise ValueError(
        f"no register row for a write-off taken at {convention!r}: a late write-off reads "
        "q3_post_write_off_recovery_share, which is wired to no convention yet")


#: Energy UK's own cut for debt age (Fig. 5, debt_and_collections.md s.2.5): over or under 12 months
#: old. A definition, not a magnitude: the ratio between the cells is the register's.
AGED_AT_CLOSE_DAYS = 365


def post_write_off_aged_ratio() -> tuple[float, str]:
    """Recovery on a bill more than a year overdue at close, as a fraction of a younger one's.

    Every published source has older debt recovering less; none splits written-off closed balances,
    so this is a stated belief read from the register's range (debt_and_collections.md s.7.7)."""
    row = _toggle_row("post_write_off_recovery_aged_over_young")
    return float(row["default"]), row["basis_default"]


def age_at_close_days(write_off: dict) -> int:
    """How long the written-off bill had been overdue when its account closed: the supplier's own
    ledger (the bill's due date, the final bill's issue date). Only the close leg has a close; a statute-barred
    write-off is on a live account and has no post-write-off recovery, so it reads 0."""
    final_bill_on = write_off.get("final_bill_on")
    if final_bill_on is None:
        return 0
    due = write_off["due_date"]
    due = date.fromisoformat(due) if isinstance(due, str) else due
    return max((final_bill_on - due).days, 0)


def debt_sale_price_share() -> tuple[float | None, str]:
    """Sale proceeds per GBP of face value, or None with the register's reason when it has none."""
    row = _toggle_row("q3_debt_sale_price_share_of_face")
    if row["default"] is None:
        return None, row["default_reason"].strip()
    return float(row["default"]), row["basis_default"]


def debt_sale_price_range() -> tuple[float | None, float | None]:
    """The published low and high sale price per GBP of face value (all-sector purchase prices;
    the register row says why no energy figure exists), for reporting what a sale rule would do."""
    row = _toggle_row("q3_debt_sale_price_share_of_face")
    return row.get("low"), row.get("high")


def stress_for_year(behavioral: dict, year: int) -> str:
    trajectory = behavioral.get("income_stress_trajectory") or []
    for entry in trajectory:
        if entry.get("year") == year:
            return (entry.get("stress") or "LOW").upper()
    return "LOW"


def _trajectory_stress_in_year(trajectory: list[dict], year: int) -> str:
    """Same lookup style as stress_for_year(), but over a raw trajectory list
    (debt_archetype() is called both from generate_billing_ledger.py, which
    already has the raw trajectory in hand, and from compute_debt_recovery(),
    which looks it up from the behavioral dict itself)."""
    for entry in trajectory or []:
        if entry.get("year") == year:
            return (entry.get("stress") or "LOW").upper()
    return "LOW"


def debt_archetype(trajectory: list[dict], year: int) -> str:
    """Classify a customer's behavioural response to arrears, from their
    income_stress_trajectory shape alone (SIM-side hidden state -- the
    company never sees this label, only its exhaust via the stage notes).

    OVERWHELMED: stress this year is MODERATE/HIGH but was LOW the prior
    year -- recent-onset stress, "overwhelmed not delinquent" (the pitch's
    Stockport case). More likely to engage with a DCA payment plan.
    AVOIDANT: stress has been HIGH for 2+ consecutive years up to and
    including this year -- persistent stress, contact avoidance sets in.
    More likely to have the debt sold rather than worked by a DCA.
    NEUTRAL: neither pattern -- default/blended treatment.
    """
    cur = _trajectory_stress_in_year(trajectory, year)
    prev = _trajectory_stress_in_year(trajectory, year - 1)

    if cur in ("MODERATE", "HIGH") and prev == "LOW":
        return "OVERWHELMED"

    # Persistent-HIGH run ending at `year`, looking back as far as year - 2
    # (three data points) to measure "2+ consecutive years" robustly.
    run_length = 0
    for offset in range(3):
        if _trajectory_stress_in_year(trajectory, year - offset) == "HIGH":
            run_length += 1
        else:
            break
    if run_length >= 2:
        return "AVOIDANT"

    return "NEUTRAL"


def dca_recovered_amount(arrears_gbp: float, age_at_close_days: int) -> float:
    """What the world recovers on `arrears_gbp` after its write-off.

    The register share, times `post_write_off_aged_ratio` when the bill was more than a year
    overdue at close. Nothing about who owes it is read: no published figure separates recovery by
    how the debtor responds, and balance has no significant effect (FTC 2013, Table 7).
    """
    share = post_write_off_recovery_share()[0]
    if age_at_close_days > AGED_AT_CLOSE_DAYS:
        share *= post_write_off_aged_ratio()[0]
    return round(arrears_gbp * share, 2)


def debt_sale_proceeds(arrears_gbp: float) -> float | None:
    """Proceeds from selling `arrears_gbp` of debt, or None while the register has no sale price."""
    price, _reason = debt_sale_price_share()
    return None if price is None else round(arrears_gbp * price, 2)


def _supplier_sells() -> bool:
    """Whether the supplier sells at the price the register says a purchaser offers. Its choice, not
    the world's: asked through the door, with no household attribute in the question."""
    return sells_written_off_debt(debt_sale_price_share()[0])


def post_write_off_recovery_gbp(arrears_gbp: float, *, age_at_close_days: int) -> float:
    """The terminal stage's proceeds: the sale price if the supplier sells, else what the agency
    recovers. Other SIM debt mechanisms (W2_12 change-of-tenancy exit debt,
    `simulation/final_bill_outcome.py`) fold this rather than choosing their own rates."""
    if _supplier_sells():
        return debt_sale_proceeds(arrears_gbp)
    return dca_recovered_amount(arrears_gbp, age_at_close_days)


def on_time_probability(stress: str) -> float:
    """Population on-time payment probability at an income-stress level."""
    return _ON_TIME_PROB.get((stress or "LOW").upper(), _ON_TIME_PROB["LOW"])


def dd_failure_probability(stress: str) -> float:
    """Population direct-debit failure probability at an income-stress level."""
    return _DD_FAILURE_PROB.get((stress or "LOW").upper(), _DD_FAILURE_PROB["LOW"])


def late_days_band(stress: str) -> tuple[int, int]:
    """(min, max) days late for a late-but-paid bill at an income-stress level."""
    return _LATE_DAYS.get((stress or "LOW").upper(), _LATE_DAYS["LOW"])


def _post_writeoff_stages(arrears_gbp: float, write_off_date: date, *,
                          age_at_close_days: int) -> list[dict]:
    """Stages appended AFTER WRITTEN_OFF -- never changes the WRITTEN_OFF
    stage itself (date/position), only extends the cascade past it."""
    dca_date = dca_placement_date(write_off_date)
    stages = [{"stage": "PLACED_WITH_DCA", "date": dca_date.isoformat(),
               "note": "Debt placed with third-party debt collection agency"}]
    price, _reason = debt_sale_price_share()
    if _supplier_sells():
        sold_date = dca_date + timedelta(days=DEBT_SALE_DAYS)
        proceeds = post_write_off_recovery_gbp(arrears_gbp, age_at_close_days=age_at_close_days)
        stages.append({
            "stage": "SOLD", "date": sold_date.isoformat(), "amount_gbp": proceeds,
            "note": "Debt sold to purchaser -- GBP%.2f proceeds at %.1f%% of face value"
                    % (proceeds, price * 100),
        })
    else:
        recovered_date = dca_date + timedelta(days=DCA_OUTCOME_DAYS)
        net = post_write_off_recovery_gbp(arrears_gbp, age_at_close_days=age_at_close_days)
        share = net / arrears_gbp if arrears_gbp else 0.0
        stages.append({
            "stage": "RECOVERED", "date": recovered_date.isoformat(), "amount_gbp": net,
            "note": "DCA recovered GBP%.2f (%.1f%% of the balance written off)"
                    % (net, share * 100),
        })
    return stages


def payment_method(segment: str, amount_gbp: float, customer_id: str | None = None,
                    fuel: str = "electricity") -> str:
    """`customer_id`/`fuel` are optional and keyword-only in practice --
    default None preserves the original flat "every resi customer is on
    direct debit" behaviour exactly. When a customer_id is supplied for a
    resi customer, the real DD/non-DD population mix from
    `simulation.household_segments.payment_channel_for_customer()` is used
    instead (2026-07-09, closes the named gap in
    docs/market_research/ASSUMPTIONS.md's "Household Segment & Psychology"
    section: payment_method() was segment-aware but not archetype-aware
    within resi)."""
    canonical = normalise_segment(segment)
    if canonical == INDUSTRIAL_AND_COMMERCIAL:
        return "chaps" if amount_gbp >= 10000 else "bacs"
    if canonical == SME:
        return "bacs"
    if customer_id is not None:
        from simulation.household_segments import payment_channel_for_customer
        return payment_channel_for_customer(customer_id, fuel).value
    return "direct_debit"


#: The channel a household pays on once the supplier has stopped its Direct Debit. It is sent a bill
#: and pays on receipt (British Gas: "we'll have to cancel your Direct Debit and send you a bill
#: instead"), which is standard credit.
PAY_ON_RECEIPT_METHOD = "standard_credit"


def paying_method(segment: str, amount_gbp: float, customer_id: str | None, fuel: str,
                  period_end: str, dd_spells: dict[str, list[tuple[str, str | None]]]) -> str:
    """How this bill is paid: `payment_method`, unless the bill falls in a spell off DD.

    `dd_spells` is `dd_collection_book.supplier_dd_spells`: a bill after the last one presented by
    DD before a stop, and up to the last one before a re-mandate, is payable on receipt. Use it for
    the PAYING channel only. A household trait that the channel conditions (fuel poverty) stays on
    `payment_method`, because the household's circumstances do not change when its mandate does.
    """
    method = payment_method(segment, amount_gbp, customer_id, fuel)
    spells = dd_spells.get(customer_id, ()) if customer_id is not None else ()
    if method == "direct_debit" and any(off < period_end and (on is None or period_end <= on)
                                        for off, on in spells):
        return PAY_ON_RECEIPT_METHOD
    return method


def re_signed_before(dd_spells: dict[str, list[tuple[str, str | None]]], customer_id: str,
                     period_end: str) -> bool:
    """Has the household signed a new mandate since its DD ended, before this bill? Then a
    cancellation it made at its bank earlier (DD4b) is spent, as it is on the rails."""
    return any(on is not None and on < period_end for _off, on in dd_spells.get(customer_id, ()))


def _fuel_poor_for_bill(method: str, customer_id: str | None) -> bool:
    """Resolve the fuel-poverty flag for a resi bill's payment_outcome() call
    -- resi-only concept (bacs/chaps corp methods never apply), and only
    meaningful once a customer_id is known (mirrors payment_method()'s own
    optional-customer_id convention)."""
    if customer_id is None or method not in ("direct_debit", "standard_credit"):
        return False
    from simulation.household_segments import PaymentChannel, fuel_poverty_for_customer
    channel = PaymentChannel.DIRECT_DEBIT if method == "direct_debit" else PaymentChannel.STANDARD_CREDIT
    return fuel_poverty_for_customer(customer_id, channel)


def _tone_for_bill(method: str, customer_id: str | None, period_end: str) -> str | None:
    """Resolve the debt-collection letter tone for a resi bill's
    payment_outcome() call (2026-07-10, NUDGE_PHYSICS.md remaining
    mechanism) -- resi-only, and only meaningful once a customer_id is
    known.

    Reads the tone off the company's published collections-communication
    seam (company/interfaces/collections_communication.py), i.e. the world
    learns the tone of a letter that ARRIVED. It deliberately does NOT
    import company.policy.decision_policy: the earlier version of this
    function pulled in CURRENT_POLICY and applied tone_for() itself, and
    its docstring argued that reading "what the company itself decided" was
    not a wall violation. KNIFE pass 3 overruled that argument rather than
    inheriting it (design B5_collections_tone_is_an_event_attribute) -- the
    tone of the letter is observable, but the POLICY OBJECT that chose it,
    with its tone_mode and its A/B cohort split, is the company's internal
    decision machinery and a customer does not read it.

    The APPLICABILITY test below stays here and was deliberately not pushed
    into the seam: which bills involve a dunning letter at all is a fact
    about how this world bills people, not a company decision. The seam
    publishes exactly one thing -- the tone the company chose."""
    if customer_id is None or method not in ("direct_debit", "standard_credit"):
        return None
    from company.interfaces.collections_communication import collections_tone_for
    return collections_tone_for(customer_id, period_end)


#: A prepayment meter is paid before use (SLC 27A), so its "bill" is a statement of vends, not a
#: demand that can go unpaid. `payment_outcome` never fails or lates one.
#:
#: What a PPM household's debt really is, and why the world produces none of it: standing charge
#: accrued while self-disconnected (63% of PPM customers self-disconnect at least once a year),
#: unrepaid emergency credit, and credit-account debt recovered through the meter (41% of
#: electricity repayment plans) -- `docs/market_research/company_debt_management.md` s.3. None is
#: modelled, and nothing published sizes the GBP left unrecovered on a meter at exit. Ofgem's cap
#: allows 0.6% of the PPM cap for PPM debt cost (App.2 Dec 2024 Table 2.1), so the world's zero
#: UNDERSTATES the PPM cell. That is a named gap, not an answer.
PREPAYMENT_METHOD = "prepayment"

FUEL_POVERTY_DD_FAIL_MULTIPLIER = 1.3
FUEL_POVERTY_ON_TIME_MULTIPLIER = 0.9


def payment_outcome(method: str, stress: str, rng: random.Random, segment: str = "resi",
                     fuel_poor: bool = False, tone: str | None = None,
                     customer_id: str | None = None, *,
                     dd_failure_prob: dict[str, float] | None = None,
                     dd_never_late: bool | None = None):
    """Returns (outcome, days_late). outcome is one of success/failed/dispute.

    `dd_never_late` replaces `A_DD_IS_NEVER_LATE` for a caller that declares its own population, as
    `dd_failure_prob` does. None, which every world path passes, reads the switch.

    `dd_failure_prob` replaces the world's tier table for ONE caller that declares its own
    population (the W2_11 harness's failure-dense calibration book). None -- every world path --
    reads `_DD_FAILURE_PROB`.

    `fuel_poor` is optional -- default False preserves the exact original
    behaviour. When True (2026-07-09, Layer 2 dimension 2 -- fuel poverty
    correlates with payment difficulty in the real DESNZ data this codebase
    already anchors household_segments.py's fuel-poverty flag to), the
    DD-failure probability is nudged up and the on-time probability nudged
    down by FUEL_POVERTY_DD_FAIL_MULTIPLIER/FUEL_POVERTY_ON_TIME_MULTIPLIER.
    These multipliers are a calibration CHOICE (NOT independently sourced --
    the DESNZ anchor is a population fuel-poverty RATE, not a payment-outcome
    multiplier), kept modest and capped at 1.0, per the Anchored-noise law.

    `tone`/`customer_id` are optional -- default None preserves the exact
    original behaviour (2026-07-10, NUDGE_PHYSICS.md remaining mechanism:
    debt-collection letter tone/framing). Represents the company's chosen
    dunning-communication style ("empathetic_toned"/"firm_toned") as a
    company-wide policy attribute, read through the company's published
    seam (company/interfaces/collections_communication.py::
    collections_tone_for) -- not a claim that one specific letter caused one specific
    payment, but that a customer's hidden responsiveness to that general
    communication style (simulation/nudge_physics.py::
    tone_effectiveness_multiplier, hidden from the company) nudges their
    overall on-time probability. Cabinet Office/BIT anchor: +3 to +10pp."""
    if method in _CORPORATE_METHODS:
        canonical = normalise_segment(segment)
        if canonical == INDUSTRIAL_AND_COMMERCIAL:
            r = rng.random()
            if r < _CORP_BACS_ON_TIME_PROB:
                return ("success", 0)
            elif r < 1.0 - _CORP_BACS_DISPUTE_PROB:
                return ("success", rng.randint(*_CORP_LATE_DAYS))
            else:
                return ("dispute", 0)
        if canonical == SME:
            # SME is NOT I&C. Before this branch existed, an SME bill reaching
            # the corporate rail fell through to the bare `("success", 0)`
            # below -- it could never be late, fail, or dispute -- so merely
            # fixing the case bug would have DELETED SME bad debt rather than
            # fixed it. `sme_payment_behaviour` is the separately-anchored
            # outcome model (Ofgem D6 2025 hardship tiers, DBT 2024 aggregate
            # late rate) that has to exist for the case fix to be safe.
            return sme_payment_outcome(rng, customer_id)
        # Unreachable by construction: `payment_method` only returns a
        # corporate method for a business segment. Left as-is rather than
        # raised, so an unforeseen caller degrades exactly as it always has.
        return ("success", 0)
    if method == PREPAYMENT_METHOD:
        # Paid before use: a vend buys the energy, so there is no bill payment to miss or be late
        # with. A PPM household's real debt -- standing charge accrued while self-disconnected,
        # unrepaid emergency credit, credit-account debt recovered through the meter -- is not
        # modelled (see `PREPAYMENT_METHOD`). Until it is, this world writes off nothing on a meter.
        return ("success", 0)
    table = _DD_FAILURE_PROB if dd_failure_prob is None else dd_failure_prob
    dd_fail_prob = table.get(stress, table["LOW"])
    on_time_prob = _ON_TIME_PROB.get(stress, 0.92)
    if fuel_poor:
        dd_fail_prob = min(1.0, dd_fail_prob * FUEL_POVERTY_DD_FAIL_MULTIPLIER)
        on_time_prob = min(1.0, on_time_prob * FUEL_POVERTY_ON_TIME_MULTIPLIER)
    if tone is not None and customer_id is not None:
        from simulation.nudge_physics import tone_effectiveness_multiplier
        on_time_prob = min(1.0, on_time_prob * tone_effectiveness_multiplier(customer_id, tone))
    if rng.random() < dd_fail_prob:
        return ("failed", 0)
    if rng.random() < on_time_prob:
        return ("success", 0)
    lo, hi = _LATE_DAYS.get(stress, (3, 14))
    days_late = rng.randint(lo, hi)
    # A direct debit is collected on its date or returned through Bacs (ARUDD); it cannot succeed
    # weeks late. The sourced first-presentation return rate above is every DD not collected on
    # its date, so the late draw is a pay-on-receipt payer's delay and a DD's is on time. Drawn
    # anyway so no later draw on this stream moves. Until 2026-10-28 a DD took it: 181 accounts on
    # the 1a02c46116 book were collected 31 to 45 days late with no return. Knowledge:
    # `docs/market_research/payments_and_direct_debit_2026-10-25.md`, "A DD is never late".
    if method == DD_METHOD and (A_DD_IS_NEVER_LATE if dd_never_late is None else dd_never_late):
        return ("success", 0)
    return ("success", days_late)


def mover_final_bill_outcome(behavioral: dict, customer_id: str, period_end: str, commodity: str,
                             amount_gbp: float, method: str | None, stress: str, base_seed: int
                             ) -> tuple[str, int, float] | None:
    """`(outcome, days_late, part_paid_gbp)` for a home mover's FINAL bill, else None.

    A mover's last bill is the exit, and `final_bill_outcome` is the world's one model of an exit:
    the bill lands after the household has gone, sometimes with no forwarding address. Before B7
    slice 7 it was drawn here at the mid-tenure rate, 0.74% lost at issue at LOW stress against
    final_bill_outcome's 15% and Centrica's 32-37% provision (home_moves.md s5.1). Every deriver
    of a bill's outcome calls this first, so the P&L, the ledger and the DD book agree on it.

    The final bill is the one whose period reaches the month of the last supplied day; the run
    stamps `moved_out_on` on the leg's behavioural record (`run_phase2b`). A prepayment statement
    demands nothing, so it is never an exit debt here either.

    A PARTIALLY_PAID outcome is `failed` with the part paid returned beside it: the case is for the
    rest. A GONE-AWAY balance is booked wholly unpaid, and its 0-20% recovery band is not taken
    here. Post-close collection is what `post_write_off_recovery_gbp` already returns on every
    write-off, so taking both would count one collection twice.
    """
    moved = behavioral.get("moved_out_on")
    if not moved or method == PREPAYMENT_METHOD or amount_gbp <= 0:
        return None
    move_date = date.fromisoformat(moved)
    last_supplied = move_date - timedelta(days=1)
    pe = date.fromisoformat(period_end)
    if (pe.year, pe.month) < (last_supplied.year, last_supplied.month):
        return None
    from simulation.final_bill_outcome import (
        FinalBillOutcome,
        open_final_bill_exposure,
        resolve_final_bill,
    )
    exposure = open_final_bill_exposure(customer_id, customer_id, commodity, move_date,
                                        amount_gbp, customer_id=customer_id)
    seed = bill_substream(base_seed, customer_id, period_end, commodity).getrandbits(64)
    res = resolve_final_bill(exposure, exposure.resolution_date, stress=stress, seed=seed)
    if res.outcome in (FinalBillOutcome.PAID_ON_TIME, FinalBillOutcome.PAID_LATE):
        # A paid final bill on a DD leg is collected by the existing mandate on its date (home_moves.md,
        # "Debt prevention at move-out"), as any DD that is not returned is. Its PAID_LATE lateness put
        # 17 final DDs on the 209c3350ab book up to 77 days late with no return.
        if method == DD_METHOD and A_DD_IS_NEVER_LATE:
            return ("success", 0, 0.0)
        return ("success", res.days_late, 0.0)
    part = 0.0 if res.gone_away else res.recovered_gbp
    return ("failed", 0, round(min(part, amount_gbp), 2))


#: The only method whose failure is a returned Direct Debit. Anything else
#: fails as a payment that did not arrive -- there is no mandate to return.
DD_METHOD = "direct_debit"

#: How a non-DD method's missed payment opens an arrears case. The cascade
#: after this first stage (notices, write-off, DCA) is method-independent: the
#: collections process is the same once the money is late, only the way the
#: money failed to arrive differs.
_NON_DD_OPENING_NOTE = {
    "standard_credit": "Standard credit payment not received",
    "standing_order": "Standing order payment not received",
    "card": "Card payment not received",
    "prepayment": "Prepayment meter -- no vend recorded",
}
_NON_DD_OPENING_NOTE_DEFAULT = "Payment not received"


def opening_arrears_stage(method: str, due_date: date) -> dict:
    """The first arrears stage for `method` -- the ONE stage that is
    method-specific.

    A `DD_FAILED` / "Direct debit returned" stage can only be raised against an
    active Direct Debit Instruction. Emitting it for a standard-credit customer
    is the absurdity atom W2_payment_channel_dd_consistency_invariant closes:
    the customer has no mandate, so nothing exists that could be returned.
    Enforced as a class rule by
    `company.compliance.domain_invariants.check_payment_channel_dd_consistency`.
    """
    if method == DD_METHOD:
        return {"stage": "DD_FAILED", "date": due_date.isoformat(),
                "note": "Direct debit returned"}
    return {"stage": "PAYMENT_MISSED", "date": due_date.isoformat(),
            "note": _NON_DD_OPENING_NOTE.get(method, _NON_DD_OPENING_NOTE_DEFAULT)}


#: The terminal stage of a case that is not written off. It states the balance, and moves no money:
#: a consumer that books a resolution as cash collected must not find one here.
BALANCE_OPEN = "BALANCE_OPEN"
BALANCE_OPEN_NOTE = "Balance still open -- GBP%.2f unpaid, with no payment or arrangement against it"


#: The notes that state an amount, so a credit netted later can restate what was owed that day.
#: The first notice's wording is the supplier's letter, read through its door; the dispute is the
#: customer's own act, so its wording stays here.
_NOTICE_AMOUNT_NOTES = {"FIRST_NOTICE": ledger_notice_wording("FIRST_NOTICE"),
                        "INVOICE_DISPUTED": "Invoice disputed -- GBP%.2f under formal review"}


def arrears_stages(arrears_gbp: float, due_date: date, still_open: bool,
                    *, method: str,
                    write_off_date: date | None = None,
                    write_off_gbp: float | None = None,
                    age_at_close_days: int = 0) -> list[dict]:
    """`method` is REQUIRED and keyword-only, deliberately.

    A default of `"direct_debit"` would have preserved the exact defect this
    parameter exists to remove: every caller not updated would keep silently
    stamping "Direct debit returned" onto non-DD customers, and the build would
    read as done while the book stayed wrong. Making it required means a caller
    that has not decided fails loudly at the call, not quietly in the data.

    `write_off_date` is the date `balance_write_offs` resolved for this case. Without it the
    case falls back to due+90, which is what callers outside the balance rule
    (`final_bill_outcome`) still use. A notice that would fall after the write-off is not sent.

    `still_open` is a case `balance_write_offs` does not write off. Nothing in the world clears
    it -- re-presentation and arrangement paydown are unbuilt -- so it ends on `BALANCE_OPEN`, a
    statement that moves no money, never on a resolution that did not happen.

    `write_off_gbp` is what `balance_write_offs` wrote off, when that is less than the case: a
    level-DD leaver's over-collection discharged part of it (home_moves.md s.8.8b choice 4).

    `age_at_close_days` is `age_at_close_days(write_off)` for the walk's record. A case with no
    close (the due+90 fallback) was never a year overdue at one, so 0.
    """
    # Which notices went out, and when, is the supplier's dunning decision (2026-10-12): asked.
    stages = [opening_arrears_stage(method, due_date), *ledger_notices(due_date, arrears_gbp)]
    if still_open:
        stages.append({"stage": BALANCE_OPEN, "date": stages[-1]["date"],
                        "note": BALANCE_OPEN_NOTE % arrears_gbp})
    else:
        if write_off_date is None:
            write_off_date = ledger_write_off_fallback(due_date)
        write_off_date = max(write_off_date, due_date)
        stages = stages[:1] + [st for st in stages[1:] if st["date"] <= write_off_date.isoformat()]
        written = arrears_gbp if write_off_gbp is None else round(write_off_gbp, 2)
        stages.append({"stage": "WRITTEN_OFF", "date": write_off_date.isoformat(),
                        "amount_gbp": written,
                        "note": "Debt written off -- bad debt provision raised"})
        stages.extend(_post_writeoff_stages(written, write_off_date,
                                            age_at_close_days=age_at_close_days))
    return stages


#: A credit bill netted against this case (SLC 27.16). It moves no money on the account ledger:
#: the credit invoice itself already reduced the balance, so this stage only says where it went.
CREDIT_APPLIED = "CREDIT_APPLIED"
#: A household repayment the world's payment truth records, applied to this case. Unlike a credit
#: it is money in, so the account ledger books it as a payment received.
ARREARS_REPAID = "ARREARS_REPAID"


def with_credits_applied(stages: list[dict], face_gbp: float, credits: list[dict]) -> list[dict]:
    """`stages` with each credit or repayment `balance_settlement` netted against the case inserted
    in date order.

    A case the credits settle in full ends on its last CREDIT_APPLIED, and no notice dated after it
    is sent. The terminal stage of a case left open is dated no earlier than its last credit, so the
    history stays in date order.
    """
    if not credits:
        return stages
    stages = [dict(st) for st in stages]
    opened = stages[0]["date"]
    owed = round(face_gbp, 2)
    credit_stages = []
    def _on(c: dict) -> str:
        # Money in is dated the day it arrived (a repayment's `credit_period_end` is the cash's own
        # day), not the day the walk met it with the bill: a level household repays a returned
        # collection before the bill it paid for falls due, so the walk holds the cash until then and
        # the page booked PROS-2016-0098's 75.33 of 29 Nov 2018 on 16 Dec, owing it on the cure day.
        return c["credit_period_end"] if c.get("kind") == "repayment" else c["date"].isoformat()

    for c in sorted(credits, key=_on):
        owed = round(owed - c["amount_gbp"], 2)
        # A credit already on the account meets the bill the day the case opens. The ledger's case
        # opens at the issued bill's due date, which can be a day or two after the engine's clock.
        if c.get("kind") == "repayment" and _on(c) < opened:
            # Cash that arrived before this case opened is credit already on the account, not this
            # case's money in: the walk met an earlier bill with older credit and held the cash for
            # the next return (SYN-2016-380's 1 Apr 2019 cash, posted 19 Sep on a later bill's case,
            # LEVEL_DD map s.9). The page posts it on its own day under the bill it settled; here it
            # only says where it went.
            credit_stages.append({
                "stage": CREDIT_APPLIED, "date": opened, "amount_gbp": c["amount_gbp"],
                "note": "Account credit of GBP%.2f (the household's payment of %s) netted against "
                        "this bill -- GBP%.2f left owed"
                        % (c["amount_gbp"], c["credit_period_end"], max(owed, 0.0))})
            continue
        if c.get("kind") == "repayment":
            credit_stages.append({
                "stage": ARREARS_REPAID, "date": max(_on(c), opened),
                "amount_gbp": c["amount_gbp"],
                "note": "Payment of GBP%.2f received %s towards this bill -- GBP%.2f left owed"
                        % (c["amount_gbp"], c["credit_period_end"], max(owed, 0.0))})
            continue
        if c.get("kind") == "set_off":
            credit_stages.append({
                "stage": CREDIT_APPLIED, "date": max(c["date"].isoformat(), opened),
                "amount_gbp": c["amount_gbp"],
                "note": "Closing credit of GBP%.2f on %s set against this bill -- GBP%.2f left owed"
                        % (c["amount_gbp"], c["credit_period_end"], max(owed, 0.0))})
            continue
        credit_stages.append({
            "stage": CREDIT_APPLIED, "date": max(c["date"].isoformat(), opened),
            "amount_gbp": c["amount_gbp"],
            "note": "Account credit of GBP%.2f (the %s credit bill) netted against this bill -- "
                    "GBP%.2f left owed" % (c["amount_gbp"], c["credit_period_end"], max(owed, 0.0))})
    last = credit_stages[-1]["date"]
    # A notice states what was owed on ITS day, before any later credit.
    for st in stages:
        if st["stage"] in _NOTICE_AMOUNT_NOTES:
            left = face_gbp - sum(c["amount_gbp"] for c in credit_stages if c["date"] <= st["date"])
            st["note"] = _NOTICE_AMOUNT_NOTES[st["stage"]] % max(left, 0.0)
    if owed <= 0:
        kept = stages[:1] + [st for st in stages[1:] if st["date"] <= last
                             and st["stage"] not in (BALANCE_OPEN, "WRITTEN_OFF")]
        return sorted(kept + credit_stages, key=lambda st: st["date"])
    head = [st for st in stages if st["stage"] in (BALANCE_OPEN, "WRITTEN_OFF")]
    cut = stages.index(head[0]) if head else len(stages)
    before, tail = stages[:cut], stages[cut:]
    if tail and tail[0]["stage"] == BALANCE_OPEN:
        tail[0]["date"] = max(tail[0]["date"], last)
    # sorted() is stable, so a credit dated on a notice's day follows the notice.
    return sorted(before + credit_stages, key=lambda st: st["date"]) + tail


def ic_arrears_stages(arrears_gbp: float, due_date: date, still_open: bool,
                       *,
                       write_off_date: date | None = None) -> list[dict]:
    stages = [
        {"stage": "INVOICE_DISPUTED", "date": due_date.isoformat(),
         "note": _NOTICE_AMOUNT_NOTES["INVOICE_DISPUTED"] % arrears_gbp},
        *ledger_notices(due_date, arrears_gbp, commercial=True),
    ]
    if still_open:
        stages.append({"stage": BALANCE_OPEN, "date": stages[-1]["date"],
                        "note": BALANCE_OPEN_NOTE % arrears_gbp})
    else:
        if write_off_date is None:
            write_off_date = ledger_write_off_fallback(due_date, commercial=True)
        write_off_date = max(write_off_date, due_date)
        stages = stages[:1] + [st for st in stages[1:] if st["date"] <= write_off_date.isoformat()]
        stages.append({"stage": "WRITTEN_OFF",
                        "date": write_off_date.isoformat(),
                        "note": "Debt written off -- bad debt provision raised"})
        stages.extend(_post_writeoff_stages(arrears_gbp, write_off_date, age_at_close_days=0))
    return stages


#: C4 (design table). Days from close to write-off is supplier policy and no published source
#: gives an industry clock (Ofgem Appendix 2 Dec 2024 §2.22; CfI Apr 2023 §4.4). The write-off is
#: the supplier's own accounting act, so the world reads the company's date for it
#: (`collections_communication.closed_account_write_off_date`, a year after the final bill) and the
#: page, the P&L and the collections desk carry one date (debt_and_collections.md s.7.3, 2026-10-29).
#: It was the final bill's due date, which left the desk chasing a balance the page had written off.
WRITE_OFF_DATE_CONVENTION = "company_closed_account_write_off"

#: C7, leg 4a, the statute bar (Limitation Act 1980 s.5, restarted by a payment, s.29(5)), is the
#: company's write-off: the walk asks `collections_communication.statute_barred_write_off_date` for
#: the day and keeps only the payments that restart its clock. A paying stayer never reaches it.

#: C6, leg 4b's rates, SOURCED: Centrica plc ARA 2025 Note 17 p.175, UK residential energy, 2025
#: column -- provision / gross billed receivables at 31 Dec, by days beyond invoice date
#: (`docs/market_research/dd_failure_basis_and_live_arrears_provision_rates.md`). One supplier, one
#: year, applied to every year. Each band is (upper bound in days, None = open, rate).
LIVE_ARREARS_PROVISION_RATES = {
    "still_in_dd": ((30, 0.0), (90, 0.014), (None, 0.074)),
    "fallen_out_of_dd": ((30, 0.045), (90, 0.151), (None, 0.503)),
}

#: C1, the GAP that picks a row above. A sim DD "failure" (`_DD_FAILURE_PROB`) is a first-presentation
#: return, gross of re-presentation (its LOW level sourced since c1e3e5105). Still open: which bucket
#: a stayer's UNCURED failure sits in. Still in DD, or the DD cancelled (British Gas stops it after a
#: second failure) with the arrears in pay-on-receipt -- about ten times the rate. Nothing published
#: says which, so there is NO DEFAULT: unset, leg 4b is off and `bad_debt_gbp` is write-offs only. A bracket run
#: sets it to each row in turn from one commit. Read at call time, not import.
STAYER_FAILED_DD_BUCKET_ENV = "SIM_STAYER_FAILED_DD_BUCKET"


def stayer_failed_dd_bucket() -> str | None:
    raw = os.environ.get(STAYER_FAILED_DD_BUCKET_ENV, "").strip()
    if not raw:
        return None
    if raw not in LIVE_ARREARS_PROVISION_RATES:
        raise ValueError(
            f"{STAYER_FAILED_DD_BUCKET_ENV}={raw!r} names no provision bucket; it must be one of "
            f"{sorted(LIVE_ARREARS_PROVISION_RATES)} or unset (leg 4b off -- C1 is unsourced)")
    return raw


def _provision_rate(bucket: str, age_days: int) -> float:
    for upper, rate in LIVE_ARREARS_PROVISION_RATES[bucket]:
        if upper is None or age_days < upper:
            return rate
    raise AssertionError("the last band is open")


def stayer_provision_charges(resolved: list[dict], churned_ids: set[str],
                             written_off: dict[tuple[str, str, str], dict],
                             credited: dict[tuple[str, str, str], list[dict]], bucket: str
                             ) -> dict[tuple[str, int], float]:
    """Leg 4b: the P&L charge for provision on a STAYER's open failed-DD balance, net of credits,
    keyed (customer_id, year). Centrica's rates are a year-end STOCK ratio, so the stock is taken
    at each 31 Dec (the account's last due date in its final year) and the charge is its change.

    Leavers are left out on purpose: a leaver's provision is released into its write-off at close,
    so over the window it nets to the write-off `compute_emergent_bad_debt` already books; only its
    dating is ignored. A statute-barred item leaves the stock the day it is written off.
    """
    by_cid: dict[str, list[dict]] = {}
    horizon_by_cid: dict[str, date] = {}
    for row in resolved:
        cid = row["customer_id"]
        horizon_by_cid[cid] = max(horizon_by_cid.get(cid, row["due_date"]), row["due_date"])
        if cid not in churned_ids and row["outcome"] == "failed":
            by_cid.setdefault(cid, []).append(row)

    out: dict[tuple[str, int], float] = {}
    for cid, rows in by_cid.items():
        horizon = horizon_by_cid[cid]
        prior = 0.0
        for year in range(min(r["due_date"].year for r in rows), horizon.year + 1):
            at = min(date(year, 12, 31), horizon)
            stock = 0.0
            for r in rows:
                key = (cid, r["period_end"], r["commodity"])
                wo = written_off.get(key)
                if r["due_date"] > at or (wo is not None and wo["date"] <= at):
                    continue
                open_gbp = r["amount_gbp"] - sum(
                    c["amount_gbp"] for c in credited.get(key, []) if c["date"] <= at)
                if open_gbp > 0:
                    age = (at - date.fromisoformat(r["period_end"])).days
                    stock += open_gbp * _provision_rate(bucket, age)
            if abs(stock - prior) > 1e-9:
                out[(cid, year)] = round(out.get((cid, year), 0.0) + stock - prior, 2)
            prior = stock
    return out

#: What `bad_debt_gbp` counts. Ofgem's bad-debt charge is provisions PLUS write-offs (Appendix 2,
#: Dec 2024, §2.4). With leg 4b off this line is the narrower quantity, and says so.
BAD_DEBT_BASIS = (
    "expected loss at close plus write-offs: a leaver's unpaid balance at close is charged in its "
    "exit year, net of its expected DCA/sale recovery booked on the same record, whatever its "
    "write-off date (`_row_for`; debt_and_collections.md s.7.4) -- a provision at close, the "
    "write-off date only derecognising it; plus statute-barred live balances, written off when "
    "barred. Provision on a stayer's aged arrears is NOT "
    "included -- its rates are sourced (LIVE_ARREARS_PROVISION_RATES) but which row a failed-DD "
    "stayer sits in turns on C1, which is not (STAYER_FAILED_DD_BUCKET_ENV unset) -- so a stayer's "
    "arrears read as zero cost here, a declared gap, not an established zero.")

#: The two ways a balance reaches write-off.
LEG_CLOSE = "close"
#: Suffix on the period_end of the close-leg write-off of a level leaver's shortfall, which sits on
#: no bill: a key no bill can match, so a per-bill reader never mistakes it for a bill's write-off.
LEVEL_SHORTFALL_KEY = "#level_shortfall"
LEG_STATUTE_BAR = "statute_bar"


def names_no_payer(bill: dict | None) -> bool:
    """True when the occupier's and the owner's void shares cover the whole bill, so no named payer
    is asked for it (`payer_ask_gbp`) and no Direct Debit Instruction exists to collect under: no
    level collection is presented that month (home_moves.md s.8.8g choice 31). A bill the pre-bill
    gate held still names its payer; pass the bill before the gate. None (nothing billed) names one."""
    if bill is None:
        return False
    return bill.get("occupier_share", 0.0) + bill.get("void_owner_share", 0.0) >= 1.0 - 1e-9


def payer_ask_gbp(bill: dict) -> float | None:
    """What the named payer is asked for on an issued bill, or None for a bill nobody named is asked
    for. The engine's ask and the desk's in the loop (`run_phase2b._post_month_bill`) are this one
    rule, so the collections desk chases a sum a bill states (debt_and_collections.md s.7.2).

    B7 slice 5: the change-of-tenancy window is already booked as occupier debt in the run
    (`occupier_debt_gbp`), so a named payer is asked only for the rest of the bill, and a bill wholly
    inside the window is nobody's to collect or write off. B7 slice 6: the owner's void charge is
    not a named payer's either. Two shares of one revenue can sum to a hair under 1.0, which would
    leave a penny-dust bill to collect. The bill's charge is unchanged by EBSS; what the named payer
    owes is net of it, unless the unnamed occupier's account held the month's credit.
    """
    from company.interfaces.bill_assembly import (
        PRINTED_MONEY_LINES,
        MoneyBoundaryError,
        owed_after_scheme_credit,
        printed_total,
    )
    if names_no_payer(bill):
        return None
    occupier_share = bill.get("occupier_share", 0.0) + bill.get("void_owner_share", 0.0)
    # The total the bill prints, its lines each rounded to the penny. The unrounded total, rounded
    # once, sat a penny away on a bill in three, and the desk chased one penny per open bill above
    # what the page said was owed (2,328 steps on the 209c3350ab book).
    if not any(k in bill for k in PRINTED_MONEY_LINES):
        amount = round(bill["total_amount_gbp"], 2)   # a bill carrying no lines prints its total
    else:
        try:
            amount = printed_total(bill)
        except MoneyBoundaryError:
            return None   # lines that do not foot: the ledger holds the bill, nobody is asked for it
    if occupier_share > 0.0:
        amount = round(amount * (1.0 - occupier_share), 2)
    if not (bill.get("occupier_scheme_credit_gbp") or bill.get("occupier_scheme_month_credit_gbp")):
        amount = owed_after_scheme_credit(amount, bill.get("segment", "resi"),
                                          bill.get("commodity", "electricity"),
                                          bill["period_end"][:7], bill.get("account_held_from"))
    return amount


def _resolve_bills(bills: list[dict], behavioral: dict, seed: int) -> list[dict]:
    """Each bill's payment outcome, from its own `bill_substream`, in (customer, period_end)
    order. The one place the engine draws an outcome, so every consumer below reads the same one.
    """
    import simulation.world_payment_truth as wpt
    from simulation.dd_collection_book import supplier_dd_spells
    from simulation.dd_shock_response import RECORD_KEY as SHOCK_RECORD_KEY
    from simulation.dd_shock_response import bill_effect, failure_table
    # PB8: a household off DD (the supplier's stop or its own ADDACS 1) pays on receipt until it
    # signs a new mandate.
    dd_spells = supplier_dd_spells(bills, behavioral, seed)
    rows = []
    # ONE PAYMENT TRUTH (`simulation/world_payment_truth.py`): a leg whose record carries the
    # triad's truth takes each bill's outcome from it, and its repayments are appended after its
    # bills. No record carries it while `wpt.UNIFIED` is off, so this is the shipped draw.
    truth_rows_from: dict[str, int] = {}
    wpt.LAST_COUNTS.clear()
    for bill in sorted(bills, key=lambda b: (b["customer_id"], b["period_end"])):
        cid = bill["customer_id"]
        truth = (behavioral.get(cid) or {}).get(wpt.RECORD_KEY)
        if truth is not None and cid not in truth_rows_from:
            truth_rows_from[cid] = len(rows)
        segment = bill.get("segment", "resi")
        amount = payer_ask_gbp(bill)
        if amount is None:
            continue
        period_end = bill["period_end"]
        commodity = bill.get("commodity", "electricity")
        due_date = bill_due_date(cid, period_end)
        if amount <= 0:
            # A credit bill has nothing to collect, so it can neither fail nor acknowledge a debt.
            # A level direct debit is still presented in its month (`LivePaymentTriad.record_period`:
            # the schedule collects whatever the bill), and the triad's result for the month is that
            # collection's, carried here for `level_collection_difference` and the page.
            told = wpt.truth_outcome(truth, period_end)
            rows.append({"customer_id": cid, "period_end": period_end, "commodity": commodity,
                         "amount_gbp": amount, "due_date": due_date, "method": None,
                         "outcome": "credit", "days_late": 0,
                         "collection_result": None if told is None else told["result"]})
            continue
        stress = stress_for_year(behavioral.get(cid) or {}, int(period_end[:4]))
        method = paying_method(segment, amount, cid, commodity, period_end, dd_spells)
        # DD4b: the household's own answer to a DD shock (`simulation/dd_shock_response.py`). Absent
        # on every record while its toggles are at zero, so this is NO_EFFECT on the shipped world.
        shock = bill_effect((behavioral.get(cid) or {}).get(SHOCK_RECORD_KEY), period_end[:7])
        if method == "direct_debit" and shock.cancelled and not re_signed_before(
                dd_spells, cid, period_end):
            method = PAY_ON_RECEIPT_METHOD
        # One payment truth: the triad decided this bill, a mover's final bill included, so the
        # engine reads that and does not draw the exit again.
        told = wpt.truth_outcome(truth, period_end)
        if truth is not None:
            wpt.LAST_COUNTS["truth_bills" if told else "fallback_bills"] = (
                wpt.LAST_COUNTS.get("truth_bills" if told else "fallback_bills", 0) + 1)
        exit_ = (None if told is not None else
                 mover_final_bill_outcome(behavioral.get(cid) or {}, cid, period_end, commodity,
                                          amount, method, stress, seed))
        asked = amount
        debit_paid = 0.0
        if exit_ is not None:
            outcome, days_late, part_paid = exit_
            amount = round(amount - part_paid, 2)
        elif told is not None:
            outcome, days_late, method = told["result"], told["days_late"], told["method"]
            if told.get("part_paid_gbp") or told.get("part_share"):
                # The cash the gone household paid of its final bill: the world's own figure, or on
                # a book saved before it was carried, the share of what the bill ASKED (its face
                # less the credit it netted plus the scheme's debit beside it), never of the face.
                part = told.get("part_paid_gbp") or round(told["part_share"] * (
                    amount - (told.get("credit_taken_gbp") or 0.0)
                    + (told.get("debit_asked_gbp") or 0.0)), 2)
                # It meets the bill's charges first; what is left over paid part of the debit,
                # which otherwise stays a standing debt. Taken all off the face, it opened
                # PROS-2016-0370g's case at -10.18.
                face_part = min(part, amount)
                debit_paid = round(part - face_part, 2)
                amount = round(amount - face_part, 2)
            elif outcome == "success":
                # The scheme's debit the final bill asked beside its face, and the mandate took
                # (home_moves.md s.8.8f choice 26). A part-paid or failed ask leaves it owed.
                debit_paid = told.get("debit_asked_gbp") or 0.0
        elif method == "direct_debit" and shock.cancel_return:
            # The mandate was cancelled at the bank: the collection comes back unpaid.
            outcome, days_late = "failed", 0
        else:
            outcome, days_late = payment_outcome(
                method, stress, bill_substream(seed, cid, period_end, commodity),
                segment,
                _fuel_poor_for_bill(payment_method(segment, amount, cid, commodity), cid),
                _tone_for_bill(method, cid, period_end), cid,
                dd_failure_prob=(failure_table(shock.failure_multiplier)
                                 if method == "direct_debit" else None),
            )
        # `part_paid_gbp` is what the payer paid of a final bill before the rest failed; the ledger
        # prints it on the payment, so it reads it here rather than drawing the exit again.
        rows.append({"customer_id": cid, "period_end": period_end, "commodity": commodity,
                     "amount_gbp": amount, "due_date": due_date, "method": method,
                     "outcome": outcome, "days_late": days_late,
                     "part_paid_gbp": round(asked - amount, 2), "debit_paid_gbp": debit_paid,
                     "credit_taken_gbp": (told or {}).get("credit_taken_gbp") or 0.0})
    for cid, start in truth_rows_from.items():
        own = [r for r in rows[start:] if r["customer_id"] == cid]
        repaid = wpt.repayment_rows(behavioral[cid][wpt.RECORD_KEY], cid, own)
        wpt.LAST_COUNTS["repayment_rows"] = wpt.LAST_COUNTS.get("repayment_rows", 0) + len(repaid)
        rows.extend(repaid)
    return rows


def level_collection_pairs(resolved: list[dict], level_dd_collections: dict | None):
    """Yield (row, collection, result, face) for every month the walk pairs a bill with its level
    collection: each DD bill, and each credit row whose month the triad presented (a read catch-up
    credit, or a bill the EBSS credit met whole), in period order, taking its month's next
    collection. `result` is that collection's; `face` is what the walk already took for the bill.

    The page (`tools.generate_billing_ledger`) must pair exactly these months. It once keyed on its
    own predicate (a `direct_debit` bill, then a credit invoice) and missed the EBSS-met bills, so
    the run refunded collections the page never printed: GBP 833.30 into page debit on six legs of
    068b5e3cc8 (SYN-2016-369, 6 x 44.83). The property is held by
    `tests/tools/test_the_walk_and_the_page_pair_the_same_level_collections.py`."""
    if not level_dd_collections:
        return
    queue: dict[tuple[str, str], list[dict]] = {}
    for cid, cols in level_dd_collections.items():
        for c in cols:
            queue.setdefault((cid, c["month"]), []).append(c)
    for r in sorted((r for r in resolved if r["outcome"] != "repayment"),
                    key=lambda r: (r["customer_id"], r["period_end"])):
        credit_month = r["outcome"] == "credit" and r.get("collection_result") is not None
        if r.get("method") != DD_METHOD and not credit_month:
            continue
        months = queue.get((r["customer_id"], r["period_end"][:7]))
        if not months:
            continue
        # A credit row's month still collects the level amount, and the walk took nothing for it:
        # the cash is all difference (SYN-2016-218g's 19.63 of 13 Mar 2017, 78f82e4242).
        yield (r, months.pop(0), r.get("collection_result") if credit_month else r["outcome"],
               0.0 if credit_month else r["amount_gbp"])


def level_collection_difference(resolved: list[dict], level_dd_collections: dict | None
                                ) -> dict[str, tuple[float, date]]:
    """Per leg on a level direct debit: (what its bills asked less what the bank paid, the day of
    its last level collection), over the months the level amount was collected.

    The walk takes a paid DD bill as paid at its face. A household on a level amount paid that
    amount instead, so its one balance (SLC 27.16) differs from the walk's by the sum of the
    differences, over the months `level_collection_pairs` matches. Measured on the af31e73fa7
    book, the walk's closing balance plus this difference is the page's balance at close on 850
    of 857 leavers; the walk alone is on 360
    (home_moves.md s.8.8b)."""
    out: dict[str, tuple[float, date]] = {}
    for r, c, result, face in level_collection_pairs(resolved, level_dd_collections):
        if result != "success":
            continue
        held = out.get(r["customer_id"], (0.0, date.min))
        out[r["customer_id"]] = (round(held[0] + face - c["amount_gbp"], 2),
                                 max(held[1], date.fromisoformat(c["collection_date"])))
    return out


def balance_settlement_from_outcomes(resolved: list[dict], churned_ids: set[str],
                                     closing_out: dict[str, float] | None = None,
                                     *, level_dd_collections: dict | None = None,
                                     last_collection_out: dict[str, date] | None = None,
                                     money_in_out: dict[str, date] | None = None,
                                     set_offs: dict[str, list[dict]] | None = None,
                                     later_cash_out: dict[str, list[tuple[date, date, float]]]
                                     | None = None,
                                     account_credits: dict[str, list[dict]] | None = None
                                     ) -> tuple[dict[tuple[str, str, str], dict],
                                                dict[tuple[str, str, str], list[dict]]]:
    """The balance-at-close rule over already-resolved bills. Pure: no RNG.

    ``level_dd_collections`` is the level direct-debit schedule (``level_dd_collections`` in the
    run output). A leaver on it closes on its one balance, the walk's plus
    `level_collection_difference` (home_moves.md s.8.8b, choice 1): a credit goes to the refund
    and nothing is written off; a debt is written off up to that balance, newest bill first, since
    an over-collection discharges the oldest first. A shortfall the bills do not hold is not
    collected, since the last collection that would take it is not built (s.8.8b choice 3), and is
    written off with the rest at close, under its own `LEVEL_SHORTFALL_KEY`: the desk writes off the
    one balance, so the debt placed with the agency is that balance (EH-M3, 2026-12-08;
    company_debt_management.md "one debt"). It stood here as debt nobody wrote off or placed.
    ``last_collection_out`` takes each such leaver's last level collection date, which the refund
    clock runs from (s.8.8b choice 2).

    ``money_in_out`` takes, for each leaver closing in credit, the day the last money that credit
    counts reached the account: a paid bill with cash still due on it, a repayment, the part payment
    of a returned bill. The refund cannot pay before it (home_moves.md s.8.8d).

    ``closing_out``, if given, takes each leaver's balance at its final bill's due date, keyed by
    the leg's ``customer_id`` (one fuel's contract): what is still outstanding less the credit
    waiting on the account, owed positive and credit negative, BEFORE the write-off at close
    takes the debt (home_moves.md s.8.8a). So the published balance and the write-off are one walk.
    A statute-barred bill was written off before close and is not in it.

    Returns ``(write_offs, credits_applied)``, both keyed ``(customer_id, period_end, commodity)``:
    ``write_offs`` of a failed/disputed bill, ``credits_applied`` of that or of a paid bill.

    ``write_offs`` has one entry per bill that is WRITTEN OFF: ``{"date", "amount_gbp", "leg",
    "outcome", "method", "due_date", "final_bill_on"}``, where ``amount_gbp`` is what is still unpaid on that bill
    once credits are netted. A failed bill that is not here is either still an open balance on a
    live account at the end of the run, or has been cleared by credit.

    ``credits_applied`` lists the account credits and household repayments netted against each
    bill: ``[{"date", "amount_gbp", "credit_period_end", "kind"}]``, where ``amount_gbp`` is
    positive and ``kind`` is ``"credit"`` (a credit bill) or ``"repayment"`` (money the household
    paid, its ``credit_period_end`` the payment date).

    A successful payment pays its own bill. On a running account balance = bills - payments, so
    it does not reduce the arrears; it restarts the limitation clock (s.29(5)). Re-presentation
    waits on C1/C2b and arrangement paydown on C3b, all None. The one thing that DOES reduce the
    arrears is a credit bill on the same contract. SLC 27.16 defines Credit as payments in excess
    of the charges due "under that Domestic Supply Contract", so a credit exists only net of that
    contract's arrears. The contract is per fuel, so a credit nets per (customer, commodity), never
    across fuels. It discharges the oldest outstanding bill first (Clayton's Case, the
    running-account default). It is not a payment by the debtor, so it does not restart the clock.
    A credit that finds nothing outstanding comes off the next paid bill on that fuel: the bill asks
    for its charges less the credit (SLC 31H.12, home_moves.md s.8.8a), and that netting is listed
    in ``credits_applied`` under the PAID bill's key. Only what neither use takes waits to close.

    ``set_offs`` (`set_offs_from_refund_log`) is, per leg that closed owing, the credit its
    household's other fuel closed in and the company set against this debt before refunding the
    rest (home_moves.md s.8.8e): ``[{"date", "amount_gbp", "other_leg"}]``. It meets the leg's
    outstanding bills oldest first, listed as ``kind`` "set_off" with the other leg as its
    ``credit_period_end``, after ``closing_out`` is taken and before the write-off at close, so
    the write-off, the case on the page and the P&L all fall by it. Posted beside the case instead,
    the case still wrote its whole amount off (4 legs on the 6fe7827ab2 replay). A set-off dated
    inside the walk posts on its day, as a credit does: a bill collected after it asks its charges
    less the set-off (SLC 31H.12, s.8.8e choice 30), so the household is not refunded on one fuel and
    then debited the same money on the other.

    ``later_cash_out`` takes, per leaver, each collected bill's ``(issued, paid, cash)``: the cash the
    household paid on it, net of what the account's credit met. `closing_out` is the balance after
    all of it, so a bill issued before a day and collected after it is owed on that day though the
    closing balance reads it paid (s.8.8e choice 30). *Named limit:* a household repayment is not
    listed, so a failed bill repaid after that day still reads as cleared on it.

    ``account_credits`` (`gain_registration.account_credits_from_switching_payments`) is, per leg,
    each credit the company posted to the account outside a bill: a switching standard payment paid
    by credit (reg 8(2); switching_mechanics_2026-10-25.md s.6, "Posting the payment"):
    ``[{"date", "amount_gbp", "reason"}]``. It posts on its day as a credit bill does, on the leg's
    own fuel, meeting the oldest outstanding bill first; it is not the debtor's payment, so it does
    not restart the clock. One dated after the walk's last event posts at close, as a set-off does.
    Listed as ``kind`` "credit" under its own date as ``credit_period_end``.
    """
    level = level_collection_difference(resolved, level_dd_collections)
    # The bills a level collection paid. That collection is cash of its own amount whatever the bill
    # (payments_and_direct_debit_2026-10-25.md, "What a level direct debit must be"), and
    # `level_collection_difference` already reconciles it to the face, so a credit drawn against
    # one was counted twice: SYN-2016-493's -42.56 credit bill met INV47681 at its 42.87 face while
    # the bank paid 31.00, and the close refunded 12.90 of a 55.46 credit (home_moves.md s.8.8c, B).
    level_paid = {id(r) for r, _c, result, _face in level_collection_pairs(resolved, level_dd_collections)
                  if result == "success" and r["outcome"] == "success"}
    by_cid: dict[str, list[dict]] = {}
    for row in resolved:
        by_cid.setdefault(row["customer_id"], []).append(row)

    out: dict[tuple[str, str, str], dict] = {}
    credited: dict[tuple[str, str, str], list[dict]] = {}
    for cid, rows in by_cid.items():
        leaver = cid in churned_ids
        on_level = cid in (level_dd_collections or {})
        # Contributions sort before credits and payments on the same day: a bill cannot acknowledge
        # itself, and a same-day credit meets the bill it arrives beside.
        events = []
        for r in rows:
            if r["outcome"] in ("failed", "dispute"):
                events.append((r["due_date"], 0, r))
            elif r["outcome"] == "credit":
                events.append((r["due_date"], 1, r))
            elif r["outcome"] == "success":
                events.append((paid_on(r["due_date"], r["days_late"], r.get("method")), 2, r))
            elif r["outcome"] == "repayment":
                # One payment truth (`world_payment_truth.py`): the household repays arrears. It
                # discharges the oldest outstanding bill on its fuel first and, as a payment by
                # the debtor, restarts the limitation clock.
                events.append((r["due_date"], 2, r))
        leg_set_offs = sorted((set_offs or {}).get(cid, ()) if leaver else (), key=lambda s: s["date"])
        # After the day's payments: the set-off took the debt owed at the END of the refund day
        # (s.8.8e choice 30), so a bill collected that day is not met by it. Sorted before them, a
        # level leg's final bill collected on the refund day drew the set-off meant for its level
        # shortfall, and the page closed owing (SYN-2016-047g 131.29, -234 4.62, N29 replay).
        for so in leg_set_offs:
            events.append((so["date"], 3, {"set_off": so}))
        leg_credits = sorted((account_credits or {}).get(cid, ()), key=lambda a: a["date"])
        for ac in leg_credits:
            events.append((ac["date"], 1, {"account_credit": ac}))
        events.sort(key=lambda e: (e[0], e[1]))
        horizon = max(r["due_date"] for r in rows)
        # The walk runs to its last event, not its last due date: a DD due on a Sunday is collected
        # on the Monday (`paid_on`), and stopping at the due date dropped it (PROS-2020-0126g, due
        # Sun 22 Jun 2025). Only a DD's roll extends it: what else falls after the last due date is
        # left out as before. `horizon` stays the last due date for the bar and the closing below.
        last_event = max([horizon] + [e[0] for e in events if e[2].get("method") == DD_METHOD])

        outstanding: list[dict] = []  # oldest first; each {"row", "remaining"}
        asked: dict[tuple[str, str], float] = {}  # (commodity, bill month) -> what it asked
        # commodity -> the credit waiting on the account, oldest first, each sum [amount, the
        # credit_period_end it is listed under, its kind]. One pooled figure carried one label, so a
        # repayment's excess landing on a credit bill's remainder relabelled the remainder too, and
        # the page, which nets only "credit", lost it (SYN-2016-380, fd91027799).
        pool: dict[str, list[list]] = {}
        last_ack: date | None = None

        def _waiting(commodity: str) -> float:
            return round(sum(p[0] for p in pool.get(commodity, ())), 2)

        def _draw(commodity: str, upto: float, kinds: tuple = ("credit", "repayment", "set_off")
                  ) -> list[tuple[float, str, str]]:
            """Take up to `upto` of the waiting credit of `kinds`, oldest first, as (amount,
            period_end, kind)."""
            taken = []
            sums = [s for s in pool.get(commodity, []) if s[2] in kinds]
            while sums and upto > 0.005:
                take = round(min(sums[0][0], upto), 2)
                taken.append((take, sums[0][1], sums[0][2]))
                upto = round(upto - take, 2)
                sums[0][0] = round(sums[0][0] - take, 2)
                if sums[0][0] <= 0.005:
                    pool[commodity].remove(sums.pop(0))
            return taken

        def _key(row: dict) -> tuple[str, str, str]:
            return (cid, row["period_end"], row["commodity"])

        def _net(item: dict, when: date) -> None:
            for take, credit_period_end, kind in _draw(item["row"]["commodity"], item["remaining"]):
                item["remaining"] = round(item["remaining"] - take, 2)
                credited.setdefault(_key(item["row"]), []).append(
                    {"date": when, "amount_gbp": take, "credit_period_end": credit_period_end,
                     "kind": kind})
            if item["remaining"] <= 0 and item in outstanding:
                outstanding.remove(item)

        def _write_off(item: dict, when: date, leg: str, final_bill_on: date | None = None) -> None:
            r = item["row"]
            out[_key(r)] = {"date": when, "amount_gbp": item["remaining"], "leg": leg,
                            "outcome": r["outcome"], "method": r["method"],
                            "due_date": r["due_date"], "final_bill_on": final_bill_on}

        def _bar(until: date) -> None:
            for item in list(outstanding):
                barred_at = statute_barred_write_off_date(item["row"]["due_date"], last_ack)
                if barred_at <= until:
                    outstanding.remove(item)
                    _write_off(item, barred_at, LEG_STATUTE_BAR)

        leg_commodity = rows[0]["commodity"]
        posted: list[dict] = []
        set_off_paid_bills = 0.0  # what of the set-offs a later collected bill asked less by

        def _post_set_off(so: dict) -> None:
            """The other fuel's credit, set against this leg on the refund day (s.8.8e): it waits
            on the account like a credit, meeting what is outstanding oldest first, and a bill
            collected later asks its charges less what is left of it."""
            posted.append(so)
            pool.setdefault(leg_commodity, []).append(
                [round(so["amount_gbp"], 2), so["other_leg"], "set_off"])
            for item in [i for i in outstanding if i["row"]["commodity"] == leg_commodity]:
                _net(item, so["date"])

        posted_credits: list[dict] = []
        difference_at_start, last_collection_at_start = level.get(cid, (0.0, None))
        level_surplus_drawn = [0.0]  # of the level surplus, what a failed final's netted credit took

        def _post_account_credit(ac: dict, posted_credits=posted_credits, pool=pool,
                                 outstanding=outstanding, leg_commodity=leg_commodity,
                                 _net=_net) -> None:
            """A credit the company posted to the account outside a bill (a switching standard
            payment): it waits on the leg's own fuel and meets what is outstanding, oldest first."""
            posted_credits.append(ac)
            if ac["amount_gbp"] > 0:
                pool.setdefault(leg_commodity, []).append(
                    [round(ac["amount_gbp"], 2), ac["date"].isoformat(), "credit"])
            for item in [i for i in outstanding if i["row"]["commodity"] == leg_commodity]:
                _net(item, ac["date"])

        for when, kind, r in events:
            if when > last_event:
                break
            _bar(when)
            if kind == 1 and "account_credit" in r:
                _post_account_credit(r["account_credit"])
            elif kind == 0:
                item = {"row": r, "remaining": r["amount_gbp"]}
                outstanding.append(item)
                if _waiting(r["commodity"]) > 0:
                    _net(item, when)
                # A failed level final the world netted asked its face less that credit (SLC
                # 31H.12), but the level surplus that funded it is reconciled at the close and is not
                # in the pool: OCC-cede70b10116g's case opened at 92.50 where 8.96 was owed
                # (home_moves.md s.8.8a choice 37). Drawn from the surplus, added back at the close.
                short = round(min(r.get("credit_taken_gbp") or 0.0, r["amount_gbp"]) - sum(
                    x["amount_gbp"] for x in credited.get(_key(r), ())), 2)
                if on_level and short > 0.005 and level_surplus_drawn[0] < -difference_at_start:
                    take = round(min(short, item["remaining"],
                                     -difference_at_start - level_surplus_drawn[0]), 2)
                    if take > 0.005:
                        credited.setdefault(_key(r), []).append(
                            {"date": when, "amount_gbp": take, "kind": "credit",
                             "credit_period_end": last_collection_at_start.isoformat()})
                        item["remaining"] = round(item["remaining"] - take, 2)
                        level_surplus_drawn[0] = round(level_surplus_drawn[0] + take, 2)
                        if item["remaining"] <= 0:
                            outstanding.remove(item)
                # The bill asked its charges less the credit waiting when it was collected (SLC
                # 31H.12), and that is the cash the household's later settlement of it carries.
                asked[(r["commodity"], r["period_end"][:7])] = item["remaining"]
            elif kind == 3:
                _post_set_off(r["set_off"])
            elif kind == 1:
                c = r["commodity"]
                if -r["amount_gbp"] > 0:
                    pool.setdefault(c, []).append([round(-r["amount_gbp"], 2), r["period_end"],
                                                   "credit"])
                for item in [i for i in outstanding if i["row"]["commodity"] == c]:
                    _net(item, when)
            else:
                c = r["commodity"]
                if r["outcome"] == "success" and _waiting(c) > 0 and id(r) not in level_paid:
                    # The bill asks for what is owed (SLC 31H.12): its charges less the credit on
                    # the account, so the household pays the rest and the credit is used up
                    # (home_moves.md s.8.8a, choice 11). Credit waits only when nothing on this fuel
                    # is outstanding, so whether this restarts the clock cannot matter (choice 12).
                    # A level household's paid collection was its level amount in cash, which
                    # `difference` reconciles to the face, so it used no repayment the household
                    # sent beyond what was open: that waits for a later debt or the refund at
                    # close (OCC-3c914ee8cef5g's 16.55, drawn here, was never refunded).
                    drawn = _draw(c, r["amount_gbp"], ("credit", "set_off") if on_level
                                  else ("credit", "repayment", "set_off"))
                    # A final bill the world netted asked its face less that credit, whatever kind
                    # waits for it (SLC 31H.12). A level leg's repayment excess is not drawn above,
                    # so the page paid SYN-2016-244's 52.26 face and refunded the 26.71 the world
                    # had netted. Posted as credit: the bill asked less, so the page prints less.
                    short = round(min(r.get("credit_taken_gbp") or 0.0, r["amount_gbp"])
                                  - sum(t[0] for t in drawn), 2)
                    if on_level and short > 0.005:
                        drawn += [(t, pe, "credit") for t, pe, _k in _draw(c, short, ("repayment",))]
                    for take, credit_period_end, credit_kind in drawn:
                        credited.setdefault(_key(r), []).append(
                            {"date": when, "amount_gbp": take,
                             "credit_period_end": credit_period_end, "kind": credit_kind})
                        if credit_kind == "set_off":
                            set_off_paid_bills = round(set_off_paid_bills + take, 2)
                last_ack = when
                if r["outcome"] == "repayment":
                    left = r["amount_gbp"]
                    settles = (r["commodity"], r.get("settles_month"))
                    if on_level:
                        # A level household is asked its level amount, not the bill's face, and
                        # `level_collection_difference` leaves failed months out, so the walk
                        # adds up only if it credits the cash. At the face it credited 49.38 for
                        # OCC-1bb3be076448's 27.00 and 23.00 for OCC-3c914ee8cef5g's 39.55
                        # (78f82e4242: 130 rows over, 149 under). Excess waits as credit, below.
                        pass
                    elif settles in asked:
                        # A household settling a bill pays what the bill asked, which is the cash
                        # the triad crosses: its face less the credit netted when it was collected
                        # (debt_and_collections.md s.7.3). Not the face: SYN-2016-269 paid INV36009's
                        # 276.73 against the 190.78 asked. Not what a later credit left on it either:
                        # SYN-2016-380 paid its Sep 2019 bill's 84.32 in Sep 2021, after a 2020
                        # credit had cleared it, and the page netted 16.80 the desk still chased.
                        # A bill a waiting credit paid in full asked 0 (PROS-2016-0020g, SYN-2016-291).
                        # And never more than is still open on the contract: the household repays
                        # the balance it is told, so a bill other money already cleared has nothing
                        # left to settle (debt_and_collections.md s.7.3; 25 settlements carried
                        # GBP 1,497.46 over the open balance on fd91027799). The triad sends the same
                        # cash (`open_on_contract_gbp`).
                        left = min(asked[settles], round(sum(
                            i["remaining"] for i in outstanding
                            if i["row"]["commodity"] == r["commodity"]), 2))
                    for item in [i for i in outstanding if i["row"]["commodity"] == r["commodity"]]:
                        if left <= 0:
                            break
                        take = round(min(item["remaining"], left), 2)
                        item["remaining"] = round(item["remaining"] - take, 2)
                        left = round(left - take, 2)
                        credited.setdefault(_key(item["row"]), []).append(
                            {"date": when, "amount_gbp": take, "credit_period_end": r["period_end"],
                             "kind": "repayment"})
                        if item["remaining"] <= 0:
                            outstanding.remove(item)
                    if left > 0:
                        # A payment in excess of what is owed is credit on the account (SLC 27.16):
                        # a settlement dated before the engine opens the bill it settles met an
                        # empty list, and was dropped, so the P&L wrote off money the household
                        # had paid (PROS-2016-0263, GBP 215.97, 2026-10-15).
                        pool.setdefault(r["commodity"], []).append([left, r["period_end"],
                                                                    "repayment"])
        # A set-off dated after the walk's last event meets what is still outstanding at close.
        for so in leg_set_offs:
            if not any(so is p for p in posted):
                _post_set_off(so)
        for ac in leg_credits:
            if not any(ac is p for p in posted_credits):
                _post_account_credit(ac)
        _bar(horizon)
        difference, last_collection = level.get(cid, (0.0, None))
        # What a failed final drew of the surplus is no longer surplus (s.8.8a choice 37).
        difference = round(difference + level_surplus_drawn[0], 2)
        # A level leaver's final bill that asked the scheme's debit and was collected paid it, so
        # the debit is no longer a standing debt (home_moves.md s.8.8f choices 26-27).
        debit_paid = (round(sum(r.get("debit_paid_gbp") or 0.0 for r in rows), 2)
                      if leaver and on_level else 0.0)
        closing = round(sum(i["remaining"] for i in outstanding)
                        - sum(_waiting(c) for c in pool) + difference - debit_paid, 2)
        if leaver and on_level and closing < 0 and last_collection is not None:
            # A level leaver's bills after its last level collection, the final bill among them, were
            # collected at their face beside the credit the schedule left, and the close then refunded
            # that credit whole: SYN-2016-369 was refunded 303.65 and its 8.95 final bill collected
            # the next day (187 of 238 refunds on 068b5e3cc8). A bill asks its charges less the credit
            # on the account (SLC 31H.12), and the final bill states the one balance (SLC 27.17), so
            # the credit meets those bills first, oldest first, and only the rest is refunded
            # (home_moves.md s.8.8c, A). Listed as "credit", so the page prints the smaller payment.
            # The final bill only (s.8.8c choice 14): a bill raised while the leg was still supplied
            # asked its face, which the world collected, and the credit waits (choice 17).
            # SYN-2016-142g left level DD on supply in Oct 2019, paid on receipt for a year, and the
            # walk spent its surplus on three bills the household paid in cash (LEVEL_DD map s.9.6).
            final_bill = max((r["period_end"] for r in rows
                              if r["outcome"] in ("success", "failed", "dispute", "credit")),
                             default=None)
            for r in sorted((r for r in rows if r["outcome"] == "success" and id(r) not in level_paid
                             and r["due_date"] > last_collection
                             and r["period_end"] == final_bill),
                            key=lambda r: r["period_end"]):
                if closing >= -0.005:
                    break
                used = round(sum(x["amount_gbp"] for x in credited.get(_key(r), ())), 2)
                take = round(min(-closing, r["amount_gbp"] - used), 2)
                if take <= 0.005:
                    continue
                credited.setdefault(_key(r), []).append(
                    {"date": paid_on(r["due_date"], r["days_late"], r.get("method")),
                     "amount_gbp": take, "credit_period_end": last_collection.isoformat(),
                     "kind": "credit"})
                closing = round(closing + take, 2)
        if leaver and closing_out is not None:
            # The balance at close BEFORE the set-off, as the refund log reads it. A set-off a later
            # collected bill took never reached the balance: that bill's cash fell by it instead.
            closing_out[cid] = round(closing + sum(so["amount_gbp"] for so in posted)
                                     - set_off_paid_bills, 2)
        if leaver and later_cash_out is not None:
            for r in rows:
                if r["outcome"] == "success" and id(r) not in level_paid:
                    cash = round(r["amount_gbp"] - sum(
                        x["amount_gbp"] for x in credited.get(_key(r), ())), 2)
                    if cash > 0.005:
                        later_cash_out.setdefault(cid, []).append(
                            (bill_issue_date(cid, r["period_end"]),
                             paid_on(r["due_date"], r["days_late"], r.get("method")), cash))
        if leaver and money_in_out is not None and closing < 0:
            # The closing credit counts every payment the leg will make, but a refund dated from the
            # final bill paid it before some of that money came: SYN-2016-244 was refunded 42.14 on
            # 15 Jan 2018 while its 77.82 final bill was paid on 21 Jan, and PROS-2019-0318 111.33
            # before its 24.65 part payment (12 of 176 on 068b5e3cc8). A credit is payments in excess
            # of the charges (SLC 27.16), so it exists once the money does (home_moves.md s.8.8d).
            # A credit bill is not money in: it posts when it is issued, by the final bill, though its
            # row falls due later (PROS-2017-0351's -827.68 of 22 Nov 2024 is due 7 Dec).
            arrived = []
            for r in rows:
                # A repayment is money in on its cash day (`credit_period_end`), not the later day the
                # walk nets it against a bill: SYN-2016-139's 11.52 arrived 7 May 2021 and was netted
                # against its Apr 2022 return, and the netting day started its reg 6D clock a year late
                # (REPAYMENT_POSTING_AREA_MAP s.1 S6b; 24 of 66 money-in days). The page dates it so too.
                arrived.extend(date.fromisoformat(x["credit_period_end"])
                               for x in credited.get(_key(r), ()) if x["kind"] == "repayment")
                if r["outcome"] == "success" and id(r) not in level_paid:
                    # A level-paid bill's cash is its level collection, which `last_collection`
                    # already dates: SYN-2016-369's July bill falls due 15 Aug, the bank paid 12 Jul.
                    netted = sum(x["amount_gbp"] for x in credited.get(_key(r), ())
                                 if x["kind"] == "credit")
                    if r["amount_gbp"] - netted > 0.005:
                        arrived.append(paid_on(r["due_date"], r["days_late"], r.get("method")))
                elif r["outcome"] == "success":
                    continue
                elif r["outcome"] == "repayment" and r["due_date"] <= last_event:
                    arrived.append(r["due_date"])
                elif (r.get("part_paid_gbp") or 0) > 0.005:
                    arrived.append(r["due_date"])
            if arrived:
                money_in_out[cid] = max(arrived)
        if leaver and last_collection_out is not None and last_collection is not None:
            last_collection_out[cid] = last_collection
        if leaver:
            # The company's own write-off date, a year after the final bill was issued: the date
            # the desk writes the same balance off on (debt_and_collections.md s.7.3).
            final_bill = bill_issued_for(horizon)
            closed_on = closed_account_write_off_date(final_bill)
            # How much of each outstanding bill is written off is the company's (s.8.8b choice 4,
            # `closing_write_off_by_bill`): a level leaver's one balance goes over, off a level
            # schedule nothing does (KNIFE3, 2026-11-19).
            for i, amount in closing_write_off_by_bill(
                    [item["remaining"] for item in outstanding],
                    closing if cid in level else None):
                if i is None:
                    # The level shortfall no open bill holds: written off and placed with the final
                    # bill, under a key no bill has (EH-M3: 434.66 of OCC-00909e50a521's 518.02 had
                    # been written off by the desk and never placed). Named limit: it reads the
                    # final bill's age at close, 0 days, though the shortfall built up over months.
                    final_row = max(rows, key=lambda r: r["period_end"])
                    key = (cid, final_row["period_end"] + LEVEL_SHORTFALL_KEY, final_row["commodity"])
                    out[key] = {"date": closed_on, "amount_gbp": amount, "leg": LEG_CLOSE,
                                "outcome": final_row["outcome"], "method": final_row["method"],
                                "due_date": final_row["due_date"], "final_bill_on": final_bill}
                    continue
                outstanding[i]["remaining"] = amount
                _write_off(outstanding[i], closed_on, LEG_CLOSE, final_bill)
    return out, credited


def open_on_contract_gbp(rows: list[dict], through: date) -> float:
    """What is still owed on one leg's contract at the end of `through`, by the walk the book is
    settled with (`balance_settlement_from_outcomes`), over that leg's rows in its shape whose event
    falls on or before that day. Never negative: a contract in credit owes nothing.

    The world's triad sizes a household's later settlement with it, so the cash the household sends
    and the engine's price of that settlement are one walk, not two that can drift."""
    def _on(r: dict) -> date:
        if r["outcome"] == "success":
            return paid_on(r["due_date"], r["days_late"], r.get("method"))
        return r["due_date"]
    upto = [r for r in rows if _on(r) <= through]
    if not upto:
        return 0.0
    closing: dict[str, float] = {}
    cid = upto[0]["customer_id"]
    balance_settlement_from_outcomes(upto, {cid}, closing)
    return max(0.0, closing.get(cid, 0.0))


def balance_write_offs_from_outcomes(resolved: list[dict], churned_ids: set[str]
                                     ) -> dict[tuple[str, str, str], dict]:
    """The write-off half of `balance_settlement_from_outcomes`."""
    return balance_settlement_from_outcomes(resolved, churned_ids)[0]


def resolved_settlement(bills: list[dict], behavioral: dict, churned_ids: set[str],
                        seed: int = 42, *, level_dd_collections: dict | None = None,
                        repayments_out: list | None = None,
                        set_offs: dict[str, list[dict]] | None = None,
                        account_credits: dict[str, list[dict]] | None = None
                        ) -> tuple[dict[tuple[str, str, str], dict],
                                                 dict[tuple[str, str, str], dict],
                                                 dict[tuple[str, str, str], list[dict]]]:
    """``(outcomes, write_offs, credits_applied)``: each issued bill's resolved row keyed
    ``(customer_id, period_end, commodity)``, plus `balance_settlement`'s two maps.

    `tools.generate_billing_ledger` reads a bill's outcome, method, lateness and owed amount from
    ``outcomes`` rather than drawing them again. Its own draw could not see the world's payment
    truth, so a bill the P&L wrote off read as paid on the ledger, and the reverse (2026-10-15).
    A bill with no row is wholly the occupier's or the owner's (B7), so no named payer is asked.
    ``repayments_out``, if given, takes the household repayment rows the walk was fed, at their cash.
    """
    # Only the bills the supplier issues: a bill its pre-bill gate holds never reached the customer,
    # so it cannot fail and a held credit was never given. The ledger runs the same gate.
    from company.interfaces.bill_assembly import issued_bills
    resolved = _resolve_bills(issued_bills(bills), behavioral, seed)
    outcomes = {(r["customer_id"], r["period_end"], r["commodity"]): r
                for r in resolved if r["outcome"] != "repayment"}
    if repayments_out is not None:
        repayments_out.extend(r for r in resolved if r["outcome"] == "repayment")
    return (outcomes, *balance_settlement_from_outcomes(
        resolved, churned_ids, level_dd_collections=level_dd_collections, set_offs=set_offs,
        account_credits=account_credits))


def balance_settlement(bills: list[dict], behavioral: dict, churned_ids: set[str],
                       seed: int = 42, *, level_dd_collections: dict | None = None,
                       set_offs: dict[str, list[dict]] | None = None,
                       account_credits: dict[str, list[dict]] | None = None
                       ) -> tuple[dict[tuple[str, str, str], dict],
                                                dict[tuple[str, str, str], list[dict]]]:
    """Every written-off case in the book and every credit netted against a case, under the
    balance-at-close rule."""
    return resolved_settlement(bills, behavioral, churned_ids, seed,
                               level_dd_collections=level_dd_collections, set_offs=set_offs,
                               account_credits=account_credits)[1:]


def balance_write_offs(bills: list[dict], behavioral: dict, churned_ids: set[str],
                       seed: int = 42, *, level_dd_collections: dict | None = None,
                       set_offs: dict[str, list[dict]] | None = None,
                       account_credits: dict[str, list[dict]] | None = None
                       ) -> dict[tuple[str, str, str], dict]:
    """Every written-off case in the book, under the balance-at-close rule, net of credits.

    The single source every consumer reads: `compute_emergent_bad_debt` (the P&L),
    `compute_debt_recovery` (post-close proceeds) and, through `balance_settlement`,
    `tools.generate_billing_ledger` (the household's arrears history). None of them re-derives the
    balance, which is what keeps the ledger and the P&L agreeing by construction.
    """
    return balance_settlement(bills, behavioral, churned_ids, seed,
                              level_dd_collections=level_dd_collections, set_offs=set_offs,
                              account_credits=account_credits)[0]


def emergent_bad_debt_lines(bills: list[dict], behavioral: dict, churned_ids: set[str],
                            seed: int = 42, closing_out: dict[str, float] | None = None,
                            *, level_dd_collections: dict | None = None,
                            last_collection_out: dict | None = None,
                            money_in_out: dict | None = None,
                            set_offs: dict[str, list[dict]] | None = None,
                            later_cash_out: dict | None = None,
                            account_credits: dict[str, list[dict]] | None = None
                            ) -> dict[str, dict[tuple[str, int], float]]:
    """`compute_emergent_bad_debt`'s charge, kept apart by LINE: the write-off at close, the
    statute-barred write-off, and leg 4b's stayer provision (empty while leg 4b is off). Each is
    keyed (customer_id, year) exactly as the sum is, so a reader can say which rule a household's
    bad debt came from -- the question the C1 bracket could not answer for PROS-2016-0098.

    `"total"` is the sum, accumulated in the order and with the per-step rounding the charge has
    always used; re-adding the lines in another order can move a key by a penny.

    ``closing_out`` takes each leaver's closing balance from the same walk
    (`balance_settlement_from_outcomes`).
    """
    from company.interfaces.bill_assembly import issued_bills
    resolved = _resolve_bills(issued_bills(bills), behavioral, seed)
    written_off, credited = balance_settlement_from_outcomes(
        resolved, churned_ids, closing_out, level_dd_collections=level_dd_collections,
        last_collection_out=last_collection_out, money_in_out=money_in_out, set_offs=set_offs,
        later_cash_out=later_cash_out, account_credits=account_credits)
    lines: dict[str, dict[tuple[str, int], float]] = {
        LEG_CLOSE: {}, LEG_STATUTE_BAR: {}, "stayer_provision": {}, "total": {}}
    total = lines["total"]
    for (cid, _pe, _c), wo in sorted(written_off.items()):
        key = (cid, wo["date"].year)
        line = lines[wo["leg"]]
        line[key] = round(line.get(key, 0.0) + wo["amount_gbp"], 2)
        total[key] = round(total.get(key, 0.0) + wo["amount_gbp"], 2)
    bucket = stayer_failed_dd_bucket()
    if bucket is not None:
        charges = stayer_provision_charges(resolved, churned_ids, written_off, credited, bucket)
        print(f"  [leg 4b] stayer provision ON, C1 bucket={bucket}: "
              f"GBP {sum(charges.values()):,.2f} over {len({c for c, _ in charges})} stayer(s)")
        lines["stayer_provision"] = dict(charges)
        for key, charge in charges.items():
            total[key] = round(total.get(key, 0.0) + charge, 2)
    return lines


def compute_emergent_bad_debt(bills: list[dict], behavioral: dict, churned_ids: set[str],
                               seed: int = 42, *, set_offs: dict[str, list[dict]] | None = None,
                               level_dd_collections: dict | None = None
                               ) -> dict[tuple[str, int], float]:
    """GBP written off, keyed by (customer_id, write_off_year); the apply step books a key dated
    after the account's last year in that year (`_row_for`). Its basis is `BAD_DEBT_BASIS`:
    no stayer provision -- unless `stayer_failed_dd_bucket()` names a C1 bucket, when
    leg 4b's stayer provision charge is added on the same keys.
    """
    return emergent_bad_debt_lines(bills, behavioral, churned_ids, seed, set_offs=set_offs,
                                   level_dd_collections=level_dd_collections)["total"]


def _row_for(key: tuple[str, int], last_index_by_cy: dict[tuple[str, int], int]) -> int | None:
    """The record a (customer, year) figure books on. A figure dated after the account's last
    settlement year -- a write-off at a final bill due in January, a recovery months after close
    -- books on the account's last record rather than being dropped. Dropping it was silent, and
    the balance-at-close rule dates 18% of leaver write-offs there
    (`docs/staging/records/SEAT_RESULT_THE_BALANCE_AT_CLOSE_WRITE_OFF_RULE_RUN_ALONE_2026-09-27.md`).
    """
    idx = last_index_by_cy.get(key)
    if idx is not None:
        return idx
    later = [(y, i) for (c, y), i in last_index_by_cy.items() if c == key[0]]
    if later:
        last_year, last_idx = max(later)
        if key[1] > last_year:
            return last_idx
    return None


def apply_emergent_bad_debt(all_records: list[dict], emergent_by_customer_year: dict[tuple[str, int], float]) -> None:
    """Replace the flat-rate `bad_debt_gbp` already baked into `all_records`
    (by `simulation.run_phase2b`'s real-time settlement loop) with the real
    emergent figure from `compute_emergent_bad_debt`, then carry the resulting
    net_margin_gbp delta forward through every later record's cumulative
    `treasury_cash_balance_gbp`. Mutates `all_records` in place.

    Applies each customer-year's correction as a delta on top of whatever
    treasury balance was already recorded, rather than re-deriving the
    portfolio's starting treasury -- that keeps this module decoupled from
    `simulation.run_phase2b`'s constants and correct regardless of exactly
    how `all_records` was accumulated.
    """
    old_by_cy: dict[tuple[str, int], float] = {}
    last_index_by_cy: dict[tuple[str, int], int] = {}
    for i, rec in enumerate(all_records):
        key = (rec["customer_id"], int(rec["settlement_date"][:4]))
        old_by_cy[key] = old_by_cy.get(key, 0.0) + rec.get("bad_debt_gbp", 0.0)
        last_index_by_cy[key] = i

    delta_at_index: dict[int, float] = {}
    for key in set(old_by_cy) | set(emergent_by_customer_year):
        delta = emergent_by_customer_year.get(key, 0.0) - old_by_cy.get(key, 0.0)
        if abs(delta) < 1e-9:
            continue
        idx = _row_for(key, last_index_by_cy)
        if idx is None:
            continue
        delta_at_index[idx] = delta_at_index.get(idx, 0.0) + delta

    cumulative_correction = 0.0
    for i, rec in enumerate(all_records):
        delta = delta_at_index.get(i)
        if delta is not None:
            rec["bad_debt_gbp"] = round(rec.get("bad_debt_gbp", 0.0) + delta, 6)
            rec["net_margin_gbp"] = round(rec["net_margin_gbp"] - delta, 6)
            cumulative_correction -= delta
        if cumulative_correction != 0.0 and "treasury_cash_balance_gbp" in rec:
            rec["treasury_cash_balance_gbp"] = round(rec["treasury_cash_balance_gbp"] + cumulative_correction, 2)



def compute_debt_recovery(bills: list[dict], behavioral: dict, churned_ids: set[str],
                           seed: int = 42, *, level_dd_collections: dict | None = None,
                           set_offs: dict[str, list[dict]] | None = None,
                           account_credits: dict[str, list[dict]] | None = None
                           ) -> dict[tuple[str, int], float]:
    """Post-close DCA-recovered / debt-sale proceeds on the same written-off cases
    `compute_emergent_bad_debt` books, keyed by (customer_id, year of the RECOVERED/SOLD stage).

    Only the close leg is placed with a collector. A statute-barred balance cannot be enforced,
    so it is written off with no recovery stage. Whether it is sold or worked is the supplier's
    choice (`sells_written_off_debt`); no household label is read.
    """
    result: dict[tuple[str, int], float] = {}
    for (cid, _pe, _c), wo in sorted(balance_write_offs(
            bills, behavioral, churned_ids, seed,
            level_dd_collections=level_dd_collections, set_offs=set_offs,
            account_credits=account_credits).items()):
        if wo["leg"] != LEG_CLOSE:
            continue
        terminal = _post_writeoff_stages(wo["amount_gbp"], wo["date"],
                                         age_at_close_days=age_at_close_days(wo))[-1]
        key = (cid, int(terminal["date"][:4]))
        result[key] = round(result.get(key, 0.0) + terminal["amount_gbp"], 2)
    return result


def apply_debt_recovery(all_records: list[dict], recovery_by_customer_year: dict[tuple[str, int], float]) -> None:
    """Apply real DCA-recovered / debt-sale proceeds (compute_debt_recovery())
    as a REDUCTION to `bad_debt_gbp` and a matching INCREASE to
    `net_margin_gbp`, on the last matching record for that customer-year,
    carrying the correction forward through `treasury_cash_balance_gbp` --
    same structural pattern as apply_emergent_bad_debt(), opposite sign.

    Unlike apply_emergent_bad_debt() (which replaces an existing flat-rate
    bad_debt_gbp already baked into all_records with a new emergent figure,
    so the delta is new-minus-old), recovery has no pre-existing baseline to
    replace -- it is a pure addition on top of whatever bad debt is already
    recorded, so the delta applied here is simply the recovered amount
    itself. Cash recovered increases treasury (opposite of the bad-debt
    case, where more bad debt reduces it).
    """
    last_index_by_cy: dict[tuple[str, int], int] = {}
    for i, rec in enumerate(all_records):
        key = (rec["customer_id"], int(rec["settlement_date"][:4]))
        last_index_by_cy[key] = i

    delta_at_index: dict[int, float] = {}
    for key, delta in recovery_by_customer_year.items():
        if abs(delta) < 1e-9:
            continue
        idx = _row_for(key, last_index_by_cy)
        if idx is None:
            continue
        delta_at_index[idx] = delta_at_index.get(idx, 0.0) + delta

    cumulative_correction = 0.0
    for i, rec in enumerate(all_records):
        delta = delta_at_index.get(i)
        if delta is not None:
            rec["bad_debt_gbp"] = round(rec.get("bad_debt_gbp", 0.0) - delta, 6)
            rec["net_margin_gbp"] = round(rec["net_margin_gbp"] + delta, 6)
            cumulative_correction += delta
        if cumulative_correction != 0.0 and "treasury_cash_balance_gbp" in rec:
            rec["treasury_cash_balance_gbp"] = round(rec["treasury_cash_balance_gbp"] + cumulative_correction, 2)


#: The per-customer arrears lines `book_arrears_lines` returns, in the order the identity reads.
ARREARS_LINE_KEYS = (
    "pre_4c_net_gbp", "placeholder_bad_debt_released_gbp", "write_off_at_close_gbp",
    "write_off_statute_barred_gbp", "stayer_provision_gbp", "line_rounding_gbp",
    "unbooked_bad_debt_gbp", "dca_recovery_gbp", "unbooked_recovery_gbp",
)


def book_arrears_lines(all_records: list[dict], lines: dict[str, dict[tuple[str, int], float]],
                       recovery_by_customer_year: dict[tuple[str, int], float]
                       ) -> dict[str, dict[str, float]]:
    """Book the arrears engine onto `all_records` (`apply_emergent_bad_debt` then
    `apply_debt_recovery`, unchanged) and return, per customer, the lines that took each
    record's net from the settlement loop's figure to the booked one:

        net = pre_4c_net + placeholder_released
              - (write_off_at_close + write_off_statute_barred + stayer_provision
                 + line_rounding - unbooked_bad_debt)
              + (dca_recovery - unbooked_recovery)

    `unbooked_*` is a figure keyed to a year `_row_for` finds no record for, which the apply
    step drops; it is carried so the drop is visible rather than a gap. `line_rounding` is the
    engine's total less the sum of its lines -- the lines are rounded per line, the total in the
    charge's own order.
    """
    out: dict[str, dict[str, float]] = {}
    last_index_by_cy: dict[tuple[str, int], int] = {}

    def row(cid: str) -> dict[str, float]:
        return out.setdefault(cid, dict.fromkeys(ARREARS_LINE_KEYS, 0.0))

    for i, rec in enumerate(all_records):
        r = row(rec["customer_id"])
        r["pre_4c_net_gbp"] += rec["net_margin_gbp"]
        r["placeholder_bad_debt_released_gbp"] += rec.get("bad_debt_gbp", 0.0)
        last_index_by_cy[(rec["customer_id"], int(rec["settlement_date"][:4]))] = i

    for name, field in ((LEG_CLOSE, "write_off_at_close_gbp"),
                        (LEG_STATUTE_BAR, "write_off_statute_barred_gbp"),
                        ("stayer_provision", "stayer_provision_gbp")):
        for (cid, _y), gbp in lines[name].items():
            row(cid)[field] += gbp
    for key, gbp in lines["total"].items():
        r = row(key[0])
        r["line_rounding_gbp"] += gbp
        if _row_for(key, last_index_by_cy) is None:
            r["unbooked_bad_debt_gbp"] += gbp
    for key, gbp in recovery_by_customer_year.items():
        r = row(key[0])
        r["dca_recovery_gbp"] += gbp
        if _row_for(key, last_index_by_cy) is None:
            r["unbooked_recovery_gbp"] += gbp
    for r in out.values():
        r["line_rounding_gbp"] -= (r["write_off_at_close_gbp"] + r["write_off_statute_barred_gbp"]
                                   + r["stayer_provision_gbp"])

    apply_emergent_bad_debt(all_records, lines["total"])
    apply_debt_recovery(all_records, recovery_by_customer_year)
    return {cid: {k: round(v, 6) for k, v in r.items()} for cid, r in out.items()}

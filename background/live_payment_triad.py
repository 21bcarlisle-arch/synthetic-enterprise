"""LIVE per-run wiring of the W2_11 <-> D5 payment coupled triad.

This is the L3-escalation of the payment triad: the SAME belief-vs-truth flow
already built + tested OFFLINE in `tools/couple_w2_11_d5.py` (a frozen synthetic
population), run LIVE inside `simulation/run_phase2b.py` over the real run
population, once per run, writing the measured gap into the coupled gap ledger.

THE COUPLED LOOP, LIVE (COUPLED_TRIAD_DESIGN.md 1.3):

  1. SIM depth   -- `simulation.payment_behaviour_source.generate_payment_event`
                    is the CANONICAL payment TRUTH for each (customer, period).
                    run_phase2b's old `payment_timing.generate_payment_record`
                    path is REPLACED by this event; the analytics dict the run
                    still needs (`PaymentBehaviourAnalytics.record_payment`) is
                    DERIVED from this one event, so there is exactly ONE payment
                    reality per customer/period (never two generators drawing
                    conflicting results).
  2. COMPANY copes -- that truth crosses the W4_4 seam
                    (`simulation.payment_seam_adapter.emit_wall_responses`) into
                    `WallResponse`s -- the ONLY thing the company ever sees --
                    and `company.billing.payment_observation_consumer` turns the
                    stream into belief. The consumer NEVER receives the
                    `PaymentEvent` (epistemic wall; proven by the D5 module's own
                    AST import-freedom test and the offline
                    `test_consumer_never_receives_theta`).
  3. HARNESS measures -- at run end this module scores the belief-vs-truth GAP
                    using `tools.couple_w2_11_d5.score_triad` (the SAME scorer
                    the offline harness uses -- no bespoke live metric, R15
                    independence) and writes the DETECTION headline into
                    `docs/observability/coupled_gap_ledger.json` via
                    `background.gap_metric.write_gap_entry`.

WHY THIS MODULE LIVES IN background/ (NOT company/ or saas/): it is HARNESS
code -- the one place permitted to hold the hidden SIM truth (`PaymentEvent` /
`PeriodRecord`) and the company's observable-only belief (the consumer) side by
side to compute the gap (design 1.3). background/ is exempt from the epistemic
verifier's company/saas import scan for exactly this reason, identical to
`tools/couple_w2_11_d5.py`. The company-side consumer it drives still sees ONLY
`WallResponse`s -- the wall is intact.

DETERMINISM (C-S2): `period_index` is derived deterministically from the
billing month (`year*12 + (month-1)`), never from iteration order, so the
per-customer/per-period substream draw in `generate_payment_event` is
reproducible run-to-run. This module makes no clock/random draw of its own;
`measured_at`/`run_git_commit` are gathered by the caller-facing helper only at
write time and passed straight through to `write_gap_entry` (which never calls a
clock).

THE AMBIGUOUS-REMITTANCE COUNTERFACTUAL (atom D8, 2026-08-09). This module
carries a SECOND, shadow company -- an identical `LedgerBook` +
`PaymentObservationConsumer` fed the identical wall responses with ONE field
changed: every credit carries its invoice remittance reference. The WORLD is
held literally fixed (same events, same failures, same clearing dates, same
ARUDD lag draws -- the adapter's substream is keyed on `(customer_id,
period_index)` alone, so re-emitting the same event cannot move a date); the
only difference is whether the cash is ATTRIBUTABLE when it lands. The
DIFFERENCE between the two companies' measures is therefore what the
ambiguous-remittance channel costs, measured rather than argued. See
`attribute_to_ambiguous_remittance` for the guards that keep it a
counterfactual rather than a second world, and `_attribution_discrimination`
(atom D17) for why the fact that it explains 100% of every measure is a
statement about the OBSERVATION CHANNEL and not a pass mark for the
subtraction -- the thing that actually tests the subtraction is an injected
belief error no invoice reference can cure.

RECENCY-WINDOW NOTE (reshaped 2026-12-01, atom D27, FRAME s31): the consumers are
constructed with the ORGAN's own `dd_failure_window_days`
(`organ_default_failure_window_days()`), so the belief figures published are the shipped
company's. Until then they were built at a run-spanning 6000 days, which made the published
belief the figure of a company that never forgets a failed collection -- exactly the defect D27
names. The DETECTION headline reads `snapshot().recent_dd_failures`, which is not
window-limited, so it does not move. The never-forgets company is still measured, as the
reference each belief figure's `recency_contribution` is subtracted from: the same consumer
re-read at a window that covers the book's oldest observed failure
(`tools.couple_w2_11_d5.consumer_read_at_window`). Nothing in a run acts on
`arrears_risk_belief`, so that re-read IS the never-forgets company on this run, with no second
build.
"""
from __future__ import annotations

import bisect
import dataclasses
import heapq
from datetime import date, datetime, time, timedelta, timezone
from typing import Callable, List, Optional

import simulation.contact_response as early_contact
import simulation.household_budget as household_budget
import simulation.world_payment_truth as world_payment_truth
from background.gap_metric import (
    GapResult,
    format_ageing_summary,
    format_belief_summary,
    write_gap_entry,
)
from background.gap_metric import (
    format_detection_summary as _format_detection_summary,
)
from company.billing.account_ledger import (
    LedgerBook,
    LedgerEvent,
    LedgerEventType,
)
from company.billing.payment_observation_consumer import (
    DEFAULT_RECONCILIATION_GRACE_DAYS,
    HandOverAssessment,
    PaymentObservationConsumer,
    observed_cash_event_id,
)
from company.interfaces.bill_assembly import barred_at_charge_recovery
from company.interfaces.collection_submission import encode_collection_request
from company.interfaces.dd_review_outcome import billing_account_of
from company.interfaces.sim_interface import LiveSimInterface
from interface.contracts.payment_observable_seam import (
    COLLECTION_REQUEST_TYPE,
    CollectionRequest,
    PaymentRail,
)
from interface.contracts.payment_observable_seam import (
    SCHEMA_VERSION as SEAM_SCHEMA_VERSION,
)
from interface.contracts.wall_envelope import WallRequest
from simulation.arrears_engine import (
    PAY_ON_RECEIPT_METHOD,
    _post_writeoff_stages,
    mover_final_bill_outcome,
    open_on_contract_gbp,
)
from simulation.dd_shock_response import failure_table as dd_failure_table
from simulation.debt_respite_draw import MoratoriumDrawer
from simulation.household import household_of
from simulation.payment_behaviour_source import (
    ARREARS_REPAYMENT,
    CANCELLED_OTHER,
    CARD,
    DIRECT_DEBIT,
    INSUFFICIENT_FUNDS,
    PREPAYMENT,
    PaymentEvent,
    generate_payment_event,
    generate_payment_method,
    later_settlement_date,
)
from simulation.payment_seam_adapter import (
    MandateNotificationStream,
    SeamAdapterInput,
    decode_collection_request,
    emit_input_reports,
    emit_wire_interim,
    emit_wire_notification,
    emit_wire_responses,
    mandate_ref_for,
)
from simulation.plan_offer_response import HouseholdPlanBook
from simulation.segment_vocabulary import RESIDENTIAL, normalise_segment
from tools.couple_w2_11_d5 import (
    AS_OF_BUFFER_DAYS,
    BELIEF_FLOOR_DIMENSIONS,
    PAYMENT_TERMS_DAYS,
    TWIN_ATOM_ID,
    WORLD_ATOM_ID,
    PeriodRecord,
    _is_undefined_reading,
    consumer_read_at_window,
    detection_cell_measurements,
    format_detection_latency_summary,
    never_forgets_drift_days,
    organ_default_failure_window_days,
    score_triad,
)

# D5's debit half (home_moves.md s.8.8f choices 26-27; LEVEL_DD_AREA_MAP.md D5): a level leaver's
# final bill is the closing demand, so it asks its face plus the leg's debit on the supplier's own
# ledger, less what SLC 21BA bars at that bill, collected by the existing mandate. ON since 17 Nov 2026,
# once the page (`simulation.arrears_engine.balance_settlement_from_outcomes`) and the runner's
# `_left_level_owed` read the same ask. REVERSE: False, and every final bill asks its face only.
FINAL_BILL_ASKS_THE_LEVEL_DEBIT = True

# The window the census test reads as "a company that never forgets" on any 2016-2025 book
# (~3650 days). No longer the live company's: the live triad is built at the organ's own window
# and reaches its never-forgets reference from the book's oldest failure (module docstring).
_RUN_SPANNING_WINDOW_DAYS = 6000

# ---------------------------------------------------------------------------
# CAVEATS TRAVEL WITH THE ENTRY THAT IS WRITTEN, NOT WITH THE DIMENSION THEY
# WERE ATTACHED TO (2026-08-18, WORKER_FINDING_THE_SCORED_COMPANY_CLAUSE_IS_
# BLIND_TO_THE_COMPANY_IT_NAMES, leg 2)
#
# `score_triad` attaches `belief_resolution_caveat` and
# `scenario_constant_census_caveat` to the BELIEF dimension's `components`,
# under a comment stating the D22 rationale out loud: the ledger writer, the
# live wiring and the dashboard read `components` and never read `note`, so a
# limit only the prose carries is one the machine strips off.
#
# They were attached to an object this file never writes. `measure_and_write`
# writes the DETECTION dimension alone and splices the belief NUMBER in as a
# formatted string, so on the live path -- the only path with a public reader --
# the belief figure reached `coupled_gap_ledger.json` with none of the
# resolution apparatus two atoms were built to attach to it. Measured on the
# published artefact at 0a3113dfe: 19 component keys, neither caveat among
# them, while the detection-side caveats (`recon_saturation_caveat`,
# `drift_resolution_caveat`) were all present. The ledger was not dropping
# caveats; it was publishing the ones fastened to the written object.
#
# The lift below is deliberately GENERIC rather than a two-key copy: the defect
# class is "a caveat attached to a dimension nobody writes", and naming the two
# known instances would leave the next one to be found by an Expert Hour
# reading the JSON. `check_every_caveat_is_published` is the control, and it
# fails on exactly that.
CAVEAT_COMPONENT_SUFFIX = "_caveat"
_PUBLISHED_CAVEAT_KEY = "dimension_caveats"

# WHICH DIMENSIONS' CAVEATS ARE LIFTED, AND WHY THIS IS NOT "ALL OF THEM"
# (2026-08-18, measured, not preferred).
#
# The first build of this lift was generic over EVERY dimension, on the good
# argument that a hand-typed list cannot see tomorrow's caveat. The gate caught
# what that costs, and it is exactly the defect atom D36 exists to have fixed:
# `ageing.ordinal_direction_caveat` renders the ageing figure at SIX decimals.
# While nobody published it, D36's ruling was that a 6dp site nobody is handed
# does not set that figure's reading precision, so the register declares 3dp
# and every resolution floor derived from it is a 3dp floor. Publishing that
# caveat HANDS the reader the 6dp render, which would move `ageing`'s declared
# precision and cascade into floors this finding never measured -- a published
# resolution claim changed as a side effect of a caveat repair.
#
# So the set is DECLARED, in one place, with that reason beside it. Inside a
# declared dimension the lift stays generic by suffix, which is the half of the
# genericity the finding's class actually needs (both instances were belief
# caveats, and the next belief caveat is caught without anyone naming it).
# Adding a dimension here is a conscious act that must also re-measure
# `PUBLISHED_GAP_CONSUMERS` -- which is the point, not an oversight.
CAVEAT_LIFT_DIMENSIONS = ("belief", "belief_population_mix")


def caveats_by_dimension(result: dict) -> dict:
    """Every `*_caveat` component carried by each dimension in
    `CAVEAT_LIFT_DIMENSIONS`, keyed by dimension name.

    Derived by SUFFIX within each declared dimension, never from a list of the
    caveats this file happens to know about -- a hand-typed caveat list is the
    thing that cannot see the caveat added tomorrow."""
    out: dict = {}
    for name, dim in sorted(result.items()):
        if name not in CAVEAT_LIFT_DIMENSIONS:
            continue
        components = getattr(dim, "components", None)
        if not isinstance(components, dict):
            continue
        found = {k: v for k, v in sorted(components.items())
                 if k.endswith(CAVEAT_COMPONENT_SUFFIX)}
        if found:
            out[name] = found
    return out


def check_every_caveat_is_published(result: dict,
                                    published: "GapResult") -> List[str]:
    """R15: violations, empty means every caveat a lifted dimension carries
    reaches the object that is actually written.

    NOT a tautology -- the expectation is read off the SCORED dimensions and
    the subject is the WRITTEN one, which are two different objects; deleting
    the lift in `measure_and_write`, or lifting only the caveats someone
    remembered, makes this fire. FAIL-CLOSED on a missing map: an absent
    `dimension_caveats` is every caveat unpublished, not a clean pass.

    THE EXPECTATION IS DERIVED HERE, NOT BY CALLING `caveats_by_dimension`.
    Written the obvious way -- checker and publisher sharing the one helper --
    this control passed a mutation that neutered the publisher, because the
    mutation moved the expectation too. That is R15's TAUTOLOGY pattern exactly,
    caught by its own mutation test on 2026-08-18; the duplicated lines below
    are the independence, and are the point. The DIMENSION set is shared
    deliberately: it is a declared scope with a measured reason (see
    `CAVEAT_LIFT_DIMENSIONS`), not something a publisher may quietly narrow."""
    expected: dict = {}
    for name, dim in sorted(result.items()):
        if name not in CAVEAT_LIFT_DIMENSIONS:
            continue
        components = getattr(dim, "components", None)
        if not isinstance(components, dict):
            continue
        found = {k: v for k, v in sorted(components.items())
                 if k.endswith(CAVEAT_COMPONENT_SUFFIX)}
        if found:
            expected[name] = found
    got = (published.components or {}).get(_PUBLISHED_CAVEAT_KEY) or {}
    out: List[str] = []
    for dim, caveats in expected.items():
        for key, value in caveats.items():
            if got.get(dim, {}).get(key) != value:
                out.append(
                    f"{dim}.components[{key!r}] is attached to a dimension "
                    f"this writer does not publish and does not reach the "
                    f"written entry ({published.metric!r}) -- a limit only the "
                    "scorer's result dict carries is one no reader of the "
                    "ledger ever sees")
    return out


def account_of(supply_point: str) -> str:
    """The ledger account a supply point's bills post to: the supplier's billing account, so a
    dual-fuel household is one account to collections as it is to billing (B13). Its two legs'
    bills are two items on one ledger, each still referenced to its own leg and period."""
    return f"ACC-{billing_account_of(supply_point)}"


def _one_billing_period_before(as_of: date) -> date:
    """The same day one MONTH earlier -- this book's own billing cadence, not a chosen window.

    `LivePaymentTriad.record_period` is called once per customer-MONTH (`run_phase2b` keys it on
    `(cid, settlement_date[:7])`), so one month is the interval between two consecutive
    observations this company has of any account's receivable. Clamped to the 28th at most, so no
    month is skipped by a 29th-31st that the previous month does not have.
    """
    year, month = (as_of.year, as_of.month - 1) if as_of.month > 1 else (as_of.year - 1, 12)
    return date(year, month, min(as_of.day, 28))


def _period_index_for(bill_month: str) -> int:
    """Deterministic, iteration-order-independent period index for the month a
    bill charges for (C-S2), "YYYY-MM". Unique per calendar month, stable
    run-to-run -- the only property `generate_payment_event`'s per-period
    substream needs."""
    return int(bill_month[:4]) * 12 + (int(bill_month[5:7]) - 1)


def _counterfactual_correlation_id(invoice_ref: str, actual_correlation_id: str) -> str:
    """The reference the shadow company's credit carries (D8): the INVOICE ref,
    always -- a world in which every remittance advice says which invoice it
    pays. A single named seam for the counterfactual so an R15 mutation can
    replace it with the ambiguous reference and prove the attribution collapses
    to zero (a counterfactual identical to the actual measures nothing)."""
    return invoice_ref


# The measures the D8 finding is ABOUT, each already published on its own
# denominator by D7 (ageing) and D11 (detection). Attribution is a plain
# subtraction on each -- no normaliser, no share-of-total ratio: a denominator
# counting the truth's class balance is the exact trap D7's own mutation caught,
# and a ratio here would re-import it through the back door.
_ATTRIBUTED_MEASURES = (
    ("ageing", "mean_bucket_displacement",
     "buckets of debt-DATE displacement over the truly-overdue invoices"),
    ("ageing", "overstated_arrears_rate",
     # NOT "the wrongful-dunning exposure" (atom D16, 2026-08-09). That name
     # belongs to `detection.false_flag_rate` and to nothing else: this rate is
     # the company's ageing REPORT overstated at `as_of`, over a belief
     # population that drops a case once the report stops showing it, while
     # wrongful dunning is an EVENT that either happened to a customer or did
     # not. Both were published under one name from one output block, 3.5x
     # apart. This is the sibling half of that fix -- the same phrase, one file
     # over from where it was corrected.
     "truly-current invoices believed in arrears at as_of -- the AGEING-REPORT "
     "OVERSTATEMENT (NOT the wrongful-dunning exposure: atom D16)"),
    ("ageing", "understated_arrears_rate",
     "truly-overdue invoices believed settled -- debt never chased, under-provisioned"),
    ("detection", "missed_failure_rate",
     "truly-failed invoices the company does not hold flagged -- the WRONGFUL "
     "NON-PURSUIT twin: a real arrears case that disappears from the arrears view"),
    ("detection", "false_flag_rate",
     "never-flaggable invoices wrongly flagged"),
)

def unpursued_arrears(
    records: List[PeriodRecord],
    consumer: PaymentObservationConsumer,
    ever_flagged: set,
    as_of: date,
    *,
    payment_terms_days: int = PAYMENT_TERMS_DAYS,
    reconciliation_grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
) -> dict:
    """WRONGFUL NON-PURSUIT: truly-failed invoices the company DID detect and
    then STOPPED holding in its arrears view (atom D8, the half D10 widened this
    atom to).

    WHY THIS MEASURE HAS TO EXIST SEPARATELY, and it is not a duplicate of the
    detection headline. D11 made that headline's population EVER-FLAGGED, and
    rightly: a detection is a fact about the day it happened. But the exact
    consequence THIS atom reports is the company later UN-knowing it -- a failed
    invoice going quiet when a later ambiguous credit lands on it oldest-first --
    and an ever-flagged population is, by construction, blind to that. Measured:
    after D11 the detection dimension's `missed_failure_rate` is 0.0000 both with
    and without the ambiguous channel, so the finding is invisible on every
    published surface unless something asks the question directly. This asks it.

    The denominator is the population the question is ABOUT (D7's rule): the
    truly-failed cases the company ACTUALLY DETECTED, since a case never detected
    cannot be un-detected. It does not count the truth's class balance.

    The company's arrears view is read from its OWN organ
    (`expected_collection_misses` at `as_of`), never re-derived here -- a harness
    copy of the rule could not fail if the organ's rule changed (R15
    independence)."""
    by_account: dict = {}
    for r in records:
        by_account.setdefault(r.account_id, {})[r.invoice_ref] = (r.customer_id, r.period_index)

    still_flagged: set = set()
    for account_id, ref_to_case in by_account.items():
        for m in consumer.expected_collection_misses(
            account_id, as_of=as_of, grace_days=reconciliation_grace_days,
            payment_terms_days=payment_terms_days,
        ):
            case = ref_to_case.get(m.invoice_ref)
            if case is not None:
                still_flagged.add(case)

    truth = {(r.customer_id, r.period_index) for r in records if r.result == "failed"}
    # A failed invoice the world paid off by `as_of` is no longer an arrears case, so the company
    # letting it go is right, not a lost case (2026-10-04, `PeriodRecord.settled_on`).
    owed = {(r.customer_id, r.period_index) for r in records if r.is_unpaid_at(as_of)}
    detected = truth & owed & ever_flagged
    unpursued = detected - still_flagged
    return {
        "n_true_failures": len(truth),
        "n_still_owed": len(owed),
        "n_ever_detected": len(detected),
        "n_unpursued": len(unpursued),
        # Vacuity is explicit: with nothing detected there is nothing that could
        # have been un-detected, and 0.0 would read as "the company never loses
        # an arrears case" (the D7 rule).
        "unpursued_arrears_rate": (
            round(len(unpursued) / len(detected), 6) if detected else None),
    }


_SAME_WORLD_KEYS = (
    "n_cases", "n_customers", "n_true_failures",
    "n_true_dd_failures", "n_true_non_dd_failures",
)


# The guard that carries the discrimination claim `_attribution_discrimination`
# below points at. Named as a constant, and asserted to RESOLVE to a real test
# by `test_d17_the_published_discrimination_pointer_resolves_to_a_live_guard` --
# a published sentence naming a mechanism that no longer exists is a measured
# failure class in this repo, not a hypothetical one.
DISCRIMINATION_GUARD = (
    "tests/background/test_live_payment_triad.py::"
    "test_R15_the_counterfactual_does_not_attribute_an_injected_non_allocation_error"
)


def _attribution_discrimination(measures: dict) -> dict:
    """WHAT 100% ATTRIBUTION DOES AND DOES NOT PROVE (atom D17).

    Until 2026-08-09 the anti-rubber-stamp guard on this counterfactual was a
    RESIDUAL: the ageing overstatement it could not explain (0.2188 of 0.2803 on
    the offline fixture) was taken as proof that the subtraction discriminated.
    D16 dissolved that residual -- it was composed entirely of invoices settled
    PAST the reconciliation grace, i.e. debt the company was RIGHT to carry, now
    excluded from both dimensions -- so every published measure reads
    `attributed == actual` and the guard had nothing left to check. This says so
    at source rather than letting the reader infer discrimination from a number
    that can no longer show its absence.

    The counts are DERIVED from the measures, never asserted, so the sentence
    cannot outlive the figures (the rule `format_remittance_attribution_summary`
    already follows). A measure whose `actual` error is zero is not counted
    either way: nothing was explained, so nothing was left unexplained."""
    with_error = {
        name: m for name, m in measures.items()
        if m["attributed"] is not None and m["actual"] not in (None, 0, 0.0)
    }
    fully = sorted(n for n, m in with_error.items() if m["remittance_complete"] == 0)
    partial = sorted(set(with_error) - set(fully))
    return {
        "n_measures_with_a_nonzero_error": len(with_error),
        "n_fully_attributed": len(fully),
        "fully_attributed_measures": fully,
        "partially_attributed_measures": partial,
        "guard": DISCRIMINATION_GUARD,
        "reading": (
            f"{len(fully)} of {len(with_error)} measure(s) carrying a non-zero "
            "error read attributed == actual. THAT IS A PROPERTY OF THE "
            "OBSERVATION CHANNEL, NOT EVIDENCE THAT THIS SUBTRACTION "
            "DISCRIMINATES (atom D17). Every successful payment in this world "
            "delivers its credit to BOTH books, and the never-flaggable band "
            "(D16) has already removed every invoice the company was right to "
            "carry as owed -- so the only mechanism left that can make the "
            "company believe a within-grace-settled invoice overdue is the "
            "oldest-first misallocation the counterfactual removes. Read it as "
            "'the channel is complete on this population', never as 'the "
            "counterfactual was tested and passed'. What DOES test it is an "
            "injected belief error no invoice reference can cure -- suppress "
            "the DELIVERY of a credit and the shadow company overstates arrears "
            f"too, so the attributed share falls below 1.0: {DISCRIMINATION_GUARD}."
        ),
    }


def attribute_to_ambiguous_remittance(
    actual: dict,
    counterfactual: dict,
    *,
    n_ambiguous_records: int,
    n_ambiguous_credits: int,
    actual_balance_gbp: float,
    counterfactual_balance_gbp: float,
    extra_measures: Optional[dict] = None,
) -> dict:
    """ATTRIBUTE the company's debt-dating and arrears-detection error to the
    ambiguous-remittance channel, by subtracting a remittance-complete shadow
    company from the real one (atom `D8_ambiguous_remittance_misdating`).

    THE FINDING THIS EXISTS TO REPORT. Unreferenced non-DD credits cross the
    W4_4 seam with no invoice reference, so `AccountLedger.allocate` falls back
    to oldest-first -- Clayton's Case, the English default rule a real supplier's
    cash-allocation actually follows. The consequence is NOT a wrong balance: the
    company's money is exactly right to the penny. It is that the money is
    attached to the WRONG INVOICES, which is what a real supplier is fined and
    sued over -- wrongful dunning of a customer who paid, statutory interest
    accrued from the wrong date, bad-debt provisioning off a fictional ageing
    profile, and (D10's widening of this atom) a genuinely failed invoice going
    QUIET when a later ambiguous payment lands on it, so the arrears case
    disappears from the view that would have pursued it.

    WHY A COUNTERFACTUAL AND NOT A CORRELATION. "Non-DD accounts age worse" is
    not attribution: non-DD customers also fail more often, so the channels are
    confounded in the raw numbers. Holding the WORLD literally fixed and moving
    only whether the credit is attributable removes the confound by construction.

    THREE GUARDS, because a counterfactual is the easiest control in this repo to
    make un-failable (R15):

    * SAME WORLD -- if the shadow population differs from the real one in case
      count, customer count or any truth count, the "counterfactual" changed the
      world and the subtraction is meaningless. RAISES; there is no honest
      degraded answer.
    * THE MONEY IS UNCHANGED -- the premise of the whole finding is that the
      balance is right while the dates are wrong. If the two portfolios' balances
      differ, that premise is FALSE on this population and every attributed
      figure is blanked with `premise_violated` set, rather than published. This
      is fail-CLOSED, not fail-loud, deliberately: it runs inside a live
      run_phase2b, and a diagnostic must not be able to kill the run it measures.
    * VACUITY -- with no ambiguous credit in the population the two companies are
      the same company, so every delta is trivially 0.0. Zero would then read as
      "measured, and the channel costs nothing", which is a lie about a
      measurement that never happened. Reported as `None` with a `vacuity`
      string (the D7 rule).

    A FOURTH GUARD LIVES OUTSIDE THIS FUNCTION, and it has to (atom D17). The
    three above catch a counterfactual that changed the world, moved the money,
    or measured nothing. None of them catches the opposite failure -- a shadow
    company that is clean BY CONSTRUCTION rather than by remittance, which would
    charge the remittance channel for every belief error the company could ever
    make. On this population every measure reads `attributed == actual`, which
    is exactly what that rubber stamp looks like from outside, so it cannot be
    distinguished from the honest answer by looking at these numbers at all --
    see `discrimination` in the returned dict for what it IS distinguished by.

    R12: this is a DIAGNOSTIC. Nothing here may be tuned, and the honest answer
    includes a delta of zero on a live channel -- which would itself be the
    finding refuted, not a failure.
    """
    a_stats, c_stats = actual["stats"], counterfactual["stats"]
    divergent = {
        k: (a_stats.get(k), c_stats.get(k))
        for k in _SAME_WORLD_KEYS if a_stats.get(k) != c_stats.get(k)
    }
    if divergent:
        raise ValueError(
            "D8 attribution: the remittance counterfactual is not the SAME "
            f"WORLD as the actual -- {divergent} (actual, counterfactual). Only "
            "the invoice reference on a credit may differ; a differing truth "
            "count means the shadow company was fed a different population, and "
            "subtracting one from the other would attribute the difference "
            "between two worlds to the remittance channel."
        )

    balance_delta = round(counterfactual_balance_gbp - actual_balance_gbp, 2)
    premise_violated = None
    if balance_delta != 0.0:
        premise_violated = (
            "THE MONEY MOVED. This finding's premise is that the balance is "
            f"exactly right while the dates are wrong, but the shadow portfolio "
            f"balance differs by GBP {balance_delta:+.2f}. Restoring a remittance "
            "reference re-ALLOCATES cash, it can never create or destroy any, so "
            "a non-zero delta means the counterfactual changed something other "
            "than attributability. No attributed figure is published from a "
            "population whose premise is false."
        )

    vacuity = None
    if n_ambiguous_credits == 0:
        vacuity = (
            "NO ambiguous credit landed in this population, so the shadow "
            "company IS the company: every delta below is trivially zero and "
            "measures NOTHING. Reported as undefined (None), never 0.0 -- a "
            "channel that was not exercised is not a channel that costs nothing."
        )

    pairs = [
        (f"{dimension}.{key}",
         actual[dimension].components.get(key),
         counterfactual[dimension].components.get(key),
         meaning)
        for dimension, key, meaning in _ATTRIBUTED_MEASURES
    ]
    for name, pair in (extra_measures or {}).items():
        pairs.append((name, pair["actual"], pair["remittance_complete"], pair["meaning"]))

    measures: dict = {}
    for name, a_val, c_val, meaning in pairs:
        if vacuity or premise_violated or a_val is None or c_val is None:
            attributed = None
        else:
            attributed = round(float(a_val) - float(c_val), 6)
        measures[name] = {
            "actual": a_val,
            "remittance_complete": c_val,
            "attributed": attributed,
            "meaning": meaning,
        }

    return {
        "counterfactual": (
            "the SAME world -- same payment outcomes, same clearing dates, same "
            "bills -- observed by a company whose every credit carries its "
            "invoice remittance reference, so `AccountLedger.allocate` never "
            "falls back to oldest-first. `attributed` = actual minus that."
        ),
        "discrimination": _attribution_discrimination(measures),
        "n_ambiguous_records": n_ambiguous_records,
        "n_ambiguous_credits": n_ambiguous_credits,
        "balance_gbp_actual": round(actual_balance_gbp, 2),
        "balance_gbp_remittance_complete": round(counterfactual_balance_gbp, 2),
        "balance_gbp_delta": balance_delta,
        "measures": measures,
        "vacuity": vacuity,
        "premise_violated": premise_violated,
        "normalisation": (
            "NONE. Each figure is a difference in the measure's own units on the "
            "measure's own denominator (D7's rule). There is deliberately no "
            "'share of the total error' ratio: its denominator would count the "
            "truth's class balance, which is the defect D7 exists to remove."
        ),
    }


def format_remittance_attribution_summary(attribution: dict) -> str:
    """Render the D8 attribution for a log line / published ledger note.

    Same anti-decay mechanism as `format_ageing_summary` /
    `format_detection_summary`: the numbers are INTERPOLATED from the
    measurement, so a sentence cannot outlive the figure it describes, and the
    undefined cases say so in words instead of printing a confident 0.0000."""
    if attribution.get("premise_violated"):
        return "ambiguous-remittance attribution NOT PUBLISHED -- " + attribution["premise_violated"]
    if attribution.get("vacuity"):
        return "ambiguous-remittance attribution UNDEFINED -- " + attribution["vacuity"]

    def _fmt(key: str, unit: str) -> str:
        m = attribution["measures"][key]
        att = m["attributed"]
        if att is None:
            return f"{key} undefined (no such population)"
        return (
            f"{key} {m['actual']} vs {m['remittance_complete']} "
            f"remittance-complete -> {att:+.4f} {unit} attributable"
        )

    return (
        "AMBIGUOUS-REMITTANCE ATTRIBUTION (D8, counterfactual): "
        f"{attribution['n_ambiguous_credits']} credit(s) landed with no invoice "
        f"reference out of {attribution['n_ambiguous_records']} unreferenced "
        "record(s); the company's MONEY is unaffected by every penny "
        f"(portfolio balance GBP {attribution['balance_gbp_actual']:.2f} both ways, "
        f"delta {attribution['balance_gbp_delta']:+.2f}) while its DATES are not: "
        + "; ".join((
            _fmt("ageing.mean_bucket_displacement", "buckets"),
            # D16: the ageing dimension does NOT publish the wrongful-dunning
            # rate -- it publishes the ageing report's overstatement at `as_of`.
            _fmt("ageing.overstated_arrears_rate", "ageing-overstatement rate"),
            _fmt("ageing.understated_arrears_rate", "debt-believed-settled rate"),
            _fmt("arrears_view.unpursued_arrears_rate", "wrongful-non-pursuit rate"),
        ))
        + ". Read as: what the no-remittance channel COSTS this company, holding "
        "the world literally fixed. R12: a diagnostic, never a target. "
        + _format_discrimination(attribution["discrimination"])
    )


def _format_discrimination(discrimination: dict) -> str:
    """One clause carrying the D17 caveat into the published ledger note.

    Short deliberately -- the note this joins is already long -- but it must
    carry the COUNTS, so a reader who sees every figure fully attributed cannot
    take that as the counterfactual having been tested.

    The measures are NAMED, not just counted: this clause covers every measure
    the attribution publishes, while the sentence it joins renders only the four
    that are not printed with the detection headline -- a bare count would have
    a reader matching '5' against four visible figures."""
    n_full = discrimination["n_fully_attributed"]
    n_err = discrimination["n_measures_with_a_nonzero_error"]
    if n_full < n_err:
        return (
            f"DISCRIMINATION (D17): {n_full} of {n_err} measure(s) with a "
            "non-zero error are fully attributed -- "
            + ", ".join(discrimination["partially_attributed_measures"])
            + " carry a residual this channel cannot explain."
        )
    return (
        f"DISCRIMINATION (D17): ALL {n_err} measure(s) with a non-zero error ("
        + ", ".join(discrimination["fully_attributed_measures"])
        + ") read attributed == actual, which is a property of a COMPLETE "
        "observation channel and NOT evidence that the counterfactual "
        "discriminates -- a rubber stamp looks identical from here. The "
        f"discrimination is proven by injection instead: {discrimination['guard']}."
    )


class LivePaymentTriad:
    """Accumulates the live coupled triad across one run_phase2b invocation.

    Usage (from simulation/run_phase2b.py):
        triad = LivePaymentTriad()
        ...
        analytics_rec = triad.record_period(
            customer_id=cid, due_date=due, amount_gbp=amount,
            income_stress_value=stress_str, segment=cust_segment,
        )
        _payment_analytics.record_payment(cid, analytics_rec)
        ...
        triad.measure_and_write(run_git_commit=head_sha)
    """

    def __init__(self, dd_failure_window_days: Optional[int] = None,
                 psr_register=None) -> None:
        if dd_failure_window_days is None:
            dd_failure_window_days = organ_default_failure_window_days()
        self._ledger_book = LedgerBook()
        # The world's record of each bill it raised (invoice ref -> due date) and each account's
        # last bill, for the agency that works a written-off debt (`_agency_remits`).
        self._bill_due_by_ref: dict = {}
        self._last_issue_by_account: dict = {}
        self._placed_with_agency: set = set()
        self._agency_remittances: List[tuple] = []
        # The plan-offer answers cross the company's one seam, as every world answer does (EP4).
        # A yes is recorded on the world's own book of agreed plans, which the later-settlement
        # queue asks before any lump crosses (`_deliver_settlements_through`).
        self._household_plans = HouseholdPlanBook()
        plan_offers = LiveSimInterface(household_plans=self._household_plans)
        self._plan_seam = plan_offers
        self._consumer = PaymentObservationConsumer(
            ledger_book=self._ledger_book,
            dd_failure_window_days=dd_failure_window_days,
            plan_offers=plan_offers,
            psr_register=psr_register,
        )
        # THE D8 SHADOW COMPANY: identical construction, fed the identical
        # observations with the invoice remittance reference restored. Never
        # read by anything company-side -- it exists only so the harness can
        # subtract one company from the other (module docstring).
        self._cf_ledger_book = LedgerBook()
        self._cf_consumer = PaymentObservationConsumer(
            ledger_book=self._cf_ledger_book,
            dd_failure_window_days=dd_failure_window_days,
            plan_offers=plan_offers,
            psr_register=psr_register,
        )
        # THE COUNTERPARTY'S UNSOLICITED FEED (atom EP6 -- the blind review's
        # Q2). ONE stream for the run, because the sequence numbering is the
        # feed's and not any period's: a stream rebuilt per period would restart
        # at zero every time and make a lost advice indistinguishable from a
        # new period starting, which is precisely the fact it exists to expose.
        self._mandate_stream = MandateNotificationStream()
        self._n_ambiguous_records = 0
        self._n_ambiguous_credits = 0
        self._records: List[PeriodRecord] = []
        # LATER SETTLEMENTS NOT YET DUE TO CROSS (2026-10-04). A failed bill the world pays off
        # later is known to the world at its due date, but its cash may not reach the company
        # before the day it is paid: it waits here, ordered by that day, and crosses only when the
        # run has reached it (`_deliver_settlements_through`). The ledger's reads are as-of anyway;
        # holding it back means the company never holds a payment from its own future at all.
        self._pending_settlements: list = []
        # Lumps whose day has come but whose account's journey cannot yet be walked to the day
        # before them, per account, oldest first (`_settle_held`). Kept in order by `_hold`, not
        # by arrival: a dual household's legs post a whole term each in turn, so gas cash dated
        # before electricity cash already held arrives after it.
        self._held_settlements: dict = {}
        self._n_settlements_delivered = 0
        # Later settlements the household's agreed plan replaced (withdrawn, never crossed), and
        # every one that did cross, as (account, bill due, paid on), so a plan agreed only AFTER a
        # lump crossed is counted rather than assumed away (`settlements_crossed_despite_a_plan`).
        self._n_settlements_withdrawn = 0
        self._crossed_settlements: list = []
        # A CONTACT EARLY IN DIFFICULTY (`simulation.contact_response.early_contact_response`). The
        # run's store of what reached each household; None, or a zero share, and no check is ever
        # queued. A missed bill not otherwise settled within the window gets one check, dated at
        # the window's end, that asks whether the supplier's contact reached the household.
        self._contacts_received = None
        self._final_bill_part_share: dict = {}
        # Credit bill money waiting on a leg (supply point) for that leg's next bill: see
        # `record_period`, where the bill's collection is asked net of it.
        self._leg_credit: dict = {}
        # Per leg, each billed period as (start, end, face, collected): the SLC 21BA bar at a level
        # leaver's final bill reads it (`_final_bill_debit`).
        self._leg_periods: dict = {}
        # Each leg's bills, credits and crossed settlements in the engine's row shape, so a later
        # settlement is sized by the engine's own walk (`arrears_engine.open_on_contract_gbp`).
        # Plan instalments are not here: the plan book is off on every shipped world.
        self._leg_rows: dict = {}
        #: leg -> the last day of the last month it presented a level collection for. Its next
        #: collection can land any day after, so the account's ledger is complete only to here.
        self._leg_level_floor: dict = {}
        #: Legs that have presented a level collection: their final bill nets the schedule's surplus.
        self._legs_ever_level: set = set()
        #: Every mover's final month as the world asked it, one row per leg (`final_month_nets`).
        self._final_month_nets: list = []
        # The level row the last `record_period` presented, or None if it settled the bill's face.
        self.last_level_presented: Optional[dict] = None
        self._household_payment_months: List[tuple] = []
        # Asks of nothing (a credit bill, or a bill a waiting credit paid): no collection presented.
        self._n_nil_asks = 0
        # Later settlements other money had cleared in full (not sent), or in part (cut to the rest).
        self._n_settlements_already_cleared = 0
        self._n_settlements_cut_to_balance = 0
        # account -> (furthest day its journey was walked to, which walk took it there), and every
        # lump that crossed on or before that day: the desk had already decided that day without
        # the cash (`settlements_behind_the_walk`).
        self._walked: dict = {}
        #: correlation ids of the lumps `_cross_settlement` handed to the company, so a credit the
        #: company found behind its walk can be traced to the route that crossed it.
        self._lump_correlation_ids: set = set()
        self._behind_the_walk: list = []
        self._outcomes_by_customer: dict = {}
        self._moratoria = MoratoriumDrawer()
        self._early_checks: dict = {}
        self._early_cured: set = set()
        # THE BUDGET'S UNPAID BILLS (`household_budget.BudgetPaymentBook`), while its switch is on:
        # record index -> the failed event and its ids, until the household's money clears it.
        self._budget_book = household_budget.BudgetPaymentBook()
        self._budget_unpaid: dict = {}
        self._early_responses: list = []
        self._n_early_withdrawn = 0
        # The latest date the run is known to have lived through: the bound every journey walk
        # takes (`record_period`'s previous due date, or the run's last day).
        self._lived_through: Optional[date] = None
        # persistent per-customer method archetype cache (drawn once, C-S2)
        self._method_cache: dict = {}
        # WHAT THE DELIVERIES LOOKED LIKE (atom EP6, pass 49 -- Q6). One
        # `HandOverAssessment` per crossing, kept beside the books and never
        # inside them: a counterparty that batches badly is a fact about the
        # counterparty, and no belief may move on it (R12).
        self._hand_overs: List[HandOverAssessment] = []
        # account -> segment, for walking every collections journey to the run's end (EP4).
        self._journey_segments: dict = {}
        # ONE ACCOUNT PER HOUSEHOLD, ONE BILL PER LEG (`account_of`). A dual household's two legs
        # post into one ledger, but whole terms post in turn, electricity before gas, so the
        # account's journey may only be walked as far as every leg that can still post a bill has
        # posted. Supply point -> its latest posted due date, and account -> its legs seen so far.
        self._leg_last_due: dict = {}
        self._legs_of_account: dict = {}
        #: The run's answer to "which of this household's supply points can still post a bill?"
        #: (a term still to start, or a month still open). None: every leg seen so far can.
        self.legs_still_posting: Optional[Callable[[str], set]] = None
        # Accounts the run has told this queue are closed (`close_accounts`), and the lumps a gone
        # household did not pay because they fell after its final bill (`world_payment_truth.
        # GONE_HOUSEHOLD_PAYS_NO_LUMP`).
        self._closed_accounts: set = set()
        # Households the run closed AS IT CLOSED THEM (`close_account`), with each final bill's due
        # date: readers inside the run force crossings at every renewal, so a closure told only at
        # the end arrives after 12 of 14 late lumps have crossed (finding of 24 Oct).
        self._closed_households: dict = {}
        self._n_settlements_lost_at_close = 0

    @property
    def contacts_received(self):
        """The run's store of contacts that reached households (`contact_response.ContactsReceived`)."""
        return self._contacts_received

    @contacts_received.setter
    def contacts_received(self, store) -> None:
        # The collections desk's seam delivers into the same store, so a contact the desk sends
        # about a missed payment is one the world can answer.
        self._contacts_received = store
        self._plan_seam._contacts_received = store

    @property
    def records(self) -> List[PeriodRecord]:
        return self._records

    #: The fields of each `household_payment_months` row, in order.
    HOUSEHOLD_PAYMENT_MONTH_FIELDS = ("customer_id", "bill_month", "method", "debt_meter", "billed_gbp",
                                      "asked_gbp", "presented_on", "level", "paid")

    def household_payment_months(self) -> List[list]:
        """One row per leg and bill month, fields `HOUSEHOLD_PAYMENT_MONTH_FIELDS`: WORLD TRUTH about the
        household's payments, for `tools/run_price_ladder.household_side` and the need-weight scorer."""
        return [list(r) for r in self._household_payment_months]

    @property
    def hand_overs(self) -> List[HandOverAssessment]:
        """Every delivery this run took, as the company saw it (EP6 pass 49).

        Public for the reason `consumer` is: a read-out reachable only through
        a private attribute is one every instrument reaches around, and the
        next reader would rebuild this from the wire -- which is the one place
        it must not come from."""
        return list(self._hand_overs)

    def poorly_delivered_hand_overs(self) -> List[HandOverAssessment]:
        """The deliveries the company would complain to its bureau about.

        A DIAGNOSTIC, never a target (R12): nothing in this build prices,
        gates or scores on it. It exists so that "the counterparty batched
        three months of outcomes into one release" is a thing the company can
        SAY, which before pass 49 it could not."""
        return [
            assessment
            for assessment in self._hand_overs
            if assessment.is_backlog_burst or assessment.understated_delay
        ]

    def arrears_state(self, customer_id: str, as_of: date, segment: str = "resi") -> str:
        """Where this account stands on the COMPANY's own receivable, as one of
        `churn_model.ARREARS_STATES`.

        THIS METHOD IS THE DOOR, the same shape as `detection_cells` below and for the same
        reason: `run_phase2b` must be able to ask what this company believes it is owed without
        ever being handed a company object, so a STATE STRING comes back and the consumer does
        not. The ledger behind it is the one `record_period` has been posting bills and observed
        cash into all run -- the company's own bookkeeping, built only from what crossed the seam.
        Nothing consults `simulation/arrears_engine`; that is the world's arrears, and reading it
        would turn an inference this supplier genuinely has into access it does not.

        IT ASSEMBLES NOTHING, and that is the wall speaking rather than taste. Doing the ledger
        read here would mean importing `arrears_engine` and `churn_model` into a BRIDGE module,
        which makes them `simulation.run_phase2b -> company.*` edges the wall-crossing register
        has ruled CUT -- one of them died in `15125f388` and would have come back. The whole read
        is `PaymentObservationConsumer.arrears_state`, inside `company/`, where the same imports
        cross nothing.

        WHAT THIS CLASS SUPPLIES IS THE CADENCE, which is the one part the company cannot know:
        `record_period` posts exactly one bill per customer-month, so the previous observation of
        any account is the previous month. The consumer requires that date and refuses to default
        it -- a window nobody chose is how a DIRECTION column becomes a made-up interval.
        """
        self._deliver_settlements_through(as_of, force=account_of(customer_id))
        return self._consumer.arrears_state(
            account_of(customer_id),
            as_of,
            _one_billing_period_before(as_of),
            segment=segment,
        )

    def receivable(self, customer_id: str, as_of: date, segment: str = "resi"):
        """What the COMPANY's own ledger says this account owes and was billed, as plain values --
        the same door shape as `arrears_state`, and for the same reason: the run asks what the
        company believes and no company object comes back. `None` for an account the company has
        never billed.

        `unpaid_bills_by_age` is `(unpaid GBP, days since the bill)` per bill still owed;
        `billed_last_year_gbp` is everything billed in the 365 days to `as_of`;
        `moratorium_active` is the company's own Breathing Space register on `as_of`. Read at the
        renewal, before this term's bills post -- the no-look-ahead bound `arrears_state` keeps.
        """
        account = account_of(customer_id)
        self._deliver_settlements_through(as_of, force=account)
        unpaid = self._consumer.unpaid_bills_by_age(account, as_of, segment=segment)
        if unpaid is None:
            return None
        return {
            "unpaid_bills_by_age": unpaid,
            "billed_last_year_gbp": self._consumer.billed_gbp_between(
                account, as_of - timedelta(days=365), as_of),
            "moratorium_active": self._consumer.breathing_space.moratorium_active(account, as_of),
        }

    def account_held_on_a_save(self, customer_id: str, saved_from: date) -> None:
        """The run tells the COMPANY's consumer it held this leg's account on a save whose first
        saved term starts on `saved_from` -- the company's own act, so its own record
        (`PaymentObservationConsumer.account_held_on_a_save`), beside the premium's
        `PortfolioMarginBook.account_held_on_a_save`."""
        self._consumer.account_held_on_a_save(account_of(customer_id), saved_from)

    def default_belief_rate(self, as_of: date, arrears_state: str, *, payment_method_of,
                            prior_by_arrears_state: bool = False) -> float:
        """The bad-debt charge per GBP billed the COMPANY has learned from its own book, for a
        renewal on `as_of` by an account in `arrears_state` -- a
        plain float, the same door shape as `arrears_state`. The learning is
        `PaymentObservationConsumer.default_belief_rate`, inside `company/`; what this class
        supplies is the cadence, as it does for `arrears_state`. `payment_method_of(account_id, on)`
        is the run's reading of the company's own method register on a date, used only to read each charge
        on its published row, `None` for an account the renewal price does not learn from.
        """
        self._deliver_settlements_through(as_of, force=True)
        return self._consumer.default_belief_rate(
            as_of, arrears_state,
            payment_method_of=payment_method_of,
            arrears_state_at=lambda account, on: self._consumer.arrears_state(
                account, on, _one_billing_period_before(on)),
            prior_by_arrears_state=prior_by_arrears_state,
        )

    def write_off_closed_balances(self, through: date) -> int:
        """Run the company's write-off sweep at every month end up to `through`, as it would have run
        on each of those days, and return how many write-offs it posted (one per invoice written off,
        not per account). Called once the run is
        over: bills post in term order, not date order, so a sweep during the run could write off
        an account whose next bill had not been posted yet. Each sweep reads only what the ledger
        held by its own day, so running them late decides nothing a supplier could not have.
        The D8 shadow is not swept: it exists to attribute cash, and a write-off is not cash."""
        self._deliver_settlements_through(through, force=True)
        bills = [e.valid_time for a in self._ledger_book.accounts()
                 for e in self._ledger_book.ledger(a).events()
                 if e.event_type == LedgerEventType.BILL_DEBIT]
        if not bills:
            return 0
        posted = 0
        year, month = min(bills).year, min(bills).month
        while True:
            month_end = (date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1))
            if month_end > through:
                break
            posted += len(self._consumer.write_off_closed_balances(month_end))
            year, month = year + month // 12, month % 12 + 1
        self._agency_remits(through)
        return posted

    def _agency_remits(self, through: date) -> None:
        """The agency's remittance on each closed-account debt the company wrote off, crossed to the
        company as cash on its own date and earmarked to the written-off invoice.

        The world's one cascade decides it (`arrears_engine._post_writeoff_stages`: placed at +30,
        worked to +180, or sold if the supplier sells), on the bill's own age at close in the world's
        record. It crosses as a `RemittanceAdvice` quoting the invoice ref, the reference an agency's
        remittance statement carries, so the company's ledger posts it as a `PAYMENT_CREDIT` against
        that bill. That is what the per-debt learner (`cash_forecast_provision._written_off`) reads.
        A remittance dated after `through` has not arrived and does not cross. A statute-barred
        write-off is not placed: it is on a live account. A write-off on an invoice the world never
        billed (no ref, or a ref it does not hold) has no agency debt to work. Idempotent: each
        write-off is placed once."""
        for account in self._ledger_book.accounts():
            for w in self._ledger_book.ledger(account).events():
                if (w.event_type != LedgerEventType.WRITE_OFF_CREDIT
                        or w.event_id in self._placed_with_agency
                        or w.invoice_ref not in self._bill_due_by_ref
                        or "uneconomic_to_pursue" not in (w.reason or "")):
                    continue
                self._placed_with_agency.add(w.event_id)
                due = self._bill_due_by_ref[w.invoice_ref]
                age = max((self._last_issue_by_account.get(account, due) - due).days, 0)
                terminal = _post_writeoff_stages(w.amount_gbp, w.valid_time,
                                                 age_at_close_days=age)[-1]
                gbp, paid_on = terminal.get("amount_gbp"), date.fromisoformat(terminal["date"])
                if gbp is None or gbp <= 0.005 or paid_on > through:
                    continue
                remitted = PaymentEvent(
                    customer_id=account, period_index=0, due_date=paid_on.isoformat(),
                    amount_gbp=gbp, payment_method="bank_transfer", result="success", days_late=0,
                    payment_date=paid_on.isoformat(), dd_failure_reason=None)
                for wire in emit_wire_responses(remitted, SeamAdapterInput(
                        account_id=account, correlation_id=f"agency:{w.event_id}",
                        bank_reference=w.invoice_ref)):
                    self._consumer.observe_wire(wire)
                self._agency_remittances.append(
                    (account, w.invoice_ref, terminal["stage"], paid_on, gbp))

    def debt_recovery_record(self, through: date, *, payment_method_of, offers=()) -> dict:
        """The company's own debt-recovery records at `through` (`PaymentObservationConsumer.
        debt_recovery_record`), with each agency remittance that crossed as a row. Call after
        `write_off_closed_balances(through)`, which places the write-offs and crosses their cash.

        `remitted_gbp_on_a_ref_written_off` is the remitted GBP whose invoice ref the company had
        written off: the rest posted as ordinary payments, which the per-debt learner cannot see."""
        out = self._consumer.debt_recovery_record(through, payment_method_of=payment_method_of,
                                                  offers=offers)
        written = {(r["account"], r["invoice_ref"]) for r in out["write_offs"] if r["invoice_ref"]}
        rows = [{"account": a, "invoice_ref": ref, "stage": stage, "date": on.isoformat(),
                 "gbp": round(gbp, 2), "on_a_ref_written_off": (a, ref) in written}
                for a, ref, stage, on, gbp in self._agency_remittances]
        out["agency_remittances"] = rows
        out["remitted_gbp"] = round(sum(r["gbp"] for r in rows), 2)
        out["remitted_gbp_on_a_ref_written_off"] = round(
            sum(r["gbp"] for r in rows if r["on_a_ref_written_off"]), 2)
        return out

    @property
    def agency_remittances(self) -> List[tuple]:
        """`(account, invoice ref, stage, date, GBP)` for each agency remittance that crossed."""
        return list(self._agency_remittances)

    def provision_stock(self, on: date, *, payment_method_of, crisis_overlay: bool = False,
                        arrears_overlay: bool = False) -> dict:
        """The COMPANY's bad-debt provision on `on`: a stock over its own receivables, by footing and
        age band, as a plain dict -- the door shape of `default_belief_rate`. The reading is the
        consumer's; this class supplies the cadence, and delivers settlements through `on` first so
        a lump the world paid by then is on the ledger it is read from."""
        self._deliver_settlements_through(on, force=True)
        return self._consumer.provision_stock(on, payment_method_of=payment_method_of,
                                              crisis_overlay=crisis_overlay,
                                              arrears_overlay=arrears_overlay)

    def detection_cells(self, as_of: date) -> dict:
        """The per-cell DETECTION measurements for the fidelity grid.

        THIS METHOD IS THE DOOR, and it exists because of what it REPLACED
        (KNIFE pass 3 step 33, disposition register §3ab). `run_phase2b` used
        to compute these itself: `detection_cell_measurements(triad.records,
        triad.consumer, as_of)`, importing the scorer from
        `tools.couple_w2_11_d5` and reading a public `consumer` property to get
        its second argument. That property was this class's ONLY route by which
        a caller could obtain a live company object, and `run_phase2b` was its
        only reader in the repo -- so it is gone, and asking for a company
        object here is now a hard `AttributeError` rather than a convention.

        No number moves: the body is the identical call on the identical
        arguments, which is also why the R15 suite does not compare before to
        after (that comparison is R15's TAUTOLOGY pattern -- it would pass
        whatever this returned). What it asserts instead is REACHABILITY: that
        the world can no longer get the consumer, and that the second bridge
        entry is gone from `run_phase2b`."""
        self._deliver_settlements_through(as_of, force=True)
        return detection_cell_measurements(self._records, self._consumer, as_of)

    def _deliver_settlements_through(self, through: date, *, force=None) -> None:
        """Cross every queued later settlement dated on or before `through`, oldest first.

        WHAT CROSSES IS CASH, AND ONLY CASH: a remittance for the bill's amount, valued and observed
        on the day it was paid, unreferenced (a household paying off arrears quotes its account,
        not an invoice, so the company allocates it oldest-first like any other push payment). The
        rail is OTHER because how arrears are repaid is not modelled. Nothing says the household
        "intended" to clear a particular bill or that it had been drawn to -- the world's reason
        stays here. The shadow company (D8) gets the same cash with the invoice reference
        restored, as it does for every other credit.

        A PLAN REPLACES THE LUMP (EP4). A lump crosses only once its account's collections journey
        has been walked to the day before it, so a plan offer the company would make by then has
        been made and answered; if the household agreed a plan after the bill fell due, it is
        repaying that bill through the plan, and the lump is withdrawn from both companies. A walk
        stays inside the bounds `record_period` keeps (`_walk_bound`), so a lump dated past them
        waits on its account's hold, valued on its own day, until a later bill extends the bound.
        A READER cannot wait: `force` (an account id, or True for every account) crosses that
        account's held lumps up to `through` unwalked, and `settlements_crossed_despite_a_plan`
        counts any a later agreement turns out to cover."""
        while self._pending_settlements and self._pending_settlements[0][0] <= through:
            self._hold(heapq.heappop(self._pending_settlements))
        for account_id in list(self._held_settlements):
            # No further than `through`: only lumps dated up to it have left the queue, so a walk past
            # it can step a day whose cash is still queued. SYN-2016-001's gas lump of 15 Aug 2023 was
            # pushed by the call that moved gas's last due to 15 Aug; that call's delivery through the
            # previous due let the walk bound reach 15 Aug, and it walked there to cross electricity's
            # 16 Aug lump with the gas cash still queued (row INV_OVERDUE_WITHIN_PAGE_BALANCE).
            walk_bound = self._walk_bound(account_id)
            self._settle_held(account_id, walk_bound and min(walk_bound, through))
            if force is True or force == account_id:
                for item in self._held_settlements.pop(account_id, []):
                    if item[0] <= through:
                        self._cross_settlement(item)
                    else:
                        self._hold(item)

    def _hold(self, item) -> None:
        """Hold one lump on its account in (value date, sequence) order. Appending crossed a later
        lump first and walked the journey past the earlier one's day: SYN-2016-048 was sent
        reminder_2 on 2020-10-12 for a gas bill whose cash, dated that day, posted after it."""
        bisect.insort(self._held_settlements.setdefault(item[3], []), item,
                      key=lambda held: (held[0], held[1]))

    def _last_due(self, account_id: str) -> Optional[date]:
        """The latest due date posted on any leg of the account."""
        dues = [self._leg_last_due[leg] for leg in self._legs_of_account.get(account_id, ())]
        return max(dues) if dues else None

    def _walk_bound(self, account_id: str) -> Optional[date]:
        """How far this account's journey may be walked now: its ledger is complete to the
        earliest latest-posted due date among the legs that can still post (every earlier lump of
        its has been settled, oldest first), and the run has lived through `_lived_through`. None
        before either is known, or while a leg that can still post has posted nothing: a gas term
        starting the day its electricity term did is posted after the whole electricity term."""
        if self._lived_through is None or account_id not in self._legs_of_account:
            return None
        seen = self._legs_of_account[account_id]
        posting = (seen if self.legs_still_posting is None
                   else self.legs_still_posting(account_id.removeprefix("ACC-")))
        if any(leg not in self._leg_last_due for leg in posting):
            return None
        # A level leg's next collection is dated inside its next month, before that month's bill
        # falls due, so its ledger is complete only to the end of the last month it presented.
        dues = [min(self._leg_last_due[leg], self._leg_level_floor.get(leg, date.max))
                for leg in posting] or [self._last_due(account_id)]
        return min(min(dues), self._lived_through)

    def _settle_held(self, account_id: str, bound: Optional[date] = None) -> None:
        """Walk the account to the day before each held lump, oldest first, and settle it, as far
        as `bound` (default `_walk_bound`) allows. A lump beyond the bound stays held."""
        bound = bound if bound is not None else self._walk_bound(account_id)
        held = self._held_settlements.get(account_id, [])
        while held and bound is not None and held[0][0] - timedelta(days=1) <= bound:
            item = held.pop(0)
            self._walk(account_id, item[0] - timedelta(days=1),
                       self._journey_segments[account_id], "settle_held")
            self._cross_settlement(item)
        if not held:
            self._held_settlements.pop(account_id, None)

    def _walk(self, account_id: str, through: date, segment: str, by: str) -> None:
        """Walk the account's collections journey to `through`, noting which walk went furthest."""
        self._consumer.advance_collections_journey(account_id, through, segment=segment)
        if account_id not in self._walked or through > self._walked[account_id][0]:
            self._walked[account_id] = (through, by)

    def settlements_behind_the_walk(self) -> dict:
        """Lumps that crossed on or before a day the account's journey had already been walked
        through. The desk stepped that day on a ledger without the cash, so the overdue it printed
        is the balance before the payment: SYN-2016-001's 15 Aug 2023 Consent step printed GBP
        386.23, the page's two-fuel balance 329.71, the gap that day's gas lump of 56.52, while its
        other 40 steps agree with the page to the penny (f7e17b1316 book, row
        INV_OVERDUE_WITHIN_PAGE_BALANCE). Which walk got there first is not yet established; `by`
        names it on the next book."""
        rows = self._behind_the_walk
        by: dict = {}
        for r in rows:
            by[r["walked_by"]] = by.get(r["walked_by"], 0) + 1
        # `rows` is every crossing, for the harness's world-truth companion of the run output
        # (`tools/run_annual_report.write_world_walk_truth`): a named lump is found by
        # account and day, which twenty examples cannot promise.
        return {"count": len(rows), "by_walk": by, "examples": rows[:20],
                "rows": [dict(r) for r in rows]}

    def credits_behind_the_walk(self) -> dict:
        """Every credit the company posted valued on or before a day its collections desk had already
        walked the account through, by the route that crossed it, beside how many dunning steps
        such a credit has since cleared and how many dunning steps were issued at all.

        Routes: `held_lump` (a later settlement, `_cross_settlement`), `plan_instalment` (the desk's
        own read of a plan, `plan:` references), `with_its_bill` (anything else: cash that crossed
        with a period's bill). A credit behind the walk is the ledger-complete-to-`through` promise
        `advance` relies on, broken; ACC-SYN-2016-239 on book 61118 stopped a run on one."""
        rows = []
        by_route: dict = {}
        for r in self._consumer.credits_behind_the_walk:
            cid = r["correlation_id"]
            route = ("plan_instalment" if cid.startswith("plan:")
                     else "held_lump" if cid in self._lump_correlation_ids else "with_its_bill")
            by_route[route] = by_route.get(route, 0) + 1
            rows.append({**r, "route": route})
        book = self._consumer.ledger_book
        posted = sum(1 for a in book.accounts() for e in book.ledger(a).events()
                     if e.event_type == LedgerEventType.PAYMENT_CREDIT)
        return {"count": len(rows), "credits_posted": posted, "by_route": by_route, "rows": rows,
                "dunning_steps": self._consumer.collections_journeys.late_credit_record()}

    def _cross_settlement(self, item) -> None:
        """Withdraw one lump the household's plan replaced, or cross it to both companies."""
        settled_on, seq, event, account_id, invoice_ref, correlation_id = item
        bill_due = date.fromisoformat(event.due_date)
        if (world_payment_truth.GONE_HOUSEHOLD_PAYS_NO_LUMP
                and self._after_final_bill(account_id, settled_on)):
            self._n_settlements_lost_at_close += 1
            return
        if seq in self._early_checks:
            contacted = self._contacts_received.first_contact_on(
                account_id, bill_due, settled_on, early_contact.EARLY_CONTACT_INSTRUMENT)
            if contacted is None:
                return
            response = early_contact.early_contact_response(
                account_id, bill_due, contacted, self._early_checks[seq])
            self._early_responses.append(response)
            if not response["pays"]:
                return
            self._early_cured.add(invoice_ref)
        elif invoice_ref in self._early_cured:
            self._n_early_withdrawn += 1
            return
        if self._household_plans.repays_through_plan(account_id, bill_due, settled_on):
            self._n_settlements_withdrawn += 1
            return
        # The household repays the balance it is told, never more: a bill a credit or other money
        # has cleared since has nothing left to settle, and one part cleared is settled for the rest
        # (debt_and_collections.md s.7.3). The engine prices the settlement with the same walk.
        bill_month = world_payment_truth.bill_month_of(int(invoice_ref.rsplit("::", 1)[1]))
        leg_rows = self._leg_rows.setdefault(event.customer_id, [])
        cash = round(min(event.amount_gbp, open_on_contract_gbp(leg_rows, settled_on)), 2)
        if cash <= 0.005:
            self._n_settlements_already_cleared += 1
            return
        if cash < event.amount_gbp - 0.005:
            self._n_settlements_cut_to_balance += 1
            event = dataclasses.replace(event, amount_gbp=cash)
        commodity = next((r["commodity"] for r in leg_rows), "electricity")
        leg_rows.append({"customer_id": event.customer_id, "period_end": settled_on.isoformat(),
                         "commodity": commodity, "amount_gbp": cash, "due_date": settled_on,
                         "outcome": "repayment", "days_late": 0, "settles_month": bill_month,
                         "method": None})
        # The leg is the event's: a billing account holds both fuels, and a settled gas bill is gas.
        self._crossed_settlements.append((account_id, bill_due, settled_on, bill_month,
                                          event.customer_id, event.amount_gbp))
        self._lump_correlation_ids.add(correlation_id)
        hand_over = self._consumer.observe_hand_over(
            emit_wire_responses(
                event, SeamAdapterInput(account_id=account_id, correlation_id=correlation_id)),
            received_at=datetime.combine(settled_on, time(12, 0)),
        )
        self._hand_overs.append(hand_over)
        for cf_wire in emit_wire_responses(
            event,
            SeamAdapterInput(account_id=account_id, correlation_id=correlation_id,
                             bank_reference=_counterfactual_correlation_id(
                                 invoice_ref, correlation_id)),
        ):
            self._cf_consumer.observe_wire(cf_wire)
        self._n_ambiguous_records += 1
        self._n_ambiguous_credits += 1
        self._n_settlements_delivered += 1
        walked = self._walked.get(account_id)
        if walked is not None and walked[0] >= settled_on:
            self._behind_the_walk.append({
                "account_id": account_id, "leg": event.customer_id,
                "settled_on": settled_on.isoformat(), "amount_gbp": cash,
                "walked_through": walked[0].isoformat(), "walked_by": walked[1]})

    def close_accounts(self, departed_households) -> None:
        """Tell the queue which households' accounts closed in the run (the engine's own set,
        `household.households_whose_account_closed`), keyed here by every supply point it billed
        them on, as `household.supply_points_that_left` keys the P&L's. The BACKSTOP, called once
        every bill has been posted: a closure the run told as it happened (`close_account`) is
        already acting, and readers inside the run (`arrears_state`, `receivable`,
        `default_belief_rate`) force crossings long before this call."""
        from simulation.household import supply_points_that_left
        legs = supply_points_that_left(departed_households, {r.customer_id for r in self._records})
        self._closed_accounts |= {account_of(cid) for cid in legs}

    def close_account(self, household: str, final_bill_due: date,
                      last_supplied: Optional[date] = None) -> None:
        """Tell the queue, AS THE RUN CLOSES IT, that every account of `household` has closed and
        when its final bill falls due. The run knows both on the day the household goes (the last
        day supplied fixes the final bill's month), so nothing is looked ahead; from here on a
        reader forcing a crossing cuts that household's lumps dated after `final_bill_due`.
        `close_accounts` at the run's end stays the backstop for any closure not told here.

        `last_supplied` is also told to the company's collections desk: the company's own record
        of the closure (it issues the final bill and loses the registration that day), so no step
        is taken at a premise it no longer supplies (`note_supply_ended`, 2026-11-23)."""
        self._closed_households[household] = final_bill_due
        if last_supplied is not None:
            # The meter stops taking the departed customer's debt (EP4 B1d).
            self._household_plans.record_supply_end(account_of(household), last_supplied)
            for consumer in (self._consumer, self._cf_consumer):
                consumer.collections_journeys.note_supply_ended(account_of(household), last_supplied)

    def _after_final_bill(self, account_id: str, settled_on: date) -> bool:
        """Whether `settled_on` falls after the final bill's due date of an account that closed.
        A bill posted after the told due date means the account was still billed, so the later of
        the two is the final bill."""
        final_due = self._last_due(account_id)
        told = self._closed_households.get(household_of(account_id.removeprefix("ACC-")))
        if told is not None:
            final_due = told if final_due is None else max(told, final_due)
        elif account_id not in self._closed_accounts:
            return False
        return final_due is not None and settled_on > final_due

    @property
    def settlements_lost_at_close(self) -> int:
        """Lumps a gone household did not pay: dated after its closed account's final bill."""
        return self._n_settlements_lost_at_close

    @property
    def settlements_crossed_after_close(self) -> int:
        """Lumps that DID cross dated after their closed account's final bill: every one, with the
        switch off; with it on, any a reader forced across before the closure was told."""
        return sum(self._after_final_bill(account_id, settled_on)
                   for account_id, _due, settled_on, *_ in self._crossed_settlements)

    @property
    def settlements_delivered(self) -> int:
        """How many later settlements have crossed to the company so far."""
        return self._n_settlements_delivered

    @property
    def settlements_withdrawn(self) -> int:
        """How many later settlements an agreed plan replaced, so never crossed."""
        return self._n_settlements_withdrawn

    @property
    def settlements_crossed_despite_a_plan(self) -> int:
        """Lumps that crossed for a bill a plan agreed BEFORE the lump's day now covers -- the
        arrears the company is paid twice. The pre-walk exists to keep this at zero; it is counted
        here, against the world's book as it stands, so a walk that falls short is seen."""
        return sum(self._household_plans.repays_through_plan(*crossed[:3])
                   for crossed in self._crossed_settlements)

    def payment_truth_so_far(self, customer_id: str) -> dict:
        """The leg's outcomes recorded so far, in the shape the arrears engine and the rails read
        (`world_payment_truth`), for the stop-notice board's mid-run rails. No repayments: the board
        decides stops from returns, and a repayment returns nothing."""
        return {"outcomes": dict(self._outcomes_by_customer.get(customer_id, {})),
                "repayments": []}

    @property
    def moratoria_notified(self) -> int:
        """How many Breathing Space start notices the world sent this run (W2_44), either type."""
        return self._moratoria.notices_sent

    @property
    def mental_health_crisis_moratoria(self) -> dict:
        """MHCMs the world started and ended this run (W2_45). An unended one is still in force."""
        return {"started": self._moratoria.mhcm_started, "ended": self._moratoria.mhcm_ended}

    def essentials_gone_without(self) -> dict:
        """World truth for the book's floor record: per household and year, the core basket it went
        without to meet its energy bill (`BudgetPaymentBook.essentials_gone_without`). An
        instrument for grading the company, never an input it reads."""
        return self._budget_book.essentials_gone_without()

    def early_contact_summary(self) -> dict:
        """What contacts early in difficulty did, as the world knows it (never crosses)."""
        rows = self._early_responses
        return {"checks_queued": len(self._early_checks), "contacted": len(rows),
                "woken": sum(r["woken"] for r in rows), "paid": sum(r["pays"] for r in rows),
                "engaged_could_not_pay": sum(r["engaged"] and not r["pays"] for r in rows),
                "later_lumps_replaced": self._n_early_withdrawn}

    def later_settlements(self) -> dict:
        """The three lump counters as the run summary publishes them (EP4). Read it after
        `collections_journeys`, whose forced crossing at the run's end is the last that can move
        them: `crossed_despite_a_plan` is the residue a forced, unwalked crossing leaves, and it is
        only seen if the summary carries it."""
        return {
            "delivered": self.settlements_delivered,
            "withdrawn": self.settlements_withdrawn,
            "crossed_despite_a_plan": self.settlements_crossed_despite_a_plan,
            "lost_at_close": self._n_settlements_lost_at_close,
            "already_cleared": self._n_settlements_already_cleared,
            "cut_to_balance": self._n_settlements_cut_to_balance,
            "crossed_after_close": self.settlements_crossed_after_close,
        }

    def final_month_nets(self) -> dict:
        """Every mover's final month as the world asked it, for the run summary: the face, the
        credit-bill credit waiting, the leg's ledger balance (ever-level legs only; negative is
        credit), the credit taken, the ask, and the outcome. World truth for the harness's
        readers; nothing here crosses the seam. `netted_ledger_credit` is the 37d934286 branch
        moving the ask beyond the waiting credit."""
        rows = [dict(r) for r in self._final_month_nets]
        fired = [r for r in rows if r["netted_ledger_credit"]]
        return {
            "legs": len(rows),
            "ever_level_legs": sum(r["ever_level"] for r in rows),
            "netted_ledger_credit_legs": len(fired),
            "netted_ledger_credit_gbp": round(sum(
                r["credit_taken_gbp"] - min(r["credit_taken_gbp"], r["waiting_credit_gbp"])
                for r in fired), 2),
            "rows": rows,
        }

    def _final_bill_debit(self, customer_id: str, ledger_balance: float,
                          issue_date: date) -> tuple[float, float]:
        """(asked, barred): the debit a level leaver's final bill asks beside its face, and the part
        SLC 21BA bars at that bill, a charge recovery action (home_moves.md s.8.8f choice 26). The
        bar is the company's own published rule (`barred_at_charge_recovery`) over the periods this
        leg was billed before the final one, and never more than the debit."""
        barred = round(min(ledger_balance, barred_at_charge_recovery(
            self._leg_periods.get(customer_id, []), issue_date)), 2)
        return round(ledger_balance - barred, 2), barred

    def _leg_owed_on(self, account_id: str, customer_id: str, on: date,
                     excluding: str = "") -> float:
        return max(0.0, self._leg_balance_on(account_id, customer_id, on, excluding))

    def _leg_balance_on(self, account_id: str, customer_id: str, on: date,
                        excluding: str = "") -> float:
        """What the supplier's own ledger says this leg owes on `on`, on bills already due: the
        leg's bills at their face, less the cash paid to the leg and the credit notes issued on it.

        The contract is per fuel (SLC 27.16), so the other leg's cash and credits are not counted.
        A credit note names no leg on the ledger; its event id does. Cash that names
        no leg (a plan instalment, a write-off) is not counted, so this can only overstate what is
        owed where a plan or write-off has run.

        EVERY BILL ISSUED BEFORE `on` COUNTS, DUE OR NOT. The final bill states the one balance
        (SLC 27.17), and the page's balance carries every bill from its issue. This read used to count
        only bills already due, while counting all the cash. A leaver's last regular bill, issued days
        before the final bill and not yet due, was left out, but the level cash that met it was not.
        So the leg read in credit, and the final bill netted a credit that did not exist. The world
        then asked less than the face, or nothing, and the page printed the face as paid. On the
        18f201c5bf book that was every leaver on INV_OVERDUE_WITHIN_PAGE_BALANCE: SYN-2016-471
        (9.35 netted), -523 (25.28) and -546 (6.73), each the desk's overdue less the page's balance.
        `excluding` is the bill being issued, which a caller may already have posted.

        A READER CANNOT WAIT (`_deliver_settlements_through`): a lump the household paid before `on`
        may still be held for the journey walk, so the account's held lumps through `on` cross
        first. Unforced, CRED-42's 28 Mar settlement was not on the ledger on 31 Mar, and its
        settled bill read as owed."""
        self._deliver_settlements_through(on, force=account_id)
        leg = f"{customer_id}::"
        # The leg's cash is what `arrears_engine.cash_leg` names: a remittance or an observed
        # crossing whose reference starts with the leg. Matched here on the prefix, because importing
        # that module would be a new wall edge (`test_live_payment_triad_is_the_only_bridge`).
        own = (observed_cash_event_id(leg), f"credit:{customer_id}:")
        owed = 0.0
        for e in self._ledger_book.ledger(account_id).events_through(on):
            if e.event_type == LedgerEventType.BILL_DEBIT:
                ref = e.invoice_ref or ""
                if ref.startswith(leg) and ref != excluding and e.valid_time <= on:
                    owed += e.amount_gbp
            elif (e.remittance[:1] and e.remittance[0].startswith(leg)) or e.event_id.startswith(own):
                owed -= e.amount_gbp
        return round(owed, 2)

    @staticmethod
    def _dunning_tone(event, segment: str, bill_month: str,
                      period_end: Optional[str]) -> Optional[str]:
        """The tone of the arrears letter the company sent for a failed domestic bill, read as
        the world reads any letter: its tone, through `collections_tone_for`, keyed by the bill's
        last day as the arrears engine keys it. None for a paid bill, a business bill, or with
        `world_payment_truth.DUNNING_TONE_MOVES_THE_LATER_SETTLEMENT` off."""
        if (event.result != "failed" or normalise_segment(segment) != RESIDENTIAL
                or not world_payment_truth.DUNNING_TONE_MOVES_THE_LATER_SETTLEMENT):
            return None
        from company.interfaces.collections_communication import collections_tone_for
        if period_end:
            last_day = period_end[:10]
        else:
            year, month = int(bill_month[:4]), int(bill_month[5:7])
            last_day = (date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)).isoformat()
        return collections_tone_for(event.customer_id, last_day)

    def _method_for(self, customer_id: str, fuel: str = "electricity") -> str:
        """The supply point's method, from the world's one channel draw -- the one
        `SimInterface.get_payment_method` reports for it. The fuel must be the supply
        point's own: a gas-only household's gas leg carries no gas suffix, so the id
        alone cannot say it is gas, and asking it as electricity reads the wrong anchor."""
        key = (customer_id, fuel)
        m = self._method_cache.get(key)
        if m is None:
            m = generate_payment_method(customer_id, fuel=fuel)
            self._method_cache[key] = m
        return m

    def record_period(
        self,
        *,
        customer_id: str,
        due_date: date,
        amount_gbp: float,
        income_stress_value: Optional[str],
        segment: str = "resi",
        fuel: str = "electricity",
        dd_stopped_by: Optional[Callable[[str, date], bool]] = None,
        dd_shock_effect=None,
        moved_out_on: Optional[str] = None,
        household_legs: int = 1,
        bill_month: Optional[str] = None,
        credit_gbp: float = 0.0,
        period_end: Optional[str] = None,
        level_collection: Optional[dict] = None,
        closing: bool = False,
        names_a_payer: bool = True,
    ) -> dict:
        """Generate the ONE canonical W2_11 payment event for this
        (customer, period), cross the seam + feed the company consumer LIVE,
        record the harness-side truth, and RETURN the derived analytics dict for
        the run's existing `PaymentBehaviourAnalytics`.

        Returns the analytics record (ON_TIME/LATE/DD_FAILED) DERIVED from the
        single W2_11 event -- the caller feeds it to `record_payment`. There is
        never a second, independent payment draw.

        `dd_stopped_by(customer_id, due_date)` is the run's answer to "had the supplier stopped this
        DD by the due date?" -- the stop-notice board the seam reads. A stopped household is billed
        and pays on receipt from then on, so its bills stop being collection requests here too;
        the drawn arrangement stays in the cache because the household's trait does not change.

        `bill_month` is the month the bill charges for, which keys this bill's draws and outcome;
        `due_date` is when it falls due, after the month has ended. Omitted, the due date's month.
        `period_end` is the bill's last day, which keys a mover's exit draw as every other caller of
        `mover_final_bill_outcome` keys it. Omitted, the month's last day or the last supplied day.

        `level_collection` is the month's level direct debit (`dd_review_in_loop.InLoopLevelCollection`
        row: `amount_gbp` on `collection_date`) for a household the world put on a level amount. When
        the month is collected by DD and is not a mover's final month, the collection presented is
        THAT amount on THAT day, and the period's outcome draw (still keyed by period, so no seed
        moves) is the collection's: a return is the level amount, not the bill's face. The bill still
        posts at its face, and a credit bill still posts its credit note; neither changes what the
        schedule collects (payments_and_direct_debit_2026-10-25.md, "What a level direct debit must
        be"). The company is told it is a level collection (`note_level_collection_request`), which is
        its own act: it set the amount.

        `closing` says this is the leg's final bill because its account closed, a switch-away
        included. A home move also says so through `moved_out_on`; a switch sets no move date.

        `names_a_payer` False is a month whose bill no named payer is asked for (the unnamed
        occupier's window or an owner's void, `arrears_engine.names_no_payer`). Nobody has given a
        Direct Debit Instruction, so no level collection is presented (home_moves.md s.8.8g choice
        31). Presented, it was cash the page never counts: 137 legs, GBP 27,134.55 on f2c6979d01."""
        self._deliver_settlements_through(due_date)
        bill_month = bill_month or due_date.isoformat()[:7]
        period_index = _period_index_for(bill_month)
        method = self._method_for(customer_id, fuel)
        if method == DIRECT_DEBIT and dd_stopped_by is not None and dd_stopped_by(
                customer_id, due_date):
            method = PAY_ON_RECEIPT_METHOD
        account_id = account_of(customer_id)
        self._household_plans.note_fuel(account_id, fuel)
        # A stock prepayer: its meter reports supply events (energy_vulnerability_observables s.7a).
        if method == PREPAYMENT:
            self._household_plans.note_prepaying(
                account_id, date.fromisoformat(f"{bill_month[:7]}-01"))
        # A meter changed for debt (`payment_method_dynamics`): later bills are paid before use.
        debt_meter = self._household_plans.on_meter(account_id, due_date)
        if debt_meter:
            method = PREPAYMENT
        invoice_ref = f"{customer_id}::{period_index}"
        issue_date = due_date - timedelta(days=PAYMENT_TERMS_DAYS)
        # The world's own record of each bill, for the agency that works it once it is written off.
        self._bill_due_by_ref[invoice_ref] = due_date
        if issue_date > self._last_issue_by_account.get(account_id, date.min):
            self._last_issue_by_account[account_id] = issue_date

        # DD4b (`simulation/dd_shock_response.py`): the household's own answer to a DD shock, as a
        # `BillEffect` for this billed month, or None. A cancelled mandate is paid on receipt like a
        # stopped one; the month it was cancelled in, the collection is presented and comes back
        # "instruction cancelled", which is how the supplier learns of it (ARUDD, and the ADDACS
        # advice the mandate stream below emits for that reason).
        if method == DIRECT_DEBIT and dd_shock_effect is not None and dd_shock_effect.cancelled:
            method = PAY_ON_RECEIPT_METHOD
        stress = income_stress_value if income_stress_value else "low"
        # A leaver's final month is settled on the final bill's face, so it keeps the bill path.
        # ANY CLOSURE, NOT ONLY A MOVE (home_moves.md s.8.8c choice 25): gated on `moved_out_on`
        # alone, a switch-away's final bill skipped the net below and was collected at face while the
        # page netted it and the refund paid the netted closing. 149 legs refunded GBP 3,673.83 short
        # on 6a588a832f (SEAT_FINDING_A_SWITCHING_LEVEL_LEAVER_IS_REFUNDED_SHORT_..._2026-11-23.md).
        final_month = closing or bool(moved_out_on) and (
            period_end is not None and date.fromisoformat(period_end[:10])
            >= date.fromisoformat(moved_out_on[:10]) - timedelta(days=1))
        level = (level_collection if method == DIRECT_DEBIT and level_collection is not None
                 and not final_month and names_a_payer else None)
        self.last_level_presented = level
        presented_on = (date.fromisoformat(level["collection_date"]) if level is not None
                        else due_date)
        # EP4, the world side (`simulation/plan_offer_response.py`): the household's money this
        # month, which is what an income shock to an agreed plan reads, and the effect of any
        # lower-payment or pause agreement on this collection. A credit bill only: a meter is paid
        # before use. (1.0, False) for every household that agreed neither, which is all of them
        # while the plan toggles are off.
        self._household_plans.note_stress(account_id, due_date, stress)
        plan_mult, plan_force = ((1.0, False) if method == PREPAYMENT
                                 else self._household_plans.collection_effect(account_id, due_date))
        shock_mult = (dd_shock_effect.failure_multiplier
                      if method == DIRECT_DEBIT and dd_shock_effect is not None else 1.0)
        # A CREDIT BILL COMES OFF THE LEG'S NEXT BILL. The page nets it there (`arrears_engine.
        # resolved_settlement`: the bill asks for its charges less the credit, SLC 31H.12), so the
        # household is asked, and pays, the rest. Collecting the whole bill left the credit unused
        # on the desk's ledger until it absorbed a later unpaid bill: SYN-2016-083's -28.53 of Jul
        # 2017 took 28.53 off a Jan 2019 bill the page still showed owed. The bill debit stays
        # whole; the credit note is already on the ledger. The draws are keyed by period, not
        # amount, so no outcome moves.
        # A level collection takes the level amount whatever the bill: credit stays on the balance.
        waiting = 0.0 if level is not None else self._leg_credit.pop(customer_id, 0.0)
        waiting_before = waiting
        ledger_balance = None
        debit_asked = debit_barred = 0.0
        if final_month and customer_id in self._legs_ever_level:
            ledger_balance = self._leg_balance_on(account_id, customer_id, issue_date,
                                                  excluding=invoice_ref)
            # A LEVEL LEAVER'S FINAL BILL NETS THE SCHEDULE'S SURPLUS. The final bill states the one
            # balance (SLC 27.17) and asks its charges less the credit on the account (SLC 31H.12);
            # the page nets it (`arrears_engine.balance_settlement_from_outcomes`, home_moves.md
            # s.8.8c choice 14). The waiting credit above holds credit-bill excess only, so the world
            # asked the face: 195 legs, GBP 4,715.67 of final bills on 6fe7827ab2 that the page said
            # the credit covered and the desk counted as cash (s.8.8c choice 25). The ledger's own
            # balance on this leg (bills at face, level cash, credit notes) already holds that
            # credit-bill excess, so it is the larger of the two, never their sum.
            waiting = max(waiting, -ledger_balance)
            # ONLY A LEG ON LEVEL AT ITS FINAL BILL IS ASKED THE DEBIT (s.8.8f choice 33). A leg
            # that left level while supplied (S7) has had its closing statement and pays each bill
            # on receipt, so its ledger balance is those bills, issued and not yet paid. Gated on
            # "ever level", PROS-2023-0338's final bills asked their October bills again beside
            # the face: paid twice, then refunded on both fuels (10 legs, GBP 1,358.64 asked on the
            # 001e4f680a book; SEAT_FINDING_PROS_2023_0338G_IS_NOT_N29_..._2026-11-26.md). The
            # surplus half above stays: a credit on the leg is the household's, on level or not.
            # `_leg_level_floor` holds the leg iff its previous bill presented a level collection.
            if (FINAL_BILL_ASKS_THE_LEVEL_DEBIT and ledger_balance > 0.005
                    and customer_id in self._leg_level_floor):
                # THE DEBIT HALF (s.8.8f choice 26). The ledger's balance already nets any credit
                # note, so the waiting credit is inside it and is not taken again.
                debit_asked, debit_barred = self._final_bill_debit(
                    customer_id, ledger_balance, issue_date)
                waiting = 0.0
        credit_taken = round(min(amount_gbp, waiting), 2)
        if waiting - credit_taken > 0.005:
            self._leg_credit[customer_id] = round(waiting - credit_taken, 2)
        ask_gbp = (round(level["amount_gbp"], 2) if level is not None
                   else round(amount_gbp - credit_taken + debit_asked, 2))
        final_row = None
        if final_month:
            # WORLD-SIDE OBSERVABILITY of the net above (home_moves.md s.8.8c, "What the run
            # records"). The page builds a paid bill's payment from its face, so no book could tell
            # whether the world netted a leaver's final bill; this row is what it asked.
            final_row = {
                "leg": customer_id, "account_id": account_id, "bill_month": bill_month,
                "method": method, "ever_level": customer_id in self._legs_ever_level,
                "on_level_at_final": customer_id in self._leg_level_floor,
                "face_gbp": round(amount_gbp, 2), "waiting_credit_gbp": round(waiting_before, 2),
                "ledger_balance_gbp": ledger_balance,
                "credit_taken_gbp": credit_taken, "ask_gbp": ask_gbp,
                "debit_asked_gbp": debit_asked, "debit_barred_gbp": debit_barred,
                "netted_ledger_credit": (ledger_balance is not None
                                         and -ledger_balance > waiting_before + 0.005
                                         and credit_taken > waiting_before + 0.005),
            }
            self._final_month_nets.append(final_row)
        # NOTHING DUE, NOTHING PRESENTED. A credit bill, or a bill a waiting credit paid in full,
        # asks GBP 0: no collection is submitted, so there is nothing for a bank to return and
        # nothing to settle later. The bill is settled by the credit on its due date. Drawing an
        # outcome for it returned 29 credit-bill months and failed 5 credited bills on the
        # fd91027799 book (debt_and_collections.md s.7.3). The draws stay keyed by period.
        nothing_due = ask_gbp <= 0.005
        self._n_nil_asks += nothing_due
        event = generate_payment_event(
            customer_id, period_index, presented_on, ask_gbp, stress, method,
            segment=segment,
            dd_failure_prob=dd_failure_table(shock_mult * plan_mult),
        )
        if nothing_due:
            event = dataclasses.replace(event, result="success", days_late=0,
                                        payment_date=due_date.isoformat(), dd_failure_reason=None)
        elif (method == DIRECT_DEBIT and dd_shock_effect is not None
                and dd_shock_effect.cancel_return):
            event = dataclasses.replace(event, result="failed", days_late=0, payment_date=None,
                                        dd_failure_reason=CANCELLED_OTHER)
        elif plan_force and event.result != "failed":
            event = dataclasses.replace(event, result="failed", days_late=0, payment_date=None,
                                        dd_failure_reason=INSUFFICIENT_FUNDS)
        # ONE PAYMENT TRUTH (`simulation/world_payment_truth.py`): a home mover's final bill is the
        # exit, decided once, here, by the world's one model of it (`arrears_engine.
        # mover_final_bill_outcome`), so the P&L and the rails read this outcome rather than drawing
        # their own. What the final-bill model recovers is all that is recovered: no later lump.
        final_exit = None
        final_part_gbp = 0.0
        # The rule is asked with the bill's PERIOD END, as the DD book, the engine and the
        # pay-on-receipt path ask it. Asked with the due date (the next month's), the bill before the
        # final was drawn as an exit too, on 21 of the 209c3350ab book's mover DDs, and the final
        # bill's draw was seeded apart from the DD book's draw of it: 71 of its 211 disagreed.
        if moved_out_on and world_payment_truth.UNIFIED and not nothing_due and level is None:
            if period_end is None:
                last_supplied = date.fromisoformat(moved_out_on) - timedelta(days=1)
                y, m = int(bill_month[:4]), int(bill_month[5:7])
                month_end = date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1)
                period_end = min(month_end, last_supplied).isoformat()
            # THE EXIT IS DRAWN ON WHAT THE BILL ASKED, not its face: a gone household part-pays
            # the balance it is told (SLC 31H.12), so on the face OCC-cede70b10116g "part-paid"
            # 57.23 of a bill that asked 3.61 and was refunded the rest (91c32797b3 book). The
            # outcome draw does not read the amount, so only the part's size moves.
            final_exit = mover_final_bill_outcome(
                {"moved_out_on": moved_out_on}, customer_id, period_end[:10], fuel,
                ask_gbp, world_payment_truth.engine_method(method), stress.upper(), 42)
        if final_exit is not None:
            outcome, exit_days_late, part_paid = final_exit
            if outcome == "success":
                event = dataclasses.replace(
                    event, result="success", days_late=exit_days_late, dd_failure_reason=None,
                    payment_date=(due_date + timedelta(days=exit_days_late)).isoformat())
            else:
                event = dataclasses.replace(event, result="failed", days_late=0,
                                            payment_date=None,
                                            dd_failure_reason=event.dd_failure_reason
                                            or INSUFFICIENT_FUNDS)
                if ask_gbp > 0 and part_paid > 0:
                    final_part_gbp = round(part_paid, 2)
                    self._final_bill_part_share[(customer_id, bill_month)] = (
                        part_paid / ask_gbp)

        # THE BUDGET DECIDES WHETHER THE BILL CAN BE PAID (`simulation/household_budget.py`, behind
        # its switch). A credit bill the household's margin and savings cannot cover is not paid,
        # and stays unpaid until a later month's money clears it, oldest first: the household that
        # stops paying. A bill the budget covers keeps the per-bill draw above, which goes on
        # meaning a transient failure. A mover's final bill is the exit model's, and a meter is
        # paid before use.
        budget_unpaid = False
        budget_cleared: tuple = ()
        if (household_budget.BUDGET_DECIDES_PAYMENT and final_exit is None and not nothing_due
                and method != PREPAYMENT and normalise_segment(segment) == RESIDENTIAL):
            paid_now, budget_cleared = self._budget_book.settle_month(
                supply_point=customer_id, household=household_of(customer_id),
                year=int(bill_month[:4]), amount_gbp=ask_gbp, legs=household_legs,
                ref=len(self._records))
            if not paid_now:
                budget_unpaid = True
                event = dataclasses.replace(event, result="failed", days_late=0, payment_date=None,
                                            dd_failure_reason=event.dd_failure_reason
                                            or INSUFFICIENT_FUNDS)

        if final_row is not None:
            final_row["result"] = event.result
            final_row["part_paid_gbp"] = final_part_gbp
        # What this period collected, for the bar above. A collection settled later than its draw is
        # not counted, which can only over-state an old shortfall, so the bar errs to the household.
        p_start = date(int(bill_month[:4]), int(bill_month[5:7]), 1)
        p_end = date.fromisoformat(period_end[:10]) if period_end else issue_date
        collected = ((level["amount_gbp"] if level is not None else ask_gbp)
                     if event.result == "success" else final_part_gbp)
        self._leg_periods.setdefault(customer_id, []).append(
            (p_start, max(p_end, p_start), round(amount_gbp - credit_gbp, 2), round(collected, 2)))
        # Post the bill into the COMPANY's own belief ledger so unpaid invoices
        # age (the ageing gap) exactly as the offline scenario does. This is the
        # company's isolated ledger, never the run's main treasury ledger.
        bill = LedgerEvent(
            event_id=f"bill:{customer_id}:{period_index}",
            account_id=account_id,
            event_type=LedgerEventType.BILL_DEBIT,
            amount_gbp=amount_gbp,
            valid_time=issue_date,
            transaction_time=datetime.combine(issue_date, time(0, 0)),
            invoice_ref=invoice_ref,
        )
        self._ledger_book.post(bill)
        # What this bill asked once the leg's credit came off it: the desk judges a miss on that,
        # never the face the ledger keeps (N15 on b3ce2a4e73: 7 re-offers after bills a credit paid).
        # A bill that asked nothing is recorded as asking nothing, a level month of GBP 0 included: the
        # desk must not read it as a bill left unpaid, nor as the leg having left level DD.
        if credit_taken > 0 or nothing_due or debit_asked > 0:
            self._consumer.collections_journeys.note_bill_asked(invoice_ref, ask_gbp)
            self._cf_consumer.collections_journeys.note_bill_asked(invoice_ref, ask_gbp)
        # A credit bill (the supplier issued a negative bill) is a credit on the account, which the
        # household's page nets against its next bill. Posting max(0, ask) lost it, and the desk
        # then chased the next bill the page showed as paid down.
        credit_note = None
        if credit_gbp > 0:
            # It waits for the leg's next bill only when nothing on the leg is unpaid: the page
            # nets an open unpaid bill first, and the desk's ledger already does that oldest-first.
            # And only the part of it that exceeds what the leg still owes (SLC 27.16: a credit is
            # payments in excess of the charges due under that contract). A leg that left level DD
            # owes its scheme debit at the bills' face, which the records above read as settled at
            # the level amount: SYN-2016-549g's GBP -62.12 waited whole over a 53.98 scheme debit,
            # the household was asked 0, 0 and 41.60, and the page's walk netted the 53.98
            # (payments_and_direct_debit_2026-10-25.md, "A credit bill after leaving with the debit
            # still owed").
            if level is None and not any(
                    r.customer_id == customer_id and r.result == "failed"
                    and (r.settled_on is None or r.settled_on > issue_date)
                    for r in self._records):
                waits = round(credit_gbp - min(
                    credit_gbp, self._leg_owed_on(account_id, customer_id, issue_date,
                                                 excluding=invoice_ref)), 2)
                if waits > 0.005:
                    self._leg_credit[customer_id] = round(
                        self._leg_credit.get(customer_id, 0.0) + waits, 2)
            credit_note = LedgerEvent(
                event_id=f"credit:{customer_id}:{period_index}",
                account_id=account_id,
                event_type=LedgerEventType.ADJUSTMENT_CREDIT,
                amount_gbp=round(credit_gbp, 2),
                valid_time=issue_date,
                transaction_time=datetime.combine(issue_date, time(0, 0)),
            )
            self._ledger_book.post(credit_note)
        # BILLING IT IS HOW THIS COMPANY LEARNS IT SUPPLIES IT (atom EP6, pass
        # 42 -- the blind review's Q6). The roster is stated HERE, at the one
        # place the company acts on its own knowledge of the account, and never
        # from anything that arrived on the wire; a payment observation naming
        # an account this company has never billed now lands in suspense
        # instead of CREATING a ledger for it. Both companies are told, for the
        # same reason both are billed: a shadow with a different roster would be
        # a second company, not a counterfactual.
        self._consumer.note_supplied_account(account_id)
        # The shadow company is billed IDENTICALLY (D8): the counterfactual is
        # about what the company can attribute the CASH to, never about what it
        # invoiced. Posting a different bill set here would make the two books
        # incomparable in exactly the way the attribution guards look for.
        self._cf_ledger_book.post(bill)
        if credit_note is not None:
            self._cf_ledger_book.post(credit_note)
        self._cf_consumer.note_supplied_account(account_id)

        # DD payments carry a period-specific remittance (correlation_id ==
        # invoice_ref -> remittance-directed allocation matches the invoice).
        # Non-DD methods carry a still-unique-per-period but deliberately
        # invoice-AMBIGUOUS correlation_id (no remittance advice on a
        # customer-initiated push payment), forcing the ledger's oldest-first
        # fallback -- identical to the offline scenario's seeding.
        if method == DIRECT_DEBIT:
            correlation_id = invoice_ref
        else:
            correlation_id = f"{customer_id}::p{period_index}::ambiguous"
        seam_input = SeamAdapterInput(account_id=account_id, correlation_id=correlation_id)

        # THE REQUEST LEG AND THE ACKNOWLEDGEMENT (atom EP6, pass 44 -- the
        # blind review's Q3, "show me a conversation with more than two legs").
        #
        # DIRECT DEBIT ONLY, and that is the domain speaking rather than a
        # shortcut. A DD collection is a PULL the company initiated, so there is
        # a request to be leg 1 of and a bureau to acknowledge it. A standing
        # order, card or prepayment top-up is a customer-initiated PUSH: the
        # company asked for nothing, so there is no conversation, and minting a
        # request for one would be the Q2 fail shape ("a response to a synthetic
        # request") built on purpose. Those crossings stay two legs because two
        # legs is what they have.
        #
        # THE COMPANY OPENS ITS OWN BOOK BEFORE THE WORLD ANSWERS. This is the
        # ordering that matters and it is why the register is written here and
        # not in the observe loop below: from this line on, a collection that is
        # never answered at all is VISIBLE as an open conversation, where before
        # it was indistinguishable from one never submitted.
        if method == DIRECT_DEBIT and not nothing_due:
            submitted_on = min(issue_date, presented_on)
            collection_request = WallRequest(
                correlation_id=correlation_id,
                request_type=COLLECTION_REQUEST_TYPE,
                schema_version=SEAM_SCHEMA_VERSION,
                as_of=datetime.combine(submitted_on, time(0, 0)),
                emitted_at=datetime.combine(submitted_on, time(0, 0)),
                payload=CollectionRequest(
                    account_id=account_id,
                    mandate_ref=mandate_ref_for(account_id),
                    amount_gbp=ask_gbp,
                    rail=PaymentRail.BACS_DIRECT_DEBIT,
                    requested_collection_date=presented_on,
                ),
            )
            note_request = ("note_level_collection_request" if level is not None
                            else "note_collection_request")
            getattr(self._consumer, note_request)(collection_request)
            # The shadow is told identically, for the reason it is billed
            # identically: a counterfactual whose company held a different set
            # of open conversations would be a second company. For DD the two
            # correlation ids are the same value (`_counterfactual_correlation_id`
            # returns the invoice ref, which IS this crossing's id), so this is
            # the same exchange in both books rather than a parallel one.
            getattr(self._cf_consumer, note_request)(collection_request)
            # ONE ITEM PER SUBMISSION, named as a limit rather than left to be
            # read off the counts. This triad bills and collects customer by
            # customer, so the "file" a real bureau would receive with thousands
            # of items in it carries exactly one here, and
            # `items_in_submission`/`items_rejected` are therefore 1 and 0 on
            # every live report. The file-level fields are exercised against
            # real batches at unit level; what the live run proves is the LEG,
            # not the batch size.
            # LEG 1 CROSSES ON THE WIRE, not as an object. The company encodes
            # with its own codec and the bureau decodes with its own, mirrored
            # from the published key set -- two independent implementations
            # agreeing only via the contract, which is what makes the far side's
            # refusal a check rather than a handshake with itself. Sending the
            # object would have left this seam ENCODED-ONLY on the census's
            # transport question: a leg that is live and in-process, which is
            # the state the instrument exists to red.
            submitted = decode_collection_request(
                encode_collection_request(collection_request)
            )
            acknowledgement = emit_input_reports(
                [submitted],
                submission_ref=f"SUB::{customer_id}::p{period_index}",
            )
            # LEG 2 CROSSES FRAMED (atom EP6, pass 50). It used to cross as an
            # in-process object, which left this crossing authenticated on its
            # response leg and open on its acknowledgement leg -- the asymmetry
            # Q2's row named as reason (c). One encoding is shared by both books
            # for `emit_wire_responses`' reason: a shadow that received
            # different bytes would differ in the transport as well as in the
            # variable the counterfactual isolates.
            for interim in acknowledgement.interims:
                interim_wire = emit_wire_interim(interim)
                self._consumer.observe_wire_interim(interim_wire)
                self._cf_consumer.observe_wire_interim(interim_wire)

        # THE CROSSING IS WIRE-BORNE (atom EP6_wall_protocol_typing,
        # 2026-08-19). The seam hands over MESSAGES, not objects, and the
        # company decodes them through `company.interfaces.wall_protocol` --
        # so on this crossing the company's only route to a payment
        # observation is one that a real bank feed could also take. The two
        # sides are separate code agreeing only via the published contract;
        # nothing here is a shortcut past the envelope's refusals.
        # THE HAND-OVER IS TAKEN AS A HAND-OVER (atom EP6, pass 49 -- Q6).
        # This used to be a per-message loop, which is exactly why the company
        # could not see a backlog burst: a burst is a property of the SET of
        # messages released together, and a reader that only ever sees one at a
        # time can no more detect it than a per-word reader can detect a
        # sentence. Every message is still observed individually and in order,
        # so no belief and no balance moves by one penny -- what is new is that
        # the company now keeps a DELIVERY CLOCK beside its books.
        #
        # `received_at` IS THE COMPANY'S OWN CLOCK, never read off the wire.
        # The company takes delivery on the due date it is working, which is
        # the simulated "now" for this crossing; taking it from the message
        # would make the counterparty the author of the one fact that can
        # contradict it (R15 TAUTOLOGY).
        # An ask of nothing moves no money, so nothing crosses on any leg (`nothing_due`).
        if not nothing_due:
            hand_over = self._consumer.observe_hand_over(
                emit_wire_responses(event, seam_input),
                received_at=datetime.combine(presented_on, time(12, 0)),
            )
            self._hand_overs.append(hand_over)

        # UNSOLICITED INBOUND, the second channel the rails really have (atom
        # EP6, Q2). A cancelled/closed/deceased mandate is reported by ADDACS
        # as well as by the ARUDD line for the collection that failed, and
        # until this call the company only ever heard the latter. Both books
        # are told for the reason both are billed: a shadow hearing a different
        # set of mandate advices would be a second company, not a
        # counterfactual. Nothing here touches cash -- an advice carries no
        # amount and posts nothing -- so the D8 attribution variable is
        # untouched.
        # FRAMED SINCE PASS 50, and this is the leg where it mattered most: an
        # ADDACS advice moves mandate belief, and until now it reached that
        # belief from any caller at all -- no participant named, no credential
        # presented, no per-counterparty release check. The frame also makes the
        # document `sender` checkable against an authenticated one, which is the
        # only thing that keeps `sequence` (and therefore the gap detector)
        # meaningful when a participant could relay another's stream.
        for advice in (() if nothing_due
                       else self._mandate_stream.emit_for_event(event, seam_input)):
            advice_wire = emit_wire_notification(advice)
            self._consumer.observe_wire_unsolicited(advice_wire)
            self._cf_consumer.observe_wire_unsolicited(advice_wire)

        # A DEBT RESPITE MORATORIUM (W2_44). The world asks, on its own truth, whether this
        # household's adviser registers one for the arrears this bill adds to; the Secretary of
        # State's start notice then reaches both books, as an ADDACS advice does. The draw reads the
        # world's payment event, never either ledger.
        moratorium = self._moratoria.draw(
            account_id, account_id, period_index, due_date,
            in_arrears=not nothing_due and event.is_unresolved)
        if moratorium is not None:
            self._consumer.observe_moratorium_start_wire(moratorium)
            self._cf_consumer.observe_moratorium_start_wire(moratorium)
        # A mental health crisis moratorium has no fixed end; the register's end notice is the only
        # thing that ends it (W2_45). Handed over once the world's clock reaches its end day.
        for ended in self._moratoria.end_notices_due(due_date):
            self._consumer.observe_moratorium_end_wire(ended)
            self._cf_consumer.observe_moratorium_end_wire(ended)

        # ---- D8 counterfactual: the SAME event, remittance-complete --------
        # `correlation_id` is what the adapter puts in `RemittanceAdvice.
        # bank_reference`, and that reference is the ONLY thing standing between
        # `AccountLedger.allocate`'s remittance-directed path and its
        # oldest-first fallback. Re-emitting the identical event with the
        # invoice reference restored therefore isolates exactly one variable.
        # (Determinism: the adapter's lag draw is keyed on (customer_id,
        # period_index) under its own substream, so this second emission returns
        # the same dates -- proven, not assumed, by
        # test_counterfactual_differs_only_in_the_reference.)
        cf_correlation_id = _counterfactual_correlation_id(invoice_ref, correlation_id)
        if correlation_id != invoice_ref and not nothing_due:
            self._n_ambiguous_records += 1
            if event.result == "success":
                # A credit that actually LANDED unattributable -- the only kind
                # that can displace an allocation. An ambiguous reference on a
                # payment that never arrived costs nothing, and counting it
                # would inflate the population the finding rests on.
                self._n_ambiguous_credits += 1
        # The shadow company crosses the SAME way -- if only one of the two
        # were migrated, the D8 counterfactual would differ in the transport
        # as well as in the remittance reference, and would stop isolating
        # one variable.
        for cf_wire in (() if nothing_due else emit_wire_responses(
            event,
            SeamAdapterInput(account_id=account_id, correlation_id=cf_correlation_id),
        )):
            self._cf_consumer.observe_wire(cf_wire)

        # A MOVER'S FINAL BILL, PART PAID: the household paid `final_part_gbp` of it by card on the
        # due date and the rest failed. The world's truth carries the part and the page prints it as
        # a payment received, so it crosses to both desks as its own payment. Crossing only the
        # failure left the desk chasing, and writing off, the whole bill.
        if final_part_gbp > 0:
            part = dataclasses.replace(
                event, result="success", amount_gbp=final_part_gbp, payment_method=CARD,
                days_late=0, payment_date=due_date.isoformat(), dd_failure_reason=None)
            part_ref = f"{invoice_ref}::part"
            self._hand_overs.append(self._consumer.observe_hand_over(
                emit_wire_responses(part, SeamAdapterInput(account_id=account_id,
                                                           correlation_id=part_ref)),
                received_at=datetime.combine(due_date, time(12, 0))))
            for cf_wire in emit_wire_responses(
                part, SeamAdapterInput(account_id=account_id, correlation_id=part_ref,
                                       bank_reference=_counterfactual_correlation_id(
                                           invoice_ref, part_ref))):
                self._cf_consumer.observe_wire(cf_wire)

        # WHAT HAPPENS AFTER THE DUE DATE (2026-10-04). The world decides now whether, and when,
        # the household pays this bill off after all -- its own substream, so no draw above moves
        # -- and the cash waits in the queue until the run reaches that day.
        settled_on = (None if final_exit is not None or budget_unpaid
                      else later_settlement_date(
                          event, segment=segment,
                          tone=self._dunning_tone(event, segment, bill_month, period_end)))
        window_end = presented_on + timedelta(days=early_contact.EARLY_WINDOW_DAYS)
        if (event.result == "failed" and not budget_unpaid and early_contact.EARLY_CONTACT_SHARE
                and self._contacts_received is not None
                and (settled_on is None or settled_on > window_end)):
            check_seq = -(len(self._records) + 1)
            self._early_checks[check_seq] = stress
            heapq.heappush(self._pending_settlements, (
                window_end, check_seq,
                dataclasses.replace(
                    event, result="success", payment_method=ARREARS_REPAYMENT,
                    days_late=(window_end - presented_on).days,
                    payment_date=window_end.isoformat(), dd_failure_reason=None),
                account_id, invoice_ref, f"{customer_id}::p{period_index}::early"))
        if settled_on is not None:
            heapq.heappush(self._pending_settlements, (
                settled_on, len(self._records),
                dataclasses.replace(
                    event, result="success", payment_method=ARREARS_REPAYMENT,
                    days_late=(settled_on - presented_on).days,
                    payment_date=settled_on.isoformat(), dd_failure_reason=None),
                account_id, invoice_ref, f"{customer_id}::p{period_index}::settlement"))

        if world_payment_truth.UNIFIED:
            self._outcomes_by_customer.setdefault(customer_id, {})[bill_month] = {
                "result": event.result, "days_late": int(event.days_late or 0),
                "method": world_payment_truth.engine_method(method)}
        # What fell due is what was presented: a level month's collection, on its own day.
        self._records.append(PeriodRecord(
            customer_id=customer_id, period_index=period_index,
            invoice_ref=invoice_ref, account_id=account_id,
            due_date=presented_on, issue_date=issue_date,
            payment_method=method, result=event.result,
            dd_failure_reason=event.dd_failure_reason,
            correlation_id=correlation_id,
            days_late=event.days_late,
            settled_on=settled_on,
        ))
        # THE HOUSEHOLD'S SIDE OF THE MONTH, for the need-weight scorer (harness only; the supplier
        # never reads it): how it paid, what it was billed and asked, on what day, and whether paid.
        self._household_payment_months.append((
            customer_id, bill_month, method, bool(debt_meter), round(amount_gbp - credit_gbp, 2),
            ask_gbp, presented_on.isoformat(), level is not None, event.result != "failed"))
        leg_rows = self._leg_rows.setdefault(customer_id, [])
        if level is not None:
            # What a level household owes is its schedule: the row its later settlement is sized on
            # is the collection (that amount, on its day), so a repaid return repays that amount.
            # Named: the desk caps its figure at the debit balance, and this walk does not, so a
            # household in credit can still repay a returned collection (the K4 gap, "What is owed").
            leg_rows.append({"customer_id": customer_id, "period_end": period_end or bill_month,
                             "commodity": fuel, "amount_gbp": ask_gbp, "due_date": presented_on,
                             "outcome": event.result, "days_late": int(event.days_late or 0),
                             "method": None})
        elif credit_gbp > 0:
            leg_rows.append({"customer_id": customer_id, "period_end": period_end or bill_month,
                             "commodity": fuel, "amount_gbp": -round(credit_gbp, 2),
                             "due_date": due_date, "outcome": "credit", "days_late": 0, "method": None})
        elif amount_gbp > 0:
            leg_rows.append({"customer_id": customer_id, "period_end": period_end or bill_month,
                             "commodity": fuel, "amount_gbp": round(amount_gbp - final_part_gbp, 2),
                             "due_date": due_date, "outcome": event.result,
                             "days_late": int(event.days_late or 0), "method": None})
        if budget_unpaid:
            self._budget_unpaid[len(self._records) - 1] = (
                event, account_id, invoice_ref, f"{customer_id}::p{period_index}::budget")
        for ref in budget_cleared:
            old_event, old_account, old_invoice, tag = self._budget_unpaid.pop(ref)
            old_due = date.fromisoformat(old_event.due_date)
            self._records[ref].settled_on = due_date
            heapq.heappush(self._pending_settlements, (
                due_date, ref,
                dataclasses.replace(
                    old_event, result="success", payment_method=ARREARS_REPAYMENT,
                    days_late=(due_date - old_due).days,
                    payment_date=due_date.isoformat(), dd_failure_reason=None),
                old_account, old_invoice, tag))

        # THE COLLECTIONS JOURNEY ADVANCES TO THE PREVIOUS BILL'S DUE DATE (atom EP4). Two bounds,
        # and this date is inside both. COMPLETENESS: this account's bills post in date order and
        # each bill's cash crosses with it, so every value date up to the previous due date is on
        # the ledger (this bill was issued after it). THE RUN'S CLOCK: a month is posted once its
        # records have started, so the previous month's due date has been lived through -- whereas
        # THIS bill's due date has not when the run's last, part-month is flushed at its end, and a
        # walk to it decided steps after the run was over (seen: a 2016-03-04 run dunning on 03-27).
        # The rest of the walk is `collections_journeys`, to the run's own last day.
        # A later settlement dated on or before the previous due date has already crossed: this
        # call delivered every one up to THIS due date before anything else.
        previous_due = self._leg_last_due.get(customer_id)
        if level is not None:
            self._legs_ever_level.add(customer_id)
            y, m = int(bill_month[:4]), int(bill_month[5:7])
            self._leg_level_floor[customer_id] = date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1)
        else:
            self._leg_level_floor.pop(customer_id, None)
        self._journey_segments[account_id] = segment
        self._leg_last_due[customer_id] = due_date
        self._legs_of_account.setdefault(account_id, set()).add(customer_id)
        if previous_due is not None:
            self._lived_through = max(self._lived_through or previous_due, previous_due)
            # Delivered again, not only held: a level collection is presented inside its month, so
            # a re-presented return (collection + 14 days) can fall before `previous_due`, and it
            # was pushed above, after this call's first delivery. Held only, the walk passed it.
            self._deliver_settlements_through(previous_due)
            bound = self._walk_bound(account_id)
            if bound is not None:
                self._walk(account_id, min(previous_due, bound), segment, "record_period")

        return _derive_analytics_record(customer_id, due_date, amount_gbp, event)

    def collections_journeys(self, through: date) -> List[dict]:
        """Every account's collections journey on the COMPANY's own ledger, walked to `through`
        (the run's last day), as plain records -- the door shape of `arrears_state`: the run gets
        dated stages back and never the desk. Call once every bill has been posted."""
        self._lived_through = max(self._lived_through or through, through)
        self._deliver_settlements_through(through)
        # Every bill has been posted, so each ledger is complete to `through`.
        for account_id in list(self._held_settlements):
            self._settle_held(account_id, through)
        self._deliver_settlements_through(through, force=True)
        for account_id, segment in self._journey_segments.items():
            self._walk(account_id, through, segment, "run_end")
        return self._consumer.collections_journeys.journeys()

    def escalations_held(self) -> List[dict]:
        """Each escalation rung the company's desk withheld, with its ground (EP4 EH-M1/EH-M2):
        one row per account, journey, rung and ground. Read after `collections_journeys`."""
        return [dict(r) for r in self._consumer.collections_journeys.escalations_held]

    def measure(self, as_of: Optional[date] = None) -> Optional[dict]:
        """Score the accumulated triad (detection / belief / ageing). Returns
        the score_triad result dict, or None if the run produced no true payment
        failures at all (nothing for the detection metric to measure -- guarded
        rather than raising, so a defensible empty population never crashes)."""
        if not self._records:
            return None
        if not any(r.result == "failed" for r in self._records):
            return None
        if as_of is None:
            as_of = max(r.due_date for r in self._records) + timedelta(days=AS_OF_BUFFER_DAYS)
        self._deliver_settlements_through(as_of, force=True)
        result = score_triad(self._records, self._consumer, as_of)
        self._stamp_recency_contribution(result, as_of)
        result["remittance_attribution"] = self._attribute_remittance(result, as_of)
        return result

    def _stamp_recency_contribution(self, result: dict, as_of: date) -> None:
        """Replace `score_triad`'s refusal with the subtraction it could not make (atom D27).

        Each belief figure minus the never-forgets company's on the same book. That company is
        this consumer re-read at a window reaching the book's oldest observed failure, derived from
        the book and never from a literal (`never_forgets_drift_days`). A book with no observed
        failure, or a reading that is undefined on either side, keeps the refusal."""
        window = self._consumer.dd_failure_window_days
        nf = never_forgets_drift_days(self._records, as_of, window_days=window)
        if nf is None:
            return
        reference = score_triad(
            self._records, consumer_read_at_window(self._consumer, window + nf), as_of)
        for dim in BELIEF_FLOOR_DIMENSIONS:
            here, there = result[dim].gap, reference[dim].gap
            if _is_undefined_reading(here) or _is_undefined_reading(there):
                continue
            result[dim].components["recency_contribution"] = here - there
            result[dim].components["recency_contribution_basis"] = (
                f"this figure (company window {window}d) minus the NEVER-FORGETS company's on the "
                f"same live book: the same consumer re-read at {window + nf}d, which reaches the "
                "book's oldest observed failure. 0.0 means this company's memory changes no "
                "belief on this book (atom D27).")
            result[dim].components["never_forgets_drift_days"] = nf

    def _attribute_remittance(self, actual: dict, as_of: date) -> dict:
        """Score the SHADOW company through the SAME scorer and subtract (D8).

        The scorer is `score_triad` itself, not a bespoke re-derivation: a second
        implementation of the ageing/detection measures would be asserting a copy
        against a copy, the tautology R15 names first and the one this repo has
        already caught twice inside its own R15 tests. The TRUTH passed to both
        calls is the identical `self._records` -- the world did not change, only
        what the company could attribute the cash to."""
        counterfactual = score_triad(self._records, self._cf_consumer, as_of)
        a_unpursued = unpursued_arrears(
            self._records, self._consumer, actual["sets"]["flagged"], as_of)
        c_unpursued = unpursued_arrears(
            self._records, self._cf_consumer, counterfactual["sets"]["flagged"], as_of)
        attribution = attribute_to_ambiguous_remittance(
            actual, counterfactual,
            n_ambiguous_records=self._n_ambiguous_records,
            n_ambiguous_credits=self._n_ambiguous_credits,
            actual_balance_gbp=self._ledger_book.portfolio_balance_gbp(as_of),
            counterfactual_balance_gbp=self._cf_ledger_book.portfolio_balance_gbp(as_of),
            extra_measures={
                "arrears_view.unpursued_arrears_rate": {
                    "actual": a_unpursued["unpursued_arrears_rate"],
                    "remittance_complete": c_unpursued["unpursued_arrears_rate"],
                    "meaning": (
                        "truly-failed invoices the company DETECTED and then "
                        "stopped holding in its arrears view by as_of -- a real "
                        "arrears case that disappears from the view that would "
                        "have pursued it. The detection headline is EVER-FLAGGED "
                        "(D11) and structurally cannot see this; it is measured "
                        "here or nowhere."
                    ),
                },
            },
        )
        attribution["unpursued_counts"] = {
            "actual": a_unpursued, "remittance_complete": c_unpursued,
        }
        return attribution

    def measure_and_write(
        self,
        run_git_commit: Optional[str] = None,
        as_of: Optional[date] = None,
        ledger_path=None,
    ) -> Optional[dict]:
        """Measure the live gap and write the DETECTION headline into the
        coupled gap ledger (bare `WORLD_ATOM_ID` key -- the Proof door / contract
        reader key; NO ::suffixed keys, which the Proof door counts as unmapped
        extras and would wedge the publish gate). The companion belief/ageing
        gaps ride inline in the note. Returns the full score_triad result (with
        the headline note attached), or None if there was nothing to measure.

        R12: the gap is a DIAGNOSTIC, never a target."""
        result = self.measure(as_of=as_of)
        if result is None:
            return None

        headline: GapResult = result["detection"]
        headline.note = (
            "LIVE per-run coupled-triad gap (W2_11 payment TRUTH -> W4_4 seam -> "
            "D5 consumer belief, measured in-run by run_phase2b). HEADLINE = "
            "DD/non-DD failure DETECTION gap (fraction of true payment failures "
            "the company does not BELIEVE unresolved as at the measurement date "
            "-- NOT, as this note said until 2026-08-09, failures it never "
            "observes: D10 measured every truly-failed case being flagged on "
            "time at due+grace, and the residual is cases the company detected "
            "and then UN-flagged when a later ambiguous non-DD payment was "
            "allocated oldest-first onto the failed invoice, Clayton's Case, "
            "atom D8. The no-remittance blind spot is real but is not what this "
            "number counts). READ THE HEADLINE AS RECONCILIATION-DETERMINED ALONE "
            "(D10): `flagged_set` is a UNION and deleting the DD-observation "
            "channel leaves it bit-identical -- what that channel buys is EARLIER "
            "detection, reported in days beside it. "
            "RESHAPED 2026-08-09 (atom D11) -- THIS HEADLINE IS NOT COMPARABLE "
            "WITH ANY LEDGER ENTRY WRITTEN BEFORE THAT DATE, and the "
            "discontinuity is a fix, not a drift. The H27 Expert Hour measured "
            "two defects in the old figure and both are now closed at the "
            "measure rather than caveated in prose. (1) It was an as_of "
            "ARTEFACT: the truth (`result == 'failed'`) does not move with the "
            "clock but the belief was held AT the measurement date, so holding "
            "company and world fixed and moving only that date walked the figure "
            "~+70% over 60 days. The population is now EVER-FLAGGED -- a "
            "detection is a fact about the day it happened, whatever a later "
            "oldest-first allocation did to the invoice -- and the as_of sweep "
            "is flat. (2) It counted ONE ERROR DIRECTION: a company flagging "
            "EVERY invoice scored a perfect 0.0. The headline is now the "
            "BALANCED error of both directions on their own denominators, so "
            "both degenerate strategies score g0 = 0.5. "
            f"{_format_detection_summary(headline)}. The retired recall-only "
            "figure is NOT restated: it was scored over a different flagged "
            "population, so no arithmetic on these sets reproduces it. "
            "Companion per-dimension gaps: "
            f"{format_belief_summary(result['belief'])} "
            "[RESHAPED 2026-08-10, atom D19, and NOT comparable with the "
            "belief figure any earlier ledger entry carries: that was a "
            "population TV distance, which permuting which account holds which "
            "severity belief left bit-identical (0.0713 -> 0.0713 while "
            "per-case agreement fell 0.9287 -> 0.6432), so the degenerate "
            "'right mix, every individual wrong' scored exactly what the real "
            "company scored. The TV figure is not deleted -- it is published as "
            "belief_population_mix "
            f"{result['belief_population_mix'].gap:.4f}, the question it was "
            "always answering]; "
            f"{format_detection_latency_summary(result['detection_latency'])}; "
            f"{format_ageing_summary(result['ageing'])} "
            "[D7 RESHAPE 2026-08-08: the single prevalence-normalised ageing "
            "scalar that used to sit here (live 1.1538) was refuted in "
            "docs/design/D6_PAYMENT_AGEING_GAP_VALIDITY_DISCOVER.md and is "
            "RETIRED, not re-labelled. The three measures above each carry the "
            "denominator they are about; the displacement carries none at all]; "
            "allocation honestly dropped (metric-shape mismatch). "
            f"{format_remittance_attribution_summary(result['remittance_attribution'])} "
            "R12: diagnostic, not a target."
        )
        # The attribution travels as STRUCTURE too, not only as a sentence:
        # components survive a caller replacing `note` (the D6 lesson -- both
        # live callers do exactly that) and carry through to_ledger_entry ->
        # coupled_gap_ledger.json -> the Proof door.
        headline.components["remittance_attribution"] = result["remittance_attribution"]
        # AND SO DO THE OTHER DIMENSIONS' CAVEATS (2026-08-18). Everything this
        # writer publishes about `belief` -- the number, the mix, the reshape
        # history -- travelled without the two limits `score_triad` built for
        # it, because those were fastened to `result["belief"]` and this entry
        # is `result["detection"]`. Lifted generically and CHECKED, so the next
        # caveat attached to an unwritten dimension fails here at the seam.
        headline.components[_PUBLISHED_CAVEAT_KEY] = caveats_by_dimension(result)
        # The recency subtraction rides the written entry too (atom D27): the caveat lift
        # selects by suffix, so without this the measured value stops at the result dict.
        headline.components["belief_recency_contribution"] = {
            dim: {k: result[dim].components.get(k) for k in (
                "recency_contribution", "recency_contribution_basis", "never_forgets_drift_days")}
            for dim in BELIEF_FLOOR_DIMENSIONS}
        unpublished = check_every_caveat_is_published(result, headline)
        if unpublished:
            raise RuntimeError(
                "live payment triad: refusing to publish a gap entry that "
                "drops a caveat the scorer attached -- "
                + "; ".join(unpublished))
        measured_at = datetime.now(timezone.utc).isoformat()
        write_gap_entry(
            WORLD_ATOM_ID, TWIN_ATOM_ID, headline,
            measured_at=measured_at, run_git_commit=run_git_commit,
            ledger_path=ledger_path,
        )
        return result


def _derive_analytics_record(
    customer_id: str, due_date: date, amount_gbp: float, event
) -> dict:
    """DERIVE the run's legacy analytics dict from the ONE canonical W2_11
    `PaymentEvent` -- so `PaymentBehaviourAnalytics` is fed from the single
    payment truth, never a second independent draw. Result mapping:

      * "failed" on a Direct Debit -> "DD_FAILED" (a returned collection, no cash)
      * "failed" on any other rail, or "dispute" -> "MISSED" (unpaid, no cash, and
        nothing to return: a customer without a mandate cannot have a Direct Debit
        returned, and a contested corporate invoice is not a return either)
      * event.result == "success", days_late>0 -> "LATE"
      * event.result == "success", days_late==0 -> "ON_TIME"

    `days_late` is now carried through (the legacy `generate_payment_record`
    omitted it, so `avg_days_late` was always 0.0); it is a genuine fidelity
    gain, unused by the on_time_rate/dd_fail_rate scoring that drives the churn
    signal."""
    if event.result in ("failed", "dispute"):
        returned = event.result == "failed" and event.payment_method == DIRECT_DEBIT
        return {
            "customer_id": customer_id,
            "due_date": due_date,
            "result": "DD_FAILED" if returned else "MISSED",
            "payment_date": None,
            "amount_gbp": amount_gbp,
            "amount_paid": 0.0,
            "days_late": 0,
        }
    # success
    if event.days_late > 0:
        payment_date = (
            date.fromisoformat(event.payment_date)
            if event.payment_date else due_date + timedelta(days=event.days_late)
        )
        return {
            "customer_id": customer_id,
            "due_date": due_date,
            "result": "LATE",
            "payment_date": payment_date,
            "amount_gbp": amount_gbp,
            "amount_paid": amount_gbp,
            "days_late": event.days_late,
        }
    return {
        "customer_id": customer_id,
        "due_date": due_date,
        "result": "ON_TIME",
        "payment_date": due_date,
        "amount_gbp": amount_gbp,
        "amount_paid": amount_gbp,
        "days_late": 0,
    }

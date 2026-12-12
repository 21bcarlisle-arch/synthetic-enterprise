"""Phase 4c applied to the full Phase 2b portfolio — end-to-end run.

Phase 4c-4 through 4c-6 (`saas/bill_generator.py`, `saas/payment_behaviour.py`,
`saas/contact_model.py`) were built and tested against small hand-written
settlement fixtures. This script is the follow-up flagged in
`docs/observability/PHASE_4c_SUMMARY.md`'s Open Questions: it runs the full
Phase 2b simulation once, groups its `all_records` settlement output into
monthly bills per customer (chronological, carrying `previous_bill_total_gbp`
for the bill-shock clarity penalty), then feeds those bills through 4c-5
(payment behaviour) and 4c-6 (contact/complaints) to produce portfolio-level
billing-experience figures for the real 10-account portfolio (6 electricity +
4 gas).

4c-2 (weather-driven demand shapes) and 4c-3 (weather->price sensitivity) are
NOT included here — both modify `simulation/settlement.py`'s inputs
(consumption shape, forward price) rather than consuming its output, so
wiring them in is a separate, larger re-run of `simulation/run_phase2b.py`
itself, not a downstream pass over its existing records. Flagged as a further
follow-up.

Delegation note: hand-written (orchestration-adjacent, per protocol).

Phase 5b: this script is also the single entry point for the combined
2b+4b+4c run output that the annual report is built from. Rather than
have `run_phase4b_on_phase2b.py` call `run_phase2b()` a second time (a
separate, non-deterministic ~100-minute run with different committee
decisions), `main()` here runs Phase 2b once and feeds the same
`all_records`/`CUSTOMERS` through the 4b customer-value builders
(`cost_to_serve`, `churn_model`, `home_move_win_rate`, `enterprise_value`)
as well as the 4c billing-experience builders.

KNIFE pass 1 (2026-08-09): this module is a pure LIBRARY — it has no CLI and
no `__main__` block. `main()` runs the pipeline and returns its output dict;
persisting the reduced report data and writing the run markers is the job of
`tools/run_phase4c_pipeline.py` (CLI: `python3 -m tools.run_phase4c_pipeline
--save-json`), which sits above both layers. The lazy
`saas.reporting.annual_report` import that used to live at the bottom of this
file existed only to work around the import cycle that pass removed.

SCOPE OF THAT CUT, stated precisely because the honest boundary matters: pass 1
removed the ONE `saas.reporting` edge, which is the edge that closed the
reporting import CYCLE. Do NOT read "pure library" as "wall-clean": it is
cycle-free and composition-free, nothing more.

WHAT IS LEFT OF THE CROSSINGS, as of step 32 (2026-08-17). Pass 1 left 14
company-side packages imported directly. KNIFE pass 3 has since taken bill
assembly (step 11, §3f of the disposition register), the month-end accounting
close (step 14, §3i), the customer-value layer (step 15, §3j), the
billing-experience layer (step 16, §3k) and the annual DD review (step 32, §3aa).
**NONE remain: this module has zero live wall crossings.**

The last one is worth recording because the paragraph that stood here for seven
steps was WRONG in a specific and instructive way. It said `dd_review_runner` was
a residual by RULING — "no further composition lift removes it, because there is
no company process here left to lift" — and that half was correct. What it then
did with that fact was not: the edge stayed `owed` to `A_composition_lift`, a
design that had just been shown could never cut it. §3aa re-ruled it out of that
design. There IS no process to lift, so the remedy was never a lift; it is a DOOR
(`company/interfaces/dd_review.py`), and a door is a complete remedy for a routing
residual rather than a consolation for one. The live count is never maintained by
hand here — `tools/wall_crossing_dispositions.py` prints it from the walker, and
this docstring disagreeing with it is a defect in this docstring.
"""

import datetime
import functools

from company.interfaces.accounting_close import close_the_books
from company.interfaces.bill_assembly import (
    BASIS_DD_AT_RECOVERY_ACTION,
    assemble_monthly_bills,
    billing_accuracy,
    direct_debit_money_line,
    move_out_final_bills,
)
from company.interfaces.billing_experience import build_billing_experience_view
from company.interfaces.customer_value import (
    build_customer_value_view,
    build_three_horizon_clv_snapshots,
)
from company.interfaces.dd_review import annual_dd_review_view
from company.interfaces.growth_desk import broker_commission_schedule
from company.interfaces.sim_interface import SettlementRunFeed
from company.interfaces.supply_book import (
    acquired_supply_points,
    incoming_occupant_supply_points,
    successor_supply_points,
)
from simulation import policy_costs as _policy_costs
from simulation.arrears_engine import (
    PAY_ON_RECEIPT_METHOD,
    bill_issue_date,
    book_arrears_lines,
    compute_debt_recovery,
    emergent_bad_debt_lines,
)
from simulation.contact_centre import generate_contact_centre_log
from simulation.credit_refund_events import (
    generate_credit_refund_log,
    set_offs_from_refund_log,
)
from simulation.dd_balance_book import (
    build_dd_balance_book,
    dd_spells_from_run,
    forecast_inputs_from_run,
)
from simulation.dd_collection_book import build_dd_collection_book
from simulation.dd_level_collection_book import (
    build_dd_level_collection_book,
    level_dd_collections,
    supply_starts,
)
from simulation.dd_review_in_loop import level_dd_schedule_from_the_loop
from simulation.gain_registration import account_credits_from_switching_payments
from simulation.household import households_whose_account_closed, supply_points_that_left
from simulation.household_segments import pays_a_level_direct_debit
from simulation.meter_reads import (
    SimulatedReadFeed,
    meter_read_log_from_events,
)
from simulation.run_phase2b import CUSTOMERS as _PHASE2B_CUSTOMERS
from simulation.run_phase2b import main as run_phase2b
from simulation.settlement_clocks import refresh_settlement_scalars
from simulation.settlement_run_series import build_settlement_revision_log
from tools.contact_centre_port import ContactCentreMessage
from tools.meter_read_port import MeterReadMessage

# The supply book, bound once at import: the seam hands back the LIVE roster
# objects (see company/interfaces/supply_book.py, IDENTITY), so a runtime append
# to the acquired book is visible here exactly as it was before KNIFE pass 2.
ACQUIRED_CUSTOMERS = acquired_supply_points()
# generator_draw_wiring ACTIVATION (2026-08-13): book via the population seam.
# Byte-identical flag-OFF; flag-ON adds the curriculum's drawn 2021-2025 trickle.
# This is the module `tools.run_annual_report` drives, so this binding is the one
# that decides whether a PUBLISHED figure sees the drawn book.
#
# THE SAME LIST OBJECT AS `run_phase2b.CUSTOMERS`, NOT A SECOND `live_population()` CALL
# (2026-10-01). `run_phase2b.main` rewrites a fabric premise's `eac_kwh` to its own
# trailing-year reads IN THE RECORD (3bf64c4e7), and `live_population()` builds fresh dicts
# for every drawn account on each call -- two calls shared only the 13 static records. So
# the DD openings below were sized on the band drawn blind to the dwelling (PROS-2024-0082
# opened at 2,602 kWh against 41,951 billed) while phase 2b quoted on the rewrite.
CUSTOMERS = _PHASE2B_CUSTOMERS
SUCCESSOR_CUSTOMERS = successor_supply_points()

PRICE_DIFFERENTIAL_PCT = 0.0  # matches run_phase4b_on_phase2b.py



def _opening_dd_by_customer(customers: list[dict],
                            settlement_records: list[dict] | None = None) -> dict[str, float]:
    """The monthly Direct Debit the supplier SET when each account opened.

    ATOM `D_opening_dd_seasonal_sizing`, 2026-09-02. Until this existed, both
    `annual_dd_review_view` and `build_dd_balance_book` opened every customer at
    their FIRST ISSUED BILL, which made the standing DD an accident of the month
    the account started in. The director's correction, 2026-09-01: *"an
    annualised plan divides estimated annual cost by twelve whatever the start
    date."*

    Asked through `company/interfaces/dd_review_outcome.opening_monthly_amount`
    -- the world is told the AMOUNT, never the routine that chose it, exactly as
    it already is for the reviewed amount. Everything fed in is registration
    data a real supplier holds: the EAC/AQ handed over on the industry flow, the
    commodity, and the date. **The household's true annual consumption is not
    passed and must never be.**

    A customer with no reachable price anchor gets NO entry, and the DD books
    count them as unestimated rather than opening them from a bill. That is
    fail-closed and the count is published, not hidden: the company holds no
    published rate before the price cap began in January 2019, so pre-cap
    acquisitions genuinely have no rate to annualise against in this repository.

    WITH `settlement_records` (2026-10-01) each account is annualised at the rate
    it was SOLD at -- the unit rate on its first bill, read by the same
    `sold_unit_rate` the experienced bill shock uses. That puts pre-2019 accounts
    back in scope and stops post-2019 fixed accounts opening at the cap. The
    STANDING CHARGE sold crosses beside it (`sold_standing_charge`), so the books
    and the bill shock (since 7c872f2d0) quote the household the same first
    bill; before, the books quoted the door's 53p 2024 charge for both fuels and
    every year. Without records the door falls back to the cap and 53p, as above.

    NOTHING ABOUT THE SUPPLIER'S PRICING IS COMPUTED HERE. An earlier draft
    resolved the cap rate and standing charge in this function and passed them
    through the door, which created two live wall crossings from `simulation/`
    into `company.pricing` with no disposition -- refused at the gate, correctly.
    The world hands over registration facts and is told an amount.
    """
    from company.interfaces.dd_review_outcome import opening_monthly_amount
    from simulation.experienced_bill_shock import sold_standing_charge, sold_unit_rate

    # Bucketed once: `sold_unit_rate` filters by customer, and a whole run's
    # settlement book scanned once per account is quadratic.
    records_by_customer: dict[str, list[dict]] = {}
    for r in settlement_records or ():
        records_by_customer.setdefault(r.get("customer_id"), []).append(r)

    opening: dict[str, float] = {}
    for c in customers:
        cid = c.get("customer_id")
        as_of_iso = c.get("acquisition_date")
        if not cid or not as_of_iso:
            continue
        commodity = c.get("commodity", "electricity")
        # EAC for electricity, AQ for gas -- the same registration figure under
        # the two industries' names.
        eac = c.get("eac_kwh") if commodity == "electricity" else c.get("aq_kwh")

        sold_rate = sold_sc = None
        if settlement_records is not None:
            own = records_by_customer.get(cid, [])
            sold_rate = sold_unit_rate(cid, own)
            sold_sc = sold_standing_charge(cid, own)
        amount = opening_monthly_amount(
            as_of_iso=as_of_iso,
            commodity=commodity,
            registry_eac_kwh=float(eac) if eac else None,
            band="MEDIUM" if not eac else None,
            contracted_unit_rate_per_mwh_ex_vat=sold_rate,
            contracted_standing_charge_per_day_ex_vat=sold_sc,
        )
        if amount is not None:
            opening[cid] = amount
    return opening


def _get_all_customers() -> list[dict]:
    """Live customer list including Phase 8a acquired customers.

    Must be a function (not a module-level constant) because ACQUIRED_CUSTOMERS
    is populated by run_phase2b.main() after import time.
    """
    # Plus the incoming occupants a home move supplies (B7 slice 3), filled by the same run. With
    # moves on, the 2026-10-08 first full run raised KeyError on OCC-* in cost_to_serve without them.
    from company.interfaces.supply_book import incoming_occupant_supply_points
    return (CUSTOMERS + SUCCESSOR_CUSTOMERS + ACQUIRED_CUSTOMERS
            + list(incoming_occupant_supply_points()))

# `RUN_OUTPUT_LATEST_PATH` / `RUN_OUTPUT_VERSIONED_DIR` moved to
# `tools/run_annual_report.py` with `save_run_output_json()` — where a run's
# REPORT data is persisted is a reporting concern, not the run module's.


def simulated_bill_issue_date(customer_id: str, period_end: str) -> str:
    """The day the bill for (customer_id, period_end) is issued: the ledger's own date
    (`tools/generate_billing_ledger.py`, its due date less the payment terms). Billing caps a
    catch-up at it, so the cap and the printed bill share one day (SLC 21BA.1 counts from the
    demand)."""
    return bill_issue_date(customer_id, period_end).isoformat()


def simulated_payment_channel(customer_data: dict) -> str | None:
    """How this account pays — the world's answer, handed to the company's billing.

    THE DOMESTIC DEFINITION OF BILL SHOCK IS DECIDED BY PAYMENT METHOD
    (`docs/market_research/what_bill_shock_is.md`), and this is the feed that carries it to
    `saas.bill_generator.generate_bill`. Same shape and same reason as `SimulatedReadFeed`: the
    supplier observes how it is paid, it does not decide it, so the answer comes from this side.

    Keyed on `(customer_id, commodity)` because `payment_channel_for_customer` is fuel-specific by
    construction (72% DD on electricity, 75% on gas) and this codebase bills electricity and gas as
    two independent accounts — the identical keying `simulation/arrears_engine.py` and
    `simulation/final_bill_outcome.py` already use, so the four organs cannot disagree about how
    one household pays.

    RETURNS None FOR NON-RESI, DELIBERATELY. The two published populations are DOMESTIC ones; an
    SME or I&C account pays by bacs/chaps and is not a household with a level direct debit or a
    bill that shocks it. Handing it either domestic label would be an attribution nobody measured,
    so it gets `bill_shock_population == "unknown"`, which is the true statement.
    """
    if customer_data is None or customer_data.get("segment") != "resi":
        return None
    customer_id = customer_data.get("customer_id")
    if not customer_id:
        return None
    from simulation.household_segments import payment_channel_for_customer

    return payment_channel_for_customer(
        customer_id, customer_data.get("commodity", "electricity")
    ).value


def dated_payment_channel(dd_spells: dict[str, list[tuple[str, str | None]]]):
    """How an account pays ON a bill's period end: `simulated_payment_channel`, unless the bill falls
    in a spell off DD (`dd_collection_book.supplier_dd_spells`, the supplier's own record of a stop or
    a household's ADDACS 1). The same key `arrears_engine.paying_method` gives the ledger, so a bill
    and the payment against it cannot disagree about how it was paid (N14)."""
    def at(customer_data: dict, period_end: str) -> str | None:
        drawn = simulated_payment_channel(customer_data)
        spells = dd_spells.get(customer_data.get("customer_id"), ()) if customer_data else ()
        if drawn == "direct_debit" and any(off < period_end and (on is None or period_end <= on)
                                           for off, on in spells):
            return PAY_ON_RECEIPT_METHOD
        return drawn
    return at


def rebill_catchups_off_direct_debit(all_records, bills: list[dict], read_events: list,
                                     behavioral: dict, **build_kwargs) -> tuple[list[dict], list]:
    """Re-bill every account with a catch-up on a bill it pays on receipt because its DD had ended.

    The spells off DD are decided on the bills (the rails run over them), so the first pass bills
    on the method the account was set up on and this pass re-bills only the accounts whose catch-up
    that answer got wrong, on the dated method. A spell opens on bills presented by DD, which this
    pass does not move, so the spells it reads are the ones the ledger reads. Each account is billed
    from its own records alone, so its bills and read events are replaced in place.
    """
    from company.interfaces.bill_assembly import issued_bills
    from simulation.dd_collection_book import supplier_dd_spells

    # Over the issued bills, as `emergent_bad_debt_lines` asks them for the ledger's methods.
    spells = supplier_dd_spells(issued_bills(bills), behavioral)
    at = dated_payment_channel(spells)
    affected = {b["customer_id"] for b in bills
                if b.get("catchup_back_billing_basis") == BASIS_DD_AT_RECOVERY_ACTION
                and at({"customer_id": b["customer_id"], "segment": b.get("segment", "resi"),
                        "commodity": b.get("commodity", "electricity")},
                       b["period_end"]) == PAY_ON_RECEIPT_METHOD}
    if not affected:
        return bills, read_events
    events: list = []
    rebilled = build_monthly_bills([r for r in all_records if r["customer_id"] in affected],
                                   read_events_out=events, payment_channel_at_feed=at,
                                   **build_kwargs)
    by_cid: dict[str, list] = {}
    for bill, event in zip(rebilled, events):
        by_cid.setdefault(bill["customer_id"], []).append((bill, event))
    out_bills, out_events, taken = [], [], set()
    for bill, event in zip(bills, read_events):
        cid = bill["customer_id"]
        if cid not in affected:
            out_bills.append(bill)
            out_events.append(event)
        elif cid not in taken:
            taken.add(cid)
            for b, e in by_cid.get(cid, ()):
                out_bills.append(b)
                out_events.append(e)
    return out_bills, out_events


@functools.lru_cache(maxsize=1)
def _listed_dwellings() -> frozenset:
    from simulation.live_population import live_premises

    return frozenset(live_premises())


def simulated_council_tax_listing(customer_data: dict | None) -> bool | None:
    """The world's answer to the supplier's council-tax lookup on one supply address.

    Every premise in the drawn stock is an England HOUSING-stock dwelling, so every account the
    world drew a dwelling for is listed (True), and so is a hand-authored founder authored as a home
    (`_authored_dwellings`). Anything else -- an SME point, a business founder -- is None, not
    False: the world holds no premise record for it to answer from, and a None releases nothing
    (`pre_bill_validation.release_confirmed_domestic`).

    The list is of ADDRESSES, so it is asked about the dwelling, not the account. An incoming
    occupier is supplied at the premise its predecessor vacated (`incoming_occupant_of`, followed
    back through any earlier moves), and is listed exactly when that dwelling is. Asked by account
    id, every occupier read None and its held actual-read bills were never released (D48 item 2).
    """
    if not customer_data or not customer_data.get("customer_id"):
        return None
    address = _supply_address_of(customer_data)
    if address in _listed_dwellings() or address in _authored_dwellings():
        return True
    return None


@functools.lru_cache(maxsize=1)
def _authored_dwellings() -> frozenset:
    """The hand-authored founders whose world record is a home: a flat, a semi, a detached house.

    They draw no premise, but the world authored each as a dwelling (`home_type`, which
    `dwelling_records.PROPERTY_TYPE_BY_HOME_TYPE` maps), and every GB dwelling is on a council tax
    list. Read as None, a founder's home and every occupier after it held its actual-read ceiling
    bills for good: OCC-d8e674fa38de at C8's semi, 2018-2025 (D48). A small office or a warehouse
    is not a home type, so it stays None.
    """
    from simulation.dwelling_records import PROPERTY_TYPE_BY_HOME_TYPE

    return frozenset(
        c["customer_id"] for c in _PHASE2B_CUSTOMERS
        if c.get("home_type") in PROPERTY_TYPE_BY_HOME_TYPE
    )


def _supply_address_of(customer_data: dict) -> str:
    """The id of the dwelling an account is supplied at: its own, or the first account at it.

    Two links lead back to an earlier account at the same dwelling: an incoming occupant's
    `incoming_occupant_of`, and a successor's or a fresh-market win's `successor_of` (the win is
    registered on its predecessor's premise record, `make_acquired_customer`). Following only the
    first left SYN-2016-175_3 (a win at SYN-2016-175's listed dwelling) and its incoming occupant
    OCC-d5419b4a0f6e unlisted, so ten actual-read ceiling bills stayed held and their gaps breached
    six invariants on the 3d3a8ee691 book."""
    roster = {r["customer_id"]: r for r in (CUSTOMERS + SUCCESSOR_CUSTOMERS + ACQUIRED_CUSTOMERS
                                            + list(incoming_occupant_supply_points()))}
    address, record, seen = customer_data["customer_id"], customer_data, set()
    while address not in seen:
        seen.add(address)
        earlier = record.get("incoming_occupant_of") or record.get("successor_of")
        if not earlier:
            break
        address = earlier
        record = roster.get(address, {})
    return address


def build_monthly_bills(
    all_records: list[dict],
    churned_ids: set[str] | None = None,
    read_events_out: list | None = None,
    theft_screen_out: list | None = None,
    tenancy_links: dict[str, str] | None = None,
    instruct_reads: bool | None = None,
    instructed_read_arm: str = "register",
    annualised_advance_estimate: bool | None = None,
    gas_advance_floor_nine_months: bool | None = None,
    bsc_blend_spar: float | None = None,
    same_period_estimate: bool | None = None,
    void_days_to_owner: bool | None = None,
    payment_channel_at_feed=None,
    bill_issue_date_feed=simulated_bill_issue_date,
) -> list[dict]:
    """Run the SUPPLIER's monthly billing over this run's settled records.

    The assembly itself moved to the company layer in KNIFE pass 3
    (`A_composition_lift` step 11, 2026-08-10) — see
    `company/billing/monthly_bill_assembly.py` for why, and
    `company/interfaces/bill_assembly.py` for the door it comes through. What is
    left here is the world's half: hand over the settled records and the read
    feed, take back the bills.

    Kept as a named function at this path on purpose. It is the world's own call
    site, it is what `saas/ledger.py` and this module's `main()` document, and
    the wrapper is what lets the read feed be supplied world-side without every
    caller learning about it. Behaviour is unchanged: `SimulatedReadFeed` calls
    the same read functions with the same arguments the inlined code did.

    `read_events_out` (2026-08-15): pass a list to take back the read events
    the bills were actually assembled from, one per bill in bills order. The
    published meter-read log is projected from those events rather than
    re-derived from the seed -- see `main()` below.

    `payment_channel_feed` (2026-09-01): `simulated_payment_channel` above — the world's answer to
    "how does this household pay us", which is what decides which definition of bill shock applies
    to it. It changes no bill arithmetic; it attributes one.

    `instruct_reads` (2026-10-18): the company's SLC 21B.4 read instruction. None takes the standing
    policy's switch (`read_instruction_request`), so the in-loop callers that rebuild bills without a
    policy (the DD review, the collection book's stop notice) bill as the published run does when the
    standing policy turns it on. An experiment policy handed to `main` reaches only the published
    bills. `instructed_read_arm` is the world's access bound for the visit: `register` finds no
    access while `q6_read_visit_access_failure_rate` is null, `ceiling` reads every visit; only the
    published bills take a non-default arm.
    """
    if instruct_reads is None:
        instruct_reads = read_instruction_request(None)
    # The same rule as `instruct_reads`: None takes the standing policy's switch, so the DD review
    # and the stop notice bill the estimate the published run bills.
    if annualised_advance_estimate is None:
        annualised_advance_estimate = annualised_estimate_request(None)
    if gas_advance_floor_nine_months is None:
        gas_advance_floor_nine_months = gas_advance_floor_request(None)
    if bsc_blend_spar is None:
        bsc_blend_spar = bsc_blend_spar_request(None)
    if same_period_estimate is None:
        same_period_estimate = same_period_estimate_request(None)
    if void_days_to_owner is None:
        void_days_to_owner = void_days_to_owner_request(None)
    return assemble_monthly_bills(
        all_records, SimulatedReadFeed(instructed_read_arm=instructed_read_arm),
        churned_ids=churned_ids, instruct_reads=instruct_reads,
        annualised_advance_estimate=annualised_advance_estimate,
        gas_advance_floor_nine_months=gas_advance_floor_nine_months,
        bsc_blend_spar=bsc_blend_spar,
        same_period_estimate=same_period_estimate,
        void_days_to_owner=void_days_to_owner,
        read_events_out=read_events_out,
        payment_channel_feed=simulated_payment_channel,
        payment_channel_at_feed=payment_channel_at_feed,
        bill_issue_date_feed=bill_issue_date_feed,
        premise_listing_feed=simulated_council_tax_listing,
        theft_screen_out=theft_screen_out, tenancy_links=tenancy_links,
    )


def theft_screen_request(policy, phase2b_result: dict) -> tuple[list | None, dict[str, str]]:
    """What the billing run is handed for the company's theft screen (W2_36), by the company switch.

    Off (`DecisionPolicy.theft_screen_in_billing_run`, the default) hands no list, so the run
    computes and publishes nothing new. On hands a list for the flags and each incoming account's
    outgoing account at the same meter point: a change of tenancy on the company's own book.
    """
    # The default resolves exactly as run_phase2b resolves it, through the crossing it already holds.
    from simulation.run_phase2b import CURRENT_POLICY

    if not (policy or CURRENT_POLICY).theft_screen_in_billing_run:
        return None, {}
    return [], {m["customer_id"]: m["premise"] for m in phase2b_result.get("home_move_ins", [])}


def dual_fuel_offset_request(policy) -> bool:
    """Whether the DD book sets a dual household's credit on one fuel against its debt on the other,
    by the company switch (`DecisionPolicy.dd_review_offsets_dual_fuel_legs`), on for every standing
    policy since 3d518bdefc. Off builds the book exactly as before. Phase 2b's level collection asks
    the same switch (`InLoopLevelCollection`), so the page and the world collect one schedule."""
    from simulation.run_phase2b import CURRENT_POLICY

    return bool((policy or CURRENT_POLICY).dd_review_offsets_dual_fuel_legs)


def annualised_estimate_request(policy) -> bool:
    """Whether an unread month is estimated from the annualised register advance, by the company
    switch (`DecisionPolicy.bill_estimate_reads_the_annualised_advance`, on by default since the
    director's ruling of 23 Oct 2026). Off bills from the latest three reads."""
    from simulation.run_phase2b import CURRENT_POLICY

    return bool((policy or CURRENT_POLICY).bill_estimate_reads_the_annualised_advance)


def gas_advance_floor_request(policy) -> bool:
    """Whether a gas estimate annualises only an advance of nine months or more, by the company
    switch. Off (`DecisionPolicy.bill_estimate_floors_the_gas_advance_at_nine_months`, the default)
    keeps the six-month floor for both fuels."""
    from simulation.run_phase2b import CURRENT_POLICY

    return bool((policy or CURRENT_POLICY).bill_estimate_floors_the_gas_advance_at_nine_months)


def bsc_blend_spar_request(policy) -> float | None:
    """The SPAR at which a hold-route electricity month is billed from the BSC-blended EAC, by the
    company switch (`DecisionPolicy.bill_estimate_blends_the_eac_at_spar`). 0.5, the low end of the
    stated range, on every standing policy since 2026-11-20; None keeps the 182-day hold."""
    from simulation.run_phase2b import CURRENT_POLICY

    return (policy or CURRENT_POLICY).bill_estimate_blends_the_eac_at_spar


def same_period_estimate_request(policy) -> bool:
    """Whether an unread month is billed first from the account's own read over the same period in
    an earlier year, by the company switch (`DecisionPolicy.bill_estimate_reads_the_same_period_first`,
    off by default)."""
    from simulation.run_phase2b import CURRENT_POLICY

    return bool((policy or CURRENT_POLICY).bill_estimate_reads_the_same_period_first)


def void_days_to_owner_request(policy) -> bool:
    """Whether the incoming occupier's billing opens on their start date, leaving the void's days on
    the owner's bills, by the company switch (`DecisionPolicy.bill_void_days_to_the_owner`, off by
    default; home_moves.md s.8.9)."""
    from simulation.run_phase2b import CURRENT_POLICY

    return bool((policy or CURRENT_POLICY).bill_void_days_to_the_owner)


def read_instruction_request(policy) -> bool:
    """Whether the billing run instructs reads at the 11th estimate, by the company switch.

    Off (`DecisionPolicy.instruct_reads_in_billing_run`, the default) bills exactly as before.
    """
    from simulation.run_phase2b import CURRENT_POLICY

    return bool((policy or CURRENT_POLICY).instruct_reads_in_billing_run)


def ep5_cost_by_month(settlement_position: dict, settlement_runs, records: list[dict]) -> dict:
    """EP5's month-level evidence, kept so a grade can read it without re-running the book.

    `booked_by_month` is each month's electricity cost at the run the close booked, beside the
    records' (RF) cost; it is the close's own `settlement_position` rows re-keyed, and a month with
    records but no booked row is refused by name, because S2-b ("an RF month books exactly its
    records' cost") and the S2-a attribution are read month by month from it. `runs_by_month` is
    every run published by the close, oldest first. `cost_by_account_month` is each account's
    electricity records' cost by month, the rows the one-account 2022 table reads; the close
    spreads a month's true-up pro rata to these (`customer_value_view`).
    """
    as_at = settlement_position.get("as_at")
    booked = {
        m["month"]: {"run": m.get("booked_run"), "booked_cost_gbp": m.get("booked_cost_gbp"),
                     "records_cost_gbp": m["wholesale_cost_gbp"]}
        for m in settlement_position.get("months", [])
    }
    by_account: dict[str, dict[str, float]] = {}
    for r in records:
        if r.get("commodity", "electricity") == "gas":
            continue
        month = str(r["settlement_date"])[:7]
        row = by_account.setdefault(str(r["customer_id"]), {})
        row[month] = row.get(month, 0.0) + float(r.get("wholesale_cost_gbp") or 0.0)
    months = {m for row in by_account.values() for m in row}
    absent = sorted(m for m in months
                    if booked.get(m, {}).get("booked_cost_gbp") is None)
    if absent:
        raise ValueError(f"EP5: no booked cost for {len(absent)} month(s) with records, "
                         f"first {absent[:3]}: the close did not book them at a run")
    close_day = datetime.date.fromisoformat(as_at)
    return {
        "as_at": as_at,
        "booked_by_month": booked,
        "runs_by_month": {m: settlement_runs.published(m, close_day) for m in sorted(booked)},
        "cost_by_account_month": {
            a: {m: round(v, 4) for m, v in sorted(row.items())} for a, row in sorted(by_account.items())
        },
    }


def _serialize_dd_collection_book(book) -> dict:
    """JSON-safe form of a DirectDebitBook for the run-output surface
    (2026-07-12, W5_1_banking_payment_rails L2->L3: this atom's decisive
    remaining gap was 'zero live pipeline callers anywhere' -- this wiring
    plus this serialisation close that gap). Every mandate and collection
    attempt, not just the aggregate summary, so a per-customer business
    surface (e.g. Customers tab) can render one real, evidenced instance."""
    import dataclasses

    return {
        "summary": book.dd_summary(),
        "mandates": [dataclasses.asdict(m) for m in book.all_mandates()],
        "attempts": [dataclasses.asdict(a) for a in book.all_attempts()],
    }


def main(report_end: str | None = None, policy=None, instructed_read_arm: str = "register",
         phase2b_run: tuple[dict, dict] | None = None):
    """`phase2b_run`, when given, is a phase 2b run already made over the same window and policy:
    its result and `run_phase2b.book_after_the_run()` taken as it returned. Phase 4c then reads
    that run instead of making its own. The result is copied, because this function writes into
    it (`switching_gsop_credits_refused`, `arrears_lines_by_customer`, the settlement scalars)."""
    if phase2b_run is None:
        phase2b_result = run_phase2b(report_end=report_end, policy=policy)
    else:
        import copy

        from simulation.run_phase2b import put_back_the_run_book
        kept_result, kept_book = phase2b_run
        put_back_the_run_book(kept_book)
        phase2b_result = copy.deepcopy(kept_result)
    all_records = phase2b_result["all_records"]

    # D3 step 2 (Expert-Hour finding, 2026-07-12): computed here (moved
    # earlier than its pre-existing use below, by build_monthly_bills)
    # so a churning account's own last bill can force-resolve any pending
    # estimated run rather than leaving it unreconciled forever.
    # Keyed by SUPPLY POINT, because every consumer below tests a bill's own id: the roster is
    # keyed by household, so without this a leaving household's gas leg reads as a stayer.
    churned_ids = supply_points_that_left(
        households_whose_account_closed(phase2b_result),
        {r["customer_id"] for r in all_records},
    )

    # `billed_read_events` takes back the read event each bill was actually
    # assembled from (2026-08-15, EP8 finding) -- the published read log is a
    # projection of these, not a second re-derivation of the same decision.
    billed_read_events: list = []
    theft_screen, tenancy_links = theft_screen_request(policy, phase2b_result)
    bills = build_monthly_bills(all_records, churned_ids, read_events_out=billed_read_events,
                                theft_screen_out=theft_screen, tenancy_links=tenancy_links,
                                instruct_reads=read_instruction_request(policy),
                                annualised_advance_estimate=annualised_estimate_request(policy),
                                gas_advance_floor_nine_months=gas_advance_floor_request(policy),
                                bsc_blend_spar=bsc_blend_spar_request(policy),
                                same_period_estimate=same_period_estimate_request(policy),
                                void_days_to_owner=void_days_to_owner_request(policy),
                                instructed_read_arm=instructed_read_arm)
    # N14: a catch-up on a bill the account pays on receipt, because its DD had ended, is capped at
    # 12 months; the first pass cannot know the spells, which are decided on its own bills.
    bills, billed_read_events = rebill_catchups_off_direct_debit(
        all_records, bills, billed_read_events, phase2b_result.get("per_customer_behavioral", {}),
        churned_ids=churned_ids, instruct_reads=read_instruction_request(policy),
        annualised_advance_estimate=annualised_estimate_request(policy),
        gas_advance_floor_nine_months=gas_advance_floor_request(policy),
        bsc_blend_spar=bsc_blend_spar_request(policy),
        same_period_estimate=same_period_estimate_request(policy),
        void_days_to_owner=void_days_to_owner_request(policy),
        instructed_read_arm=instructed_read_arm)

    # W5_1_banking_payment_rails L2->L3 (2026-07-12): the rails-timed DD
    # collection book (mandate setup/collection/amendment, real AUDDIS/ARUDD/
    # ADDACS timing) had zero callers from any real run pipeline until now --
    # an Expert Hour review named this the decisive blocker to L3 ("cannot
    # live in time" without one). Purely additive and read-only against
    # everything computed so far: reads `bills` and `phase2b_result`'s own
    # `per_customer_behavioral`, uses its own independently-seeded RNG
    # instances, and does not mutate `all_records`/`bills` or any other
    # ground-truth structure. Same seed (42, the function's own default) as
    # compute_emergent_bad_debt() below, so its success/failure pattern
    # matches the real ground truth exactly (proven by
    # tests/simulation/test_dd_collection_book.py's TestOutcomeSequence
    # MatchesGroundTruth suite, including the amendment-firing path).
    dd_collection_book = build_dd_collection_book(
        bills, phase2b_result.get("per_customer_behavioral", {})
    )

    # DD4a (atom DD_seasonal_cashflow_physics): the annual DD review as a
    # first-class LIVE event -- dd_review.py held complete review logic but had
    # zero live callers. run_annual_reviews drives it over the portfolio at
    # each customer's 12-month anniversary. Purely additive and read-only,
    # exactly like build_dd_collection_book above: reads only the company's own
    # issued `bills` (company-observable), draws no RNG, mutates nothing, and
    # changes no existing financial figure. DD4b, the household's response to a
    # large rise, is NOT routed from these events: the departure leg is PB4's
    # experienced shock at the renewal (`simulation/experienced_bill_shock.py`),
    # and cancellation, failed collections and complaints are the world's own
    # draw at that review (`simulation/dd_shock_response.py`, off by default),
    # carried to the arrears engine and the rails on the behavioural record.
    #
    # KNIFE pass 3 step 32 (§3aa, B13): this used to call the desk module
    # directly, which handed the world the +/-5% variance rule, the 15%
    # bill-shock threshold and the review book type. (That comment used to cite
    # "SLC 27B" for the +/-5%. There is no SLC 27B: the DUTY is SLC 27.15 and
    # the band is a modelling convention --
    # docs/market_research/what_a_supplier_holds_to_size_a_direct_debit.md.)
    # It now goes through
    # `company.interfaces.dd_review`, which takes the bills and returns the
    # SERIALISED review -- no company type crosses at all.
    opening_dd = _opening_dd_by_customer(_get_all_customers(), all_records)
    annual_dd_review = annual_dd_review_view(bills, opening_dd, churned_ids)

    # DD2 (atom DD_seasonal_cashflow_physics): the per-customer level-DD seasonal
    # credit/debit balance carried tick-by-tick, and the portfolio HELD-CREDIT
    # LIABILITY it aggregates to (summer credit builds, winter draws it down; the
    # positive balance is money owed back -- the "cash-rich but insolvent" tell).
    # Purely additive and read-only, EXACTLY like build_dd_collection_book and
    # run_annual_reviews above: reads only the company's own issued `bills`
    # (company-observable), draws no RNG, mutates nothing, and changes no existing
    # financial figure. It emits the held-credit-liability figure DD3 will book
    # into the double-entry chart and DD-H will weigh against believed solvency
    # (both the registered next gated steps, deliberately not wired here).
    #
    # SLC 21BA at a direct debit's charge recovery actions (2026-10-06): the final bill of an account
    # that left asks for its closing balance, so `churned_ids` names those actions. Whether the annual
    # review also seeks the balance is the company's switch (`dd_review.REVIEW_SEEKS_BALANCE`, on
    # since 2026-10-20); the book runs as the switch says, and `review_arms_from_run` publishes both
    # arms beside it so the bar can be read across them.
    #
    # The term records and forward readings are read only by the `own_forecast_plus_balance`
    # review rule; under the default rule they change nothing.
    dd_book_terms = forecast_inputs_from_run(phase2b_result)
    offsets_dual_fuel_legs = dual_fuel_offset_request(policy)
    # A bill in a spell off DD is paid on receipt, on the ledger's own key, so it is not in the book.
    dd_book_terms["dd_spells"] = dd_spells_from_run(
        {"bills": bills, "per_customer_behavioral": phase2b_result.get("per_customer_behavioral")})
    dd_balance_book = build_dd_balance_book(bills, opening_dd, churned_ids, **dd_book_terms,
                                            offsets_dual_fuel_legs=offsets_dual_fuel_legs)
    dd_back_billing_if_review_seeks_balance = {
        k: v for k, v in build_dd_balance_book(
            bills, opening_dd, churned_ids, seek_balance_at_review=True, **dd_book_terms,
            offsets_dual_fuel_legs=offsets_dual_fuel_legs,
        ).summary().items()
        if k.startswith("back_billing_") or k in ("seek_balance_at_review", "n_customers_barred")
    }

    # DD1 (atom DD_seasonal_cashflow_physics): the LEVEL (fixed) DD collection
    # made first-class -- the standing monthly amount actually SIZES a collection
    # record, landing on the customer's staggered payment day. Consumes DD2's
    # balance book (so the standing-DD chain is IDENTICAL by construction, no
    # drift), reads no other structure, draws no RNG, mutates nothing, and
    # changes no existing figure. This is the Fixed-DD counterpart to
    # build_dd_collection_book above (which is Variable DD: raw bill sizes it).
    # N23 (2026-11-08): no level collection before the leg's supply starts.
    dd_level_collection_book = build_dd_level_collection_book(dd_balance_book, supply_starts(bills))
    # N20 (2026-11-04): the households the world put on a level amount pay it. The page ledger and
    # the books read this one schedule; every other DD account keeps paying each bill.
    # Step 2b (2026-11-08): the schedule is the one phase 2b collected, asked of this book's door as
    # each month posted; the rebuild above stays for its reconcile and for runs that lack it.
    level_dd_schedule, level_dd_schedule_reconcile = level_dd_schedule_from_the_loop(
        phase2b_result.get("level_dd_collected_in_loop"),
        level_dd_collections(dd_level_collection_book, pays_a_level_direct_debit))

    # Phase 3 (CORE_FIDELITY_PHASES.md item 1): meter-read arrival/
    # estimation/failure events, one per bill -- company-observable data
    # layer only, does not alter settlement-based revenue recognition above.
    #
    # 2026-08-15 (EP8 finding): the log is now PROJECTED from the events the
    # bills above were assembled from, not re-derived by a second call to
    # `simulate_read` off the same seed. The re-derivation could not see the
    # SLC 21B final-read override that only the billing call site applies, so
    # it published `estimated` for three periods whose own bill said `actual`.
    # One stream, two readers -- and the same shape a real DUIS/n3rgy adapter
    # forces, since a real transport answers a request once (EP8's own
    # "transport-only swap" promise depends on there being ONE request).
    all_customers_for_meter_type = _get_all_customers()
    # WALLED_INTERFACES reference-flow conversion (W4_1_typed_adapters): the
    # meter-read crossing now travels as versioned typed messages
    # (tools.meter_read_port.MeterReadMessage) rather than raw dicts. This is a
    # transport-shape change only -- `to_log_entry()` is a lossless identity on
    # the pre-conversion dict, so every downstream consumer of `meter_read_log`
    # is unaffected. Migrating those consumers to accept the message directly
    # is the follow-on "generalize the pattern" step, not done here.
    meter_read_messages = [
        MeterReadMessage.from_log_entry(entry)
        for entry in meter_read_log_from_events(billed_read_events)
    ]
    meter_read_log = [
        message.to_log_entry(include_schema_version=True)
        for message in meter_read_messages
    ]

    customer_segments = {
        c["customer_id"]: c.get("segment", "resi") for c in all_customers_for_meter_type
    }

    # Phase QD: replace the flat get_bad_debt_rate() formula baked into
    # all_records by run_phase2b's real-time settlement loop with the real,
    # emergent bad debt from the same payment/arrears model that drives the
    # per-customer billing ledger (tools.generate_billing_ledger) -- so the
    # board-reported bad_debt_gbp is an outcome of simulated payment
    # behaviour, not a calibrated assumption.
    # Each closed account's balance at its final bill, per fuel, from the same walk that writes it
    # off (home_moves.md s.8.8a): owed positive, credit negative.
    # A leaver on the level schedule closes on its one balance, what it paid against what it was
    # billed, not on the walk's paid-at-face bills (home_moves.md s.8.8b).
    closing_balances: dict[str, float] = {}
    last_level_collection: dict = {}
    # The day the last money each credit counts arrived: the refund waits for it (s.8.8d).
    money_in: dict = {}
    # Each leaver's collected bills, so the set-off reads a bill collected after the refund as owed.
    later_cash: dict = {}
    # Each switching standard payment the company paid by account credit (reg 8(2)) is netted on
    # the won leg's ledger by the same walk; one with no ledger is refused and published with its
    # reason, never booked as a bare cost (switching_mechanics_2026-10-25.md s.6).
    switching_credits, switching_refused = account_credits_from_switching_payments(
        phase2b_result.get("switching_gsop_payments", []),
        {b["customer_id"] for b in bills},
        phase2b_result.get("won_switches_not_supplied", []))
    phase2b_result["switching_gsop_credits_refused"] = switching_refused
    emergent_bad_debt_by_line = emergent_bad_debt_lines(
        bills,
        phase2b_result.get("per_customer_behavioral", {}),
        churned_ids,
        closing_out=closing_balances,
        level_dd_collections=level_dd_schedule,
        last_collection_out=last_level_collection,
        money_in_out=money_in,
        later_cash_out=later_cash,
        account_credits=switching_credits,
    )
    # A closed account the ledger holds in credit is refunded from that balance (reg 6D), so the
    # refund log and the debt the P&L writes off are one book (home_moves.md s.8.8a).
    credit_refund_log = generate_credit_refund_log(bills, customer_segments, closing_balances,
                                                   last_collection=last_level_collection,
                                                   money_in=money_in, later_cash=later_cash)
    # A closing household's credit on one fuel paid its debt on the other before the refund
    # (home_moves.md s.8.8e). The set-off is netted inside the debt leg's own walk, so the walk is
    # run again with it: the close write-off, the debt recovery and the page's case all fall by it.
    # `closing_balances` stays the first walk's, the balance at close before the set-off.
    closing_set_offs = set_offs_from_refund_log(credit_refund_log)
    if closing_set_offs:
        emergent_bad_debt_by_line = emergent_bad_debt_lines(
            bills,
            phase2b_result.get("per_customer_behavioral", {}),
            churned_ids,
            level_dd_collections=level_dd_schedule,
            set_offs=closing_set_offs,
            account_credits=switching_credits,
        )

    # Phase [debt-branch, docs/design/PROCESS_MODEL.md Section 4]: real
    # post-write-off DCA recovery / debt-sale proceeds, applied as a
    # reduction to the bad debt just written off above -- same bills/
    # behavioral/churned inputs as compute_emergent_bad_debt() so the two
    # line up on the identical set of written-off cases.
    debt_recovery = compute_debt_recovery(
        bills,
        phase2b_result.get("per_customer_behavioral", {}),
        churned_ids,
        level_dd_collections=level_dd_schedule,
        set_offs=closing_set_offs,
        account_credits=switching_credits,
    )
    # Both applied here, by one call that also returns each customer's lines -- write-off at
    # close, statute-barred, leg 4b provision, placeholder released, DCA recovery -- so a
    # reader can decompose an account's arrears charge instead of inferring it by subtraction.
    phase2b_result["arrears_lines_by_customer"] = book_arrears_lines(
        all_records, emergent_bad_debt_by_line, debt_recovery)

    # THE LAST STAGE THAT MUTATES `all_records` HAS NOW RUN, so the scalars the settlement loop
    # froze at `run_phase2b.py:2506-2510` are stale from here on. Re-derive them from the rows
    # as the rows now stand, and keep the pre-mutation reads under `provisioned_*` names.
    #
    # 2026-08-28, class `figures_on_a_superseded_clock`. Until this line existed, one run dict
    # carried two clocks under one set of names, and which one a reader got depended on whether
    # the code they were reading walked the rows or read the summary. That published the same
    # GBP 39,962.17 discrepancy twice in two days -- inside the value-cycle A/B artefact, and on
    # the live site, where `starting_treasury_gbp + total_net_gbp` did not equal
    # `final_treasury_gbp`. It is repaired HERE and not at either consumer, because
    # `saas/reporting/annual_report.py`, `saas/reporting/segment_report.py` and
    # `tools/run_frozen_baseline.py` all read those names and the next consumer to be written
    # would have been free to reintroduce it. See `simulation/settlement_clocks.py`.
    refresh_settlement_scalars(phase2b_result)

    # KNIFE pass 3 (`A_composition_lift` step 16, 2026-08-11, register §3k): the
    # supplier's billing-experience layer moved to
    # `company/analytics/billing_experience_view.py`, reached through
    # `company/interfaces/billing_experience.py`. Which of its customers this
    # supplier calls a credit risk, what it provisions against them, when it
    # expects to be paid, and how it models a confusing bill becoming a
    # complaint are its OWN beliefs -- it changes all four without telling
    # anyone, and is wrong about them routinely.
    #
    # Taken as a group for a WEAKER reason than the customer-value four, and the
    # weaker reason is stated rather than borrowed: these two are independent of
    # each other, so no intermediate would have been stranded by cutting them
    # singly. They share one input (`bills`) and one question, and two doors
    # onto the same argument list would be two doors for no gain.
    #
    # `bills` crosses UNFILTERED, deliberately -- the close's Tier-1 issuance
    # gate ~120 lines below partitions the same list, and applying that filter
    # here for symmetry would silently move the bad-debt provision. Pinned by a
    # mutation in the seam test, not by this comment.
    billing_experience = build_billing_experience_view(bills)
    payment_behaviour = billing_experience.payment_behaviour
    contact_model = billing_experience.contact_model

    # Phase 3 (CORE_FIDELITY_PHASES.md item 4): contact-centre first-response
    # time, distinct from feedback_survey's complaint *resolution* timer --
    # the world's own contact propensity (simulation/contact_propensity.py) is
    # the trigger, and this adds the channel + first-response latency layer.
    #
    # 2026-08-13, register §3k's named leak repaired: this used to pass
    # `contact_model` -- the SUPPLIER'S ESTIMATE of its own contact rate -- so
    # the world's actual contact events were drawn off a number the company
    # chose (the B2/B3 inversion, third application of
    # `B3_world_needs_its_own_cap_physics` after §3g and §3e). `contact_model`
    # is still built above and still crosses back as the company's BELIEF; what
    # it no longer does is constitute the outcome. The belief-vs-truth gap that
    # was zero by construction is now scoreable -- `tools/couple_contact.py`.
    # WALLED_INTERFACES reference-flow conversion (W4_1_typed_adapters, third
    # flow): the customer-contact crossing now travels as versioned typed
    # messages (tools.contact_centre_port.ContactCentreMessage) rather than raw
    # dicts. Transport-shape change only -- `to_log_entry()` is a lossless
    # identity on the pre-conversion dict, so the downstream consumer of
    # `contact_centre_log` (annual_report.py's SLC 25C SLA-breach check) is
    # unaffected. All fields are company-observable contact-centre operational
    # data; unlike meter reads / the acquisition funnel there is no SIM-internal
    # ground-truth field on this seam.
    contact_centre_messages = [
        ContactCentreMessage.from_log_entry(entry)
        for entry in generate_contact_centre_log(bills)
    ]
    contact_centre_log = [
        message.to_log_entry(include_schema_version=True)
        for message in contact_centre_messages
    ]

    all_customers = _get_all_customers()

    # KNIFE pass 3 (`A_composition_lift` step 15, 2026-08-11, register §3j): the
    # supplier's customer-value layer moved to
    # `company/analytics/customer_value_view.py`, reached through
    # `company/interfaces/customer_value.py`. How this supplier apportions cost
    # to a customer, what it believes about who will leave, what it will pay to
    # keep a mover, and what it thinks its book is worth are its OWN models --
    # it changes all four without telling anyone, and gets them wrong without
    # the world noticing. The world's half is what it owns: the settled records
    # and the customer book, handed over as data.
    #
    # Taken as a GROUP because the four are one process with a dependency chain
    # inside it (home-move needs churn; enterprise value needs churn AND cost to
    # serve). Cutting them singly would leave the world holding the intermediate
    # beliefs and threading them back in -- a seam that publishes a PULL.
    #
    # `PRICE_DIFFERENTIAL_PCT` is PASSED, never read across the wall, so no world
    # constant sets the supplier's market position.
    # EP5 step 3: built here, before the view, so the per-customer arm reads each month's
    # electricity cost at the run the close books (the true-up spread pro rata to cost), not the
    # records' true (RF) cost. The close below still posts `all_records` and adds the book-level
    # true-ups itself; the view copies the records it re-prices, so nothing is booked twice.
    _, settlement_runs_by_month, _ = build_settlement_revision_log(
        [r for r in all_records if r.get("commodity", "electricity") != "gas"],
        meter_read_log,
        value_field="wholesale_cost_gbp",
        meter_type="non_HH",
    )
    settlement_runs = SettlementRunFeed(settlement_runs_by_month)
    customer_value = build_customer_value_view(
        all_records, all_customers, PRICE_DIFFERENTIAL_PCT, settlement_runs=settlement_runs,
    )
    cost_to_serve = customer_value.cost_to_serve
    churn_risk = customer_value.churn_risk
    home_move_win_rates = customer_value.home_move_win_rates
    enterprise_value = customer_value.enterprise_value

    avg_clarity = sum(b["clarity_score"] for b in bills) / len(bills)
    shocked = [b for b in bills if b["bill_shock_pct"] is not None]
    avg_bill_shock = sum(b["bill_shock_pct"] for b in shocked) / len(shocked) if shocked else 0.0
    total_bad_debt = sum(
        record["bad_debt_provision_gbp"]
        for records in payment_behaviour.values()
        for record in records
    )

    print("\n" + "=" * 60)
    print("=== Phase 4c billing experience layer (full portfolio) ===")
    print("=" * 60)

    print(f"\nBills generated:                 {len(bills)}")
    print(f"Average clarity score:            {avg_clarity:>12.3f}")
    print(f"Average bill shock (where shown): {avg_bill_shock:>12.1%}")
    print(f"Total bad debt provision:        £{total_bad_debt:>12.2f}")
    print(f"Avg complaint probability:        {contact_model['portfolio']['avg_complaint_probability']:>12.3f}")
    print(f"Service quality score:            {contact_model['portfolio']['service_quality_score']:>12.3f}")
    print(f"Enterprise value (4b):           £{enterprise_value['portfolio']['enterprise_value_gbp']:>12.2f} "
          f"across {enterprise_value['portfolio']['account_count']} billing accounts")
    print(f"Cost to serve (portfolio):       £{cost_to_serve['portfolio']['cost_to_serve_gbp']:>12.2f}")
    # BOTH cost bases, each under its own name (2026-08-17 margin-basis
    # finding). This line used to read `net_margin_gbp` -- a key
    # `saas/cost_to_serve.py` deleted precisely so an un-migrated reader would
    # raise instead of silently printing a contribution margin as a net one.
    # It raised: 28 scheduled producer runs died here across four days, because
    # the rename's producer half was salvaged off the shared tree while this
    # reader stayed behind.
    print(f"Contribution (gross - CTS):      £{cost_to_serve['portfolio']['contribution_margin_gbp']:>12.2f}")
    print(f"Net of ALL attributable costs:   £{cost_to_serve['portfolio']['net_of_all_costs_margin_gbp']:>12.2f}")

    print(f"\n{'Account':<8} {'Bills':>6} {'AvgClarity':>11} {'CreditRisk':>11} {'BadDebt£':>10}")
    for customer in CUSTOMERS:
        customer_id = customer["customer_id"]
        customer_bills = [b for b in bills if b["customer_id"] == customer_id]
        if not customer_bills:
            continue
        avg_customer_clarity = sum(b["clarity_score"] for b in customer_bills) / len(customer_bills)
        credit_risk = payment_behaviour[customer_id][0]["credit_risk"]
        bad_debt = sum(r["bad_debt_provision_gbp"] for r in payment_behaviour[customer_id])
        print(
            f"{customer_id:<8} {len(customer_bills):>6} {avg_customer_clarity:>11.3f} "
            f"{credit_risk:>11} {bad_debt:>10.2f}"
        )

    # Phase 8a: merge acquisition_spend and fixed_cost events into the ledger
    # CTS reconciliation fix (docs/staging/drafts/NEXT_PHASE.md option B):
    # also emit monthly cost_to_serve_event totals so ledger account 6100
    # ("Cost to Serve") stops always netting to £0 against the non-zero
    # figure `cost_to_serve` (above) already reports for pricing/CLV.
    #
    # Step 15 moved the COMPUTATION of this schedule earlier, inside the
    # customer-value view, because it is the same supplier model that produces
    # the cost-to-serve figure itself. The identity claim for moving it is that
    # its inputs (`all_records`, `all_customers`) are the same at both points --
    # checked, not asserted, by `test_nothing_between_the_view_and_the_close_
    # touches_the_record_list` in the seam test, which parses this function.
    cost_to_serve_ledger_events = customer_value.cost_to_serve_ledger_events

    # KNIFE pass 3 (`A_composition_lift` step 14, 2026-08-11): the supplier's
    # month-end close moved to `company/finance/accounting_close.py`, reached
    # through `company/interfaces/accounting_close.py`. The Tier-1 issuance
    # gate, the chart of accounts, the P&L derivation and the billed-clock
    # reconciliation are the company's own routine, not world physics. What is
    # left here is the world's half: hand over the settled records and the
    # spend/cost-to-serve schedules, take back the closed books.
    #
    # The BILL_TO_LEDGER_LINKAGE.md reasoning that used to be inlined here
    # (a HELD bill has not been issued, so its revenue must not be recognised;
    # `bills` itself stays the full unfiltered list for every other consumer)
    # moved WITH the gate it justifies, into that module's docstring.
    # EP5 step 2: the world publishes its settlement runs. The initial run is the true electricity
    # cost scaled by the book-month's billed-estimate-to-true consumption (the stand-in for the data
    # aggregator's EAC, a GAP), and R1..RF true it up on Elexon's timetable. The company reads them
    # only through the feed, which answers for runs published by the date asked
    # (`docs/market_research/elexon_settlement_run_timetable_verified.md`).
    books = close_the_books(
        all_records,
        bills,
        acquisition_spend_events=phase2b_result.get("acquisition_spend_events", []),
        market_stabilisation_charge_events=phase2b_result.get(
            "market_stabilisation_charge_events", []),
        fixed_cost_events=phase2b_result.get("fixed_cost_events", []),
        cost_to_serve_ledger_events=cost_to_serve_ledger_events,
        # R2 (2026-08-28): business acquisition's cost is a broker trail per kWh billed, not
        # a one-off at signup, so it is accrued HERE, over this run's settled volume, rather
        # than emitted by run_phase2b's churn branch with the rest of the spend schedule.
        broker_commission_events=broker_commission_schedule(
            settled_records=all_records, customers=all_customers,
        ),
        # SLC 21BA on direct debit: the bars the balance book took at its recovery actions, with
        # the review as built. The other arm of the review toggle is published, not booked.
        # Only a level account carries the balance a bar acts on: a variable one pays each bill, and
        # its arrears are the engine's write-offs. Booking its bar too wrote off revenue twice.
        back_billing_bars=[b for b in dd_balance_book.bar_actions
                           if b["customer_id"] in level_dd_schedule],
        level_dd_collections=level_dd_schedule,
        settlement_runs=settlement_runs,
    )
    ledger_events = books.events
    ledger_pnl = books.pnl
    ledger_meta = books.meta

    # WHICH RATES IN THIS RUN WERE STAND-INS (2026-08-14, WORKER_FINDING_THE_COST_STACK_CLAMPS_
    # SILENTLY_INSIDE_ITS_OWN_RUN_WINDOW). Computed HERE, on the sim side, because `saas/` never
    # imports `simulation/`: the renderer cannot ask the tables what they cover, so the world has
    # to state it in what it hands over. Measured off the run's OWN settlement window rather than
    # a constant, so extending the tables or moving the window changes the published statement
    # without anyone editing prose.
    _settled = [r["settlement_date"] for r in phase2b_result["all_records"]]
    policy_cost_coverage = (
        _policy_costs.coverage_report(min(_settled), max(_settled)) if _settled else {}
    )

    return {
        "phase2b": phase2b_result,
        "policy_cost_coverage": policy_cost_coverage,
        # EP5 step 3: each account's share of the electricity true-ups the close booked, GBP
        # (positive = cost above the records'). The report's per-customer P&L subtracts it.
        "settlement_true_up_by_customer": customer_value.settlement_true_up_by_customer,
        # EP5: booked cost by month per book, the runs published by the close, and each
        # account's monthly cost, so S2-b and the 2022 one-account table are read from the run.
        "ep5_cost_by_month": ep5_cost_by_month(
            ledger_meta["settlement_position"], settlement_runs, all_records),
        "bills": bills,
        "dd_collection_book": _serialize_dd_collection_book(dd_collection_book),
        "annual_dd_review": annual_dd_review,
        # The opening DD each account was given, exactly as both books above were fed
        # it. Handed over so `tools/dd_opening_arms` measures the amounts this run
        # USED: the rate sold is read from `all_records`, which no run output carries,
        # so an instrument re-deriving from customers alone measures the cap fallback.
        "opening_dd_by_customer": opening_dd,
        # The registration figure each opening was sized on, after phase 2b's registry-EAC
        # rewrite. `tools/dd_opening_arms` runs in another process and cannot see the rewrite
        # on a fresh `live_population()`; it reads this instead of re-drawing the band.
        "opening_registry_kwh_by_customer": {
            c["customer_id"]: (c.get("eac_kwh") if c.get("commodity", "electricity")
                               == "electricity" else c.get("aq_kwh"))
            for c in _get_all_customers() if c.get("customer_id")
        },
        "dd_balance_book": dd_balance_book.serialise(),
        "dd_back_billing_if_review_seeks_balance": dd_back_billing_if_review_seeks_balance,
        "dd_level_collection_book": dd_level_collection_book.serialise(),
        "level_dd_collections": level_dd_schedule,
        "level_dd_schedule_reconcile": level_dd_schedule_reconcile,
        "meter_read_log": meter_read_log,
        **({"theft_screen": theft_screen} if theft_screen is not None else {}),
        # D48: billed against what the reads later showed, by kind -- read off the assembled
        # bills, the same set the read log above is projected from.
        "billing_accuracy": billing_accuracy(bills, direct_debit_money_line(
            dd_balance_book.back_billing_accounts,
            unmeasured_accounts=len(dd_balance_book.unestimated_customers),
            seek_balance_at_review=dd_balance_book.seek_balance_at_review)),
        "credit_refund_log": credit_refund_log,
        "closing_balances": closing_balances,
        "move_out_final_bills": move_out_final_bills(
            bills, phase2b_result.get("home_move_outs"), credit_refund_log,
            closing_balances=closing_balances),
        "contact_centre_log": contact_centre_log,
        "payment_behaviour": payment_behaviour,
        "contact_model": contact_model,
        "cost_to_serve": cost_to_serve,
        "churn_risk": churn_risk,
        "home_move_win_rates": home_move_win_rates,
        "enterprise_value": enterprise_value,
        # EP1 -- the same book on three valuation bases, handed over in the ONE
        # published shape the estimator owns. Serialised here rather than in the
        # reporting layer because `saas/` never imports `simulation/` and the
        # `BookCLV` object dies with this process: what crosses is plain data, the
        # same discipline every other key in this dict follows.
        #
        # This key is what closes "computed on every run and read by nothing". It
        # sits BESIDE `enterprise_value`, which is still the figure the board and
        # the live site are published from -- swapping the number under a published
        # surface is a separate act needing evidence on the rendered value (R11),
        # not a side effect of giving the estimator a reader.
        "three_horizon_clv": customer_value.three_horizon_clv.as_published_dict(),
        # EP1's SAME estimate, recorded at each year end from what the supplier could
        # see THEN. The end-of-run table above can be reported and never GRADED: every
        # number in it was formed after everything that could refute it had happened.
        # Under the COUPLED TRIAD rule the gap is this atom's score, and a gap needs a
        # belief recorded BEFORE the outcome -- so without this key the ledger row
        # keyed `EP1_clv_three_horizon` had nothing of EP1's to grade, and pass 17
        # measured that it was silently grading `saas.clv_model.build_clv` instead.
        #
        # The point-in-time bound lives company-side, in the snapshot builder, which
        # is what `customer_value_view`'s own docstring said a caller routing a
        # point-in-time decision would have to do. The world hands over the same two
        # things it already hands over and learns nothing new by the call. Measured
        # cost of the full ten-year series on a 258-account book: 0.2s.
        "three_horizon_clv_snapshots": build_three_horizon_clv_snapshots(
            all_records, all_customers, PRICE_DIFFERENTIAL_PCT
        ),
        "price_differential_pct": PRICE_DIFFERENTIAL_PCT,
        "ledger_events": ledger_events,
        "ledger_pnl": ledger_pnl,
        "ledger_meta": ledger_meta,
        "won_successor_activations": phase2b_result.get("won_successor_activations", {}),
        # Phase 8a: growth mandate outputs
        "acquisition_spend_events": phase2b_result.get("acquisition_spend_events", []),
        "fixed_cost_events": phase2b_result.get("fixed_cost_events", []),
        "acquired_customers": phase2b_result.get("acquired_customers", []),
        "growth_mandate": phase2b_result.get("growth_mandate", "flat"),
    }


# `_git_commit_hash()`, `save_run_output_json()` and the `--save-json` CLI that
# used to live here moved to `tools/run_annual_report.py` and
# `tools/run_phase4c_pipeline.py` (KNIFE pass 1, 2026-08-09). Reducing this
# module's output through `saas.reporting.annual_report.extract_report_data`
# was the return edge that closed the reporting import cycle; a composition of
# the two layers belongs above both of them, not inside the run module. This
# module is now a pure library — `main()` runs the pipeline and returns its
# output dict.

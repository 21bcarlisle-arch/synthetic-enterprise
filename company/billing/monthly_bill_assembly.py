"""Monthly bill assembly — the supplier's OWN billing run.

WHY THIS LIVES COMPANY-SIDE (KNIFE pass 3, `A_composition_lift`, step 11,
2026-08-10). Assembling a customer's monthly bill from that customer's settled
records is a supplier's own work: it decides the billing period, whether the
bill goes out on a real read or an ESTIMATE, and — when a real read finally
arrives — how a run of estimated bills is reconciled under the SLC 21BA
back-billing cap. None of that is world physics; every line of it is the
company's own routine, which a real supplier is free to change without telling
anyone. It sat in `simulation/run_phase4c_on_phase2b.py` for composition
reasons, where it reached into `company/billing/` and `saas/` for three of that
module's thirteen wall crossings.

THIS IS THE EMITTER TWO OTHER DESIGNS WERE WAITING ON. `B5` (collections tone)
and `B4` (DD review outcome) each recorded, in their own seam modules, that
they could deliver only a PULL and not the PUSH their design asks for, for one
structural reason stated identically in both: there was no company-side bill
emitter to stamp an attribute onto, because bill emission itself sat on the SIM
side. It no longer does. Both docstrings are updated in the same commit; the
pushes themselves are separate work and are NOT done here.

WHAT DID NOT MOVE, AND WHY THAT IS THE POINT. Whether a meter read actually
ARRIVES is world physics — a supplier observes reads, it does not decide them.
So this module never imports the simulated world. It receives a `ReadArrivalFeed`
(below) from its caller and asks it what arrived. That inversion is the whole
cut: had `build_monthly_bills` been moved with its `simulation.meter_reads`
imports intact, it would have traded three class-(b) crossings for three
class-(a) ones — the STRICTLY FORBIDDEN direction, which is at zero and stays
there.

BEHAVIOUR IS UNCHANGED AND THAT IS BY CONSTRUCTION, NOT BY ASSERTION. The feed
is injection, not reimplementation: the world-side adapter
(`simulation.meter_reads.SimulatedReadFeed`) calls the same
`meter_type_for_customer` / `simulate_read` with the same arguments in the same
order as the inlined code did, so the identical objects come back. There is no
seed to re-derive and no second code path to keep in step — the deliberate
difference from the read DUPLICATION this module's own docstring below still
records as a follow-up.

Epistemic note, because this module reads `true_*` fields: an ESTIMATED bill
carries the true-vs-billed pair for divergence analytics only (same treatment
as `MeterReadMessage.true_consumption_kwh` — see `tools/meter_read_port.py`).
The one place a true figure drives a DECISION is `_resolve_catchup`, and it
does so only once an ACTUAL read has arrived — at which point the real
consumption is genuinely known to the supplier, which is what a catch-up bill
IS.
"""

from __future__ import annotations

import collections
import dataclasses
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Protocol, runtime_checkable

from company.billing.account_adjustment_register import (
    AccountAdjustmentRecord,
    AdjustmentDirection,
    AdjustmentStatus,
    AdjustmentType,
)
from company.billing.back_billing import (
    BackBillingAssessment,
    BackBillingReason,
    RecoveryPeriod,
    barred_unrecovered_gbp,
)
from company.billing.dual_fuel_bill import period_first_day, vat_rate_for_supply
from company.billing.gas_volume_conversion import conversion_terms, kwh_from_volume
from company.billing.pre_bill_validation import release_on_measured_rate, validate_bill
from company.billing.read_duty_register import read_instruction_due
from company.billing.theft_indicator import screen_billing_run
from company.billing.unread_month_estimate import (
    BSC_BLEND_PROFILE_CLASSES,
    ECONOMY_7_REGISTERS,
    GAS_AQ_MIN_ADVANCE_DAYS,
    MIN_ADVANCE_DAYS,
    annualised_advance_kwh,
    annualised_register_advance_kwh,
    bsc_blended_eac_kwh,
    estimate_unread_kwh,
    estimate_unread_register_kwh,
    opening_estimate_kwh,
    opening_register_estimate_kwh,
    profile_weight,
    refuse_spar_outside_the_range,
    same_period_advance,
    split_on_register_shape,
)
from company.interfaces.supply_book import registered_point as get_customer
from company.pricing.tou_desk import meter_is_economy_7
from saas.bill_generator import (
    BILL_SHOCK_PENALTY_FACTOR,
    CHARGED_AT_THE_METER,
    MAX_CLARITY_SCORE,
    MIN_CLARITY_SCORE,
    PREPAYMENT_CHANNEL,
    TOU_BANDS,
    bill_movement,
    generate_bill,
)

__all__ = [
    "CATCHUP_MATERIALITY_THRESHOLD_GBP",
    "ReadArrival",
    "ReadArrivalFeed",
    "build_monthly_bills",
]


@runtime_checkable
class ReadArrival(Protocol):
    """What the company can see about one customer-period's read.

    Structural on purpose: the world's own `MeterReadEvent` satisfies it as-is,
    so nothing had to change shape for this cut. The company reads exactly these
    three attributes and nothing else.
    """

    status: str
    estimated_consumption_kwh: float | None
    consecutive_estimated_count: int
    # On an actual GAS read, and only there, the arrival also carries `read_unit` ("m3" | "hcf")
    # and `register_volume`, the meter's cumulative index: a gas meter registers volume, and the
    # supplier converts it (`company.billing.gas_volume_conversion`). Both or neither; None on an
    # estimated read. The index never falls and is counted from the change-of-supply read, which the
    # supplier holds at 0. Read with getattr, since an electricity feed has no reason to carry them.


@runtime_checkable
class ReadArrivalFeed(Protocol):
    """The supplier's meter-read feed, supplied by whoever runs the billing.

    In the simulation that is `simulation.meter_reads.SimulatedReadFeed`; going
    live it is a real D0010/DTC feed adapter, behind this unchanged Protocol —
    the same swap `tools/meter_read_port.py::MeterReadPort` was built for.
    """

    def meter_type_for(self, customer: dict | None) -> str:
        """The customer's meter type ('traditional' | 'smart' | ...)."""

    # Optional, and so not a Protocol member (a feed without it still satisfies the isinstance
    # check): `meter_in_force(customer_id, period_end, meter_type) -> str`, the meter on the supply
    # point at `period_end`. A supplier that exchanged a meter holds the date it did so in its own
    # metering record (unbilled_energy_and_revenue_assurance.md s.4e), so each bill prints the meter
    # in force on its read date. A feed without it means no exchange: the account's one type stands.
    # Likewise optional: `meter_exchanged_on(customer_id, period_end) -> str | None`, that record's
    # exchange date once `period_end` has reached it, which each bill from the exchange carries.

    def read_for(
        self,
        customer_id: str,
        period_end: str,
        meter_type: str,
        true_consumption_kwh: float,
        consecutive_estimated_count: int,
    ) -> ReadArrival:
        """Whether a read arrived for this customer-period, and what it said.

        Status only: an estimated arrival carries no figure the company bills
        (D48 slice 4). The estimate is `company.billing.unread_month_estimate`'s."""

    def final_read_for(
        self,
        customer_id: str,
        period_end: str,
        meter_type: str,
        true_consumption_kwh: float,
        consecutive_estimated_count: int,
    ) -> ReadArrival:
        """The read on the day an account leaves supply (SLC 27.17 final bill).

        The company decides WHEN one is asked for; the feed says whether it got
        one. It may answer estimated: a closing read is actual only where the
        meter is read remotely or the customer gives one.
        """

    def instructed_read_for(
        self,
        customer_id: str,
        period_end: str,
        meter_type: str,
        true_consumption_kwh: float,
        consecutive_estimated_count: int,
    ) -> ReadArrival:
        """The visit for a read the company instructed (SLC 21B.4: an NHHDC special read, D0005;
        a gas meter-reading agent's visit). Asked only under `instruct_reads=True`, and only where
        the period's own read was not actual. Whether the visit gets a read is the feed's answer.
        """


def _billing_month(settlement_date: str) -> str:
    """'YYYY-MM-DD' -> 'YYYY-MM'."""
    return settlement_date[:7]


def _year_ago_month(month: str) -> str:
    """'YYYY-MM' -> the same calendar month one year earlier."""
    yr, mo = month.split("-")
    return f"{int(yr) - 1}-{mo}"


def _prior_calendar_month(month: str) -> str:
    """'YYYY-MM' -> the immediately preceding calendar month (year rolls
    back at January)."""
    yr, mo = int(month[:4]), int(month[5:7])
    if mo == 1:
        return f"{yr - 1}-12"
    return f"{yr}-{mo - 1:02d}"


def _economy_7_register_kwh(settlement_records: list[dict]) -> dict[str, float]:
    """kWh on each Economy 7 register across `settlement_records`: what reading both registers gives."""
    return {r: sum(record.get("tou_%s_kwh" % r, 0.0) for record in settlement_records)
            for r in ECONOMY_7_REGISTERS}


def _estimated_settlement_records(
    settlement_records: list[dict], ratio: float, commodity: str,
    register_ratios: dict[str, float] | None = None,
) -> list[dict]:
    """Rescale real settlement records to reflect an ESTIMATED consumption
    quantity while preserving (a) the real per-MWh commodity unit rate and
    (b) the fixed daily standing charge exactly.

    Each record's `consumption_kwh` and its commodity portion of `revenue_gbp`
    are scaled by `ratio` (estimated_kwh / true_kwh); the standing-charge field
    is left untouched (a fixed daily charge does not move with metered volume).
    Because commodity revenue and consumption scale by the identical factor, a
    bill built from these records has the SAME average unit rate as the true
    bill -- the estimate is priced at the real rate, only the quantity differs.
    This is the point of D3 step 1: the estimate-labelled bill no longer mixes
    true consumption into an estimate, collapsing the unit-rate divergence.

    `register_ratios` scales an Economy 7 meter's Day and Night rows each by its own register's
    estimate over its settled kWh, so the bill's split is the estimate's, not the unread month's.
    The world's daily record carries both registers, so each register field takes its own ratio and
    the record's kWh and money take the registers' weighted sum. One ratio per record (the first
    register found, always Day) scaled a storage home's Night by Day's ratio: 4,644 settled Night kWh
    printed as 27,914 on PROS-2017-0336's December 2017 estimate, cd4fc5b8d8 book.
    """
    sc_field = "gas_standing_charge_gbp" if commodity == "gas" else "standing_charge_gbp"
    scaled = []
    for record in settlement_records:
        kwh_ratio = money_ratio = ratio
        stem_ratio = dict.fromkeys((stem for stem, _ in TOU_BANDS), ratio)
        if register_ratios is not None:
            stem_ratio.update(register_ratios)
            kwh = sum(record.get("tou_%s_kwh" % r, 0.0) for r in ECONOMY_7_REGISTERS)
            charge = sum(record.get("tou_%s_unit_charge_gbp" % r, 0.0) for r in ECONOMY_7_REGISTERS)
            if kwh > 0:
                kwh_ratio = sum(record.get("tou_%s_kwh" % r, 0.0) * register_ratios[r]
                                for r in ECONOMY_7_REGISTERS) / kwh
            money_ratio = kwh_ratio if charge <= 0 else sum(
                record.get("tou_%s_unit_charge_gbp" % r, 0.0) * register_ratios[r]
                for r in ECONOMY_7_REGISTERS) / charge
        sc = record.get(sc_field, 0.0)
        commodity_portion = record["revenue_gbp"] - sc
        new_record = dict(record)
        new_record["consumption_kwh"] = record["consumption_kwh"] * kwh_ratio
        new_record["revenue_gbp"] = commodity_portion * money_ratio + sc
        # The Treasury's EPG share is per kWh, so it scales with the commodity it is a share of.
        if "hmt_epg_receipt_gbp" in record:
            new_record["hmt_epg_receipt_gbp"] = record["hmt_epg_receipt_gbp"] * kwh_ratio
        # A time-of-use estimate keeps the bands' split, so each register is estimated at its own
        # rate. The split is the settled one, which the company holds for a HH-settled ToU term.
        for stem, _label in TOU_BANDS:
            for field in ("tou_%s_kwh" % stem, "tou_%s_unit_charge_gbp" % stem):
                if field in record:
                    new_record[field] = record[field] * stem_ratio[stem]
        scaled.append(new_record)
    return scaled


def _estimate_records_at_tariff_rate(
    settlement_records: list[dict], est_kwh: float, commodity: str,
    by_register: dict[str, float] | None = None,
) -> list[dict] | None:
    """Price an estimate over a period whose settled rows hold no energy, at the rows' own tariff.

    `_estimated_settlement_records` scales the true rows, so it has nothing to scale when true kWh
    is 0 -- every B7 void stub. The rate here is `unit_rate_gbp_per_mwh`, the tariff the company
    sold or deemed, which `as_void_row` leaves in place. The estimate is spread evenly over the
    rows and the standing charge is untouched. `None` when any row carries no rate: the caller
    keeps its fallback rather than price at a number nobody set.

    On a pass-through term the row rate omits the policy and network costs that term adds to
    revenue, so the estimate is priced low. The company holds no tariff type at billing to tell.
    The catch-up corrects the total either way, since the void's true kWh is 0.
    docs/market_research/back_billing_and_liability.md §14.

    Inside the EPG the row rate is the Ofgem level the supplier receives, and the row's own receipt
    is 0.0 because its kWh is. The estimate's receipt is its kWh at the row's per-MWh receipt, so
    the household is charged the EPG, as on a scaled estimate.

    A two-rate meter's void row keeps its band key at 0 and its band's rate, so each row's share is
    written back to its band and the bill prints the meter's registers. `by_register` (an Economy 7
    meter's estimate per register) spreads each register over its own band's rows; without it the
    estimate is spread evenly. Left out, the stub printed one Anytime register while the meter's
    Day and Night opened at 0 on the next bill (OCC-23ee23cb44e4, OCC-7e06d09fc108, bb58608b91 book).
    """
    if any(record.get("unit_rate_gbp_per_mwh") is None for record in settlement_records):
        return None
    sc_field = "gas_standing_charge_gbp" if commodity == "gas" else "standing_charge_gbp"
    bands = [[stem for stem, _ in TOU_BANDS if "tou_%s_kwh" % stem in record]
             for record in settlement_records]
    rows_in_band = collections.Counter(stem for held in bands for stem in held)
    if by_register is None or set(by_register) != set(rows_in_band) or sum(by_register.values()) <= 0:
        # Without a per-register estimate only a one-band row has an unambiguous split.
        by_register = None if all(len(held) <= 1 for held in bands) else False
    priced = []
    for record, held in zip(settlement_records, bands):
        if by_register:
            band_kwh = {stem: est_kwh * by_register[stem] / sum(by_register.values())
                        / rows_in_band[stem] for stem in held}
        elif by_register is None and held:
            band_kwh = {held[0]: est_kwh / len(settlement_records)}
        else:
            band_kwh = {}
        share_kwh = sum(band_kwh.values()) if band_kwh else est_kwh / len(settlement_records)
        new_record = dict(record)
        commodity_gbp = record["unit_rate_gbp_per_mwh"] * share_kwh / 1000.0
        if band_kwh:
            commodity_gbp = 0.0
            for stem, kwh in band_kwh.items():
                rate = _band_rate_gbp_per_mwh(record, stem, len(held))
                new_record["tou_%s_kwh" % stem] = kwh
                new_record["tou_%s_unit_charge_gbp" % stem] = rate * kwh / 1000.0
                commodity_gbp += rate * kwh / 1000.0
        new_record["consumption_kwh"] = share_kwh
        new_record["revenue_gbp"] = commodity_gbp + record.get(sc_field, 0.0)
        if "hmt_epg_receipt_gbp_per_mwh" in record:
            new_record["hmt_epg_receipt_gbp"] = (
                record["hmt_epg_receipt_gbp_per_mwh"] * share_kwh / 1000.0)
        priced.append(new_record)
    return priced


def _band_rate_gbp_per_mwh(record: dict, stem: str, bands_on_row: int) -> float:
    """One band's rate on a row. A half-hour's row is charged at its own band's rate. A day folded
    from a two-rate term carries its opening rate and its extremes (`fold_to_days`), and the cheap
    band is the off-peak one by the term's construction (`tou_rates` is (peak, off-peak))."""
    if bands_on_row <= 1:
        return record["unit_rate_gbp_per_mwh"]
    field = ("unit_rate_min_gbp_per_mwh" if stem in ("night", "offpeak")
             else "unit_rate_max_gbp_per_mwh")
    return record.get(field, record["unit_rate_gbp_per_mwh"])


# How many of the account's latest actual-read periods an estimate is derived from. The same three
# the feed's flat estimate used, so the seasonal shape is the one thing the estimate changed.
ESTIMATE_WINDOW_READS = 3


def _annotate_billing_basis(bill: dict, event, true_bill: dict) -> dict:
    """Additive D3 provenance on a bill dict -- existing fields untouched.

    Every bill gains `billing_basis` ("actual" | "estimated"). An estimated
    bill also carries the TRUE-vs-BILLED pair so the divergence is directly
    measurable (and so step 2, actual-read catch-up rebilling, has the true
    figures it will reconcile against once a real read arrives).
    """
    annotated = dict(bill)
    annotated["billing_basis"] = event.status
    if event.status == "estimated":
        annotated["true_consumption_kwh"] = true_bill["total_consumption_kwh"]
        annotated["true_commodity_amount_gbp"] = true_bill["commodity_amount_gbp"]
        annotated["true_total_amount_gbp"] = true_bill["total_amount_gbp"]
        annotated["true_vat_gbp"] = true_bill["vat_gbp"]
        annotated["estimated_consumption_kwh"] = event.estimated_consumption_kwh
        annotated["consecutive_estimated_count"] = event.consecutive_estimated_count
    return annotated


def _charged_at_the_meter(true_bill: dict, event) -> dict:
    """The period as the prepayment meter charged it: the true bill, with its basis named.

    The settlement read is a separate matter and is kept beside it: whether a read reached the
    supplier, and the run of unread periods, which the read duty register still counts (21B.3
    exempts electricity prepayment; UNC TPD M5.9.14 does not exempt gas)."""
    charged = dict(true_bill)
    charged["billing_basis"] = CHARGED_AT_THE_METER
    charged["settlement_read_status"] = event.status
    charged["consecutive_estimated_count"] = (
        event.consecutive_estimated_count if event.status == "estimated" else 0)
    return charged


# A DISPLAY flag only (`catchup_is_material`), never a gate on what is charged. A bill on an actual
# read charges closing read less the last billed read, so the estimates' error is inside its own
# advance and no source lets a supplier leave part of it off (SLC 21B.1; how_a_supplier_shapes_an_
# estimate_for_an_unread_month.md section 9, which labels any floor a GAP). Gating on this once
# dropped 2,747 of 6,452 corrections and left 92,490 kWh never billed or refunded.
CATCHUP_MATERIALITY_THRESHOLD_GBP = 5.0


# What the back-billing limit is measured against, stamped on the catch-up so the pre-bill
# invariant re-derives it by the same comparator (docs/market_research/back_billing_and_liability.md).
BASIS_ESTIMATE_ERROR = "pay_on_bill_true_vs_billed"
BASIS_DD_SHORTFALL = "direct_debit_true_vs_collected"
# A direct-debit run whose collections were not handed in -- every production run, because
# `simulation.dd_balance_book` builds the collections from these bills, after. The catch-up is on a
# statement, which is not a charge recovery action, so nothing is written off here: the bar is
# taken on the balance book at the final bill (or the review, if it seeks the balance) and booked
# from there. Writing the estimate error off here as well, as this basis once did, barred the wrong
# quantity (Scenario B) and would now take it twice.
BASIS_DD_AT_RECOVERY_ACTION = "direct_debit_barred_at_the_charge_recovery_action"


def _resolve_catchup(
    customer_id: str,
    segment: str,
    pending_run: list[dict],
    billing_date_iso: str,
    payment_channel: str | None = None,
) -> dict | None:
    """D3 step 2: when an actual read arrives, reconcile a just-ended run of
    consecutive ESTIMATED bills against what they should have charged.

    `pending_run` is the list of estimated bills' own {period_start,
    period_end, true_total_amount_gbp, total_amount_gbp} since the customer's
    last actual (or forced-catch-up) read -- both totals already fully priced
    (VAT/non-commodity/standing charge included) by generate_bill(), so their
    difference is already correctly gross, no re-pricing needed.

    Undercharges (supplier owes itself more) are subject to the SLC 21BA
    12-month back-billing cap (company/billing/back_billing.py, reason
    ESTIMATED_READ_CORRECTED -- built for exactly this scenario, previously
    unwired). Overcharges (credit owed to the customer) are NEVER capped --
    the cap protects consumers from late supplier demands, it does not let a
    supplier withhold a refund (same real-world asymmetry already documented
    in company/billing/smart_meter_reconciliation.py's `recoverable_gbp`).

    THE COMPARATOR FOLLOWS THE PAYMENT METHOD (2026-10-06). For a customer who pays each bill,
    the bill is the demand, so what is barred is the old part of true use against billed, as
    above. For direct debit the bill is a statement and the DEBIT is the demand: what is
    barred is the old part of true charges against what the debit asked or took, each pending
    period carrying it as `recovered_gbp` (`back_billing.barred_unrecovered_gbp`). That write-off
    can arise on a catch-up in either direction, because it is about collection, not the estimate.

    Returns None if there was no estimated run to resolve (the common case:
    the customer's read arrived on time last period too).
    """
    if not pending_run:
        return None

    # `+ 0.0` normalises a floating-point -0.0 (a near-exact-zero sum can land
    # on negative zero) to plain 0.0 -- cosmetic, but a customer-facing "-0.0"
    # correction is a real, avoidable rendering artifact (Expert-Hour finding,
    # 2026-07-12).
    raw_delta_gbp = round(
        sum(p["true_total_amount_gbp"] - p["total_amount_gbp"] for p in pending_run), 2
    ) + 0.0
    period_start = pending_run[0]["period_start"]
    period_end = pending_run[-1]["period_end"]
    billing_date = datetime.fromisoformat(billing_date_iso).date()
    is_domestic = segment == "resi"

    write_off_adjustment: AccountAdjustmentRecord | None = None

    # The same reconciliation in ENERGY, which is what D48 measures. At the actual read the
    # register advance over the run is known; the run's per-month split is not, which is why
    # only the run totals are formed, and why the barred share is apportioned by days -- the
    # rule the money cap below applies (`BackBillingAssessment.barred_fraction`).
    # A run handed over in money only (a caller that predates the energy keys) gets None, not 0.
    has_energy = all("billed_kwh" in p and "used_kwh" in p for p in pending_run)
    run_billed_kwh = sum(p["billed_kwh"] for p in pending_run) if has_energy else None
    true_up_kwh = (
        sum(p["used_kwh"] for p in pending_run) - run_billed_kwh if has_energy else None
    )
    energy_assessment = BackBillingAssessment(
        account_id=customer_id,
        billing_date=billing_date,
        consumption_period_start=datetime.fromisoformat(period_start).date(),
        consumption_period_end=datetime.fromisoformat(period_end).date(),
        billed_amount_gbp=0.0,
        reason=BackBillingReason.ESTIMATED_READ_CORRECTED,
        is_domestic=is_domestic,
    )
    barred_kwh = (
        None if true_up_kwh is None
        else true_up_kwh * energy_assessment.barred_fraction if true_up_kwh > 0 else 0.0
    )

    is_dd = payment_channel == "direct_debit"
    has_collections = all("recovered_gbp" in p for p in pending_run)
    if not is_dd:
        basis = BASIS_ESTIMATE_ERROR
    elif has_collections:
        basis = BASIS_DD_SHORTFALL
    else:
        basis = BASIS_DD_AT_RECOVERY_ACTION
    recovery_periods: list[dict] | None = None

    if basis == BASIS_DD_SHORTFALL:
        recovery_periods = [
            {
                "period_start": p["period_start"],
                "period_end": p["period_end"],
                "true_charge_gbp": p["true_total_amount_gbp"],
                "recovered_gbp": p["recovered_gbp"],
            }
            for p in pending_run
        ]
        written_off_gbp = _dd_barred_gbp(recovery_periods, billing_date, is_domestic)
        chargeable_gbp = raw_delta_gbp - written_off_gbp
        cap_applied = written_off_gbp > 0
        direction = "undercharge" if raw_delta_gbp > 0 else "overcharge"
        # The bar is on money not collected; it is not an energy figure, so the energy measure
        # carries no barred kWh on this basis rather than the estimate comparator's.
        barred_kwh = None
        if written_off_gbp > 0:
            write_off_adjustment = _back_billing_write_off(
                customer_id, period_start, period_end, written_off_gbp, billing_date,
                "direct debit collected less than the true charges for consumption "
                f"in {period_start} to {period_end} that pre-dates the recoverable "
                "window -- the old shortfall is written off, not recovered",
            )
    elif basis == BASIS_DD_AT_RECOVERY_ACTION:
        chargeable_gbp = raw_delta_gbp
        written_off_gbp = 0.0
        cap_applied = False
        direction = "undercharge" if raw_delta_gbp > 0 else "overcharge"
        # Money, barred later and elsewhere; no energy figure is barred on the statement.
        barred_kwh = None
    elif raw_delta_gbp > 0:
        assessment = BackBillingAssessment(
            account_id=customer_id,
            billing_date=billing_date,
            consumption_period_start=datetime.fromisoformat(period_start).date(),
            consumption_period_end=datetime.fromisoformat(period_end).date(),
            billed_amount_gbp=raw_delta_gbp,
            reason=BackBillingReason.ESTIMATED_READ_CORRECTED,
            is_domestic=is_domestic,
        )
        chargeable_gbp = assessment.capped_amount_gbp
        written_off_gbp = assessment.written_off_gbp
        cap_applied = assessment.cap_applies
        direction = "undercharge"

        # ADVISOR_STEER_BACKBILLING_GATE.md item 1: "the unrecoverable
        # tranche is a WRITE-OFF -- a real P&L event (write-off machinery
        # exists since the C1 fix)". That machinery is
        # company/billing/account_adjustment_register.py's
        # AdjustmentType.BACK_BILLING_CREDIT -- built and tested, never
        # wired to this mechanism until now (R3: reuse the one real
        # write-off mechanism rather than invent a second, competing one).
        # Auto-applied, not pending-approval: SLC 21BA makes this
        # write-off a legal requirement, not a discretionary goodwill
        # spend the register's approval tiers were designed to gate.
        if written_off_gbp > 0:
            write_off_adjustment = _back_billing_write_off(
                customer_id, period_start, period_end, written_off_gbp, billing_date,
                f"consumption period {period_start} to {period_end} pre-dates the "
                "recoverable window with no recorded customer-fault "
                "attribution -- excess written off, not charged",
            )
    else:
        chargeable_gbp = raw_delta_gbp
        written_off_gbp = 0.0
        cap_applied = False
        direction = "overcharge"

    # THE CORRECTION'S VAT. Both totals above are gross, so `chargeable_gbp` carries the VAT on the
    # corrected supply; it goes on the bill's VAT line, not inside the catch-up line, or the bill
    # prints too little VAT and counts the rest as the supplier's own charge (SEAT_FINDING_A_CATCH_
    # UP_IS_ADDED_TO_THE_BILL_GROSS_..._2026-10-29.md; back_billing_and_liability.md section 15).
    # Each month's VAT is at that month's own rate, so the delta is summed, not re-derived from a
    # rate; a bar that wrote part of the delta off takes the same share of its VAT. A run handed
    # over without VAT keys gets None, and the bill keeps the whole correction on one line.
    has_vat = all("true_vat_gbp" in p and "vat_gbp" in p for p in pending_run)
    vat_delta_gbp = sum(p["true_vat_gbp"] - p["vat_gbp"] for p in pending_run) if has_vat else None
    chargeable_vat_gbp = (
        None if vat_delta_gbp is None
        else 0.0 if raw_delta_gbp == 0
        else round(vat_delta_gbp * chargeable_gbp / raw_delta_gbp, 2) + 0.0
    )

    lines_by_rate = (
        None if chargeable_vat_gbp is None or not all(
            "true_vat_rate" in p and "vat_rate" in p for p in pending_run)
        else _catchup_lines_by_rate(
            pending_run, 0.0 if raw_delta_gbp == 0 else chargeable_gbp / raw_delta_gbp,
            round(round(chargeable_gbp, 2) - chargeable_vat_gbp, 2), chargeable_vat_gbp))

    result = {
        "period_start": period_start,
        "period_end": period_end,
        "periods_covered": len(pending_run),
        "direction": direction,
        "raw_delta_gbp": raw_delta_gbp,
        "chargeable_gbp": round(chargeable_gbp, 2) + 0.0,
        "chargeable_vat_gbp": chargeable_vat_gbp,
        "written_off_gbp": round(written_off_gbp, 2) + 0.0,
        "back_billing_cap_applied": cap_applied,
        "is_material": abs(chargeable_gbp) >= CATCHUP_MATERIALITY_THRESHOLD_GBP,
        "billed_kwh": run_billed_kwh,
        "true_up_kwh": true_up_kwh,
        "barred_kwh": barred_kwh,
        "back_billing_basis": basis,
        "lines_by_rate": lines_by_rate,
    }
    if recovery_periods is not None:
        result["recovery_periods"] = recovery_periods
    if write_off_adjustment is not None:
        result["write_off_adjustment_id"] = write_off_adjustment.record_id
        result["write_off_adjustment_reason"] = write_off_adjustment.reason
        result["write_off_adjustment_status"] = write_off_adjustment.status.value
    return result


def _vat_rate_of(bill: dict, segment: str, commodity: str) -> float:
    """The VAT rate a priced period bore, by the biller's own function on the bill's own kWh and days."""
    return vat_rate_for_supply(segment, commodity, bill.get("total_consumption_kwh") or 0.0,
                               bill.get("days_in_period") or 0, on=period_first_day(bill.get("period_start")))


def _catchup_lines_by_rate(
    pending_run: list[dict], chargeable_share: float, net_gbp: float, vat_gbp: float,
) -> list[dict]:
    """The catch-up as one line per VAT rate: each month's billed side reversed at the rate it was
    billed at, its true side charged at the rate it truly bore, summed by rate and scaled by the
    share the bar left chargeable.

    VAT Notice 700 s16.3.1 asks a VAT invoice for "the rate of VAT, and the amount payable excluding
    VAT" on each description, and s18.2.3-18.2.5 a credit or debit note for the rate and VAT at the
    original supply's rate. A business month estimated over its de minimis and read under it is a
    20% credit and a 5% debit, so one line was at no rate (C5-INV113; back_billing_and_liability.md
    section 15). The lines sum to `net_gbp` and `vat_gbp` exactly, the catch-up's printed line and
    its VAT: a rounding penny goes to the largest line, so every current reader is unchanged."""
    by_rate: dict[float, list[float]] = {}
    for p in pending_run:
        billed = by_rate.setdefault(p["vat_rate"], [0.0, 0.0])
        billed[0] -= p["total_amount_gbp"] - p["vat_gbp"]
        billed[1] -= p["vat_gbp"]
        true = by_rate.setdefault(p["true_vat_rate"], [0.0, 0.0])
        true[0] += p["true_total_amount_gbp"] - p["true_vat_gbp"]
        true[1] += p["true_vat_gbp"]
    lines = [{"rate": rate, "net_gbp": round(n * chargeable_share, 2) + 0.0,
              "vat_gbp": round(v * chargeable_share, 2) + 0.0}
             for rate, (n, v) in sorted(by_rate.items(), reverse=True)]
    lines = [ln for ln in lines if ln["net_gbp"] or ln["vat_gbp"]] or lines[:1]
    for key, target in (("net_gbp", net_gbp), ("vat_gbp", vat_gbp)):
        residual = round(target - sum(ln[key] for ln in lines), 2)
        if residual:
            largest = max(lines, key=lambda ln: abs(ln[key]))
            largest[key] = round(largest[key] + residual, 2) + 0.0
    return lines


def _dd_barred_gbp(recovery_periods: list[dict], demand_date: date, is_domestic: bool) -> float:
    return barred_unrecovered_gbp(
        [
            RecoveryPeriod(
                period_start=date.fromisoformat(p["period_start"][:10]),
                period_end=date.fromisoformat(p["period_end"][:10]),
                true_charge_gbp=p["true_charge_gbp"],
                recovered_gbp=p["recovered_gbp"],
            )
            for p in recovery_periods
        ],
        demand_date,
        is_domestic=is_domestic,
    )


def _back_billing_write_off(
    customer_id: str, period_start: str, period_end: str, amount_gbp: float,
    billing_date: date, why: str,
) -> AccountAdjustmentRecord:
    return AccountAdjustmentRecord(
        record_id="ADJ-BB-" + customer_id + "-" + period_end,
        account_id=customer_id,
        adjustment_type=AdjustmentType.BACK_BILLING_CREDIT,
        direction=AdjustmentDirection.CREDIT,
        amount_gbp=round(amount_gbp, 2),
        reason="SLC 21BA 12-month back-billing cap: " + why,
        raised_date=billing_date,
        status=AdjustmentStatus.APPLIED,
        approved_by="system:slc_21ba_cap",
        applied_date=billing_date,
    )


def occupier_window_share(rows: list[dict]) -> float:
    """The share of a month's energy used inside the unnamed occupier's window: its rows' revenue
    over the month's. The world marks every window row with `occupier_debt_gbp`, zero where the
    deemed account's EBSS credit paid it. This was the debt over revenue, so a window month the
    credit paid read as share 0 and the named payer was asked for it whole (OCC-bec72a04dec8,
    Dec 2022 to Feb 2023: 14 bills, GBP 1,160 on the 1691ec0ecd book)."""
    window = [r for r in rows if "occupier_debt_gbp" in r]
    if not window:
        return 0.0
    revenue_gbp = sum(r.get("revenue_gbp", 0.0) for r in rows)
    if revenue_gbp <= 0:
        return 1.0
    return min(1.0, sum(r.get("revenue_gbp", 0.0) for r in window) / revenue_gbp)


def build_monthly_bills(
    all_records: list[dict],
    read_feed: ReadArrivalFeed,
    churned_ids: set[str] | None = None,
    read_events_out: list | None = None,
    payment_channel_feed: Callable[[dict], str | None] | None = None,
    payment_channel_at_feed: Callable[[dict, str], str | None] | None = None,
    bill_issue_date_feed: Callable[[str, str], str] | None = None,
    premise_listing_feed: Callable[[dict], bool | None] | None = None,
    theft_screen_out: list | None = None,
    tenancy_links: dict[str, str] | None = None,
    instruct_reads: bool = False,
    annualised_advance_estimate: bool = False,
    gas_advance_floor_nine_months: bool = False,
    bsc_blend_spar: float | None = None,
    same_period_estimate: bool = False,
    void_days_to_owner: bool = False,
) -> list[dict]:
    """Group the supplier's own settled records into one bill per customer per
    calendar month, in chronological order, via
    `saas.bill_generator.generate_bill`.

    POINT-IN-TIME BOUNDING, stated because this is company-side code handed a
    whole settled history (the `block_point_in_time_read` heuristic flags that
    shape, correctly, and this is the answer rather than a suppression). No
    as_of/bisect bound is needed here because no bill reads forward of itself:
    the records are PARTITIONED per customer per calendar month before any bill
    is built, each bill is priced from its OWN month's partition only, and every
    cross-month read is strictly backward — `previous_bill_total_gbp` from the
    prior month, `_year_ago_month` from twelve months earlier,
    `_prior_calendar_month` for the shock-aftermath exclusion, and the pending
    estimated run accumulated since the customer's LAST actual read. The one
    forward-looking fact is `is_final_bill_for_customer`, which is closure, not
    foresight: a supplier knows an account is leaving supply when it bills it
    out. This is a verbatim move of long-standing logic, so the property is
    inherited, not newly claimed — nothing about the ordering changed here.

    `read_feed` is the supplier's meter-read feed (see `ReadArrivalFeed`): the
    world says what arrived, this function decides what to bill.

    Each customer's bills carry `previous_bill_total_gbp` from their own
    prior month, enabling the bill-shock clarity penalty. `contract_type` is
    looked up per customer from `saas.customers.CUSTOMERS`.

    Director-flagged 2026-07-10 (docs/design/BILL_SHOCK_DEFINITION_FINDING.md):
    the existing `bill_shock_pct` (month-N vs month-N-1) conflates normal
    seasonal consumption swings with a genuine surprise -- a resi customer's
    real December bill vs November bill is an expected jump, not a shock.
    Adds an ADDITIVE (not replacing) `bill_shock_yoy_pct`: the same bill
    compared against the SAME CALENDAR MONTH a year earlier, which nets out
    seasonality by construction (comparing like-for-like months). Also adds
    `bill_shock_likely_seasonal`: True when the raw month-on-month shock is
    large but the year-over-year comparison for the same month is small --
    a real, reasoned diagnostic signal (not a full redesign; contract-end
    SVT-reversion and DD-recalculation event detection remain a separate,
    bigger piece of work needing new SIM state, registered in PRIORITIES.md,
    not built here).

    `churned_ids` (D3 step 2 Expert-Hour finding, 2026-07-12): accounts that
    churn/succeed mid a run of estimated bills would otherwise carry that
    unresolved true-vs-billed delta into oblivion -- no more bills ever
    arrive to fold a catch-up onto. SLC 27.17 requires a final bill within 6
    weeks of supply end, so the customer's LAST bill in this dataset asks the
    feed for a closing read. The read is actual only sometimes (a smart meter
    in smart mode, or a read the customer gives: home_moves.md s.3); when it
    is not, the final bill is on an estimate and the run before it stays
    unresolved, as a real one does.

    `read_events_out` (2026-08-15, EP8 finding "the meter seam is computed
    twice"): an optional sink the caller passes to receive the `MeterReadEvent`
    each bill was ACTUALLY assembled from, in `bills` order, one per bill. It
    is how the published meter-read log stops being a second, independent
    re-derivation of the same decision -- see
    `simulation.meter_reads.meter_read_log_from_events`. Nothing about the
    bills changes when it is passed; it is a pure observation of work already
    done here, which is why the events (not the bill dicts) carry it.

    `payment_channel_feed` (2026-09-01): how each account pays — "direct_debit" or
    "standard_credit", or None where no domestic answer exists. It decides WHICH of the two
    published definitions of bill shock applies to that household
    (`docs/market_research/what_bill_shock_is.md`), and it therefore has to reach
    `saas.bill_generator.generate_bill`, which until now was the one organ never told.

    IT IS SUPPLIED BY THE CALLER FOR THE SAME REASON `read_feed` IS. A supplier does not decide
    how a customer pays it any more than it decides whether a meter read arrives; it observes both.
    So the company cannot import `simulation.household_segments.payment_channel_for_customer` — it
    takes a feed, keyed on the supply-book record this function already resolved, exactly as it
    already takes `read_feed.meter_type_for(customer_data)`. The wall permits the FACT (a supplier
    holds its own customers' mandates) while refusing the route.

    Omitting it leaves every bill's `bill_shock_population` at "unknown", which is what it was
    before this argument existed. The shock arithmetic is identical either way — this argument adds
    an attribution, not a calculation.

    `payment_channel_at_feed` (2026-11-03, N14): how the account pays ON a bill's period end, from
    the supplier's own mandate record. `payment_channel_feed` is the method the account was set up
    on, and a direct debit can be cancelled mid-tenure, by the household or by the desk's stop. A
    catch-up is a demand on the method in force at its own bill, so the back-billing basis asks this
    one there: a pay-on-receipt payer whose DD ended is capped at 12 months (SLC 21BA), not deferred
    to a DD recovery action that will never come. Omitted, the catch-up reads `payment_channel_feed`.

    `bill_issue_date_feed` (2026-11-07): the day the supplier issues the bill for
    (customer_id, period_end), the date its ledger prints. SLC 21BA.1 counts the 12 months back from
    the charge recovery action, which for a bill paid on receipt is its issue, a few days after the
    period end (back_billing_and_liability.md s.17). Omitted, the period end stands in for it, which
    under-bars by the issue delay.

    `premise_listing_feed` (2026-09-28): whether the supply address is on the council tax list --
    a public record the supplier looks up, supplied by the caller for the reason `read_feed` is.
    Stamped as `premise_council_tax_listed` (True / False) where the lookup answered -- absent
    means not answered -- and read only by
    the pre-bill exception queue (`pre_bill_validation.release_confirmed_domestic`). Omitted, no
    bill carries the key and nothing is released.

    `instruct_reads` (2026-10-17, read_access_and_theft_duties.md s.2.8): the SLC 21B.4 step. On the
    bill `read_duty_register.read_instruction_due` names, the company instructs a read, and in the
    next period, if no read arrived anyway, asks the feed for the visit (`instructed_read_for`). The
    bill the visit fell in carries `read_instruction_raised` (the date) and
    `read_instruction_outcome`. Off by default, and off nothing here asks for a visit.

    `annualised_advance_estimate` (2026-10-22, unbilled_energy_and_revenue_assurance.md K2): an
    unread month is estimated from the annual rate the company's own register reads imply
    (`annualised_advance_kwh`, an advance of at least 182 days, the EAC/AQ-from-an-advance), spread
    by the profile. Where no advance spans that long it falls back to the three-read window. Off by
    default, and off the estimate is exactly the three-read window.

    `gas_advance_floor_nine_months` (2026-10-22, same page, design choice 1): with the advance on, a
    gas account annualises only an advance of nine months or more (`GAS_AQ_MIN_ADVANCE_DAYS`,
    Xoserve's AQ floor) and falls back to the three-read window below it. Electricity keeps the AA's
    six months. Off by default, and it changes nothing while the advance is off.

    `bsc_blend_spar` (2026-11-19, D48; how_a_supplier_shapes_an_estimate_for_an_unread_month.md s8):
    on the hold route, a PC1/PC3 electricity month is billed from the BSC-blended EAC
    (`bsc_blended_eac_kwh`) at this SPAR, instead of the registration figure. The hold route is an
    actual read held and reads spanning under 182 days. SPAR must lie in the stated range, and a
    value outside it is refused. None, the default, is the hold, and every other route is unchanged.

    `same_period_estimate` (2026-11-25, D48; the page's s.5b): an unread month is billed first from
    the account's own read advance over the same calendar period in an earlier year
    (`same_period_advance`), shaped within that advance by the profile. Every other route stands
    where no such advance is held. Off by default, and off nothing here reads it.

    `void_days_to_owner` (2026-12-12, B7/D48; home_moves.md s.8.9): the incoming occupier's billing
    opens on their start date, the day the rows the world settled as the owner's void
    (`void_owner_charge_gbp`) end. A wholly void month is billed on its settled standing charge, names
    no payer as before, and stays out of the occupier's reads, estimated run and catch-up. A month
    that straddles the void's end is estimated over the occupied days only, and the occupier's opening
    read is dated the day before their start. Off by default, and off every bill is byte-identical.
    The supplier is taken to know the start date by the time it bills the period (the page's GAP).
    """
    if bsc_blend_spar is not None:  # refused at the door, not at the first hold-route month
        refuse_spar_outside_the_range(bsc_blend_spar)
    churned_ids = churned_ids or set()
    by_customer_month: dict[str, dict[str, list[dict]]] = {}
    for record in all_records:
        customer_id = record["customer_id"]
        month = _billing_month(record["settlement_date"])
        by_customer_month.setdefault(customer_id, {}).setdefault(month, []).append(record)

    bills = []
    screen_periods: dict[str, list[dict]] = {}
    screen_registry_kwh: dict[str, float | None] = {}
    for customer_id, months in by_customer_month.items():
        customer_data = get_customer(customer_id)
        # Looked up before the account is billed: the hold below asks it of each estimate.
        listed = premise_listing_feed(customer_data) if premise_listing_feed is not None else None
        contract_type = customer_data.get("contract_type", "fixed_1yr")
        segment = customer_data.get("segment", "resi")
        commodity = customer_data.get("commodity", "electricity")
        payment_channel = (
            payment_channel_feed(customer_data) if payment_channel_feed is not None else None
        )
        # D3 step 1 (docs/design/maturity_map.yaml "Estimated billing &
        # catch-up rebilling cycle"): decide per bill whether a real read
        # arrived or the bill is ESTIMATED, and when estimated bill the
        # estimate at the real unit rate instead of the true (not-yet-known)
        # consumption. Uses the SAME deterministic dispatch, arguments and
        # per-customer state-threading (trailing confirmed actuals + running
        # consecutive-estimated count) as generate_meter_read_log().
        #
        # 2026-08-15 (EP8 finding, docs/design/simplifications/
        # EP8_adapter_dcc_duis.yaml finding 2): this used to say "the identical
        # seed means the two always agree", and that was FALSE -- this call
        # site alone applies the SLC 27.17 final-read request below, so a
        # separately re-derived log disagreed on every churned account's final
        # bill (3 of 3 overrides in the 2026-08-14 run). THIS is now the only
        # place the decision is made: the events are handed back through
        # `read_events_out` and the published log is projected from them.
        meter_type = read_feed.meter_type_for(customer_data)
        meter_in_force = getattr(read_feed, "meter_in_force", None) or (lambda _c, _p, m: m)
        meter_exchanged_on = getattr(read_feed, "meter_exchanged_on", None) or (lambda _c, _p: None)
        # `previous_bill_total_gbp` is threaded on the TRUE bill total exactly
        # as before this change, so the actual-read path is byte-identical in
        # every run (mixed or not), not just an all-actual one.
        previous_bill_total_gbp = None
        trailing_actual_periods: list[tuple[date, date, float]] = []
        # A PC2 meter's reads give each register's advance, so its estimate is made per register.
        economy_7 = meter_is_economy_7(customer_data)
        trailing_register_periods: list[tuple[date, date, dict[str, float]]] = []
        # (read date, register kWh) for each read that arrived, from the change-of-supply opening
        # read at 0: what the meter has told the company, and all `annualised_advance_kwh` reads.
        register_reads: list[tuple[date, float]] = []
        # A gas meter's volume index at its last actual read, from 0 at the change-of-supply read
        # (the same opening `register_reads` takes), in the unit the meter reads.
        gas_volume_index = 0.0
        # The unit the meter reads, from the metering record the supplier holds for the point.
        gas_read_unit = "hcf" if customer_data.get("gas_meter_imperial") is True else "m3"
        consecutive_estimated = 0
        previous_period_end = None
        # The date this account was first held: EBSS goes to whoever held it at 00:00 on the 1st
        # (`held_at_midnight_on_the_first`), so every bill carries it for the amount paths.
        account_held_from = min(r["settlement_date"] for r in months[min(months)])[:10]
        if void_days_to_owner:
            # The occupier holds the account from their start date, not the owner's void before it.
            occupied = [r["settlement_date"] for rows in months.values() for r in rows
                        if "void_owner_charge_gbp" not in r]
            account_held_from = min(occupied)[:10] if occupied else account_held_from
        pending_estimated_run: list[dict] = []
        sorted_months = sorted(months)
        for month_idx, month in enumerate(sorted_months):
            # TRUE-consumption bill from the real settlement records -- the
            # unchanged actual-read path, and the source of the real unit rate
            # and standing charge an estimated bill reuses.
            true_bill = generate_bill(
                customer_id, months[month], contract_type,
                previous_bill_total_gbp, segment, commodity, payment_channel,
            )
            event = read_feed.read_for(
                customer_id, true_bill["period_end"], meter_type,
                true_bill["total_consumption_kwh"], consecutive_estimated,
            )
            # The owner's void rows this month, under `void_days_to_owner`; none with it off.
            void_rows = ([r for r in months[month] if "void_owner_charge_gbp" in r]
                         if void_days_to_owner else [])
            void_month = bool(void_rows) and len(void_rows) == len(months[month])
            # The occupier's first day in a month that straddles the void's end; None otherwise.
            occupied_from = (
                min(r["settlement_date"] for r in months[month]
                    if "void_owner_charge_gbp" not in r)[:10]
                if void_rows and not void_month else None)
            if not register_reads and not void_month:  # the change-of-supply opening read
                register_reads.append(
                    (date.fromisoformat(occupied_from or true_bill["period_start"])
                     - timedelta(days=1), 0.0))
            # The instruction was raised on the last bill, the visit falls in this period.
            instructed = instruct_reads and read_instruction_due(
                consecutive_estimated, payment_channel, fuel=commodity)
            # A visit goes out only when the ordinary read has not already come in; it is what costs.
            visit_sent = instructed and event.status != "actual"
            if visit_sent:
                event = read_feed.instructed_read_for(
                    customer_id, true_bill["period_end"], meter_type,
                    true_bill["total_consumption_kwh"], consecutive_estimated,
                )
            is_final_bill_for_customer = month_idx == len(sorted_months) - 1
            if (
                event.status != "actual"
                and is_final_bill_for_customer
                and customer_id in churned_ids
            ):
                # SLC 27.17 final bill: ask for a closing read for this
                # account's last-ever bill. The world answers estimated unless
                # it has a reason the read is actual (`simulate_final_read`).
                event = read_feed.final_read_for(
                    customer_id, true_bill["period_end"], meter_type,
                    true_bill["total_consumption_kwh"], consecutive_estimated,
                )
            if void_month:
                # The owner's void month: its settled standing charge and the 0 kWh the void used,
                # as the change-of-tenancy read closes it (G8.21). It names no payer
                # (`void_owner_share` 1.0) and no read, estimate or catch-up of the occupier's sees it.
                bill = _annotate_billing_basis(true_bill, event, true_bill)
                bill["void_billed_to_owner"] = True
                if event.status == "estimated":
                    bill["estimated_consumption_kwh"] = true_bill["total_consumption_kwh"]
            elif payment_channel == PREPAYMENT_CHANNEL:
                # Paid at the meter before use: no estimate, no catch-up, no credit bill. The read
                # event still stands for settlement and the read duty, which reads it separately.
                bill = _charged_at_the_meter(true_bill, event)
                read_advance_kwh = true_bill["total_consumption_kwh"]
                if commodity == "gas" and getattr(event, "register_volume", None) is not None:
                    gas_volume_index = event.register_volume
                if event.status == "actual":
                    register_reads.append((date.fromisoformat(true_bill["period_end"]),
                                           register_reads[-1][1] + read_advance_kwh))
                    trailing_actual_periods.append((
                        date.fromisoformat(true_bill["period_start"]),
                        date.fromisoformat(true_bill["period_end"]), read_advance_kwh))
                    if economy_7:
                        trailing_register_periods.append((
                            *trailing_actual_periods[-1][:2],
                            _economy_7_register_kwh(months[month])))
                consecutive_estimated = event.consecutive_estimated_count
            elif event.status == "actual":
                volume_read = (commodity == "gas"
                               and getattr(event, "register_volume", None) is not None)
                if volume_read:
                    # A gas read is a volume: the advance since the last actual read, converted
                    # (C2). The month bills that less the run's use, and where the conversion
                    # disagrees with the settled kWh the settled records are rescaled to it.
                    converted_kwh = kwh_from_volume(
                        event.register_volume - gas_volume_index, event.read_unit)
                    run_used_kwh = sum(p["used_kwh"] for p in pending_estimated_run)
                    month_kwh = converted_kwh - run_used_kwh
                    if month_kwh < 0 and run_used_kwh > 0:
                        # The meter read less than settlement put on the run. A register turns
                        # forwards, so the month used nothing and the run used what the meter
                        # says: its true charges are re-priced down, and the catch-up credits
                        # the difference (C5 of the page). Never a negative month.
                        for period in pending_estimated_run:
                            repriced = generate_bill(
                                customer_id, _estimated_settlement_records(
                                    period["settlement_records"],
                                    max(converted_kwh, 0.0) / run_used_kwh,
                                    commodity),
                                contract_type, None, segment, commodity, payment_channel)
                            period.update(used_kwh=repriced["total_consumption_kwh"],
                                     true_total_amount_gbp=repriced["total_amount_gbp"],
                                     true_vat_gbp=repriced["vat_gbp"],
                                     true_vat_rate=_vat_rate_of(repriced, segment, commodity))
                    month_kwh = max(month_kwh, 0.0)
                    if abs(month_kwh - true_bill["total_consumption_kwh"]) > 0.005:
                        # A month that settled nothing has no energy rows to scale, so the meter's
                        # advance is priced at the rows' tariff, as a void stub's estimate is.
                        records = (
                            _estimated_settlement_records(
                                months[month], month_kwh / true_bill["total_consumption_kwh"],
                                commodity)
                            if true_bill["total_consumption_kwh"] > 0
                            else _estimate_records_at_tariff_rate(months[month], month_kwh,
                                                                  commodity))
                        if records is not None:
                            true_bill = generate_bill(
                                customer_id, records, contract_type, previous_bill_total_gbp,
                                segment, commodity, payment_channel,
                            )
                bill = _annotate_billing_basis(true_bill, event, true_bill)
                # The register's advance since the last actual read: the one consumption figure a
                # read gives a supplier. Taken before the catch-up empties the pending run.
                read_advance_kwh = true_bill["total_consumption_kwh"] + sum(
                    p["used_kwh"] for p in pending_estimated_run)
                if volume_read:
                    gas_read_unit = event.read_unit
                    bill["register_opening_volume"] = gas_volume_index
                    bill["register_closing_volume"] = event.register_volume
                    gas_volume_index = event.register_volume
                register_reads.append((
                    date.fromisoformat(true_bill["period_end"]),
                    register_reads[-1][1] + read_advance_kwh,
                ))
                # The meter's own register, which an actual bill prints. After an estimated run the
                # ledger's running index holds the estimates, not this; the opening is the register
                # less the month this bill charges, so the printed advance is the billed usage and
                # the run's difference is the catch-up line's, not a read the meter never showed.
                bill["register_closing_kwh"] = register_reads[-1][1]
                bill["register_opening_kwh"] = (
                    register_reads[-1][1] - true_bill["total_consumption_kwh"])
                # D3 step 2: this real read resolves any pending run of
                # estimated bills since the last one -- fold the reconciled
                # correction (capped per SLC 21BA where it's an
                # undercharge) onto THIS bill, matching how a real catch-up
                # correction actually appears: as an adjustment on the next
                # real bill, not a separate artifact.
                catchup_billing_date = (
                    bill["period_end"] if bill_issue_date_feed is None
                    else bill_issue_date_feed(customer_id, bill["period_end"]))
                catchup = _resolve_catchup(
                    customer_id, segment, pending_estimated_run, catchup_billing_date,
                    payment_channel if payment_channel_at_feed is None
                    else payment_channel_at_feed(customer_data, bill["period_end"]),
                )
                # Every correction is billed, however small: the read nets the run to the meter
                # (section 9 of the estimate knowledge page). Only one that rounds to 0.00 adds no
                # line, so a genuinely zero correction is not stamped as an event.
                if catchup is not None:
                    bill["read_true_up_periods"] = catchup["periods_covered"]
                    bill["read_true_up_billed_kwh"] = catchup.get("billed_kwh")
                    bill["read_true_up_kwh"] = catchup.get("true_up_kwh")
                    bill["read_true_up_barred_kwh"] = catchup.get("barred_kwh")
                if catchup is not None and catchup["chargeable_gbp"] != 0:
                    bill["catchup_applied"] = True
                    bill["catchup_unbilled_periods"] = sum(
                        1 for p in pending_estimated_run if p["held"])
                    bill["catchup_period_start"] = catchup["period_start"]
                    bill["catchup_period_end"] = catchup["period_end"]
                    bill["catchup_periods_covered"] = catchup["periods_covered"]
                    bill["catchup_direction"] = catchup["direction"]
                    bill["catchup_raw_delta_gbp"] = catchup["raw_delta_gbp"]
                    # The catch-up line is the correction before VAT; its VAT joins the bill's own.
                    catchup_vat = catchup["chargeable_vat_gbp"] or 0.0
                    bill["catchup_adjustment_gbp"] = round(
                        catchup["chargeable_gbp"] - catchup_vat, 2) + 0.0
                    bill["catchup_vat_gbp"] = catchup_vat
                    if catchup["lines_by_rate"] is not None:
                        bill["catchup_lines_by_rate"] = catchup["lines_by_rate"]
                    bill["vat_gbp"] = bill["vat_gbp"] + catchup_vat
                    bill["catchup_written_off_gbp"] = catchup["written_off_gbp"]
                    bill["catchup_back_billing_cap_applied"] = catchup["back_billing_cap_applied"]
                    bill["catchup_back_billing_basis"] = catchup["back_billing_basis"]
                    # The day the cap counted back from, so the pre-bill gate re-derives it there.
                    bill["catchup_billing_date"] = catchup_billing_date
                    if "recovery_periods" in catchup:
                        bill["catchup_recovery_periods"] = catchup["recovery_periods"]
                    bill["catchup_is_material"] = catchup["is_material"]
                    if "write_off_adjustment_id" in catchup:
                        bill["catchup_write_off_adjustment_id"] = catchup["write_off_adjustment_id"]
                        bill["catchup_write_off_adjustment_reason"] = catchup["write_off_adjustment_reason"]
                        bill["catchup_write_off_adjustment_status"] = catchup["write_off_adjustment_status"]
                    bill["total_amount_gbp"] = round(
                        bill["total_amount_gbp"] + catchup["chargeable_gbp"], 2
                    )
                    # A catch-up correction changes what the customer is
                    # actually charged THIS bill -- generate_bill() already
                    # computed bill_shock_pct/clarity_score against the
                    # pre-catchup total, so both must be recomputed against
                    # the corrected total or the bill would present an
                    # internally-inconsistent shock/clarity figure (a real
                    # catch-up bill is exactly the kind of surprise this
                    # project's own bill-shock mechanic exists to capture).
                    # THE ARITHMETIC IS NOT RESTATED HERE. It was, and the two copies had already
                    # started to matter: the sign fix would have had to be made twice and a
                    # catch-up REFUND is exactly the bill this branch runs on, so a miss here
                    # would have left the defect live in the one place it bites hardest.
                    # `bill_movement` owns the floor, the signed movement and the rule that a
                    # shock is an increase.
                    old_shock = bill.get("bill_shock_pct")
                    movement, new_shock, baseline = bill_movement(
                        bill["total_amount_gbp"], previous_bill_total_gbp
                    )
                    if baseline is not None:
                        bill["bill_shock_pct"] = new_shock
                        bill["bill_movement_pct"] = movement
                        # The denominator moves with the ratio, or publishing it would be worse
                        # than not publishing it: a baseline that disagreed with the shock beside
                        # it would read as authoritative and be wrong, and the control that checks
                        # reproducibility would be checking this line against itself.
                        bill["bill_shock_baseline_gbp"] = baseline
                        # Reverse the penalty that was actually applied and apply the one now
                        # earned. `None` on either side means NO penalty was applied or is due --
                        # written as an explicit None test rather than `or 0.0`, because after the
                        # sign fix `None` is a routine value here (the catch-up took the bill
                        # DOWN) and an `or 0.0` reads as a default where it is really the identity.
                        clarity = bill["clarity_score"]
                        if old_shock is not None:
                            clarity += min(old_shock, 1.0) * BILL_SHOCK_PENALTY_FACTOR
                        if new_shock is not None:
                            clarity -= min(new_shock, 1.0) * BILL_SHOCK_PENALTY_FACTOR
                        bill["clarity_score"] = max(
                            MIN_CLARITY_SCORE, min(MAX_CLARITY_SCORE, clarity)
                        )
                # The window entry is what the read told the supplier: the register's advance since
                # the last actual read, over the days it covers. After an estimated run that is the
                # whole run plus this month, never this month's settlement kWh, which no read gave
                # (R3, test_the_estimate_window_holds_only_what_the_meter_told_the_supplier.py).
                read_from = (pending_estimated_run[0]["period_start"] if pending_estimated_run
                             else occupied_from or true_bill["period_start"])
                if economy_7:
                    advance_by_register = _economy_7_register_kwh(months[month])
                    for p in pending_estimated_run:
                        for r in ECONOMY_7_REGISTERS:
                            advance_by_register[r] += p["used_register_kwh"][r]
                    trailing_register_periods.append((
                        date.fromisoformat(read_from),
                        date.fromisoformat(true_bill["period_end"]),
                        advance_by_register,
                    ))
                    # The read gives each register its own index, so the ledger closes each on it.
                    bill["register_advance_kwh"] = dict(advance_by_register)
                pending_estimated_run = []
                trailing_actual_periods.append((
                    date.fromisoformat(read_from),
                    date.fromisoformat(true_bill["period_end"]),
                    read_advance_kwh,
                ))
                consecutive_estimated = 0
            else:
                true_kwh = true_bill["total_consumption_kwh"]
                # The estimate is the company's alone (D48 slices 3-4): its own latest actual reads
                # shaped by the published seasonal profile, or before its first read the registry
                # EAC/AQ it was handed on registration, spread by the same profile. The feed reports
                # only that no read arrived.
                period = (date.fromisoformat(occupied_from or true_bill["period_start"]),
                          date.fromisoformat(true_bill["period_end"]))
                min_advance_days = (GAS_AQ_MIN_ADVANCE_DAYS
                                    if gas_advance_floor_nine_months and commodity == "gas"
                                    else MIN_ADVANCE_DAYS)
                # The company's own reads replace the registry figure only once they span the
                # industry's shortest advance: "an EAC is used where two such meter readings [at
                # least 6 months apart] are not available" (DESNZ on the BSC; Xoserve's AQ, 9-36
                # months). Before that a short first month scaled every later estimate: 138 kWh in
                # an occupier's first month set eight estimates at 1,890 kWh against 8,065 on the
                # meter (8 of 13 breached runs on the 37abacdf42 book).
                # Corrected 2026-10-29: that six-month line describes the AA, not the EAC. The
                # settlement EAC moves on every advance, weighted by FYC * SPAR (BSC Annex S-2
                # 4.3.7), so this threshold has no source. It stands until SPAR's value is known
                # (how_a_supplier_shapes_an_estimate_for_an_unread_month.md section 8).
                reads_span_an_advance = (
                    (register_reads[-1][0] - register_reads[0][0]).days >= min_advance_days)
                shaped = (
                    estimate_unread_kwh(
                        commodity, trailing_actual_periods[-ESTIMATE_WINDOW_READS:], *period)
                    if trailing_actual_periods else None
                )
                if shaped is None or not reads_span_an_advance:
                    # No read yet, reads that measured nothing, or too short a span: the registry
                    # figure, unless none is established and the company's own reads are all it has.
                    shaped = opening_estimate_kwh(commodity, customer_data, *period) or shaped
                    # Switched on, a held read is not set aside: the BSC blend moves the registry
                    # figure toward it by FYC*SPAR (Annex S-2 4.3.7), the D0019 EAC.
                    blended = (
                        bsc_blended_eac_kwh(commodity, customer_data, trailing_actual_periods,
                                            bsc_blend_spar, period[0])
                        if bsc_blend_spar is not None and trailing_actual_periods
                        and customer_data.get("registered_profile_class") in BSC_BLEND_PROFILE_CLASSES
                        else None
                    )
                    if blended is not None:
                        shaped = blended * profile_weight(commodity, *period)
                advance = (
                    annualised_advance_kwh(commodity, register_reads,
                                           min_advance_days=min_advance_days)
                    if annualised_advance_estimate and trailing_actual_periods else None
                )
                if advance is not None and advance[0] > 0:
                    shaped = advance[0] * profile_weight(commodity, *period)
                # A PC2 meter is estimated per register on PC2's published shape, by the same three
                # routes: its own reads per register, else the registry EAC (one figure, split on PC2),
                # else (switched on) each register's own annualised advance. The PC1 total above would carry a storage home's
                # winter night heat into a summer month (a_storage_heated_homes_default_tariff_is_two_rate.md).
                by_register = None
                if economy_7:
                    by_register = (
                        estimate_unread_register_kwh(
                            trailing_register_periods[-ESTIMATE_WINDOW_READS:], *period)
                        if trailing_register_periods else None
                    )
                    if by_register is None or not reads_span_an_advance:
                        by_register = (opening_register_estimate_kwh(customer_data, *period)
                                       or by_register)
                    if advance is not None and advance[0] > 0:
                        by_register = (annualised_register_advance_kwh(
                            trailing_register_periods, advance[1], advance[2], *period)
                            or split_on_register_shape(advance[0], *period))
                    if by_register is not None:
                        shaped = sum(by_register.values())
                # Own history first (s.5b): the home's own read over the same months a year or two
                # before outranks every route above, which spread an annual figure on the class's
                # shape. A heated home's summer is a quarter of that shape (SYN-2016-215, Jul-Aug
                # 2023: 1,387 kWh billed, 332 used, a 2021 summer advance of 5.5 kWh/day held).
                own = (same_period_advance(
                    trailing_register_periods if economy_7 else trailing_actual_periods, *period)
                    if same_period_estimate else None)
                if own is not None and economy_7:
                    by_register = estimate_unread_register_kwh([own], *period)
                    shaped = sum(by_register.values()) if by_register is not None else shaped
                elif own is not None:
                    shaped = estimate_unread_kwh(commodity, [own], *period) or shaped
                est_kwh = round(shaped, 2) if shaped is not None else None
                if dataclasses.is_dataclass(event):
                    event = dataclasses.replace(event, estimated_consumption_kwh=est_kwh)
                settled_by_register = (_economy_7_register_kwh(months[month])
                                       if by_register is not None else None)
                if true_kwh > 0 and est_kwh is not None:
                    # A register with no settled rows this month has nothing to scale, so the
                    # month falls back to one ratio on the total.
                    register_ratios = (
                        {r: by_register[r] / settled_by_register[r] for r in ECONOMY_7_REGISTERS}
                        if settled_by_register and all(settled_by_register.values()) else None)
                    scaled = _estimated_settlement_records(
                        months[month], est_kwh / true_kwh, commodity, register_ratios
                    )
                    estimated_bill = generate_bill(
                        customer_id, scaled, contract_type,
                        previous_bill_total_gbp, segment, commodity, payment_channel,
                    )
                else:
                    # Nothing metered to scale: every B7 void stub, where `as_void_row` zeroes the
                    # true kWh while the company, which cannot see the void, estimates the period
                    # from the registry EAC. The estimate is priced at the rows' own tariff rate.
                    # This used to bill the true total, so 60 OCC invoices on the 2248e3baf ledger
                    # printed an estimate at 0p and the price turned on world truth (D46,
                    # WORKER_FINDING_NINE_CUSTOMER_YEARS_BILL_LESS_THAN_THEIR_GROSS_MARGIN_AT_
                    # ORIGIN_2026-10-14.md). The true bill is still billed where no estimate could
                    # be made (no published shape, no EAC/AQ, no TDCV: no 2016-2025 account, D48
                    # slice 4) or a row carries no rate.
                    priced = (
                        _estimate_records_at_tariff_rate(months[month], est_kwh, commodity,
                                                         by_register)
                        if est_kwh is not None and true_kwh == 0 else None
                    )
                    estimated_bill = (
                        generate_bill(
                            customer_id, priced, contract_type,
                            previous_bill_total_gbp, segment, commodity, payment_channel,
                        )
                        if priced is not None else true_bill
                    )
                bill = _annotate_billing_basis(estimated_bill, event, true_bill)
                bill["estimated_consumption_kwh"] = est_kwh
                # The figure the account was handed on registration, which the exception queue
                # weighs an opening estimate against (`release_on_measured_rate`, §4f).
                registry = (customer_data or {}).get(
                    "eac_kwh" if commodity == "electricity" else "aq_kwh")
                if registry:
                    bill["registry_annual_kwh"] = float(registry)
                consecutive_estimated = event.consecutive_estimated_count
                # A HELD ESTIMATE WAS NEVER SENT, so the catch-up reconciles it as billed nothing.
                # `validate_bills` holds bills after this function returns; reconciling the run as
                # if every estimate went out credited customers for charges they never received
                # (PROS-2017-0336: -£271.29 for 2018-03..04, a period with no invoice). The hold is
                # asked of the same `validate_bill`, and a release of the same
                # `release_on_measured_rate`, so it is decided in one place. The other estimate
                # released downstream is in a closed account's closing run, which no later read and
                # so no catch-up ever reaches (`release_at_closing_read`).
                # Licence reading: docs/market_research/back_billing_and_liability.md §12.
                if listed is not None:
                    bill["premise_council_tax_listed"] = listed
                result = validate_bill(bill)
                held = result.held and release_on_measured_rate(
                    bill, result, [b for b in bills if b["customer_id"] == customer_id]) is None
                pending_estimated_run.append({
                    "period_start": bill["period_start"],
                    "period_end": bill["period_end"],
                    "true_total_amount_gbp": bill["true_total_amount_gbp"],
                    "total_amount_gbp": 0.0 if held else bill["total_amount_gbp"],
                    "billed_kwh": 0.0 if held else bill["total_consumption_kwh"],
                    "used_kwh": true_kwh,
                    "settlement_records": months[month],
                    "used_register_kwh": (settled_by_register
                                          or _economy_7_register_kwh(months[month])),
                    "true_vat_gbp": bill["true_vat_gbp"],
                    "vat_gbp": 0.0 if held else bill["vat_gbp"],
                    # The rate each side was charged at, so the catch-up can print a line per rate.
                    "true_vat_rate": _vat_rate_of(true_bill, segment, commodity),
                    "vat_rate": _vat_rate_of(estimated_bill, segment, commodity),
                    "held": held,
                })
            # What the Treasury paid for this month's Energy Price Guarantee: its share on the
            # SETTLED volume, which is how the scheme paid ("based on electricity and gas settlement
            # data", reconciled after the scheme; default_tariff_cap_and_epg_on_the_bill.md). An
            # estimated bill's `hmt_epg_receipt_gbp` is the household's discount on the billed kWh,
            # and no catch-up revisits it, so it is not what the supplier received.
            epg_support = sum(r.get("hmt_epg_receipt_gbp", 0.0) for r in months[month])
            if epg_support or bill.get("hmt_epg_receipt_gbp"):
                bill["epg_support_gbp"] = epg_support
            # B7 slice 5: energy at a vacated premise before anyone is named is billed to "the
            # occupier". The world books it as occupier debt on the settled rows, so the bill
            # carries that share and the arrears engine does not collect or write it off again.
            # A share, not a flag: the month the occupant is named holds rows on both sides.
            occupier_gbp = sum(r.get("occupier_debt_gbp", 0.0) for r in months[month])
            share = occupier_window_share(months[month])
            if share:
                bill["occupier_debt_gbp"] = occupier_gbp
                bill["occupier_share"] = share
            # The EBSS credit the occupier's deemed account took that month (one per account per
            # month), so neither the arrears engine nor the ledger gives a named payer a second.
            occupier_credit = sum(r.get("occupier_scheme_credit_gbp", 0.0) for r in months[month])
            if occupier_credit:
                bill["occupier_scheme_credit_gbp"] = round(occupier_credit, 2)
            # What the account RECEIVED on the 1st, which the debt may have used only part of.
            month_credit = sum(r.get("occupier_scheme_month_credit_gbp", 0.0) for r in months[month])
            if month_credit:
                bill["occupier_scheme_month_credit_gbp"] = round(month_credit, 2)
            # B7 slice 6: a void month's standing charges are the OWNER's deemed charge, booked by
            # the world as `void_owner_charge_gbp`. Its own share, so the arrears engine asks no
            # named payer for it and no reader confuses the owner with "the occupier".
            void_gbp = sum(r.get("void_owner_charge_gbp", 0.0) for r in months[month])
            if void_gbp:
                revenue_gbp = sum(r.get("revenue_gbp", 0.0) for r in months[month])
                bill["void_owner_charge_gbp"] = void_gbp
                bill["void_owner_share"] = (
                    min(1.0, void_gbp / revenue_gbp) if revenue_gbp > 0 else 1.0)
            if is_final_bill_for_customer and customer_id in churned_ids:
                # The SLC 27.17 final bill. The exception queue reads it: a hold in the estimated
                # run it closes can wait for no later read (`pre_bill_validation._closing_runs`).
                bill["final_bill"] = True
            if instructed:
                bill["read_instruction_raised"] = previous_period_end
                bill["read_instruction_outcome"] = (
                    "actual" if event.status == "actual" else "no_read")
                bill["read_instruction_visit_sent"] = visit_sent
            if listed is not None:
                bill["premise_council_tax_listed"] = listed
            previous_period_end = bill["period_end"]
            bill["account_held_from"] = account_held_from
            # The meter type the supplier holds for the supply point, which the bill prints and the
            # raw export carries, so a page's printed type can be graded against the bills.
            # The meter in force on this bill's read date, not the type the account opened on: an
            # exchanged meter bills as smart from the exchange (D48 P0), and the raw export and the
            # read-duty register inherit it from here.
            bill["meter_type"] = meter_in_force(customer_id, bill["period_end"], meter_type)
            # The exchange that permits that type to move, dated on the supplier's own record. Absent
            # where there was none, so a book without exchanges is byte-identical.
            exchanged_on = meter_exchanged_on(customer_id, bill["period_end"])
            if exchanged_on is not None:
                bill["meter_exchanged_on"] = exchanged_on
            # The profile class the supply point is registered on (the MPAN top line), which the
            # supplier allocates; a PC2 meter is billed on its Day and Night registers.
            if customer_data.get("registered_profile_class") is not None:
                bill["profile_class"] = customer_data["registered_profile_class"]
            if commodity == "gas":
                # What every gas bill was converted at, and the unit its meter reads (C3).
                # The imperial flag is the metering record's, not the read's unit, so a register
                # that reads in a unit the record does not hold shows as a mismatch (leg (c)).
                bill.update(conversion_terms(), gas_read_unit=gas_read_unit,
                            gas_meter_imperial=customer_data.get("gas_meter_imperial") is True)
            bills.append(bill)
            if theft_screen_out is not None:
                screen_periods.setdefault(customer_id, []).append({
                    "customer_id": customer_id, "commodity": commodity,
                    "period_start": bill["period_start"], "period_end": bill["period_end"],
                    "read_status": event.status,
                    "registered_kwh": read_advance_kwh if event.status == "actual" else 0.0,
                    "void_owner_share": bill.get("void_owner_share"),
                    "occupier_share": bill.get("occupier_share"),
                    "billed_kwh": bill["total_consumption_kwh"],
                    "commodity_amount_gbp": bill["commodity_amount_gbp"],
                })
                screen_registry_kwh[customer_id] = (
                    (customer_data or {}).get("eac_kwh") if commodity == "electricity"
                    else (customer_data or {}).get("aq_kwh"))
            # One event per bill, in bills order -- appended here, in the same
            # step that appends the bill, so the two lists cannot fall out of
            # alignment by construction (the caller joins them positionally).
            if read_events_out is not None:
                read_events_out.append(event)
            # THE BILL THE HOUSEHOLD WAS ISSUED, not the one it would have received had the read
            # been actual (2026-09-01, pre-registered in `WORKER_PREREGISTRATION_WHAT_BASELINING_
            # ON_THE_ISSUED_BILL_MUST_SHOW_2026-09-01`, landed as `34d5120c7` BEFORE this change).
            #
            # This was `true_bill["total_amount_gbp"]`, so `bill_shock_pct` differenced every bill
            # against a bill nobody received: 63% of this book is estimated, the household got the
            # ESTIMATE, and the instrument measured against the TRUTH. Measured on the published
            # book, 9,813 of 10,655 pairs (92.1%) reproduce against the previous true total and
            # 3,198 (30.0%) against the issued one -- which is what made the field irreproducible
            # from its own artefact.
            #
            # WHY IT MATTERS RATHER THAN BEING TIDIER: on a run of estimates the household receives
            # the SAME estimate each month, so its experienced movement is near zero, and then the
            # catch-up month is one large jump. Flat, flat, flat, bang -- which is the shape the
            # published record describes ("a catch-up after months of estimates") and the shape the
            # true-bill baseline smooths away, because the true series moves every month while the
            # household's actual bills did not.
            #
            # AND IT NARROWS A TIMING EXPOSURE. `true_bill` is priced off the real settlement
            # records for a month the company has only ESTIMATED, so baselining on it made a
            # published field depend on a quantity the company could not have known when it issued
            # the bill. The issued total is what the company itself sent.
            previous_bill_total_gbp = bill["total_amount_gbp"]

    # Additive year-over-year comparison (see docstring above) -- a second
    # pass since it needs every bill for a customer already generated to
    # look back a full year, not just the immediately-prior one.
    totals_by_customer_month: dict[str, dict[str, float]] = {}
    mom_shock_by_customer_month: dict[str, dict[str, bool]] = {}
    for bill in bills:
        month = _billing_month(bill["period_end"])
        totals_by_customer_month.setdefault(bill["customer_id"], {})[month] = bill["total_amount_gbp"]
        mom_pct = bill.get("bill_shock_pct")
        mom_shock_by_customer_month.setdefault(bill["customer_id"], {})[month] = bool(
            mom_pct is not None and mom_pct >= 0.20
        )

    for bill in bills:
        month = _billing_month(bill["period_end"])
        year_ago_total = totals_by_customer_month.get(bill["customer_id"], {}).get(_year_ago_month(month))
        if year_ago_total is None or year_ago_total == 0:
            bill["bill_shock_yoy_pct"] = None
            bill["bill_shock_likely_seasonal"] = False
            continue
        yoy_pct = abs(bill["total_amount_gbp"] - year_ago_total) / year_ago_total
        bill["bill_shock_yoy_pct"] = yoy_pct
        mom_pct = bill.get("bill_shock_pct")
        # Exclude "shock aftermath" months (phase-close-evaluator finding,
        # 2026-07-10): a genuine anomaly month produces a large MoM shock
        # when it occurs; the FOLLOWING month, reverting back to a normal
        # baseline, ALSO shows a large MoM swing (the mirror image of the
        # drop back down) while its YoY stays small (both this and last
        # year's same month are normal) -- mislabelling that reversion month
        # itself as "seasonal" when the real cause is the PRIOR month's
        # anomaly, not this month's own seasonal pattern. Excluded by
        # checking the immediately-prior calendar month wasn't itself
        # flagged as a MoM shock.
        prior_month_was_shock = mom_shock_by_customer_month.get(bill["customer_id"], {}).get(
            _prior_calendar_month(month), False
        )
        bill["bill_shock_likely_seasonal"] = bool(
            mom_pct is not None and mom_pct >= 0.20 and yoy_pct < 0.20
            and not prior_month_was_shock
        )

    # W2_36: the theft screen reaches the billing run. The caller hands a list only when the company
    # switch is on (`DecisionPolicy.theft_screen_in_billing_run`), so no bill above moves either way.
    if theft_screen_out is not None:
        theft_screen_out.extend(
            screen_billing_run(screen_periods, tenancy_links, screen_registry_kwh))

    return bills


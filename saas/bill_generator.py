"""Bill generation — Phase 4c-4 / Phase 9a (physical simulation layer).

Aggregates a customer's per-settlement-period records (from
`simulation/settlement.run_settlement`) for one billing month into a bill:
total consumption, total amount due, average unit rate, and a *clarity
score* in [0, 1] (1 = very clear, 0 = very confusing).

Per the Key Domain Insight (CLAUDE.md): customer reaction to bills is
non-rational, and arithmetically correct bills frequently produce complaints
when they're hard to understand or jump unexpectedly month-to-month. Two
factors reduce clarity, both seed estimates pending real data:

1. **Tariff structure complexity** — `BASE_CLARITY_BY_CONTRACT_TYPE`. All
   current contracts are `"fixed_1yr"` (single flat rate) — maximally
   clear. Future multi-rate tariffs (e.g. Phase 5's time-of-use) would get a
   lower base.
2. **Consumption volatility within the month** — the coefficient of
   variation (stdev/mean) of daily consumption. A bill covering wildly
   uneven days (e.g. a cold spell, per Phase 4c-2/4c-3) is harder to
   reconcile against a flat unit rate than one covering steady days.
3. **Bill shock** — the percentage change in total amount due versus the
   previous month's bill, if supplied. A big swing is confusing even if both
   bills were individually correct.

Phase 9a: bills now include non-commodity pass-through (network charges +
levies), standing charge, and VAT via saas.non_commodity. The commodity
amount (from settlement records) is separated from non-commodity and
standing so the ledger can track pass-through costs correctly.

Standing-charge double-count fix (2026-07-11): the standing charge is sourced
from the settlement records' own year-calibrated field (folded there by
simulation/hedged_settlement.py / gas_settlement.py) and subtracted back out of
commodity_amount_gbp, rather than being independently recomputed from a flat
rate table and added a second time. See generate_bill() for detail. The
saas.non_commodity flat rate is retained only as a fallback for synthetic/
legacy records that carry no settlement-derived standing-charge field.

This module is pure: plain dicts/lists in, plain dict out. No imports from
`sim/`.
"""

import datetime
import statistics

from company.billing.dual_fuel_bill import vat_rate_for_supply
from saas.non_commodity import non_commodity_rate, standing_charge_rate

#: A two-rate term's bands, in the order a bill prints them: (record key stem, register label).
#: The settlement writer stamps `tou_<stem>_kwh` and `tou_<stem>_unit_charge_gbp` on each half-hour.
#: A smart ToU term uses Peak/Off-peak; an Economy 7 meter its Day and Night registers.
TOU_BANDS = (("peak", "Peak"), ("offpeak", "Off-peak"), ("day", "Day"), ("night", "Night"))
#: The labels of an Economy 7 meter's two registers, Day first.
ECONOMY_7_LABELS = ("Day", "Night")


def tou_registers(settlement_records, total_consumption_kwh, unit_charge_gbp,
                  non_commodity_gbp_per_kwh, hmt_epg_receipt_gbp):
    """One register per time-of-use band, or (None, reason) where the records cannot support them.

    SLC 22A.3: a Time of Use Tariff's rates are displayed separately wherever its charges are, and
    31H.1 asks for a bill the household can use to understand its tariff, so a two-rate bill prints
    each band's kWh and energy charge. Each register's `commodity_amount_gbp` is its band's own
    charge less the non-commodity line and the EPG share at the bill's flat per-kWh rates, so the
    registers sum to the bill's commodity line.

    Returns `(None, None)` for a single-rate bill. Where band fields are present but their kWh or
    charge does not reconcile with the bill (a pass-through term's revenue carries policy and
    network on top; an estimate priced flat over a void), it returns `(None, reason)`: one register
    is printed and the reason travels with the bill, rather than a split the records do not hold.
    """
    bands = []
    for stem, label in TOU_BANDS:
        kwh = sum(r.get("tou_%s_kwh" % stem, 0.0) for r in settlement_records)
        charge = sum(r.get("tou_%s_unit_charge_gbp" % stem, 0.0) for r in settlement_records)
        bands.append((stem, label, kwh, charge))
    if not any(kwh or charge for _, _, kwh, charge in bands):
        # A period that used nothing on a two-rate meter (a void stub read at 0) still identifies
        # each rate (SLC 22A.3): the records carry the meter's band keys at 0, so each is printed at
        # 0 kWh. Printed as one Anytime register it breached INV_E7_METER_BILLED_ON_TWO_REGISTERS
        # (OCC-574d893fd92d, 2025-02-11, book at 856758c1e9). No band key: single-rate, as before.
        present = [(stem, label) for stem, label in TOU_BANDS
                   if any("tou_%s_kwh" % stem in r for r in settlement_records)]
        if present and not total_consumption_kwh:
            return [{"band": stem, "label": label, "consumption_kwh": 0.0,
                     "commodity_amount_gbp": 0.0} for stem, label in present], None
        return None, None
    band_kwh = sum(b[2] for b in bands)
    band_charge = sum(b[3] for b in bands)
    if abs(band_kwh - total_consumption_kwh) > 1e-6 * max(1.0, total_consumption_kwh):
        return None, ("time-of-use bands hold %.3f kWh, the bill %.3f"
                      % (band_kwh, total_consumption_kwh))
    # Half a penny: the sums are of the same products in a different order.
    if abs(band_charge - (unit_charge_gbp + hmt_epg_receipt_gbp)) > 0.005:
        return None, ("time-of-use bands charge %.2f GBP, the bill's unit charge %.2f"
                      % (band_charge, unit_charge_gbp + hmt_epg_receipt_gbp))
    registers = []
    for stem, label, kwh, charge in bands:
        if kwh <= 0:
            continue
        share = kwh / total_consumption_kwh
        registers.append({
            "band": stem,
            "label": label,
            "consumption_kwh": kwh,
            "commodity_amount_gbp": (charge - kwh * non_commodity_gbp_per_kwh
                                     - hmt_epg_receipt_gbp * share),
        })
    return registers, None


def rate_lines(settlement_records, sc_field):
    """One line per contracted rate where the period crosses a price change, else None.

    SLC 22A.3 requires the Unit Rate(s) to be identified wherever the charges are displayed, and
    Ofgem's 2011 letter on apportioning price increases requires that the higher price is paid
    only for units used after the change. A period across a change was charged at two rates, so
    one blended p/kWh is neither of them
    (docs/market_research/tariffs_and_the_default_tariff_2026-10-25.md, "A bill across a price
    change"). Each record carries the term its writer settled (`term_start`), and a term begins on
    a day boundary, so grouping by it splits the period at the change. The kWh come from the
    supplier's own settled consumption, not from a split fitted to the total. Default-tariff terms
    are one per cap window, so a cap change is a term change too.

    `unit_charge_gbp` is all-in: revenue less the standing charge. That is the energy, the network
    and policy share and any EPG receipt together, which is the figure a term's rate is struck on.
    The lines sum to the bill's unit charge plus its EPG receipt. None for a period inside one
    term, or where any record carries no term (a legacy fixture cannot say where a change fell).
    """
    if any(record.get("term_start") is None for record in settlement_records):
        return None
    groups: dict = {}
    for record in sorted(settlement_records, key=lambda r: r["settlement_date"]):
        line = groups.setdefault(record["term_start"], {
            "term_start": record["term_start"], "period_start": record["settlement_date"],
            "consumption_kwh": 0.0, "unit_charge_gbp": 0.0, "hmt_epg_receipt_gbp": 0.0,
            "time_of_use": False})
        line["period_end"] = record["settlement_date"]
        line["consumption_kwh"] += record["consumption_kwh"]
        line["unit_charge_gbp"] += record["revenue_gbp"] - record.get(sc_field, 0.0)
        line["hmt_epg_receipt_gbp"] += record.get("hmt_epg_receipt_gbp", 0.0)
        if any(record.get("tou_%s_kwh" % stem) for stem, _ in TOU_BANDS):
            line["time_of_use"] = True
    if len(groups) < 2:
        return None
    return sorted(groups.values(), key=lambda g: g["period_start"])


BASE_CLARITY_BY_CONTRACT_TYPE = {
    "fixed_1yr": 1.0,
}
DEFAULT_BASE_CLARITY = 0.7

# Reduction in clarity score per unit of consumption coefficient-of-variation
# (stdev/mean of daily consumption_kwh across the billing period).
CONSUMPTION_CV_PENALTY_FACTOR = 0.5

# Reduction in clarity score per 100% change in total bill amount versus the
# previous month, capped at a 100% change (pct change beyond that doesn't
# further reduce clarity — the bill is already as confusing as it gets).
BILL_SHOCK_PENALTY_FACTOR = 0.5

#: The smallest |previous bill| worth expressing a percentage change against. The £5 was borrowed
#: from `monthly_bill_assembly.CATCHUP_MATERIALITY_THRESHOLD_GBP`, which is now a display flag only:
#: its "a supplier does not act below £5" had no source and was removed as a billing gate on
#: 2026-10-29 (estimate knowledge page section 9). Here it is a display floor with no source either.
#: Below it, `bill_shock_pct` is None: no meaningful comparison exists, and None is already what a
#: first bill carries.
BILL_SHOCK_BASELINE_FLOOR_GBP = 5.0

#: WHICH DEFINITION OF BILL SHOCK APPLIES IS DECIDED ENTIRELY BY HOW THE HOUSEHOLD PAYS
#: (`docs/market_research/what_bill_shock_is.md`, 2026-09-01, sourced from Ofgem's credit-balance
#: and Direct Debit Market Compliance publications and SLC 27.15/21BA — there is no SLC 27B; see
#: `docs/market_research/what_a_supplier_holds_to_size_a_direct_debit.md`). There are TWO
#: experiences in two populations, not one experience with three causes:
#:
#:   "payment"      — a level direct debit. The bill is a statement that arrives and is filed; the
#:                    shock is a MATERIAL CHANGE IN THE AMOUNT COLLECTED (±5% is a supplier review
#:                    convention, not a licence trigger; >100% was Ofgem's 2022 escalation cut, and
#:                    that one IS published), or a balance the household
#:                    does not understand. ~74% of GB domestic households.
#:   "bill"         — standard credit, and variable direct debit. The shock IS the bill. ~13%.
#:   "out_of_scope" — prepayment. No bill to be shocked by and no direct debit to be changed; the
#:                    equivalent experience is an unaffordable top-up or self-disconnection, a
#:                    different measurement with a different remedy. ~13%.
#:
#: The "prepayment" branch is reached: `simulation.household_segments.PaymentChannel` has a
#: prepayment member, and 163 resi legs of the 4ae8da9b0f book pay by it. (Correction, 2026-10-26:
#: this comment said the branch was unreachable and the book 0% prepayment; the channel was added
#: after it was written.)
BILL_SHOCK_POPULATION_BY_PAYMENT_CHANNEL = {
    "direct_debit": "payment",
    "standard_credit": "bill",
    "prepayment": "out_of_scope",
}

#: What the household is sent for a period, by how it pays. A prepayment meter is paid before use,
#: so the period's document is a statement of what the meter charged, never a bill that asks for
#: payment (`docs/market_research/what_a_prepayment_customer_is_sent_2026-10-26.md`). Every other
#: channel, and an unknown one, is sent a bill.
PREPAYMENT_CHANNEL = "prepayment"
PREPAYMENT_STATEMENT = "prepayment_statement"
CREDIT_BILL = "bill"
#: The `billing_basis` of a period on a prepayment meter: the meter took payment for the energy as
#: it was used, so the period is charged on what was used whether or not a read reached the
#: supplier. There is no estimate to make and no estimated run for a later read to true up.
CHARGED_AT_THE_METER = "prepayment_meter"


def document_for_channel(payment_channel: str | None) -> str:
    """`PREPAYMENT_STATEMENT` for a prepayment household, `CREDIT_BILL` for any other."""
    return PREPAYMENT_STATEMENT if payment_channel == PREPAYMENT_CHANNEL else CREDIT_BILL

#: The value when NO channel was supplied. Its own value, never one of the two real ones: a caller
#: that did not say how the household pays has not told us which definition applies, and defaulting
#: that to either would publish an unmeasured attribution as a measured one.
UNKNOWN_BILL_SHOCK_POPULATION = "unknown"

MIN_CLARITY_SCORE = 0.0
MAX_CLARITY_SCORE = 1.0


def bill_movement(
    total_amount_gbp: float, previous_bill_total_gbp: float | None
) -> tuple[float | None, float | None, float | None]:
    """`(movement, shock, baseline)` for one bill against the one before it.

    THE ONE PLACE THIS ARITHMETIC LIVES. It was written twice — here and again in
    `company.billing.monthly_bill_assembly`, which recomputes it after folding a catch-up
    correction onto the bill. Two copies of one definition is the shape that put five
    implementations of the VAT rule in this tree and a defect fixed in one of them still live in
    another a month later. The recompute now calls this.

    **`movement` is SIGNED and positive means the bill went UP.** It is the honest quantity: the
    relative change between what the household was asked for this month and last. The denominator
    is a magnitude because the sign of the baseline is not information about how far the bill
    moved (an issued total can be negative — a catch-up credit — and 169 of this book's bills are).

    **`shock` is `None` when the bill FELL, and it is not `0.0`.** A shock is an increase. The
    established definition says so for both populations
    (`docs/market_research/what_bill_shock_is.md`): for standard credit the three published
    triggers — cold weather, a usage change, a catch-up after estimates — are all upward, and for
    a level direct debit the regulated trigger is a payment *rise*. Measured on the published
    record, **45.9% of the movements this codebase called shocks (5,161 of 11,255) are bills that
    went DOWN**, including catch-up refunds: the world read a supplier returning money as an event
    that reduced clarity, identically to one that took money.

    `None` rather than `0.0` because a bill that fell has not been measured at zero shock — no
    shock happened to it. `0.0` would enter every downstream mean and drag it toward a number no
    household experienced, which is this project's `a_default_zero_parameter_turns_an_unobservable
    _cause_into_a_published_measured_zero` class. `None` is already a fully supported value at
    every consumer, because a first bill has always carried it. A bill that did NOT move keeps
    `0.0`: that IS measured, and it is zero.

    THIS IS WHY `simulation.contact_propensity` KEEPS ITS `>= 0` REFUSAL RATHER THAN LOSING IT.
    That guard crashed the publish cycle for 75 minutes on 2026-09-01 on a shock of -1.4434, and
    the guard was right: a negative value should never have reached it. The repair is here, at the
    definition, not there — wrapping the consumer in another `abs()` or an `or 0` would have
    reinstated exactly the fold this removes while looking like resilience.

    `baseline` is `None`, and so are the other two, when the previous total is missing or too
    small to divide by (`BILL_SHOCK_BASELINE_FLOOR_GBP`).
    """
    if (
        previous_bill_total_gbp is None
        or abs(previous_bill_total_gbp) < BILL_SHOCK_BASELINE_FLOOR_GBP
    ):
        return None, None, None
    movement = (total_amount_gbp - previous_bill_total_gbp) / abs(previous_bill_total_gbp)
    return movement, (movement if movement >= 0.0 else None), previous_bill_total_gbp


def consumption_coefficient_of_variation(settlement_records: list[dict]) -> float:
    """Coefficient of variation (population stdev / mean) of total daily
    consumption_kwh across the distinct settlement_dates in
    `settlement_records`. Returns 0.0 if there's only one day or the mean is
    zero (no variation to report)."""
    daily_totals: dict[str, float] = {}
    for record in settlement_records:
        daily_totals[record["settlement_date"]] = (
            daily_totals.get(record["settlement_date"], 0.0) + record["consumption_kwh"]
        )

    totals = list(daily_totals.values())
    if len(totals) < 2:
        return 0.0
    mean = statistics.mean(totals)
    if mean == 0:
        return 0.0
    return statistics.pstdev(totals) / mean


def applied_rates(segment: str, commodity: str, kwh: float, days: float,
                  period_start: str) -> tuple[float, float]:
    """The VAT rate and the non-commodity rate (GBP/MWh) one period is billed at.

    One function so the ledger can record the rates a bill applied without re-deriving them: the
    raw export carries both as CONTRACTED terms, and a second derivation would be free to differ.
    """
    return (vat_rate_for_supply(segment, commodity, kwh, days,
                                on=datetime.date.fromisoformat(period_start[:10])),
            non_commodity_rate(commodity, segment, year=int(period_start[:4])))


def generate_bill(
    customer_id: str,
    settlement_records: list[dict],
    contract_type: str,
    previous_bill_total_gbp: float | None = None,
    segment: str = "resi",
    commodity: str = "electricity",
    payment_channel: str | None = None,
) -> dict:
    """Aggregate one customer's `settlement_records` for one billing month.

    Phase 9a: bills include non-commodity pass-through, standing charge, VAT.

    Returns:
      {customer_id, period_start, period_end, total_consumption_kwh,
       commodity_amount_gbp, non_commodity_amount_gbp, standing_charge_gbp,
       vat_gbp, total_amount_gbp, average_unit_rate_gbp_per_mwh,
       clarity_score, bill_shock_pct, payment_channel,
       bill_shock_population, segment, commodity}

    `payment_channel` (2026-09-01) is how this household pays — the one attribute that decides
    WHICH DEFINITION of bill shock applies to it (`BILL_SHOCK_POPULATION_BY_PAYMENT_CHANNEL`). A
    real supplier knows it: it set the mandate up with the customer. It is passed IN rather than
    looked up, because this is company/SaaS-side code and the channel lives world-side — the same
    injection shape `saas/opex_ledger.py` already uses for this same field.

    THIS ARGUMENT CHANGES NO ARITHMETIC. `bill_shock_pct` is still the difference between two bills
    for every household including the ~70% for whom the bill is not what they pay. The bill now
    SAYS which definition it should have been measured under; making the measurement follow the
    definition is a separate change that moves published figures, pre-registered in
    `WORKER_PREREGISTRATION_WHAT_TELLING_THE_SHOCK_MEASURE_HOW_THE_HOUSEHOLD_PAYS_MUST_SHOW_
    2026-09-01`. This step exists so that split can be attributed when it happens.

    Raises ValueError if `settlement_records` is empty.
    """
    if not settlement_records:
        raise ValueError("settlement_records must be non-empty")

    dates = sorted(record["settlement_date"] for record in settlement_records)
    total_consumption_kwh = sum(record["consumption_kwh"] for record in settlement_records)
    raw_revenue_gbp = sum(record["revenue_gbp"] for record in settlement_records)

    period_start_date = datetime.date.fromisoformat(dates[0])
    period_end_date = datetime.date.fromisoformat(dates[-1])
    days_in_period = (period_end_date - period_start_date).days + 1

    # Standing charge -- SINGLE authoritative source (2026-07-11 double-count
    # fix). Real settlement records (simulation/hedged_settlement.py,
    # gas_settlement.py) already fold the year-calibrated, Ofgem-sourced daily
    # standing charge into `revenue_gbp` AND expose it as its own per-record
    # field (`standing_charge_gbp` for electricity, `gas_standing_charge_gbp`
    # for gas). We take the standing charge from that field and SUBTRACT it back
    # out of revenue so `commodity_amount_gbp` is genuinely pure commodity
    # revenue -- what the field name and its tests already claim it to be.
    #
    # Before this fix generate_bill() ADDITIONALLY recomputed a flat,
    # non-year-varying standing charge from saas.non_commodity and added it a
    # second time, so every resi/SME bill charged the standing charge twice
    # (once hidden inside commodity_amount_gbp, once as the visible line) and
    # every I&C bill charged a resi-rate standing charge that should be zero.
    #
    # The flat saas.non_commodity fallback is used ONLY for synthetic/legacy
    # records that carry no settlement-derived standing-charge field (test
    # fixtures pre-dating Phase 62); those records also never fold a standing
    # charge into revenue_gbp, so nothing is subtracted in that path.
    sc_field = "gas_standing_charge_gbp" if commodity == "gas" else "standing_charge_gbp"
    records_carry_sc = any(sc_field in record for record in settlement_records)
    if records_carry_sc:
        standing_charge_gbp = sum(record.get(sc_field, 0.0) for record in settlement_records)
        commodity_amount_gbp = raw_revenue_gbp - standing_charge_gbp
    else:
        standing_charge_gbp = days_in_period * standing_charge_rate(commodity, segment)
        commodity_amount_gbp = raw_revenue_gbp

    # Effective per-day standing charge for the calculation-transparency
    # breakdown (director's "Days x standing charges" ask): derived from the
    # actual billed standing charge so days_in_period x this == standing_charge_gbp
    # exactly, even across a year boundary where the daily rate itself changes.
    standing_charge_gbp_per_day = (
        standing_charge_gbp / days_in_period if days_in_period > 0 else 0.0
    )

    # Non-commodity pass-through: network charges + environmental levies.
    #
    # THE SAME DOUBLE COUNT AS THE STANDING CHARGE, ONE LINE DOWN (2026-10-10). Every settlement
    # writer already has these costs inside `revenue_gbp`: a pass-through or flex tariff adds the
    # actual policy and network cost to it explicitly, and a fixed or default tariff's unit rate is
    # all-in -- the published cap it is held under is all-in, and every writer's `net_margin_gbp`
    # deducts policy and network from that same revenue. Adding the line on top billed every
    # household the levies twice: 52-80 GBP/MWh on electricity, ~25% over the cap on a capped
    # account, money the supplier collected and never booked. On settlement records the line is now
    # carved OUT of revenue, so the total is revenue plus VAT. The blended rate only splits the
    # line; it cannot move the total. Legacy fixtures without the standing-charge field still add
    # it, as the standing-charge fallback above does.
    vat_rate, non_commodity_gbp_per_mwh = applied_rates(
        segment, commodity, total_consumption_kwh, days_in_period, dates[0])
    non_commodity_amount_gbp = total_consumption_kwh / 1000 * non_commodity_gbp_per_mwh
    if records_carry_sc:
        commodity_amount_gbp -= non_commodity_amount_gbp

    # THE ENERGY PRICE GUARANTEE'S SHARE, carved out the same way (2026-10-24). On a default tariff
    # in Oct 2022-Jun 2023 `revenue_gbp` is what the supplier received, and HM Treasury paid part of
    # it; the record says how much. The household is billed the rest. The receipt is the
    # supplier's Treasury receivable, booked by `saas.ledger`, and bears no VAT on this bill.
    hmt_epg_receipt_gbp = sum(record.get("hmt_epg_receipt_gbp", 0.0) for record in settlement_records)
    commodity_amount_gbp -= hmt_epg_receipt_gbp

    # VAT on the full pre-tax bill. An SME period at or below its fuel's de minimis is reduced-rated
    # (VAT Notice 701/19); the segment label alone charged those periods the standard rate.
    subtotal_gbp = commodity_amount_gbp + non_commodity_amount_gbp + standing_charge_gbp
    vat_gbp = subtotal_gbp * vat_rate
    total_amount_gbp = subtotal_gbp + vat_gbp

    # The unit rate the household is charged, which on a settled bill is the all-in rate it was
    # sold at -- unchanged by the carve-out above.
    unit_charge_gbp = commodity_amount_gbp + (non_commodity_amount_gbp if records_carry_sc else 0.0)
    average_unit_rate_gbp_per_mwh = (
        unit_charge_gbp / (total_consumption_kwh / 1000) if total_consumption_kwh > 0 else 0.0
    )
    registers, registers_withheld = (
        tou_registers(settlement_records, total_consumption_kwh, unit_charge_gbp,
                      (non_commodity_amount_gbp / total_consumption_kwh
                       if total_consumption_kwh > 0 else 0.0), hmt_epg_receipt_gbp)
        if records_carry_sc and total_consumption_kwh >= 0 else (None, None)
    )

    clarity_score = BASE_CLARITY_BY_CONTRACT_TYPE.get(contract_type, DEFAULT_BASE_CLARITY)
    clarity_score -= consumption_coefficient_of_variation(settlement_records) * CONSUMPTION_CV_PENALTY_FACTOR

    # THE BASELINE IS PUBLISHED BESIDE THE RATIO, and that is the whole of this change
    # (2026-09-01, `WORKER_FINDING_BILL_SHOCK_IS_THREE_CAUSES_AND_A_SIGN_COLLAPSED_INTO_ONE_ABS`).
    # `bill_shock_pct` is a ratio against `previous_bill_total_gbp`, and that number reached no
    # artefact -- so on the published book the stored value could be reproduced from the published
    # bills on only 3,198 of 10,654 consecutive pairs (30.0%). The 70% that could not are the ones
    # whose PREVIOUS bill was ESTIMATED (89% of them): that bill's total was later revised by the
    # catch-up reconciliation, so the stored ratio is a difference against a number that no longer
    # exists anywhere. A figure frozen before the rows it summarises were mutated is this project's
    # `figures_on_a_superseded_clock` class, and it was sitting inside the field that drives
    # satisfaction, clarity and contact propensity.
    #
    # Publishing the denominator does not fix the conflation of causes or the `abs()` -- both are
    # separately owed and both move published figures, so both are their own pre-registered
    # one-variable changes. It fixes the thing that has to come first: until the denominator is on
    # the bill, NOTHING can check either of them, because the ratio cannot be recomputed by anyone.
    # This change moves no financial figure; it only makes an existing one checkable.
    # A BASELINE TOO SMALL TO DIVIDE BY IS REFUSED, not divided by anyway.
    #
    # Moving the baseline to the ISSUED bill made near-zero denominators reachable: a catch-up can
    # settle a month to a few pence. The published run then carried a maximum `bill_shock_pct` of
    # **7,575.8** and an "average bill shock" for 2022 of **6.2 (620%)** against 0.3-0.6 in every
    # other year — a headline figure on the dashboard and in the annual report, dominated entirely
    # by division by nearly nothing. A percentage change against a baseline of £0.05 is not a
    # quantity; it is this project's most-filed publishing defect wearing a ratio's clothes.
    #
    # `None` IS ALREADY A SUPPORTED VALUE — a first bill has no baseline, so every consumer already
    # handles it (`contact_propensity` takes `float | None`, the annual report filters on
    # `is not None`, and clarity is only penalised when a shock exists). Refusing is therefore
    # cheaper than capping AND more honest: a cap would publish a bounded wrong number where the
    # truth is that no meaningful comparison exists.
    #
    # THE £5 is the display floor above (BILL_SHOCK_BASELINE_FLOOR_GBP). It is not sourced. The billing
    # gate it was borrowed from was removed: a supplier does correct a sub-£5 estimate error.
    # THE DIRECTION IS CARRIED, and it decides whether a shock happened at all -- see
    # `bill_movement`, which is now the one place this arithmetic lives. The numerator used to be
    # wrapped in `abs()`, so a bill that FELL was reported as a shock of the same size as one that
    # rose, and the clarity penalty below was applied to a household the supplier had just
    # refunded.
    bill_movement_pct, bill_shock_pct, bill_shock_baseline_gbp = bill_movement(
        total_amount_gbp, previous_bill_total_gbp
    )
    if bill_shock_pct is not None:
        clarity_score -= min(bill_shock_pct, 1.0) * BILL_SHOCK_PENALTY_FACTOR

    clarity_score = max(MIN_CLARITY_SCORE, min(MAX_CLARITY_SCORE, clarity_score))

    bill = {
        "customer_id": customer_id,
        "period_start": dates[0],
        "period_end": dates[-1],
        "total_consumption_kwh": total_consumption_kwh,
        "commodity_amount_gbp": commodity_amount_gbp,
        "non_commodity_amount_gbp": non_commodity_amount_gbp,
        "standing_charge_gbp": standing_charge_gbp,
        "vat_gbp": vat_gbp,
        "total_amount_gbp": total_amount_gbp,
        "average_unit_rate_gbp_per_mwh": average_unit_rate_gbp_per_mwh,
        "clarity_score": clarity_score,
        #: The INCREASE, or None where the bill did not rise. Never a negative "shock" and never
        #: a `0.0` standing in for one — see `bill_movement`.
        "bill_shock_pct": bill_shock_pct,
        #: THE SIGNED MOVEMENT, always present when a baseline exists, positive meaning the bill
        #: went up. The decrease is NOT deleted by the sign fix: 45.9% of what this codebase used
        #: to call a shock is here, under a name that says what it is. What a large DECREASE does
        #: to a household is a real question with no published magnitude behind it — Ofgem's
        #: definition-A experience is "a credit or debit balance they do not understand", which is
        #: about the payment and the balance rather than the bill — so it drives nothing here. A
        #: named gap rather than an invented coefficient.
        "bill_movement_pct": bill_movement_pct,
        #: The denominator both ratios were actually taken against. None exactly when
        #: `bill_movement_pct` is None (a first bill has nothing to be measured against), so the
        #: pair is either both-present or both-absent and a reader never has to guess which.
        "bill_shock_baseline_gbp": bill_shock_baseline_gbp,
        #: How the household pays, and therefore which of the two definitions of bill shock its
        #: `bill_shock_pct` should be read under. `None`/"unknown" exactly when the caller did not
        #: say — see UNKNOWN_BILL_SHOCK_POPULATION for why that is not silently one of the two.
        "payment_channel": payment_channel,
        "bill_shock_population": BILL_SHOCK_POPULATION_BY_PAYMENT_CHANNEL.get(
            payment_channel, UNKNOWN_BILL_SHOCK_POPULATION
        ),
        "document": document_for_channel(payment_channel),
        "segment": segment,
        "commodity": commodity,
        # Calculation-transparency breakdown (2026-07-10, director page comment
        # on /customers/: "Days x standing charges. Prices x days at that
        # price. We need to be able to explain the maths properly"). Both
        # days_in_period and standing_charge_gbp_per_day were already computed
        # locally above to derive standing_charge_gbp -- simply never exposed.
        # standing_charge_gbp_per_day is now derived from the actual billed
        # standing charge (standing_charge_gbp / days_in_period) rather than a
        # separate rate-table lookup, so the two can never disagree.
        "days_in_period": days_in_period,
        "standing_charge_gbp_per_day": standing_charge_gbp_per_day,
    }
    if registers is not None:
        bill["registers"] = registers
    if registers_withheld is not None:
        bill["tou_registers_withheld"] = registers_withheld
    lines = rate_lines(settlement_records, sc_field) if records_carry_sc else None
    if lines is not None:
        bill["rate_lines"] = lines
    if hmt_epg_receipt_gbp:
        # HM Treasury's share of this period's supply, ex-VAT. Not in `total_amount_gbp`, which is
        # what the household owes. Present only where it is non-zero, so no other bill changes.
        bill["hmt_epg_receipt_gbp"] = hmt_epg_receipt_gbp
    return bill

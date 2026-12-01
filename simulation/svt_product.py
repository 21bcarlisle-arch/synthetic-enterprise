"""The world's standard variable product: a price that changes on a calendar, not at a renewal.

WHY THIS EXISTS
---------------
`docs/design/DRAWN_BOOK_TARIFF_TYPE_FIDELITY_DETERMINATION.md` (2026-08-28) ruled that the
drawn book's silent `tariff_type` is a fidelity defect, that setting it to `fixed` is refused,
and that *"what is owed is a standard-variable product the world does not have."* This is that
product. The brief of 2026-08-30 restates it as WORK item 4, with the added requirement that it
be **generated from behaviour** and that the published split be a check on the output rather
than an input.

The world could settle exactly four products before this — `fixed`, `flex`, `deemed`,
`pass_through` — and none of them is a standard variable tariff. `deemed` comes closest and is
not it: it is out-of-contract spot + 20%, a gap BETWEEN contracts, priced as a penalty and
lasting days. An SVT is where two thirds of a real domestic book LIVES, for years, at a
published price.

WHAT MAKES IT A DIFFERENT PRODUCT AND NOT A DIFFERENT LABEL
-----------------------------------------------------------
Three properties, and each one is a thing a fixed term has that this does not:

  1. **No locked unit rate.** The rate is the published Ofgem default-tariff cap for the period,
     read from `simulation.svt_rates`. It changes when the cap changes and the household is not
     consulted. `build_renewal_schedule` locks `prev_fixed_unit_rate` for everything that is not
     `flex`; an SVT account never reaches that line because it never goes through that builder's
     loop at all.
  2. **No term boundary.** The segments below are CAP PERIODS, not contracts. A segment ending
     is a price change, not an expiry: nothing is renewed, nothing is offered, and the household
     makes no decision. That is why `run_phase2b` treats `svt` as an indexed tariff alongside
     `deemed` and `flex` — the renewal decision is gated out at exactly the same seam.
  3. **No renewal notice.** `notice_date` equals the segment start because there is nothing to
     give notice of. The 42-day notice a fixed term carries (`NOTICE_DAYS`) is a contractual
     artefact of a term ending.

WHY THE SEGMENTS ARE QUARTERS
-----------------------------
Not a modelling choice — it is the shape of the published series. `simulation/svt_rates.py` is
keyed on `(year, quarter_start_month)` with quarter starts at January, April, July and October,
and each period's rate holds until the next begins. Segmenting on anything else would either
average across a cap change or invent detail the anchor does not carry.

Before 2019 there was no cap and the series holds a supplier-set midpoint with a stated ±15%
band. The segmentation is the same; only the confidence in the number differs, and that is the
anchor's own caveat, not this module's.

ACCOUNTS ARE ASSIGNED TO THIS PRODUCT, AND THEY CAN LEAVE IT
------------------------------------------------------------
**This section used to say the opposite, and said it for eleven days after it stopped being
true.** It read *"WHAT THIS DELIBERATELY DOES NOT DO YET, AND WHY NO ACCOUNT IS ASSIGNED TO IT"*,
stated that *"an account on this product cannot currently leave"* and that *"the product exists
and settles, and nothing is assigned to it"*, and cited
`test_svt_product.py::test_no_account_is_on_the_svt_product_yet` as holding it there. Corrected
2026-09-04, beside the claim rather than over it, because `site/data/value_arms.json` sends a
reader to THIS FILE as the evidence for refusing 1,223 renewals at the product gate — and the
file was telling them nothing was on the product.

All three things that were owed before assignment are built:

  * the **inertia hazard** — `inertia_hazard_for_term` (below), delegating to
    `departure_risks.svt_inertia_hazard`. The anchored ceiling is still
    `renewal_engagement.PASSIVE_CHURN_CAP = 0.10` on a passive roller's realised churn, and a
    departure can land in any quarter because an SVT stint has no term structure.
  * **assignment generated from behaviour** — the C1b branch, in TWO places since 2026-09-16 and
    said so here because a docstring naming one home when there are two is this project's most
    expensive recurring shape. Electricity: `simulation/renewals.build_renewal_schedule`. Gas:
    `run_phase2b._build_gas_renewal_schedule`, which is a separate builder because gas terms are
    priced off NBP and a separate cold-start bootstrap, not because the DECISION differs. At each
    non-first resi fixed boundary, on either fuel, `rolls_active_renewal` decides whether the
    household shops or rolls onto the cap, at the anchored 35% population active-renewal rate
    with a per-household engagement archetype — same function, same seed grammar
    (`{household}_{rows emitted so far}`), same anchor. It assigns MID-TENURE and never touches
    the roster, which is why the old interlock — a scanner over `ELEC_CUSTOMERS` for
    `tariff_type: "svt"` — would have stayed green through exactly the change it existed to
    catch. It was retired and re-keyed to the property, as
    `test_an_account_on_the_svt_product_can_leave_it`.

    WHAT THE SHARED SEED GRAMMAR DOES AND DOES NOT MAKE TRUE, stated because it is a real
    simplification and not a claim. `household_of` strips the gas-leg suffix, so a dual-fuel
    household's two legs reach their FIRST boundary with the same household key and the same row
    count, and therefore roll the SAME answer — which is right: a household that shops, shops.
    Once either leg emits a different number of rows (an SVT stint emits one row per cap period
    and a fixed year emits one), the row counts diverge and the two legs decorrelate. That is not
    defended as fidelity; it is the cost of mirroring electricity's grammar exactly rather than
    inventing a second one, and it is strictly closer to the truth than what it replaces, which
    was gas never rolling at all. Keying the seed on the boundary DATE instead would correlate
    the legs for the whole tenure and is the obvious repair — it moves the electricity world, so
    it is a determination and not a tidy-up.
  * the **published year-by-year fixed/SVT split** printed beside the result as a CHECK. Never
    an input: if the split has to be set to land in range, the behaviour is wrong and setting it
    hides that. The report is `tools/svt_generated_share_check.py`, and the band it reads lives
    in `tools/published_tariff_mix.py` — which nothing in `simulation/` may import, held as a
    control by `test_the_published_check_band_cannot_be_read_by_the_world_it_judges`. Both of
    those files quote this bullet's rule as this module's own words; it is kept verbatim here so
    that their attributions stay resolvable.

WHAT THE CHECK SAYS, AND THAT IT IS NOT YET CLOSED
--------------------------------------------------
Run at `8b6c12e5a` on 2026-09-04, basis `all_domestic`: every one of the eight years carrying a
published band is OUT, all in the same direction — the world holds MORE households on a fixed
deal than the published record does, so **too few households roll and the world under-states how
much of a domestic book sits on the default tariff**. 2016 is a burn-in artefact of the window's
start (every account opens on a fixed term and cannot reach SVT before its first anniversary)
and must not be fitted; 2017–2025 is the behaviour. Filed as
`docs/staging/SEAT_FINDING_THE_WORLDS_FIXED_DEAL_SHARE_IS_OUTSIDE_THE_PUBLISHED_BAND_IN_EVERY_YEAR_2026-09-04.md`,
LATENT. Closing it moves MORE households onto SVT, which SHRINKS the value arm's reachable
surface and costs the company measured margin — recorded here before the fit, per R13, so that
"the fit made things worse" cannot later be read as a reason to abandon it.

REUSE
-----
REUSE: simulation/svt_product.py
CLASS: CUSTOM
INDEX: searched "svt", "standard variable", "variable tariff", "default tariff", "cap",
       "indexed", "deemed", "schedule".
       `simulation/svt_rates.py` owns the published rate series and is IMPORTED, never
       re-anchored — it is the anchor and the ceiling, and a second series for "what the cap
       is" would be one name and two numbers. It is a calendar table and cannot be a product by
       itself, which is the whole reason this module exists.
       `simulation/renewals.build_renewal_schedule` builds CONTRACT terms — it prices each term
       through `request_renewal_offer`, gives every term a 42-day notice date and locks
       `prev_fixed_unit_rate`. All three are properties of a contract ending, and all three are
       wrong for a product that never ends. Extending it with a fourth `tariff_type` branch
       would have put a no-renewal product inside a loop whose every line assumes a renewal;
       instead it DELEGATES here on one condition, which is the smaller change to that file.
       `simulation/renewals.py`'s own `deemed` branch is the nearest working analogue and was
       read closely: same "no offer, no notice, calendar-priced" shape, different economics
       (spot + premium, days long, a penalty) and it is emitted INSIDE the term loop as a gap
       between contracts, so it cannot carry a product that replaces the contract.
       `simulation/renewal_engagement.PASSIVE_CHURN_CAP` is the anchored inertia figure and is
       cited above rather than copied, because the hazard that consumes it is not built here.
"""

from __future__ import annotations

from datetime import date, timedelta

from company.interfaces.renewal_offer import request_company_forward_estimate
from sim.forward_curve import generate_forward_price
from simulation.departure_risks import svt_inertia_hazard
from simulation.market_switching_propensity import market_switching_multiplier
from simulation.price_cap_enforcement import (
    DOMESTIC_VAT_RATE,
    default_tariff_unit_rates_for_method_inc_vat,
    hmt_epg_receipt_gbp_per_mwh,
    payment_method_cap_factor,
)
from simulation.svt_rates import (
    CAP_PERIOD_START_MONTHS,
    get_svt_elec_rate_charged_to_household_gbp_per_mwh,
    get_svt_elec_rate_gbp_per_mwh,
    get_svt_gas_rate_charged_to_household_gbp_per_mwh,
    get_svt_gas_rate_gbp_per_mwh,
)

# Cap-period starts are now IMPORTED from `simulation/svt_rates.py`, which is where the published
# series lives. This file used to carry its own copy of the tuple under a comment saying
# `test_the_segment_starts_match_the_published_series` failed if the two disagreed — a control that
# has never existed in this tree, so the duplication was unguarded for as long as it stood. The
# import keeps every existing `svt_product.CAP_PERIOD_START_MONTHS` reader working unchanged.

#: What the world calls this product wherever a `tariff_type` is read.
SVT_TARIFF_TYPE = "svt"

#: The two rate readings a segment needs, per fuel: (what the tariff was PRICED at and what the
#: supplier was compensated to, what the HOUSEHOLD actually paid). Both legs come from
#: `simulation/svt_rates.py`, which is the only home of either series.
#:
#: A TABLE AND NOT A DISPATCHER FUNCTION, on purpose. `svt_rates` deliberately declines to publish
#: a `get_svt_rate(fuel, date)` of its own so that a caller always knows which instrument it got --
#: a pre-cap supplier-discretion estimate for 2016-18, a published ceiling after. This does not
#: undo that: the only caller is the segment loop below, which needs BOTH legs of ONE fuel to close
#: the `unit_rate = household_charged + hmt_epg_receipt` identity, and reading them from one row
#: is what stops a future edit pairing one fuel's cap with the other's charged rate. Nothing
#: outside this module may import it, for the reason `svt_rates` gives.
_RATE_LEGS_BY_FUEL = {
    "electricity": (
        get_svt_elec_rate_gbp_per_mwh,
        get_svt_elec_rate_charged_to_household_gbp_per_mwh,
    ),
    "gas": (
        get_svt_gas_rate_gbp_per_mwh,
        get_svt_gas_rate_charged_to_household_gbp_per_mwh,
    ),
}


def _ex_vat(inc_vat_gbp_per_mwh: float | None) -> float | None:
    """A commons rate (inc-VAT) restated on the basis settlement bills: ex-VAT.

    `svt_rates` publishes the cap as Ofgem does, VAT in, and keeps it that way because readers
    difference it against bills. But `unit_rate_gbp_per_mwh` is the field settlement books as
    ex-VAT revenue and every downstream reader grosses up by `DOMESTIC_VAT_RATE` again (the DD
    opening, `experienced_bill_shock._inc_vat`). Written inc-VAT, an SVT household paid the cap
    plus 5%, and its fixed-to-SVT step carried a 5% jump no bill showed it. All three legs pass
    through here so `unit = charged + receipt` still holds.
    """
    if inc_vat_gbp_per_mwh is None:
        return None
    return inc_vat_gbp_per_mwh / (1.0 + DOMESTIC_VAT_RATE)


def _next_cap_period_start(day: date) -> date:
    """The first cap-period start strictly after `day`."""
    for month in CAP_PERIOD_START_MONTHS:
        if month > day.month:
            return date(day.year, month, 1)
    return date(day.year + 1, CAP_PERIOD_START_MONTHS[0], 1)


def inertia_hazard_for_term(
    term: dict, *, stint_start: str | None, engagement_level: str, payment_channel: str,
    supplied_until: str | None = None,
) -> float:
    """The inertia hazard this term carries, and **0.0 for anything that is not an SVT segment**.

    C1b. THE GUARD IS THE POINT AND IT IS WHY THIS IS A FUNCTION RATHER THAN AN `if` IN THE RUN
    LOOP. `svt_inertia_hazard` will happily convert an annual rate for any caller who passes it a
    positive `segment_days`; nothing in it knows what product the days belonged to. Inlined at the
    call site, the only thing standing between a fixed-term household and a 10-20%/yr hazard it
    should never carry would be the branch condition of a 2,000-line loop, which no test can drive
    without a decade run. Here it is one call with one argument, so
    `test_a_fixed_term_household_is_never_given_the_inertia_hazard` can put a real fixed term in
    and read the answer.

    `stint_start` is the day this account's CURRENT continuous stint on the default tariff began
    -- not its acquisition date and not a lifetime total, because the published bands are cut on
    continuous tenure on SVT and a household that fixed in between has demonstrably shopped.
    `None` means the caller does not know, and that is treated as the stint starting at this
    segment (the RECENT band, 20%/yr), which is the higher hazard of the two: an unknown tenure
    fails toward the account being more likely to leave, never less.

    `engagement_level` is the HOUSEHOLD's archetype value (`household_segments.
    engagement_level_for_customer(...).value`), the same one its renewal decisions read. Required:
    the drift has a sourced engagement gradient (`departure_risks.SVT_INERTIA_DISENGAGED_RATIO`), and
    a caller that does not know the household cannot be handed the engaged rate by default.

    `supplied_until` is the exclusive day supply of this segment actually ended, when the run loop
    has cut it short of `term["term_end"]` (a move-out, the household's departure on its other
    leg, an erroneous gain returned). The hazard is exposure over days SUPPLIED: rolling a full
    cap period's drift over days the account had already gone put 112 of 9,131 SVT rows in the
    2026-11-27 capture on a hazard the recorded segment does not reproduce
    (`tools/fit_year_level_anchor.svt_composition_refusal`, which is the control that catches a
    caller forgetting to pass it).

    `payment_channel` is the household's `PaymentChannel` VALUE, the one its renewal gate reads
    (`household_segments.payment_channel_for_customer`). The drift takes the gate's own
    normalised factor, so the two routes carry one statement of the gradient, not two (W-A).
    """
    if (term.get("tariff_type") or "") != SVT_TARIFF_TYPE:
        return 0.0
    from simulation.household_segments import PaymentChannel, engagement_multiplier_for_channel
    segment_start = date.fromisoformat(term["acquisition_date"])
    segment_end = date.fromisoformat(term["term_end"][:10])
    if supplied_until is not None:
        segment_end = min(segment_end, date.fromisoformat(supplied_until[:10]))
    segment_days = (segment_end - segment_start).days
    stint = date.fromisoformat(stint_start) if stint_start else segment_start
    # THE MARKET YEAR IS THE SEGMENT'S OWN YEAR, taken from the day the cap period STARTS rather
    # than the day it ends. A segment straddling a year boundary was lived under the switching
    # conditions it began in, and the published series is annual: reading the end date would move
    # a 1 October segment into the next year's market, which is the year it has not reached yet.
    return svt_inertia_hazard(
        years_on_svt=(segment_start - stint).days / 365.25,
        segment_days=segment_days,
        market_switching_multiplier=market_switching_multiplier(segment_start.year),
        engagement_level=engagement_level,
        payment_channel_factor=engagement_multiplier_for_channel(PaymentChannel(payment_channel)),
    )


def build_svt_schedule(
    customer_id: str,
    original_acquisition_date: str,
    report_end_date: str,
    price_records: list[dict],
    lookback_temps_fn=None,
    *,
    fuel: str,
) -> list[dict]:
    """One segment per cap period from acquisition to report end, priced at the published rate.

    `fuel` IS REQUIRED AND KEYWORD-ONLY, AND HAS NO DEFAULT (2026-09-16). Every reading in the
    loop below is fuel-specific -- two cap series, two charged-to-household series, two EPG
    levels, two forward curves -- and a default would have made "electricity" the answer for a
    caller that never thought about the question. That is the shape this world has already paid
    for: the gas `tariff_type` read sat on `.get(..., "fixed")` for eight days looking exactly
    like the repaired electricity one. A missing `fuel` is now a `TypeError` at the call site
    rather than a gas household billed the electricity cap, which is a difference of about
    2.5x on the unit rate and nothing on the surface that would say so.

    Shaped exactly like the term dicts `simulation.settlement.run_settlement` expects, so a
    schedule from here is interchangeable with one from `build_renewal_schedule` at every
    downstream reader. The differences a reader can see are all in the VALUES:

      * `tariff_type` is `"svt"`, which `run_phase2b` treats as indexed — no renewal decision.
      * `notice_date` equals the segment start; there is nothing to give notice of.
      * `unit_rate_gbp_per_mwh` is the published cap rate for the period, not a struck price,
        restated EX-VAT (2026-10-01) because that is the basis settlement bills it on.
        No company module is asked to price it, because no supplier prices a capped default
        tariff — it is handed the number.
      * `household_charged_unit_rate_gbp_per_mwh` and `hmt_epg_receipt_gbp_per_mwh` SPLIT that
        rate into who paid it, and they sum back to it exactly. See below.

    WHO ACTUALLY PAID THE BILL (2026-09-08, and until today this world could not say). From
    2022-10-01 to 2023-06-30 the Energy Price Guarantee held a household's unit rate at
    34.0p/kWh while the Ofgem cap ran to 67.47p. It did that WITHOUT reducing supplier revenue:
    the supplier billed the guaranteed rate and HM Treasury paid it the difference. A world
    carrying one rate here has to choose which of those to be wrong about — bill the cap and
    every household-facing reading (its bill jumped, its offer looks cheap, it should churn) is
    taken against a number no household ever paid; bill the guarantee and roughly half the unit
    revenue leaves the three quarters that carry the most weight in the whole 2016–2025 record.

    So the segment carries all three and the identity is closed by construction:

        unit_rate = household_charged + hmt_epg_receipt

    `unit_rate_gbp_per_mwh` is UNCHANGED and remains what settlement bills, because it is the
    supplier's revenue and that is what it always was. What is new is that a consumer asking a
    question ABOUT THE HOUSEHOLD now has a field to read instead of the revenue one, and
    `simulation/bill_shock_tracker` is the first to take it. Outside the EPG windows the receipt
    is 0.0 and the two rate fields are the same number, so nothing before 2022-10 or after
    2023-06 moves at all.


    The first segment starts on the acquisition date rather than on a cap boundary, so a
    household that arrives mid-quarter is billed from the day it arrived at the rate then in
    force. Every subsequent segment starts on a boundary.

    `price_records` and `lookback_temps_fn` are used only for the two forward-price estimates --
    the SIM's own, which settlement needs, and the company's, asked through its door -- and
    neither is a price offered to anybody. The signature deliberately does NOT take `eac_kwh` or `segment`: neither can change
    a capped rate, and taking them would invite a future edit that lets them.

    THE SEGMENTATION IS THE SAME FOR BOTH FUELS AND THAT IS NOT AN ASSUMPTION MADE HERE. The
    Default Tariff Cap Act names both fuels and Ofgem publishes one cap schedule covering both, so
    `CAP_PERIOD_START_MONTHS` is a property of the instrument rather than of electricity — the
    commons artefact `ofgem_default_tariff_cap_windows.json` has carried the gas leg at the same
    granularity since W3_1b. What differs between the fuels is the LEVEL, and that is the whole of
    what `_RATE_LEGS_BY_FUEL` selects.
    """
    try:
        cap_rate_of, charged_rate_of = _RATE_LEGS_BY_FUEL[fuel]
    except KeyError:
        # FAIL CLOSED, NAMING THE REASON. A fuel with no published domestic default tariff has no
        # SVT product to be put on, and inventing one would put a made-up ceiling into settlement
        # under a name that says "published".
        raise ValueError(
            f"no published domestic default-tariff series for fuel {fuel!r}: "
            f"`simulation/svt_rates.py` publishes {sorted(_RATE_LEGS_BY_FUEL)} and an SVT "
            "segment cannot be billed off a cap that does not exist"
        ) from None

    segment_start = date.fromisoformat(original_acquisition_date)
    report_end = date.fromisoformat(report_end_date)
    segments: list[dict] = []

    while segment_start <= report_end:
        segment_start_str = segment_start.isoformat()
        next_start = _next_cap_period_start(segment_start)
        segment_end = min(next_start, report_end + timedelta(days=1))

        # EX-VAT, because settlement bills this field as ex-VAT revenue; see `_ex_vat`.
        rate = _ex_vat(cap_rate_of(segment_start_str))
        # THE RECEIPT IS ASKED FOR, NOT DIFFERENCED, and the reason is about what the CONTROL
        # means, not about what the number is. `receipt = rate - charged` returns the identical
        # value on every date -- proven by mutation, 2026-09-08: swapping this line for the
        # subtraction leaves all fifteen controls green, so the two are equivalent and this
        # comment does not get to claim otherwise. What the subtraction would change is that
        # `unit_rate == household_charged + hmt_epg_receipt` becomes true by arithmetic, so the
        # control asserting it stops being able to fail while still reading as coverage of the
        # one property that matters here. Asking the accessor keeps the identity a claim about
        # three independent readings of the commons. Only `test_the_segment_asks_for_the_receipt
        # _rather_than_differencing_it` can see the difference, because no behaviour can.
        #
        # Both rate legs are None on exactly the same dates (pre-2016), and a receipt against a
        # bill that could not be computed is unknown rather than zero, so the split is only
        # written where both legs are numbers.
        charged = _ex_vat(charged_rate_of(segment_start_str))
        receipt = (
            None
            if (rate is None or charged is None)
            else _ex_vat(hmt_epg_receipt_gbp_per_mwh(fuel, segment_start))
        )
        lookback_temps = (
            lookback_temps_fn(segment_start_str) if lookback_temps_fn else None
        )
        sim_fwd = generate_forward_price(
            segment_start_str, price_records, lookback_daily_mean_temps_c=lookback_temps,
            fuel=fuel,
        )
        segments.append({
            "customer_id": customer_id,
            "acquisition_date": segment_start_str,
            # NO NOTICE. A fixed term carries `term_start - NOTICE_DAYS` because a contract is
            # ending and the supplier must say so. Nothing is ending here.
            "notice_date": segment_start_str,
            "unit_rate_gbp_per_mwh": rate,
            # WHO PAID IT. Equal to `unit_rate_gbp_per_mwh` with a 0.0 receipt on every day
            # outside 2022-10-01..2023-06-30; inside, the household's share and HM Treasury's.
            "household_charged_unit_rate_gbp_per_mwh": charged,
            "hmt_epg_receipt_gbp_per_mwh": receipt,
            "forward_price_gbp_per_mwh": sim_fwd,
            # THE COMPANY'S OWN VIEW, ASKED AT THE SEGMENT'S START (2026-10-12). The company does
            # not price a capped rate, but it does act on this segment: the run loop hands this
            # field to the hedge desk (the VaR sizing and the contract's agreed price, on both
            # fuels) and to the move-with-us offer as its cost. It used to be `sim_fwd`, so those
            # decisions were taken on the world's forward. It is now the gas schedule's door, asked
            # on the records before the segment starts -- there is no notice period on a cap
            # segment, so the start IS the decision date. The world's estimate survives only as
            # the cold-start fallback, the same leak register §3a already owes on the gas path.
            "company_forward_price_gbp_per_mwh": request_company_forward_estimate(
                commodity=fuel,
                notice_date=segment_start_str,
                observable_price_records=price_records,
                fallback_gbp_per_mwh=sim_fwd,
            ),
            "tariff_type": SVT_TARIFF_TYPE,
            "term_end": segment_end.isoformat(),
        })
        segment_start = next_start

    return segments


def price_segment_for_payment_method(
    segment: dict, *, fuel: str, method_held: str | None,
) -> dict:
    """Re-price one SVT segment at the cap column for the method the company holds that day.

    `build_svt_schedule` runs before the run loop, where no method register can be asked, so it
    prices every segment at the published level, which is the direct-debit column. The run loop
    asks the company's own register (`SimInterface.get_payment_method`, as of the segment's start)
    and hands the answer here. SLC 28AD caps a prepayment default tariff at the prepayment level;
    `price_cap_enforcement.payment_method_cap_factor` says which column binds and why the DD level
    stands where the method's own column is higher.

    `method_held` and not `payment_method`: this hands the world's re-pricer the method, not the
    company, so it is not one of the run's company calls that
    `test_run_phase2b_hands_the_company_its_payment_method` holds to `_company_payment_method`.

    The three rate legs are re-read together so `unit = charged + receipt` still holds. A segment
    the factor leaves at 1.0 (direct debit, standard credit, no method, pre-cap) is returned as is.
    """
    start = date.fromisoformat(segment["acquisition_date"])
    if payment_method_cap_factor(fuel, start, method_held) == 1.0:
        return segment
    priced, charged, receipt = default_tariff_unit_rates_for_method_inc_vat(
        fuel, start, method_held)
    segment["unit_rate_gbp_per_mwh"] = _ex_vat(priced)
    segment["household_charged_unit_rate_gbp_per_mwh"] = _ex_vat(charged)
    segment["hmt_epg_receipt_gbp_per_mwh"] = _ex_vat(receipt)
    segment["priced_for_payment_method"] = method_held
    return segment


def stamp_hmt_epg_receipt(
    records: list[dict], *, fuel: str, method_held: str | None = None,
) -> list[dict]:
    """Write HM Treasury's share of each settled default-tariff period onto its record.

    `revenue_gbp` is what the supplier receives, and on an SVT term during the Energy Price
    Guarantee the household paid only part of it. Settlement bills the revenue rate, so without
    this the household's invoice carried the Treasury's half: 1,817 svt invoices on the 19 Oct run
    (cause B, `SEAT_FINDING_SVT_BILLS_ABOVE_THE_CAP_ARE_TWO_DEFECTS_NOT_A_GRADING_ARTEFACT_2026-10-23`).
    `hmt_epg_receipt_gbp` is that share in pounds, ex-VAT like `revenue_gbp`, read per day from the
    same accessor the segment's own split reads, so the bill and the segment cannot disagree.
    `saas.bill_generator` carves it out of the household's line; `revenue_gbp` is untouched.

    Only a record whose receipt is positive is stamped, so every bill outside 2022-10..2023-06 is
    byte-identical. The caller decides the record is a domestic `svt` term; the EPG reached no
    non-domestic supply.

    The per-MWh rate rides beside the pounds because a void row has 0 kWh and so a 0.0 receipt, and
    the company still bills an estimate on it at the row's tariff rate: without the rate that
    estimate charged the household the Treasury's share (8 invoices on the `88cdf35e48` run, the
    largest over by exactly cap minus EPG).

    `method_held` is the one the term was priced for (`price_segment_for_payment_method`), so
    the receipt is the method's cap less the EPG, not the DD cap's.
    """
    for rec in records:
        _day = date.fromisoformat(rec["settlement_date"][:10])
        _rates = default_tariff_unit_rates_for_method_inc_vat(fuel, _day, method_held)
        receipt = (hmt_epg_receipt_gbp_per_mwh(fuel, _day) if _rates is None else _rates[2])
        if receipt:
            rec["hmt_epg_receipt_gbp_per_mwh"] = _ex_vat(receipt)
            rec["hmt_epg_receipt_gbp"] = (
                (rec.get("consumption_kwh") or 0.0) / 1000.0 * rec["hmt_epg_receipt_gbp_per_mwh"])
    return records

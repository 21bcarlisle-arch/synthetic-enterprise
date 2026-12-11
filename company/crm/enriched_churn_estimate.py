"""Enriched company churn estimate combining rate-sensitivity and payment-behaviour signals.

The rate-change model (company/crm/churn_model.py) captures price-sensitivity churn:
customers who shop around when rates rise. It misses stress-driven churn: customers
who disengage due to financial pressure regardless of the rate change.

The payment-behaviour model (company/crm/payment_churn_model.py) captures stress signals
from observable payment records: POOR/CRITICAL scores flag at-risk customers whose
departure the rate model may not predict.

enriched_churn_estimate() takes the max of both models. This ensures:
- Price-sensitive departures flagged by rate model are not suppressed
- Stress-driven departures flagged by payment model are not missed
- Excellent behaviour + low rate increase can suppress below rate model alone

All inputs are observable by the company. No SIM internals accessed.
"""
from __future__ import annotations

import math
import statistics
from typing import Optional

from company.crm.churn_model import (
    ARREARS_STATE_UNKNOWN,
    MAX_CHURN_PROBABILITY,
    estimate_churn_probability,
    estimate_passive_churn_probability,
)
from company.crm.competitive_pressure import (
    EngagementReading,
    active_pressure_ledger,
    derived_market_pressure_multiplier,
)
from company.crm.market_conditions import market_rate_move_pct
from company.crm.payment_behaviour_analytics import BehaviourScore
from company.crm.payment_churn_model import combined_churn_probability
from saas.churn_model import BASE_ANNUAL_CHURN_PROBABILITY

INDUSTRY_BASE_CHURN_RATE: float = 0.05


def _apply_market_conditions(p_leave: float, multiplier: float) -> float:
    """Scale a churn probability by the market-conditions multiplier IN SURVIVAL SPACE.

    `result = 1 - (1 - p) ** m` rather than `result = p * m`, and the difference is a captive
    floor (2026-08-25). The old form bounded the estimate at `m` itself, so in 2022 (m = 0.44)
    no customer could ever be given more than a 44% chance of leaving -- 56% of every account
    modelled as staying whatever it was charged, in exactly the shape the churn model's own
    0.95 ceiling had, one layer up and reached by a different route. A decision maximising
    `P(stay) x margin` is unbounded against either.

    Survival space is not a device to get rid of it; it is what the multiplier IS. It scales an
    annual switching RATE (published DESNZ series, 2024 = 1.0), and rates compose through the
    survivor function, not by multiplying probabilities. Two consequences fall out rather than
    being asserted: it agrees with the old form to first order where every real renewal sits
    (p = 0.10, m = 0.44: 0.0440 before, 0.0453 now), and it cannot bound the estimate away from
    1.0 for any finite m, because `(1 - p) ** m -> 0` as `p -> 1` whatever m is.
    """
    survival = max(0.0, 1.0 - float(p_leave))
    if survival <= 0.0:
        return 1.0
    return 1.0 - survival ** max(0.0, float(multiplier))


#: How much more or less a payment method SHOPS, as the company is entitled to believe it.
#:
#: PUBLISHED, AND THEREFORE THE COMPANY'S TO READ. Ofgem's Consumer Impacts of Market Conditions
#: survey wave 6, Table 56: of households on standard credit 5.7% switched supplier in six months,
#: direct debit 5.6%, prepayment 3.1%, against a 5.3% population base
#: (`docs/market_research/what_a_supplier_can_observe_about_switching_propensity_cim_w6.md`).
#: A regulator's published survey is exactly the kind of thing a real supplier reads, so this
#: crosses no wall: the company is not being told the world's parameter, it is reading Ofgem.
#:
#: NORMALISED ON THE SAME BASE THE RATES ARE QUOTED AGAINST, so a book of average composition is
#: unchanged and only the MIX moves the answer. Without that this would be a blanket uplift to
#: every churn estimate wearing a payment method's name.
_CIM_SWITCH_RATE_BY_METHOD = {
    "direct_debit": 0.056,
    "standard_credit": 0.057,
    "prepayment": 0.031,
}
_CIM_POPULATION_BASE = 0.053


def payment_method_engagement_factor(payment_method: str | None) -> float:
    """The PUBLISHED reading of how much this payment method shops, relative to the market.

    IT READS OFGEM AND NOTHING ELSE, AND SINCE 2026-09-30 IT IS NOT THE PRIOR'S CENTRE. CIM w6
    counts households that switched in six months, a rate per unit of EXPOSURE. The company uses
    the factor per renewal DECISION, and nothing published splits the one into the other (see
    `payment_method_engagement_reading`). What this table still sets is the prior's WIDTH,
    `_CIM_ENGAGEMENT_PRIOR_LOG_VARIANCE`: how far a channel can plausibly sit from the book.
    `derived_payment_method_engagement_factor` is what a churn estimate should call.

    None -- and any method this table does not know -- returns 1.0 exactly, rather than raising:
    a CRM record carrying a method nobody has heard of is a data-quality problem, not a reason to
    refuse to estimate churn for that customer.
    """
    if payment_method is None:
        return 1.0
    rate = _CIM_SWITCH_RATE_BY_METHOD.get(payment_method)
    if rate is None:
        return 1.0
    return rate / _CIM_POPULATION_BASE


#: The scale on which THIS BOOK's factor for a channel may differ from the national survey's,
#: computed from the survey itself rather than asserted -- the dispersion the published rates show
#: ACROSS the payment methods they cover, in log space. Exactly the argument
#: `competitive_pressure.PRIOR_LOG_VARIANCE` makes across the ten years its series covers, with the
#: axis the published evidence actually varies along swapped from time to channel.
_CIM_ENGAGEMENT_PRIOR_LOG_VARIANCE: float = statistics.pvariance(
    [math.log(payment_method_engagement_factor(m)) for m in _CIM_SWITCH_RATE_BY_METHOD]
)


def payment_method_engagement_reading(
    payment_method: str | None, renewal_year: int | None = None
) -> EngagementReading:
    """What the company believes about this channel's propensity to shop, and everything behind it.

    A prior updated by this book's own realised losses on this channel against the book's own
    realised losses overall -- the same precision-weighted log-space blend, and literally the same
    two functions, that `competitive_pressure` runs for the market-wide multiplier.

    THE PRIOR IS CENTRED AT 1.0, NO EFFECT, AND THAT IS A DECLARED GAP (2026-09-30, PB6). Until
    this date it was centred on CIM's 0.585 for prepayment. That is a per-EXPOSURE ratio: (renewal
    decisions a channel reaches, relative) x (departure per decision, relative). It was applied as
    though it were the second factor alone, and nothing published separates the two. The open
    question that would move the centre is a
    practitioner's: "at the end of a fixed deal, is a prepayment customer less likely to switch
    than a direct-debit one, or is their lower switching all in never reaching a fixed deal?" The
    width is still CIM's own spread, so enough of the book's own evidence can carry the belief to
    0.585 or past it. (`docs/staging/WORKER_FINDING_PB6_THE_ENGAGEMENT_FACTOR_IS_USED_PER_DECISION_*`.)

    OUTSIDE A RUN SCOPE THE READING IS THE PRIOR. A caller with no ledger has observed nothing,
    so every channel gets the same 1.0, and the payment method moves no estimate until a book says
    it should.
    """
    prior = 1.0
    ledger = active_pressure_ledger()
    if ledger is None:
        return EngagementReading(
            payment_method, renewal_year, prior, prior,
            "no run scope: prior only")
    return ledger.payment_method_engagement_reading(
        payment_method, renewal_year,
        prior=prior, prior_log_variance=_CIM_ENGAGEMENT_PRIOR_LOG_VARIANCE)


def derived_payment_method_engagement_factor(
    payment_method: str | None, renewal_year: int | None = None
) -> float:
    """The engagement factor a churn estimate scales by -- the drop-in for the published table.

    Outside a run scope, or before the company has seen a single leaver's payment channel, it
    returns the prior, 1.0, so the channel moves no estimate until the book's own evidence does.
    """
    return payment_method_engagement_reading(payment_method, renewal_year).factor


def enriched_churn_estimate(
    old_rate_gbp_per_mwh: float,
    new_rate_gbp_per_mwh: float,
    tenure_years: float,
    annual_consumption_kwh: float = 0.0,
    *,
    bill_shock_count: int = 0,
    behaviour_score: Optional[BehaviourScore] = None,
    satisfaction_score: Optional[float] = None,
    fuel: str = "electricity",
    hedge_fraction: float = 0.0,
    hangover_periods_remaining: int = 0,
    segment: str = "resi",
    renewal_year: int | None = None,
    payment_method: str | None = None,
    arrears_state: str = ARREARS_STATE_UNKNOWN,
    published_default_rate_gbp_per_mwh: float | None = None,
    channel_blind: bool = False,
    best_deal_gap_share: float | None = None,
    slope_reference_rate_gbp_per_mwh: float | None = None,
) -> float:
    """Return enriched churn probability from rate-sensitivity and payment-behaviour signals.

    rate_estimate  = estimate_churn_probability(old_rate, new_rate, tenure, ...)
    payment_estimate = combined_churn_probability(bill_shock_count, behaviour_score, satisfaction_score)
    result = max(rate_estimate, payment_estimate) x derived_market_pressure_multiplier(renewal_year),
    capped at MAX_CHURN_PROBABILITY.
    No base-rate floor applied -- company estimates may be low when there is no evidence of
    churn risk. Use PASSIVE_BASE_CHURN_RATE from churn_model.py for passive renewers specifically.

    When behaviour_score and satisfaction_score are both None and bill_shock_count is 0,
    payment_estimate = BASE_ANNUAL_CHURN_PROBABILITY (same as combined_churn_probability baseline),
    so the enriched estimate equals the rate model for backward compatibility.

    renewal_year: if given, scales the combined estimate by the company's competitive-pressure
        belief (`company.crm.competitive_pressure`) -- even a customer with rate-driven or
        stress-driven churn risk is less likely to actually leave in a year with no cheaper
        competitor deal to switch to. Defaults to None (multiplier 1.0, unchanged behaviour).

        THAT BELIEF IS NO LONGER THE PUBLISHED YEAR TABLE (2026-08-28). It is the table used as
        a PRIOR and updated by the company's own realised losses against what it predicted.
        Outside a run scope the update has no evidence and the value IS the table, so nothing
        that does not opt in sees a difference; inside a run the company can, for the first
        time, notice that a rival is competing harder than the national series says.

    arrears_state: this account's position on the company's OWN arrears ledger, forwarded to
        `estimate_churn_probability`. Read it with
        `churn_model.arrears_state_from_collections(arrears_engine.collections_snapshot(...))`.

        IT DOES NOT COME THROUGH THE SEAM AND MUST NOT, which is why nothing was added to
        `SimInterface.get_churn_estimate` alongside this. Arrears is the supplier's own
        accounts-receivable ledger -- a supplier knows who owes it money -- so asking the world
        for it would be the defect, in exactly the way the conversion-desk research already
        distinguishes the company's own CRM record from the payment method that legitimately
        crosses. Defaults to `unknown`, which is unchanged behaviour.

    payment_method: scales the result by how much this channel shops relative to the book.
        THAT BELIEF IS NO LONGER OFGEM'S PUBLISHED COEFFICIENT EITHER (2026-09-06, PB7). Same
        shape, same ledger, same no-look-ahead rule: the CIM survey is the prior and the
        company's own leavers by channel are the likelihood. None, an unrecognised method, or
        no run scope all give exactly the published factor.

    channel_blind: the belief a PRICE may rest on. Director, 2026-09-23: turning customers down on
        payment behaviour, credit or arrears is ordinary practice, but shifting cost onto prepayment
        customers isn't; the principle (restated 2026-10-08) is that cost is not loaded onto a group
        because it is less able or less likely to push back. (Corrected 2026-10-08: this line had
        paraphrased the ruling as "a price keyed to the meter may not".) The channel is ignored: the
        engagement factor is the book's own 1.0, and the learned price response is the one pooled
        over every channel rather than this channel's. The churn desk's belief keeps the channel.
    """
    if channel_blind:
        payment_method = None
    rate_est = estimate_churn_probability(
        old_rate_gbp_per_mwh,
        new_rate_gbp_per_mwh,
        tenure_years,
        annual_consumption_kwh,
        fuel=fuel,
        hedge_fraction=hedge_fraction,
        hangover_periods_remaining=hangover_periods_remaining,
        segment=segment,
        arrears_state=arrears_state,
        # The market-wide half of this customer's rate change, from the company's own reading
        # of the published cap. Netted off inside the rate model so its sensitivity applies to
        # what THIS SUPPLIER did. Zero -- no netting -- when the year is unknown.
        market_move_pct=market_rate_move_pct(renewal_year, fuel=fuel),
        # When the company has read the published default for this fuel and day, the rate term
        # reads the offer's gap to it and the netting above is not applied. See
        # `estimate_churn_probability`'s `reference_rate_gbp_per_mwh`.
        reference_rate_gbp_per_mwh=published_default_rate_gbp_per_mwh,
        # P1: measured against the market's cheapest fix when the caller reads the published gap.
        # The B8 exposure below still reads the default: P1 changes the rate term's reference only.
        best_deal_gap_share=best_deal_gap_share,
    )
    payment_est = combined_churn_probability(bill_shock_count, behaviour_score, satisfaction_score)
    result = _apply_market_conditions(max(rate_est, payment_est),
                                      derived_market_pressure_multiplier(renewal_year))
    result *= derived_payment_method_engagement_factor(payment_method, renewal_year)
    # B8: the price response the company has learned from its own renewals, applied to the final
    # belief as a correction per unit of the offer's gap to the published default. Zero unless
    # the active policy asks for it and the company has evidence, so every existing caller is
    # byte-identical. Lazy import: pricing imports this module.
    from company.pricing.discovered_price_sensitivity import (
        EVERY_CHANNEL,
        applied_correction,
        correction_exposure,
        learned_correction,
        own_move,
    )
    channel = EVERY_CHANNEL if channel_blind else payment_method
    if learned_correction(channel, fuel, renewal_year):
        move = own_move(new_rate_gbp_per_mwh, old_rate_gbp_per_mwh, fuel, renewal_year,
                        segment=segment,
                        # Q4: the default this household's own method is capped at, where the
                        # caller resolved one (`slope_reference_rate`); the rate term above
                        # keeps the published default either way.
                        published_default_rate_gbp_per_mwh=(
                            slope_reference_rate_gbp_per_mwh
                            if slope_reference_rate_gbp_per_mwh is not None
                            else published_default_rate_gbp_per_mwh))
        move = correction_exposure(move, annual_consumption_kwh, fuel, segment)
        if move is not None:
            # Through zero, or (P2's switch) centred at the window's mean exposure.
            result += applied_correction(channel, fuel, renewal_year, move)
    return max(0.0, min(result, MAX_CHURN_PROBABILITY))


def enriched_passive_churn_estimate(
    old_rate_gbp_per_mwh: float,
    new_rate_gbp_per_mwh: float,
    tenure_years: float,
    *,
    bill_shock_count: int = 0,
    behaviour_score: Optional[BehaviourScore] = None,
    satisfaction_score: Optional[float] = None,
    renewal_year: int | None = None,
) -> float:
    """Return enriched churn probability for a passive (SVT-roll) renewal.

    estimate_passive_churn_probability() deliberately gives passive renewers low
    rate-sensitivity (SVT inertia — Ofgem/CMA evidence) but its own docstring says
    their real churn driver is life events, not price. Life events surface to the
    company as payment stress and satisfaction decline (Phase MW/NB) — the same
    observable signal enriched_churn_estimate() already applies to active/I&C
    renewals. Prior to this fix, passive renewals (65% of resi renewals in most
    years, and 100% of resi renewals in crisis years) never received this signal
    at all, so a passive customer sliding into arrears before departing showed no
    estimate movement (Phase QK: root cause of recall=0%/precision=0% in the
    live company-vs-SIM churn classifier — see churn_accuracy_report.py).

    result = max(passive_rate_estimate, payment_estimate) x derived_market_pressure_multiplier,
    same combination rule as enriched_churn_estimate(), capped at MAX_CHURN_PROBABILITY.
    """
    rate_est = estimate_passive_churn_probability(
        old_rate_gbp_per_mwh, new_rate_gbp_per_mwh, tenure_years,
    )
    payment_est = combined_churn_probability(bill_shock_count, behaviour_score, satisfaction_score)
    result = _apply_market_conditions(max(rate_est, payment_est),
                                      derived_market_pressure_multiplier(renewal_year))
    return max(0.0, min(result, MAX_CHURN_PROBABILITY))

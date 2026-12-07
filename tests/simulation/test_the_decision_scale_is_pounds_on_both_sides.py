"""PB5: a GB household's switching decision keys on annual POUNDS, not on a percentage, and the
world's renewal decision and the company's renewal belief must both say so.

Evidence and the per-leg read: docs/market_research/pounds_or_percent_the_scale_a_gb_switching_
decision_keys_on_2026-12-02.md. Ofgem/BMG 2024: "consumers value savings in absolute terms rather
than in proportion to their bill... £150 and not a 3% saving".

The property is the INVARIANCE: equal annual pounds, equal response, whatever the split between
percentage and size. A percent-keyed leg reds the invariance; a leg that dropped the scale reds the
monotonicity (the invariance alone would pass a leg that ignores the differential entirely, so the
monotonicity also asserts the differential is reached). Size must not add a level term at parity --
that is the refuted bill-level knee wearing a new name.
"""
from __future__ import annotations

import pytest

from company.crm.churn_model import estimate_churn_probability
from simulation.market_switching_propensity import churn_position_multiplier

# (differential, annual £) triples with one pound figure: 10% of £1,700 = £170 a year.
_SAME_POUNDS = [(0.10, 1700.0), (0.05, 3400.0), (0.20, 850.0)]


def test_the_world_renewal_decision_answers_equal_pounds_equally():
    responses = [churn_position_multiplier(d, annual_bill_gbp=b) for d, b in _SAME_POUNDS]
    assert max(responses) - min(responses) < 1e-9, responses


def test_the_world_renewal_decision_rises_with_the_bill_at_a_fixed_percentage():
    small, mid, large = (churn_position_multiplier(0.10, annual_bill_gbp=b)
                         for b in (600.0, 1700.0, 3400.0))
    assert 1.0 < small < mid < large, (small, mid, large)


def _company(pct: float, kwh: float, fuel: str = "electricity", rate: float = 250.0) -> float:
    return estimate_churn_probability(rate, rate * (1.0 + pct), 3, kwh, fuel=fuel,
                                      segment="resi", arrears_state="no_debt")


@pytest.mark.parametrize("fuel,reference_kwh", [("electricity", 2500.0), ("gas", 9500.0)])
def test_the_company_renewal_belief_answers_equal_pounds_equally(fuel, reference_kwh):
    # Pounds at a fixed unit rate: % x kWh held constant, inside the 4x size cap.
    triples = [(0.10, reference_kwh), (0.05, 2 * reference_kwh), (0.20, reference_kwh / 2)]
    responses = [_company(p, k, fuel=fuel) for p, k in triples]
    assert max(responses) - min(responses) < 1e-9, responses


def test_the_company_renewal_belief_rises_with_size_at_a_fixed_percentage_and_not_at_parity():
    dearer = [_company(0.10, k) for k in (1250.0, 2500.0, 5000.0)]
    assert dearer[0] < dearer[1] < dearer[2], dearer
    parity = [_company(0.0, k) for k in (1250.0, 2500.0, 5000.0)]
    assert max(parity) - min(parity) < 1e-12, parity
    assert dearer[0] > parity[0], "the differential must reach the belief at all"


# --- B8's learned correction, the company leg that sits on top of the rate term ------------------
#
# The rate term is pound-keyed, but B8 adds `delta x exposure` to the final belief, and a
# percent-keyed exposure breaks the invariance above for any non-zero delta. The ledger below
# teaches a delta from renewals booked through the churn desk's own exposure, so learning and
# applying are both under test: switch either one back to percent and the equal-pounds triple
# answers unequally (the `_IN_PERCENT_` arm proves it can).

def _learned_ledger():
    from company.crm.competitive_pressure import CompetitivePressureLedger
    from company.pricing.discovered_price_sensitivity import correction_exposure
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    # Departures rising with the move at three sizes: a steeper response than the belief holds.
    rows = [(0.30, 2500.0, True), (0.25, 5000.0, True), (0.35, 1250.0, True),
            (-0.10, 2500.0, False), (-0.05, 5000.0, False), (0.0, 1250.0, False)] * 4
    for i, (move, kwh, left) in enumerate(rows):
        x = correction_exposure(move, kwh, "electricity", "resi")
        ledger.observe_price_response(2019, "direct_debit", "electricity", f"B{i}", x, 0.2)
        if left:
            ledger.observe_competitive_loss(2019, payment_method="direct_debit", account_id=f"B{i}")
    return ledger


def _learned_company(pct: float, kwh: float, policy) -> float:
    from company.crm.competitive_pressure import pressure_ledger_scope
    from company.crm.enriched_churn_estimate import enriched_churn_estimate
    from company.policy.decision_policy import policy_scope
    default = 260.0
    with policy_scope(policy), pressure_ledger_scope(_learned_ledger()):
        return enriched_churn_estimate(
            250.0, default * (1.0 + pct), 3.0, kwh, renewal_year=2020,
            payment_method="direct_debit", arrears_state="no_debt",
            published_default_rate_gbp_per_mwh=default)


def _learned_spread(policy) -> tuple[float, list[float]]:
    from company.crm.competitive_pressure import pressure_ledger_scope
    from company.policy.decision_policy import policy_scope
    from company.pricing.discovered_price_sensitivity import learned_correction
    with policy_scope(policy), pressure_ledger_scope(_learned_ledger()):
        delta = learned_correction("direct_debit", "electricity", 2020)
    responses = [_learned_company(p, k, policy) for p, k in
                 ((0.10, 2500.0), (0.05, 5000.0), (0.20, 1250.0))]
    return delta, responses


def test_the_learned_correction_answers_equal_pounds_equally():
    from company.policy.decision_policy import VALUE_ARM_LEARNED_POLICY
    delta, responses = _learned_spread(VALUE_ARM_LEARNED_POLICY)
    assert abs(delta) > 0.01, f"the ledger must teach a correction for this to test it: {delta}"
    assert max(responses) - min(responses) < 1e-9, responses


def test_a_percent_keyed_learned_correction_reds_the_invariance():
    """The control can fail: the graded pair's percent-keyed arm, same ledger, same triple."""
    from company.policy.decision_policy import VALUE_ARM_LEARNED_IN_PERCENT_POLICY
    delta, responses = _learned_spread(VALUE_ARM_LEARNED_IN_PERCENT_POLICY)
    assert abs(delta) > 0.01, delta
    assert max(responses) - min(responses) > 1e-3, responses


def test_the_pound_keyed_correction_adds_no_level_term_at_parity():
    from company.policy.decision_policy import VALUE_ARM_LEARNED_POLICY
    parity = [_learned_company(0.0, k, VALUE_ARM_LEARNED_POLICY)
              for k in (1250.0, 2500.0, 5000.0)]
    assert max(parity) - min(parity) < 1e-12, parity


def _desk_booked_exposure(pct: float, kwh: float, policy) -> float:
    """What the churn desk itself books as this renewal's exposure: the LEARNING site."""
    import datetime as dt

    from company.crm.churn_desk import RenewalObservation, estimate_renewal_churn
    from company.crm.competitive_pressure import CompetitivePressureLedger, pressure_ledger_scope
    from company.policy.decision_policy import policy_scope
    from company.pricing.discovered_price_sensitivity import own_move_against_default
    from company.pricing.renewal_rate_chain import cap_ceiling_ex_vat
    default = cap_ceiling_ex_vat("electricity", dt.date(2021, 6, 1), multi_register=False)
    rate = default * (1.0 + pct)
    assert abs(own_move_against_default(rate, "electricity", "2021-06-01") - pct) < 1e-9
    ledger = CompetitivePressureLedger()
    with policy_scope(policy), pressure_ledger_scope(ledger):
        estimate_renewal_churn(RenewalObservation(
            old_rate_gbp_per_mwh=default, new_rate_gbp_per_mwh=rate, tenure_years=3.0,
            annual_consumption_kwh=kwh, renewal_year=2021, payment_method="direct_debit",
            account_id="D1", term_start="2021-06-01", fuel="electricity"))
    (sums,) = ledger.slope_sums.values()
    return sums["sx"]


def test_the_desk_books_equal_pounds_as_equal_exposure():
    """The learning half: invariance at the apply site holds for ANY delta, so it cannot see a
    slope learned per percent and applied per pound. This leg can."""
    from company.policy.decision_policy import (
        VALUE_ARM_LEARNED_IN_PERCENT_POLICY,
        VALUE_ARM_LEARNED_POLICY,
    )
    triple = ((0.10, 2500.0), (0.05, 5000.0), (0.20, 1250.0))
    pounds = [_desk_booked_exposure(p, k, VALUE_ARM_LEARNED_POLICY) for p, k in triple]
    assert max(pounds) - min(pounds) < 1e-9, pounds
    # The reference run books what every learned arm later applies, so it must book in pounds too.
    from company.policy.decision_policy import CURRENT_POLICY
    booked = [_desk_booked_exposure(p, k, CURRENT_POLICY) for p, k in triple]
    assert max(booked) - min(booked) < 1e-9, booked
    percent = [_desk_booked_exposure(p, k, VALUE_ARM_LEARNED_IN_PERCENT_POLICY) for p, k in triple]
    assert max(percent) - min(percent) > 0.05, f"the percent-keyed desk must red this: {percent}"


# --- The world's WIN leg: a prospect taking our quote (PB5, 2026-12-02) -------------------------
#
# Behind `live_population.WIN_A_PROSPECT_IN_ITS_OWN_POUNDS` (taken, S8). Three links, each its own leg:
# the funnel feels the differential against the bill it is handed, the campaign hands it the bill
# the offer carries, and the offer carries the prospect's own bill when the switch is taken.
# Breaking any one of them leaves the run percent-keyed, and one of these reds.

def _win(pct: float, bill: float | None) -> float:
    from simulation.acquisition_funnel import _quote_to_application_rate
    return _quote_to_application_rate("resi", pct, None, bill)


def test_the_world_win_decision_answers_equal_pounds_equally():
    responses = [_win(d, b) for d, b in _SAME_POUNDS]
    assert max(responses) < 1.0, f"the clamp would make the invariance vacuous: {responses}"
    assert max(responses) - min(responses) < 1e-9, responses
    dearer = [_win(-d, b) for d, b in _SAME_POUNDS]
    assert max(dearer) - min(dearer) < 1e-9, dearer


def test_a_percent_keyed_win_leg_reds_the_invariance():
    """The control can fail: the market-average scale, the leg as it stood before PB5."""
    responses = [_win(d, None) for d, _ in _SAME_POUNDS]
    assert max(responses) - min(responses) > 0.05, responses


def test_the_win_decision_rises_with_the_bill_and_adds_no_level_term_at_parity():
    cheaper = [_win(-0.05, b) for b in (600.0, 1700.0, 3400.0)]
    assert cheaper[0] < cheaper[1] < cheaper[2], cheaper
    parity = [_win(0.0, b) for b in (600.0, 1700.0, 3400.0)]
    assert max(parity) - min(parity) < 1e-12, parity


def test_a_non_domestic_prospect_keeps_the_market_scale():
    from simulation.acquisition_funnel import _quote_to_application_rate
    assert (_quote_to_application_rate("SME", -0.05, None, 500_000.0)
            == _quote_to_application_rate("SME", -0.05))


class _Spy:
    def __init__(self):
        self.kw = []

    def __call__(self, segment, seed, term_start, credit_bureau, total_amount_gbp, **kw):
        self.kw.append(kw)

        class _R:
            won = False
            total_cost_gbp = total_amount_gbp
            stage_reached = "application"
        return _R()


def _campaign_kwargs(offer):
    import datetime as dt

    import simulation.net_new_acquisition as nna
    spy = _Spy()
    nna.plan_growth_campaign(
        years=[2018], base_seed=42, opening_net_assets_gbp=2_000_000.0,
        accounts_held_at_start=14, horizon_end=dt.date(2026, 1, 1), credit_bureau=None,
        cost_per_quote_gbp={"resi": 20.0, "SME": 50.0}, run_funnel=spy,
        quote_budget_fn=lambda net_assets_gbp, accounts_held, quotes_issued_to_date=0,
        wins_to_date=0, as_of=None: {
            "quotes": 8, "binding": "capital", "headroom_gbp": net_assets_gbp},
        customer_year_budget=100_000.0, first_term_offer_fn=offer,
    )
    assert spy.kw, "the campaign must reach the funnel for this to test anything"
    return spy.kw


def test_the_campaign_hands_the_funnel_the_bill_the_offer_carries_and_nothing_when_it_carries_none():
    with_bill = _campaign_kwargs(lambda p, d: {
        "quoted": True, "price_differential_pct": -0.05, "annual_bill_gbp": float(p.eac_kwh)})
    assert all(kw.get("annual_bill_gbp") is not None for kw in with_bill), with_bill
    without = _campaign_kwargs(lambda p, d: {"quoted": True, "price_differential_pct": -0.05})
    assert all("annual_bill_gbp" not in kw for kw in without), without


def _offer_prospect(eac_kwh: float):
    from types import SimpleNamespace
    return SimpleNamespace(segment="resi", commodity="electricity", tariff_type=None,
                           eac_kwh=eac_kwh, customer_id=f"PB5-{int(eac_kwh)}",
                           consumption_band=None, premise=None)


def _offer(eac_kwh: float):
    import datetime as dt

    from simulation.live_population import first_term_offer_fn
    history = [((dt.date(2015, 11, 1) + dt.timedelta(days=i)).isoformat(), 48, 40.0)
               for i in range(3500)]
    return first_term_offer_fn(elec_daily=history, gas_daily=None)(
        _offer_prospect(eac_kwh), dt.date(2018, 6, 1))


def test_the_switch_puts_the_prospects_own_pounds_on_the_offer(monkeypatch):
    import simulation.live_population as lp
    # Both arms set explicitly: the property is what the switch does, not where it stands today.
    monkeypatch.setattr(lp, "WIN_A_PROSPECT_IN_ITS_OWN_POUNDS", False)
    off = _offer(2900.0)
    assert off["quoted"] and "annual_bill_gbp" not in off, off
    monkeypatch.setattr(lp, "WIN_A_PROSPECT_IN_ITS_OWN_POUNDS", True)
    bills = [_offer(k)["annual_bill_gbp"] for k in (1500.0, 2900.0, 6000.0)]
    assert all(b is not None for b in bills), bills
    assert bills[0] < bills[1] < bills[2], bills

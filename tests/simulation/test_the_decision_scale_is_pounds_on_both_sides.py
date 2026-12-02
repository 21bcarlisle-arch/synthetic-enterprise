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
# answers unequally (`_PERCENT_KEYED` proves it can).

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
    from company.policy.decision_policy import VALUE_ARM_LEARNED_IN_POUNDS_POLICY
    delta, responses = _learned_spread(VALUE_ARM_LEARNED_IN_POUNDS_POLICY)
    assert abs(delta) > 0.01, f"the ledger must teach a correction for this to test it: {delta}"
    assert max(responses) - min(responses) < 1e-9, responses


def test_a_percent_keyed_learned_correction_reds_the_invariance():
    """The control can fail: the standing percent-keyed arm, same ledger, same triple."""
    from company.policy.decision_policy import VALUE_ARM_LEARNED_POLICY
    delta, responses = _learned_spread(VALUE_ARM_LEARNED_POLICY)
    assert abs(delta) > 0.01, delta
    assert max(responses) - min(responses) > 1e-3, responses


def test_the_pound_keyed_correction_adds_no_level_term_at_parity():
    from company.policy.decision_policy import VALUE_ARM_LEARNED_IN_POUNDS_POLICY
    parity = [_learned_company(0.0, k, VALUE_ARM_LEARNED_IN_POUNDS_POLICY)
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
        VALUE_ARM_LEARNED_IN_POUNDS_POLICY,
        VALUE_ARM_LEARNED_POLICY,
    )
    triple = ((0.10, 2500.0), (0.05, 5000.0), (0.20, 1250.0))
    pounds = [_desk_booked_exposure(p, k, VALUE_ARM_LEARNED_IN_POUNDS_POLICY) for p, k in triple]
    assert max(pounds) - min(pounds) < 1e-9, pounds
    percent = [_desk_booked_exposure(p, k, VALUE_ARM_LEARNED_POLICY) for p, k in triple]
    assert max(percent) - min(percent) > 0.05, f"the percent-keyed desk must red this: {percent}"

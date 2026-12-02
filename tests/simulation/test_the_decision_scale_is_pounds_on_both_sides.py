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

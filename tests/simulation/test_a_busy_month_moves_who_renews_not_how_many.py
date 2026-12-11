"""Step 2 Run A: the busy month moves WHO renews actively at a term end, never HOW MANY.

THE DEFECTS THIS CATCHES. (a) A δ that does not hold the mean, so the coupling silently moves the
population's 35% anchor (design §9 row 1); (b) a busy branch that is never taken or does nothing, so
the coupling is a no-op that passes every "mean held" test; (c) the default-off flag leaking, so a
run that never asked for the coupling changes. Prereg:
docs/staging/records/SEAT_PREREG_HOUSEHOLD_UTILITY_STEP_2_THE_BUSY_MONTH_MOVES_WHO_RENEWS_ACTIVELY_2026-12-11.md
"""

from __future__ import annotations

import pytest

from simulation import household_segments
from simulation.household import household_of
from simulation.household_need_weights import (
    TIME_PRESSURE_LOGIT_SHIFT,
    TIME_PRESSURE_MONTHLY_SHARE,
    time_pressured,
)
from simulation.renewal_engagement import busy_month_probability

SHARE, SHIFT = TIME_PRESSURE_MONTHLY_SHARE, TIME_PRESSURE_LOGIT_SHIFT


@pytest.mark.parametrize("p0", [0.02, 0.1, 0.2, 0.35, 0.5, 0.7, 0.9, 0.98])
def test_the_expected_rate_is_the_held_probability_and_the_busy_month_is_lower(p0):
    busy = busy_month_probability(p0, True, SHARE, SHIFT)
    calm = busy_month_probability(p0, False, SHARE, SHIFT)
    assert (1 - SHARE) * calm + SHARE * busy == pytest.approx(p0, abs=1e-9)
    assert busy < p0 < calm


def test_at_the_worlds_mean_p0_the_busy_ratio_is_the_prereg_band():
    # P2's band (0.35-0.50) at p0 = 0.35; printed before the test was written: 0.420.
    ratio = busy_month_probability(0.35, True, SHARE, SHIFT) / busy_month_probability(0.35, False, SHARE, SHIFT)
    assert 0.35 <= ratio <= 0.50


def test_a_household_that_never_or_always_shops_is_not_moved():
    for p0 in (0.0, 1.0):
        assert busy_month_probability(p0, True, SHARE, SHIFT) == p0


_IDS = [f"SYN-2019-{i:03d}" for i in range(400)]


def test_the_flag_is_off_and_a_term_start_then_changes_nothing():
    assert household_segments.BUSY_MONTH_IN_RENEWAL_BARRIER is False
    for cid in _IDS[:50]:
        assert household_segments.active_renewal_probability_for_customer(cid, term_start_str="2019-03-01") == \
            household_segments.active_renewal_probability_for_customer(cid)


def test_with_the_flag_on_both_branches_are_taken_and_each_moves_the_probability(monkeypatch):
    monkeypatch.setattr(household_segments, "BUSY_MONTH_IN_RENEWAL_BARRIER", True)
    moved = {True: 0, False: 0}
    for cid in _IDS:
        held = household_segments.active_renewal_probability_for_customer(cid)
        coupled = household_segments.active_renewal_probability_for_customer(cid, term_start_str="2019-03-01")
        if not 0.0 < held < 1.0:
            continue
        busy = time_pressured(household_of(cid), 2019, 3)
        assert (coupled < held) if busy else (coupled > held)
        moved[busy] += 1
    assert moved[True] and moved[False], moved
    # The resi decision path reaches the same answer (PB6: one event, one probability).
    cid = _IDS[0]
    assert household_segments.active_renewal_probability_at_a_decision(cid, "resi", "2019-03-01") == \
        household_segments.active_renewal_probability_for_customer(cid, term_start_str="2019-03-01")

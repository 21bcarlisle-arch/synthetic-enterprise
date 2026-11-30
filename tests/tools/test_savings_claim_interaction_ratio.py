"""The rho instrument can reach every grade, recovers the paper's gain fault, and grades today's
household_value_share fork as the world's silence rather than a pass.

Defect each test names:
  * a grade partition that cannot reach OVERCLAIMING (a guard that passes everything);
  * an identical fork graded HOLDS (rho = 0 read as validity).
"""
from __future__ import annotations

import random

from tools.savings_claim_interaction_ratio import (
    CANNOT_TELL,
    HOLDS,
    OVERCLAIMING,
    WORLD_CANNOT_DEFEAT,
    Fork,
    _gain_fault_forks,
    grade_claim_type,
    household_value_share_forks,
    world_demand_reads_the_households_own_tariff,
)


def _hvs(coupled: bool, r: float = 1.3, e: float = -0.099, cv: float = 0.03):
    rng = random.Random(3)
    p_d = 0.27
    vols, fork = {}, {}
    for h in range(120):
        base = rng.uniform(1800, 4200)
        vols[h] = [base * (1 + cv * rng.gauss(0, 1)) for _ in range(8)]
        fork[h] = [v * (1 + e * (r - 1)) if coupled else v for v in vols[h]]
    return grade_claim_type("hvs", household_value_share_forks(
        vols, paid_rate_gbp_per_kwh=p_d / r, default_rate_gbp_per_kwh=p_d, fork_volume_kwh=fork))


def test_every_grade_is_reachable():
    grades = {
        _hvs(coupled=False).grade,
        _hvs(coupled=True).grade,
        _hvs(coupled=True, r=1.1, cv=0.1).grade,
        grade_claim_type("one_draw", [Fork("h", 0, 1.0, 2.0, 2.0)]).grade,
    }
    assert grades == {WORLD_CANNOT_DEFEAT, OVERCLAIMING, HOLDS, CANNOT_TELL}


def test_the_gain_fault_reads_its_analytic_rho_on_both_sides_of_one():
    for lam, analytic, grade in ((0.5, 0.8, HOLDS), (1.0, 2.0, OVERCLAIMING)):
        g = grade_claim_type("gf", _gain_fault_forks(lam, 200, 20, 7))
        assert abs(g.rho_claim - analytic) / analytic < 0.1, (lam, g.rho_claim)
        assert g.grade == grade


def test_an_identical_fork_is_never_a_pass():
    g = grade_claim_type("gf0", _gain_fault_forks(0.0, 50, 5, 1))
    assert g.grade == WORLD_CANNOT_DEFEAT, g.reason


def test_per_household_effect_error_sits_beside_the_total():
    g = _hvs(coupled=True)
    assert g.per_household_effect_rmse and g.worst_household_effect_rmse > 0
    assert g.total_effect_claimed != g.total_effect_true


def test_household_value_share_today_is_the_worlds_silence_keyed_to_the_coupling():
    # Keyed to the property: the grade follows whether the world reads the household's own tariff.
    # The day W1_12 couples them, this asks for a real fork instead of inheriting the silence.
    assert world_demand_reads_the_households_own_tariff() is False, (
        "the world's demand now reads the household's own tariff: household_value_share's fork can "
        "differ from its claim, so build the real fork and grade it")


# W7 (the company never reads rho or the fork) has no test here on purpose: the instrument imports
# `simulation`, so any company/ or saas/ import of it is a company -> tools -> simulation path that
# `tools.epistemic_wall.indirect_crossings` already refuses (tests/architecture/test_epistemic_wall_indirect_ratchet.py).


def test_a_paired_grade_shows_households_cancelling_inside_a_calm_total():
    # Defect named (steer 1.4): a paired grade that prints only the book total reads two households
    # swinging +/-100 against each other as a total that never moves. Every leg of the result is
    # asserted at once: the cancelling pair, the small mover, and the one absent from a seed.
    from tools.savings_claim_interaction_ratio import redraw_effect_error
    cols = [{"A": 100.0, "B": -100.0, "C": 5.0, "S": 1.0},
            {"A": -100.0, "B": 100.0, "C": -5.0, "S": 1.0},
            {"A": 100.0, "B": -100.0, "C": 5.0}]
    e = redraw_effect_error(cols)
    assert e["available"] and e["households"] == 4 and e["total_by_seed"] == [6.0, -4.0, 5.0]
    assert e["worst_household"] == "A" and e["per_household_effect_stdev"]["B"] == e["worst_household_effect_stdev"]
    assert e["per_household_effect_stdev"]["S"] > 0          # absent in seed 3 counts as zero effect
    assert e["total_to_independent"] < 0.1                   # the total hides the households
    assert 0.4 < e["worst_household_share_of_summed_variance"] < 0.5


def test_a_placebo_has_no_worst_household_and_one_seed_has_no_error_bar():
    from tools.savings_claim_interaction_ratio import redraw_effect_error
    placebo = redraw_effect_error([{"A": 0.0, "B": 0.0}, {"A": 0.0, "B": 0.0}])
    assert placebo["available"] and placebo["worst_household"] is None
    assert placebo["worst_household_share_of_summed_variance"] is None
    one = redraw_effect_error([{"A": 3.0}])
    assert one["available"] is False and "one seed" in one["why_not"]
    assert one["by_seed"][0]["largest_household"] == "A" and one["by_seed"][0]["largest_effect"] == 3.0

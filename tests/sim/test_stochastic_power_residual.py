"""The power residual: a re-draw after day t leaves day t and before untouched and CAN move the path after t;
the crisis window is refused; the down odds follow the fleet.

Defects this catches: a generator whose day-d shock depends on later days (the supplier's observable at t would
move when the future is re-drawn: the prereg's leak control); a generator that ignores its seed, which passes the
leak control trivially; a residual silently drawn on crisis days the fit never saw; down odds pinned to a
constant, which would hide the fleet's negative-price trend.
"""
import datetime as dt

import numpy as np
import pytest

import sim.stochastic_power_residual as pr

D0 = dt.date(2024, 1, 1)
DATES = [D0 + dt.timedelta(days=i) for i in range(120)]
RD = np.full(120, pr.POST.rd_mean)
REN = np.full(120, pr.POST.ren_mean)
T = DATES[59]


def test_a_redraw_after_t_leaves_t_untouched_and_can_move_the_path_after_it():
    a = pr.generate_residual(DATES, RD, REN, "s", paths=50)
    b = pr.generate_residual(DATES, RD, REN, "s", paths=50, redraw_after=T, redraw_seed="other")
    assert np.array_equal(a.eps[:, :60], b.eps[:, :60])
    assert np.array_equal(a.regime[:, :60], b.regime[:, :60])
    assert not np.allclose(a.eps[:, 60:], b.eps[:, 60:])   # can-it-be-taken: the re-draw is not a no-op


def test_each_day_draws_its_own_shock():
    # A key without the date gives every day one shock; the leak control above cannot see that.
    a = pr.generate_residual(DATES, RD, REN, "s", paths=1)
    assert len(np.unique(np.round(a.eps[0], 9))) > 100


def test_path_zero_does_not_depend_on_how_many_paths_were_drawn():
    assert np.array_equal(pr.generate_residual(DATES, RD, REN, "s", paths=1).eps[0],
                          pr.generate_residual(DATES, RD, REN, "s", paths=30).eps[0])


def test_the_crisis_window_is_refused_and_both_sides_of_it_draw():
    with pytest.raises(pr.PowerResidualRefusal, match="crisis"):
        pr.params_for(dt.date(2022, 3, 1))
    assert pr.params_for(dt.date(2021, 6, 30)) is pr.PRE
    assert pr.params_for(dt.date(2023, 7, 1)) is pr.POST
    assert pr.params_for(dt.date(2031, 1, 1)) is pr.POST


def test_more_renewables_raise_the_down_odds_in_both_windows():
    for p in (pr.PRE, pr.POST):
        _, _, lo = pr.regime_odds(p, [p.rd_mean], [p.ren_mean - p.ren_sd])
        _, _, hi = pr.regime_odds(p, [p.rd_mean], [p.ren_mean + p.ren_sd])
        assert hi[0] > lo[0]


def test_every_regime_is_reachable():
    path = pr.generate_residual(DATES, RD, REN + 2 * pr.POST.ren_sd, "s", paths=200)
    assert set(np.unique(path.regime)) == {0, 1, 2}


def test_the_price_is_the_chain_times_exp_eps():
    path = pr.generate_residual(DATES[:3], RD[:3], REN[:3], "s")
    assert np.allclose(pr.apply_residual([50.0, 60.0, 70.0], path), np.array([50.0, 60.0, 70.0]) * np.exp(path.eps[0]))

"""Two-factor gas: the supplier's view at t is untouched by anything drawn after t, a re-draw after t does move the
world, the weather term pushes cold days dear, reversion pulls toward its anchor only when switched on, and the
record statistics reproduce the K8 page's E.6 script.

Defects this catches: a forward priced from a future state (the prereg's leak control); a generator that ignores
its shocks, which passes the leak control trivially (the can-it-be-taken control, asserted first); a weather term
with the wrong sign; a sweep label that silently runs no reversion; a statistic that drifts from the measured
definition, so the grade would compare two different quantities.
"""
import datetime as dt

import numpy as np
import pytest

import sim.stochastic_gas as g

# Fixed parameters for mechanism tests only (not the fit): the order of the 11 Dec joint fit, rounded.
PARAMS = {"b1": 0.12, "c1": 0.03, "phi": 0.92, "sigma_chi": 0.054, "gamma": -0.002, "sigma_xi_annual": 0.46,
          "sigma_sap": 0.0, "pi": 0.08, "sigma_fwd": 0.0}
FIT = g.GasFit(PARAMS, 0.027, 0.113, 0.973, 0.837, 0.0, 0, 0, 3.0, g.Climatology((10.0,) + (0.0,) * 7), {})
DAYS = g._days(dt.date(2024, 1, 1), dt.date(2024, 12, 31))
T = 180


def _shocks(seed):
    r = np.random.default_rng(seed)
    k = len(DAYS)
    return g.Shocks(r.standard_normal(k), r.standard_normal(k), r.random(k), r.standard_normal(k) * 3)


def _redrawn_after(sh, t, seed):
    fresh = _shocks(seed)
    return g.Shocks(*[np.concatenate([getattr(sh, n)[:t + 1], getattr(fresh, n)[t + 1:]])
                      for n in ("e", "n", "u", "ta")])


def _view(sh, h):
    anchor = lambda d: 3.0  # noqa: E731
    p = g.generate(FIT, DAYS, sh, h, anchor, (0.0, 3.0))
    return p, [g.world_forward(FIT, p, i, DAYS[i] + dt.timedelta(days=60), anchor) for i in range(0, T + 1, 7)]


@pytest.mark.parametrize("h", [None, 2.0])
def test_a_redraw_after_t_moves_the_world_and_leaves_the_view_at_t_untouched(h):
    a, fa = _view(_shocks(1), h)
    b, fb = _view(_redrawn_after(_shocks(1), T, 2), h)
    assert not np.array_equal(a.price[T + 1:], b.price[T + 1:]), "the re-draw cannot be taken: the leak test is void"
    assert a.price[:T + 1].tobytes() == b.price[:T + 1].tobytes()
    assert fa == fb


def test_cold_raises_the_price_through_the_short_factor():
    sh = _shocks(3)
    cold = g.Shocks(sh.e, sh.n, sh.u, sh.ta - 3.0)
    assert g.generate(FIT, DAYS, cold, None, None).price.mean() > g.generate(FIT, DAYS, sh, None, None).price.mean()


def test_every_sweep_label_but_none_reverts_and_none_never_reads_the_anchor():
    assert set(g.REVERSION_SWEEP) == {"none", "5y half-life", "2y half-life"}

    def boom(d):
        raise AssertionError("no-reversion read the anchor")

    sh = _shocks(4)
    assert g.generate(FIT, DAYS, sh, g.REVERSION_SWEEP["none"], boom).kappa == 0.0
    far = g.generate(FIT, DAYS * 1, g.Shocks(sh.e * 0, sh.n * 0, sh.u, sh.ta * 0), 2.0, lambda d: 4.0, (0.0, 3.0))
    assert 3.0 < far.xi[-1] < 4.0 and far.xi[-1] > far.xi[30]


def test_desnz_central_refuses_a_record_year_and_names_why():
    with pytest.raises(g.GasRefusal, match="DESNZ"):
        g.desnz_central_log_level(dt.date(2020, 1, 1))
    assert g.desnz_central_log_level(dt.date(2030, 1, 1)) == pytest.approx(np.log(71.0 / 2.93071))


def test_the_record_statistics_reproduce_the_pages_e6_values():
    r = g.record_statistics()
    assert r["1 VR 30d"] == pytest.approx(0.40, abs=0.005)
    assert r["2 VR 365d"] == pytest.approx(0.32, abs=0.005)
    assert r["5 tail quantile ratio"] == pytest.approx(6.77, abs=0.005)
    assert r["7 fast half-life d"] == pytest.approx(2.7, abs=0.05)
    assert r["9 ACF |r| lag 5"] == pytest.approx(0.15, abs=0.01)
    assert r["14 forward error sd"] == pytest.approx(0.24, abs=0.005) and r["14 n weeks"] == 80

"""Two-factor gas: the supplier's view at t is untouched by anything drawn after t, a re-draw after t does move the
world, the weather term pushes cold days dear, reversion pulls toward its anchor only when switched on, and the
record statistics reproduce the K8 page's E.6 script.

Defects this catches: a forward priced from a future state (the prereg's leak control); a generator that ignores
its shocks, which passes the leak control trivially (the can-it-be-taken control, asserted first); a weather term
with the wrong sign; a sweep label that silently runs no reversion; a statistic that drifts from the measured
definition, so the grade would compare two different quantities. For the fact-7 medium-factor run: a medium factor
that leaks or cannot be taken, one the forward never prices, and a three-state filter that is not the two-state
filter when the medium factor is switched off (so the run would change more than one variable).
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


MED = g.GasFit({**PARAMS, "psi": 0.97, "sigma_mu": 0.02}, 0.027, 0.113, 0.973, 0.837, 0.0, 0, 0, 3.0,
               g.Climatology((10.0,) + (0.0,) * 7), {})


def _shocks3(seed):
    sh = _shocks(seed)
    return g.Shocks(sh.e, sh.n, sh.u, sh.ta, np.random.default_rng(seed + 100).standard_normal(len(DAYS)))


def _view3(sh):
    p = g.generate(MED, DAYS, sh, None, None, (0.0, 0.1, 3.0))
    return p, [g.world_forward(MED, p, i, DAYS[i] + dt.timedelta(days=60), None) for i in range(0, T + 1, 7)]


def test_the_medium_factor_moves_the_world_after_t_only_and_the_forward_prices_it():
    sh = _shocks3(5)
    late = np.concatenate([sh.z[:T + 1], _shocks3(6).z[T + 1:]])
    a, fa = _view3(sh)
    b, fb = _view3(g.Shocks(sh.e, sh.n, sh.u, sh.ta, late))
    assert not np.array_equal(a.price[T + 1:], b.price[T + 1:]), "the medium factor's re-draw cannot be taken"
    assert a.price[:T + 1].tobytes() == b.price[:T + 1].tobytes() and fa == fb
    flat = g.GasPath(a.days, a.price, a.chi, a.xi, a.turbulent, a.kappa, a.anchor, a.mu * 0)
    assert g.world_forward(MED, a, T, DAYS[T] + dt.timedelta(days=60), None) != \
        g.world_forward(MED, flat, T, DAYS[T] + dt.timedelta(days=60), None), "the forward ignores mu"


def test_the_three_state_filter_is_the_two_state_filter_with_the_medium_factor_off():
    o = g._Obs(DAYS[:40], [i == 0 for i in range(40)], [3.0 + 0.01 * (i % 7) for i in range(40)], [0.5] * 40,
               {10: (3.1, 30, DAYS[40]), 30: (3.05, 20, DAYS[50])})
    p = {**PARAMS, "sigma_sap": 0.01, "sigma_fwd": 0.05}
    assert g._kalman3({**p, "psi": 0.5, "sigma_mu": 1e-12}, o) == pytest.approx(g._kalman(p, o), rel=1e-9)
    assert g._kalman3({**p, "psi": 0.5, "sigma_mu": 0.05}, o) != pytest.approx(g._kalman(p, o), rel=1e-6)


def test_the_filter_reads_the_medium_factor_out_of_the_forward():
    o = g._Obs(DAYS[:3], [True, False, False], [None, 3.0, 3.0], [0.0] * 3, {0: (3.5, 30, DAYS[40])})
    p = {**PARAMS, "sigma_sap": 0.01, "sigma_fwd": 0.05, "psi": 0.97, "sigma_mu": 0.02}
    _, store = g._kalman3(p, o, keep=True)
    prior, post = store[0][0], store[0][2]
    assert post[1] != pytest.approx(prior[1], abs=1e-9), "a forward with no SAP that day left mu where it was"

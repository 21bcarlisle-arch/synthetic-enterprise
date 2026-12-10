"""The forward-year generator's fit reads nothing after its cutoff.

Defect this catches: a fit for the 2019-2025 backtest that sees a 2019+ byte (a block pool, a gas
deviation, a level or a volatility computed over rows past the cutoff), which would let the backtest
grade a generator on history it was fitted to.
"""
import datetime as dt

import numpy as np
import pytest

import sim.forward_year_generator as g

CUT = dt.date(2018, 12, 31)


class _Sentinel:
    """A record value that raises the moment anything reads it."""

    def __getattr__(self, name):
        raise AssertionError("a byte after the fit cutoff was read")

    def __float__(self):
        raise AssertionError("a byte after the fit cutoff was read")

    def __getitem__(self, key):
        raise AssertionError("a byte after the fit cutoff was read")


def _planted(reader):
    """The real record up to the cutoff, every later row replaced by the sentinel."""
    def read():
        rows = [(d, v if d <= CUT else _Sentinel()) for d, v in reader()]
        assert any(d.year == 2019 for d, _ in rows), "no 2019 row was planted"
        return rows
    return read


def _fit_planted():
    return g.fit(CUT, weather_rows=_planted(g.read_weather_rows), sap_rows=_planted(g.read_sap_rows),
                 proxy_rows=_planted(g.read_proxy_rows))


def test_a_2018_fit_never_reaches_a_2019_sentinel():
    f = _fit_planted()
    assert f.pool_years == (2018,)
    assert max(f.weather) <= CUT and max(f.gas_deviation) <= CUT
    assert max(f.annual_gas_levels) <= 2018
    gy = g.generate_year(f, 2022, "seed")
    assert all(s <= CUT for s in gy.source_day)


def test_the_control_goes_red_without_the_cutoff_filter(monkeypatch):
    """The sentinel is reachable: with the filter removed the same fit reads it."""
    monkeypatch.setattr(g, "_on_or_before", lambda rows, cutoff: list(rows))
    with pytest.raises(AssertionError, match="after the fit cutoff"):
        _fit_planted()


def test_a_block_replays_the_same_source_days_for_weather_and_gas():
    f = g.fit(CUT)
    gy = g.generate_year(f, 2022, "seed", gas_level_gbp_mwh=30.0)
    assert len(gy.dates) == 365 and abs(gy.gas_gbp_mwh.mean() - 30.0) < 1e-9
    shape = np.array([f.gas_deviation[s] for s in gy.source_day])
    assert np.allclose(np.log(gy.gas_gbp_mwh) - np.log(gy.gas_gbp_mwh).mean(), shape - shape.mean())
    assert all(g.BLOCK_DAYS_MIN <= n <= g.BLOCK_DAYS_MAX for _, n in gy.blocks[:-1])
    i = 0
    for start, n in gy.blocks:
        target = gy.dates[i]
        assert gy.source_day[i:i + n] == [start + dt.timedelta(days=k) for k in range(n)]
        assert abs((start - target.replace(year=start.year)).days) <= g.CALENDAR_WINDOW_DAYS
        i += n
    assert i == len(gy.dates)


def test_carbon_is_drawn_against_the_gas_case():
    """DESNZ pairs high gas with low carbon: the highest gas level must carry the lowest carbon."""
    a, _, c = (v / 2.93071 for v in g.DESNZ_2025_GAS_P_PER_THERM[2030])
    assert g.carbon_gbp_per_t(2030, c) == pytest.approx(18.0 + 25.0)
    assert g.carbon_gbp_per_t(2030, a) == pytest.approx(18.0 + 66.0)


def test_a_cutoff_with_no_daily_gas_is_refused_by_name():
    with pytest.raises(g.ForwardYearRefusal, match="daily SAP starts"):
        g.fit(dt.date(2017, 12, 31))


def test_the_forward_level_stays_inside_the_desnz_band():
    for seed in ("a", "b", "c", "d"):
        pos = g.desnz_band_position(seed)
        for y in (2026, 2030, 2035):
            lv = g.desnz_band_level(y, pos)
            lo = min(np.interp(y, sorted(g.DESNZ_2025_GAS_P_PER_THERM),
                               [g.DESNZ_2025_GAS_P_PER_THERM[k][0] for k in sorted(g.DESNZ_2025_GAS_P_PER_THERM)]), 1e9)
            hi = np.interp(y, sorted(g.DESNZ_2025_GAS_P_PER_THERM),
                           [g.DESNZ_2025_GAS_P_PER_THERM[k][2] for k in sorted(g.DESNZ_2025_GAS_P_PER_THERM)])
            assert lo / 2.93071 - 1e-9 <= lv <= hi / 2.93071 + 1e-9
    with pytest.raises(g.ForwardYearRefusal):
        g.desnz_band_level(2024, g.desnz_band_position("a"))

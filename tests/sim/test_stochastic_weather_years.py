"""Whole-year weather under a hidden slope: the pool reads nothing past its cutoff, the slope is applied by date
distance, and a re-drawn seed can change the year.

Defects this catches: a 2018 pool that reads a 2019 byte (the held-out grade would be in-sample); a shift
applied with the wrong sign or not at all (the warm misses of the 10 Dec block backtest return); a generator
that ignores its seed and replays one year, which would pass the leak control trivially.
"""
import datetime as dt

import numpy as np

import sim.stochastic_weather_years as w
from sim.forward_year_backtest import long_record_rows

CUT = dt.date(2018, 12, 31)


class _Sentinel:
    def __getitem__(self, key):
        raise AssertionError("a byte after the pool cutoff was read")

    def __iter__(self):
        raise AssertionError("a byte after the pool cutoff was read")


def _planted():
    rows = [(d, v if d <= CUT else _Sentinel()) for d, v in long_record_rows()]
    assert any(d.year == 2019 for d, _ in rows), "no 2019 row was planted"
    return rows


def test_a_2018_pool_never_reads_2019():
    pool = w.build_pool(CUT, rows=_planted)
    assert max(pool.years) == 2018 and min(pool.years) == 1980


def test_temperature_moves_by_slope_times_distance_and_wind_does_not():
    pool = w.build_pool(CUT)
    flat = w.generate_weather_year(pool, 2030, 0.0, source_year=2000)
    warm = w.generate_weather_year(pool, 2030, 0.30, source_year=2000)
    diff = warm.temperature_c - flat.temperature_c
    assert np.allclose(diff, 0.30 * 30 / 10, atol=0.01)
    assert np.array_equal(warm.wind_speed_ms, flat.wind_speed_ms)


def test_the_seed_can_change_the_year_and_the_slope_stays_in_bounds():
    pool = w.build_pool(CUT)
    sources = {w.generate_weather_year(pool, 2030, 0.3, seed=f"s{i}").source_year for i in range(40)}
    slopes = [w.draw_slope(f"s{i}") for i in range(200)]
    assert len(sources) > 10
    lo, hi = w.TREND_C_PER_DECADE_BOUNDS
    assert all(lo <= s <= hi for s in slopes) and np.std(slopes) > 0.03

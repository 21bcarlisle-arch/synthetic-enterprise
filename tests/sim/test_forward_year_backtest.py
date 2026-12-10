"""The forward-year backtest grades against held-out years without having fitted on them.

Defects this catches: a weather-only pool that reads a 2019+ day (the arm would then be graded on
years it replays); a grader that calls an outside value held (a band test that can never miss passes
every row); and a Kupiec statistic that does not grow with misses.
"""
import datetime as dt

import numpy as np
import pytest

import sim.forward_year_backtest as bt
from tests.sim.test_forward_year_generator import _Sentinel

CUT = bt.CUTOFF


def _planted():
    rows = [(d, v if d <= CUT else _Sentinel()) for d, v in bt.long_record_rows()]
    assert any(d.year == 2019 for d, _ in rows), "no 2019 row was planted"
    return rows


def test_the_weather_pool_stops_at_the_cutoff_and_reaches_back_decades():
    f = bt.weather_only_fit(CUT, rows=_planted)
    assert max(f.weather) <= CUT
    assert f.pool_years[0] <= 1990 and f.pool_years[-1] == 2018
    gy = bt.generate_year(f, 2022, "seed", gas_level_gbp_mwh=1.0)
    assert all(s <= CUT for s in gy.source_day)
    assert len({s.year for s in gy.source_day}) > 3, "blocks come from one or two years only"


def test_the_weather_control_goes_red_without_the_cutoff_filter(monkeypatch):
    monkeypatch.setattr(bt, "_on_or_before", lambda rows, cutoff: list(rows))
    with pytest.raises(AssertionError, match="after the fit cutoff"):
        bt.weather_only_fit(CUT, rows=_planted)


def test_the_grader_can_miss_on_both_sides_and_hold():
    draws = np.arange(100, dtype=float)
    verdicts = {bt.grade(draws, x)["verdict"] for x in (-1.0, 50.0, 200.0)}
    assert verdicts == {"low", "held", "high"}


def test_kupiec_is_zero_at_the_nominal_rate_and_rises_with_misses():
    assert bt.kupiec_lr(1, 10) == pytest.approx(0.0, abs=1e-12)
    lrs = [bt.kupiec_lr(k, 7) for k in (1, 2, 3, 4)]
    assert lrs == sorted(lrs) and lrs[-1] > 3.84


def test_christoffersen_rejects_a_long_bunch_and_is_undefined_without_a_miss():
    assert bt.christoffersen_lr([0] * 12 + [1] * 4 + [0] * 12) > 3.84
    assert bt.christoffersen_lr([0] * 7) is None

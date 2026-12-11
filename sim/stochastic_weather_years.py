"""Stochastic world, build step 2: weather by WHOLE-YEAR resampling under a hidden warming slope.

Approved design: docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md (layer 1,
build step 2; director's yes 10 Dec 17:45). Evidence and every number below: K8 page
docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md
section D.6 (layers 1 and 2). Graded by
docs/staging/records/SEAT_PREREG_STYLISED_FACTS_THE_STOCHASTIC_WORLD_MUST_REPRODUCE_2026-12-10.md (fact 13 and the
reported weather rows); `python3 -m sim.stochastic_weather_years` prints the grade.

Why whole years: a 7-14 day block keeps cold spells but loses the persistence across months that makes a whole
year mild or cold. Detrended 1980-2018, the record's annual HDD sd is 173; short blocks give 109, whole years 168
(page D.4). So the unit is the year.

How a year is drawn:
  * one source year, uniform over the pool (1980-2025, one instrument: sim/weather_long_record, era5_seamless);
  * every day of the target year takes the same calendar day of that source year (29 Feb into a common year is
    dropped; a leap target with a common source repeats 28 Feb), and every cell would take the same source day,
    which keeps spatial synchrony and the still-cold coupling for free;
  * temperature is shifted by slope x (target date - source date). Wind and cloud are not shifted: the page
    finds no established trend in either (GAP D7).
The slope is drawn ONCE per run from Normal(0.30, 0.065) C/decade truncated to [0.15, 0.45] (page D.6 layer 2,
from the 1980-2025 fit). World truth: the slope and the source-year sequence never cross the seam. Default OFF:
no run path imports this module; the existing 7-14 day block in sim/forward_year_generator.py is unchanged and
the shipped world is unchanged (the curriculum is the director's).

Not built here (named so they are not mistaken for done): the 1,248-cell gather (page GAP D2), the half-year unit
(GAP D5, untested), the unseen-tail layer 3 (default OFF by design), and gas coupling through source days, which
cannot hold for 1980-2017 because daily SAP starts in 2018. Gas is build step 3, its own process with a weather
term, so it does not need the source day.

REUSE: sim/stochastic_weather_years.py
CLASS: CUSTOM
INDEX: searched "whole year resampling", "analogue years", "warming trend", "weather generator". Reused:
       sim.forward_year_backtest.long_record_rows (the pinned long record) and sim.forward_year_generator._national
       / _rng / _on_or_before. sim/forward_year_generator.generate_year draws 7-14 day blocks, which is the
       defect this replaces; WeatherWorld.extended_by_analogue_years replays whole years after the record end
       but takes no cutoff, no hidden slope, and is keyed to the cell store, whose instrument steps in 2017
       (page GAP D2), so it cannot use the 46-year pool.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from sim.forward_year_generator import _national, _on_or_before, _rng

# Hidden trend, C per decade, centre: docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md section D.6 layer 2 ("Slope ~ Normal(0.30, 0.065) C per decade,
# truncated to [0.15, 0.45]"), from the 1980-2025 annual-mean fit in section D.4 (+0.297, CI 0.169-0.425).
TREND_C_PER_DECADE_MEAN = 0.30
# Spread of the slope: same page and section (docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md D.6 layer 2), the fit's standard error.
TREND_C_PER_DECADE_SD = 0.065
# Truncation of the slope: same page (docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md D.6 layer 2), roughly the D.4 fit's 95% interval.
TREND_C_PER_DECADE_BOUNDS = (0.15, 0.45)
POOL_FIRST, POOL_LAST = 1980, 2025
# HDD base: 15.5 C, the GB base DESNZ Energy Trends section 7 counts degree days from (as simulation/demand_model.py);
# the page grades annual HDD on the same base (docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md section D.4).
HDD_BASE_C = 15.5


class WeatherYearRefusal(ValueError):
    """The weather layer cannot draw what was asked, and says why."""


@dataclass(frozen=True)
class WeatherPool:
    cutoff: dt.date
    days: Dict[dt.date, Tuple[float, float, float]]   # national (temp C, wind m/s, cloud %)
    years: Tuple[int, ...]                           # complete source years


def _leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def build_pool(cutoff: dt.date = dt.date(POOL_LAST, 12, 31), rows=None) -> WeatherPool:
    """The pool, from record rows on or before `cutoff` only. Injectable rows for the leak control."""
    if rows is None:
        from sim.forward_year_backtest import long_record_rows
        rows = long_record_rows
    days = {d: _national(v) for d, v in _on_or_before(rows(), cutoff)}
    years = tuple(y for y in sorted({d.year for d in days})
                  if sum(1 for d in days if d.year == y) == (366 if _leap(y) else 365))
    if not years:
        raise WeatherYearRefusal(f"no complete weather year on or before {cutoff}")
    return WeatherPool(cutoff, days, years)


def draw_slope(seed: str) -> float:
    """C per decade, once per run. Truncation by redraw, so the shape inside the bounds stays Normal."""
    rng = _rng(seed, "warming-slope")
    lo, hi = TREND_C_PER_DECADE_BOUNDS
    for _ in range(1000):
        s = float(rng.normal(TREND_C_PER_DECADE_MEAN, TREND_C_PER_DECADE_SD))
        if lo <= s <= hi:
            return s
    raise WeatherYearRefusal("no slope inside the bounds in 1000 draws")


def _source_day(target: dt.date, source_year: int) -> dt.date:
    if target.month == 2 and target.day == 29 and not _leap(source_year):
        return dt.date(source_year, 2, 28)
    return target.replace(year=source_year)


@dataclass
class WeatherYear:
    year: int
    source_year: int
    dates: List[dt.date]
    source_day: List[dt.date]
    temperature_c: np.ndarray
    wind_speed_ms: np.ndarray
    cloud_pct: np.ndarray


def generate_weather_year(pool: WeatherPool, year: int, slope_c_per_decade: float,
                          source_year: Optional[int] = None, seed: str = "") -> WeatherYear:
    if source_year is None:
        source_year = int(pool.years[int(_rng(seed, "weather-source-year", year).integers(len(pool.years)))])
    if source_year not in pool.years:
        raise WeatherYearRefusal(f"source year {source_year} is not a complete pool year {pool.years}")
    n = 366 if _leap(year) else 365
    dates = [dt.date(year, 1, 1) + dt.timedelta(days=i) for i in range(n)]
    src = [_source_day(d, source_year) for d in dates]
    w = np.array([pool.days[s] for s in src])
    shift = np.array([slope_c_per_decade * (d - s).days / 3652.5 for d, s in zip(dates, src)])
    return WeatherYear(year, source_year, dates, src, w[:, 0] + shift, w[:, 1], w[:, 2])


def generate_path(pool: WeatherPool, years: Sequence[int], seed: str,
                  slope_c_per_decade: Optional[float] = None) -> List[WeatherYear]:
    """A run's weather: one hidden slope, then an independent source year per target year."""
    s = draw_slope(seed) if slope_c_per_decade is None else slope_c_per_decade
    return [generate_weather_year(pool, y, s, seed=seed) for y in years]


# --------------------------------------------------------------------------- the statistics the prereg grades
# Each is computed the same way on the record and on every generated path (prereg, "The test").

def _arrays(days: Dict[dt.date, Tuple[float, float, float]]):
    ds = sorted(days)
    a = np.array([days[d] for d in ds])
    return ds, a[:, 0], a[:, 1]


def _deseason(ds, x, trend: bool):
    t = np.array([(d - dt.date(1980, 1, 1)).days for d in ds], dtype=float)
    w = 2 * math.pi * t / 365.25
    cols = [np.ones_like(t)] + [f(k * w) for k in (1, 2, 3) for f in (np.sin, np.cos)]
    if trend:
        cols.append(t / 3652.5)
    X = np.column_stack(cols)
    beta, *_ = np.linalg.lstsq(X, x, rcond=None)
    return x - X @ beta


def _acf(x, lag):
    x = x - x.mean()
    return float(np.dot(x[:-lag], x[lag:]) / np.dot(x, x))


def statistics(days: Dict[dt.date, Tuple[float, float, float]]) -> Dict[str, float]:
    ds, t, w = _arrays(days)
    ys = sorted({d.year for d in ds})
    annual_t = np.array([np.mean([t[i] for i, d in enumerate(ds) if d.year == y]) for y in ys])
    slope = float(np.polyfit(np.array(ys, float), annual_t, 1)[0] * 10)
    ta = _deseason(ds, t, trend=True)
    wa = _deseason(ds, np.log(np.maximum(w, 0.1)), trend=False)
    hdd = np.array([np.clip(HDD_BASE_C - t[[i for i, d in enumerate(ds) if d.year == y]], 0, None).sum()
                    for y in ys])
    hdd_detr = hdd - np.polyval(np.polyfit(np.array(ys, float), hdd, 1), np.array(ys, float))
    month = np.array([d.month for d in ds])
    djf, jja = np.isin(month, (12, 1, 2)), np.isin(month, (6, 7, 8))
    return {
        "13a temp anomaly ACF lag 1": _acf(ta, 1),
        "13b annual-mean trend C/decade": slope,
        "HDD sd, detrended": float(np.std(hdd_detr, ddof=1)),
        "wind anomaly ACF lag 1": _acf(wa, 1),
        "wind anomaly ACF lag 7": _acf(wa, 7),
        "temp-wind corr DJF": float(np.corrcoef(ta[djf], wa[djf])[0, 1]),
        "temp-wind corr JJA": float(np.corrcoef(ta[jja], wa[jja])[0, 1]),
    }


GATED = ("13a temp anomaly ACF lag 1", "13b annual-mean trend C/decade")


def grade(m: int = 1000, span: Tuple[int, int] = (POOL_FIRST, POOL_LAST), seed: str = "prereg-2026-12-10"):
    pool = build_pool()
    record = statistics({d: v for d, v in pool.days.items() if span[0] <= d.year <= span[1]})
    years = list(range(span[0], span[1] + 1))
    draws: Dict[str, List[float]] = {k: [] for k in record}
    for i in range(m):
        path = generate_path(pool, years, f"{seed}:{i}")
        days = {d: (float(a), float(b), float(c)) for wy in path
                for d, a, b, c in zip(wy.dates, wy.temperature_c, wy.wind_speed_ms, wy.cloud_pct)}
        for k, v in statistics(days).items():
            draws[k].append(v)
    out = {}
    for k, v in draws.items():
        arr = np.array(v)
        q = np.percentile(arr, [0.5, 2.5, 50, 97.5, 99.5])
        out[k] = {"record": record[k], "q": q.tolist(),
                  "inside_95": bool(q[1] <= record[k] <= q[3]), "inside_99": bool(q[0] <= record[k] <= q[4]),
                  "pct_rank": float((arr < record[k]).mean() * 100), "gated": k in GATED}
    return out


def backtest_held_out(m: int = 1000, cutoff: dt.date = dt.date(2018, 12, 31),
                      held: Sequence[int] = tuple(range(2019, 2026)), seed: str = "prereg-2026-12-10"):
    """Out of sample, the test the 7-14 day block failed (warm misses in 5 of 7 years, result of 10 Dec):
    pool and slope know nothing after `cutoff`; each held-out year's annual mean T and HDD is ranked in M draws.
    The slope prior was centred on a 1980-2025 fit, so it is not blind to 2019-2025: said so in the result."""
    pool = build_pool(cutoff)
    full = build_pool()
    out = {}
    for y in held:
        rec = np.array([full.days[d][0] for d in full.days if d.year == y])
        gen_t, gen_h = [], []
        for i in range(m):
            wy = generate_weather_year(pool, y, draw_slope(f"{seed}:{i}"), seed=f"{seed}:{i}")
            gen_t.append(wy.temperature_c.mean())
            gen_h.append(np.clip(HDD_BASE_C - wy.temperature_c, 0, None).sum())
        rt, rh = float(rec.mean()), float(np.clip(HDD_BASE_C - rec, 0, None).sum())
        out[y] = {"T": (rt, float((np.array(gen_t) < rt).mean() * 100)),
                  "HDD": (rh, float((np.array(gen_h) < rh).mean() * 100),
                          np.percentile(gen_h, [5, 95]).tolist())}
    return out


if __name__ == "__main__":
    import sys
    m = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    for k, r in grade(m).items():
        q = r["q"]
        print(f"{'GATED ' if r['gated'] else 'report'} {k:32s} record {r['record']:8.3f}  "
              f"band95 [{q[1]:8.3f}, {q[3]:8.3f}]  median {q[2]:8.3f}  rank {r['pct_rank']:5.1f}%  "
              f"{'IN' if r['inside_95'] else 'MISS'}{'' if r['inside_99'] else ' (outside 99)'}")
    print("held out 2019-2025, pool and fit to 2018-12-31:")
    for y, r in backtest_held_out(m).items():
        lo, hi = r["HDD"][2]
        print(f"  {y}: mean T {r['T'][0]:.2f} rank {r['T'][1]:5.1f}%   HDD {r['HDD'][0]:6.0f} rank {r['HDD'][1]:5.1f}%"
              f"  band90 [{lo:.0f}, {hi:.0f}]  {'IN' if lo <= r['HDD'][0] <= hi else 'MISS'}")

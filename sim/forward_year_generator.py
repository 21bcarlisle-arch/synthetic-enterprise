"""Forward years: weather by seeded block draws, gas coupled through the SAME source days, price
derived by the weather chain. World truth only; nothing here crosses the seam. Default OFF: no run
path imports this module (a forward run wiring it in is a separate, later step).

Ruled design: docs/design/FORWARD_YEARS_RECOMMENDATION_2026-10-24.md sections 2-3, curriculum
docs/design/curriculum/forward_years.json, amended by the K8 page
docs/market_research/generating_weather_and_price_years_and_backtesting_them_2026-12-09.md.
Director steer 9 Dec 2026: a second fit ending 31 Dec 2018, used only to backtest on 2019-2025.

THE FIT CUTOFF IS THE POINT. `fit(fit_cutoff)` is the only reader of the record, and every row it
keeps passes `_on_or_before(cutoff)` before any value is touched: the block pool, the gas deviation
pool and the gas level pool all come from those rows alone. `tests/sim/test_forward_year_generator.py`
plants a 2019 sentinel that raises when read and shows a 2018 fit never reaches it, and that the
same test goes red when the filter is removed.

How a year is drawn (`generate_year`):
  * Weather: blocks of 7-14 days. Each block's source start is the same calendar day in a pool year,
    shifted by up to +-15 days, and the block replays consecutive source days. The national weather
    is the mean of the four record cells; `source_day` on each day is what a cell-level gather
    reads, so every one of the 1,248 cells can take the same source day. That gather (a block-level
    sibling of WeatherWorld.extended_by_analogue_years) is not built yet.
  * Gas: the day's price is the year's level times exp(deviation of the SOURCE day), where the
    deviation is the source day's log SAP less the mean log SAP of its own source year. A cold
    still block therefore carries the gas response that block actually had (2018's Beast from the
    East is in the 2018 pool), and the seasonal shape is the record's. The path is then scaled so
    its arithmetic mean is the drawn level exactly.
  * Level: forward years (after 2025) draw a point inside DESNZ's A-C band per anchored year,
    uniform (curriculum). A backtest year (on or before 2025) has no band built for it: DESNZ's 2018
    assumptions are the faithful analogue and are not in the knowledge layer (GAP), so
    `record_resampled_level` draws one of the fit window's own complete-year annual means. It cannot
    exceed the window's highest year, which errs against the generator in the backtest (F11).
  * Price: `derive_year_price` feeds the drawn weather and gas to `derive_price` with
    `forward_year_inputs(year, case)` (net flow, demand term, FES wind fleet from ONE case) and the
    curriculum carbon drawn jointly with the gas level. Forward years only: the chain's
    coefficients are fitted on the full 2016-2025 record, so a cutoff chain fit for the backtest is
    not built and a record year is refused by `forward_year_levels`.

Named limits: the block pool needs a day with BOTH weather and daily SAP, so a 2018 cutoff pools one
year (2018) and a full fit pools 2018-2025; weather before 2016 and daily gas before 2018 are K8 page
GAPs 1 and 2. No weather outside the pool's envelope; no warming trend.

REUSE: sim/forward_year_generator.py
CLASS: CUSTOM
INDEX: searched "forward year generator", "block bootstrap", "analogue years", "gas scenario".
       Reused: sim.weather_price_chain.derive_price / forward_year_inputs / forward_year_levels /
       forward_wind_fleet_mw (price, net flow, demand term, FES fleet), sim.gas_prices_history
       (the proxy record). WeatherWorld.extended_by_analogue_years replays whole years after the
       record end and cannot take a fit cutoff or a block; sim/scenario/gas_scenario_generator.py
       draws gas independently of weather, which the ruling rejects; sim/weather_engine.py is fitted
       on 2016-2025 and keyed to 4 sites (recommendation s2a rejects it).
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

import numpy as np

_ROOT = Path(__file__).resolve().parent.parent
_WEATHER_CELLS = ("C1", "C2", "C3", "C4")
_WEATHER_DIR = _ROOT / "sim" / "weather_data"
_SAP_DAILY = _ROOT / "sim" / "gas_data" / "sap_daily.csv"

# Ruled block length and calendar window: recommendation section 2a ("7 to 14 days", "+-15 days").
BLOCK_DAYS_MIN = 7
BLOCK_DAYS_MAX = 14
CALENDAR_WINDOW_DAYS = 15

# 1 therm = 29.3071 kWh (definition), so p/therm divided by 2.93071 is GBP/MWh.
_P_PER_THERM_TO_GBP_PER_MWH = 1.0 / 2.93071

# gas_level_band: DESNZ Fossil Fuel Price Assumptions 2025, NBP p/therm real 2024, cases A / C
# (docs/market_research/scenario_spine_and_friction_anchors_2026-07-23.md s1.3; curriculum
# forward_years.json). B is kept for the joint carbon draw. 2025 is DESNZ's own split row.
DESNZ_2025_GAS_P_PER_THERM: Dict[int, Tuple[float, float, float]] = {
    2025: (77.0, 94.0, 121.0),
    2030: (42.0, 71.0, 120.0),
    2035: (37.0, 69.0, 114.0),
}
# carbon_band: DESNZ Traded carbon values 2025, GBP/tCO2e real 2025, Low / Central / High
# (curriculum forward_years.json carbon_band; electricity page s2a). Joint with gas: gas C with
# carbon Low, B with Central, A with High.
DESNZ_2025_UKA_GBP_PER_T: Dict[int, Tuple[float, float, float]] = {
    2026: (22.0, 38.0, 47.0),
    2028: (23.0, 40.0, 54.0),
    2030: (25.0, 50.0, 66.0),
    2035: (45.0, 70.0, 92.0),
}
# Carbon Price Support, GBP 18/tCO2 nominal: frozen at 18 to 31 Mar 2028 per
# docs/market_research/how_the_gb_electricity_price_forms_2026-11-24.md s2 (HMT Budget 2016 costings;
# gov.uk Climate Change Levy rates). After 2028 the rate is a GAP (same page, s2a); holding 18 nominal
# there is the director's curriculum choice (docs/design/curriculum/forward_years.json carbon_band).
CARBON_PRICE_SUPPORT_GBP_PER_T = 18.0


class ForwardYearRefusal(ValueError):
    """The generator cannot draw what was asked, and says why."""


def _on_or_before(rows: Iterable[Tuple[dt.date, object]], cutoff: dt.date):
    """THE cutoff filter. Every record row passes here before its value is read."""
    return [(d, v) for d, v in rows if d <= cutoff]


# ---------------------------------------------------------------------------
# Record readers. Each yields (date, raw) with the value UNREAD, so the cutoff filter runs first.
# ---------------------------------------------------------------------------

def read_weather_rows() -> List[Tuple[dt.date, object]]:
    by_day: Dict[str, list] = {}
    for c in _WEATHER_CELLS:
        with open(_WEATHER_DIR / f"{c}.csv", newline="") as f:
            for r in csv.DictReader(f):
                by_day.setdefault(r["date"], []).append(r)
    return [(dt.date.fromisoformat(d), rs) for d, rs in by_day.items()
            if len(rs) == len(_WEATHER_CELLS)]


def read_sap_rows() -> List[Tuple[dt.date, object]]:
    with open(_SAP_DAILY, newline="") as f:
        return [(dt.date.fromisoformat(r["settlementDate"]), r["systemAveragePrice"])
                for r in csv.DictReader(f)]


def read_proxy_rows() -> List[Tuple[dt.date, object]]:
    from sim.gas_prices_history import load_ttf_proxy_history
    return [(dt.date.fromisoformat(r["settlementDate"]), r["systemSellPrice"])
            for r in load_ttf_proxy_history()]


def _national(rows) -> Tuple[float, float, float]:
    return (float(np.mean([float(r["temperature_mean_c"]) for r in rows])),
            float(np.mean([float(r["wind_speed_mean_ms"]) for r in rows])),
            float(np.mean([float(r["cloud_cover_pct"]) for r in rows])))


# ---------------------------------------------------------------------------
# The fit
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class GeneratorFit:
    fit_cutoff: dt.date
    weather: Dict[dt.date, Tuple[float, float, float]]   # national (temp C, wind m/s, cloud %)
    gas_deviation: Dict[dt.date, float]                  # log SAP less its source year's mean log
    annual_gas_levels: Dict[int, float]                  # complete-year proxy means, GBP/MWh
    gas_daily_log_vol: float                             # annualised sd of daily log SAP change
    pool_years: Tuple[int, ...]                          # years whose days carry weather AND gas

    def describe(self) -> str:
        return (f"fit to {self.fit_cutoff}: block pool {list(self.pool_years)} "
                f"({sum(1 for d in self.gas_deviation if d in self.weather)} joint days), "
                f"gas levels {sorted(self.annual_gas_levels)}, "
                f"daily log vol {self.gas_daily_log_vol:.2f}")


def _complete_years(days: Iterable[dt.date]) -> List[int]:
    seen: Dict[int, int] = {}
    for d in days:
        seen[d.year] = seen.get(d.year, 0) + 1
    return sorted(y for y, n in seen.items() if n == (366 if _leap(y) else 365))


def _leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def fit(fit_cutoff: dt.date,
        weather_rows: Optional[Callable[[], list]] = None,
        sap_rows: Optional[Callable[[], list]] = None,
        proxy_rows: Optional[Callable[[], list]] = None) -> GeneratorFit:
    """Fit everything the generator draws from, reading only record rows on or before `fit_cutoff`.
    The readers are injectable so the control can hand it a planted sentinel."""
    cutoff = fit_cutoff
    w = {d: _national(v) for d, v in _on_or_before((weather_rows or read_weather_rows)(), cutoff)}
    sap = {d: float(v) for d, v in _on_or_before((sap_rows or read_sap_rows)(), cutoff)}
    proxy = [(d, float(v)) for d, v in _on_or_before((proxy_rows or read_proxy_rows)(), cutoff)]

    # Only complete source years: a year's mean log needs every day of it, and a year cut by the
    # cutoff would be levelled on a part year.
    gas_years = _complete_years(sap)
    dev: Dict[dt.date, float] = {}
    for y in gas_years:
        days = [d for d in sap if d.year == y]
        if min(sap[d] for d in days) <= 0:
            raise ForwardYearRefusal(f"SAP {y} holds a non-positive day; a log deviation is undefined")
        mu = float(np.mean([math.log(sap[d]) for d in days]))
        dev.update({d: math.log(sap[d]) - mu for d in days})
    pool_years = tuple(y for y in gas_years if all(
        (dt.date(y, 1, 1) + dt.timedelta(days=i)) in w for i in range(366 if _leap(y) else 365)))
    if not pool_years:
        raise ForwardYearRefusal(
            f"no complete year on or before {cutoff} carries both weather and daily SAP: daily SAP "
            "starts 2018-01-01 (K8 page GAP 2), so a cutoff before 2018-12-31 has no block pool")

    # The proxy is a monthly value carried on every day; a level is a complete calendar year's mean.
    by_year: Dict[int, List[float]] = {}
    for d, v in proxy:
        by_year.setdefault(d.year, []).append(v)
    full = set(_complete_years(d for d, _ in proxy))
    levels = {y: float(np.mean(v)) for y, v in by_year.items() if y in full}
    if not levels:
        raise ForwardYearRefusal(f"no complete year of the monthly gas proxy on or before {cutoff}")

    ordered = sorted(sap)
    lr = [math.log(sap[b] / sap[a]) for a, b in zip(ordered, ordered[1:]) if (b - a).days == 1]
    vol = float(np.std(lr) * math.sqrt(365)) if lr else float("nan")
    return GeneratorFit(cutoff, w, dev, levels, vol, pool_years)


# ---------------------------------------------------------------------------
# Levels
# ---------------------------------------------------------------------------

def _rng(seed: str, *parts) -> np.random.Generator:
    h = hashlib.sha256(":".join([seed, *map(str, parts)]).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def desnz_band_position(seed: str) -> Dict[int, float]:
    """One future's uniform position inside the A-C band, one draw per anchored year."""
    return {y: float(_rng(seed, "gas-band", y).uniform()) for y in DESNZ_2025_GAS_P_PER_THERM}


def desnz_band_level(year: int, position: Dict[int, float]) -> float:
    """GBP/MWh (real 2024) for a forward year: each anchored year's drawn point, interpolated."""
    if year <= 2025 or year > max(DESNZ_2025_GAS_P_PER_THERM):
        raise ForwardYearRefusal(
            f"year {year} is outside the forward gas band (2026-{max(DESNZ_2025_GAS_P_PER_THERM)}); "
            "a record year takes record_resampled_level, a later one has no DESNZ row read")
    ks = sorted(DESNZ_2025_GAS_P_PER_THERM)
    pts = [DESNZ_2025_GAS_P_PER_THERM[k][0] + position[k] * (DESNZ_2025_GAS_P_PER_THERM[k][2]
           - DESNZ_2025_GAS_P_PER_THERM[k][0]) for k in ks]
    return float(np.interp(year, ks, pts)) * _P_PER_THERM_TO_GBP_PER_MWH


def record_resampled_level(fit_: GeneratorFit, year: int, seed: str) -> float:
    """A backtest year's level: one of the fit window's complete-year annual proxy means, drawn
    uniformly. A stand-in for DESNZ's 2018 band, which is not sourced (GAP)."""
    ys = sorted(fit_.annual_gas_levels)
    return fit_.annual_gas_levels[ys[int(_rng(seed, "gas-level", year).integers(len(ys)))]]


def carbon_gbp_per_t(year: int, gas_level_gbp_mwh: float) -> float:
    """CPS plus the UKA level, the carbon case read from where the gas level sits in A/B/C."""
    def at(table, y):
        ks = sorted(table)
        return [float(np.interp(y, ks, [table[k][i] for k in ks])) for i in range(3)]
    a, b, c = (v * _P_PER_THERM_TO_GBP_PER_MWH for v in at(DESNZ_2025_GAS_P_PER_THERM, year))
    low, central, high = at(DESNZ_2025_UKA_GBP_PER_T, year)
    uka = float(np.interp(gas_level_gbp_mwh, [a, b, c], [high, central, low]))
    return CARBON_PRICE_SUPPORT_GBP_PER_T + uka


# ---------------------------------------------------------------------------
# A year
# ---------------------------------------------------------------------------

@dataclass
class GeneratedYear:
    year: int
    dates: List[dt.date]
    source_day: List[dt.date]
    temperature_c: np.ndarray
    wind_speed_ms: np.ndarray
    cloud_pct: np.ndarray
    gas_gbp_mwh: np.ndarray
    gas_level_gbp_mwh: float
    blocks: List[Tuple[dt.date, int]] = field(default_factory=list)   # (source start, length)


def _draw_block_start(fit_: GeneratorFit, target: dt.date, length: int,
                      rng: np.random.Generator) -> dt.date:
    joint = fit_.gas_deviation
    for _ in range(200):
        y = int(fit_.pool_years[int(rng.integers(len(fit_.pool_years)))])
        try:
            anchor = target.replace(year=y)
        except ValueError:
            anchor = dt.date(y, 2, 28)
        start = anchor + dt.timedelta(days=int(rng.integers(-CALENDAR_WINDOW_DAYS,
                                                            CALENDAR_WINDOW_DAYS + 1)))
        if all((start + dt.timedelta(days=k)) in joint and (start + dt.timedelta(days=k)) in fit_.weather
               for k in range(length)):
            return start
    raise ForwardYearRefusal(
        f"no source block of {length} days near {target:%d %b} in pool years {list(fit_.pool_years)}")


def generate_year(fit_: GeneratorFit, year: int, seed: str,
                  gas_level_gbp_mwh: Optional[float] = None) -> GeneratedYear:
    """One year of national weather and daily gas, drawn from `fit_` alone. The level defaults to
    the DESNZ band for a forward year and to `record_resampled_level` for a record year."""
    if gas_level_gbp_mwh is None:
        gas_level_gbp_mwh = (desnz_band_level(year, desnz_band_position(seed)) if year > 2025
                             else record_resampled_level(fit_, year, seed))
    rng = _rng(seed, "blocks", year)
    day, stop = dt.date(year, 1, 1), dt.date(year, 12, 31)
    dates, src, blocks = [], [], []
    while day <= stop:
        n = min(int(rng.integers(BLOCK_DAYS_MIN, BLOCK_DAYS_MAX + 1)), (stop - day).days + 1)
        start = _draw_block_start(fit_, day, n, rng)
        blocks.append((start, n))
        for k in range(n):
            dates.append(day + dt.timedelta(days=k))
            src.append(start + dt.timedelta(days=k))
        day += dt.timedelta(days=n)
    w = np.array([fit_.weather[s] for s in src])
    shape = np.exp(np.array([fit_.gas_deviation[s] for s in src]))
    gas = gas_level_gbp_mwh * shape / shape.mean()
    return GeneratedYear(year, dates, src, w[:, 0], w[:, 1], w[:, 2], gas,
                         float(gas_level_gbp_mwh), blocks)


def derive_year_price(gy: GeneratedYear, net_flow_case: str) -> np.ndarray:
    """Daily GBP/MWh for a FORWARD generated year through the weather chain, with net flow, demand
    term and wind fleet from one FES case and carbon drawn jointly with the gas level."""
    from sim.weather_price_chain import derive_price, forward_year_inputs

    inputs = forward_year_inputs(gy.year, net_flow_case)   # refuses a record year, by name
    doy = np.array([d.timetuple().tm_yday for d in gy.dates])
    return derive_price(gy.temperature_c, gy.wind_speed_ms, gy.cloud_pct, doy, gy.gas_gbp_mwh,
                        carbon_price_gbp_per_tonne=carbon_gbp_per_t(gy.year, gy.gas_level_gbp_mwh),
                        **inputs)


if __name__ == "__main__":
    for cut in (dt.date(2018, 12, 31), dt.date(2025, 12, 31)):
        f = fit(cut)
        print(f.describe())
        g = generate_year(f, 2022 if cut.year == 2018 else 2030, "demo")
        print(f"  {g.year}: level {g.gas_level_gbp_mwh:.1f}, gas mean {g.gas_gbp_mwh.mean():.1f} "
              f"max {g.gas_gbp_mwh.max():.1f}, HDD {np.clip(15.5 - g.temperature_c, 0, None).sum():.0f}, "
              f"{len(g.blocks)} blocks")

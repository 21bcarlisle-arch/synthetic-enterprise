"""The forward-year generator's backtest: fit to 31 Dec 2018, grade 2019-2025 held out.

Prereg (written and landed before this ran):
docs/staging/records/SEAT_PREREG_THE_FORWARD_YEAR_GENERATOR_BACKTEST_ON_2019_2025_2026-12-10.md.
Director steer 9 Dec 2026, step 2: nothing from the generator is used or published until this passes.

Two arms, because a block needs weather AND daily SAP on one day and daily SAP starts 2018:
  * W: the generator's own block mechanism over the pinned 1980-2025 long record
    (sim/weather_long_record, era5_seamless), pool 1980-2018. Fit and truth are one instrument.
  * G: `fit(2018-12-31)` exactly as built (pool 2018, coupled gas), graded against daily SAP.
Gas level per model: L1 as built, L2 a log random walk from 2018 fitted on FRED 2010-2018, L3 the BEIS
FFPA 2018 low-high band (sim/gas_data/beis_ffpa_2018). Power is not graded: the price chain is fitted on
the full record (prereg fact (c)).

Default OFF: world side, run by hand (`python3 -m sim.forward_year_backtest`), nothing imports it.

REUSE: sim/forward_year_backtest.py
CLASS: CUSTOM
INDEX: searched "backtest", "coverage", "kupiec", "pit". Reused: sim.forward_year_generator (fit,
       generate_year, _on_or_before, the readers, record_resampled_level). No coverage or Kupiec helper
       exists in sim/; tools/ calibration scripts grade single runs against one record, not ensembles.
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from sim.forward_year_generator import (
    GeneratorFit,
    _national,
    _on_or_before,
    _rng,
    fit,
    generate_year,
    read_sap_rows,
    read_weather_rows,
    record_resampled_level,
)
from sim.gas_prices_history import MWH_PER_MMBTU

_ROOT = Path(__file__).resolve().parent.parent
_LONG = _ROOT / "sim" / "weather_long_record"
_FRED = _ROOT / "sim" / "gas_data" / "fred_long_record"
_FFPA = _ROOT / "sim" / "gas_data" / "beis_ffpa_2018"

CUTOFF = dt.date(2018, 12, 31)
HELD_OUT = (2019, 2020, 2021, 2022, 2023, 2024, 2025)
CRISIS = (2021, 2022)
# The band, nominal miss rate and pass count are the prereg's, fixed before the run:
# docs/staging/records/SEAT_PREREG_THE_FORWARD_YEAR_GENERATOR_BACKTEST_ON_2019_2025_2026-12-10.md
# ("The rows"; K8 page docs/market_research/generating_weather_and_price_years_and_backtesting_them_2026-12-09.md s4.6).
BAND = (5.0, 95.0)
# A 5-95 band misses at 0.10 if the generator is right: the prereg,
# docs/staging/records/SEAT_PREREG_THE_FORWARD_YEAR_GENERATOR_BACKTEST_ON_2019_2025_2026-12-10.md (Kupiec row).
NOMINAL_MISS = 0.10
PASS_HELD_OF_7 = 5
THERM_PER_MWH = 1 / 0.0293071          # 1 therm = 29.3071 kWh (definition)


# --------------------------------------------------------------------------- record readers

def long_record_rows() -> List[Tuple[dt.date, object]]:
    by_day: Dict[str, list] = {}
    for c in ("C1", "C2", "C3", "C4"):
        with gzip.open(_LONG / f"{c}.csv.gz", "rt", newline="") as f:
            for r in csv.DictReader(f):
                by_day.setdefault(r["date"], []).append(r)
    return [(dt.date.fromisoformat(d), rs) for d, rs in by_day.items() if len(rs) == 4]


def weather_only_fit(cutoff: dt.date, rows=None) -> GeneratorFit:
    """The generator's block pool over weather alone. Every day carries a zero gas deviation, so the
    joint-day test in the block draw is the weather test and the gas column is a constant to ignore."""
    w = {d: _national(v) for d, v in _on_or_before((rows or long_record_rows)(), cutoff)}
    years = sorted({d.year for d in w})
    pool = tuple(y for y in years if sum(1 for d in w if d.year == y) >= 365)
    return GeneratorFit(cutoff, w, {d: 0.0 for d in w}, {cutoff.year: 1.0}, float("nan"), pool)


def observed_weather(source: str) -> Dict[int, Tuple[List[dt.date], np.ndarray, np.ndarray, np.ndarray]]:
    rows = long_record_rows() if source == "long" else read_weather_rows()
    w = {d: _national(v) for d, v in rows}
    out = {}
    for y in HELD_OUT:
        ds = sorted(d for d in w if d.year == y)
        a = np.array([w[d] for d in ds])
        out[y] = (ds, a[:, 0], a[:, 1], a[:, 2])
    return out


def observed_sap() -> Dict[int, Tuple[List[dt.date], np.ndarray]]:
    sap = {d: float(v) for d, v in read_sap_rows()}
    return {y: (sorted(d for d in sap if d.year == y),
                np.array([sap[d] for d in sorted(d for d in sap if d.year == y)])) for y in HELD_OUT}


def fred_annual_gbp(first: int, last: int) -> Dict[int, float]:
    def monthly(name, col):
        with open(_FRED / f"{name}.csv", newline="") as f:
            return {r["observation_date"][:7]: float(r[col]) for r in csv.DictReader(f) if r[col] not in ("", ".")}
    gas, fx = monthly("PNGASEUUSDM", "PNGASEUUSDM"), monthly("EXUSUK", "EXUSUK")
    by: Dict[int, List[float]] = {}
    for ym, usd in gas.items():
        y = int(ym[:4])
        if first <= y <= last and ym in fx:
            by.setdefault(y, []).append(usd / fx[ym] / MWH_PER_MMBTU)
    return {y: float(np.mean(v)) for y, v in by.items() if len(v) == 12}


def ffpa_2018_band() -> Dict[int, Tuple[float, float]]:
    """BEIS FFPA 2018 low and high, GBP/MWh real 2018."""
    with open(_FFPA / "gas_p_per_therm_real2018.csv", newline="") as f:
        return {int(r["year"]): (float(r["low"]) / 100 * THERM_PER_MWH, float(r["high"]) / 100 * THERM_PER_MWH)
                for r in csv.DictReader(f)}


def gdp_deflator() -> Dict[int, float]:
    with open(_FFPA / "ons_ybgb_gdp_deflator.csv", newline="") as f:
        return {int(r["year"]): float(r["index_2024_eq_100"]) for r in csv.DictReader(f)}


# --------------------------------------------------------------------------- statistics

def _longest_run(mask: np.ndarray) -> int:
    best = run = 0
    for m in mask:
        run = run + 1 if m else 0
        best = max(best, run)
    return best


def weather_stats(dates: Sequence[dt.date], t, w, c) -> Dict[str, float]:
    t, w, c = map(np.asarray, (t, w, c))
    winter = np.array([d.month in (1, 2, 12) for d in dates])
    return {
        "W1": float(np.clip(15.5 - t, 0, None).sum()),
        "W2": float(_longest_run(t < 3.0)),
        "W3": float(((t < 3.0) & (w < 3.0) & winter).sum()),
        "W4": float(w.mean()),
        "W5": float((w < 3.0).mean()),
        "W6": float(c.mean()),
    }


def _centred_anomaly(x: np.ndarray, half: int = 15) -> np.ndarray:
    return np.array([x[i] - x[max(0, i - half):i + half + 1].mean() for i in range(len(x))])


def gas_shape_stats(dates: Sequence[dt.date], t, gas) -> Dict[str, float]:
    gas = np.asarray(gas, float)
    lr = np.diff(np.log(gas))
    winter = np.array([d.month in (1, 2, 3, 10, 11, 12) for d in dates])
    dev = np.log(gas) - np.log(gas).mean()
    q10, q25, q75, q90 = np.percentile(dev, [10, 25, 75, 90])
    heat = np.array([d.month in (1, 2, 3, 11, 12) for d in dates])
    ha = _centred_anomaly(np.clip(15.5 - np.asarray(t, float), 0, None))
    ga = _centred_anomaly(gas)
    return {
        "G2": float(lr.std() * math.sqrt(365)),
        "G3": float(gas[winter].mean() / gas[~winter].mean()),
        "G4": float(gas.max() / gas.mean()),
        "G6": float(q75 - q25),
        "G7": float(q90 - q10),
        "C1": float(np.corrcoef(ha[heat], ga[heat])[0, 1]),
    }


# --------------------------------------------------------------------------- grading

def grade(draws: np.ndarray, observed: float) -> Dict[str, object]:
    lo, hi = (float(v) for v in np.percentile(draws, BAND))
    side = "held" if lo <= observed <= hi else ("low" if observed < lo else "high")
    pit = float((np.sum(draws < observed) + 0.5 * np.sum(draws == observed)) / len(draws))
    return {"observed": float(observed), "band": [lo, hi], "verdict": side, "pit": pit}


def kupiec_lr(misses: int, n: int, p: float = NOMINAL_MISS) -> float:
    def ll(q):
        a = (n - misses) * math.log(1 - q) if n - misses else 0.0
        b = misses * math.log(q) if misses else 0.0
        return a + b
    return -2 * (ll(p) - (ll(misses / n) if 0 < misses < n else 0.0))


def christoffersen_lr(seq: Sequence[int]) -> Optional[float]:
    tr = {(a, b): 0 for a in (0, 1) for b in (0, 1)}
    for a, b in zip(seq, seq[1:]):
        tr[(a, b)] += 1

    def xlogy(k, q):
        return k * math.log(q) if k else 0.0
    n0, n1 = tr[0, 0] + tr[0, 1], tr[1, 0] + tr[1, 1]
    if not n0 or not n1:
        return None          # no miss followed by anything, or no hit: the test is undefined
    p01, p11 = tr[0, 1] / n0, tr[1, 1] / n1
    pi = (tr[0, 1] + tr[1, 1]) / (n0 + n1)
    l0 = xlogy(tr[0, 0] + tr[1, 0], 1 - pi) + xlogy(tr[0, 1] + tr[1, 1], pi)
    l1 = (xlogy(tr[0, 0], 1 - p01) + xlogy(tr[0, 1], p01) + xlogy(tr[1, 0], 1 - p11) + xlogy(tr[1, 1], p11))
    return -2 * (l0 - l1)


def summarise_row(by_year: Dict[int, Dict[str, object]]) -> Dict[str, object]:
    seq = [0 if by_year[y]["verdict"] == "held" else 1 for y in HELD_OUT]
    calm = [s for y, s in zip(HELD_OUT, seq) if y not in CRISIS]
    held = len(seq) - sum(seq)
    return {"held": held, "n": len(seq), "pass": held >= PASS_HELD_OF_7,
            "kupiec_lr": round(kupiec_lr(sum(seq), len(seq)), 3),
            "kupiec_lr_without_2021_22": round(kupiec_lr(sum(calm), len(calm)), 3),
            "christoffersen_lr": christoffersen_lr(seq)}


def clopper_pearson_upper(k: int, n: int, alpha: float = 0.05) -> float:
    from scipy.stats import beta
    return 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))


# --------------------------------------------------------------------------- the run

def run(n_draws: int = 1000) -> Dict[str, object]:
    out: Dict[str, object] = {"cutoff": str(CUTOFF), "n_draws": n_draws, "rows": {}}

    # Arm W
    wf = weather_only_fit(CUTOFF)
    obs_w = observed_weather("long")
    wdraws = {y: [] for y in HELD_OUT}
    for y in HELD_OUT:
        for i in range(n_draws):
            g = generate_year(wf, y, f"bt-W-{i}", gas_level_gbp_mwh=1.0)
            wdraws[y].append(weather_stats(g.dates, g.temperature_c, g.wind_speed_ms, g.cloud_pct))
    for k in ("W1", "W2", "W3", "W4", "W5", "W6"):
        by = {y: grade(np.array([d[k] for d in wdraws[y]]),
                       weather_stats(*obs_w[y])[k]) for y in HELD_OUT}
        out["rows"][k] = {"by_year": by, **summarise_row(by)}
    path_sd = np.array([np.std([wdraws[y][i]["W1"] for y in HELD_OUT], ddof=1) for i in range(n_draws)])
    obs_sd = float(np.std([weather_stats(*obs_w[y])["W1"] for y in HELD_OUT], ddof=1))
    w7 = grade(path_sd, obs_sd)
    fit_years = [y for y in wf.pool_years]
    fit_hdd = [weather_stats(*_year_arrays(wf, y))["W1"] for y in fit_years]
    out["rows"]["W7"] = {**w7, "pass": w7["verdict"] == "held",
                         "fit_record_sd_1980_2018": float(np.std(fit_hdd, ddof=1))}

    # Arm G
    gf = fit(CUTOFF)
    sap_2018 = float(np.mean([float(v) for d, v in _on_or_before(read_sap_rows(), CUTOFF) if d.year == 2018]))
    fred = fred_annual_gbp(2010, 2018)
    fred_long = fred_annual_gbp(1993, 2018)
    sig = float(np.std(np.diff(np.log([fred[y] for y in sorted(fred)])), ddof=1))
    sig_long = float(np.std(np.diff(np.log([fred_long[y] for y in sorted(fred_long)])), ddof=1))
    band = ffpa_2018_band()
    defl = gdp_deflator()
    obs_g = observed_sap()
    obs_wg = observed_weather("world")
    # The world's four files hold only 158 complete days of 2025; a missing day takes the long
    # record's temperature (same sites, era5_seamless, within 0.26 C by site) and is counted.
    long_t = {d: t for y in HELD_OUT for d, t in zip(obs_w[y][0], obs_w[y][1])}
    out["c1_days_from_long_record"] = {}
    shapes = {y: [] for y in HELD_OUT}
    levels = {m: {y: [] for y in HELD_OUT} for m in ("L1", "L2", "L2_long", "L3")}
    maxima = {m: {y: [] for y in HELD_OUT} for m in levels}
    for i in range(n_draws):
        steps = _rng(f"bt-G-{i}", "L2").normal(0.0, 1.0, len(HELD_OUT))
        walk = np.cumsum(steps)
        for j, y in enumerate(HELD_OUT):
            g = generate_year(gf, y, f"bt-G-{i}", gas_level_gbp_mwh=1.0)
            shapes[y].append(gas_shape_stats(g.dates, g.temperature_c, g.gas_gbp_mwh))
            lo, hi = band[y]
            lv = {"L1": record_resampled_level(gf, y, f"bt-G-{i}"),
                  "L2": sap_2018 * math.exp(sig * walk[j]),
                  "L2_long": sap_2018 * math.exp(sig_long * walk[j]),
                  "L3": lo + float(_rng(f"bt-G-{i}", "L3", y).uniform()) * (hi - lo)}
            for m, v in lv.items():
                levels[m][y].append(v)
                maxima[m][y].append(v * float(g.gas_gbp_mwh.max()))
    for k in ("G2", "G3", "G4", "G6", "G7", "C1"):
        by = {}
        for y in HELD_OUT:
            ds, gas = obs_g[y]
            wd, t = obs_wg[y][0], obs_wg[y][1]
            tmap = dict(zip(wd, t))
            out["c1_days_from_long_record"][y] = sum(1 for d in ds if d not in tmap)
            obs = gas_shape_stats(ds, [tmap.get(d, long_t[d]) for d in ds], gas)[k]
            by[y] = grade(np.array([s[k] for s in shapes[y]]), obs)
        out["rows"][k] = {"by_year": by, **summarise_row(by)}
    for m in levels:
        # L3 is real 2018: the observation is put on that base with the ONS outturn deflator.
        f = {y: (defl[2018] / defl[y] if m == "L3" else 1.0) for y in HELD_OUT}
        g1 = {y: grade(np.array(levels[m][y]), float(obs_g[y][1].mean()) * f[y]) for y in HELD_OUT}
        g5 = {y: grade(np.array(maxima[m][y]), float(obs_g[y][1].max()) * f[y]) for y in HELD_OUT}
        out["rows"][f"G1_{m}"] = {"by_year": g1, **summarise_row(g1)}
        out["rows"][f"G5_{m}"] = {"by_year": g5, **summarise_row(g5)}
    out["level_models"] = {"L2_start_sap_2018": sap_2018, "L2_sigma_fred_2010_2018": sig,
                           "L2_long_sigma_fred_1993_2018": sig_long,
                           "L3_ffpa_2018_band_gbp_mwh_real2018": {y: band[y] for y in HELD_OUT},
                           "L3_deflator_to_2018": {y: defl[2018] / defl[y] for y in HELD_OUT}}

    # The director's question: draws at least as extreme as 2022
    q = {}
    for m in levels:
        f = defl[2018] / defl[2022] if m == "L3" else 1.0
        mean22, max22 = float(obs_g[2022][1].mean()) * f, float(obs_g[2022][1].max()) * f
        for label, arr, obs in (("annual_mean", levels[m][2022], mean22), ("annual_max", maxima[m][2022], max22)):
            for n in (n_draws // 2, n_draws):
                k = int(np.sum(np.array(arr[:n]) >= obs))
                q[f"{m}_{label}_N{n}"] = {"observed_2022": obs, "k": k, "n": n, "share": k / n,
                                          "upper95": clopper_pearson_upper(k, n)}
    out["share_as_extreme_as_2022"] = q
    out["convergence"] = _convergence(out, wdraws, shapes, levels, maxima, n_draws)
    return out


def _year_arrays(f: GeneratorFit, y: int):
    ds = sorted(d for d in f.weather if d.year == y)
    a = np.array([f.weather[d] for d in ds])
    return ds, a[:, 0], a[:, 1], a[:, 2]


def _convergence(out, wdraws, shapes, levels, maxima, n) -> Dict[str, List[str]]:
    """Rows whose held/missed verdict for any year differs at N/2 from N."""
    half = n // 2
    moved = []
    for k, row in out["rows"].items():
        for y, g in row.get("by_year", {}).items():
            if k.startswith("W"):
                arr = [d[k] for d in wdraws[y]]
            elif k.startswith("G1_"):
                arr = levels[k[3:]][y]
            elif k.startswith("G5_"):
                arr = maxima[k[3:]][y]
            else:
                arr = [s[k] for s in shapes[y]]
            v = grade(np.array(arr[:half]), g["observed"])["verdict"]
            if v != g["verdict"]:
                moved.append(f"{k} {y}: {g['verdict']} at N={n}, {v} at N={half}")
    return {"verdict_moved_between_N_half_and_N": moved}


if __name__ == "__main__":
    import sys
    res = run(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
    dest = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    for k, r in res["rows"].items():
        if "by_year" in r:
            cells = " ".join(f"{y}:{'.' if g['verdict'] == 'held' else g['verdict'][0].upper()}"
                             for y, g in r["by_year"].items())
            print(f"{k:10s} held {r['held']}/7 {'PASS' if r['pass'] else 'FAIL'}  {cells}  "
                  f"kupiec {r['kupiec_lr']} (ex21-22 {r['kupiec_lr_without_2021_22']}) chr {r['christoffersen_lr']}")
        else:
            print(f"{k:10s} observed {r['observed']:.1f} band {r['band'][0]:.1f}-{r['band'][1]:.1f} {r['verdict']}")
    for k, v in res["share_as_extreme_as_2022"].items():
        print(k, v)
    print(res["level_models"])
    print(res["convergence"])
    if dest:
        dest.write_text(json.dumps(res, indent=1, default=str))

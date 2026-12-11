"""Stochastic world, build step 4a: the power residual. Power is never drawn; it is `derive_price` x exp(eps).

Approved design: docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md (layer 4, build step 4;
director's yes 10 Dec 17:45). Evidence and every number below: K8 page
docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md
section A.8 (the chain's residual against the record) and C.5 item 1. Pre-registered:
docs/staging/records/SEAT_PREREG_THE_POWER_RESIDUAL_LAYER_REPRODUCES_THE_CHAINS_OWN_RESIDUAL_2026-12-11.md;
`python3 -m sim.stochastic_power_residual` prints that grade.

eps is the A.8 three-regime model, as fitted (the independent-spike approximation to Janczura-Weron 2010):
  * base:  eps_t = c + phi * eps_{t-1} + sd_base * z      (eps_{t-1} the previous day's eps, whatever its regime)
  * up:    eps_t = m0 + up_shift + up_sd * z               (m0 = c / (1 - phi), the base's long-run mean)
  * down:  eps_t = m0 - down_shift + down_sd * z
  * the day's regime is a multinomial logit in residual demand and renewables, each standardised by the
    window's own record mean and sd. A bigger fleet therefore raises the down odds, which is how the page's
    3% -> 15% down share is carried by the fleet and not by a constant.
POST's "up" component is NOT an up-spike: A.8 found it an outlier sink (shift at its 0.15 bound, sd 2.5,
classified days mean eps -2.27). It is kept as fitted because it carries POST's p1 and kurtosis.

Which parameters a day takes: PRE to 30 Jun 2021, POST from 1 Jul 2023 and for every forward year. A day in
the crisis window is REFUSED: the crisis regime is OFF by the director's 10 Dec ruling, and nothing here was
fitted on it. World truth: eps and its regimes never cross the seam; the supplier sees only the price.

Why per-day keyed shocks: day d's regime uniform and normal come from rng(seed, d), so a re-draw after day t
changes nothing on or before t by construction (the prereg's leak control), and changes the path after t
(its can-it-be-taken control).

Default OFF: no run path imports this module. Not built here, named so they are not mistaken for done: the
half-hourly layer (A.8: SSP POST has 7.2% non-positive half-hours, and a daily exp(eps) can never go negative),
a MID-fitted base for the purchase price (no MID after 2020, page GAP 3). The prereg's grade (11 Dec) owes three
refits: POST's tail is one-sided and clusters, and the fitted symmetric outlier component misses phi, p1 and p99;
PRE has a slow component with a half-life of weeks (ACF 0.10-0.15 from lag 4 to 21); and a weekend term (POST
Sat -0.23, Sun -0.35). Until they land, POST is not a forward-year generator.

REUSE: sim/stochastic_power_residual.py
CLASS: CUSTOM
INDEX: searched "stochastic power residual", "power residual", "spike regime", "Janczura", "regime switching".
       Found sim.scenario.bimodal_generator: it draws the raw price LEVEL from two hand-set modes, which the
       approved design forbids (power is derive_price x exp(eps)), so it is what layer 4 replaces. Reused:
       sim.forward_year_generator._rng (keyed draws) and sim.weather_price_chain.derive_price_on_record (the
       chain on record inputs, which defines eps). No module draws a residual on top of derive_price; the
       forward generator prices power through derive_price with no noise, which is the defect this layer fixes.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from sim.forward_year_generator import _rng

CRISIS_FIRST, CRISIS_LAST = dt.date(2021, 7, 1), dt.date(2023, 6, 30)


class PowerResidualRefusal(ValueError):
    """The residual layer cannot draw what was asked, and says why."""


@dataclass(frozen=True)
class ResidualParams:
    window: str
    c: float
    phi: float
    sd_base: float
    up_shift: float
    up_sd: float
    down_shift: float
    down_sd: float
    up_logit: Tuple[float, float, float]     # const, per sd residual demand, per sd renewables
    down_logit: Tuple[float, float, float]
    rd_mean: float
    rd_sd: float
    ren_mean: float
    ren_sd: float

    @property
    def m0(self) -> float:
        return self.c / (1.0 - self.phi)


# SSP PRE, 1,894 day pairs 2016-03-02..2021-06-30: docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md
# section A.8 "Three regimes, daily", SSP PRE column. Intercepts and standardisation re-run 11 Dec from the page's own part-2
# script, which reproduced every printed figure (phi 0.325, sd 0.201, up +0.55/0.55, down -0.46/0.72, slopes).
PRE = ResidualParams(
    window="PRE", c=-0.014828, phi=0.325357, sd_base=math.exp(-1.604596),
    up_shift=0.551193, up_sd=math.exp(-0.601261), down_shift=0.456182, down_sd=math.exp(-0.333105),
    up_logit=(-5.037857, 0.194897, -1.783964), down_logit=(-4.006017, -0.330733, 0.713784),
    rd_mean=22446.56, rd_sd=4396.97, ren_mean=4891.80, ren_sd=2332.46,
)
# SSP POST, 705 day pairs 2023-07-02..2025-06-07: same page (docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md)
# section A.8, SSP POST column; same 11 Dec re-run. The up component is the outlier sink the page describes.
POST = ResidualParams(
    window="POST", c=0.016830, phi=0.288381, sd_base=math.exp(-1.884246),
    up_shift=0.15, up_sd=math.exp(0.902693), down_shift=0.467210, down_sd=math.exp(-0.632882),
    up_logit=(-4.860011, -0.574584, 1.459198), down_logit=(-2.186169, -0.564917, 0.840947),
    rd_mean=16848.15, rd_sd=4414.50, ren_mean=5764.91, ren_sd=2728.05,
)


def params_for(day: dt.date) -> ResidualParams:
    if day < CRISIS_FIRST:
        return PRE
    if day <= CRISIS_LAST:
        raise PowerResidualRefusal(
            f"{day} is in the crisis window {CRISIS_FIRST}..{CRISIS_LAST}: the crisis regime is OFF (director, "
            "10 Dec) and A.8 fitted nothing on it, so there is no residual to draw")
    return POST


def regime_odds(p: ResidualParams, residual_mw, renewable_mw) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """P(base), P(up), P(down) for each day."""
    zr = (np.asarray(residual_mw, float) - p.rd_mean) / p.rd_sd
    zw = (np.asarray(renewable_mw, float) - p.ren_mean) / p.ren_sd
    eu = np.exp(p.up_logit[0] + p.up_logit[1] * zr + p.up_logit[2] * zw)
    ed = np.exp(p.down_logit[0] + p.down_logit[1] * zr + p.down_logit[2] * zw)
    den = 1.0 + eu + ed
    return 1.0 / den, eu / den, ed / den


@dataclass(frozen=True)
class ResidualPath:
    dates: Tuple[dt.date, ...]
    eps: np.ndarray       # (paths, days)
    regime: np.ndarray    # (paths, days): 0 base, 1 up, 2 down


def generate_residual(dates: Sequence[dt.date], residual_mw: Sequence[float], renewable_mw: Sequence[float],
                      seed: str, paths: int = 1, redraw_after: Optional[dt.date] = None,
                      redraw_seed: Optional[str] = None) -> ResidualPath:
    """eps over `dates` (ascending). A gap of more than a day restarts the base at its long-run mean, as the
    fit used consecutive pairs only. Path k on day d reads element k of rng(seed, d), so path 0 is the same
    whatever `paths` is. `redraw_after`/`redraw_seed` re-key every day after that date (the leak control)."""
    ds = list(dates)
    if any(b <= a for a, b in zip(ds, ds[1:])):
        raise PowerResidualRefusal("dates must be strictly ascending")
    if not (len(ds) == len(residual_mw) == len(renewable_mw)):
        raise PowerResidualRefusal("dates, residual_mw and renewable_mw differ in length")
    if (redraw_after is None) != (redraw_seed is None):
        raise PowerResidualRefusal("a re-draw needs both its date and its seed")
    n = len(ds)
    eps = np.zeros((paths, n))
    reg = np.zeros((paths, n), dtype=np.int8)
    prev = None
    for i, d in enumerate(ds):
        p = params_for(d)
        key = redraw_seed if (redraw_after is not None and d > redraw_after) else seed
        u = _rng(key, "power-residual-regime", d.isoformat()).random(paths)
        z = _rng(key, "power-residual-shock", d.isoformat()).standard_normal(paths)
        pb, pu, _ = regime_odds(p, [residual_mw[i]], [renewable_mw[i]])
        r = np.where(u < pb[0], 0, np.where(u < pb[0] + pu[0], 1, 2))
        lag = p.m0 if (i == 0 or (d - ds[i - 1]).days != 1 or params_for(ds[i - 1]) is not p) else prev
        base = p.c + p.phi * lag + p.sd_base * z
        up = p.m0 + p.up_shift + p.up_sd * z
        down = p.m0 - p.down_shift + p.down_sd * z
        e = np.where(r == 0, base, np.where(r == 1, up, down))
        eps[:, i], reg[:, i] = e, r
        prev = e
    return ResidualPath(tuple(ds), eps, reg)


def apply_residual(derived_price: Sequence[float], path: ResidualPath, k: int = 0) -> np.ndarray:
    """The world's daily power price: the chain's price times exp(eps) on path k."""
    return np.asarray(derived_price, float) * np.exp(path.eps[k])


# ---- the prereg grade ---------------------------------------------------------------------------------------

def record_residual() -> Dict[str, object]:
    """eps on the record as A.8 defines it: log(SSP daily mean) - log(derive_price_on_record()), non-positive
    days dropped and counted. Returns aligned dates, eps, residual_mw, renewable_mw."""
    from sim.weather_price_chain import derive_price_on_record
    out = derive_price_on_record()
    dates = [dt.date.fromisoformat(str(d)[:10]) for d in out["dates"]]
    der = np.asarray(out["derived_price"], float)
    ssp = np.asarray(out["real_ssp"], float)
    keep = (ssp > 0) & (der > 0)
    eps = np.full(len(dates), np.nan)
    eps[keep] = np.log(ssp[keep]) - np.log(der[keep])
    return {"dates": dates, "eps": eps, "keep": keep, "dropped": int((~keep).sum()),
            "residual_mw": np.asarray(out["residual_mw"], float),
            "renewable_mw": np.asarray(out["renewable_mw"], float)}


def _segments(dates: Sequence[dt.date], x: np.ndarray) -> List[np.ndarray]:
    """A.8's segments: split at gaps over 3 days, keep those over 60 days, demean each."""
    segs, cur, last = [], [], None
    for d, v in zip(dates, x):
        if last is not None and (d - last).days > 3:
            segs.append(cur)
            cur = []
        cur.append(v)
        last = d
    segs.append(cur)
    return [np.asarray(s) - np.mean(s) for s in segs if len(s) > 60]


def statistics(dates: Sequence[dt.date], x: np.ndarray) -> Dict[str, float]:
    x = np.asarray(x, float)
    segs = _segments(dates, x)
    x0 = np.concatenate([s[:-1] for s in segs])
    x1 = np.concatenate([s[1:] for s in segs])
    phi = float(np.polyfit(x0, x1, 1)[0])
    a7 = float(np.corrcoef(np.concatenate([s[:-7] for s in segs]), np.concatenate([s[7:] for s in segs]))[0, 1])
    v = x - x.mean()
    return {"sd": float(x.std()), "phi": phi, "p1": float(np.percentile(x, 1)),
            "p99": float(np.percentile(x, 99)), "kurtosis": float((v ** 4).mean() / x.var() ** 2 - 3),
            "acf7": a7}


def grade(m: int = 1000, seed: str = "prereg-2026-12-11", rec: Optional[Dict[str, object]] = None):
    """Record vs the generated 2.5-97.5 band, per window, on the record's own kept days and inputs."""
    rec = rec or record_residual()
    rows = []
    for window in ("PRE", "POST"):
        idx = [i for i, d in enumerate(rec["dates"]) if rec["keep"][i]
               and (d < CRISIS_FIRST if window == "PRE" else d > CRISIS_LAST)]
        ds = [rec["dates"][i] for i in idx]
        real = statistics(ds, rec["eps"][idx])
        gen = generate_residual(ds, rec["residual_mw"][idx], rec["renewable_mw"][idx], seed, paths=m)
        sims = [statistics(ds, gen.eps[k]) for k in range(m)]
        for name, value in real.items():
            band = np.percentile([s[name] for s in sims], [2.5, 97.5])
            rows.append({"window": window, "statistic": name, "record": value, "lo": float(band[0]),
                         "hi": float(band[1]), "inside": bool(band[0] <= value <= band[1])})
        rows.append({"window": window, "statistic": "down share (generated mean)", "record": None,
                     "lo": float(np.mean(gen.regime == 2)), "hi": float(np.mean(gen.regime == 2)),
                     "inside": None})
    return rows


def down_share_response(rec: Optional[Dict[str, object]] = None, m: int = 200, seed: str = "prereg-2026-12-11"):
    """Prediction 4: the generated down share at renewables -1 sd, as recorded, and +1 sd, POST days."""
    rec = rec or record_residual()
    idx = [i for i, d in enumerate(rec["dates"]) if rec["keep"][i] and d > CRISIS_LAST]
    ds = [rec["dates"][i] for i in idx]
    out = {}
    for shift in (-1.0, 0.0, 1.0):
        ren = rec["renewable_mw"][idx] + shift * POST.ren_sd
        out[shift] = float(np.mean(generate_residual(ds, rec["residual_mw"][idx], ren, seed, paths=m).regime == 2))
    return out


if __name__ == "__main__":  # pragma: no cover - operator surface
    r = record_residual()
    print(f"record eps: {int(r['keep'].sum())} days kept, {r['dropped']} non-positive dropped")
    for row in grade(rec=r):
        if row["record"] is None:
            print(f"  {row['window']:4s} {row['statistic']:28s} {row['lo']:.3f}")
            continue
        print(f"  {row['window']:4s} {row['statistic']:28s} record {row['record']:+.3f}  band "
              f"[{row['lo']:+.3f}, {row['hi']:+.3f}]  {'inside' if row['inside'] else 'MISS'}")
    print("down share by renewables shift (POST):", down_share_response(rec=r))

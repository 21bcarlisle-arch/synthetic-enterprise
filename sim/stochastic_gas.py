"""Stochastic world, build step 3: gas as two factors in logs, with a hidden volatility state and a weather term.

Approved design: docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md (layer 2, build step 3;
director's yes 10 Dec 17:45). Evidence: K8 page
docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md
sections A.3-A.5 (the process), B.3 (the forward), C.4-C.5 (the weather term). Graded by
docs/staging/records/SEAT_PREREG_STYLISED_FACTS_THE_STOCHASTIC_WORLD_MUST_REPRODUCE_2026-12-10.md, facts 1-2, 5, 7, 9
and 14 (gas), crisis OFF; `python3 -m sim.stochastic_gas` prints the fit and the grade.
Result, 11 Dec (page A.9): the joint fit passes 2, 5, 9 and 14 and misses 1 and 7, with 7 outside the 99 band
under both the joint fit and the SAP-only control, so two factors FAIL the prereg on gas. Not wired anywhere.
`fit(medium=True)` is the finding's one-variable run: ONE medium factor mu_t = psi mu_{t-1} + sigma_mu z_t, observed
in SAP and loaded into the forward by its own delivery-mean term, nothing else changed (`python3 -m sim.stochastic_gas
1000 --medium`). Graded 11 Dec in page A.9: REFUTED. psi fits a 266-day half-life, chi goes fast, and fact 7 stays
outside 99 while 5 and 9 join it. Default OFF.

The process, daily, SAP in GBP/MWh:
    ln S_t = s(t) + chi_t + xi_t                       s(t) = b1 cos(2 pi t/365.25) + c1 sin(...)
    chi_t  = phi chi_{t-1} + gamma Ta_t + sigma(r_t) e_t    r_t in {calm, turbulent}, hidden Markov
    xi_t   = xi_{t-1} + kappa (m_t - xi_{t-1}) + sigma_xi n_t
Ta_t is the national temperature anomaly (sim.stochastic_weather_years's pool, less a 3-harmonic + linear-trend
climatology fitted on 1980-2025), so the generated weather path of step 2 drives gas through gamma.

The fit is JOINT on daily SAP (sim/gas_data/sap_daily.csv, 2018-2025) and Ofgem's weekly 12-month forward
(sim/data/ofgem_forward_weekly_gas.csv, delivery starts from
docs/market_research/ofgem_forward_weekly_with_delivery_start_2021_2026.json), Jul 2021-Jun 2023 excluded, by
Gaussian Kalman maximum likelihood with kappa = 0 (the record cannot identify reversion: page A.5 GAP 1). The
forward is observed as  ln F = pi + mean s over delivery + L(lead) chi + xi + error,  L the delivery-mean loading of
chi. Each calm segment restarts xi diffuse, so the crisis gap adds nothing to sigma_xi. The calm/turbulent state is
then fitted by a two-state Hamilton filter on the smoothed chi innovations: TWO STAGES, not the Kim filter's joint
fit (named, not built).

Reversion is NEVER chosen: `REVERSION_SWEEP` runs none, a 5-year and a 2-year half-life, labelled, toward DESNZ
central (2025 Fossil Fuel Price Assumptions, real 2024, interpolated 2025-2035) for forward years. On the record
span there is no DESNZ 2018 central in the knowledge layer (the same GAP sim/forward_year_generator.py names), so
the grade reverts to the calm record's mean smoothed xi, labelled as that stand-in.

World truth: chi, xi, the volatility state, gamma's shocks and the drawn weather never cross the seam; the
observables are the daily price and `world_forward`. Default OFF: no run path imports this module, and the shipped
world (sim/forward_year_generator.py's band draw) and the curriculum are unchanged.

REUSE: sim/stochastic_gas.py
CLASS: CUSTOM
INDEX: searched "schwartz smith", "two factor gas", "kalman", "regime switching volatility", "gas price process".
       Reused sim.stochastic_weather_years (pool, generate_path), sim.forward_year_generator (_rng, the DESNZ table
       and its p/therm conversion). sim/gas_prices_history.py serves record prices and generates nothing;
       sim/forward_year_generator.py resamples record SAP deviations around a uniform band draw, which is what
       this replaces once wired; no Kalman or Markov-switching fit exists in sim/ or simulation/.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from sim.forward_year_generator import _P_PER_THERM_TO_GBP_PER_MWH, DESNZ_2025_GAS_P_PER_THERM, _rng
from sim.stochastic_weather_years import build_pool, generate_path

SAP_CSV = "sim/gas_data/sap_daily.csv"
FORWARD_CSV = "sim/data/ofgem_forward_weekly_gas.csv"
FORWARD_DELIVERY_JSON = "docs/market_research/ofgem_forward_weekly_with_delivery_start_2021_2026.json"
# The crisis window kept out of every fit and grade: the prereg's own definition
# (docs/staging/records/SEAT_PREREG_STYLISED_FACTS_THE_STOCHASTIC_WORLD_MUST_REPRODUCE_2026-12-10.md, "Jul 2021-Jun 2023").
CRISIS = (dt.date(2021, 7, 1), dt.date(2023, 6, 30))
SPAN = (dt.date(2018, 1, 1), dt.date(2025, 12, 31))
# The long factor's reversion half-life in years, swept and labelled, never chosen: the director's approved design
# (docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md, decision 2: "no reversion, a
# 5-year half-life, a 2-year half-life").
REVERSION_SWEEP: Dict[str, Optional[float]] = {"none": None, "5y half-life": 5.0, "2y half-life": 2.0}


class GasRefusal(ValueError):
    """The gas layer cannot do what was asked, and says why."""


def _crisis(d: dt.date) -> bool:
    return CRISIS[0] <= d <= CRISIS[1]


def _days(a: dt.date, b: dt.date) -> List[dt.date]:
    return [a + dt.timedelta(days=i) for i in range((b - a).days + 1)]


def _season(d: dt.date) -> Tuple[float, float]:
    w = 2 * math.pi * (d - dt.date(1980, 1, 1)).days / 365.25
    return math.cos(w), math.sin(w)


# --------------------------------------------------------------------------- inputs

def load_sap() -> Dict[dt.date, float]:
    return {dt.date.fromisoformat(r["settlementDate"]): float(r["systemAveragePrice"])
            for r in csv.DictReader(open(SAP_CSV)) if float(r["systemAveragePrice"]) > 0}


def load_forward() -> List[Tuple[dt.date, float, Optional[dt.date]]]:
    """(trade week start, GBP/MWh, delivery start or None) for every weekly gas row."""
    dl = {r["trade_week_start"]: r.get("delivery_start")
          for r in json.load(open(FORWARD_DELIVERY_JSON))["rows"] if r["fuel"] == "gas"}
    out = []
    for r in csv.DictReader(open(FORWARD_CSV)):
        d0 = dl.get(r["week_start"])
        out.append((dt.date.fromisoformat(r["week_start"]),
                    float(r["price_pence_per_therm"]) * _P_PER_THERM_TO_GBP_PER_MWH,
                    dt.date.fromisoformat(d0) if d0 else None))
    return out


@dataclass(frozen=True)
class Climatology:
    beta: Tuple[float, ...]

    def __call__(self, d: dt.date) -> float:
        t = (d - dt.date(1980, 1, 1)).days
        w = 2 * math.pi * t / 365.25
        x = [1.0] + [f(k * w) for k in (1, 2, 3) for f in (math.sin, math.cos)] + [t / 3652.5]
        return float(np.dot(self.beta, x))


def fit_climatology(pool=None) -> Climatology:
    pool = pool or build_pool()
    ds = sorted(pool.days)
    t = np.array([(d - dt.date(1980, 1, 1)).days for d in ds], float)
    w = 2 * math.pi * t / 365.25
    X = np.column_stack([np.ones_like(t)] + [f(k * w) for k in (1, 2, 3) for f in (np.sin, np.cos)] + [t / 3652.5])
    beta, *_ = np.linalg.lstsq(X, np.array([pool.days[d][0] for d in ds]), rcond=None)
    return Climatology(tuple(float(b) for b in beta))


# --------------------------------------------------------------------------- the fit

def _chi_loading(phi: float, lead_days: int, n: int = 365) -> float:
    """Mean over a delivery year of phi**k, k from the lead to lead + n - 1."""
    return float(phi ** max(lead_days, 0) * (1 - phi ** n) / (n * (1 - phi)))


def _season_mean(b1: float, c1: float, d0: dt.date, n: int = 365) -> float:
    return float(np.mean([b1 * c + c1 * s for c, s in (_season(d0 + dt.timedelta(days=k)) for k in range(n))]))


@dataclass
class _Obs:
    days: List[dt.date]
    seg_start: List[bool]
    y_sap: List[Optional[float]]
    ta: List[float]
    fwd: Dict[int, Tuple[float, int, dt.date]] = field(default_factory=dict)   # day index -> (ln F, lead, d0)


def _observations(clim: Climatology, end: dt.date = SPAN[1], pool=None, use_forward: bool = True) -> _Obs:
    pool = pool or build_pool()
    sap = load_sap()
    days = [d for d in _days(SPAN[0], end) if not _crisis(d)]
    o = _Obs(days, [i == 0 or (d - days[i - 1]).days > 1 for i, d in enumerate(days)],
             [math.log(sap[d]) if d in sap else None for d in days],
             [pool.days[d][0] - clim(d) for d in days])
    ix = {d: i for i, d in enumerate(days)}
    for w, f, d0 in (load_forward() if use_forward else []):
        t = w + dt.timedelta(days=4)                  # the week's Friday: the basket is a Mon-Fri average
        if t in ix and d0 is not None:
            o.fwd[ix[t]] = (math.log(f), (d0 - t).days, d0)
    return o


PARAMS = ("b1", "c1", "phi", "sigma_chi", "gamma", "sigma_xi_annual", "sigma_sap", "pi", "sigma_fwd")


def _unpack(th) -> Dict[str, float]:
    b1, c1, lp, lsc, g, lsx, lss, pi, lsf = th
    return {"b1": b1, "c1": c1, "phi": 1 / (1 + math.exp(-lp)), "sigma_chi": math.exp(lsc), "gamma": g,
            "sigma_xi_annual": math.exp(lsx), "sigma_sap": math.exp(lss), "pi": pi, "sigma_fwd": math.exp(lsf)}


PARAMS_MEDIUM = PARAMS + ("psi", "sigma_mu")


def _unpack3(th) -> Dict[str, float]:
    p = _unpack(th[:9])
    p.update(psi=1 / (1 + math.exp(-th[9])), sigma_mu=math.exp(th[10]))
    return p


def _kalman3(p: Dict[str, float], o: _Obs, keep: bool = False):
    """The medium-factor run's filter on x = (chi, mu, xi). The two-factor `_kalman` is left exactly as it was."""
    phi, psi, g = p["phi"], p["psi"], p["gamma"]
    Fd = np.array([phi, psi, 1.0])
    Q = np.diag([p["sigma_chi"] ** 2, p["sigma_mu"] ** 2, p["sigma_xi_annual"] ** 2 / 365.0])
    rs, rf = p["sigma_sap"] ** 2, p["sigma_fwd"] ** 2
    m, P = np.zeros(3), np.zeros((3, 3))
    nll, store = 0.0, []
    h_sap = np.ones(3)
    for i, d in enumerate(o.days):
        if o.seg_start[i]:
            first = next(y for y in o.y_sap[i:] if y is not None)
            m = np.array([0.0, 0.0, first])
            P = np.diag([Q[0, 0] / (1 - phi * phi), Q[1, 1] / (1 - psi * psi), 4.0])
            skip = True
        else:
            m = Fd * m
            m[0] += g * o.ta[i]
            P = Fd[:, None] * P * Fd[None, :] + Q
            skip = False
        a, A = m.copy(), P.copy()
        c, s = _season(d)
        obs = []
        if o.y_sap[i] is not None:
            obs.append((o.y_sap[i] - (p["b1"] * c + p["c1"] * s), h_sap, rs))
        if i in o.fwd:
            lf, lead, d0 = o.fwd[i]
            obs.append((lf - p["pi"] - _season_mean(p["b1"], p["c1"], d0),
                        np.array([_chi_loading(phi, lead), _chi_loading(psi, lead), 1.0]), rf))
        for y, h, r in obs:
            v = y - h @ m
            ph = P @ h
            f = h @ ph + r
            k = ph / f
            m = m + k * v
            P = P - np.outer(k, ph)
            if not skip:
                nll += 0.5 * (math.log(2 * math.pi * f) + v * v / f)
            skip = False
        if keep:
            store.append((a, A, m.copy(), P.copy()))
    return (nll, store) if keep else nll


def _smooth3(p: Dict[str, float], o: _Obs, store) -> np.ndarray:
    """RTS smoother for `_kalman3`; returns smoothed (chi, mu, xi) per day, restarting at each segment start."""
    F = np.diag([p["phi"], p["psi"], 1.0])
    n = len(store)
    out = np.zeros((n, 3))
    ms, Ps = store[-1][2], store[-1][3]
    out[-1] = ms
    for i in range(n - 2, -1, -1):
        mf, Pf = store[i][2], store[i][3]
        if o.seg_start[i + 1]:
            ms, Ps = mf, Pf
        else:
            ap, Ap = store[i + 1][0], store[i + 1][1]
            J = Pf @ F.T @ np.linalg.inv(Ap)
            ms = mf + J @ (ms - ap)
            Ps = Pf + J @ (Ps - Ap) @ J.T
        out[i] = ms
    return out


def _kalman(p: Dict[str, float], o: _Obs, keep: bool = False):
    """Gaussian Kalman filter on x = (chi, xi). Returns -loglik, and the filter's path when `keep`."""
    phi, g = p["phi"], p["gamma"]
    qc, qx = p["sigma_chi"] ** 2, p["sigma_xi_annual"] ** 2 / 365.0
    rs, rf = p["sigma_sap"] ** 2, p["sigma_fwd"] ** 2
    m0, m1 = 0.0, 0.0
    P00, P01, P11 = 0.0, 0.0, 0.0
    nll = 0.0
    store = []
    for i, d in enumerate(o.days):
        if o.seg_start[i]:
            first = next(y for y in o.y_sap[i:] if y is not None)
            m0, m1 = 0.0, first
            P00, P01, P11 = qc / (1 - phi * phi), 0.0, 4.0
            a0, a1, A00, A01, A11 = m0, m1, P00, P01, P11
            skip = True
        else:
            a0, a1 = phi * m0 + g * o.ta[i], m1
            A00, A01, A11 = phi * phi * P00 + qc, phi * P01, P11 + qx
            skip = False
        m0, m1, P00, P01, P11 = a0, a1, A00, A01, A11
        c, s = _season(d)
        obs = []
        if o.y_sap[i] is not None:
            obs.append((o.y_sap[i] - (p["b1"] * c + p["c1"] * s), 1.0, rs))
        if i in o.fwd:
            lf, lead, d0 = o.fwd[i]
            obs.append((lf - p["pi"] - _season_mean(p["b1"], p["c1"], d0), _chi_loading(phi, lead), rf))
        for y, h0, r in obs:                          # sequential scalar updates, H = (h0, 1)
            v = y - (h0 * m0 + m1)
            ph0 = h0 * P00 + P01
            ph1 = h0 * P01 + P11
            f = h0 * ph0 + ph1 + r
            k0, k1 = ph0 / f, ph1 / f
            m0, m1 = m0 + k0 * v, m1 + k1 * v
            P00, P01, P11 = P00 - k0 * ph0, P01 - k0 * ph1, P11 - k1 * ph1
            if not skip:
                nll += 0.5 * (math.log(2 * math.pi * f) + v * v / f)
            skip = False
        if keep:
            store.append((a0, a1, A00, A01, A11, m0, m1, P00, P01, P11))
    return (nll, store) if keep else nll


def _smooth(p: Dict[str, float], o: _Obs, store) -> np.ndarray:
    """Rauch-Tung-Striebel smoother; returns smoothed (chi, xi) per day. Restarts at each segment start."""
    phi = p["phi"]
    n = len(store)
    out = np.zeros((n, 2))
    F = np.array([[phi, 0.0], [0.0, 1.0]])
    ms = np.array(store[-1][5:7])
    Ps = np.array([[store[-1][7], store[-1][8]], [store[-1][8], store[-1][9]]])
    out[-1] = ms
    for i in range(n - 2, -1, -1):
        mf = np.array(store[i][5:7])
        Pf = np.array([[store[i][7], store[i][8]], [store[i][8], store[i][9]]])
        if o.seg_start[i + 1]:
            ms, Ps = mf, Pf
        else:
            ap = np.array(store[i + 1][0:2])
            Ap = np.array([[store[i + 1][2], store[i + 1][3]], [store[i + 1][3], store[i + 1][4]]])
            J = Pf @ F.T @ np.linalg.inv(Ap)
            ms = mf + J @ (ms - ap)
            Ps = Pf + J @ (Ps - Ap) @ J.T
        out[i] = ms
    return out


def _hamilton(u: np.ndarray):
    """Two-state zero-mean Markov-switching variance by MLE. Returns (sd calm, sd turbulent, p11, p22, nll)."""
    from scipy.optimize import minimize

    def nll(th):
        s1, s2 = math.exp(th[0]), math.exp(th[0]) + math.exp(th[1])
        p11, p22 = 1 / (1 + math.exp(-th[2])), 1 / (1 + math.exp(-th[3]))
        d1 = np.exp(-0.5 * (u / s1) ** 2) / (s1 * math.sqrt(2 * math.pi))
        d2 = np.exp(-0.5 * (u / s2) ** 2) / (s2 * math.sqrt(2 * math.pi))
        pi1 = (1 - p22) / (2 - p11 - p22)
        a, b, ll = pi1, 1 - pi1, 0.0
        for x1, x2 in zip(d1, d2):
            pa, pb = a * p11 + b * (1 - p22), a * (1 - p11) + b * p22
            la, lb = pa * x1, pb * x2
            t = la + lb + 1e-300
            ll += math.log(t)
            a, b = la / t, lb / t
        return -ll

    sd = float(np.std(u))
    r = minimize(nll, [math.log(sd * 0.6), math.log(sd * 2), 3.5, 1.5], method="Nelder-Mead",
                 options={"maxiter": 4000, "xatol": 1e-5, "fatol": 1e-6})
    th = r.x
    s1 = math.exp(th[0])
    return s1, s1 + math.exp(th[1]), 1 / (1 + math.exp(-th[2])), 1 / (1 + math.exp(-th[3])), float(r.fun)


@dataclass(frozen=True)
class GasFit:
    params: Dict[str, float]
    sd_calm: float
    sd_turbulent: float
    p_calm_stay: float
    p_turbulent_stay: float
    nll: float
    n_sap: int
    n_forward: int
    record_xi_mean: float                         # mean smoothed xi over the calm record: the grade's stand-in anchor
    climatology: Climatology
    segment_start_state: Dict[dt.date, Tuple[float, ...]]   # smoothed (chi, xi), or (chi, mu, xi), at each segment start

    @property
    def medium(self) -> bool:
        return "psi" in self.params

    @property
    def chi_half_life_days(self) -> float:
        return math.log(2) / -math.log(self.params["phi"])


def fit(end: dt.date = SPAN[1], use_forward: bool = True, medium: bool = False) -> GasFit:
    """`use_forward=False` is the one-variable control: SAP alone, pi and sigma_fwd then unidentified.
    `medium=True` is the fact-7 one-variable run: the same fit with the medium factor added."""
    from scipy.optimize import minimize
    pool = build_pool()
    clim = fit_climatology(pool)
    o = _observations(clim, end, pool, use_forward)
    if medium:
        return _fit_medium(o, clim)
    th0 = [0.0, 0.1, 1.6, math.log(0.05), 0.0, math.log(0.5), math.log(0.01), 0.0, math.log(0.1)]
    r = minimize(lambda th: _kalman(_unpack(th), o), th0, method="Nelder-Mead",
                 options={"maxiter": 6000, "maxfev": 6000, "xatol": 1e-5, "fatol": 1e-4, "adaptive": True})
    r = minimize(lambda th: _kalman(_unpack(th), o), r.x, method="L-BFGS-B")
    p = _unpack(r.x)
    nll, store = _kalman(p, o, keep=True)
    sm = _smooth(p, o, store)
    u = np.array([sm[i, 0] - p["phi"] * sm[i - 1, 0] - p["gamma"] * o.ta[i]
                  for i in range(1, len(o.days)) if not o.seg_start[i]])
    s1, s2, p11, p22, _ = _hamilton(u)
    starts = {d: (float(sm[i, 0]), float(sm[i, 1])) for i, d in enumerate(o.days) if o.seg_start[i]}
    return GasFit(p, s1, s2, p11, p22, float(nll), sum(y is not None for y in o.y_sap), len(o.fwd),
                  float(sm[:, 1].mean()), clim, starts)


def _fit_medium(o: _Obs, clim: Climatology) -> GasFit:
    """Started from the two-factor optimum with mu at a 30-day half-life (the start only; psi is fitted)."""
    from scipy.optimize import minimize
    th2 = [0.0, 0.1, 1.6, math.log(0.05), 0.0, math.log(0.5), math.log(0.01), 0.0, math.log(0.1)]
    r2 = minimize(lambda th: _kalman(_unpack(th), o), th2, method="Nelder-Mead",
                  options={"maxiter": 6000, "maxfev": 6000, "xatol": 1e-5, "fatol": 1e-4, "adaptive": True})
    th0 = list(r2.x) + [math.log(0.977 / 0.023), math.log(0.02)]
    r = minimize(lambda th: _kalman3(_unpack3(th), o), th0, method="Nelder-Mead",
                 options={"maxiter": 8000, "maxfev": 8000, "xatol": 1e-5, "fatol": 1e-4, "adaptive": True})
    r = minimize(lambda th: _kalman3(_unpack3(th), o), r.x, method="L-BFGS-B")
    p = _unpack3(r.x)
    nll, store = _kalman3(p, o, keep=True)
    sm = _smooth3(p, o, store)
    u = np.array([sm[i, 0] - p["phi"] * sm[i - 1, 0] - p["gamma"] * o.ta[i]
                  for i in range(1, len(o.days)) if not o.seg_start[i]])
    s1, s2, p11, p22, _ = _hamilton(u)
    starts = {d: tuple(float(x) for x in sm[i]) for i, d in enumerate(o.days) if o.seg_start[i]}
    return GasFit(p, s1, s2, p11, p22, float(nll), sum(y is not None for y in o.y_sap), len(o.fwd),
                  float(sm[:, 2].mean()), clim, starts)


# --------------------------------------------------------------------------- the generator

def desnz_central_log_level(d: dt.date) -> float:
    """ln GBP/MWh of DESNZ 2025 central (real 2024), interpolated between its anchored years."""
    ks = sorted(DESNZ_2025_GAS_P_PER_THERM)
    if not ks[0] <= d.year <= ks[-1]:
        raise GasRefusal(f"{d} is outside DESNZ 2025's anchored years {ks[0]}-{ks[-1]}; on the record span the "
                         "grade's stand-in anchor is the calm record's mean xi (no DESNZ 2018 central is held: GAP)")
    y = d.year + (d.timetuple().tm_yday - 1) / 365.25
    return math.log(float(np.interp(y, ks, [DESNZ_2025_GAS_P_PER_THERM[k][1] for k in ks]))
                    * _P_PER_THERM_TO_GBP_PER_MWH)


@dataclass
class Shocks:
    """Every random input of a path, one row per day, so a re-draw after day t is a slice assignment."""
    e: np.ndarray        # chi shocks
    n: np.ndarray        # xi shocks
    u: np.ndarray        # regime uniforms
    ta: np.ndarray       # temperature anomaly, C
    z: Optional[np.ndarray] = None   # medium-factor shocks, drawn after the others so e, n, u are unchanged


def draw_shocks(days: Sequence[dt.date], seed: str, clim: Climatology, pool=None, medium: bool = False) -> Shocks:
    pool = pool or build_pool()
    years = sorted({d.year for d in days})
    temps = {}
    for wy in generate_path(pool, years, seed):
        temps.update(zip(wy.dates, wy.temperature_c))
    rng = _rng(seed, "gas-shocks")
    k = len(days)
    e, n, u = rng.standard_normal(k), rng.standard_normal(k), rng.random(k)
    return Shocks(e, n, u, np.array([temps[d] - clim(d) for d in days]), rng.standard_normal(k) if medium else None)


@dataclass
class GasPath:
    days: List[dt.date]
    price: np.ndarray           # GBP/MWh, observable
    chi: np.ndarray             # world truth
    xi: np.ndarray              # world truth
    turbulent: np.ndarray       # world truth
    kappa: float
    anchor: List[float]         # world truth: m_t
    mu: Optional[np.ndarray] = None   # world truth: the medium factor, when the fit has one


def generate(fit_: GasFit, days: Sequence[dt.date], shocks: Shocks, half_life_years: Optional[float],
             anchor, start: Tuple[float, ...] = (0.0, 0.0)) -> GasPath:
    """One path over consecutive `days`. `anchor(d)` is the long factor's reversion target in ln GBP/MWh;
    `half_life_years` None means no reversion (the anchor is then never read)."""
    p = fit_.params
    phi, g, sx = p["phi"], p["gamma"], p["sigma_xi_annual"] / math.sqrt(365.0)
    kappa = 0.0 if half_life_years is None else 1 - 2 ** (-1 / (365.0 * half_life_years))
    pi1 = (1 - fit_.p_turbulent_stay) / (2 - fit_.p_calm_stay - fit_.p_turbulent_stay)
    k = len(days)
    chi, xi, turb, lnS, m = np.zeros(k), np.zeros(k), np.zeros(k, bool), np.zeros(k), [0.0] * k
    med = fit_.medium
    mu = np.zeros(k)
    if med:
        c_, u_, x_ = start
        psi, smu = p["psi"], p["sigma_mu"]
    else:
        (c_, x_), u_ = start, 0.0
    state = shocks.u[0] > pi1
    for i, d in enumerate(days):
        if i:
            stay = fit_.p_turbulent_stay if state else fit_.p_calm_stay
            state = state if shocks.u[i] < stay else not state
            c_ = phi * c_ + g * shocks.ta[i] + (fit_.sd_turbulent if state else fit_.sd_calm) * shocks.e[i]
            m[i] = anchor(d) if kappa else 0.0
            x_ = x_ + kappa * (m[i] - x_) + sx * shocks.n[i]
            if med:
                u_ = psi * u_ + smu * shocks.z[i]
        cs, sn = _season(d)
        chi[i], xi[i], turb[i], mu[i] = c_, x_, state, u_
        lnS[i] = p["b1"] * cs + p["c1"] * sn + c_ + u_ + x_
    return GasPath(list(days), np.exp(lnS), chi, xi, turb, kappa, m, mu if med else None)


def world_forward(fit_: GasFit, path: GasPath, i: int, delivery_start: dt.date, anchor) -> float:
    """The world's 12-month baseload forward on day i, GBP/MWh: priced from the hidden state at i ONLY (the expected
    mean of ln S over delivery under the world's own dynamics, plus the fitted premium pi)."""
    p = fit_.params
    t = path.days[i]
    lead = (delivery_start - t).days
    k = np.arange(lead, lead + 365)
    exi = path.xi[i] if not path.kappa else float(np.mean(
        [anchor(t) + (path.xi[i] - anchor(t)) * (1 - path.kappa) ** j for j in k]))
    emu = _chi_loading(p["psi"], lead) * path.mu[i] if path.mu is not None else 0.0
    return math.exp(p["pi"] + _season_mean(p["b1"], p["c1"], delivery_start)
                    + _chi_loading(p["phi"], lead) * path.chi[i] + emu + exi)


# --------------------------------------------------------------------------- the prereg's gas facts
# Each statistic reproduces docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md
# section E.6 line for line (calm = both days outside the crisis), on a dict date -> price.

GATED = ("1 VR 30d", "2 VR 365d", "5 tail quantile ratio", "7 fast half-life d", "9 ACF |r| lag 5",
         "14 forward error sd")


def _acf(x: np.ndarray, k: int) -> float:
    m = x.mean()
    return float(np.dot(x[k:] - m, x[:-k] - m) / np.dot(x - m, x - m))


def statistics(sap: Dict[dt.date, float], forward: Dict[dt.date, float]) -> Dict[str, float]:
    """`forward`: trade week start -> 12-month forward in GBP/MWh."""
    ds = sorted(d for d in sap if sap[d] > 0 and not _crisis(d))
    lg = {d: math.log(sap[d]) for d in ds}
    r = np.array([lg[b] - lg[a] for a, b in zip(ds, ds[1:]) if (b - a).days == 1])
    v1 = r.var()
    out = {}
    for k, name in ((30, "1 VR 30d"), (365, "2 VR 365d")):
        ch = np.array([lg[e] - lg[d] for d in ds for e in [d + dt.timedelta(days=k)]
                       if e in lg and not (d < CRISIS[0] < e)])
        out[name] = float(ch.var() / (k * v1))
    q = np.percentile(r, [1, 25, 75, 99])
    out["5 tail quantile ratio"] = float((q[3] - q[0]) / (q[2] - q[1]))
    mm: Dict[Tuple[int, int], List[float]] = {}
    for d in ds:
        mm.setdefault((d.year, d.month), []).append(lg[d])
    mmean = {k: sum(v) / len(v) for k, v in mm.items()}
    dev = {d: lg[d] - mmean[(d.year, d.month)] for d in ds}
    pr = np.array([(dev[a], dev[b]) for a, b in zip(ds, ds[1:]) if (b - a).days == 1 and a.month == b.month])
    phi = float(np.dot(pr[:, 0], pr[:, 1]) / np.dot(pr[:, 0], pr[:, 0]))
    out["7 fast half-life d"] = math.log(2) / -math.log(phi)
    out["9 ACF |r| lag 5"] = _acf(np.abs(r), 5)
    err = []
    for w, f in sorted(forward.items()):
        if w < CRISIS[1]:
            continue
        t = w + dt.timedelta(days=7)
        v = [sap[x] for x in (t + dt.timedelta(days=i) for i in range(365)) if x in sap]
        if len(v) >= 350:
            err.append(math.log(sum(v) / len(v) / f))
    out["14 forward error sd"] = float(np.std(err)) if err else float("nan")
    out["14 n weeks"] = float(len(err))
    return out


def record_statistics() -> Dict[str, float]:
    return statistics(load_sap(), {w: f for w, f, _ in load_forward()})


def _segments() -> List[List[dt.date]]:
    return [_days(SPAN[0], CRISIS[0] - dt.timedelta(days=1)), _days(CRISIS[1] + dt.timedelta(days=1), SPAN[1])]


def generated_world(fit_: GasFit, seed: str, half_life_years: Optional[float], pool=None):
    """One world over the record's calm calendar: (sap dict on the record's own dates, forward dict by week)."""
    sap_dates = set(load_sap())
    fwd_rows = load_forward()
    anchor = lambda d: fit_.record_xi_mean           # noqa: E731  (stand-in on the record span; see module doc)
    sap, fwd = {}, {}
    for j, days in enumerate(_segments()):
        sh = draw_shocks(days, f"{seed}:seg{j}", fit_.climatology, pool, fit_.medium)
        path = generate(fit_, days, sh, half_life_years, anchor, fit_.segment_start_state[days[0]])
        ix = {d: i for i, d in enumerate(days)}
        sap.update({d: float(path.price[i]) for i, d in enumerate(days) if d in sap_dates})
        for w, _, d0 in fwd_rows:
            t = w + dt.timedelta(days=4)
            if t in ix:
                fwd[w] = world_forward(fit_, path, ix[t], d0 or t + dt.timedelta(days=1), anchor)
    return sap, fwd


def grade(fit_: GasFit, m: int = 1000, seed: str = "prereg-2026-12-10") -> Dict[str, Dict[str, dict]]:
    pool = build_pool()
    rec = record_statistics()
    out = {}
    for label, h in REVERSION_SWEEP.items():
        draws: Dict[str, List[float]] = {k: [] for k in rec}
        for i in range(m):
            for k, v in statistics(*generated_world(fit_, f"{seed}:{i}", h, pool)).items():
                draws[k].append(v)
        res = {}
        for k, v in draws.items():
            arr = np.array(v)
            q = np.percentile(arr, [0.5, 2.5, 50, 97.5, 99.5])
            res[k] = {"record": rec[k], "q": q.tolist(), "inside_95": bool(q[1] <= rec[k] <= q[3]),
                      "inside_99": bool(q[0] <= rec[k] <= q[4]), "pct_rank": float((arr < rec[k]).mean() * 100),
                      "gated": k in GATED}
        out[label] = res
    return out


if __name__ == "__main__":
    import sys
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    m = int(args[0]) if args else 1000
    f = fit(use_forward="--sap-only" not in sys.argv, medium="--medium" in sys.argv)
    print(f"fit: SAP days {f.n_sap}, forward weeks {f.n_forward}, nll {f.nll:.1f}")
    for k, v in f.params.items():
        print(f"  {k:16s} {v:9.4f}")
    print(f"  chi half-life    {f.chi_half_life_days:9.2f} d")
    if f.medium:
        print(f"  mu half-life     {math.log(2) / -math.log(f.params['psi']):9.2f} d")
    print(f"  calm / turbulent sd {f.sd_calm:.4f} / {f.sd_turbulent:.4f}; stay {f.p_calm_stay:.3f} / "
          f"{f.p_turbulent_stay:.3f}; spells {1 / (1 - f.p_calm_stay):.0f} d / {1 / (1 - f.p_turbulent_stay):.1f} d")
    for label, res in grade(f, m).items():
        print(f"reversion: {label}")
        for k, r in res.items():
            q = r["q"]
            print(f"  {'GATED ' if r['gated'] else 'report'} {k:24s} record {r['record']:8.3f}  band95 [{q[1]:8.3f}, "
                  f"{q[3]:8.3f}]  median {q[2]:8.3f}  rank {r['pct_rank']:5.1f}%  "
                  f"{'IN' if r['inside_95'] else 'MISS'}{'' if r['inside_99'] else ' (outside 99)'}")

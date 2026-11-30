"""The interaction ratio rho of a savings-claim type, against the world's exact fork. Harness only.

WHAT IT MEASURES (Balestriero, LeCun & Varaku, arXiv 2611.24778, Thm 3.3 / Eq. 14, read in full 30 Nov)
-------------------------------------------------------------------------------------------------------
A supplier cannot re-run the world. Its "what you would have paid" figure is the observed outcome plus a
modelled difference. The harness can re-run it: the same household, the same disturbance, the other
action. That is the fork, and it gives the true counterfactual Y(a') beside the claim.

    rho = sum (estimate - Y(a'))^2  /  sum (Y(a') - E[Y(a') | household])^2

The denominator is the paper's "ideal predictor that does not observe the factual outcome": the
household's own conditional mean of Y(a') over disturbance draws. rho < 1: using the observed outcome
helps. rho > 1: "the residual correction is worse than ignoring the observed outcome" (the paper's
words). A claim type whose rho, or the upper end of its household-bootstrap interval, reaches 1 is graded
OVERCLAIMING.

Two estimators, reported apart, because they are not the same claim:
  * `estimate`        what the company's claim type actually computes. For `household_value_share` that
                      is re-pricing the observed volume, which evaluates the difference AT the observed
                      disturbance. It is stronger than the paper's form.
  * `residual_reuse`  the paper's form: Y(a) + E[Y(a')] - E[Y(a)], the MEAN difference added to the
                      observation. Its rho is trVar(Delta)/trVar(Y(a')), the paper's Eq. 14 exactly.

A FORK THAT CANNOT DIFFER IS NOT A PASS
---------------------------------------
If the world never reads the action on the channel the claim re-prices, the fork's Y(a') equals the
estimate on every draw by construction, and rho is exactly 0. That says nothing about the claim; it says
the world cannot press back on it. The grade is then `WORLD_CANNOT_DEFEAT`, never `HOLDS`. Today
`household_value_share` is in that state: the demand path (`simulation.fabric_demand_path`) takes no
tariff argument, its price response follows the cap rate not the household's own tariff (the W1_12
coupling gap it names), and ToU shifting conserves each day's kWh. Re-pricing a flat default tariff at
the observed volume is then exactly the fork's bill.

PER-HOUSEHOLD EFFECT ERROR, BESIDE THE TOTAL (steer 1.4)
--------------------------------------------------------
Fork-JEPA (arXiv 2611.28350) saw planning totals hold within seven points while worst-zone action-effect
error went from 0.22 to 6.66. So every grade here prints each household's RMS effect error and the worst
one beside the book total. A total near zero with a large worst household is a mismatch the total hides.

W7: rho and Y(a') are harness instruments, published as diagnostics. Nothing in `company/` or `saas/`
may import this module, and nothing may tune to it.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Sequence

HOLDS = "holds"
OVERCLAIMING = "overclaiming"
WORLD_CANNOT_DEFEAT = "world_cannot_defeat"
CANNOT_TELL = "cannot_tell"
GRADES = (HOLDS, OVERCLAIMING, WORLD_CANNOT_DEFEAT, CANNOT_TELL)

#: Where rho = 1 sits: the observation stops helping. A definition in the paper, not a tuned threshold.
RHO_NO_GAIN = 1.0

#: Claim error this small against the oracle's is floating-point dust, not a difference the world made.
_IDENTICAL = 1e-12


@dataclass(frozen=True)
class Fork:
    """One household, one disturbance draw: the claim's estimate beside the world's exact fork."""

    household: str
    draw: int
    observed: float          # Y(a): the outcome under the action taken
    truth: float             # Y(a'): the world's fork, same state and disturbance, the other action
    estimate: float          # what the claim type computes from what the supplier observed


@dataclass(frozen=True)
class RhoGrade:
    claim_type: str
    households: int
    forks: int
    rho_claim: float | None
    rho_claim_interval: tuple[float, float] | None
    rho_residual_reuse: float | None
    #: Book-total effect: sum over forks of (estimate - observed) against (truth - observed).
    total_effect_claimed: float
    total_effect_true: float
    per_household_effect_rmse: dict[str, float]
    worst_household: str | None
    worst_household_effect_rmse: float | None
    grade: str
    reason: str


def rms_by_unit(errors: dict[str, Sequence[float]], *, ddof: int = 0) -> dict[str, float]:
    """Each unit's root-mean-square error. `ddof=1` when the errors are deviations from that unit's
    own mean (a paired grade, where the mean is the best estimate of the effect)."""
    return {u: math.sqrt(sum(e * e for e in es) / (len(es) - ddof))
            for u, es in errors.items() if len(es) > ddof}


def worst_unit(per_unit: dict[str, float]) -> str | None:
    """The unit with the largest error; ties go to the first id in sorted order, so it is stable.
    None when every error is zero: a placebo has no worst household, and naming one would point a
    reader at an arbitrary id."""
    if not per_unit or max(per_unit.values()) <= 0:
        return None
    return max(sorted(per_unit), key=per_unit.get)


def _ratio(num: float, den: float) -> float | None:
    return None if den <= 0 else num / den


def _sums(by_hh: dict[str, list[Fork]], households: Sequence[str]) -> tuple[float, float, float]:
    """(claim squared error, residual-reuse squared error, oracle-no-outcome squared error)."""
    claim = reuse = oracle = 0.0
    for h in households:
        forks = by_hh[h]
        n = len(forks)
        mean_truth = sum(f.truth for f in forks) / n
        mean_obs = sum(f.observed for f in forks) / n
        for f in forks:
            claim += (f.estimate - f.truth) ** 2
            reuse += (f.observed + mean_truth - mean_obs - f.truth) ** 2
            oracle += (f.truth - mean_truth) ** 2
    return claim, reuse, oracle


def _household_bootstrap(
    by_hh: dict[str, list[Fork]], usable: Sequence[str], n: int, seed: int
) -> tuple[float, float]:
    """95% interval of the claim's rho, resampling households (the paper's parent bootstrap)."""
    rng = random.Random(seed)
    boots = []
    for _ in range(n):
        sample = [usable[rng.randrange(len(usable))] for _ in usable]
        c, _, o = _sums(by_hh, sample)
        r = _ratio(c, o)
        if r is not None:
            boots.append(r)
    boots.sort()
    return boots[int(0.025 * (len(boots) - 1))], boots[int(0.975 * (len(boots) - 1))]


def grade_claim_type(
    claim_type: str,
    forks: Iterable[Fork],
    *,
    bootstrap: int = 400,
    seed: int = 0,
) -> RhoGrade:
    """Grade one claim type's forks. Each household needs at least two disturbance draws: the
    oracle-no-outcome predictor is that household's mean over draws, and one draw has no variance."""
    by_hh: dict[str, list[Fork]] = defaultdict(list)
    for f in forks:
        by_hh[f.household].append(f)
    usable = sorted(h for h, fs in by_hh.items() if len(fs) >= 2)
    all_forks = [f for h in usable for f in by_hh[h]]

    # Claimed effect (estimate - observed) against the true one (truth - observed): the observed
    # outcome cancels, so the error is estimate - truth.
    per_hh = rms_by_unit({h: [f.estimate - f.truth for f in by_hh[h]] for h in usable})
    worst = worst_unit(per_hh)
    claimed = sum(f.estimate - f.observed for f in all_forks)
    true = sum(f.truth - f.observed for f in all_forks)

    def done(rho_c, interval, rho_r, grade, reason):
        return RhoGrade(claim_type, len(usable), len(all_forks), rho_c, interval, rho_r, claimed, true,
                        per_hh, worst, per_hh.get(worst) if worst else None, grade, reason)

    if not usable:
        return done(None, None, None, CANNOT_TELL,
                    "no household has two disturbance draws: the no-outcome oracle has no variance to "
                    "measure against")
    claim_se, reuse_se, oracle_se = _sums(by_hh, usable)
    if oracle_se <= 0:
        return done(None, None, None, CANNOT_TELL,
                    "the fork's outcome does not vary across disturbance draws, so rho's denominator is "
                    "zero; the draws are not disturbances")
    rho_c, rho_r = claim_se / oracle_se, reuse_se / oracle_se
    # Relative, not == 0.0: an identical fork re-priced in floating point leaves ~1e-30 of dust, and
    # dust must not turn the world's silence into a HOLDS (seen at lam = 0 on the gain-fault screen).
    if claim_se <= _IDENTICAL * oracle_se:
        return done(rho_c, (0.0, 0.0), rho_r, WORLD_CANNOT_DEFEAT,
                    "the fork equals the claim on every draw: the world never reads the action on the "
                    "channel this claim re-prices, so rho = 0 is the world's silence, not the claim's "
                    "validity")

    lo, hi = _household_bootstrap(by_hh, usable, bootstrap, seed)
    if hi >= RHO_NO_GAIN:
        return done(rho_c, (lo, hi), rho_r, OVERCLAIMING,
                    f"rho {rho_c:.3f}, 95% household-bootstrap interval [{lo:.3f}, {hi:.3f}] reaches 1: "
                    "the claim's use of the observation is not shown to beat ignoring it")
    return done(rho_c, (lo, hi), rho_r, HOLDS,
                f"rho {rho_c:.3f}, interval [{lo:.3f}, {hi:.3f}] stays below 1")


# ---------------------------------------------------------------------------------------------------
# Paired grades: no oracle fork, so the effect error is each household's spread across dice seeds.
# ---------------------------------------------------------------------------------------------------

def effect_concentration(column: dict[str, float]) -> dict:
    """One paired reading cut by household: the total beside the gross movement inside it.

    One reading has no error bar, but it can still show a calm total sitting on households moving
    each way: `total_to_gross` near 0 means they cancel. The largest household is None when nothing
    moved."""
    gross = sum(abs(v) for v in column.values())
    largest = max(sorted(column), key=lambda h: abs(column[h])) if gross > 0 else None
    return {
        "households": len(column),
        "total": sum(column.values()),
        "gross_abs_effect": gross,
        "total_to_gross": None if gross <= 0 else abs(sum(column.values())) / gross,
        "largest_household": largest,
        "largest_effect": None if largest is None else column[largest],
        "largest_share_of_gross": None if largest is None else abs(column[largest]) / gross,
    }


def redraw_effect_error(columns: Sequence[dict[str, float]], *, top: int = 5) -> dict:
    """Per-household effect error beside the book total, for a paired grade run over dice seeds.

    `columns[k][h]` is household h's effect (arm A minus arm B, that household only) at seed k. A
    household missing from a seed's column was in neither arm there and counts as zero effect.

    Without an oracle fork a household's true effect is unknown; its mean across seeds is the best
    estimate, and its effect error is the sample standard deviation of its effect about that mean.
    `independent_total_stdev` is what the total's spread would be if households moved
    independently; `total_to_independent` well below 1 means they cancel inside the total, which is
    the shape Fork-JEPA warns of: a calm total over large per-household error.
    """
    seeds = len(columns)
    totals = [sum(c.values()) for c in columns]
    units = sorted(set().union(*columns)) if columns else []
    out = {
        "seeds": seeds,
        "households": len(units),
        "total_by_seed": totals,
        "by_seed": [effect_concentration(c) for c in columns],
    }
    if seeds < 2:
        return {**out, "available": False,
                "why_not": f"an effect error is a spread across seeds and this grade has {seeds}; "
                           "one seed is a reading, not an error bar"}
    total_mean = sum(totals) / seeds
    total_sd = math.sqrt(sum((t - total_mean) ** 2 for t in totals) / (seeds - 1))
    deviations = {}
    for u in units:
        effects = [c.get(u, 0.0) for c in columns]
        m = sum(effects) / seeds
        deviations[u] = [e - m for e in effects]
    per_unit = rms_by_unit(deviations, ddof=1)
    worst = worst_unit(per_unit)
    summed_var = sum(v * v for v in per_unit.values())
    independent = math.sqrt(summed_var)
    ranked = sorted(per_unit, key=lambda u: (-per_unit[u], u))[:top]
    return {
        **out,
        "available": True,
        "total_mean": total_mean,
        "total_stdev": total_sd,
        "per_household_effect_stdev": per_unit,
        "worst_household": worst,
        "worst_household_effect_stdev": per_unit.get(worst) if worst else None,
        "worst_household_share_of_summed_variance": (
            None if worst is None else per_unit[worst] ** 2 / summed_var),
        "top_households": [{"household": u, "effect_stdev": per_unit[u]} for u in ranked],
        "independent_total_stdev": independent,
        "total_to_independent": None if independent <= 0 else total_sd / independent,
    }


def format_effect_error(e: dict, unit: str = "GBP") -> str:
    """One line for a grade's printout: the book total and its households side by side."""
    if not e.get("available"):
        return f"per-household effect error: unavailable ({e.get('why_not')})"
    ratio = e["total_to_independent"]
    if e["worst_household"] is None:
        return (f"book total {e['total_mean']:+,.0f} sd {e['total_stdev']:,.0f} {unit} | "
                f"{e['households']} households, no household's effect moved across seeds")
    return (f"book total {e['total_mean']:+,.0f} sd {e['total_stdev']:,.0f} {unit} | "
            f"{e['households']} households, if independent sd {e['independent_total_stdev']:,.0f} "
            f"(total/independent {'n/a' if ratio is None else f'{ratio:.2f}'}) | worst household "
            f"{e['worst_household']} sd {e['worst_household_effect_stdev']:,.0f}, "
            f"{100 * (e['worst_household_share_of_summed_variance'] or 0):.0f}% of summed variance")


# ---------------------------------------------------------------------------------------------------
# Claim types. household_value_share is the only savings claim the company computes today (the K8 note,
# docs/market_research/proving_and_showing_household_savings_2026-10-25.md section 11).
# ---------------------------------------------------------------------------------------------------

def household_value_share_forks(
    volumes_kwh: dict[str, Sequence[float]],
    *,
    paid_rate_gbp_per_kwh: float,
    default_rate_gbp_per_kwh: float,
    fork_volume_kwh: dict[str, Sequence[float]],
) -> list[Fork]:
    """Forks for "you would have paid X on the default tariff".

    `volumes_kwh[h][k]` is household h's settled volume on our tariff under disturbance draw k;
    `fork_volume_kwh[h][k]` is the volume the world produces for the same household and draw on the
    default tariff. The claim re-prices the observed volume; the truth prices the fork's volume.
    Standing charges are additive constants in both and cancel in every squared error, so they are left
    out rather than given a value.
    """
    out = []
    for h, vols in volumes_kwh.items():
        for k, v in enumerate(vols):
            out.append(Fork(
                household=h, draw=k,
                observed=paid_rate_gbp_per_kwh * v,
                truth=default_rate_gbp_per_kwh * fork_volume_kwh[h][k],
                estimate=default_rate_gbp_per_kwh * v,
            ))
    return out


def world_demand_reads_the_households_own_tariff() -> bool:
    """Whether the world's settled demand path takes the household's own tariff as an input.

    False today, and that is what makes `household_value_share`'s fork identical to its claim. Read from
    the builders' signatures, so the day W1_12 couples demand to the tariff charged, this turns True and
    the claim type's grade must be re-measured on a real fork rather than inherited.
    """
    import inspect

    from simulation import fabric_demand_path as fdp

    names = set()
    for fn in (fdp.build_fabric_series, fdp.build_fabric_series_for_site):
        names |= set(inspect.signature(fn).parameters)
    return any("tariff" in n or n in {"unit_rate", "own_rate", "rate_fn"} for n in names)


def _gain_fault_forks(lam: float, households: int, draws: int, seed: int) -> list[Fork]:
    """The paper's failure, built so its rho is known: the disturbance scales the command.
    Y(a) = a(1 + lam*xi) + eps, a = 1 taken, a' = -1 claimed, xi and eps standard normal.
    trVar(Delta) = 4 lam^2 and trVar(Y(a')) = lam^2 + 1, so residual-reuse rho = 4 lam^2 / (lam^2 + 1):
    0.8 at lam = 0.5 and 2.0 at lam = 1. The claim here IS residual reuse (mean difference = -2)."""
    rng = random.Random(seed)
    out = []
    for h in range(households):
        for k in range(draws):
            xi, eps = rng.gauss(0, 1), rng.gauss(0, 1)
            y_a = 1 * (1 + lam * xi) + eps
            y_alt = -1 * (1 + lam * xi) + eps
            out.append(Fork(f"h{h}", k, y_a, y_alt, y_a - 2.0))
    return out


def main() -> int:
    print("gain fault (the paper's failure; analytic rho = 4 lam^2 / (lam^2 + 1)):")
    for lam in (0.0, 0.5, 1.0):
        g = grade_claim_type(f"gain_fault_lam_{lam}", _gain_fault_forks(lam, 200, 20, 7))
        print(f"  lam {lam}: rho {g.rho_claim:.3f} interval {g.rho_claim_interval} "
              f"(analytic {4 * lam * lam / (lam * lam + 1):.3f}) -> {g.grade}")
    print(f"world demand reads the household's own tariff: {world_demand_reads_the_households_own_tariff()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""The hidden per-household need weights (canon M3) and the floor-first per-household utility scorer.

Spec: `docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`.
Each test is named after the defect it catches.
"""
from __future__ import annotations

import ast
import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import spearmanr

from simulation import household_need_weights as H
from tools.python_code_text import searchable

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def draws():
    return H.draw_population([f"SYN-NW-{i:05d}" for i in range(1500)])


def _outcome(d, *, year=2024, breach=False, cost=0.0, cash=0.0, surprise=0.0, control=0.0, time=0.0,
             carbon=0.0, missed=0.0, transfer=0.0):
    return H.HouseholdArmOutcome(draw=d, year=year, new_floor_breach=breach, cost_gbp=cost,
                                 cash_flow_gbp_months=cash, downside_surprise_gbp=surprise,
                                 control_years=control, time_minutes=time, carbon_kg_saved=carbon,
                                 missed_dd_events=missed, cost_transfer_gbp=transfer)


# --- the draw ---------------------------------------------------------------------------------------

def test_a_household_redraws_its_weights_on_a_second_call(draws):
    again = H.draw_population([d.customer_id for d in draws[:50]])
    assert [d.z for d in again] == [d.z for d in draws[:50]]
    assert [d.weights(H.CENTRE_WORLD, 2024) for d in again] == [d.weights(H.CENTRE_WORLD, 2024)
                                                               for d in draws[:50]]
    # and the draw is per household, not one value for everyone
    assert len({round(d.z["certainty"], 9) for d in draws[:50]}) == 50


def test_the_weights_ignore_the_attributes_the_page_correlates_them_with(draws):
    """Every nonzero target on the page has its sign in the realised Spearman against the world field,
    and the latent correlation sits near the page's centre."""
    marginals, _R = H._reference()
    for need, targets in H.SPEARMAN_TARGETS.items():
        z = [d.z[need] for d in draws]
        for attr, target in targets.items():
            if target == 0.0:
                continue
            realised = spearmanr(z, [d.attributes.ordinal(attr) for d in draws]).statistic
            assert np.sign(realised) == np.sign(target), (need, attr, realised, target)
            latent = [H._attribute_score(d.attributes, attr, marginals, 0) for d in draws]
            r_latent = spearmanr(z, latent).statistic
            assert abs(r_latent - target) < 0.07, (need, attr, r_latent, target)


def test_the_scales_drift_from_the_page_medians(draws):
    w = [d.weights(H.CENTRE_WORLD, 2024) for d in draws]
    cert = [x["certainty"] for x in w]
    pos = [c for c in cert if c > 0]
    assert abs(np.mean([c == 0 for c in cert]) - H.CENTRE_WORLD.certainty_zero_share) < 0.05
    assert abs(np.median(pos) - H.CENTRE_WORLD.certainty_scale) < 0.06
    ctrl = [x["control"] for x in w]
    assert abs(np.mean([c > 0 for c in ctrl]) - H.CONTROL_POSITIVE_SHARE) < 0.05
    # the revealed floor holds in the corner where the control scale is zero
    zero_corner = next(s for s in H.SWEEP_WORLDS if s.control_scale_gbp_per_year == 0.0)
    for d in draws:
        if d.knowing_sc_payer:
            assert d.weights(zero_corner, 2024)["control"] >= H.CONTROL_REVEALED_FLOOR_GBP_PER_YEAR
    assert any(d.knowing_sc_payer for d in draws)
    assert all(d.weights(H.CENTRE_WORLD, 2024)["carbon"] == 0.0 for d in draws)  # centre carbon is 0


def test_a_gap_rate_is_carried_as_a_number(draws):
    thin = next(d for d in draws if d.cash_flow_source == "arranged_overdraft")
    assert thin.weights(H.CENTRE_WORLD, 2019)["cash_flow"] is None      # pre-reform: GAP
    assert thin.weights(H.CENTRE_WORLD, 2021)["cash_flow"] == pytest.approx(0.0284, abs=1e-4)


# --- the scorer ---------------------------------------------------------------------------------------

def test_the_drawn_weights_never_reach_the_scorer(draws):
    d = next(x for x in draws if x.weights(H.CENTRE_WORLD, 2024)["certainty"] > 0)
    w = d.weights(H.CENTRE_WORLD, 2024)
    s = H.score_household(_outcome(d, cost=-20.0, surprise=10.0), H.CENTRE_WORLD)
    assert s.delta_u == pytest.approx(20.0 * w["cost"] - 10.0 * w["certainty"])
    assert s.money_metric_gbp == pytest.approx(s.delta_u / w["cost"])
    # a different household's own weights give a different ΔU for the same vector
    other = next(x for x in draws if x.weights(H.CENTRE_WORLD, 2024)["certainty"]
                 not in (0.0, w["certainty"]))
    assert H.score_household(_outcome(other, cost=-20.0, surprise=10.0),
                             H.CENTRE_WORLD).delta_u != s.delta_u


def test_time_is_priced_at_a_rate_the_ruling_dropped(draws):
    """K8 §9: DfT sets no money rate for time. A measured time change is named unpriced, so it can never
    read as 'better'; zero minutes still lets a full vector through. The income gradient survives as a
    relative weight that rises with income."""
    pop = draws[:300]
    assert all(d.weights(H.CENTRE_WORLD, 2024)["time"] is None for d in pop)
    v = H.verdict([_outcome(d, cost=-50.0, time=-30.0) for d in pop])
    assert v.verdict == H.CANNOT_TELL and "time" in v.reason
    assert H.verdict([_outcome(d, cost=-50.0) for d in pop]).verdict == H.BETTER
    w = replace(H.CENTRE_WORLD, time_sigma_log=0.0)
    rich = max(pop, key=lambda d: d.attributes.monthly_disposable_income)
    poor = min(pop, key=lambda d: d.attributes.monthly_disposable_income)
    assert rich.relative_time_weight(w) > poor.relative_time_weight(w)


def test_a_floor_breach_is_bought_back_by_utility(draws):
    """One control over the whole partition: the guard CAN pass (a utility is computed) and CAN refuse."""
    clean = [_outcome(d, cost=-100.0) for d in draws[:200]]
    breached = clean[:-1] + [replace(clean[-1], new_floor_breach=True)]
    ok, bad = H.verdict(clean), H.verdict(breached)
    assert ok.verdict == H.BETTER and bad.verdict == H.WORSE
    assert all(r.breaches == 0 and r.scored == 200 for r in ok.worlds)
    assert all(r.breaches == 1 and r.scored == 199 for r in bad.worlds)
    assert H.score_household(breached[-1], H.CENTRE_WORLD).delta_u is None
    assert H.score_household(clean[-1], H.CENTRE_WORLD).delta_u is not None
    assert "floor" in bad.reason


def test_the_verdict_rule_cannot_reach_every_outcome(draws):
    pop = draws[:300]
    better = H.verdict([_outcome(d, cost=-50.0) for d in pop])
    worse = H.verdict([_outcome(d, cost=50.0) for d in pop])
    # saves £5 but adds £10 of downside surprise: positive at theta 0, negative at theta 1.8
    flips = H.verdict([_outcome(d, cost=-5.0, surprise=10.0) for d in pop])
    assert {better.verdict, worse.verdict, flips.verdict} == {H.BETTER, H.WORSE, H.CANNOT_TELL}
    assert flips.flipped_by == ("certainty",)
    assert "certainty" in flips.reason


def test_an_unmeasured_need_is_read_as_zero(draws):
    pop = draws[:300]
    # carbon unmeasured: weightless at the centre, weighted in the carbon corners -> not "better"
    v = H.verdict([replace(_outcome(d, cost=-50.0), carbon_kg_saved=None) for d in pop])
    assert v.verdict == H.CANNOT_TELL and "carbon" in v.reason
    centre = v.worlds[0]
    assert centre.world is H.CENTRE_WORLD and "carbon" not in centre.unmeasured_needs
    # an unpriced GAP weight with a nonzero delta (pre-reform thin household) also blocks "better"
    v2 = H.verdict([_outcome(d, year=2018, cost=-50.0, cash=1.0) for d in pop])
    assert v2.verdict == H.CANNOT_TELL and "cash_flow" in v2.reason
    # an unmeasured missed-DD count is unpriced, not zero
    v3 = H.verdict([_outcome(d, cost=-50.0, missed=None) for d in pop])
    assert v3.verdict == H.CANNOT_TELL and "missed_dd_events" in v3.reason


def test_the_published_beside_set_goes_missing(draws):
    pop = draws[:300]
    v = H.verdict([_outcome(d, cost=-50.0, transfer=-30.0) for d in pop])
    assert len(v.worlds) == len(H.SWEEP_WORLDS) == 17
    for r in v.worlds:
        assert r.share_better == 1.0 and r.share_equal == 0.0 and r.share_worse == 0.0
        assert r.median_money_metric_gbp == pytest.approx(50.0)
        assert r.quartiles_money_metric_gbp == pytest.approx((50.0, 50.0))
        assert r.transfer_component_gbp == pytest.approx(30.0)
        assert set(r.by_segment["precarity_band"]) == set(H.PRECARITY_BANDS)
        assert len(r.by_segment["payment_channel"]) >= 2
        assert sum(sh.n for sh in r.by_segment["precarity_band"].values()) == r.scored
    unmeasured_transfer = H.score_world([_outcome(d, transfer=None) for d in pop], H.CENTRE_WORLD)
    assert unmeasured_transfer.transfer_component_gbp is None
    assert unmeasured_transfer.transfer_component_reason


def test_a_sum_of_utils_decides_the_verdict(draws):
    """Design §6: the median household and the majority, never a mean. One household gaining £10,000
    must not outvote 299 each losing £10 -- a mean-based rule calls that 'better'."""
    pop = draws[:300]
    outs = [_outcome(d, cost=10.0) for d in pop[:-1]] + [_outcome(pop[-1], cost=-10_000.0)]
    v = H.verdict(outs)
    assert v.verdict == H.WORSE
    assert all(r.median_money_metric_gbp == pytest.approx(-10.0) for r in v.worlds)
    assert not any(hasattr(r, "mean_cv_hv_gbp") for r in v.worlds)


def test_a_cost_only_vector_moves_with_a_sweep_it_cannot_reach(draws):
    """Pre-registration P2: with cost the only measured need, every world gives the same shares and
    a median money-metric equal to minus the median cost change; better stays out of reach (floor
    unmeasured) while worse stays reachable."""
    pop = draws[:400]
    costs = [(-1) ** i * (5.0 + i % 17) for i in range(len(pop))]
    outs = [replace(_outcome(d, cost=c), new_floor_breach=None, cash_flow_gbp_months=None,
                    downside_surprise_gbp=None, control_years=None, time_minutes=None, carbon_kg_saved=None)
            for d, c in zip(pop, costs)]
    v = H.verdict(outs)
    share = sum(c < 0 for c in costs) / len(costs)
    med = -float(np.median(costs))
    for r in v.worlds:
        assert r.share_better == pytest.approx(share)
        assert r.median_money_metric_gbp == pytest.approx(med, abs=1e-9)
    cheaper = H.verdict([replace(o, cost_gbp=-abs(o.cost_gbp)) for o in outs])
    dearer = H.verdict([replace(o, cost_gbp=abs(o.cost_gbp)) for o in outs])
    assert cheaper.verdict == H.CANNOT_TELL and "floor" in cheaper.reason
    assert dearer.verdict == H.WORSE


def test_the_noise_share_moves_a_household_s_score(draws):
    """Pre-registration P3: the three-part split leaves each latent whole, so no score depends on the
    noise share; and the parts really are split (attitudinal and noise both carry variance)."""
    lo = replace(H.CENTRE_WORLD, noise_share_of_total=H.NOISE_SHARE_OF_TOTAL_SWEEP[0])
    hi = replace(H.CENTRE_WORLD, noise_share_of_total=H.NOISE_SHARE_OF_TOTAL_SWEEP[1])
    outs = [_outcome(d, cost=-5.0, surprise=10.0) for d in draws[:300]]
    assert [H.score_household(o, lo).delta_u for o in outs] == [H.score_household(o, hi).delta_u for o in outs]
    for d in draws[:50]:
        for need, p in d.parts(hi).items():
            assert p["structural"] + p["attitudinal"] + p["noise"] == pytest.approx(d.z[need])
    for world, q in ((lo, 0.5), (hi, 0.7)):
        noise = [d.parts(world)["certainty"]["noise"] for d in draws]
        assert abs(float(np.var(noise)) - q) < 0.08, (q, np.var(noise))


def test_affordability_cannot_bind_before_attitude(draws):
    """Pre-registration P4, one control over the partition: pressured households that would trade £1 for
    a carbon saving at a=1 refuse it at a=0, and the verdict names the attenuation; an unpressured
    household is untouched by a."""
    a1 = replace(H.CENTRE_WORLD, carbon_scale_gbp_per_kg=0.135, affordability_attenuation=1.0)
    a0 = replace(a1, affordability_attenuation=0.0)
    pressured = [d for d in draws if d.under_money_pressure and d.attributes.green_stance == "engaged"]
    calm = [d for d in draws if not d.under_money_pressure and d.attributes.green_stance == "engaged"]
    assert len(pressured) >= 30 and calm
    outs = [_outcome(d, cost=1.0, carbon=100.0) for d in pressured]
    v = H.verdict(outs, worlds=(a1, a0))
    assert v.worlds[0].share_better > 0.5 and v.worlds[1].share_worse == 1.0
    assert v.verdict == H.CANNOT_TELL and v.flipped_by == ("affordability",)
    c = calm[0]
    assert c.weights(a1, 2024)["carbon"] == c.weights(a0, 2024)["carbon"] > 0
    # certainty is never attenuated (design §1.1 item 3)
    p = pressured[0]
    assert p.weights(a1, 2024)["certainty"] == p.weights(a0, 2024)["certainty"]


# --- the switch ---------------------------------------------------------------------------------------

def test_the_weights_are_scored_in_runs_by_default(draws):
    assert H.NEED_WEIGHTS_SCORED_IN_RUNS is False
    assert H.score_for_run([_outcome(d, cost=-1.0) for d in draws[:10]]) is None


# --- THE WALL -----------------------------------------------------------------------------------------

#: The module and every public name or field distinctive enough to mean only this module.
WALL_NAMES = ("household_need_weights", "HouseholdNeedDraw", "NeedWeightAttributes", "draw_need_weights",
              "NEED_WEIGHTS_SCORED_IN_RUNS", "knowing_sc_payer", "HouseholdArmOutcome", "SweepWorld",
              "cash_flow_source", "SPEARMAN_TARGETS", "score_for_run")
_WALL_RE = re.compile(r"\b(" + "|".join(WALL_NAMES) + r")\b")


def wall_breaches(roots) -> list[str]:
    """Every file under `roots` that imports this module or names one of its distinctive names.
    A file that will not parse is itself reported, so a broken file cannot hide an import."""
    found = []
    for root in roots:
        for path in sorted(Path(root).rglob("*.py")):
            text = path.read_text(encoding="utf-8", errors="replace")
            try:
                tree = ast.parse(text)
            except SyntaxError:
                found.append(f"{path}: unparseable")
                continue
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    mods = [node.module or ""] + [a.name for a in node.names]
                if any("household_need_weights" in m for m in mods):
                    found.append(f"{path}: imports the module")
            hit = _WALL_RE.search(searchable(text))  # code only: a comment naming it is not a leak
            if hit:
                found.append(f"{path}: names {hit.group(1)}")
    return found


def test_the_company_can_import_or_name_the_hidden_weights():
    roots = [ROOT / "company", ROOT / "saas"]
    assert sum(1 for r in roots for _ in r.rglob("*.py")) > 100  # the scan has its subjects
    assert wall_breaches(roots) == []


def test_the_wall_scan_misses_a_planted_import(tmp_path):
    """The mutation, kept as a test: a planted import, a planted dynamic name and an unparseable file
    under a copy of the company tree must each be caught."""
    company = tmp_path / "company" / "pricing"
    company.mkdir(parents=True)
    (company / "clean.py").write_text("x = 1\n")
    assert wall_breaches([tmp_path / "company"]) == []
    (company / "leak.py").write_text("from simulation.household_need_weights import draw_need_weights\n")
    (company / "sly.py").write_text("import importlib\nm = importlib.import_module('simulation.' + "
                                    "'household_need_weights')\n")
    (company / "broken.py").write_text("def (:\n")
    hits = "\n".join(wall_breaches([tmp_path / "company"]))
    assert "leak.py: imports the module" in hits
    assert "sly.py: names household_need_weights" in hits
    assert "broken.py: unparseable" in hits

"""The hidden per-household need weights (canon M3) and the floor-first hv£ scorer.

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
    s = H.score_household(_outcome(d, cost=-20.0, surprise=10.0, time=-60.0), H.CENTRE_WORLD)
    assert s.cv_hv_gbp == pytest.approx(20.0 - 10.0 * w["certainty"] + 60.0 * w["time"])
    # a different household's own weights give a different CV for the same vector
    other = next(x for x in draws if x.weights(H.CENTRE_WORLD, 2024)["certainty"]
                 not in (0.0, w["certainty"]))
    assert H.score_household(_outcome(other, cost=-20.0, surprise=10.0, time=-60.0),
                             H.CENTRE_WORLD).cv_hv_gbp != s.cv_hv_gbp


def test_a_floor_breach_is_bought_back_by_utility(draws):
    """One control over the whole partition: the guard CAN pass (a utility is computed) and CAN refuse."""
    clean = [_outcome(d, cost=-100.0) for d in draws[:200]]
    breached = clean[:-1] + [replace(clean[-1], new_floor_breach=True)]
    ok, bad = H.verdict(clean), H.verdict(breached)
    assert ok.verdict == H.BETTER and bad.verdict == H.WORSE
    assert all(r.breaches == 0 and r.scored == 200 for r in ok.worlds)
    assert all(r.breaches == 1 and r.scored == 199 for r in bad.worlds)
    assert H.score_household(breached[-1], H.CENTRE_WORLD).cv_hv_gbp is None
    assert H.score_household(clean[-1], H.CENTRE_WORLD).cv_hv_gbp is not None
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
    assert len(v.worlds) == len(H.SWEEP_WORLDS) == 9
    for r in v.worlds:
        assert r.share_better == 1.0 and r.share_equal == 0.0 and r.share_worse == 0.0
        assert r.mean_cv_hv_gbp == pytest.approx(50.0)
        assert r.transfer_component_hv_gbp == pytest.approx(30.0)
        assert r.precarity_equal_weight_mean_hv_gbp == pytest.approx(50.0)
        assert set(r.precarity_bands_present) == set(H.PRECARITY_BANDS)
    unmeasured_transfer = H.score_world([_outcome(d, transfer=None) for d in pop], H.CENTRE_WORLD)
    assert unmeasured_transfer.transfer_component_hv_gbp is None
    assert unmeasured_transfer.transfer_component_reason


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

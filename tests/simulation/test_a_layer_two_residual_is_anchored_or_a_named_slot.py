"""The layer-two residual register says, for each way a household deviates from its address and
house, whether the world draws it against a published anchor, without one, or not at all, and which
deviations are the director's to set. These tests hold the register to the code: a row that names a
draw the code does not have, claims the run reaches a module it does not (or the reverse), or fills
a curriculum slot, is red.

Register: docs/market_research/population_coverage/layer_two_residual_register.yaml.
"""
from __future__ import annotations

import copy
import importlib
from functools import lru_cache
from pathlib import Path

import yaml

from background.code_closure import import_closure

REPO = Path(__file__).resolve().parents[2]
REGISTER = REPO / "docs/market_research/population_coverage/layer_two_residual_register.yaml"
RUN_ENTRY = "simulation/run_phase2b.py"
STATUSES = {"anchored", "anchor_measured", "unanchored", "not_drawn"}


def _register() -> dict:
    return yaml.safe_load(REGISTER.read_text())


@lru_cache(maxsize=1)
def _run_closure() -> frozenset[str]:
    return frozenset(import_closure(RUN_ENTRY, REPO))


def _module_file(ref: str) -> str:
    return ref.split(":")[0].replace(".", "/") + ".py"


def _resolves(ref: str) -> bool:
    module, attr = ref.split(":")
    try:
        return hasattr(importlib.import_module(module), attr)
    except ImportError:
        return False


def _violations(register: dict, closure: frozenset[str]) -> list[str]:
    out = []
    for name, row in register["residuals"].items():
        if row.get("status") not in STATUSES:
            out.append(f"{name}: status {row.get('status')!r} is not one of {sorted(STATUSES)}")
        if not _resolves(row["drawn_by"]):
            out.append(f"{name}: drawn_by {row['drawn_by']} does not resolve")
        reached = _module_file(row["drawn_by"]) in closure
        if reached != row["reached_by_run"]:
            out.append(f"{name}: says reached_by_run {row['reached_by_run']}, the run's import closure says {reached}")
        if row["status"] == "anchored" and not (row.get("anchor") and row.get("measured")):
            out.append(f"{name}: anchored needs both the published anchor and the world's reading against it")
        if row["status"] == "anchor_measured" and not row.get("anchor"):
            out.append(f"{name}: anchor_measured needs the published anchor")
        if row["status"] in {"anchor_measured", "unanchored", "not_drawn"} and not row.get("gap"):
            out.append(f"{name}: status {row['status']} must name its gap")
        if row["status"] == "not_drawn" and row["reached_by_run"]:
            out.append(f"{name}: not_drawn but the run reaches {row['drawn_by']}")
    for name, slot in register["curriculum_slots"].items():
        if slot.get("ratified_value") is not None:
            out.append(f"{name}: a curriculum slot is the director's; ratified_value must stay null until he sets it")
        for field in ("evidence", "range_bounded", "recommended_default"):
            if not str(slot.get(field) or "").strip():
                out.append(f"{name}: a slot is presented with its {field}")
        held = slot.get("held_in_code")
        if held:
            if not _resolves(held):
                out.append(f"{name}: held_in_code {held} does not resolve")
            elif _module_file(held) in closure:
                out.append(f"{name}: the placeholder {held} is reached by the live run, so the slot is filled in the world")
    return out


def test_the_register_holds_every_kind_of_row():
    """The partition first: a register that called everything anchored, or everything a slot,
    could not pass. Both an anchored row and an unanchored-or-undrawn row, and at least one slot."""
    reg = _register()
    statuses = {row["status"] for row in reg["residuals"].values()}
    assert "anchored" in statuses
    assert statuses & {"unanchored", "not_drawn", "anchor_measured"}
    assert reg["curriculum_slots"]
    assert any(row["reached_by_run"] for row in reg["residuals"].values())
    assert any(not row["reached_by_run"] for row in reg["residuals"].values())


def test_the_register_matches_the_code_and_the_live_run():
    assert _violations(_register(), _run_closure()) == []


def test_the_check_fails_when_the_register_or_the_world_rots():
    """One mutation per claim the register makes about the code."""
    closure = _run_closure()
    base = _register()

    flipped = copy.deepcopy(base)
    flipped["residuals"]["heating_less_than_the_home_needs"]["reached_by_run"] = True
    assert any("heating_less_than_the_home_needs: says reached_by_run" in v for v in _violations(flipped, closure))

    filled = copy.deepcopy(base)
    filled["curriculum_slots"]["cant_pay_wont_pay_split"]["ratified_value"] = 0.10
    assert any("ratified_value must stay null" in v for v in _violations(filled, closure))

    wired = closure | {"simulation/willingness_classification.py"}
    assert any("reached by the live run" in v for v in _violations(base, wired))

    renamed = copy.deepcopy(base)
    renamed["residuals"]["days_away_from_home"]["drawn_by"] = "simulation.premise_trace:_NO_SUCH_RANGE"
    assert any("does not resolve" in v for v in _violations(renamed, closure))

    unearned = copy.deepcopy(base)
    unearned["residuals"]["gas_use_within_similar_homes"]["status"] = "anchored"
    assert any("gas_use_within_similar_homes: anchored needs" in v for v in _violations(unearned, closure))

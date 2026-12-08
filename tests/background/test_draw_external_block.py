"""H_draw_excludes_external_blocked_atoms: an atom `blocked_on` an external/director act is never
drawn (an atom step in the store, or idle-DISCOVER), and clearing the field re-admits it. The map's
BUILD draw was deleted after the 1 Dec cut-over; its rule travels as the step's `held`.

R15 mutation coverage: the exclusion must FIRE (a blocked atom, even at max dial, is not drawn) and
must be REVERSIBLE (clearing blocked_on re-admits). Without the exclusion the draws would keep
handing back a worker-complete-but-director-gated atom forever -- the treadmill this fixes.
"""
from __future__ import annotations

import pytest

from background import supervisor


@pytest.fixture(autouse=True)
def _isolate_map(tmp_path, monkeypatch):
    monkeypatch.setattr(supervisor, "MATURITY_MAP_PATH", tmp_path / "maturity_map.yaml")
    monkeypatch.setattr(supervisor, "ATOM_STALL_STATE_FILE", tmp_path / ".stall.json")
    # Isolate the live fronts-enforcement flag (director console act, on main
    # since 2026-07-18): these tests exercise the external-block exclusion, not
    # front membership, so the global fronts filter must be OFF or the synthetic
    # OPEN_BUILD atom (in no real open front) is zeroed. See test_fronts_draw_filter.py.
    return tmp_path


_BLOCKED_BUILD = (
    "- id: BLOCKED_ATOM\n  lane: H\n  dial_inherited: 100\n"
    "  level_current: 0\n  level_target: 3\n  loop_stage: build\n"
    "  blocked_on: director_deploy\n"
)
_BLOCKED_IDLE = (
    "- id: BLOCKED_IDLE\n  lane: H\n  dial_inherited: 100\n"
    "  level_current: 0\n  level_target: 3\n  loop_stage: idle\n"
    "  blocked_on: director_live_run\n"
)


def _steps(text: str) -> dict[str, dict]:
    """The store's atom steps for a fixture map, with the old draw's rules as `held`."""
    import yaml

    from background import work_items
    atoms = [{**a, "lane": "H_harness"} for a in yaml.safe_load(text)]  # a lane with a share side
    steps, _ = work_items.items_from_maturity_map(atoms, work_items.atom_holds(atoms))
    return {i["atom"]: i for i in steps}


def test_a_step_blocked_on_an_external_act_is_held_and_its_open_twin_is_not():
    """Defect it names: the store kept a `blocked_on` only when it named another atom, so an atom
    held on a director act became pickable work at cut-over. Both legs: the hold fires on the
    external block, and does not fire on the open twin."""
    steps = _steps(_BLOCKED_BUILD + (
        "- id: OPEN_BUILD\n  lane: H\n  dial_inherited: 1\n"
        "  level_current: 0\n  level_target: 3\n  loop_stage: build\n"
    ))
    assert steps["BLOCKED_ATOM"]["held"] and "director_deploy" in steps["BLOCKED_ATOM"]["held"]
    assert not steps["OPEN_BUILD"]["held"]


def test_a_blocked_on_naming_an_atom_is_a_wait_not_a_hold():
    steps = _steps(
        "- id: A\n  lane: H\n  level_current: 0\n  level_target: 3\n  loop_stage: build\n"
        "  blocked_on: [B]\n"
        "- id: B\n  lane: H\n  level_current: 0\n  level_target: 3\n  loop_stage: build\n")
    assert not steps["A"]["held"] and steps["A"]["blocked_by"] == ["atom-b"]


def test_idle_draw_excludes_a_blocked_atom():
    supervisor.MATURITY_MAP_PATH.write_text(_BLOCKED_IDLE)
    assert supervisor._idle_discover_frame_draw() is None
    assert supervisor._idle_discover_frame_draw_concurrent(exclude_stalled=True) == []


def test_only_blocked_candidates_returns_empty_not_a_fallback_redraw():
    # THE treadmill case: the only below-target candidates are blocked -> empty, NOT re-handed.
    supervisor.MATURITY_MAP_PATH.write_text(_BLOCKED_BUILD + _BLOCKED_IDLE)
    assert supervisor._idle_discover_frame_draw_concurrent(exclude_stalled=True) == []
    assert all(s["held"] for s in _steps(_BLOCKED_BUILD + _BLOCKED_IDLE).values())


def test_clearing_blocked_on_readmits_the_atom():
    assert not _steps(_BLOCKED_BUILD.replace("  blocked_on: director_deploy\n", ""))["BLOCKED_ATOM"]["held"]


def test_helper_predicate():
    assert supervisor._is_externally_blocked({"blocked_on": "x"}) is True
    assert supervisor._is_externally_blocked({"blocked_on": ""}) is False
    assert supervisor._is_externally_blocked({}) is False

# ── Publish-gate scope (R10, 2026-07-18): DAEMON-LIFECYCLE test module ──────────
# Validates pipeline MACHINERY (process/session lifecycle, scheduling, notify transport,
# reconciliation), never a published business surface -- so it must never wedge the live
# publish. The gate runs `-m 'not operational'`. See tests/conftest.py for the marker.
import pytest  # noqa: E402,F811

pytestmark = pytest.mark.operational


_PARKED_IDLE = (
    "- id: PARKED_IDLE\n  lane: H\n  dial_inherited: 100\n"
    "  level_current: 0\n  level_target: 3\n  loop_stage: idle\n"
    '  block_reason: "PARKED 2026-10-15: waits for next week"\n'
)


def test_a_parked_atom_is_not_drawn_by_any_lane_and_an_unparked_one_is():
    """Defect it names: a row parked in its block_reason was still drawn as idle DISCOVER/FRAME
    work, and its unchanged-draw counter climbed by thousands (H45, PB4). Fires on: the park not
    read (it is drawn); and on reading every block_reason as a park (the unparked twin vanishes)."""
    supervisor.MATURITY_MAP_PATH.write_text(_PARKED_IDLE)
    assert supervisor._idle_discover_frame_draw() is None
    assert supervisor._idle_discover_frame_draw_concurrent(exclude_stalled=True) == []
    unparked = _PARKED_IDLE.replace("PARKED 2026-10-15", "measured 2026-10-15")
    supervisor.MATURITY_MAP_PATH.write_text(unparked)
    assert supervisor._idle_discover_frame_draw_concurrent(exclude_stalled=True) != []

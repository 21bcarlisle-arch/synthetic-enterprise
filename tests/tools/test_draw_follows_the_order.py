"""The draw is graded against the director's order, not only against the dials. Defect it names:
on 2026-09-04 a re-ranking changed the weights and the work did not move, and nothing measured it."""

from tools import draw_follows_the_order as d

ORDER = {"since": "2026-10-05", "steps": {
    2: {"atoms": ["a2"]}, 3: {"atoms": ["a3"]}, 5: {"atoms": ["a5", "a5b"]}}}
ATOMS = {
    "a2": {"id": "a2", "level_current": 0, "level_target": 3, "loop_stage": "build"},
    "a3": {"id": "a3", "level_current": 0, "level_target": 3, "loop_stage": "build"},
    "a5": {"id": "a5", "level_current": 0, "level_target": 3, "loop_stage": "idle",
           "block_reason": "sequencing"},
    "a5b": {"id": "a5b", "level_current": 3, "level_target": 3, "loop_stage": "build"},
}


def test_an_undrawable_step_is_named_and_a_drawable_order_reads_clean():
    """Both sides first, so a grader that never fires cannot pass: a step with no drawable atom is
    named with why, and an order whose every step can be drawn has no violation at all.

    MUTATION (must fire): skip the drawable check."""
    assert d.violations(ORDER, ATOMS, {"a2", "a3", "a5"}) == []
    [undrawable] = d.violations(ORDER, ATOMS, {"a2", "a3"})
    assert undrawable.startswith("step 5 has no drawable atom")
    assert "a5 is held or not open" in undrawable and "a5b is at target" in undrawable


def test_the_live_leg_reads_the_store_not_the_deleted_dial_draw(monkeypatch):
    """The defect: after the 1 Dec cut-over the dial draw returned nothing for the real map, so
    every step read undrawable. MUTATION (must fire): drop the eligibility rule (a held step counts)."""
    from background import work_items as wi
    atoms = [dict(a, lane="H_harness") for a in ATOMS.values()]
    steps, _ = wi.items_from_maturity_map(atoms, {"a3": "held for the test"})
    monkeypatch.setattr(wi, "map_atoms", lambda *a, **k: atoms)
    monkeypatch.setattr(wi, "knowledge_gap_items", lambda *a, **k: [])
    monkeypatch.setattr(wi, "all_items", lambda *a, **k: steps)
    assert d.live_drawable() == {"a2", "a5"}


def test_the_weekly_step_carries_the_order_check(monkeypatch):
    """A check nothing runs is not a check. MUTATION (must fire): drop the section from Monday."""
    from datetime import date

    from background import weekly_rhythm

    monkeypatch.setattr(d, "render", lambda: "ORDER-CHECKED-HERE")
    body = weekly_rhythm._step_body(weekly_rhythm.MONDAY_STEP, date(2026, 10, 12), [])
    assert "## Does the work follow the priority order" in body and "ORDER-CHECKED-HERE" in body


def test_a_whole_tree_in_a_file_scope_cannot_claim_a_commit_for_a_step():
    """C30 listed `tests` and `simulation`, so every test commit counted as step-5 work.
    MUTATION (must fire): return True from `names_a_subject`."""
    assert d.names_a_subject("tools/draw_follows_the_order.py")
    assert not d.names_a_subject("tests")

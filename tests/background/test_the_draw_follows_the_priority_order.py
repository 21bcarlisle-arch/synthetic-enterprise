"""The director's correctness stretch, as `supervisor.correctness_stretch_refusals` and
`correctness_stretch_feature_share` read it (`background/delivery_lane.py` calls both).

The tests that the map's BUILD draw followed the priority order went with that draw, deleted after
the 1 Dec cut-over: the item store picks by share row (`work_items.next_item`), and
`tools/draw_follows_the_order.py` grades each step of the order against the store.
"""

from __future__ import annotations

import pytest

from background import supervisor

_ORDER = """\
steps:
  2: {name: billing, atoms: [S2_billing]}
  6: {name: forward simulation, atoms: [S6_forward]}
  7: {name: nps, atoms: [S7_nps]}
"""


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(supervisor, "PRIORITY_ORDER_PATH", tmp_path / "priority_order.yaml")
    (tmp_path / "priority_order.yaml").write_text(_ORDER)
    return tmp_path


_STRETCH = ("correctness_stretch: {ruling: THE_RULING.md, ahead_of_steps: [6, 7]%s}\n" + _ORDER)


def test_the_refusal_names_the_ruling(world):
    (world / "priority_order.yaml").write_text(_STRETCH % "")
    why = supervisor.correctness_stretch_refusals()
    assert set(why) == {"S6_forward", "S7_nps"}
    assert "THE_RULING.md" in why["S6_forward"] and "step 6" in why["S6_forward"]


def test_the_live_stretch_is_read_as_written():
    """Keyed to the property, not today's answer: while the live file carries a stretch, the
    reader either refuses its held steps' atoms or sees its exit recorded -- never a silent
    fail-open on a shape it cannot parse."""
    import yaml
    live = yaml.safe_load(supervisor.PRIORITY_ORDER_PATH.read_text(encoding="utf-8")) or {}
    stretch = live.get("correctness_stretch")
    if not stretch:
        pytest.skip("no correctness stretch in the live priority order")
    steps = set(stretch.get("ahead_of_steps") or [])
    held = {aid for k, v in (live.get("steps") or {}).items() if int(k) in steps
            for aid in (v or {}).get("atoms") or []} | set(stretch.get("holds") or {})
    assert stretch.get("exit_met") or set(supervisor.correctness_stretch_refusals()) == held


def test_the_feature_share_is_read_and_an_unreadable_one_fails_closed(world):
    """MUTATION (must fire): fail the share open to 1.0 on an unreadable value."""
    order = world / "priority_order.yaml"
    order.write_text(_STRETCH % ", feature_share: 0.33")
    assert supervisor.correctness_stretch_feature_share() == pytest.approx(0.33)
    order.write_text(_STRETCH % ", feature_share: oops")
    assert supervisor.correctness_stretch_feature_share() == 0.0

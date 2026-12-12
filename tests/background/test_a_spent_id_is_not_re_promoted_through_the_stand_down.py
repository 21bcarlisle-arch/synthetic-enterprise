"""A spent id must not come back through the stand-down, whichever door spent it.

`ep5-is-the-arm-gain-a-dropped-premium` (46a013727, c0a13ff83): delivered, its `--release` held
on a DO NOT DRAW BEFORE file, removed with `seat_continuation --drop`, and re-promoted from the same
focus row by the next stand-down -- a third draw of finished work. A deletion is the one state
`seat_executor._promote_to_handoff` reads as "not yet handed over".

The control drives the real route: promote, held release, drop, stand-down, draw. The partition
leg asserts the promotion CAN still happen once the seat re-orients, so a guard that refuses
everything fails here too.

MUTATIONS RUN (2026-12-12):
  * `drop` restored to a plain deletion -> the held-release leg reds (the stand-down promotes);
  * the premise-spent tombstone removed from `retire` -> the never-promoted leg reds.
"""
from __future__ import annotations

import pytest

from background import delivery_lane, seat_continuation, seat_executor

ORIENTATION = "2026-12-12T00:24:59+00:00"
LATER = "2026-12-12T03:24:59+00:00"
ROW = {"id": "a-spent-focus-row",
       "what": "DO NOT DRAW BEFORE /var/tmp/se-no-such-run/pair_done.txt EXISTS. Grade it.",
       "why": "w"}


@pytest.fixture
def store(tmp_path, monkeypatch):
    path = tmp_path / "continuations.json"
    monkeypatch.setattr(seat_continuation, "STORE", path)
    monkeypatch.setattr(delivery_lane.direction_mod, "unreachable_focus",
                        lambda *a, **k: [dict(ROW)])
    monkeypatch.setattr(delivery_lane, "focus_tombstone_refusal", lambda *a, **k: None)
    monkeypatch.setattr(delivery_lane, "current_orientation", lambda *a, **k: ORIENTATION)
    return path


def _offered() -> bool:
    return ROW["id"] in [i["id"] for i in seat_continuation.live()] \
        and ROW["id"] not in delivery_lane._retired_ids()


def test_a_held_release_then_drop_is_not_re_promoted_until_the_seat_re_orients(store, monkeypatch):
    promoted, why = seat_executor._promote_to_handoff(ROW["id"])
    assert promoted, why
    # The release is HELD: the gate file it names does not exist, so it stays offered.
    assert delivery_lane.retire_continuation(ROW["id"]) is False
    assert _offered()

    assert seat_continuation.drop(ROW["id"]) is True
    promoted, why = seat_executor._promote_to_handoff(ROW["id"])
    assert not promoted and "RETIRED" in why, why
    assert not _offered()

    # PARTITION: the seat oriented again and still names it -> it can come back.
    monkeypatch.setattr(delivery_lane, "current_orientation", lambda *a, **k: LATER)
    promoted, why = seat_executor._promote_to_handoff(ROW["id"])
    assert promoted, why
    assert _offered()


def test_a_spent_premise_on_a_never_promoted_row_blocks_the_promotion(store):
    seat_continuation.retire(ROW["id"], orientation=ORIENTATION,
                             premise_spent={"commit": "c0a13ff83", "reason": "r"})
    promoted, why = seat_executor._promote_to_handoff(ROW["id"])
    assert not promoted and "RETIRED" in why, why
    assert not _offered()


def test_drop_keeps_an_existing_retirement_and_its_orientation(store):
    seat_continuation.retire_focus_row(ROW["id"], orientation="first")
    assert seat_continuation.drop(ROW["id"]) is False
    assert seat_continuation.retirement_orientation(ROW["id"]) == "first"

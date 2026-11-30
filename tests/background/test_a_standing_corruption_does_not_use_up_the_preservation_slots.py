"""A standing corruption re-preserved every cycle must not use up the slots a later one needs.

THE DEFECT, item 1 of
`docs/staging/done/WORKER_FINDING_A_BLIND_READING_REVIEWER_FOUND_THREE_DEFECTS_LIVE_AT_HEAD_2026-10-17.md`:
`launch_liveness.check` calls `preserve_unreadable(keep_original=True)` on every deadman cycle
(300 s). It counted the same bytes as a new loss each time, so it filled all `MAX_PRESERVED_COPIES`
slots in about 50 minutes. From then on `check()` reported `preserved=None` with ten copies on disk,
and a DIFFERENT later corruption was lost with no copy kept.

The second test is the half that matters: it proves the slots are still there for NEW bytes. A
dedupe that returned the first copy for everything would pass the first test and lose that one.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from background import episode_prior
from background import launch_liveness as ll


def _no_probe(*a, **k):
    raise AssertionError("an unreadable register must not be probed")


def _sidecars(room: Path) -> list[Path]:
    return sorted(room.glob(".launch_records.json.unreadable*"))


def test_twelve_deadman_cycles_over_one_corruption_keep_one_copy_and_name_it(tmp_path):
    register = tmp_path / ".launch_records.json"
    register.write_text('[{"job": "longjob-A", "claim": "li', encoding="utf-8")
    named = []
    for _ in range(12):
        with pytest.raises(ll.RegisterUnreadable) as raised:
            ll.check(path=register, probe=_no_probe)
        named.append(raised.value.preserved)
    assert None not in named, f"a cycle reported the bytes as lost while a copy held them: {named}"
    assert set(named) == {".launch_records.json.unreadable"}
    assert len(_sidecars(tmp_path)) == 1
    assert register.exists(), "keep_original must leave the register in place"


def test_a_later_DIFFERENT_corruption_still_gets_its_own_copy(tmp_path):
    register = tmp_path / ".launch_records.json"
    register.write_text("first corruption", encoding="utf-8")
    for _ in range(episode_prior.MAX_PRESERVED_COPIES + 2):
        episode_prior.preserve_unreadable(register, keep_original=True)
    register.write_text("second corruption", encoding="utf-8")
    second = episode_prior.preserve_unreadable(register, keep_original=True)
    assert second is not None, "the slots were spent on repeats of the first corruption"
    assert (tmp_path / second).read_text() == "second corruption"
    assert (tmp_path / ".launch_records.json.unreadable").read_text() == "first corruption"


def test_moving_bytes_already_kept_removes_the_source_and_names_the_copy(tmp_path):
    state = tmp_path / "seen.json"
    state.write_text("garbage", encoding="utf-8")
    first = episode_prior.preserve_unreadable(state)
    state.write_text("garbage", encoding="utf-8")
    again = episode_prior.preserve_unreadable(state)
    assert again == first
    assert not state.exists(), "a move must still clear the path for the rebuild"

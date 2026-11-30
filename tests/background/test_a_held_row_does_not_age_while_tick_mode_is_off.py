"""A HELD ROW WHOSE FILE IS ON DISK DOES NOT EXPIRE WHILE TICK MODE IS OFF.

30 Nov: tick mode was `off` for 61 h from Fri 27 Nov. `s2-gasq-read-the-off-rerun-determinism`
was held on a re-run's output; the file landed two hours into the pause, the row's six hours ran
out while nothing could draw it, and Monday's restart found it in `expired()` with every input on
disk. A pause the director asks for must not silently cancel the work it paused: the offer window
now counts RUNNING time only (`seat_continuation._running_age`, read from
`tick_mode.off_seconds` over the mode history).

Mutation: in `seat_continuation._age`, return `at - _window_opens(item, at)` (wall clock) -- the
paused row lands in `expired()` and the first assertion reds. In `tick_mode.off_seconds`, drop the
clip at the next record's `set_at` -- an `off` lifted early by `normal` keeps counting as paused
and `test_an_off_lifted_early_stops_pausing_the_clock` reds. Both fired, 2026-11-30.
"""
from __future__ import annotations

import json
import os
import time

import pytest

from background import seat_continuation as sc
from background import tick_mode

H = 3600


def _history(path, *recs):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")


def _held_row(tmp_path, name, written, landed):
    out = tmp_path / f"{name}.json"
    out.write_text("{}", encoding="utf-8")
    os.utime(out, (landed, landed))
    sc.hand_off(name, what=f"DO NOT DRAW BEFORE {out} EXISTS. Read it.", why="w",
                done_means="d", now=written)


def test_a_held_row_with_its_file_present_survives_a_long_off(tmp_path, monkeypatch):
    monkeypatch.setattr(sc, "STORE", tmp_path / "continuations.json")
    now = time.time()
    # The real shape: written before the pause, file lands inside it, pause ends 3 h ago.
    _history(tick_mode.HISTORY_FILE,
             {"mode": "off", "set_at": now - 63.5 * H, "until": now - 3 * H, "then": "normal"})
    _held_row(tmp_path, "paused", written=now - 64 * H, landed=now - 61.5 * H)

    live = {i["id"] for i in sc.live(now)}
    gone = {i["id"] for i in sc.expired(now)}
    assert "paused" in live and "paused" not in gone, (
        "a held row whose file landed during tick-mode off expired while nothing could draw it")


def test_the_window_still_closes_on_running_time(tmp_path, monkeypatch):
    """The partition: the expiry branch must still be takeable, or the fix is 'never expire'."""
    monkeypatch.setattr(sc, "STORE", tmp_path / "continuations.json")
    now = time.time()
    _history(tick_mode.HISTORY_FILE,
             {"mode": "off", "set_at": now - 63.5 * H, "until": now - 3 * H, "then": "normal"})
    _held_row(tmp_path, "paused", written=now - 64 * H, landed=now - 61.5 * H)
    # opened 79 h ago, 16 h of it before the pause: a pause defers expiry, it does not revive
    _held_row(tmp_path, "unpaused", written=now - 80 * H, landed=now - 79 * H)

    live = {i["id"] for i in sc.live(now)}
    gone = {i["id"] for i in sc.expired(now)}
    assert "paused" in live
    assert "unpaused" in gone, "18.5 running hours past its file must still expire"


def test_an_off_lifted_early_stops_pausing_the_clock(tmp_path, monkeypatch):
    monkeypatch.setattr(sc, "STORE", tmp_path / "continuations.json")
    now = time.time()
    # `off` with no expiry, lifted by `normal` an hour later: one paused hour, not thirty.
    _history(tick_mode.HISTORY_FILE,
             {"mode": "off", "set_at": now - 30 * H, "until": None, "then": "normal"},
             {"mode": "normal", "set_at": now - 29 * H, "until": None, "then": "normal"})
    _held_row(tmp_path, "early-lift", written=now - 31 * H, landed=now - 31 * H)
    assert "early-lift" in {i["id"] for i in sc.expired(now)}, (
        "an off lifted after 1 h must pause the clock for 1 h, not 30")


def test_a_row_passed_as_now_is_refused_by_name(tmp_path, monkeypatch):
    """30 Nov: `expired(row)` raised `dict - int`, which read as a bug in `expiry_reason`."""
    monkeypatch.setattr(sc, "STORE", tmp_path / "continuations.json")
    row = sc.hand_off("r", what="x", why="w", done_means="d")
    assert sc.expiry_reason(row) == "window closed"
    with pytest.raises(TypeError, match="expiry_reason"):
        sc.expired(row)

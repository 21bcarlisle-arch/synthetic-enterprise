"""A turn whose landing unit is still running when it ends reads LANDING IN FLIGHT, and is settled
when the unit exits.

Evidence: in the week to 2 Dec, 503 of the 900 minutes spent by ten timed-out turns were spent
following their own landing unit, four of them after setting `SE_LANDED_SIGNAL`
(docs/staging/SEAT_FINDING_THE_NO_WAITING_CHARTER_STOPPED_BOOK_WAITS_BUT_TICKS_STILL_TIME_OUT_
WAITING_ON_THEIR_OWN_LANDING_2026-11-25.md). `bounded_landing.hand_off` now returns once the unit
runs; without the executor's in-flight branch every such turn would log LANDED NOTHING and be
re-offered while its own landing gates.
"""
from __future__ import annotations

import json
import time

from background import bounded_landing as bl
from background import seat_executor

# The `turn` fixture drives a real run_once to the spawn with every shared write redirected.
from tests.background.test_an_exit_code_is_not_a_landing import turn  # noqa: F401


def _record(work_id="the-item", unit="longjob-land-live", at=None):
    return {"unit": unit, "work_id": work_id, "signal": "/var/tmp/s.sha",
            "detached_at": time.time() + 5 if at is None else at}


def test_the_in_flight_branch_CAN_be_taken_and_only_for_this_turns_live_unit():
    """Asserted reachable before asserting what it does: a live unit, detached during this turn,
    for this claim, is found; each of the three conditions alone removes it.

    MUTATION (must fire): drop the `running(...)` term (the dead row is found), the `since`
    comparison (the earlier row), or the `work_id` match (the other claim's row)."""
    live = {"longjob-land-live"}
    since = time.time()

    def find(rec):
        return seat_executor.landing_in_flight("the-item", since, records=[rec],
                                               running=lambda u: u in live)

    assert find(_record())["unit"] == "longjob-land-live"
    assert find(_record(unit="longjob-land-dead")) is None
    assert find(_record(at=since - 60)) is None
    assert find(_record(work_id="another-item")) is None


def test_a_turn_ending_with_its_landing_running_is_IN_FLIGHT_and_keeps_its_claim(turn, monkeypatch):  # noqa: F811,E501
    """The end-of-turn accounting reads a live bound unit as in flight, not LANDED NOTHING, holds
    the claim, and records the turn; when the unit exits, the next run settles it with the ordinary
    verdict and hands the claim back.

    MUTATION (must fire): remove the in-flight branch in `run_once` (the detail is LANDED
    NOTHING), hand the claim back on it (the claim is gone), or let `settle_landing_in_flight`
    settle a running unit (the record is consumed while the unit runs)."""
    unit_live = {"longjob-land-live": True}
    monkeypatch.setattr("background.launch_long_job.name_is_held",
                        lambda u, **k: unit_live.get(u, False))
    monkeypatch.setattr(seat_executor, "bound_landing", lambda wid: (0.0, []))

    def detach_during_the_turn(cmd, **kwargs):
        import subprocess
        if cmd[:2] == ["git", "rev-parse"]:
            return subprocess.CompletedProcess(cmd, 0, stdout="basesha0000\n", stderr="")
        bl.in_flight_record("longjob-land-live").write_text(json.dumps(_record()))
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(seat_executor.subprocess, "run", detach_during_the_turn)
    ran, detail = seat_executor.run_once()

    assert ran is True and detail.startswith("LANDING IN FLIGHT: the-item in longjob-land-live")
    assert "LANDED NOTHING" not in turn.log()
    assert seat_executor._still_claimed("the-item"), "the claim was handed back under its landing"
    pending = json.loads(seat_executor.in_flight_file().read_text())
    assert pending["work_id"] == "the-item" and pending["unit"] == "longjob-land-live"

    # Still running: nothing is settled.
    assert seat_executor.settle_landing_in_flight() is None
    assert seat_executor.in_flight_file().exists()

    # The unit exits having landed and bound its paths: the turn is FINISHED, the claim released.
    unit_live["longjob-land-live"] = False
    monkeypatch.setattr(seat_executor, "bound_landing",
                        lambda wid: (time.time() + 30, ["background/x.py"]))
    monkeypatch.setattr(seat_executor, "shared_tree_changes_since",
                        lambda base: ({"background/x.py"}, ""))
    settled = seat_executor.settle_landing_in_flight()
    assert settled and "landing settled after longjob-land-live exited" in settled
    assert "moved on the shared tree" in settled
    assert "FINISHED the-item" in turn.log()
    assert not seat_executor.in_flight_file().exists()
    assert not seat_executor._still_claimed("the-item")


def test_a_released_turn_whose_unit_landed_is_read_from_the_units_signal(tmp_path, monkeypatch):
    """A turn that detached and then released its claim leaves the unit nothing to bind to; its
    landed signal, written after the turn started and naming a commit whose paths moved, is the
    landing. A signal older than the turn, or a commit that did not move, is not.

    MUTATION (must fire): drop the mtime-vs-started term (the stale signal reads as landed), or the
    overlap test (the unmoved commit reads as landed), or the `_signal_moved` call in
    `settle_landing_in_flight` (the fresh signal reads as LANDED NOTHING)."""
    import os
    import subprocess

    sig = tmp_path / "se-landed-the-item.sha"
    sig.write_text("abc1234def\n")
    started = time.time() - 600

    def git(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout="background/x.py\n", stderr="")

    monkeypatch.setattr(seat_executor.subprocess, "run", git)
    monkeypatch.setattr(seat_executor, "shared_tree_changes_since",
                        lambda base: ({"background/x.py"}, ""))
    rec = {"signal": str(sig), "started": started, "base": "b0"}
    moved, why = seat_executor._signal_moved(rec, "unbound")
    assert moved and "abc1234de" in why, "the branch must be takeable"

    os.utime(sig, (started - 60, started - 60))
    assert seat_executor._signal_moved(rec, "unbound") == (False, "unbound")
    os.utime(sig, None)
    monkeypatch.setattr(seat_executor, "shared_tree_changes_since", lambda base: ({"other.py"}, ""))
    assert seat_executor._signal_moved(rec, "unbound") == (False, "unbound")

    # Through the settle path: no binding, a fresh signal, the unit exited -> FINISHED.
    monkeypatch.setattr(seat_executor, "shared_tree_changes_since",
                        lambda base: ({"background/x.py"}, ""))
    monkeypatch.setattr(seat_executor, "bound_landing", lambda wid: (0.0, []))
    monkeypatch.setattr(seat_executor, "in_flight_file", lambda: tmp_path / "flight.json")
    monkeypatch.setattr(seat_executor, "LOG_FILE", tmp_path / "log.md")
    monkeypatch.setattr(seat_executor, "_hand_back", lambda wid, at: None)
    concluded = []
    monkeypatch.setattr(seat_executor, "_conclude",
                        lambda wid, base, st, how, rel, moved, why: concluded.append(moved) or (True, why))
    (tmp_path / "flight.json").write_text(json.dumps(
        {"work_id": "the-item", "unit": "u", "how": "rc=0", **rec}))
    seat_executor.settle_landing_in_flight(running=lambda u: False)
    assert concluded == [True]

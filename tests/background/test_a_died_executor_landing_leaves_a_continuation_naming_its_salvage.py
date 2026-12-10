"""A landing the executor detached that exits without reaching origin leaves a continuation naming
the salvage commit that holds its work, written before the worktree is reset.

Evidence: three finished builds in fourteen hours (25d8b7aa13, 062ccde313, 47899894d7) died at a
gate and were reset into salvage on no remote ref. On 10 Dec `longjob-land-se-seat-executor-
1796891722` was refused at the stale-copy gate on one path; the settle logged LANDED NOTHING at
08:56 and the next turn's reset salvaged the build as 47899894d7 at 09:16, and only a seat reading
the log connected the two.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from background import bounded_landing as bl
from background import seat_executor

UNIT = "longjob-land-se-seat-executor-1796891722"
LANDED = ["saas/reporting/annual_report.py", "tests/saas/reporting/test_the_held_back_grade_door.py"]
# The 10 Dec log, trimmed to the lines the parse reads.
LOG = """[landing-gate-lock] acquired after 905 s; the gate's clock starts now
[surgical-land] REFUSED:
[stale-copy] ❌ COMMIT REFUSED -- 1 path(s) would revert work that has already landed.

  saas/reporting/annual_report.py  [strict_symbol_subset]
      would DELETE 1 name(s) HEAD has, and adds none:

[surgical-land] saas/reporting/annual_report.py carries 3 separate hunks against HEAD.
[surgical-land] tests/saas/reporting/test_the_held_back_grade_door.py carries 2 separate hunks against HEAD. If any
"""


@pytest.fixture
def died(tmp_path, monkeypatch):
    """A dead landing unit with today's log and argv, every store redirected under tmp_path."""
    monkeypatch.setenv(bl.IN_FLIGHT_DIR_ENV, str(tmp_path))
    logged = []
    monkeypatch.setattr(seat_executor, "log", logged.append)
    log = tmp_path / f"{UNIT}.log"
    log.write_text(LOG, encoding="utf-8")
    bl.in_flight_record(UNIT).write_text(json.dumps({"unit": UNIT, "log": str(log)}))
    real_path = Path

    def path(p, *a):  # the argv file lives at a fixed /var/tmp name; redirect only that one
        if str(p).endswith(f"{UNIT}.argv.json"):
            return tmp_path / f"{UNIT}.argv.json"
        return real_path(p, *a)
    (tmp_path / f"{UNIT}.argv.json").write_text(json.dumps(["-m", "msg\n\nbody", *LANDED]))
    monkeypatch.setattr(seat_executor, "Path", path)
    seat_executor.in_flight_file().write_text(json.dumps({
        "work_id": "ep1-expert-hour-on-the-published-table", "base": "a201a2f10", "started": 0,
        "claimed_at": 0, "how": "rc=0", "tick_released": False, "unit": UNIT, "signal": ""}))
    for name in ("_hand_back", "_conclude"):
        monkeypatch.setattr(seat_executor, name, lambda *a, **k: (True, "settled"))
    return logged


def test_the_refusal_names_the_refused_path_and_not_the_advice_after_it():
    """MUTATION (must fire): match any line naming a landed path (the door test the hunk advice
    names is counted as refused), or drop the next-line join (the verdict is lost)."""
    line, refused = seat_executor.refusal_of(LOG, LANDED)
    assert "COMMIT REFUSED -- 1 path(s) would revert" in line
    assert refused == ["saas/reporting/annual_report.py"]
    assert seat_executor.refusal_of("killed\n", LANDED)[0].startswith("no REFUSED line")


def test_a_died_landing_whose_salvage_no_continuation_names_fails(died, monkeypatch):
    """The whole path, on today's case: the settle of a dead unit that did not move queues it, and
    the reset's salvage of 47899894d7 writes the continuation naming it BEFORE the reset runs.

    Reachability first: a landing that MOVED queues nothing (the branch is not taken always).
    MUTATION (must fire): drop `record_died_landing` from the settle, drop
    `continue_died_landings` from `ensure_worktree`, or call it after the reset."""
    monkeypatch.setattr(seat_executor, "subject_moved", lambda *a: (True, "moved"))
    seat_executor.settle_landing_in_flight(running=lambda u: False)
    assert not seat_executor.died_landings_file().exists(), "a landed unit was queued as died"

    seat_executor.in_flight_file().write_text(json.dumps({
        "work_id": "ep1-expert-hour-on-the-published-table", "base": "a201a2f10", "started": 0,
        "unit": UNIT, "signal": ""}))
    monkeypatch.setattr(seat_executor, "subject_moved", lambda *a: (False, "nothing bound"))
    seat_executor.settle_landing_in_flight(running=lambda u: False)
    assert seat_executor.died_landings_file().exists()

    order, rows = [], []
    tree = seat_executor.died_landings_file().parent / "wt"
    (tree / ".git").mkdir(parents=True)
    monkeypatch.setattr(seat_executor, "WORKTREE", tree)
    monkeypatch.setattr(seat_executor, "salvage_worktree",
                        lambda wt: order.append("salvage") or {"action": "SALVAGED",
                                                               "sha": "47899894d7"})
    monkeypatch.setattr(seat_executor, "drop_a_shadowing_ledger", lambda t: None)
    monkeypatch.setattr(seat_executor.subprocess, "run", lambda cmd, **k: order.append(cmd[1])
                        or subprocess.CompletedProcess(cmd, 0, stdout="", stderr=""))
    monkeypatch.setattr("background.seat_continuation.hand_off",
                        lambda *a, **k: order.append("hand_off") or rows.append(a))
    seat_executor.ensure_worktree("dec483976")

    assert rows, "a died landing was reset into salvage and no continuation names it"
    wid, what, _why, done = rows[0]
    assert wid == "ep1-expert-hour-on-the-published-table-lands-from-47899894d7"
    assert what.startswith("land from salvage 47899894d7; do not rebuild")
    assert UNIT in what and "saas/reporting/annual_report.py" in what and "COMMIT REFUSED" in what
    assert "47899894d7" in done
    assert order.index("hand_off") < order.index("reset"), "the row was written after the reset"
    assert not seat_executor.died_landings_file().exists(), "the queue was not consumed"


def test_a_head_a_sweep_already_salvaged_is_named_when_this_salvage_is_a_noop(tmp_path):
    """`fork_salvage`'s sweep can commit the tree before the reset does; then the reset's salvage is
    a NOOP and the salvage is the HEAD. MUTATION (must fire): name only a SALVAGED result."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=tmp_path, capture_output=True, text=True, check=True)
    git("init", "-q")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "base")
    assert seat_executor._salvage_sha({"action": "NOOP"}, tmp_path) is None
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m",
        "SALVAGE(auto): preserve this fork's uncommitted work")
    head = git("rev-parse", "--short", "HEAD").stdout.strip()
    assert seat_executor._salvage_sha({"action": "NOOP"}, tmp_path) == head

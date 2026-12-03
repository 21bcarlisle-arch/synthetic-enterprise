"""A queued long job's --holds tree is git-locked while it waits, so salvage cannot move it.

Defect (3 Dec, SEAT_FINDING_A_QUEUED_LONG_JOBS_HELD_WORKTREE_IS_UNPROTECTED_UNTIL_IT_STARTS): a
waiting job writes no liveness record, so its holds were invisible to `worktree_is_live`, and
`fork_salvage` committed into two queued re-grades' trees. The hand repair discarded rankq's pinned
uncommitted patch and its run died at the pin check. Mutation: delete the `lock_held_trees` call in
`main` and `test_queueing_a_job_keeps_salvage_out_of_its_tree` goes red.
"""
import subprocess

import pytest

from background import fork_salvage
from background import launch_long_job as llj


def _git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                          text=True).stdout.strip()


@pytest.fixture
def scratch(tmp_path, monkeypatch):
    main, tree = tmp_path / "main", tmp_path / "held-wt"
    main.mkdir()
    _git("init", "-q", "-b", "trunk", cwd=main)
    _git("config", "user.email", "t@t", cwd=main)
    _git("config", "user.name", "t", cwd=main)
    (main / "pinned.py").write_text("x = 1\n")
    _git("add", "pinned.py", cwd=main)
    _git("commit", "-q", "-m", "base", cwd=main)
    _git("worktree", "add", "-q", "--detach", str(tree), cwd=main)
    (tree / "pinned.py").write_text("x = 2  # the pinned patch, uncommitted\n")
    monkeypatch.setattr(fork_salvage, "PROJECT_DIR", main)
    # Only the lock may protect the tree here: no live process, no liveness record.
    monkeypatch.setattr(fork_salvage, "_is_a_live_writers_worktree", lambda path: False)
    return main, tree


def _state(tree):
    return _git("rev-parse", "HEAD", cwd=tree), _git("diff", cwd=tree)


def _queue(job, tree, monkeypatch):
    def no_room(*a, **k):
        raise llj.NoRoom("no room yet (test)")
    monkeypatch.setattr(llj, "launch", no_room)
    monkeypatch.setattr(llj, "hand_off_queue", lambda argv, job, **k: llj.queue_unit_name(job))
    rc = llj.main(["--job", job, "--artefact", "/tmp/never", "--peak-mb", "1", "--detach",
                   "--holds", str(tree), "--", "true"])
    assert rc == 0


def test_salvage_can_reach_an_unlocked_held_tree(scratch):
    """The control's own partition: with nothing queued, salvage DOES move this tree."""
    _, tree = scratch
    before = _state(tree)
    summary = fork_salvage.salvage_all()
    assert summary["salvaged"] == 1
    assert _state(tree) != before


def test_queueing_a_job_keeps_salvage_out_of_its_tree(scratch, monkeypatch):
    _, tree = scratch
    before = _state(tree)
    _queue("rankq regrade", tree, monkeypatch)
    assert llj.worktree_lock_reason(tree) == llj.hold_reason("rankq regrade")
    summary = fork_salvage.salvage_all()
    assert summary["salvaged"] == 0 and summary["skipped_locked"] == 1
    assert _state(tree) == before


def test_the_release_is_the_jobs_own_and_waits_for_a_started_job(scratch, monkeypatch):
    _, tree = scratch
    _queue("rankq regrade", tree, monkeypatch)
    # The queue unit exits the moment the job starts: the job unit then owns the lock.
    assert llj.release_held_trees("rankq regrade", [tree], unless_live="longjob-rankq-regrade",
                                  held=lambda unit, **k: True) == []
    assert llj.worktree_lock_reason(tree) is not None
    # Another job's release never touches it.
    assert llj.release_held_trees("ep1 a4", [tree]) == []
    # The job's own exit does, whatever its result.
    assert llj.main([llj.RELEASE_HOLDS_FLAG, "rankq regrade", "--", str(tree)]) == 0
    assert llj.worktree_lock_reason(tree) is None


def test_a_hand_lock_is_left_as_found(scratch, monkeypatch):
    main, tree = scratch
    _git("worktree", "lock", "--reason", "seat: pinned by hand", str(tree), cwd=main)
    _queue("rankq regrade", tree, monkeypatch)
    llj.release_held_trees("rankq regrade", [tree])
    assert llj.worktree_lock_reason(tree) == "seat: pinned by hand"


def test_both_units_carry_the_release():
    job_argv = llj.systemd_run_argv("longjob-x", ["true"], workdir="/tmp", log="/tmp/l",
                                    description="d", stop_post=[llj.release_stop_post("x", ["/a"])])
    queue_line = llj.release_stop_post("x", ["/a"], unless_live="longjob-x")
    assert any(a.startswith("--property=ExecStopPost=-") and llj.RELEASE_HOLDS_FLAG in a
               for a in job_argv)
    assert "--unless-live longjob-x -- /a" in queue_line

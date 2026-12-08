"""Salvage never commits into a tree a launch record holds, never stages a symlink, and still
salvages the unlocked, unheld, dirty tree beside them.

Defects named: 6c1b045f4 committed `SALVAGE(auto)` into /var/tmp/p1book-wt, a pinned run tree, and
killed the thesis test's relaunch; 7a8aea435 committed the `sim/cache` symlink, which rode to main
and broke the trunk; and a locked tree was dropped by `scan_worktrees` as "live" before the skip
could be named, so the log read "of 3 worktrees" over 180 pinned ones. The free-tree test is the
partition's other leg: a guard that refused every tree would pass the rest alone.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from background import fork_salvage


def _git(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, check=False)


def _ident(path: Path) -> None:
    for k, v in (("user.email", "salvage-test@example.invalid"), ("user.name", "Salvage Test"),
                 ("commit.gpgsign", "false")):
        _git("config", k, v, cwd=path)


@pytest.fixture
def trees(tmp_path, monkeypatch):
    main = tmp_path / "repo"
    main.mkdir()
    _git("init", "-b", "main", cwd=main)
    _ident(main)
    (main / "seed.txt").write_text("seed\n")
    _git("add", "-A", cwd=main)
    _git("commit", "--no-verify", "-m", "seed", cwd=main)
    out = {}
    for name in ("held", "locked", "free"):
        wt = tmp_path / f"run-{name}"
        _git("worktree", "add", "--detach", str(wt), cwd=main)
        _ident(wt)
        (wt / "seed.txt").write_text(f"ported {name}\n")
        (wt / "untracked.txt").write_text("work\n")
        out[name] = wt
    os.symlink(str(tmp_path), out["free"] / "cache")          # the sim/cache shape
    _git("worktree", "lock", "--reason", "pinned book", str(out["locked"]), cwd=main)
    monkeypatch.setattr(fork_salvage, "PROJECT_DIR", main)
    monkeypatch.setattr(fork_salvage, "LOG_PATH", tmp_path / "fork-salvage-log.md")
    # As the real `worktree_is_live` answers: a lock reads as a live writer. No unit is running.
    locked_path = out["locked"].resolve()
    monkeypatch.setattr(fork_salvage, "_is_a_live_writers_worktree",
                        lambda p: Path(p).resolve() == locked_path)
    out["records"] = [{"job": "p1-book-pair", "claim": "live", "settled_at": None,
                       "holds": [str(out["held"])]},
                      {"job": "old-pair", "claim": "finished", "settled_at": "2026-12-01T00:00:00Z",
                       "holds": [str(out["free"])]}]
    return out


def _state(wt: Path) -> tuple[str, str]:
    return (_git("rev-parse", "HEAD", cwd=wt).stdout,
            _git("status", "--porcelain", "--untracked-files=all", cwd=wt).stdout)


def _run(trees):
    return fork_salvage.salvage_all(held=fork_salvage.launch_holds(trees["records"]))


def test_a_tree_a_live_launch_record_holds_keeps_its_head_with_no_unit_running(trees):
    before = _state(trees["held"])
    summary = _run(trees)
    assert _state(trees["held"]) == before
    report = fork_salvage.format_report(summary)
    assert "p1-book-pair" in report and trees["held"].name in report


def test_a_locked_tree_survives_the_scan_and_is_named_in_the_log(trees):
    before = _state(trees["locked"])
    summary = _run(trees)
    assert _state(trees["locked"]) == before
    assert "pinned book" in fork_salvage.format_report(summary)


def test_the_free_tree_is_still_salvaged_but_its_symlink_is_not(trees):
    head = _state(trees["free"])[0]
    summary = _run(trees)
    assert [Path(r["path"]).resolve() for r in summary["results"] if r["action"] == "SALVAGED"] \
        == [trees["free"].resolve()]                     # a SETTLED record's hold has lapsed
    assert _state(trees["free"])[0] != head
    committed = _git("ls-tree", "-r", "--name-only", "HEAD", cwd=trees["free"]).stdout.split()
    assert "untracked.txt" in committed and "cache" not in committed
    assert "cache" in fork_salvage.format_report(summary)

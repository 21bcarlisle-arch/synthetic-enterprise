"""Two appends at one end of a note cross the advance; any other conflict still holds (2026-12-01).

THE DEFECT (worker finding, 2026-10-19). A lane appended a section to a staging note in the shared
tree; the seat appended a paragraph to the same note on origin. `git merge-file` calls two additions
at one EOF a conflict, `_carry_plan` refuses every conflict, and that one note held the shared
tree's fast-forward for five hours.

WHAT EACH LEG WOULD CATCH:

  * `test_the_partition` leg 1 (both only append) -- MUTATION: delete the
    `_both_sides_only_append` call in `_merge_onto_origin` -> held as a conflict, reds.
  * leg 2 (origin appends, the lane rewrites a HEAD line AND appends) -- MUTATION: drop
    `local.startswith(base)` -> the lane's rewrite is carried as a garbled tail, reds.
  * leg 3 (origin rewrites the line the lane appended after) -- MUTATION: drop
    `theirs.startswith(base)` -> carried, though where the lane's tail belongs is now a judgement.
  * leg 4 (both rewrite one mid-file line) -- the existing conflict hold, unchanged.
  * leg 5 (origin's tail ends mid-line) -- MUTATION: drop the newline guard -> the lane's first
    line is spliced onto origin's last, carried, reds.
"""
from __future__ import annotations

import contextlib
import subprocess
from pathlib import Path

import pytest

from background import origin_reconcile as orc

_NOTE = "docs/staging/A_NOTE_BOTH_SIDES_APPEND_TO.md"
_LINES = "".join("line {}\n".format(i) for i in range(1, 21))


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True,
                          text=True).stdout.strip()


def _put(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text)


def _world(tmp: Path, origin_text: str) -> tuple[Path, Path]:
    origin = tmp / "origin.git"
    _git(tmp, "init", "-q", "--bare", "-b", "main", str(origin))
    seed = tmp / "seed"
    _git(tmp, "clone", "-q", str(origin), str(seed))
    _git(seed, "checkout", "-q", "-b", "main")
    _put(seed, _NOTE, _LINES)
    _git(seed, "add", _NOTE)
    _git(seed, "commit", "-q", "-m", "base")
    _git(seed, "push", "-q", "origin", "HEAD:main")
    shared = tmp / "shared"
    _git(tmp, "clone", "-q", "-b", "main", str(origin), str(shared))
    _put(seed, _NOTE, origin_text)
    _git(seed, "commit", "-q", "-am", "origin")
    _git(seed, "push", "-q", "origin", "HEAD:main")
    return seed, shared


def _advance(shared: Path) -> dict:
    refuse = lambda _project, paths: {p: (False, "fixture: no reader") for p in paths}  # noqa: E731
    _git(shared, "fetch", "-q", "origin")
    return orc.advance_shared_tree(shared, stale_fn=refuse, generated_fn=refuse,
                                   orphans_fn=refuse, locker=contextlib.nullcontext)


@pytest.fixture(autouse=True)
def _ident(monkeypatch):
    for k, v in (("GIT_AUTHOR_NAME", "t"), ("GIT_AUTHOR_EMAIL", "t@t"),
                 ("GIT_COMMITTER_NAME", "t"), ("GIT_COMMITTER_EMAIL", "t@t")):
        monkeypatch.setenv(k, v)


_ORIGIN_TAIL = "\n**Book note** -- the seat's paragraph.\n"
_LANE_TAIL = "\n## 7. Item 3: built, default off\n\nThe lane's section.\n"

#: (case, origin's copy, the lane's copy, carried?)
_CASES = [
    ("both only append", _LINES + _ORIGIN_TAIL, _LINES + _LANE_TAIL, True),
    ("lane also rewrites a HEAD line", _LINES + _ORIGIN_TAIL,
     _LINES.replace("line 20\n", "line 20 -- the lane's\n") + _LANE_TAIL, False),
    ("origin also rewrites the line the lane appended after",
     _LINES.replace("line 20\n", "line 20 -- origin's\n") + _ORIGIN_TAIL, _LINES + _LANE_TAIL,
     False),
    ("both rewrite one mid-file line", _LINES.replace("line 18\n", "line 18 -- origin's\n"),
     _LINES.replace("line 18\n", "line 18 -- the lane's\n"), False),
    ("origin's tail ends mid-line", _LINES + "origin, unterminated", _LINES + _LANE_TAIL, False),
]


def test_the_partition(tmp_path):
    """Both outcomes must be reachable: a fix that carries everything, or nothing, reds here."""
    outcomes = {}
    for i, (case, origin_text, mine, carried) in enumerate(_CASES):
        tmp = tmp_path / str(i)
        tmp.mkdir()
        _seed, shared = _world(tmp, origin_text)
        _put(shared, _NOTE, mine)
        head = _git(shared, "rev-parse", "HEAD")
        out = _advance(shared)
        outcomes[case] = out["advanced"]
        if carried:
            assert out["advanced"] is True, (case, out["reason"])
            assert (shared / _NOTE).read_text() == origin_text + _LANE_TAIL, \
                "origin's copy first, then the lane's tail; no line of either lost"
        else:
            assert out["advanced"] is False, (case, out["reason"])
            assert _git(shared, "rev-parse", "HEAD") == head
            assert (shared / _NOTE).read_text() == mine, "a held edit is never written over"
    assert True in outcomes.values() and False in outcomes.values(), outcomes

"""A path equal to origin/main reads as SPENT only when a landing is bound to the item naming it.

THE DEFECT (2026-12-11). The draw tagged every path of `b8-renewal-correction-level-remedy`
`[already landed] ... the item's ask for it is spent`, because the paths equalled origin/main. They
equalled origin because the remedy had not been built. Byte equality cannot tell "built and landed"
from "never started"; the draw ledger can.

THE PROPERTY: same bytes, two items. The one with a bound landing reads `already landed`; the one
without reads `unchanged from origin` and says nothing has been built. Asserted together over both
readers (the draw's `path_note` and the orientation's `grade_item`), so a re-tag that fires on
everything and one that never fires both fail.

MUTATIONS (each fires `test_THE_PARTITION...`):
  (a) `_origin_tag` returns its input unchanged -- the unbound leg reds;
  (b) it re-tags whatever the binding (drop `or landing_bound`) -- the bound leg reds;
  (c) `_landing_bound` returns False unconditionally -- the bound leg reds;
  (d) `path_note` or `grade_item` skips `_origin_tag` -- that reader's unbound leg reds.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from background import delivery_lane as dl
from background import direction_path_check as dpc

BUILT = "item-whose-work-landed"
UNBUILT = "item-whose-work-is-not-built"
PATH = "tools/subject.py"


def _run(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@pytest.fixture
def tree(tmp_path: Path, monkeypatch) -> Path:
    root = tmp_path / "r"
    (root / "tools").mkdir(parents=True)
    _run(root, "init", "-q", "-b", "main")
    _run(root, "config", "user.email", "t@t")
    _run(root, "config", "user.name", "t")
    (root / PATH).write_text("def alpha():\n    return 1\n")
    _run(root, "add", "-A")
    _run(root, "commit", "-qm", "base")
    _run(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    monkeypatch.setattr(dl.seat_continuation, "shared_tree_dir", lambda *a, **k: root)
    # The real draw ledger, in a temporary store, with a landing bound to BUILT only.
    store = tmp_path / "claims.json"
    monkeypatch.setattr(dl, "CLAIMS_FILE", store)
    dl._remember_landing(BUILT, 1_700_000_060.0, [PATH], store)
    return root


def _item(item_id: str) -> dict:
    return {"id": item_id, "what": "Rewrite the reading in `{}`.".format(PATH), "why": "wrong"}


def test_THE_PARTITION_bound_reads_spent_and_unbound_reads_unbuilt_on_both_readers(tree):
    built, unbuilt = dl.path_note(_item(BUILT)), dl.path_note(_item(UNBUILT))
    g_built = {p: tag for p, tag, _d in dpc.grade_item(_item(BUILT), tree)["to_change"]}
    g_unbuilt = {p: tag for p, tag, _d in dpc.grade_item(_item(UNBUILT), tree)["to_change"]}

    assert "`{}` -- [already landed]".format(PATH) in built, built
    assert "`{}` -- [unchanged from origin]".format(PATH) in unbuilt, unbuilt
    assert "nothing has been built yet" in unbuilt
    assert g_built == {PATH: "already landed"}, g_built
    assert g_unbuilt == {PATH: dl.UNCHANGED_FROM_ORIGIN}, g_unbuilt


def test_only_a_bound_item_raises_the_nothing_to_land_concern(tree):
    """The orientation's spent-ask concern rides on the same tag, so it must split the same way."""
    classes = {c["id"]: c["class"] for c in dpc.concerns(
        {"focus": [_item(BUILT), _item(UNBUILT)]}, tree)}
    assert classes == {BUILT: dpc.NOTHING_TO_LAND}, classes


def test_a_retag_alone_is_not_drift(tree):
    """A hand-off stored under one tag and read back under the other has not moved: both mean
    identical to origin/main, and which is printed depends on the ledger, not the bytes."""
    item = dict(_item(UNBUILT), path_reading={"at": 0.0, "paths": [[PATH, "unchanged from origin"]]})
    assert dpc.drift_note(item, tree) == ""
    (tree / PATH).write_text("def alpha():\n    return 2\n")
    assert "PATH DRIFT" in dpc.drift_note(item, tree)

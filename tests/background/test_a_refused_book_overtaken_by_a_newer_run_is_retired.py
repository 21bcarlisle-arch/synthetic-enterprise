"""A domain-invariant-refused book is retired once a newer run is the latest output.

Defect: classify_markers retired a queued marker only behind a PUBLISHED run, so the 4456eac706
book (30 Nov) stayed in staging after 372beda92f became the latest run output, and was regraded
and refused on every tools/ commit, each refusal counted as a publish-wedge failure.
"""
from pathlib import Path

from background import background_worker as bw


def _marker(directory: Path, stamp: str, run_json: Path, refused: bool) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"run_complete_{stamp}.md"
    body = f"# Simulation Run Complete\n\nGit: abc\nJSON: {run_json}\n"
    if refused:
        body += f"\n{bw.DOMAIN_INVARIANT_REFUSED_TAG} fingerprint=f at=2026-11-30T22:45:40+00:00 -->\n"
    path.write_text(body)
    return path


def _world(tmp_path, *, refused=True, newer_is_latest=True, newer_is_newer=True):
    tmp_path.mkdir(parents=True, exist_ok=True)
    old_json, new_json, latest = (tmp_path / n for n in ("old.json", "new.json", "latest.json"))
    old_json.write_text("old book")
    new_json.write_text("new book")
    latest.write_text("new book" if newer_is_latest else "old book")
    staging, done = tmp_path / "staging", tmp_path / "staging" / "done"
    old = _marker(staging, "20261130T034743Z", old_json, refused)
    _marker(done, "20261130T131841Z" if newer_is_newer else "20261129T000000Z", new_json, False)
    return old, done, latest


def test_the_branch_can_be_taken_and_each_guard_holds_it_back(tmp_path):
    cases = {"taken": {}, "not refused": {"refused": False},
             "newer run is not the latest output": {"newer_is_latest": False},
             "only an older run in done": {"newer_is_newer": False}}
    got = {}
    for name, kwargs in cases.items():
        old, done, latest = _world(tmp_path / name.replace(" ", "_"), **kwargs)
        got[name] = bw.overtaken_refused_book(old, done, latest_output=latest)
    assert got["taken"] == "run_complete_20261130T131841Z.md"
    assert [n for n, v in got.items() if v is not None] == ["taken"], got


def test_retiring_keeps_the_marker_and_names_the_newer_run(tmp_path):
    old, done, latest = _world(tmp_path)
    newer = bw.overtaken_refused_book(old, done, latest_output=latest)
    assert bw.retire_overtaken_refused_book(old, newer, done)
    moved = done / old.name
    assert not old.exists() and moved.exists()
    text = moved.read_text()
    assert "JSON: " in text and newer in text and "No publish was performed" in text

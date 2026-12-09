"""The nightly census records its cgroup memory after each module, so its peak can be attributed.

THE QUESTION (seat finding, 2026-10-21). The census's cgroup peak is its one lever on the arms
it delays. The prediction: one pytest per top-level `tests/` directory brings the peak under about
8.9 GB, because the growth is whole-process caches. It is refuted if one directory alone rises
past that. Running the suite again to find out costs a whole night. Reading the unit's own cgroup
between modules costs nothing.

The property: **an ordinary census run leaves one row per module with integer cgroup MB, and
the per-directory summary credits each directory with its own rise and not with its entry
level.**
"""
from __future__ import annotations

import os
import sys

from tools import head_census_progress as prog
from tools import head_green_census as hgc


def test_a_real_run_leaves_one_memory_row_per_module(tmp_path, monkeypatch):
    """END TO END through a real pytest and the census's own runner.

    MUTATIONS (each fires here): stop setting `MEMORY_ENV` in `_run_admitted_suite`, so there are
    no rows; drop the `pytest_sessionfinish` flush, so the last module is missing; write on every
    test instead of on a module change, so `a` gets two rows.
    """
    if prog.cgroup_memory_mb() is None:
        import pytest
        pytest.skip("no cgroup v2 memory files on this host -- the stream records nothing here")
    (tmp_path / "tests" / "x").mkdir(parents=True)
    (tmp_path / "tests" / "x" / "test_a.py").write_text("def test_1():\n    pass\n\n"
                                                        "def test_2():\n    pass\n")
    (tmp_path / "tests" / "x" / "test_b.py").write_text("def test_3():\n    pass\n")
    monkeypatch.setattr(hgc, "pytest_argv", lambda: [
        sys.executable, "-m", "pytest", "-q", "-p", "tools.head_census_progress",
        "-p", "no:cacheprovider", "tests/x"])
    monkeypatch.setattr(hgc, "first_modules", lambda: [])
    env = dict(os.environ, PYTHONPATH=str(hgc.PROJECT_DIR), TMPDIR=str(tmp_path))
    out = hgc._run_admitted_suite(tmp_path, env, 120, {})

    assert "3 passed" in out
    rows = [ln.split("\t") for ln in hgc.memory_stream_path(tmp_path).read_text().splitlines()]
    assert [r[0] for r in rows] == ["tests/x/test_a.py", "tests/x/test_b.py"]
    assert all(int(v) >= 0 for r in rows for v in r[1:4])
    assert set(hgc.memory_by_directory(hgc.memory_stream_path(tmp_path).read_text())) == {"tests/x"}


def test_a_directory_is_credited_with_its_rise_not_its_entry_level():
    """A ramp of whole-process caches (a/ then b/) and a step inside one directory (c/) must read
    differently, or the summary cannot refute the prediction.

    MUTATIONS: take `entry` from the directory's own first module instead of the module before
    it, and `a`'s rise reads 0; use the LAST reading instead of the max as `peak`, and c's step
    to 9,000 disappears.
    """
    stream = ("tests/a/test_1.py\t900\t100\t1000\n"
              "tests/a/test_2.py\t2900\t100\t3000\n"
              "tests/b/test_3.py\t4900\t100\t5000\n"
              "tests/c/test_4.py\t8900\t100\t9000\n"
              "tests/c/test_5.py\t5900\t100\t6000\n"
              "a malformed line\n")
    got = hgc.memory_by_directory(stream)
    assert got["tests/a"] == {"entry": 0, "peak": 3000, "rise": 3000}
    assert got["tests/b"] == {"entry": 3000, "peak": 5000, "rise": 2000}
    assert got["tests/c"] == {"entry": 5000, "peak": 9000, "rise": 4000}


def test_a_run_started_inside_the_census_does_not_delete_the_census_stream(tmp_path, monkeypatch):
    """The census's own tests call `run_suite` from inside the census, with its TMPDIR. Their run
    must not remove the live census's stream: that deleted every row before
    `tests/tools/test_head_green_census.py` on 4-6 Dec, the nights it existed to explain.

    MUTATION (fires here): key `memory_stream_path` by day alone, as it was, and the census's
    stream is unlinked by the inner run.
    """
    import subprocess

    real_pid = os.getpid
    monkeypatch.setattr(os, "getpid", lambda: real_pid() + 1)
    census_stream = hgc.memory_stream_path(tmp_path)
    census_stream.write_text("tests/background/test_a.py\t1\t1\t2\n")
    monkeypatch.setattr(os, "getpid", real_pid)

    monkeypatch.setattr(hgc, "first_modules", lambda: [])
    monkeypatch.setattr(hgc.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 0, stdout="1 passed in 0.01s\n", stderr=""))
    hgc._run_admitted_suite(tmp_path, dict(os.environ, TMPDIR=str(tmp_path)), 60, {})

    assert census_stream.exists(), "an inner run deleted the census's memory stream"
    assert hgc.memory_stream_path(tmp_path) != census_stream


def test_the_high_water_step_is_credited_to_the_module_that_ran_while_it_happened():
    """A spike inside a module is invisible to `current` read after it; the cgroup's memory.peak
    keeps it. The step must land on the module that ran, not its neighbour, and an old 4-column
    stream must read as no steps rather than raising.

    MUTATIONS: credit the step to the previous row's module, and `test_spike` is not named;
    rank by smallest step, and the 9,000 MB spike is not first.
    """
    stream = ("tests/a/test_1.py\t900\t100\t1000\t1000\n"
              "tests/a/test_2.py\t900\t100\t1000\t1200\n"
              "tests/b/test_spike.py\t900\t100\t1000\t10200\n"
              "tests/b/test_3.py\t900\t100\t1000\t10200\n")
    assert hgc.high_water_steps(stream) == [("tests/b/test_spike.py", 9000),
                                            ("tests/a/test_2.py", 200)]
    assert hgc.high_water_steps("tests/a/test_1.py\t900\t100\t1000\n") == []
    assert set(hgc.memory_by_directory(stream)) == {"tests/a", "tests/b"}

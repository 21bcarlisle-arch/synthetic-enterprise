"""`--heap` must charge memory to the repo frame that asked for it, not to numpy's internals.

The defect this names: a holder keyed by the innermost frame of any file reports `numpy/core/...`
for every array the book holds, which is true and answers nothing. Keyed to the repo frame, the
same snapshot names the line in `simulation/` that kept the series alive.
"""
from __future__ import annotations

import time
import tracemalloc

import numpy as np

from tools import settlement_ceiling_probe as probe


def _hold_a_big_series():
    return [np.zeros(200_000) for _ in range(20)]      # ~30 MB from THIS line


def test_the_holder_is_the_repo_line_not_numpy():
    tracemalloc.start(probe.HEAP_NFRAMES)
    try:
        held = _hold_a_big_series()
        out = probe._holders(tracemalloc.take_snapshot())
    finally:
        tracemalloc.stop()
    top_key, top_mb = out["by_line"][0]
    here = "tests/tools/test_the_heap_probe_names_the_repo_frame_that_holds.py:"
    assert top_key.startswith(here), top_key
    assert top_mb >= 25.0, out["by_line"][:3]
    assert len(held) == 20


def test_the_sampler_can_take_a_snapshot_at_all(monkeypatch):
    # A sampler that never fires reports holders_at_peak=None and every run would still "pass".
    monkeypatch.setattr(probe, "HEAP_SAMPLE_S", 0.05)
    monkeypatch.setattr(probe, "HEAP_MIN_SNAP_MB", 1.0)
    finish = probe._start_heap_sampler()
    held = _hold_a_big_series()
    time.sleep(0.5)
    row = finish()
    tracemalloc.stop()
    assert row["snapshots_taken"] >= 1 and row["holders_at_peak"] is not None
    assert row["traced_peak_mb"] >= 25.0
    assert len(held) == 20

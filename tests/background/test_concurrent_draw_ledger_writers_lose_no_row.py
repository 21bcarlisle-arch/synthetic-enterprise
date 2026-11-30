"""Concurrent writers to the draw ledger must not lose each other's rows.

THE DEFECT, item 3 of
`docs/staging/done/WORKER_FINDING_A_BLIND_READING_REVIEWER_FOUND_THREE_DEFECTS_LIVE_AT_HEAD_2026-10-17.md`.
`2d3b87a6b` put the claims store's writers under `seat_work_in_hand._exclusive`. The draw ledger
beside it (`*.draws.json`) went on doing load -> modify -> save with no lock, in `record_draw`,
`_remember_landing`, `note_premise_spent`, `_remember_tombstone_refusal`, `note_landing_under` and
`record_held_refusals`. A lost `last_landing_at` makes a landing tick read as one that landed nothing.

`_remember_landing` is the writer driven here because it touches nothing but the ledger. The
lock is the same one-line wrap at every site, so one writer is enough to show the lock holds.
Processes, not threads: the writers that collide are separate daemons.
"""
from __future__ import annotations

import multiprocessing as mp
from pathlib import Path

from background import delivery_lane as D
from background import seat_work_in_hand as S

WRITERS = 8
ROWS_EACH = 25


def _land_many(store: str, writer: int) -> None:
    for i in range(ROWS_EACH):
        D._remember_landing(f"w{writer}-{i}", 1.0e9 + i, [f"p{writer}"], Path(store))


def test_concurrent_landings_from_separate_processes_all_survive(tmp_path):
    store = tmp_path / "claims.json"
    ctx = mp.get_context("fork")
    procs = [ctx.Process(target=_land_many, args=(str(store), w)) for w in range(WRITERS)]
    for p in procs:
        p.start()
    for p in procs:
        p.join(60)
        assert p.exitcode == 0
    ledger = S._load(D._ledger_path(store))
    missing = WRITERS * ROWS_EACH - len(ledger)
    assert missing == 0, f"{missing} landing row(s) lost to an unlocked read-modify-write"
    assert all(row.get("last_landing_at") for row in ledger.values())

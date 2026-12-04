# fork_map prices a worker at 620 MB, and on a full book each one costs about 6 GB

**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

*Delivery seat, 4 Dec 2026, read from the kernel's OOM task dump. Evidence and the run it killed:
`docs/staging/records/SEAT_LAUNCH_RANKQ_RERUNS_SERIAL_AFTER_A_SECOND_FORK_OOM_2026-12-04.md`.*

`simulation/fork_map.py::workers_for` sizes the trace pool as `(available_mb - floor) // WORKER_PSS_MB`, with
`WORKER_PSS_MB = 620` measured on 10 Oct on an 80-founder run. On the rankq re-grade (book 61118, full 2016–2025), the
pool forked twelve workers off a parent holding about 8.0 GB (6,979 MB RSS plus 1,036 MB swap). At the kill each worker
held about 6,090 MB of anon RSS. The unit peaked at 21.4G plus 1.7G of swap on a 24 GB guest, and the OOM killer took
it 5 h 40 m in. The forked attempt the night before had died the same way at the same point. The constant's own
comment names the mechanism: reference-count writes un-share what a worker touches. So the cost per worker scales with
the parent, and a fixed per-worker price cannot bound it.

**Effect.** Any full-book run given a near-empty box sizes itself to fill the box, and the more room the box has, the
more workers it forks. Running a job alone, the remedy for every other OOM here, makes this one worse.

**Workaround in use.** `SE_FORK_WORKERS=1`. Its serial path is measured to settle an identical book (the module's
8 Oct note).

**What a fix needs, not done here.** Price a worker from the parent's own RSS at fork time, measured, not chosen.
Then show at real inputs (a 40-founder and a full book) that the pool it picks would have fitted. Changing `fork_map`
moves the pin of every run on that base. It belongs with a run boundary, not mid-run.

**Correction, 4 Dec (the fix's author).** "Each one costs about 6 GB" read each worker's anon RSS from the task dump.
RSS counts a copy-on-write page once in every process that still shares it, so it over-counts. The unit's own
peak counts each page once: (21.4G + 1.7G swap − 8.0 GB parent) / 12 = about **1.26 GB of unique memory per
worker**, 0.16 of the parent, and still growing at the kill. The conclusion stands. Twelve workers at 1.26 GB
over an 8 GB parent is 23.1 GB on a 24 GB guest, and the old rule's arithmetic reproduces both measurements:
8,753 MB against 8,749 measured on 10 Oct, and 23,135 against 23.1 GB here.

## Fixed

`workers_for` now prices each worker at the parent's own VmRSS + VmSwap, read at fork time from
`/proc/self/status`. That is the bound on what a worker can un-share. The measured fractions (at least 0.46 on 10 Oct,
at least 0.16 here) are both floors, so neither is a price. `WORKER_PSS_MB` is removed; nothing else read it.

| case | parent MB | free MB | old rule (620) | new rule | worst-case peak, new |
|---|---|---|---|---|---|
| 80-founder, 10 Oct, box free | 1,337 | 17,000 | 12 | 10 | 14,707 |
| 80-founder, box shared | 1,337 | 8,000 | 7 | 3 | 5,348 |
| full book (rankq, 4 Dec), alone | 8,015 | 17,000 | 12 (died at 23.1 GB) | 1, serial | 8,015 |
| full book, the most free a 24 GB guest leaves | 8,015 | 13,919 | 12 | 1, serial | 8,015 |

Floor 3,214 MB (undeclared reserve plus a commit gate), 12 usable cores. A full book goes serial, which is the
workaround already in use. Control: `tests/simulation/test_fork_map.py::test_a_worker_is_priced_at_the_parents_own_size_so_a_full_book_does_not_fork_twelve`.
Its mutation (restore the fixed 620) fails with "a full-book parent forked 12 workers into 17000 MB". rankq (pid 45444)
and the queued EP1-A4 run pinned trees with `SE_FORK_WORKERS=1` and were not touched. The fix reaches a run only
from its next fresh base.

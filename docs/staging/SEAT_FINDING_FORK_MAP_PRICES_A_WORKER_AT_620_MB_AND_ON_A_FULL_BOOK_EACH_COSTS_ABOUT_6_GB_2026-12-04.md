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

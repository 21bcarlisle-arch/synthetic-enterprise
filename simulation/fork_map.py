"""Map a function over items in forked worker processes, results in input order.

WHY FORK, AND WHY NOT `tools/tournament_runner.py`'s ProcessPoolExecutor. The work this exists for
is the per-premise fabric trace (`fabric_demand_path.build_fabric_series_for_site`): 175 s of a
331 s 40-founder run (cProfile, 2026-10-08), independent of every company decision, and seeded per
premise from a hash (`premise_trace._base_seed_for`), so it is the same trace whichever process
builds it and in whatever order. Its callers hand it CLOSURES over the run's state
(`household_at_date`, the weather source), which a pickling pool cannot send. A forked worker
inherits them. Python 3.14 defaults to `forkserver` on Linux, so fork is asked for by name.

DETERMINISM IS THE CALLER'S CLAIM, NOT THIS MODULE'S. This only guarantees order. A function that
draws from a shared random stream would give a different answer in parallel; the controls that
call it compare the parallel book with the serial one.

Serial when there is nothing to gain or no way to fork: fewer than two items, one worker, or a
platform without fork. `SE_FORK_WORKERS` overrides the worker count (1 = serial, for a control or a
bisect).
"""
from __future__ import annotations

import multiprocessing
import os
from typing import Callable, Sequence

#: Cores left for the rest of the box. Eight cores, sixteen threads (i5-13400F); the seat, the
#: daemons and a neighbouring run share them. Not a domain constant: it bounds contention only.
RESERVED_CPUS = 4

_FN: Callable | None = None
_ITEMS: Sequence | None = None


def _call(i: int):
    return _FN(_ITEMS[i])


def _parent_mb(status_path: str = "/proc/self/status") -> float | None:
    """This process's own memory at fork time, resident plus swapped (VmRSS + VmSwap), in MB.

    WHAT ONE FORKED WORKER IS PRICED AT, AND WHY IT IS THE PARENT'S WHOLE SIZE. A worker starts sharing
    every page with its parent, and Python's reference counts write to each object it reads, so
    each page it touches is un-shared. What it un-shares is bounded by the parent's image, so a
    worker is priced at that bound, measured here rather than chosen. Measured fractions of the
    parent, unique memory per worker over parent: 2026-10-10, an 80-founder run, 618 MB each
    against a serial tree peak of 1,337 MB, at least 0.46; 2026-12-04, the rankq full book killed
    by OOM 5 h 40 m in, (21.4G unit peak + 1.7G swap - 8.0 GB parent) / 12 = about 1.26 GB each,
    0.16 of the parent, and still growing when it was killed. Neither is a ceiling, so the
    bound is the price; over-pricing costs speed only, under-pricing cost two 19 h runs.
    (Replaces WORKER_PSS_MB = 620, a fixed price for a cost that grows with the parent:
    `docs/staging/SEAT_FINDING_FORK_MAP_PRICES_A_WORKER_AT_620_MB_AND_ON_A_FULL_BOOK_EACH_COSTS_ABOUT_6_GB_2026-12-04.md`.)
    Unreadable is None, and None is the serial path."""
    try:
        with open(status_path, encoding="utf-8") as fh:
            fields = dict(line.split(":", 1) for line in fh if ":" in line)
        kb = int(fields["VmRSS"].split()[0]) + int(fields.get("VmSwap", "0 kB").split()[0])
    except (OSError, KeyError, ValueError):
        return None
    return kb / 1024


#: Free memory a speed-up must never take: the box's undeclared reserve plus room for a commit
#: gate, so forked workers cannot crowd out a landing (director, 2026-10-09). The gate's weight is
#: the box budget's measured class weight, read, not copied.
def _memory_floor_mb() -> float:
    from background.resource_headroom import CLASS_WEIGHTS_MB, RESERVE_FOR_UNDECLARED_MB
    return RESERVE_FOR_UNDECLARED_MB + CLASS_WEIGHTS_MB["commit_gate"]


def workers_for(n_items: int, available_mb: float | None = None,
                parent_mb: float | None = None) -> int:
    """Worker count: the fewest of the items, the spare cores, and what FREE MEMORY allows above
    the floor (director, 2026-10-09: "Size forked trace workers by free memory, not a fixed count,
    so a speed-up can't crowd out a landing"), each worker priced at the parent's own size
    (`_parent_mb`). Unreadable memory, free or the parent's, is the serial path."""
    env = os.environ.get("SE_FORK_WORKERS", "").strip()
    if env:
        return max(1, min(int(env), n_items))
    by_cpu = (os.cpu_count() or 1) - RESERVED_CPUS
    if available_mb is None:
        try:
            from background.resource_headroom import sample
            available_mb = sample().get("available_mb")
        except Exception:  # noqa: BLE001 -- no reading is the cautious answer: serial
            available_mb = None
    if parent_mb is None:
        parent_mb = _parent_mb()
    if available_mb is None or not parent_mb:
        return 1
    by_memory = int((available_mb - _memory_floor_mb()) // parent_mb)
    return max(1, min(by_cpu, by_memory, n_items))


def fork_map(fn: Callable, items: Sequence) -> list:
    """`[fn(x) for x in items]`, computed in forked workers when that can help."""
    global _FN, _ITEMS
    items = list(items)
    workers = workers_for(len(items))
    if workers <= 1 or "fork" not in multiprocessing.get_all_start_methods():
        return [fn(x) for x in items]
    _FN, _ITEMS = fn, items
    try:
        with multiprocessing.get_context("fork").Pool(processes=workers) as pool:
            return pool.map(_call, range(len(items)), chunksize=1)
    finally:
        _FN, _ITEMS = None, None

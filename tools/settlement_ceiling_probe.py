#!/usr/bin/env python3
"""Measure what `SETTLEMENT_CUSTOMER_YEAR_BUDGET` actually costs, at the shape the live run uses.

WHY THIS EXISTS
---------------
`simulation/net_new_acquisition.py::SETTLEMENT_CUSTOMER_YEAR_BUDGET` is the single constant that
decides how big the published book is allowed to get. Everything downstream that needs decisions to
grade -- B10's ladder, PB4/PB5's heterogeneity models, R6's growth mechanism -- is bounded by it.

WHAT THIS CONSTANT DOES CHANGED ON 2026-08-29 AND THE PARAGRAPH ABOVE USED TO SAY OTHERWISE. It
read: "it currently refuses 335 of the campaign's 380 funnel wins and is the `binding` reason in
nine of the ten published growth years". Both clauses were true when written and both are now
false, so they are struck rather than left for a reader to trust. The ceiling was spent FIRST-COME
on a cohort whose settlement tails cost 9.83 customer-years each, so it emptied inside 2017 and
booked zero in every year after; it now sets a uniform SAMPLE RATE over the campaign's own wins and
`binding` reports what limited the COMPANY. On the record of that day: 505 funnel wins, 90 settled,
a rate of 0.1789, and ten of ten years commercial-bound. Read the rate from the record rather than
from this sentence -- and read it from a record written while the tree was NOT being edited, which
is how an intermediate 92/0.1834 was briefly mistaken for a determinism defect.
`docs/design/SETTLEMENT_CEILING_ALLOCATION_2026-08-29.md`.

WHAT THAT MEANS FOR THIS PROBE, which still measures the right thing but answers a different
question. Cost still rises with SETTLED CUSTOMER-YEARS and that is still this instrument's x-axis.
What changed is the consequence of getting the ceiling wrong: it used to decide WHICH YEARS EXISTED,
so the number was decisive and a bad one was unrecoverable; it now scales the whole book uniformly,
so a bad one costs precision. Measure it as carefully -- but the urgency this file was written with
is gone, and saying so is more useful than leaving the alarm ringing.

It is an ENGINEERING ceiling: what this box can settle inside a publish cycle. It has no
counterpart in the modelled world, so moving it removes an artefact rather than changing the
curriculum, and it moves the experiment toward being MORE falsifiable (more gradable decisions is
more chances to be refuted), which is the opposite of the usual direction of a dial that makes a
book bigger.

THE PROVENANCE HAD DECAYED, WHICH IS WHY A RE-MEASUREMENT AND NOT AN ARGUMENT
----------------------------------------------------------------------------
Three numbers the current value was set against have all moved since 2026-08-24:

  * the guest's memory (read it, never quote it: `background.resource_headroom.sample()`),
  * the publish cadence (1,500s, not the 1,800s the constant's note reasons against),
  * the run itself -- the note's own design point is "12.4 minutes"; the live producer's last
    five runs took 437-508s.

And the campaign's RUNTIME NOTE still tells every reader of the published book-growth page that
1,200 is "60% of the 465 measured in AO12's scale probe", which the constant's own note has
said is superseded since 2026-08-24. A ceiling justified by a number nobody has re-taken is a
constant chosen because a number was needed.

WHAT IT MEASURES
----------------
For each candidate budget, ONE child process running the live path's own compute --
`tools.run_annual_report._run_and_extract(report_end=None)`, which is exactly what
`background/sim_runner.py` invokes, full window, NOT `--fast` -- and records:

    wall clock (s)      parent-side, monotonic, around the child
    peak RSS (MB)       `os.wait4`'s `ru_maxrss`, which survives a SIGKILL
    customer-years      what the campaign actually COMMITTED at that budget
    wins / refusals     from the campaign's own record

The x-axis is therefore SETTLED CUSTOMER-YEARS and not the budget: a budget above what the funnel
can supply buys nothing, and reporting cost against the budget rather than against what was spent
would show a cost curve flattening for a reason that has nothing to do with cost.

Per-customer-year cost is reported as a MARGINAL slope between adjacent points, never as
total/committed. The run has a large fixed component (build, report, everything that is not
settlement), so an average that divides the whole run by its customer-years attributes the fixed
cost to the variable one and over-states what the next customer-year costs -- which is the
direction that under-sets the ceiling.

WHAT IT DOES NOT MEASURE, said rather than left to be assumed
------------------------------------------------------------
The PUBLISHER's half of the cycle. The budget has to fit `run + publish gate` inside the cadence,
and this probe times the run only. `docs/observability/publish_gate_duration.jsonl` carries the
gate's own duration for the same cycles and the report reads the recent worst case from it rather
than assuming the remainder is free.

SAFETY ON A SHARED BOX
----------------------
This box runs a live producer on a 1,500s cadence. Two full runs at once compete for exactly the
memory being measured, so the probe REFUSES when one is in flight -- reusing
`tools.settlement_footprint_probe.a_run_is_in_flight`, which already fails closed when `pgrep`
cannot be run, and re-checking before EVERY point rather than once at the start.

The child computes but does not persist: no `--save-json`, no report render, no ledger write.
One canonical artefact is written anyway and cannot be suppressed from here --
`docs/observability/book_growth_campaign.json`, written inside `live_population._resolve_campaign`
-- so the parent snapshots it before the first point and restores it after the last. It is READ
in between, because it is where the campaign says what it committed.

USAGE
    python3 -m tools.settlement_ceiling_probe --budgets 1200 2000 2800
    python3 -m tools.settlement_ceiling_probe --run-point 1200 --out FILE   # the child protocol
    python3 -m tools.settlement_ceiling_probe --budgets 1500 3000 --heap      # name the holders
    python3 -m tools.settlement_ceiling_probe --budgets 200 --heap --heap-frames 8 --end-year 2017

`--heap` runs each child under `tracemalloc` and writes the largest holders at the traced peak,
keyed by the innermost frame in this repo. It answers WHAT holds the memory, which RSS cannot.
Its wall clock and RSS are inflated by the tracing itself and are not comparable with an
untraced point; the traced bytes are the child's own and a co-resident producer cannot reach them.

`--end-year` truncates the window the way `run_annual_report --end-year` does. It exists because
the full-window traced points at 1,000 and 2,000 cy were stopped unreturned at 8 h and 12.5 h
(30 Nov): 16-frame tracing of a whole window costs more wall clock than the box can give beside a
producer. WHICH lines hold the memory does not depend on the window; HOW MUCH they hold does, so a
truncated point names holders and a full-window point sizes them. `--heap-frames` trades how far
the key can step out of library code for tracing cost (each kept frame is paid per allocation).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

#: The probe's deliverable. The constant's note cites this path as its evidence, the way the
#: 2026-08-24 wall-clock measurement cites `docs/design/SETTLEMENT_CEILING_2026-08-24.md`.
REPORT_PATH = PROJECT / "docs" / "observability" / "settlement_ceiling_probe.json"

#: Written by `live_population._resolve_campaign` on an absolute path, so a probe child clobbers
#: the live one. Snapshotted and restored by the parent.
CAMPAIGN_RECORD = PROJECT / "docs" / "observability" / "book_growth_campaign.json"

#: The publisher's own record of how long its gate took, per cycle, with the cadence it ran
#: against. The probe reads the cadence and the gate cost from here rather than restating either.
PUBLISH_DURATION_LOG = PROJECT / "docs" / "observability" / "publish_gate_duration.jsonl"


# ── The child ────────────────────────────────────────────────────────────────────────────────

#: Frames of traceback kept per allocation under `--heap`. Deep enough to step out of numpy and
#: pandas internals into the repo frame that asked for the memory; each frame costs bytes per block.
HEAP_NFRAMES = 16

#: The sampler re-snapshots only when the traced total has grown this much past the last snapshot,
#: so the holders reported are those at (within this ratio of) the traced peak.
HEAP_RESNAP_RATIO = 1.10
HEAP_SAMPLE_S = 15.0
#: No snapshot below this: an import-time heap is not the book.
HEAP_MIN_SNAP_MB = 64.0
HEAP_TOP = 20


def _repo_frame(tb) -> str | None:
    """The innermost frame of `tb` inside this repo, as `path:line`, or None."""
    root = str(PROJECT) + os.sep
    for fr in reversed(list(tb)):       # tracemalloc orders oldest -> most recent
        f = fr.filename
        if f.startswith(root) and not f.endswith("settlement_ceiling_probe.py"):
            return f"{f[len(root):]}:{fr.lineno}"
    return None


def _holders(snapshot, top: int = HEAP_TOP) -> dict:
    """Traced bytes grouped by the repo frame that allocated them, and by its file."""
    by_line: dict[str, int] = {}
    by_file: dict[str, int] = {}
    total = 0
    for st in snapshot.statistics("traceback"):
        total += st.size
        key = _repo_frame(st.traceback) or "<outside repo: " + st.traceback[-1].filename + ">"
        by_line[key] = by_line.get(key, 0) + st.size
        fkey = key.rsplit(":", 1)[0] if not key.startswith("<") else key
        by_file[fkey] = by_file.get(fkey, 0) + st.size
    mb = lambda b: round(b / 2**20, 1)  # noqa: E731
    return {
        "traced_total_mb": mb(total),
        "by_line": [[k, mb(v)] for k, v in sorted(by_line.items(), key=lambda kv: -kv[1])[:top]],
        "by_file": [[k, mb(v)] for k, v in sorted(by_file.items(), key=lambda kv: -kv[1])[:top]],
    }


def _start_heap_sampler(nframes: int = HEAP_NFRAMES):
    """Start tracemalloc and a thread that keeps the holders at the traced peak."""
    import threading
    import tracemalloc

    tracemalloc.start(nframes)
    # A fork inherits tracing, and `simulation.fork_map` forks a worker per core to build the
    # fabric traces. Their allocations never reach this process's snapshot (only the unpickled
    # results do), so tracing them buys nothing and cost the whole run: on 30 Nov eight traced
    # workers sat at 100% CPU for an hour at 200 cy to 2017, and the 1,000 and 2,000 cy points
    # never returned. Stop tracing in every child; the parent still sees what it is handed.
    os.register_at_fork(after_in_child=tracemalloc.stop)
    state = {"snap_mb": 0.0, "holders": None, "at_s": None, "snapshots": 0}
    stop = threading.Event()
    t0 = time.monotonic()

    def loop():
        while not stop.wait(HEAP_SAMPLE_S):
            cur, _peak = tracemalloc.get_traced_memory()
            cur_mb = cur / 2**20
            if cur_mb >= max(HEAP_MIN_SNAP_MB, state["snap_mb"] * HEAP_RESNAP_RATIO):
                state["holders"] = _holders(tracemalloc.take_snapshot())
                state["snap_mb"] = cur_mb
                state["at_s"] = round(time.monotonic() - t0, 1)
                state["snapshots"] += 1

    th = threading.Thread(target=loop, name="heap-sampler", daemon=True)
    th.start()

    def finish() -> dict:
        stop.set()
        th.join(timeout=HEAP_SAMPLE_S * 4)
        cur, peak = tracemalloc.get_traced_memory()
        return {
            "traced_peak_mb": round(peak / 2**20, 1),
            "traced_at_end_mb": round(cur / 2**20, 1),
            "holders_snapshot_mb": round(state["snap_mb"], 1),
            "holders_snapshot_at_s": state["at_s"],
            "snapshots_taken": state["snapshots"],
            "nframes": nframes,
            "holders_at_peak": state["holders"],
            "holders_at_end": _holders(tracemalloc.take_snapshot()),
        }
    return finish


def run_point(budget: float, out_path: Path, heap: bool = False,
              end_year: int | None = None, heap_frames: int = HEAP_NFRAMES,
              census: bool = False, founders: int | None = None, marks: bool = False) -> int:
    """IN THE CHILD. Set the ceiling, run the live path's compute, report what it committed.

    THE CAMPAIGN IS READ IN-PROCESS, AND THE FIRST DRAFT READ IT FROM DISK. That draft is the
    reason this paragraph exists, because the failure was silent and read as a result. It parsed
    `docs/observability/book_growth_campaign.json` after the run -- but `_resolve_campaign`
    writes that path on an ABSOLUTE path from every process that assembles a book, and the live
    producer assembles one every ~25 minutes. So the 2,000 point reported `customer_years_
    committed = 1199.9, wins = 45`: not its own campaign at all, but the LIVE producer's, written
    over the top of it mid-run. It read as "the funnel is what bounds this range" -- a coherent,
    publishable, entirely false finding -- while the same point's wall clock and RSS (measured
    parent-side, and therefore uncontaminated) had just DOUBLED, which is what a bigger book
    actually looks like. Two of this run's own fields disagreed and only one of them was wrong.

    Ask who WRITES each side. `LAST_CAMPAIGN` is this process's own campaign and no other writer
    can reach it, so it is the only honest source here. The file is still compared against
    (`campaign_record_agrees`) precisely so a future divergence is REPORTED rather than adopted.
    """
    if founders is not None:
        # A SAMPLE of the book, for measurement only: the curriculum's own number stays in
        # docs/design/FOUNDER_BOOK.yaml. Every caller reads `lp.founder_accounts()` through the
        # module, so this binding is the one the book is drawn with.
        import simulation.live_population as lp
        lp.founder_accounts = lambda: int(founders)
    import simulation.net_new_acquisition as nna

    # Assignable because `plan_growth_campaign` reads the constant AT CALL TIME rather than
    # binding it as a default argument -- a correction made on 2026-08-24 precisely so that the
    # sensitivity of this dial could be measured. Without it every sweep silently measured 279.
    if budget > 0:      # 0 = the live budget, unchanged
        nna.SETTLEMENT_CUSTOMER_YEAR_BUDGET = float(budget)

    import tools.run_annual_report as rar
    from simulation.live_population import LAST_CAMPAIGN
    from tools.settlement_footprint_probe import a_run_is_in_flight

    producer_at_start = a_run_is_in_flight()
    heap_finish = _start_heap_sampler(heap_frames) if heap else None
    census_rows: list = []
    if census or marks:
        # Before the census, so its 2b-return walk wraps the mark and never sits inside it.
        _install_phase_marks(out_path.with_suffix(".phases.jsonl"),
                             lines=out_path.with_suffix(".lines.jsonl") if marks else None)
        _install_census(census_rows, spill=out_path.with_suffix(".census.json"), walk=census)
    t0 = time.monotonic()
    data = rar._run_and_extract(report_end=f"{end_year}-12-31" if end_year else None)
    elapsed = time.monotonic() - t0
    heap_row = heap_finish() if heap_finish else None
    producer_at_end = a_run_is_in_flight()

    by_year = LAST_CAMPAIGN.get("by_year", [])
    committed = LAST_CAMPAIGN.get("customer_years_committed")

    # The shared file is compared, never trusted. Equal is reassurance; unequal is the finding
    # that another writer reached this run's artefact, and it is reported rather than resolved.
    on_disk = None
    if CAMPAIGN_RECORD.exists():
        try:
            on_disk = json.loads(CAMPAIGN_RECORD.read_text(encoding="utf-8")).get(
                "customer_years_committed")
        except (OSError, json.JSONDecodeError):
            on_disk = None

    out_path.write_text(json.dumps({
        "budget": float(budget),
        "end_year": end_year,
        "child_wall_s": elapsed,
        "customer_years_committed": committed,
        "customer_year_budget_seen": LAST_CAMPAIGN.get("customer_year_budget"),
        "wins": sum(r.get("wins", 0) for r in by_year),
        "funnel_wins": sum(r.get("funnel_wins", 0) for r in by_year),
        "wins_refused_by_settlement_budget": sum(
            r.get("wins_refused_by_settlement_budget", 0) for r in by_year
        ),
        "accounts_after_final_year": by_year[-1]["accounts_after"] if by_year else None,
        "settlement_bound_years": [
            r["year"] for r in by_year if r.get("binding") == "settlement_engine"
        ],
        "years_reported": len(data.get("years", [])),
        # CONTAMINATION, recorded by the point that suffered it rather than inferred later. A
        # producer sharing this box competes for exactly the memory and CPU being measured, so a
        # point that overlapped one has an inflated wall clock and is not comparable with one
        # that did not. The guard at the parent only checks BEFORE a point starts; a producer
        # that arrives mid-run is invisible to it, and that is the case that actually happened.
        "producer_in_flight_at_start": producer_at_start,
        "producer_in_flight_at_end": producer_at_end,
        "campaign_record_agrees": (on_disk == committed),
        "campaign_record_on_disk_said": on_disk,
        "heap": heap_row,
        "founders_override": founders,
        "census": census_rows or None,
        "trace_spill": os.environ.get("SE_TRACE_SPILL") or "default",
        "output_sha256_by_key": _digest_by_key(data),
    }, indent=2) + "\n", encoding="utf-8")
    return 0


def _digest_by_key(data) -> dict | None:
    """sha256 of each top-level key of the run's output, so two points can be compared byte for
    byte (a change that must not move the book: the trace spill's off/on control) and a
    difference located to its key. Keys that differ between two runs of the SAME code are the
    run's own noise, and the comparison is read against that pair, not against nothing."""
    import hashlib
    if not isinstance(data, dict):
        return None
    return {k: hashlib.sha256(json.dumps(v, sort_keys=True, default=repr).encode()).hexdigest()
            for k, v in sorted(data.items())}


# ── The parent ───────────────────────────────────────────────────────────────────────────────

#: How often the parent reads the child's /proc status for the RssAnon peak. A poll interval,
#: not a domain quantity: half a second is ~2,600 reads over a 22-minute point.
RSS_SAMPLE_INTERVAL_S = 0.5


def _proc_rss_kb(pid: int) -> dict:
    """RssAnon/RssFile/RssShmem of `pid` in kB, or {} once it has exited."""
    try:
        text = Path(f"/proc/{pid}/status").read_text(encoding="utf-8")
    except OSError:
        return {}
    out = {}
    for line in text.splitlines():
        key, _, rest = line.partition(":")
        if key in ("RssAnon", "RssFile", "RssShmem"):
            out[key] = int(rest.split()[0])
    return out


def _wait_keeping_rss_peaks(pid: int) -> tuple[int, object, dict]:
    """Reap `pid` like `os.wait4`, polling its RssAnon/RssFile/RssShmem peaks (kB) meanwhile."""
    peaks = {"RssAnon": 0, "RssFile": 0, "RssShmem": 0}
    while True:
        done, status, usage = os.wait4(pid, os.WNOHANG)
        if done:
            return status, usage, peaks
        for key, kb in _proc_rss_kb(pid).items():
            peaks[key] = max(peaks[key], kb)
        time.sleep(RSS_SAMPLE_INTERVAL_S)


# ── The holder census: deep sizes by NAME, no tracer ─────────────────────────────────────────
#
# WHY NOT TRACEMALLOC: four traced points (30 Nov - 1 Dec) never returned, the last after 5 h with
# workers untraced. A census pays only when taken: it walks what a named root reaches and charges
# each object to the FIRST root that reaches it, so the sizes add up and never double-count. The
# 30 Nov prereg named holders by reading the loop, and one of them (the settled book as dict rows)
# had been columnar since 6450bfcbb2; this is the instrument that names them by measuring instead.

#: Taken again each time the process's RSS has grown this much past the last census. A poll
#: ratio, not a domain quantity: about eight censuses between a 1 GB and a 7 GB process.
CENSUS_RESNAP_RATIO = 1.25
CENSUS_TOP = 25


def _vm_kb(field: str) -> int:
    try:
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith(field + ":"):
                return int(line.split()[1])
    except OSError:
        pass
    return 0


def deep_sizes(roots, seen: set | None = None) -> list[tuple[str, int, int]]:
    """`[(name, bytes, objects)]` for each `(name, obj)` root, each object charged once, to the
    first root that reaches it. Modules, classes, functions and code are not walked: they reach
    every global in the program, and a census that charged the world to its first root would
    name a holder that holds nothing."""
    import gc
    import types

    skip = (type, types.ModuleType, types.FunctionType, types.BuiltinFunctionType,
            types.MethodType, types.CodeType, types.FrameType)
    seen = set() if seen is None else seen
    out = []
    for name, obj in roots:
        total = count = 0
        stack = [obj]
        while stack:
            o = stack.pop()
            i = id(o)
            if i in seen:
                continue
            seen.add(i)
            if isinstance(o, skip):
                continue
            try:
                total += sys.getsizeof(o)
            except TypeError:
                continue
            count += 1
            stack.extend(gc.get_referents(o))
        out.append((name, total, count))
    return out


def _module_roots(prefixes=("simulation.", "sim.", "company.", "saas.", "tools.")):
    """Every module-level value in the repo's packages, plus every `lru_cache`, as named roots."""
    import functools
    import gc
    import types

    roots = []
    for mname, mod in list(sys.modules.items()):
        if not mname.startswith(prefixes) or mod is None:
            continue
        for k, v in list(vars(mod).items()):
            if not isinstance(v, (type, types.ModuleType, types.FunctionType)):
                roots.append((f"{mname}.{k}", v))
    lru = functools._lru_cache_wrapper
    for o in gc.get_objects():
        # `type(o) is`, never `isinstance`: the heap holds weak proxies, and `isinstance` on a
        # dead one raises ReferenceError -- which ended the first census at phase 2b's return.
        if type(o) is lru:
            roots.append((f"lru:{getattr(o, '__module__', '?')}.{getattr(o, '__qualname__', '?')}",
                          o))
    return roots


def _census(label: str, roots, seen: set | None = None) -> dict:
    t0 = time.monotonic()
    rss_kb = _vm_kb("VmRSS")
    sizes = deep_sizes(roots, seen)
    mb = lambda b: round(b / 2**20, 1)  # noqa: E731
    named = sum(s for _, s, _ in sizes)
    top = sorted(sizes, key=lambda r: -r[1])[:CENSUS_TOP]
    return {"at": label, "rss_mb": round(rss_kb / 1024, 1),
            "vmhwm_mb": round(_vm_kb("VmHWM") / 1024, 1), "named_mb": mb(named),
            "census_s": round(time.monotonic() - t0, 1),
            "top": [[n, mb(s), c] for n, s, c in top]}


def _census_soft(rows: list, label: str, roots_fn, seen: set | None = None,
                 spill: Path | None = None) -> None:
    """One census, appended to `rows` and spilled to disk at once; a census that raises is
    recorded as its error and never ends the run it is measuring."""
    try:
        rows.append(_census(label, roots_fn(), seen))
    except Exception as exc:  # noqa: BLE001 -- the run outranks its instrument
        rows.append({"at": label, "error": f"{type(exc).__name__}: {exc}"})
    if spill is not None:
        spill.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")


def _install_census(rows: list, spill: Path | None = None, walk: bool = True) -> None:
    """Hook phase 2b's per-term fold (which `_main` calls once per settled term) to census
    `_main`'s own locals whenever RSS has grown `CENSUS_RESNAP_RATIO` past the last census, and
    phase 4c's call of phase 2b to census its result and the module roots when it returns.

    `walk=False` keeps only the per-fold RSS/VmHWM marks. A census walk SETS the peak it sits
    beside: at 400 founders every in-loop VmHWM step (435 to 1,902 MB) fell on the fold after a
    census and on no other fold, in both spill arms. Read a peak or a slope with marks only."""
    import simulation.run_phase2b as rp
    import simulation.run_phase4c_on_phase2b as r4c

    state = {"last_kb": 0}
    real_fold = rp.fold_to_days
    # RSS and VmHWM at EVERY fold, not only at a census: the 400-founder census saw VmHWM 1.1 GB
    # above RSS at its first fold and 1.9 GB above at its second, and only a mark per term says
    # which term the transient falls in. Two /proc reads a term; no walk.
    # One JSON row a line, appended: rewriting the whole list each fold is quadratic in terms.
    marks_path = spill.with_name(spill.name.replace(".census.json", ".folds.jsonl")) if spill else None
    n = [0]

    def fold(records):
        out = real_fold(records)
        kb = _vm_kb("VmRSS")
        row = [n[0], round(kb / 1024, 1), round(_vm_kb("VmHWM") / 1024, 1)]
        n[0] += 1
        if marks_path is not None:
            _append_row(marks_path, row)
        if walk and kb >= max(512 * 1024, state["last_kb"] * CENSUS_RESNAP_RATIO):
            frame = sys._getframe(1)
            if frame.f_code.co_name == "_main":
                local = dict(frame.f_locals)
                _census_soft(rows, f"phase2b term fold #{len(rows)}",
                             lambda: [(f"_main.{k}", v) for k, v in local.items()], spill=spill)
                del local
            del frame
            state["last_kb"] = _vm_kb("VmRSS")
        return out

    rp.fold_to_days = fold
    if not walk:
        return
    real_2b = r4c.run_phase2b

    def run_2b(*a, **kw):
        result = real_2b(*a, **kw)
        seen: set = set()
        _census_soft(rows, "phase2b returned: its result",
                     lambda: [(f"phase2b_result.{k}", v) for k, v in result.items()], seen, spill)
        _census_soft(rows, "phase2b returned: module roots not in its result",
                     _module_roots, seen, spill)
        return result

    r4c.run_phase2b = run_2b


PHASE_STEP_PREFIXES = ("build_", "generate_", "compute_", "close_", "emergent_")

#: The line sampler's period, and how long 2b must go without a term fold before it counts as
#: 2b's post-loop tail. P28's 800 point folded a term every ~1.8 s and then sat 956 s unmarked.
LINE_SAMPLE_S = 0.5
FOLD_QUIET_S = 10.0
#: The scopes the sampler reads, by the label of the mark that opens them.
LINE_SCOPES = ("2b", "4c:close_the_books", "extraction")


def _append_row(path: Path, row) -> None:
    """Append one JSON row as one line. A spill rewritten whole at every mark is quadratic: P28's
    800 point made 225,510 marks and rewrote a list that grew to 12.9 MB at each one."""
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def read_rows(path: Path) -> list:
    """The rows of a `.jsonl` spill. A torn last line (an OOMed point) is dropped, not raised."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            break
    return rows


def _frame_lines(frame) -> tuple[str, str | None]:
    """The innermost frame as `file:line function`, and the innermost one in this repo (not the
    probe) the same way. Relative to the repo where it is in it. Follows `f_back`; walks no heap."""
    root = str(PROJECT) + os.sep

    def name(fr) -> str:
        f = fr.f_code.co_filename
        return f"{f[len(root):] if f.startswith(root) else f}:{fr.f_lineno} {fr.f_code.co_name}"

    inner = name(frame)
    fr = frame
    while fr is not None:
        f = fr.f_code.co_filename
        if f.startswith(root) and not f.endswith("settlement_ceiling_probe.py"):
            return inner, name(fr)
        fr = fr.f_back
    return inner, None


def _install_phase_marks(spill: Path, lines: Path | None = None) -> dict:
    """RSS and VmHWM at each post-loop phase boundary: 4c start/end, 2b start/return,
    extraction start/end, and each `build_*`/`generate_*`/... step 4c calls by its module name.

    P26 put half the peak slope (0.31 MB/cy) after the last fold, and the fold marks end there.
    The interval whose VmHWM rises past the last fold's is the phase that holds the transient.
    Two /proc reads a boundary, no walk. One row a line in `point_*.phases.jsonl`, so an OOMed
    point still says which phase it died in.

    A 4c step called while 2b is running (2b's in-loop DD review calls `build_monthly_bills`
    through this module's name: 112,736 times at 800 founders) is not 4c and is not marked.

    With `lines`, a thread reads RSS and the main thread's innermost frame every LINE_SAMPLE_S
    while it is inside one of LINE_SCOPES -- inside 2b only once no term has folded for
    FOLD_QUIET_S, which is the post-loop tail -- and appends `[s, scope, RSS, VmHWM, innermost,
    innermost repo frame]` to `lines`. That names the line each P28 interval climbs on."""
    import threading

    import simulation.run_phase2b as rp
    import simulation.run_phase4c_on_phase2b as r4c
    import tools.run_annual_report as rar

    t0 = time.monotonic()
    state: dict = {"scopes": [], "in_2b": 0, "last_fold_s": None, "samples": 0, "stop": None}

    def now() -> float:
        return round(time.monotonic() - t0, 1)

    def mark(label: str) -> None:
        _append_row(spill, [label, round(_vm_kb("VmRSS") / 1024, 1),
                            round(_vm_kb("VmHWM") / 1024, 1), now()])

    def wrap(module, name: str, label: str) -> None:
        real = getattr(module, name)

        def marked(*a, **kw):
            if state["in_2b"] and label.startswith("4c:"):
                return real(*a, **kw)
            mark(f"{label} start")
            if label == "2b":
                state["in_2b"] += 1
            state["scopes"].append(label)
            try:
                out = real(*a, **kw)
            finally:
                state["scopes"].pop()
                if label == "2b":
                    state["in_2b"] -= 1
            mark(f"{label} end")
            return out
        setattr(module, name, marked)

    for name, fn in list(vars(r4c).items()):
        if name.startswith(PHASE_STEP_PREFIXES) and callable(fn):
            wrap(r4c, name, f"4c:{name}")
    wrap(r4c, "run_phase2b", "2b")
    wrap(rar, "run_phase4c_on_phase2b", "4c")
    wrap(rar, "extract_report_data", "extraction")

    real_fold = rp.fold_to_days

    def fold(records):
        out = real_fold(records)
        state["last_fold_s"] = time.monotonic() - t0
        return out
    rp.fold_to_days = fold

    if lines is not None:
        main_id = threading.get_ident()
        stop = threading.Event()
        state["stop"] = stop

        def sample_once() -> None:
            scope = next((s for s in reversed(tuple(state["scopes"])) if s in LINE_SCOPES), None)
            if scope is None:
                return
            if scope == "2b":
                last = state["last_fold_s"]
                if last is None or time.monotonic() - t0 - last < FOLD_QUIET_S:
                    return
            frame = sys._current_frames().get(main_id)
            if frame is None:
                return
            inner, repo = _frame_lines(frame)
            del frame
            _append_row(lines, [now(), scope, round(_vm_kb("VmRSS") / 1024, 1),
                                round(_vm_kb("VmHWM") / 1024, 1), inner, repo])
            state["samples"] += 1

        def loop():
            while not stop.wait(LINE_SAMPLE_S):
                sample_once()
        state["sample_once"] = sample_once
        threading.Thread(target=loop, name="line-sampler", daemon=True).start()
    return state


def measure(budget: float, scratch: Path, heap: bool = False,
            end_year: int | None = None, heap_frames: int = HEAP_NFRAMES,
            census: bool = False, founders: int | None = None, marks: bool = False) -> dict:
    """Run one point in a child and return wall clock, peak RSS and what it committed."""
    out = scratch / f"point_{int(budget)}.json"
    argv = [sys.executable, "-m", "tools.settlement_ceiling_probe",
            "--run-point", str(budget), "--out", str(out)]
    if heap:
        argv += ["--heap", "--heap-frames", str(heap_frames)]
    if end_year:
        argv += ["--end-year", str(end_year)]
    if census:
        argv += ["--census"]
    if marks:
        argv += ["--marks"]
    if founders is not None:
        argv += ["--founders", str(founders)]
    err_path = scratch / f"point_{int(budget)}.stderr"
    t0 = time.monotonic()
    with err_path.open("w", encoding="utf-8") as err:
        proc = subprocess.Popen(argv, cwd=str(PROJECT), stdout=subprocess.DEVNULL, stderr=err)
        # `os.wait4` is the only way to get the child's peak RSS after it has gone, and it
        # survives a kill -- which matters because the failure mode this probe is looking for at
        # the top of the range is an OOM, and an OOMed point that reports how much it was
        # holding when it died is a measurement, not a lost run.
        #
        # `ru_maxrss` is anon + file + shmem pages, and file pages are the kernel's to drop: a
        # slope on it charges the page cache to the book. So the parent also polls the child's
        # RssAnon/RssFile while it runs and keeps their peaks -- sampled, so a spike shorter
        # than the interval is missed and the anon peak is a FLOOR on the true one.
        status, usage, peaks = _wait_keeping_rss_peaks(proc.pid)
    elapsed = time.monotonic() - t0
    stderr = err_path.read_text(encoding="utf-8", errors="replace")

    row: dict = {
        "budget": float(budget),
        "wall_s": round(elapsed, 1),
        "peak_rss_mb": round(usage.ru_maxrss / 1024.0, 1),
        "peak_rss_anon_mb": round(peaks["RssAnon"] / 1024.0, 1) if peaks["RssAnon"] else None,
        "peak_rss_file_mb": round(peaks["RssFile"] / 1024.0, 1) if peaks["RssFile"] else None,
        "peak_rss_shmem_mb": round(peaks["RssShmem"] / 1024.0, 1),
        "rss_sample_interval_s": RSS_SAMPLE_INTERVAL_S,
        "exit_status": status,
        "ok": status == 0 and out.exists(),
    }
    if out.exists():
        row.update({k: v for k, v in json.loads(out.read_text()).items() if k != "budget"})
    else:
        row["stderr_tail"] = "\n".join(stderr.strip().splitlines()[-12:])
    row.update(cleanliness(row))
    return row


def cleanliness(row: dict) -> dict:
    """Is this point comparable with the others? FAIL-CLOSED on anything it cannot establish.

    A point that shared the box with the live producer measured two jobs, and a point whose
    campaign record was overwritten by another process measured somebody else's book. Either
    makes it unusable for a SLOPE while leaving it perfectly readable as a single observation --
    so the field is `clean`, not `ok`, and both are kept.

    Absent evidence is NOT cleanliness. A point recorded before this check existed carries none
    of these fields, and it is marked unclean with `reason: not recorded` rather than passing by
    default -- the missing-key fail-open is how a control ends up certifying exactly the runs it
    could not see.
    """
    if not row.get("ok"):
        return {"clean": False, "unclean_reasons": ["the point did not complete"]}
    reasons = []
    for key in ("producer_in_flight_at_start", "producer_in_flight_at_end"):
        if key not in row:
            reasons.append(f"{key}: not recorded")
        elif row[key]:
            reasons.append(f"{key}: pid {row[key]} -- competed for the memory being measured")
    if "campaign_record_agrees" not in row:
        reasons.append("campaign_record_agrees: not recorded")
    elif row["campaign_record_agrees"] is False:
        reasons.append(
            f"campaign_record_agrees: False -- another process wrote {CAMPAIGN_RECORD.name} "
            f"during this run (it said {row.get('campaign_record_on_disk_said')!r}), so this "
            f"point's committed customer-years are not its own")
    return {"clean": not reasons, "unclean_reasons": reasons}


def marginal_costs(rows: list[dict]) -> list[dict]:
    """Cost of the NEXT customer-year, between adjacent measured points.

    Never total/committed: the run's fixed cost is large and dividing the whole run by its
    customer-years charges the fixed part to the variable one, which over-states the marginal
    cost and therefore sets the ceiling too low. A pair whose committed customer-years did not
    move is reported as `null` rather than as a division by something near zero -- that pair is
    evidence the FUNNEL ran out, not evidence about cost.
    """
    good = [r for r in rows if r.get("clean") and r.get("customer_years_committed") is not None]
    good.sort(key=lambda r: r["customer_years_committed"])
    out = []
    for lo, hi in zip(good, good[1:]):
        d_cy = hi["customer_years_committed"] - lo["customer_years_committed"]
        row = {
            "from_customer_years": lo["customer_years_committed"],
            "to_customer_years": hi["customer_years_committed"],
            "delta_customer_years": round(d_cy, 1),
        }
        if d_cy < 1.0:
            row["marginal_s_per_customer_year"] = None
            row["marginal_mb_per_customer_year"] = None
            row["note"] = ("committed customer-years did not move between these budgets -- the "
                           "funnel, not the ceiling, is what bounds the higher one")
        else:
            row["marginal_s_per_customer_year"] = round((hi["wall_s"] - lo["wall_s"]) / d_cy, 4)
            row["marginal_mb_per_customer_year"] = round(
                (hi["peak_rss_mb"] - lo["peak_rss_mb"]) / d_cy, 4)
            # Absent on points measured before the anon leg existed -- None, never zero.
            if lo.get("peak_rss_anon_mb") and hi.get("peak_rss_anon_mb"):
                row["marginal_anon_mb_per_customer_year"] = round(
                    (hi["peak_rss_anon_mb"] - lo["peak_rss_anon_mb"]) / d_cy, 4)
            else:
                row["marginal_anon_mb_per_customer_year"] = None
        out.append(row)
    return out


def publisher_context(n: int = 20) -> dict:
    """The cadence and the publisher's own gate cost, from the publisher's record.

    Fails CLOSED and says so: with no record the probe cannot tell how much of the cycle is
    already spoken for, and a ceiling set as if the remainder were free is exactly the
    fail-open shape. `cadence_seconds` is None then, and `recommend` refuses to use a time
    budget at all rather than substituting a plausible one.
    """
    if not PUBLISH_DURATION_LOG.exists():
        return {"available": False, "reason": f"{PUBLISH_DURATION_LOG.name} not present"}
    rows = []
    for line in PUBLISH_DURATION_LOG.read_text(encoding="utf-8").splitlines()[-n:]:
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    if not rows:
        return {"available": False, "reason": "no parseable rows"}
    cadences = {r.get("cadence_seconds") for r in rows if r.get("cadence_seconds")}
    durations = [r["duration_seconds"] for r in rows if isinstance(r.get("duration_seconds"),
                                                                   (int, float))]
    return {
        "available": True,
        "rows_read": len(rows),
        "cadence_seconds": max(cadences) if cadences else None,
        # The MAX, not the mean. The cycle has to fit its worst recent case, not its typical one.
        "cycle_duration_worst_s": max(durations) if durations else None,
        "cycle_duration_median_s": sorted(durations)[len(durations) // 2] if durations else None,
        "ceiling_seconds_watched": max(
            (r["ceiling_seconds"] for r in rows if r.get("ceiling_seconds")), default=None),
        "note": ("`duration_seconds` here is the PUBLISH CYCLE the watcher timed, which is not "
                 "the same subject as this probe's run-only wall clock. It is reported as "
                 "context for how much of the cadence is already spoken for, and the "
                 "recommendation below charges the difference between the two as overhead "
                 "rather than assuming it is zero."),
    }


def recommend(rows: list[dict], pub: dict, headroom: dict, *, time_share: float,
              rss_share: float, publish_interval_s: float | None = None) -> dict:
    """What ceiling the measurement supports. Refuses rather than guesses.

    Two bounds, and the answer is the SMALLER -- a ceiling that fits the clock but not the
    memory is not a ceiling. Each is stated with the quantity it is derived from so a reader can
    see which one binds, because "which constraint binds" is the whole question the published
    `binding` reason exists to answer.

    THE TWO BOUNDS ARE NOT EQUALLY GOOD, AND SAYING SO IS THE POINT OF THIS DOCSTRING.

    MEMORY is a real, external bound. The guest's size is a fact this process cannot influence,
    so `peak_rss` against it is a constraint in the ordinary sense: exceed it and the kernel
    picks a victim. `oom_kills_total` in the headroom sample is the record of it having done so.

    TIME IS CIRCULAR AS THIS PROJECT CURRENTLY MEASURES IT, and the ceiling's own note walks
    into it. `background/suite_duration_watch.PUBLISH_CADENCE_SECONDS` is not a budget anyone
    chose -- its own comment says so: *"it is a measurement of how often runs actually arrive"*,
    taken as the median inter-arrival of `run_complete_*` markers. Run duration is what sets
    marker inter-arrival. So raising this ceiling makes runs slower, which makes markers arrive
    further apart, which RAISES the measured cadence, which enlarges the allowance a ceiling
    argued "against the cadence" is being checked against. The quantity moves with the answer
    (the same shape as a variance evaluated at the estimate), and it moves in the flattering
    direction: a slower run silences the gate-speed alarm by widening the interval that alarm
    compares against.

    The consequence for THIS function is not that time is ignored -- it is that time cannot be
    read off a measurement. `publish_interval_s` is therefore a CHOSEN publish interval, passed
    in and named, and when nobody passes one the time bound is reported as
    `chosen: false` with the measured cadence used only as a description of today. A reader
    can then see that the memory bound is evidence and the time bound is a preference, which is
    exactly the distinction the circularity above destroys if both are printed as "measured".
    """
    ok = [r for r in rows if r.get("clean")]
    if len(ok) < 2:
        unclean = [{"budget": r.get("budget"), "why": r.get("unclean_reasons")}
                   for r in rows if r.get("ok") and not r.get("clean")]
        return {"decidable": False,
                "reason": (f"{len(ok)} CLEAN point(s); a slope needs at least two. A contaminated "
                           f"point is still a valid single observation and is reported above -- "
                           f"it is only barred from the slope."),
                "unclean_points": unclean}

    marg = [m for m in marginal_costs(rows) if m.get("marginal_s_per_customer_year") is not None]
    if not marg:
        return {"decidable": False,
                "reason": ("no adjacent pair moved the committed customer-years, so the probe "
                           "measured no marginal cost at all -- the funnel bounds this range")}

    # The WORST observed marginal slope, not the mean: setting a ceiling from the friendliest
    # segment is how a probe recommends a value the box cannot actually carry.
    s_per_cy = max(m["marginal_s_per_customer_year"] for m in marg)
    mb_per_cy = max(m["marginal_mb_per_customer_year"] for m in marg)
    base = min(ok, key=lambda r: r["customer_years_committed"])
    base_cy = base["customer_years_committed"]

    out: dict = {
        "decidable": True,
        "worst_marginal_s_per_customer_year": s_per_cy,
        "worst_marginal_mb_per_customer_year": mb_per_cy,
        "measured_from": {"customer_years": base_cy, "wall_s": base["wall_s"],
                          "peak_rss_mb": base["peak_rss_mb"]},
        "bounds": {},
    }

    interval = publish_interval_s if publish_interval_s else pub.get("cadence_seconds")
    if interval:
        # The GATE's cost is charged, never assumed away. `run + gate <= interval` is the cycle,
        # and the gate is measured independently of this probe -- it is the publisher's own
        # record of its own duration, so it is the one part of the cycle neither circular nor
        # estimated. Its WORST recent value, because a cycle has to fit its bad days.
        gate_s = pub.get("cycle_duration_worst_s") or 0.0
        allowed_run_s = interval * time_share - gate_s
        cy_time = base_cy + (allowed_run_s - base["wall_s"]) / s_per_cy
        out["bounds"]["time"] = {
            "chosen": publish_interval_s is not None,
            "publish_interval_s": interval,
            "safety_share_of_the_interval": time_share,
            "measured_gate_worst_s": round(gate_s, 1),
            "allowed_run_s": round(allowed_run_s, 1),
            "customer_years": round(cy_time, 1),
            "circularity": (
                "NOT a measured constraint unless `chosen` is true. The fallback interval is "
                "`suite_duration_watch.PUBLISH_CADENCE_SECONDS`, which is measured FROM run "
                "inter-arrival -- so it grows when this ceiling grows. Read an unchosen time "
                "bound as a description of today, not as a bound."
            ),
        }
    else:
        out["bounds"]["time"] = {"decidable": False, "reason": pub.get("reason", "no cadence")}

    total_mb = headroom.get("total_mb")
    if total_mb:
        allowed_rss = total_mb * rss_share
        cy_rss = base_cy + (allowed_rss - base["peak_rss_mb"]) / mb_per_cy if mb_per_cy > 0 else None
        out["bounds"]["memory"] = {
            "guest_total_mb": total_mb,
            "guest_available_mb": headroom.get("available_mb"),
            "share_of_guest_the_run_may_hold": rss_share,
            "allowed_peak_rss_mb": round(allowed_rss, 1),
            "customer_years": round(cy_rss, 1) if cy_rss is not None else None,
            "note": ("share is of TOTAL, not AVAILABLE: the run has to fit beside daemons that "
                     "come and go, and sizing to a momentary `available_mb` sets a ceiling that "
                     "was true for one second."),
        }
    else:
        out["bounds"]["memory"] = {"decidable": False, "reason": "no total_mb from resource_headroom"}

    candidates = [b["customer_years"] for b in out["bounds"].values()
                  if isinstance(b, dict) and isinstance(b.get("customer_years"), (int, float))]
    if candidates:
        out["supported_customer_years"] = round(min(candidates), 1)
        out["binding_bound"] = min(
            (k for k, v in out["bounds"].items()
             if isinstance(v.get("customer_years"), (int, float))),
            key=lambda k: out["bounds"][k]["customer_years"])
        # WHETHER THE BINDING BOUND IS EVIDENCE OR A PREFERENCE, stated as a field rather than
        # left to whoever reads the JSON. A ceiling bound by memory is bound by the box; a
        # ceiling bound by an UNCHOSEN publish interval is bound by a number that will move
        # the moment the ceiling does, and a reader who cannot tell those apart will quote the
        # second as if it were the first.
        out["binding_bound_is_evidence"] = (
            out["binding_bound"] == "memory"
            or bool(out["bounds"].get("time", {}).get("chosen"))
        )
    else:
        out["decidable"] = False
        out["reason"] = "neither bound could be computed"

    # What the funnel can actually supply. A ceiling above this is inert -- worth SAYING,
    # because a ceiling raised past the supply reads on the page like a bigger book and is not.
    demanded = [r["customer_years_committed"] + 0.0 for r in ok
                if r.get("wins_refused_by_settlement_budget") == 0]
    if demanded:
        out["funnel_supply_customer_years"] = max(demanded)
        out["note_supply"] = ("at least one measured point refused nothing, so the campaign's own "
                              "demand is bounded here and a ceiling above it buys no accounts")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--budgets", type=float, nargs="+", default=[1200.0, 2000.0, 2800.0],
                    help="customer-year budgets to measure (default: 1200 2000 2800)")
    ap.add_argument("--time-share", type=float, default=0.5,
                    help="share of the publish cadence the RUN may take (default: 0.5)")
    ap.add_argument("--rss-share", type=float, default=0.25,
                    help="share of the guest's TOTAL memory the run may hold (default: 0.25)")
    ap.add_argument("--json", type=Path, default=REPORT_PATH)
    ap.add_argument("--force", action="store_true",
                    help="measure even with a producer run in flight (it will compete)")
    ap.add_argument("--publish-interval", type=float, default=None,
                    help="CHOSEN publish interval in seconds for the time bound. Omit and the "
                         "time bound falls back to the MEASURED cadence, which is circular "
                         "(see `recommend`) and is reported as `chosen: false`.")
    ap.add_argument("--reanalyse", type=Path, default=None,
                    help="recompute the marginals and the recommendation from an existing "
                         "report's measured points, without re-running anything. For when the "
                         "ANALYSIS was wrong and the measurement was not -- re-running three "
                         "full-window runs to fix a division is how a measurement gets "
                         "quietly rounded instead of recomputed.")
    ap.add_argument("--run-point", type=float, help="CHILD PROTOCOL: measure one budget")
    ap.add_argument("--out", type=Path, help="CHILD PROTOCOL: where the child writes its row")
    ap.add_argument("--heap", action="store_true",
                    help="trace each child with tracemalloc and report its largest holders")
    ap.add_argument("--heap-frames", type=int, default=HEAP_NFRAMES,
                    help="frames kept per traced allocation (fewer is cheaper, keys shallower)")
    ap.add_argument("--end-year", type=int, default=None,
                    help="truncate the window here (names holders cheaply; does not size them)")
    ap.add_argument("--census", action="store_true",
                    help="deep-size the run's named holders as RSS grows (no tracer)")
    ap.add_argument("--marks", action="store_true",
                    help="RSS and VmHWM at every term fold and phase boundary, and the line "
                         "sampler under 2b's tail, close_the_books and extraction, with no "
                         "census walk (the walk sets the peak it sits beside)")
    ap.add_argument("--founders", type=int, default=None,
                    help="draw a book of this many founders instead of FOUNDER_BOOK.yaml's "
                         "(a measurement sample; budget 0 keeps the live budget)")
    ap.add_argument("--scratch", type=Path, default=None,
                    help="child scratch dir (default ~/.cache/...); one per concurrent probe")
    args = ap.parse_args()

    if args.run_point is not None:
        if args.out is None:
            ap.error("--run-point requires --out")
        return run_point(args.run_point, args.out, heap=args.heap,
                         end_year=args.end_year, heap_frames=args.heap_frames,
                         census=args.census, founders=args.founders, marks=args.marks)

    from background.resource_headroom import sample
    from tools.settlement_footprint_probe import a_run_is_in_flight

    if args.reanalyse is not None:
        prior = json.loads(args.reanalyse.read_text(encoding="utf-8"))
        rows = prior["points"]
        # RE-JUDGED, not carried over. Cleanliness is derived from the point's recorded fields,
        # so a report written before the check existed -- or annotated afterwards from evidence
        # outside it -- gets the verdict its fields now support rather than the one it shipped.
        for r in rows:
            r.update(cleanliness(r))
        pub = publisher_context()
        prior["marginal"] = marginal_costs(rows)
        prior["publisher"] = pub
        prior["recommendation"] = recommend(
            rows, pub, prior.get("headroom_before") or sample(),
            time_share=args.time_share, rss_share=args.rss_share,
            publish_interval_s=args.publish_interval)
        prior["reanalysed_at_utc"] = datetime.now(timezone.utc).isoformat()
        args.json.write_text(json.dumps(prior, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(prior["recommendation"], indent=2))
        return 0

    scratch = args.scratch or (
        Path.home() / ".cache" / "synthetic-enterprise" / "settlement_ceiling_probe")
    scratch.mkdir(parents=True, exist_ok=True)
    snapshot = scratch / "book_growth_campaign.live.json"
    if CAMPAIGN_RECORD.exists():
        shutil.copy2(CAMPAIGN_RECORD, snapshot)

    headroom_before = sample()
    rows: list[dict] = []
    try:
        for budget in args.budgets:
            in_flight = a_run_is_in_flight()
            if in_flight and not args.force:
                rows.append({"budget": float(budget), "ok": False,
                             "skipped": f"producer run in flight (pid {in_flight})"})
                print(f"[skip] budget {budget}: producer in flight (pid {in_flight})", flush=True)
                continue
            print(f"[run ] budget {budget} ...", flush=True)
            row = measure(budget, scratch, heap=args.heap,
                          end_year=args.end_year, heap_frames=args.heap_frames,
                          census=args.census, founders=args.founders, marks=args.marks)
            rows.append(row)
            print(f"[done] budget {budget}: {row.get('wall_s')}s  {row.get('peak_rss_mb')}MB  "
                  f"cy={row.get('customer_years_committed')}  wins={row.get('wins')}  "
                  f"refused={row.get('wins_refused_by_settlement_budget')}", flush=True)
    finally:
        if snapshot.exists():
            shutil.copy2(snapshot, CAMPAIGN_RECORD)

    headroom_after = sample()
    report = {
        "artefact": "settlement_ceiling_probe",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "subject": ("simulation/net_new_acquisition.py::SETTLEMENT_CUSTOMER_YEAR_BUDGET, measured "
                    "on the live path's own compute (tools.run_annual_report._run_and_extract, "
                    "full window unless end_year is set, not --fast) -- the same call "
                    "background/sim_runner.py makes"),
        "end_year": args.end_year,
        "git_head": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(PROJECT),
                                   capture_output=True, text=True).stdout.strip(),
        "headroom_before": headroom_before,
        "headroom_after": headroom_after,
        "points": rows,
        "marginal": marginal_costs(rows),
        "publisher": publisher_context(),
        "recommendation": recommend(rows, publisher_context(), headroom_before,
                                    time_share=args.time_share, rss_share=args.rss_share,
                                    publish_interval_s=args.publish_interval),
    }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {args.json}")
    print(json.dumps(report["recommendation"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

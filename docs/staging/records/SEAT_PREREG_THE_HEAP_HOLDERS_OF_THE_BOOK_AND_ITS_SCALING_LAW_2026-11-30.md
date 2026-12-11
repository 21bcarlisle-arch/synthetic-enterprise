**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# Pre-registration: the book's heap holders and its scaling law (2026-11-30)

Written BEFORE the runs return. Item `seat-finding-why-the-book-cannot-scale-past-400-supply-points-is-unmeasured`,
step 1 only. Measure, build nothing.

## The runs

- Worktree `/var/tmp/se-heap-probe-20261130` at origin `2dbd16d07b`, current shape
  (`founder_unit: supply_points`). The only difference from origin is `tools/settlement_ceiling_probe.py`
  gaining `--heap` (tracemalloc, 16 frames, holders keyed by the innermost repo frame, snapshot
  re-taken each time the traced total grows 10%).
- Two full-window points, traced: budgets **1,000** and **2,000** customer-years, run concurrently
  as two `launch_long_job` units. Traced bytes are per process, so neither run (nor the producer)
  can contaminate the other's holders; their wall clocks are contaminated and are not read.
- Low budgets because tracing roughly doubles the footprint and the producer shares the box. The
  holders' per-cy slope between the two points is what extrapolates; the budget only sets the
  sample rate over the same book (`accounts_after_final_year` has not moved with budget in any
  past sweep).

## What already exists, read before predicting

Untraced RSS, two points per code version (`docs/observability/settlement_ceiling_slope_*.json`):

| Code | Points (cy → MB) | Marginal MB/cy | Average MB/cy at top |
|---|---|---|---|
| 9 Oct `da944e500` | 4,399 → 3,221; 4,994 → 3,896 | 1.13 | 0.78 |
| 20 Oct `7858b89a6` | 6,997 → 4,444; 7,699 → 5,113 | 0.95 | 0.66 |
| 25 Oct `7a692b47ae` | 7,699 → 5,556; 8,399 → 6,254 | 1.00 | 0.74 |

Marginal above average at every version means the curve is **convex in customer-years**: a linear
cost with any non-negative fixed part cannot have marginal > average. This is already a reading,
not a prediction: the cost is worse than linear in settled customer-years.

## Predictions

1. **The largest holder is whole-window half-hourly series per settled premise**, in settlement
   or the fabric-trace path the 7 Oct finding named, at ≥ 40% of the traced peak.
2. Traced marginal 0.5-1.1 MB per customer-year. One float64 half-hourly year is 0.134 MB, so this
   is about 4-8 such series held per settled customer-year for the whole run.
3. The three largest holders are all **accidental** (held for the window when a reader needs only
   an aggregate), not necessary.
4. At least one holder grows faster than linearly in customer-years (the convexity above has to
   live somewhere).

## The 7,700 grading, stated now

3267775ca predicted 6,050 ± 150 MB. The one run at that point returned **6,525.2 MB**, flagged
unclean because a producer was in flight at start and end. `ru_maxrss` is the child's own
resident set: a co-resident producer cannot add pages to it, only push them to swap (which lowers
it; swap free rose during that run). So the contamination cannot explain an overshoot. Graded
now: **missed, high, by ~325 MB beyond the band**, provisional until a clean re-run. The clean
re-run is the next long job once the traced pair frees the memory.

## Deviation, 30 Nov 22:27Z: neither traced point returned, and both are stopped

- **1,000 point** (`longjob-heap-holders-1000`): started 05:10Z, stopped 13:18Z after 8 h 08 min wall
  clock (2 d 18 h CPU, 8.7 GB peak, 2.8 GB swap peak). It wrote no `point_1000.json`. Its only output
  is `s1000/point_1000.stderr`, which holds the PyTensor no-g++ warning and nothing else.
- **2,000 point** (`longjob-heap-holders-2000`, pids 3976959 and 3976975): started 09:55Z and stopped
  by the seat at 22:26:52Z, after 12 h 31 min wall clock. It used 2 d 22 h CPU and peaked at 6.4 GB
  memory and 2.0 GB swap. It was holding 2.7 GB resident, 1.5 GB swapped. It had declared 120 min and
  6,000 MB to the runner, so it ran at 6.2x its declaration. Its last state was still running, with
  `/var/tmp/se-heap-out/s2000/point_2000.stderr` (240 bytes, the same PyTensor warning, untouched
  since 09:55Z) as its only output. It wrote no `point_2000.json` and no holder snapshot.
- **Why it was stopped:** sim-runner had deferred every cycle on this unit's declared 6,000 MB plus the
  anchor15 arms' 11,200 MB. No book had launched on code descending from 6403750a49 (B8) or
  c4117de700 (OCC SVT exit notice). A traced run that returns nothing after 6x its budget is
  blocking the cheapest supplier read for no output.
- **What this does to the predictions:** P1-P4 are **ungraded, not refuted**. No holder was observed.
  The one thing learned: under tracemalloc's 16-frame tracing, a 2,000 cy full-window book costs more
  than 12.5 h of wall clock on a shared box. A re-run must trace fewer frames or sample a shorter window,
  or it must declare a realistic duration (at least 15 h) so the runner can plan round it. The 7,700
  re-grade above is still owed.

## Re-design, 30 Nov 23:05Z, filed before any truncated point runs

The full-window traced method did not return at 1,000 or 2,000 cy, and a full-window 200 cy point
does not fit beside the anchor15 arms. At 23:07Z the arms held 8.5 GB, about 10.4 GB was available,
and the runner expected 2.6 GB more growth from the arms. The 1,000 traced point peaked at 8.7 GB.
So holder *identity* and holder *size* are split:

- **Names the holders (now, beside the arms):** `--budgets 200 --heap --heap-frames 8 --end-year
  2017`. Two settled years at a 200 cy budget, 8 frames instead of 16. Which lines allocate does not
  depend on the window; how much they hold does. The tool gains `--end-year` and `--heap-frames` for
  this.
- **Sizes them (after the arms exit and after the next book launches, one at a time):** the same at
  `--end-year 2019`, then full-window 400 and 800 cy untraced. These give the slope in years and in
  customer-years.

Predictions for the 2017 point, made before it runs:

5. It returns within 90 min. If it does not, the tracer, not the window, is the cost, and the next
   step is `--heap-frames 4`.
6. P1 restated for a short window: the largest repo-keyed holder is a per-premise half-hourly
   series, in `simulation/` settlement or the fabric-trace path. It takes 25% or more of the traced
   peak. The share is smaller than P1's 40% because the fixed import and market-data heap is a
   larger fraction of a two-year run.
7. Market and world data loaded once (prices, weather, curves) is among the top three. It is
   **necessary**, and it is flat in book size. If it is the largest holder, the book's cost is not
   in the book, and R6 (index once) is the lever, not R8 (stream).

## Prediction 8, 30 Nov 23:09Z, from arithmetic, written before the 2017 point launched at 23:10:03Z

`FabricDemandSeries` (`simulation/fabric_demand_path.py:265`) holds three `dict[date ->
list[48 floats]]` series per fabric-eligible premise, for the whole window. Sized with
`sys.getsizeof` at real dimensions (365 days x 48), one series-year with distinct floats is
0.596 MB. The PV series is all `0.0` for a premise without PV, and `0.0` is a shared object, so it is
0.183 MB. Electricity plus gas, with PV shared at zero, is **1.37 MB per premise-year**. The unmeasured
founders slope in the 7 Oct finding is 1.35 MB per settled customer-year. The same three series as
`float32` arrays would be 0.20 MB per premise-year.

8. The top repo-keyed holder at the 2017 point is the list construction inside
   `build_fabric_series` / `build_fabric_series_for_site`, or the unpickling of its results in
   `simulation/fork_map.py`. Its traced bytes are 1.2 to 1.6 MB per fabric-eligible premise per
   window-year. If this holds, the holder is **accidental in its representation, not in its
   content**: settlement needs the half-hours, but not as boxed Python floats. That is R6's cost
   class: build once into compact arrays. It is not R8's.

**Correction to P8, 23:16Z, before the point returns.** P8's premise was wrong. Since `046c6a9b14`
(`array('d')`) and `f12ba4b900` (`array('f')`), each day of the trace is a 48-float `array('f')` of 272
bytes, not a list of boxed floats. The date key is one string shared by the four dicts. As built
today, a fabric premise-year holds **0.36 MB** (sized the same way), not 1.37 MB. P8 is withdrawn
as stated. The fabric trace can explain at most about a third of the 1.00 MB/cy marginal measured on
25 Oct, so most of the per-cy cost is held somewhere the point has to name. The match between 1.37
and 1.35 was a coincidence of the old representation. Revised, it is 8'. The fabric-trace holder
is 0.3 to 0.45 MB per eligible premise-year. It is in the top three, and it is not the largest.

## Deviation, 1 Dec 00:13Z: the tracer was running in every fork worker, and that is the slowness

`longjob-heap-holders-200-e2017` (launched 23:10:03Z) was stopped at 1 h 02 min, unreturned: 3.5 GB
peak, 7 h 44 min CPU. Eight `simulation.fork_map` workers had each been at 100% CPU for 57 min. A
fork inherits `tracemalloc`, so every worker traced every allocation at 8 frames. Its allocations
never reach the parent's snapshot; only the unpickled results do. The tracing cost the run and
bought nothing. This is the likely reason the 1,000 and 2,000 cy points never returned, since they
had 16 frames in every worker. P5 is **refuted in its cause, not its window**: the cost was
inherited tracing, not the frame count. The probe now calls
`os.register_at_fork(after_in_child=tracemalloc.stop)`. Checked both ways in a fork pool: workers
trace without the hook (`[True, True]`), do not with it (`[False, False]`), and the parent keeps
tracing. Relaunched unchanged otherwise. P6 to P8' stand.

## Deviation, 1 Dec 05:34Z: the fork fix did not save the 2017 point, and tracing a book is retired

`longjob-heap-holders-200-e2017b` (launched 00:12:48Z, with the at-fork stop) was stopped by the seat at
05:34Z after 5 h 21 min wall clock, against 45 min declared: 7x, past the 3x stop rule. It used 5 h 26 min
CPU, peaked at 5.9 GB and 584 MB swap, and held 1.8 GB resident when stopped. Its only output is
`s200e2017b/point_200.stderr`, the same 240-byte PyTensor warning. There was no `point_200.json` and no
holder snapshot. P5 is **refuted**: the at-fork stop was real but was not the cost. CPU time roughly equal
to wall time means the parent alone was tracing for five hours. P6, P7 and P8' stay **ungraded**.

So no traced point on any window has returned: 1,000, 2,000, 200-to-2017 and 200-to-2017 with untraced
workers. **tracemalloc on a book is the wrong instrument, and no third traced point is launched.** The
holders are named below by reading what the run loop keeps across years. They are sized by arithmetic,
and that arithmetic is checked against an RSS curve that only observes.

## The three holders that grow with customer-years, named by reading the loop

1. **The settled book `all_records`** (`simulation/run_phase2b.py:6360`). `fold_to_days` turns each term
   into one `dict` per (customer, commodity, day), and the list keeps every row until phase 4c closes the
   books (`simulation/run_phase4c_on_phase2b.py:421`). The term record has 23 literal fields
   (`simulation/hedged_settlement.py:122-381`). The loop adds 11 more (`rec["..."] =` in `run_phase2b`)
   and the fold adds 4, so there are at least 38. With `sys.getsizeof` on a 40-field float dict, a row is
   1,792 B, which is **0.65 MB per commodity-customer-year**. At 60 fields it is 3,024 B, or 1.10 MB. Most
   of that is the dict shell and boxed floats, not the content: the same row as a 40-column float32
   array is 160 B. This is **accidental in representation**, P8's class with a different holder.
   - **P9 (arithmetic, before any measurement):** `all_records` is the largest holder. It holds 0.6 to
     1.2 MB per settled customer-year, enough to carry the whole 1.00 MB/cy marginal measured on 25 Oct
     by itself.
2. **The fabric trace** (`FabricDemandSeries`, built by `build_fabric_series_for_site` in `_main`,
   `run_phase2b.py:2255`). It is 0.36 MB per fabric-eligible premise-year as built today (P8', above). It
   is built for the whole window **before** settlement starts, so it scales with premises x window, not
   with settled years.
3. **Phase 4c's per-account views, built while 1 and 2 are still held.** These are `bills`,
   `billed_read_events`, the DD collection, balance and level books, and `credit_refund_log`
   (`run_phase4c_on_phase2b.py:34-216`). Each is a dict per account-month or per event: about 12 to 30
   dicts per customer-year, so about 0.05 to 0.15 MB/cy at 2 to 5 KB a dict. They are smaller per cy
   than 1. They matter because they **stack on top of** 1 at the one moment the run peaks. Peak RSS is
   1 + 2 + 3 together, not the largest of them.

None of the three is obviously superlinear, so P4 (convexity) has no named home yet. The candidate to
check first is a phase-4c pass that re-walks `all_records` per account.

## Measurement plan: no traced job, no new job

The plan is to observe the **sim-runner's next book** once it launches, not a new run. An observer in the
shape of `tools/sample_gate_rss_premium.py` (VmHWM plus the tree-sum VmRSS from `/proc`, every 10 s,
with a deadline) is pointed at the producer's pid. Each sample is joined by timestamp to the run's own
stdout progress lines. The three holders separate **in time**, so a single RSS curve sizes each one:

- **Holder 2:** the RSS step between the end of the population build and the first settled term,
  divided by fabric premise-years (the run's own counts).
- **Holder 1:** the RSS slope across the settlement loop, per settled customer-year on the campaign's
  own `customer_years_committed` by year, after holder 2's step is taken off. P9 is graded here.
- **Holder 3:** the rise from the end of phase 2b to the run's VmHWM inside phase 4c, divided by
  customer-years.

The cross-check is arithmetic: the row count (settled customer-commodity-days, from the campaign's own
committed customer-years) x the `getsizeof` of one real folded row. No run output carries `all_records`,
so the row's size comes from `fold_to_days` on one in-process term in a test, not from a book. If holder 1's slope and that product
disagree by more than 30%, the field count above is wrong, and that disagreement is the next thing to
read. This plan was written before the curve was taken, and P9 is graded against it.

## Correction and re-design, 9 Dec 00:10Z: holder 1 was already fixed, and a census replaces the tracer

**Correction, beside the claim.** Holder 1 above sizes `all_records` as one `dict` a row (1,792 B).
That has been false since `6450bfcbb2` (8 Oct): the settled book is a `RecordTable`
(`simulation/record_table.py`), typed columns at about 260 B a row. The section above was written
seven weeks after that landed and did not check `git log -S` on the holder. **P9 is withdrawn as
stated.** At 400 supply points over ten years (~1.5 M daily rows) the book is about 0.4 GB, and the
fabric trace (P8', 0.36 MB per premise-year) is about 0.9 GB. That is ~1.3 GB of the ~7.0 GB VmHWM
the P1 child (`/var/tmp/p1book-driver`, book 61118) held at 2 h 18 m. **Most of the peak has no
named holder.** The 8 Dec steer built its main work on holder 1; it is corrected in focus.

**The instrument.** `tools/settlement_ceiling_probe.py --census --founders N`: no tracer. Each time
RSS grows 25%, it deep-sizes `_main`'s own locals by name, hooked at the per-term fold. Each object
is charged once, to the first root that reaches it. When phase 2b returns, it sizes the result's keys,
then every repo module global and `lru_cache` not already charged. Two queued long jobs at budget
scaled with the book: 40 founders / 500 cy (10%) and 80 founders / 1,000 cy (20%).

**Predictions, before either returns:**

10. Named bytes at the last in-loop census cover 50 to 80% of RSS. The rest is allocator
    fragmentation and native (numpy/PyTensor) memory the walker cannot see.
11. The largest named holder in `_main`'s locals is **not** `all_records`. It is a per-account
    structure keyed by customer and growing with terms (a log, a history or a per-term cache), at
    two or more times `all_records`' bytes.
12. At least one `lru_cache` or module-level dict ranks in the top five at phase 2b's return. It
    is flat in book size (P7 restated).
13. Between the 40 and 80 points, the top holder's bytes grow by 1.8x to 2.2x (linear in book),
    not more. If one grows past 2.5x, that holder is where the convexity lives.

## The census returned (9 Dec 02:18Z), and the trace spill is pre-registered before its points run

**What the census found.** Three points (`/var/tmp/se-ceiling-census/f{40,80,400}.json`; 40 and 80 ran
concurrently and are marked unclean on the shared campaign file only; 400 is clean). The largest
named holder in `_main`'s locals is `fabric_series_by_customer`, the whole-window fabric traces:
157 MB at 40 founders, 283 MB at 80 and 1,430 MB at 400. That is linear at about 3.5 MB per founder, and
at 400 it is 1.6x the 0.9 GB estimate above. Next are `all_records` (254 MB in-loop, 664 MB at
return), `treasury_drawdown` (151 MB in-loop, 274 MB at return, 5.7 M objects) and the per-customer
weather means (78 + 73 MB). The flat holders are the tariff indexes (215 MB), the weather world
(208 MB) and the siting OA cache (141 MB). At 400 the named bytes in-loop are 2.70 GB of 3.60 GB RSS
(75%). The 5.49 GB VmHWM was reached between the first and second in-loop censuses, so the peak
is a transient spike about 1.9 GB above the steady loop. The census does not yet name it.

Grading: **P10** (named 50-80%) holds, at 75%. **P11** is refuted as stated. The largest
holder is per-PREMISE and whole-window, not per-account-and-term, at 5.6x `all_records` in-loop.
**P12** holds: `tariff_engine._INDEXES`, `_WORLD` and `_oa_cache` are in the top five and flat
across 40, 80 and 400. **P13** holds: the top holder grows 1.80x from 40 to 80 founders.

**The fix (built in the probe worktree `/var/tmp/seat-spill-probe`, held at the gate; see the finding):** `fabric_providers_for_book` writes each premise's three float32
day-arrays to a file under `/var/tmp` (not `/tmp`, which is tmpfs) and reads a day back with `pread`.
The file is unlinked once opened. `SE_TRACE_SPILL=0` keeps the heap path. The probe now records a
sha256 per top-level key of the run's output.

**Predictions, written before any spilled point has run:**

14. At 40 founders, spill on against spill off: every output key's digest is identical. If a key
    differs, a spill-off/spill-off pair is read first. A key that differs only on/off is a defect,
    and the spill does not ship on by default.
15. At 40 founders, `fabric_series_by_customer` at the first in-loop census falls from about 157 MB
    to under 25 MB, and peak RssAnon falls by at least 100 MB.
16. At 400 founders, peak RSS falls from 5.49 GB to 4.3 GB or below, and the first in-loop
    census's named bytes fall by at least 1.2 GB.
17. Wall time moves by less than 10% at 40 founders, measured on the off/on pair run side by side.

## The 40-founder off/on pair, graded (9 Dec ~18:45Z), and the spill goes on by default

Raw: `/var/tmp/se-spill-pair/f40_{off,on}.json` and `s40_{off,on}/point_500.{json,census.json}`. Both
arms ran the salvaged spill build (9556ec100a; the 03:08Z landing unit had failed, so the spill was
never on origin until this landing), on the same book (founders 40, budget 500).

| | off | on |
|---|---|---|
| Output keys, sha256 equal | 141 | 141 (none differs) |
| `fabric_series_by_customer`, first in-loop census | 156.6 MB | 1.8 MB |
| RSS at first in-loop census | 1,456 MB | 1,282 MB |
| VmHWM at first in-loop census | 1,731 MB | 1,545 MB |
| Peak RssAnon (whole run) | 1,866 MB | 1,879 MB |
| Wall (parent / child) | 674 s / 661 s | 665 s / 646 s |

- **P14 holds.** Every one of the 141 top-level output keys has the same digest off and on, so no
  off/off pair is needed. `SPILL_BY_DEFAULT` is now `True`.
- **P15 holds on the holder and is refuted on the peak.** The holder falls from 157 MB to 1.8 MB,
  and in-loop RSS falls by 174 MB. But peak RssAnon rose by 13 MB rather than falling by 100 MB.
  Why: at 40 founders the run's peak is not reached in the loop. VmHWM is 1,731 MB through phase 2b's
  return and 2,004 MB (off) / 1,983 MB (on) only at the last census, which walks the module roots after
  2b returns. So the 40-founder peak is set after the traces are already gone, either by the
  post-loop result or by that census walk itself. I did not foresee this when writing P15. The peak
  leg should have been keyed to the in-loop VmHWM, which fell by 186 MB.
- **P17 holds, and it is a side-by-side reading.** The item that drew this grade said the arms ran
  at different times. They did not: the headroom stamps show off from 17:42:42 to 17:53:56 and on
  from 17:43:15 to 17:54:19, so they ran concurrently on the same machine. Wall moved −1.4% (parent)
  and −2.3% (child), inside 10%. Both arms were equally contended, so this bounds the spill's cost
  and does not measure an uncontended wall.
- **P16 has not run.** It needs the 400-founder point with spill on, which is queued below.

## The transient peak, and the curve: predictions before the points run

At 400 founders (spill off, `/var/tmp/se-ceiling-census/s400`) VmHWM was already 1.08 GB above RSS
at the first in-loop census (3,943 vs 2,862 MB), and 1.89 GB above at the second (5,491 vs 3,600 MB).
So there are at least two transients, one before term fold #0 and one between #0 and #1. The census
cannot locate them, because it fires only when RSS has grown 25% and walks only at a fold. Lowering
`CENSUS_RESNAP_RATIO` would only add walks at the same points. Instead the probe now writes RSS and
VmHWM at **every** fold to `point_<budget>.folds.json`: two /proc reads a term, and no walk.

Rival explanations, ranked:
- (a) A per-term working set in phase 2b's settlement of a term, whose size scales with the book.
- (b) The fabric build's own transient: the heap traces plus the forked pool's hand-back while
  `fabric_providers_for_book` runs. This is weak, because `pool.map` unpickles one result at a
  time, but it would vanish with the spill.

**Predictions:**

18. (P16 restated, unchanged) At 400 founders with spill on, peak RSS ≤ 4.3 GB, and the first in-loop
    census's named bytes fall by ≥ 1.2 GB against 2,093 MB.
19. With spill on, the VmHWM−RSS gap at the first in-loop census stays above 0.5 GB at 400 founders,
    meaning (b) is not the transient. If it falls below 0.5 GB, (b) was the transient and the spill
    removed it.
20. The fold marks put the largest single VmHWM step in one term, not spread across terms, and that
    term is among the first three of the run.
21. Peak RSS is linear in customer-years over 400/800/1,600 founders, with a slope with spill on of
    ≤ 0.55 MB per customer-year. The spill-off slope from the 40→400 census is about
    (5,491 − 1,986) / (5,000 − 495) ≈ 0.78. The 3,200 point is not queued until 800 and 1,600 have
    given that slope, so its declared peak is a projection rather than a guess.

## The 400 pair on one tree (director steer, 9 Dec 20:10): predictions before either arm finishes

P18 grades the 400 spill-on point against the 30 Nov spill-off census, which ran on an older tree and
recorded no key digests. The steer asks for a pair on one world and one seed, so a spill-off arm now
runs in the same worktree (`/var/tmp/se-spill-curve`, base 62754ccb9 plus the spill as landed in
e27846c1). The on arm is `longjob-spill-curve-f400` (started 19:59Z) and the off arm is
`longjob-spill-pair-f400-off` (`SE_TRACE_SPILL=0`, started 20:18Z). Their artefacts are
`/var/tmp/se-spill-curve-out/f400.json` and `f400_off.json`. The arms overlap only in part, so their
wall clocks are not compared. Peak RSS and VmHWM are each arm's own.

22. All top-level output keys have equal `output_sha256_by_key` off and on, as at 40 founders (141 of
    141). If any key differs, `SPILL_BY_DEFAULT` goes back to `False` and the differing keys are
    published as the finding. No off/off noise pair exists at 400, so a difference is not excused as
    noise until one is run.
23. Peak RssAnon on is below peak RssAnon off by at least 1.0 GB, the 400-founder traces measured at
    1,430 MB less the census's allowance. That is the movement the 40-founder pair could not show,
    because there the peak was set after phase 2b. If the gap is under 0.3 GB, the ceiling is not set
    by the traces at 400 either, and the next census targets the post-phase-2b peak and the 1.9 GB
    transient (the steer's step 3).

## The 400 pair, graded (10 Dec ~00:58Z): the transient is the census, and the curve reruns without it

Raw: `/var/tmp/se-spill-curve-out/f400.json` (on) and `f400_off.json` (off, `SE_TRACE_SPILL=0`), with
`s400{,_off}/point_5000.{census,folds}.json`. Both arms ran on 62754ccb9a plus the spill, on the same
book (400 founders, budget 5,000, 4,999.6 customer-years, 232 wins, 853 accounts). Both are marked
unclean, because a producer (pid 446174) was in flight at their start. That costs the wall clocks,
not the peaks: each peak is the arm's own `ru_maxrss`. The 30 Nov off point is
`/var/tmp/se-ceiling-census/f400.json` on 66aa21fb7e.

| | on | off, same tree | off, 30 Nov tree |
|---|---|---|---|
| Output keys, sha256 equal | 142 | 142 (none differs) | not recorded |
| Peak RSS / peak RssAnon (MB) | 5,493 / 5,432 | 7,144 / 7,131 | 5,491 / 5,458 |
| First census: RSS / VmHWM / named (MB) | 1,640 / 2,075 / 666 | 3,139 / 4,213 / 2,147 | 2,862 / 3,943 / 2,093 |
| VmHWM at fold 0, before any census walk | 1,640 (gap 0) | 3,146 (gap 8) | not marked |
| Largest RSS at any fold mark (MB) | 3,384 | 4,986 | not marked |

**What the fold marks show.** The run writes RSS and VmHWM at all 11,589 term folds. VmHWM rose at
exactly 4 folds in the on arm (+435, +1,077, +576 and +1,766 MB, at folds 1, 2,021, 5,571 and 10,923)
and at 3 folds in the off arm (+1,067, +1,902 and +1,029 MB, at folds 1, 3,884 and 11,162). Each one
is the fold right after a census fired. The census rows' RSS equals the preceding mark's RSS, to
0.1 MB. Those steps add up to the whole in-loop rise in VmHWM: 3,853 MB on and 3,998 MB off. No
other fold of either arm moved VmHWM at all.

So **the transient is the census itself.** `deep_sizes` holds a `seen` set over millions of objects,
plus `getsizeof` and traversal state, and it walks for 4 to 25 s. The 1.1 GB and 1.9 GB "gaps"
the 30 Nov point reported were its own walks, and so was every peak this prereg has graded at 400.
The parent's 0.5 s RssAnon sampler cannot avoid it, because the walks last seconds. Neither rival
(a) nor (b) was right. The instrument I wrote did not occur to me as a rival.

So the run's own peak at 400 with spill on is **not measured**. The fold marks put a floor of
3,384 MB on it (the largest in-loop RSS), and the census sets a ceiling of 5,493 MB. Post-loop RSS
(3,654 / 4,031 MB) was read after two census walks, so it is no cleaner.

Grading:
- **P16 / P18 split.** The named leg holds: first-census named bytes fall from 2,093 to 666 MB
  (−1,427; −1,480 against the same-tree off arm), past the 1.2 GB asked. The peak leg is
  **refuted as measured**: 5,493 MB against ≤ 4,300. It was a census's peak, so it is asked again,
  without the census, as P24.
- **P19 is refuted in its inference.** The gap at the first census is 435 MB, under 0.5 GB, and by
  its own rule that would make (b), the fabric build, the transient. The marks refute that: VmHWM
  equals RSS at fold 0 in the on arm and is 8 MB above it in the off arm. So neither arm had a
  pre-loop transient, and the 435 MB is census #0's walk.
- **P20 holds on "one term" and is refuted on "first three".** The largest step is a single fold,
  but it is fold 10,923 on and fold 3,884 off. The term is incidental: the step is the census.
- **P22 holds.** All 142 keys (141 at 40 founders, plus one the tree has added since) have equal
  digests. `SPILL_BY_DEFAULT` stays `True`.
- **P23 holds, on both readings.** Peak RssAnon on is 1,699 MB below off, though both peaks are
  census peaks. The run's own largest in-loop RSS is 1,603 MB lower (3,384 against 4,986), and that
  reading contains no census.
- **P21 is not graded, and the curve as queued would have measured the census.** f800 was
  stopped at fold 2,651 (2,392 MB RSS), and the queued f1600 launcher with it, at 22:29:28Z. It was
  not an OOM. The user manager stopped every unit at that second, seat-executor and worker-tick
  included. The worktree they ran in (`/var/tmp/se-spill-curve`) has since been reaped. With
  `--census`, each point's peak is the largest walk, which grows with the heap walked. A slope over
  those points would be the instrument's slope.

**The instrument change.** `settlement_ceiling_probe --marks` writes the fold marks and never walks
(`tests/tools/test_the_ceiling_probe_reads_a_peak_without_its_census.py`, mutation-proven: with the
walk guard removed, the marks-only arm censuses and the test goes red). The holders are already
named at 400. From here, peaks and slopes are read on marks-only points, and a census runs only
when a holder is the question.

**Predictions, written before any marks-only point has run:**

24. (P18's peak leg, asked again) At 400 founders, spill on and marks only, peak RSS is ≤ 4.3 GB.
    I expect 3.4 to 4.2 GB: the in-loop floor of 3,384 MB plus phase 4c's own post-loop working set.
    If it is above 4.3 GB, something other than the census and the traces sets the peak, and the
    marks say whether that is in the loop or after it.
25. At 400 founders, marks only, no single fold raises VmHWM by more than 300 MB. If one does, that
    fold is a real in-loop transient, and its index is the next census's single target.
26. (P21 restated on the new instrument) Over 400, 800 and 1,600 founders (budgets 5,000, 10,000 and
    20,000), marks only and spill on, peak RSS is linear in customer-years, with a slope of
    ≤ 0.55 MB per customer-year. The in-loop RSS at the 400 marks rises 1,744 MB over 5,000
    customer-years, which is ≈ 0.35 MB per customer-year once the loop is running. The 3,200 point
    (budget 40,000) is queued only after this slope is read, and its declared peak is projected from it.

## P24 and P25, graded (10 Dec ~06:00Z): the loop is clean, and the peak is set after it

Raw: `/var/tmp/se-marks-curve-out/f400.json` and `s400/point_5000.folds.json`, on 62777489eb with
`--marks` (the walk guard landed; `census` and `heap` are `null` in the point). The book is the same
as the pair's: 400 founders, budget 5,000, 4,999.6 customer-years, 232 wins, 853 accounts, 11,589
term folds. The point is marked unclean because a producer (pid 1180853) was in flight at its end.
That costs the wall clock (4,972 s), not the peak, which is the run's own.

| | marks only | on, with census (pair) |
|---|---|---|
| Peak RSS / peak RssAnon (MB) | **5,018 / 4,941** | 5,493 / 5,432 |
| RSS = VmHWM at fold 0 (MB) | 1,660.5 | 1,640 |
| Largest RSS at any fold mark (MB) | 3,286 (fold 11,579) | 3,384 |
| VmHWM at the last fold (MB) | 3,286 | ~5,493 |
| Largest single-fold VmHWM step (MB) | 55.4 (fold 8,880) | 1,766 (census) |
| Largest VmHWM − RSS gap at any mark (MB) | 10.2 | up to ~1,900 |

VmHWM rose at 1,733 folds, in steps that add up to 1,635 MB, the whole in-loop rise. None of them was
above 56 MB. So the loop's growth is a steady accrual, with no transient in it.

- **P25 holds.** No fold raises VmHWM by more than 300 MB. The largest step is 55 MB. There is no
  in-loop transient for a census to target.
- **P24 is refuted.** Peak RSS is 5,018 MB, against ≤ 4,300 asked and 3.4 to 4.2 GB expected. **The
  peak is set after the loop.** VmHWM at the last fold mark is 3,286 MB, so 1,732 MB of the peak
  came after fold 11,588: phase 2b's return, phase 4c, or the report extraction in
  `_run_and_extract`. The marks end at the last fold and cannot say which. Before the loop there is
  nothing: VmHWM equals RSS at fold 0. The parent's 0.5 s RssAnon sampler read a 4,941 MB peak, so
  the post-loop working set lasted at least about one sample interval. It is not a sub-second blip.
  My expected range assumed phase 4c adds a few hundred MB. It adds about 1.7 GB, which is 53% of the
  loop's own end state.

**What this changes.** At 400 founders the book's own peak is about 5.0 GB, of which about 1.7 GB is
a post-loop transient that the fold marks do not cover. The in-loop slope is (3,286 − 1,660.5) /
5,000 ≈ **0.33 MB per customer-year**, close to the 0.35 read from the census arm. P26 is graded on
**peak** RSS. If the post-loop transient scales with the book, the peak slope will exceed the in-loop
slope and P26 can fail on the post-loop phase alone. So P26 is graded on both figures: the peak, and
the last fold's VmHWM. The next instrument is a mark at each post-loop phase boundary (2b return,
4c start/end, extraction start/end). That is one /proc read each and no walk. It is not built in this
turn: f800 is running in `/var/tmp/se-marks-curve` (fold 22,366 at 4,826 MB when this was written),
and a probe change now would split the curve across two instruments.

## P26, graded (10 Dec ~15:00Z): linear, and just over the slope. The 3,200 point is refused before it runs

Raw: `/var/tmp/se-marks-curve-out/f{400,800,1600}.json` and `s*/point_*.folds.json`. All three are
`--marks`, spill on (`trace_spill: default`), and `census` is `null`. f800 and f1600 are clean. f400
is unclean only at its end (a producer was in flight), which costs its wall clock, not its peak.

| Founders (budget) | Customer-years | Accounts at end | Wins | Peak RSS (MB) | VmHWM fold 0 / last fold (MB) | Peak − last fold (MB) | Largest fold step (MB) |
|---|---|---|---|---|---|---|---|
| 400 (5,000) | 4,999.6 | 853 | 232 | 5,018 | 1,661 / 3,286 | 1,732 | 55 |
| 800 (10,000) | 9,885.3 | 1,250 | 446 | 7,914 | 1,872 / 4,826 | 3,088 | 41 |
| 1,600 (20,000) | 17,335.8 | 1,935 | 331 | 12,113 | 1,976 / 6,624 | 5,489 | 63 |

Least squares over the three points, in MB per customer-year:

| Figure | Slope | Intercept (MB) | Pairwise slopes | Largest residual (MB) |
|---|---|---|---|---|
| Peak RSS | **0.574** | 2,182 | 0.593, then 0.564 | 57 |
| VmHWM at the last fold (the loop) | 0.268 | 2,033 | 0.315, then 0.241 | 144 |
| Peak − last fold (after the loop) | 0.306 | — | 0.278, then 0.322 | — |

- **P26 is refuted on the slope and holds on linearity.** The peak slope is 0.574 MB per customer-year,
  against ≤ 0.55 asked. On three points no residual exceeds 57 MB (1.1% of the smallest peak), and the
  pairwise slopes are within 5% of each other, falling slightly. So the peak is linear in
  customer-years over 5,000 to 17,300, with no convexity.
- **Where the slope sits.** The loop contributes 0.27 MB per customer-year. P26's 0.35 assumed the loop
  is the slope, and the loop slope falls as the book grows. The other 0.31 comes after the last fold,
  and that slope rises. At 1,600 founders the post-loop transient (5.5 GB) is larger than the loop's
  whole rise (4.6 GB). As P24 warned, P26 failed on the post-loop phase. The lever is no longer in
  the loop.
- **The 1,600 book is smaller than its budget.** It committed 17,336 of 20,000 customer-years, with
  331 wins against 446 at 800, and `wins_refused_by_settlement_budget` is 0. So something other than
  the budget limited its acquisition. That is a separate question, and the slope is read on committed
  customer-years, so it is not affected.

**The 3,200 point is refused (not queued), with the reason.** The projection is filed here as a
prediction before any such run.

- **P27 (projection):** at 3,200 founders and budget 40,000, marks only, spill on, on this tree, peak
  RSS = 2,182 + 0.574 × 40,000 ≈ **25,150 MB**. Plus the 15% margin, the declared `--peak-mb` would be
  **28,900 MB**. If the book commits only 87% of its budget, as 1,600 did (≈ 34,700 cy), the figures
  are 22,100 MB, or 25,400 MB with the margin.
- **The guest's `total_mb` from `background.resource_headroom.sample()`** is 24,034 MB (available
  16,915; read 10 Dec ~15:00Z). Both declared peaks exceed the whole guest, so the job would OOM or
  push out every other lane. `longjob-marks-curve-f3200` is **not queued**. Refusal: *projected peak
  with margin (28.9 GB at full budget, 25.4 GB at 87% commit) exceeds the guest's total memory
  (24.0 GB).*
- **The largest point that fits** at 0.574 with the 15% margin is (24,034 / 1.15 − 2,182) / 0.574
  ≈ 32,600 customer-years, about 2,600 founders at this book's commit rate.
- **What would move it.** The post-loop transient is 0.31 MB per customer-year, about half the slope.
  The instrument named under P24 (a mark at each post-loop phase boundary: the 2b return, 4c start
  and end, extraction start and end) names which phase holds it. Freeing that phase's working set
  would roughly halve the slope, and the 3,200 point would then fit with room to spare
  (≈ 2,033 + 0.27 × 40,000 ≈ 12.8 GB, if the post-loop phase were flat). That is the next increment,
  ahead of any 3,200 run.

## P28, filed 10 Dec 16:27Z before the 800 point reruns: which post-loop phase holds the transient

The instrument is landed beside this section: `--marks` now also writes `point_*.phases.json`, with
RSS, VmHWM and seconds at 4c start, 2b start and return, the start and end of each `build_*`,
`generate_*`, `compute_*`, `close_*` and `emergent_*` step phase 4c calls by module name, 4c end,
and extraction start and end. That is two /proc reads per boundary and no walk. The run is 800
founders at budget 10,000, marks only, spill on, on origin `13eb15b835` plus the probe change.
It runs in the worktree `/var/tmp/se-phase-marks`, and its output goes to
`/var/tmp/se-phase-marks-out/f800.json`. The comparison is f800 under P26: peak 7,914 MB, last-fold
VmHWM 4,826 MB, and a post-loop rise of 3,088 MB.

The rise is graded as interval shares of (peak VmHWM − last-fold VmHWM). An interval is charged
with the VmHWM it adds between its two marks.

- **P28a. The instrument does not move the peak.** Peak RSS is 7,100 to 8,700 MB, which is f800
  ±10%. The band is wider than the instrument warrants because the tree has moved 5+ commits
  since 62777489eb.
- **P28b. 2b's own post-loop tail is small.** VmHWM at 2b return is within 300 MB of the last
  fold's VmHWM.
- **P28c. Phase 4c holds the transient.** The interval from 2b return to 4c end adds at least 60%
  of the post-loop rise, and extraction adds less than 30%. My reasoning: 4c holds `all_records`,
  every bill and every DD book at once. Extraction reduces from those same objects, so it adds
  copies of reduced data but no second book.
- **P28d. Within 4c, the largest single step is `build_monthly_bills`,** measured as VmHWM added
  between its own start and end marks. If the largest step is instead in an unmarked stretch between
  two marks, that is reported as a miss of the instrument, not of the prediction.
- **P28e. The run's peak lies inside the marked span.** The highest VmHWM by extraction end is
  within 2% of the parent's `peak_rss_mb`. If it is not, the peak was set after extraction (in
  `run_point`'s own write), and that phase is unmarked.

**What each outcome changes.** If 4c holds the transient, the work is to free `all_records` or the
bills before the step that peaks, and the slope target is the loop's 0.27 MB/cy. If extraction
holds it, the work is to drop `run_output`'s large keys as extraction consumes them. Either way,
3,200 founders stays refused until a rerun shows the post-loop slope below 0.15 MB/cy.

## P28, graded (11 Dec ~08:00Z): no single phase holds the transient. Extraction holds the most, and two of the three intervals are unmarked inside

Raw: `/var/tmp/se-phase-marks-out/f800.json`, `s800/point_10000.{folds,phases}.json`. The run is
800 founders, budget 10,000, `--marks`, spill on, at `13eb15b835` plus the probe change. It is
clean, with no producer in flight. The book is P26's f800 book: 9,885.3 customer-years, 446 wins
and 1,250 accounts, all equal. 141 of 143 output keys are sha-equal to P26's f800. The two that are
not are `ep1_held_back_ranking`, which is new since that run, and `scenario_analysis`. Each phase
row is `[label, RSS, VmHWM, seconds]`.

| Boundary | RSS (MB) | VmHWM (MB) | s |
|---|---|---|---|
| Last term fold (fold 22,366) | 3,810 | **3,870** | 40,525 |
| First mark after a 956 s unmarked stretch, still inside 2b | 5,151 | 5,151 | 41,481 |
| 2b end | 4,790 | **5,183** | 41,496 |
| 4c `close_the_books` start / end | 4,830 / 5,719 | 5,183 / **6,118** | 41,744 / 41,800 |
| 4c end = extraction start | 5,750 | 6,118 | 41,908 |
| Extraction end | 5,747 | **7,629** | 42,973 |

The post-loop rise is peak VmHWM minus last-fold VmHWM: 7,629 − 3,870 = **3,759 MB**. Each interval
is charged with the VmHWM it adds:

| Interval | Adds (MB) | Share | What holds it |
|---|---|---|---|
| 2b, last fold → 2b return | 1,313 | **35%** | 2b's post-loop tail: open-month bills, `REPORTING`, the feeds, `_result`. **Unmarked inside.** |
| 4c, 2b return → 4c end | 935 | **25%** | All of it is `close_the_books`, in 55 s. Every other 4c step adds 0. |
| Extraction (`saas/reporting/annual_report.extract_report_data`) | 1,511 | **40%** | **Unmarked inside.** 1,064 s. It rises 1,879 MB above its start RSS and gives all of it back by the end. |

- **P28a (the instrument does not move the peak: 7,100 to 8,700 MB): holds.** The peak is
  7,629 MB, against 7,914. The instrument does move the **wall clock**, from 10,599 s to 42,997 s.
  `mark()` rewrites the whole row list on every mark, and phase 2b's in-loop DD review calls
  `build_monthly_bills` through the wrapped `run_phase4c_on_phase2b` name 112,736 times. That makes
  225,510 marks and a spill that grows to 12.9 MB, rewritten each time: quadratic, about 1.4 TB of
  JSON. **I cannot yet say** how much of the 4x is the spill and how much is the 61 commits between
  the two bases. The spill is the likely cause, but this is not tested. The in-loop calls are also
  labelled `4c:` though they run inside 2b. Both are fixed in the next instrument, not by rereading
  this one.
- **P28b (2b's own post-loop tail is within 300 MB): refuted.** It adds 1,313 MB. RSS climbs
  1,341 MB in a 956 s stretch after the last fold with no mark in it, and 2b returns still holding
  about 980 MB of that.
- **P28c (2b return → 4c end adds ≥ 60%, extraction < 30%): refuted on both legs.** 4c adds 25%
  and extraction adds 40%. My reasoning was that extraction reduces and copies no second book. The
  data say extraction's own working set is the largest single interval.
- **P28d (the largest 4c step is `build_monthly_bills`): refuted.** 4c's own two bill calls add
  0 MB. The largest 4c step is **`close_the_books`**, which adds 935 MB of VmHWM and **keeps** 888 MB
  of RSS to the end of 4c. That is not a miss of the instrument: the 4c step is marked and named.
  The two unmarked stretches (2b's tail and extraction) are misses of the instrument, as the
  prereg said they would be reported.
- **P28e (the peak lies inside the marked span): holds exactly.** VmHWM at extraction end is
  7,628.9 MB, which equals the parent's `peak_rss_mb`. `run_point`'s own write adds nothing.

**A loop change nobody predicted.** On the same book, the last-fold VmHWM is 3,870 MB here against
4,826 MB in P26's f800. The loop fell 956 MB, the peak fell only 285 MB, and the post-loop rise grew
from 3,088 to 3,759 MB. The only differences are the 61 commits from 62777489eb to 13eb15b835 and
the instrument. The instrument adds memory and cannot remove it. **I cannot yet say** which commit
did this. So the loop slope of 0.27 MB/cy under P26 is stale, and the post-loop share of the peak
is now **about half**: 3.76 of 7.63 GB.

**What it points to.**
1. **Extraction is the largest lever,** at 1.5 GB of VmHWM and a 1.9 GB transient above its own
   start. P28's own rule applies: drop `run_output`'s large keys as extraction consumes them. But
   which keys, and which of the function's 1,100 lines climbs, is unmeasured. Freeing blind would
   be guessing.
2. **`close_the_books` keeps 888 MB until extraction starts,** and extraction's transient sits on
   top of it. If what it keeps is not an output, freeing it before extraction lowers the peak by up
   to about 0.9 GB. That is a bound, not a measurement.
3. **2b's tail holds 1.3 GB** in the reporting section after the loop, unmarked.

**The next instrument, not built this turn:**
- a sampler thread inside the child that records RSS and the innermost frame's `file:line` under
  `run_phase2b`, `close_the_books` or `extract_report_data` every 0.5 s, with no walk. This names
  the line where each of the three intervals climbs.
- `mark()` appends a line instead of rewriting the list, so the spill stops being quadratic.
- No marks on calls made from inside 2b's loop.

One 800 rerun, of about 3 h if the spill was the 4x, names the lines. The 3,200-founder point stays
refused under P27. Its gate is unchanged: a rerun showing a post-loop slope below 0.15 MB/cy. This
single point (3,759 MB over 9,885 cy) is a ratio, not a slope, and it does not grade that gate.

## P29, filed 11 Dec ~09:30Z before the 800 point reruns: which line climbs in each of P28's three intervals

**The instrument is landed beside this section, and it changes three things.**
- **The line sampler.** Under `--marks`, a thread in the child reads RSS, VmHWM and the main thread's
  innermost frame every 0.5 s. It records the raw innermost frame and the innermost frame in the
  repo, each as `file:line function`. It samples only inside 2b's post-loop tail, `close_the_books`
  and extraction, and writes to `point_*.lines.jsonl`. "2b's tail" means inside `run_phase2b` with
  no term folded for 10 s; P28 folded every ~1.8 s and then went 956 s without one. It follows
  `f_back` and walks no heap.
- **The spill is append-only.** Phases and folds are each one row per line (`point_*.phases.jsonl`,
  `point_*.folds.jsonl`), and each byte is written once. A test holds this by counting bytes
  written against the final size.
- **No 4c marks inside 2b.** A 4c step called while 2b is running is not marked. Under P28, 2b's
  DD review called it 112,736 times.

Each of these has a test, and each test goes red under its own mutation:
`tests/tools/test_the_ceiling_probe_names_the_line_each_phase_climbs_on.py`.

The run: 800 founders, budget 10,000, `--marks` only, spill on, at the origin sha this lands as.
It runs in the worktree `/var/tmp/se-phase-lines` and writes `/var/tmp/se-phase-lines-out/f800.json`.
The raw files go to `s800/point_10000.{phases,folds,lines}.jsonl`. **A line "climbs"** when
its samples have the largest total positive RSS step (the sum of rises between consecutive samples
in the same scope, charged to the later sample's line) inside its interval.

What I read before writing these predictions:
- 2b's REPORTING section, `simulation/run_phase2b.py` lines ~6674–7126;
- `company/finance/accounting_close.py::close_the_books`, which builds the ledger through
  `saas.ledger.build_ledger`;
- the top of `extract_report_data`.

I did not trace any allocation, so the guesses below are weak. They are written down so they can
be refuted.

- **P29a. The spill was the 4x.** Child wall clock is at most 15,000 s, against 42,997 s under P28
  and 10,599 s under P26. Over 20,000 s refutes it, and the 61 commits between the bases become
  the lead suspect for the slowdown.
- **P29b. The instrument does not move the book or the peak.** cy is 9,885.3, wins 446 and
  accounts 1,250. Peak VmHWM is 6,870 to 8,390 MB (P28 ±10%). Last-fold VmHWM is 3,680 to
  4,060 MB (P28 ±5%).
- **P29c. 2b's tail climbs in one place.** At least 50% of the tail's positive RSS steps fall
  under ONE innermost repo function. I guess, at about 35%, that it is in `_main`'s own REPORTING
  block or in a callee that builds one new object per settled daily record. 1.3 GB is about
  3.6 M records × ~360 B, which is a dict per record and not a list of references. The structural
  half of the prediction is firmer: most of the ~980 MB that 2b still holds at return was built in
  the tail and is returned in `_result`.
- **P29d. `close_the_books` climbs inside the ledger build.** At least 70% of its positive RSS
  steps fall under `saas/ledger.py`, against the event-list comprehensions in
  `accounting_close.py`. The 888 MB it keeps is the ledger's event list.
- **P29e. Extraction's 1.9 GB transient is one late call.** The extraction rows climb in one
  function called after the per-year loop, and that memory is given back before extraction ends.
  I guess, at about 30%, that it is `_ep1_held_back_ranking` (`forward_clv`) over
  `phase2b.all_records`. The per-year loop's comprehensions are lists of references, and at this
  book they total tens of MB, not GB.

**What each outcome changes.**
- A named climbing line in extraction or `close_the_books` is a fix that can be chosen. The fix
  is to free the structure after its last reader, or to reduce it as it is consumed. Each fix
  gets its own one-variable 800 rerun.
- If P29a holds, a full-window 800 point is back to about 3 h, and the 1,600 point can be
  scheduled on that clock.
- 3,200 founders stays refused under P27 until a rerun shows the post-loop slope below
  0.15 MB/cy.

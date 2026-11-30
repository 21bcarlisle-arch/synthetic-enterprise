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

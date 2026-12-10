**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** none — Lane 0 delivery (claim `ep5-in-loop-feed-build`)

**Knowledge:** settlement-timetable (`docs/market_research/elexon_settlement_run_timetable_verified.md`, "What a supplier holds at a renewal" and "What was built")

# Pre-registration: the after leg of the EP5 value pair, with the prior-term margin read at the published run (2026-12-09)

*Written and landed before the after leg starts. No output of the after leg exists while this is written. The
before leg (`longjob-ep5-value-pair-f429381e26-queued`, prereg
`SEAT_PREREG_THE_EP5_VALUE_PAIR_AT_F429381E26_2026-12-08.md`) has produced no output either.*

## 1. What differs between the legs, and only that

The before leg runs `f429381e26` unpatched. The after leg runs `f429381e26` plus this commit's diff to
`simulation/run_phase2b.py`, `simulation/settlement_run_series.py`, `saas/reporting/annual_report.py` and the
new test. None of the three code files moved between `f429381e26` and this commit's parent, so the patch is
this commit's own change and nothing else. The driver sets `run_phase2b.PRIOR_TERM_MARGIN_AT_PUBLISHED_RUNS =
True` in the child before the run. Off, the patched tree is the before leg's code: the switch's only reads are
the guarded ones. Same book (61118), same roster, same dice (13131/14141), same driver otherwise.

**Why not pin at the feed's commit as the direction said.** Origin has moved since `f429381e26` (W2_30's
gas-meter draw, EP4's PSR register, the weather cells among others). An after leg at the feed's commit would differ from
the before leg in all of those, and its difference could not be attributed to this read. The patch on the
before leg's base is the one-variable version. The feed's commit is still recorded as the source of the patch.

**What the switch changes.** Route 1 of the page's census only: the `prior_term_margin` handed to the renewal
chain (`margin_feedback.compute_margin_surcharge`), for electricity terms. Routes 2 to 4 still read RF in both
legs. Both arms of the within-run pair read route 1, so it moves member − control only through interactions.

## 2. Predictions

**A1 (identity of the code). No renewal reads RF.** Every row of `prior_term_margin_log` has no month at
run `RF`, because no month of a term of 13 months or less has reached its RF run (about 14 months) by the next term's start.
*Refuted by:* any row with `RF` in `run_by_month`.

**A2. The read moves each renewal by a few pounds, cost-up on average.** The median |booked − RF| over
electricity renewals is between £0.50 and £15. The mean of (booked − RF) is negative, because the decade-mean
estimate-to-true ratio is 1.0085, so the booked runs carry more cost than RF. *Refuted by:* a median outside the range, or a positive mean.

**A3. It rarely crosses the surcharge threshold.** Among logged rows, the share whose surcharge differs between
the RF and the booked margin (`compute_margin_surcharge(m, revenue_gbp)` on each) is at most 5%. *Refuted by:* more than 5%.

**A4. Member − control moves by under £1 per household-year between the legs; the sign is not predicted.**
After minus before, on the measure defined in the before leg's prereg §2. *Refuted by:* |Δ| ≥ £1.00.

**A5. P-V1/P-V2's readings do not change sign between the legs** unless the before leg's interval already
straddles zero. *Refuted by:* a sign change on an estimate whose before-leg interval excludes zero.

## 3. The run

- Tree: `/var/tmp/se-valuepair-EP5-after-wt`, detached at `f429381e26`, with the patch applied and pinned by
  `/var/tmp/se-valuepair-EP5-after-driver/feed.patch.sha256`.
- Driver: `/var/tmp/se-valuepair-EP5-after-driver/driver.py`, the before leg's driver changed in PIN, OUT, the
  switch set in the child, and two kept fields per arm (`prior_term_margin_log`, `margin_feedback_log`).
- Output: `/var/tmp/se-valuepair-EP5-after/default/{member,control}_13131_14141.json`. Done-file:
  `/var/tmp/se-valuepair-EP5-after/pair_done.txt`.
- Queued through `background.launch_long_job` behind the before leg, P1 and the HEAD book, displacing none.
  Expected about 9 to 10 hours. The in-loop bills add one bill assembly per electricity term end.

## 4. A reach probe, read after §2 was written (§2 is unchanged)

A 20-founder sample book run to 2018-06-30 at this commit, with the switch on and `CURRENT_POLICY`. The script
is `/var/tmp/se-ep5-feed-probe/probe.py` and the output is `on.json`, which took 907 s. It is not either leg. It
shows the switch reaching the run: 1,226 `prior_term_margin_log` rows, none reading RF (initial 2,507 month-reads,
R1 1,087, R2 594, R3 996), and 1,220 with booked ≠ RF. The mean (booked − RF) is −£0.64 and the median |booked − RF|
is £0.57. The range runs from −£27.95 to +£13.68. Most rows are 1 to 3 month segments (735 of 3 months), not 12-month terms, so
A2's lower bound of £0.50 is closer than I expected when I wrote it. I do not move it.

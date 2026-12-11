**Severity:** RECORDED · **Lane:** E_finance_treasury · **Epoch:** 2 · **Atom:** `EP5_settlement_true_ups` — Lane 0 delivery (claim `ep5-after-leg-grade`)

**Knowledge:** settlement-timetable (`docs/market_research/elexon_settlement_run_timetable_verified.md`, "What was built")

# Graded: the EP5 after leg. All five predictions hold. The value pair moves by −£0.006 per household-year, and the read moves only the flat arm. Default switched on (2026-12-11)

**Predictions:** `SEAT_PREREG_THE_EP5_AFTER_LEG_THE_PRIOR_TERM_MARGIN_READS_THE_PUBLISHED_RUN_2026-12-09.md`, A1–A5. They
were written before either leg produced output.

**The runs:**
- **After leg:** `/var/tmp/se-valuepair-EP5-after/default/{member,control}_13131_14141.json`. Done-file
  `pair_done.txt` = f429381e26. Run from 10 Dec 23:58 to 11 Dec 09:15.
- **Before leg:** `/var/tmp/se-valuepair-EP5/default/`, graded in `SEAT_GRADE_THE_EP5_VALUE_PAIR_AT_F429381E26_2026-12-11.md`.
- **Both legs:** `producing_commit` f429381e26, book 61118, dice 13131/14141, and the same control household-years
  (4,164 and 4,175).
- **Scorer:** `/var/tmp/se-ep5-after-grade/grade.py`, output in `grade.out` beside it. The A4/A5 measure is the before
  grade's code copied unchanged. The surcharge function is imported from the after leg's own tree.

## A1–A3: the read itself (41,135 `prior_term_margin_log` rows, 3 arms × 2 seeds)

| Prediction | Reading | Grade |
|---|---|---|
| A1: no renewal reads RF | 0 of 41,135 rows have an RF month. Month-reads: initial 81,378, R1 32,220, R3 11,661, R2 6,948 | **Holds** |
| A2: median \|booked − RF\| between £0.50 and £15, mean (booked − RF) negative | Median **£0.507**, mean **−£0.455**, range −£86.11 to +£30.06. 97.8% of rows have booked ≠ RF. The mean is negative in all 6 arm-seeds | **Holds, at the edge**: £0.007 above the floor that §4's probe had already shown was close |
| A3: the surcharge differs on at most 5% of rows | Differs on **3.43%** (1,411 rows). Only 77 rows (0.19%) cross between no surcharge and some surcharge | **Holds** |

## A4–A5: the value pair (prereg §2 measure of the before leg; pooled, 2,000 household resamples, seed 20261117)

| Measure | Before | After | After − before (paired 95%) | Grade |
|---|---|---|---|---|
| Member − control | +4.697 (−1.021 to +10.499) | +4.691 (−1.031 to +10.497) | **−0.006** (−0.019 to +0.001) | A4 **holds** (\|Δ\| < £1) |
| Member − level | +0.667 (−2.277 to +3.525) | +0.667 | **0.000** exactly | A5 **holds**. Neither sign changes, and both before-leg intervals straddle zero, so A5 could not have been refuted here |

**Where the −£0.006 sits.** Only the flat (control) arm moved. Its net rose by £5.12 on seed 13131 and £46.97 on 14141.
Those figures come from 15 and 31 households, mostly SYN-2016-243 (−£42.49 on member − control at 14141). The value
arm's net and the level arm's net are **identical to the penny** between the legs, on both seeds. That is the
case even though their `margin_feedback_log`s record surcharges whose sizes differ from the flat arm's.

The likely reason is that the per-customer arms re-price from their own base (`renewal_rate_chain.py:723-731`, the
arm's uplift over the floored base). If so, the prior-term surcharge set earlier in the chain is overwritten, and on
these arms route 1 is inert. **I have not proven this.** The one-variable test is a unit run of `decide_renewal`
under VALUE_ARM_POLICY with two prior-term margins either side of the surcharge threshold, asserting that the
contracted rate is the same. It is not run here.

If it holds, the margin-feedback surcharge is a flat-rules-only mechanism. In that case EP5 item 3 can move the
thesis measure only through the control arm, which is the direction that does not flatter the value arm.

**Proven, same day (claim `ep5-surcharge-inert-on-value-arms`).** The unit run is
`tests/company/pricing/test_the_margin_surcharge_reaches_the_price_only_where_no_arm_prices.py`. On a renewal the
arm prices (`arm_base_source == "term_cost"`), the contracted rate is the same either side of
`FEEDBACK_LOSS_THRESHOLD`, under both the value arm and the level arm, at four term starts. The surcharge is still
logged, though it reaches no price. The surcharge does reach the rate on the control arm, and on any arm renewal the
arm leaves unpriced (for example, one with no settled history). Both sides of that split are asserted. A mutation
that lets the arm's rate depend on the rate it is handed turns 8 of the 11 cases red.

On this after leg, all **46** surcharged arm renewals (value 14 + 12, level 10 + 10) were priced over by the arm. None
was declined or left unpriced, so on these arms the surcharge was inert on every row. Matching needs care: writer 2
logs `customer_id` (`PROS-…g`, `…_3`) and the arm logs `billing_account`.

**Scoping routes 2–4.** Writer 1's portfolio premium sits ahead of the arm too. A probe with portfolio margin rates
of +2%, −10% and +30% moves the control rate (82.92 / 87.75 / 80.50) and leaves both arms flat (253.59 and 145.59).
So route 2 is inert on arm-priced renewals for the same reason. Route 3 (writer 3) also sits ahead of the arm and is
expected to behave the same way, but it has not been run. On arm-priced renewals, routes 1–3 reach the thesis
measure only through the control arm.

## Decision: `run_phase2b.PRIOR_TERM_MARGIN_AT_PUBLISHED_RUNS` defaults to **True**

- **Off is a wall breach, not a neutral setting.** Off hands every renewal the term's RF cost. No month of a
  just-ended term has reached RF at the renewal, so off gives the company a figure no supplier holds (A1 is the
  proof on 41,135 renewals).
- **The cost is small.** Runtime is 33,431 s against 32,455 s (+3%). On the thesis measure the difference is
  −£0.006 per household-year, inside its own paired interval.
- **Every downstream number moves slightly.** Every run from this commit on reads the booked margin, so the flat
  arm's surcharges change on about 3% of renewals. A comparison across this commit is a two-variable comparison
  unless one side sets the switch.
- **Off stays available** as the RF read for a pair.

**Routes 2 to 4 still read RF**: the portfolio premium, writer 3, and the crisis hangover. That is the page's named
GAP and the next EP5 item. **Level:** EP5 stays at L2. The successor in the before grade lists two conditions for
L3. This record discharges the first: |after − before| < £1 holds. The second is still open: the next pair must
copy `ep5_cost_by_month`.

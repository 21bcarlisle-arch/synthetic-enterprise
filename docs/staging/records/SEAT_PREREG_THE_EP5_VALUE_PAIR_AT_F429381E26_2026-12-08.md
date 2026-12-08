**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** none — Lane 0 delivery (claim `ep5-value-pair-on-honest-code`)

**Knowledge:** settlement-timetable (`docs/market_research/elexon_settlement_run_timetable_verified.md`)

# Pre-registration: the EP5 value pair at f429381e26, and what it can and cannot answer (2026-12-08)

*Written and landed before the run starts. No output of this run exists while this is written.*

## 1. What was asked, and two corrections made before launch

The direction asked for the thesis test "on code that reads no RF". It asked for a member/flat-twin pair
pinned at or after 24a3e1f22, in the P1 driver's shape. Two things measured at
`f429381e26` (origin/main at launch) change what that pair is and what it can answer.

**(a) At this base the member and the flat twin are the same configuration.** On both `CURRENT_POLICY`
and `VALUE_ARM_POLICY`, `renewal_belief_by_ending_term`, `retention_cut_at_the_flips`,
`renewal_belief_slope_centred` and `renewal_belief_against_cheapest_fix` are all False. The two
policies differ only in `name` and `renewal_margin_arm`. P1's two-config shape (a `cut` run against
a `twin` run) would therefore difference a run against itself. **The pair is inside one run.** The
member is the value arm (`VALUE_ARM_POLICY`, per-customer renewal margin). The control is the
flat-rules arm (`CURRENT_POLICY`). Both use the same book seed 61118, the same roster (815 accounts,
400 founders, read by `--dry`) and the same churn dice 13131/14141. The level arm runs beside them.
The driver asserts at start that the two policies differ on no switch, and refuses to run otherwise.

**(b) This code still reads RF, in decisions, not in scoring.** EP5 step 3 (bbd08da3f5) made the
*reporting and valuation* surfaces read the booked run: cost to serve, churn, enterprise value, EP1
and `per_cid_pnl`. It did not change either input the value measure uses:
- **Decisions.** At term end, `simulation/run_phase2b.py:6555` sets `prev_term_margin[cid] = actual_net`.
  That figure comes from the records' `wholesale_cost_gbp`, which is the final (RF) cost. Line 4067
  hands it to the renewal pricing as `prior_term_margin`. At a renewal, no month of the term just
  ended has reached RF (about 14 months after the month), so a real supplier would hold SF/R1–R3
  figures there. This is item 3 of
  `docs/staging/SEAT_FINDING_EP5_THE_CLOSE_BOOKS_THE_PUBLISHED_SETTLEMENT_RUN_AND_THE_PER_CUSTOMER_ARM_STILL_READS_RF_2026-12-08.md`,
  which was already filed there, so no new finding is filed for it.
- **Scoring.** `tools/run_value_cycle_ab._net_by_billing_account` sums the records' `net_margin_gbp`.
  That is truth used as an instrument (W7), which is allowed. EP5 step 3 does not touch it.

**So this run does not answer the thesis question on code that respects the wall.** It answers two
narrower questions. (i) Where does the value arm stand at the current world and base, on an
out-of-sample book? (ii) Do the EP5 step 2/3 predictions hold on a book drawn at or after bbd08da3f5? Its
value reading is the **before leg** of a one-variable comparison. Once the in-loop prior-term margin
reads the booked run, the same driver on the same book and dice gives the after leg, and their
difference can be attributed to that read alone.

## 2. The measure, defined before it is read

- **Member − control per household-year** = Σ over accounts of (value-arm net − control-arm net),
  pooled over seeds 13131 and 14141, divided by the control arm's household-years pooled over the
  same two seeds (`household_years_by_arm["control"]` in the sidecar). The interval comes from 2,000
  household resamples, seed 20261117, using the `load`/`hh`/`comb` functions of
  `/var/tmp/vtn-driver/grade_rankq.py` (the same functions `/var/tmp/se-value-arm-record/choosing_leg.py` uses).
- **Member − level per household-year**: the same, with the level arm in place of the control.

## 3. Predictions

**P-V1. Member − control: positive, with a point estimate between +£2 and +£10 per household-year.**
Earlier readings under the same policy were +£5.93 (+0.90 to +10.77) on book 61118 at 870201d1e7
and +£6.50 on the default book at 566af83888. The world has moved since then: Fix-0, the refit, 400
founders. I predict a point estimate in the range above, with an interval that may reach zero.
*Refuted by:* a point estimate ≤ 0 or > +£10.

**P-V2. Member − level: I cannot predict the sign.** The point estimate will fall between −£3 and +£6,
and the interval will straddle zero. Earlier readings: +0.06 (book 61118, older world) and +4.86
(default book, newer world). The 1 Dec record could not attribute the difference between them
(that record, §3). *Refuted by:* a point estimate outside −3…+6.

**P-V3. EP5 step 3 contributes exactly £0 to P-V1 and P-V2.** The measure reads records' `net_margin_gbp`,
and the decisions read records' cost, so no change made by step 3 reaches either of them. This is an
identity of the code as read. A non-zero contribution would mean the reading above is wrong. It
cannot be graded from this run alone, because that needs a run without step 3. It is stated here so
nobody reads the after leg's move as step 3's.

**EP5 step 2 and step 3, from the finding named above, restated without change, for each arm's
book.** The book is book 61118 rather than the default book, closing at the run's own end:
- **S2-a.** `settlement_position.booked_cost_gbp` exceeds the records' electricity cost over the
  unsettled months by about +0.7%. The sign is positive, between +0.2% and +1.5%.
- **S2-b.** Every month on RF books exactly its records' cost.
- **S2-c.** `ledger_pnl.wholesale_cost_gbp` rises by the same GBP as the booked-minus-records gap, and by nothing else.
- **S3-a.** `sum(settlement_true_up_by_customer)` equals booked minus records' electricity cost, to within £1. This is an identity.
- **S3-b.** Its sign and size follow S2-a.
- **S3-c.** `cost_to_serve.portfolio.margin_gbp` falls by the same GBP, read against the driver's
  recomputation of the view without the settlement runs (`ep5.without_settlement_runs`).
- **S3-d.** EP1's book value moves by less than 1% against that same recomputation, in S3-b's direction.

## 4. The run

- Tree: `/var/tmp/se-valuepair-EP5-wt`, detached at `f429381e26a73d261c2d84c6d9d2b718d4bddc64`, with no
  patch (pin `empty.patch.sha256`).
- Driver: `/var/tmp/se-valuepair-EP5-driver/driver.py`, derived from `/var/tmp/p1book-driver/driver.py`.
  It changes BASE, PIN, OUT and CONFIGS (one, `default`), adds the switch-equality assert, and keeps
  the EP5 figures per arm under `offers_by_arm_policy[<policy>].ep5`.
- Output: `/var/tmp/se-valuepair-EP5/default/{member,control}_13131_14141.json`. Done-file:
  `/var/tmp/se-valuepair-EP5/pair_done.txt`, written only when both files exist.
- Queued through `background.launch_long_job`, behind P1, the 9e6de12398 HEAD book, the leaver-hold
  book and the PSR-hold book, and displacing none of them. Expected about 9 hours (P1's configs ran
  8.75 to 9.3 h each), with a peak of about 10 GB (P1's unit peak).
- Graded by `EP5_step3_grade_the_booked_run_predictions`, which now waits on the done-file.

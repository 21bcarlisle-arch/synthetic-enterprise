**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# Pre-registration: does measuring B8's own move against the household's own payment method's default move the learned belief? (2026-12-11, NOT RUN)

*Delivery seat, claim `b8-remedy-2-the-households-own-payment-method`. This builds remedy 2 (Q4) of
`docs/staging/WORKER_FINDING_B8_THIRD_EXPERT_HOUR_THE_OFFER_HOLDOUT_PASSES_AND_THE_RENEWAL_SLOPE_IT_SHARES_A_MODULE_WITH_DOES_NOT_2026-12-11.md`
behind its own default-off switch, independent of remedy 1's P3 switch. The grade below is fixed
before any configuration has run. Nothing has been measured with the switch on at book scale.*

## The switch

`DecisionPolicy.renewal_belief_own_payment_method`, which is off on every policy. With it on, B8's own
move is measured against `discovered_price_sensitivity.slope_reference_rate(fuel, day, method)`. That
is `cap_ceiling_ex_vat(..., payment_method=method)`, min(the published level, the method's own
column): the default this company actually charges that household. Both sides use it.

- **Learning.** `churn_desk._book_price_response` → `own_move(..., payment_method=)` →
  `own_move_against_default`.
- **Applying.** `renewal_rate_chain` → `renewal_margin_uplift` → `decide_margin` →
  `enriched_churn_estimate(slope_reference_rate_gbp_per_mwh=)`.
- **The rate term's own reference is unchanged.** Only B8's slope exposure moves.
- **Knowledge (K8).** §2a of
  `docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md`,
  resting on choices 6–7 of `default_tariff_cap_and_epg_on_the_bill.md`.

**What moves, at real inputs (printed 11 Dec, before the test).** An offer 5% above DD:

| Payment method | Reads against its own default |
|---|---|
| Prepayment electricity | 6.1% (2019-06), 8.1% (2021-06), 8.4% (2024-06) |
| Prepayment gas | 6.6%, 10.2% and 9.8% on the same dates |
| Prepayment, 2022-12 | unmoved |
| Direct debit and standard credit | **never move**. SC's column is above the published level, so min() keeps DD, which is what this company charges SC |

## The control, and its mutations

The test is `tests/company/pricing/test_b8s_slope_reads_the_households_own_payment_method_behind_q4s_switch.py`
(8 tests).

- **Partition leg.** Off, every method reads published. On, prepayment moves in ≥ 20 cap-era
  quarter-fuels and DD never does.
- **Learning leg.** Run through the real `_book_price_response`.
- **Apply leg.** A spy at the chain's churn call, plus the belief's own use of the reference.
- **Probe leg.** Q4 reaches the reference run's booking; P1–P3 do not.
- **Mutation-proven on 11 Dec.** Each mutant below turned the file red:
  1. `slope_reference_rate` drops the method (3 red);
  2. the desk drops `payment_method` (1 red);
  3. the chain passes no method (1 red);
  4. the belief ignores the reference it is handed (1 red);
  5. `renewal_margin_uplift` drops the thread (1 red).
  6. the probe sets Q4 on the arms but not on the reference run's booking (1 red).
- **End-to-end witness.** `test_policy_field_consumption.py::renewal_belief_own_payment_method`.

## The pair: one variable away from remedy 1's arms

- **Arms.** `tools.decision_probe` at this build's landed sha, pounds keying, P1, P2 and P3 all off.
  - Off half: as it stands. This is remedy 1's off half re-run at this sha, so that nothing else
    differs.
  - On half: `--renewal-belief-own-payment-method`.
- **Unlike P1–P3, the switch is also set on the reference run.** The desk books the slope while the
  reference run runs, so an arms-only switch would apply a slope learned against DD to a move
  measured against prepayment's default. That is the mismatch this remedy removes. `CURRENT_POLICY`
  never applies the correction (`learn_price_response` off), so the switch there changes only what is
  booked, never a decision. `probed_policies` refuses otherwise.
- **Seeds.** The pounds pair's four, as `b8-regime-window-pair`: default, 61001, 61002, 61003. The book
  and the world are the defaults.
- **Script.** `/var/tmp/b8q4/run_pair.sh` runs eight probes serially. It writes
  `/var/tmp/b8q4/pair_summary.json` and, always last, `/var/tmp/b8q4/pair_done.txt`, which carries the
  sha, the probe count and the failure count.
- **Queueing.** The pair is queued by `background.launch_long_job --awaits /var/tmp/b8regime/pair_done.txt`.
  It does not start while remedy 1's pair is running, so the two never share the box.
- **Baseline, read before registering.** Remedy 1's off half on the default seed (8fdf9018fc) gives a
  `learned_residual_by_size_band` of low 0.241 (n 30), medium 0.172 (n 76), high 0.192 (n 42).

## Predictions, written before any configuration ran

| # | Measure | Predicted | Wrong if |
|---|---|---|---|
| **Q0** (void) | The probed row set (customer, term start, commodity), every `flat` offer, and `believed_p_retain_value`, `_capped` and `level_grid`, on − off, every seed | **bit-identical**. The switch reaches only B8's slope, which only the learned arms apply | Any difference. The run is void and the wiring is re-read |
| Q0b (void) | Rows with a term start before 2019, `believed_p_retain_learned`, on − off | bit-identical (no cap, so there is no reference to move) | Any row differs. Void |
| **Q1** (band residual, the primary measure) | `learned_residual_by_size_band` low, medium, high, on − off | **\|Δ\| ≤ 0.02 on every one of the 12 band-seeds**, sign not predicted. **None comes inside ±0.05** | Any \|Δ\| > 0.02. Then prepayment is a larger share of the probed renewals, or the pooled slope is more sensitive to it than reasoned, and that must be found before anything is credited. Or one band lands inside ±0.05, in which case Q4 contributes to Q2 and this page was wrong |
| Q2 | `learned_delta` (pooled slope) per row, on − off | Moves on some rows from 2020 onward (prepayment moves now enter the pooled sums), by less than 10% of its own value on the median moved row | It moves on a pre-2020 row (void), or by more than 10% on the median |
| Q3 | `score_learned.learned_vs_value`, on − off, per seed | Within each seed's bootstrap SD (£270–£550). Sign not predicted | Beyond 2 SD on any seed. That is a defect to find first (R13) |

**Why Q1 is small, said before the run.** A prepayment move rises by 1–5 points over its DD-referenced
value. Exposure in pounds is move × size scale, and the correction is δ × exposure. δ is the pooled
slope, shrunk by its prior weight. Only prepayment rows move. On the off-half baseline every band sits
0.17–0.24 outside zero. **Q4 is a correctness fix to which default is read. It is not predicted to
close Q2.**

**The AUC on the 268 desk states: registered, and ΔAUC = 0 exactly, as a void check.** The 0.333 is
the live desk belief on 2019's 268 states (`the-live-renewal-belief-ranks-leavers-backwards`). That
belief is `CURRENT_POLICY`'s, and it never applies B8's correction (`learn_price_response` off).
`learned_reading` returns None before the reference is read. So Q4 cannot reach it: not in this pair,
where the reference run's desk differs only in what it books, and not with the switch set on
`CURRENT_POLICY` itself. **Prediction: the 2019 AUC on the 268 states is identical to the last
digit.** *Wrong if* a book with the switch on `CURRENT_POLICY`, graded by
`tools.grade_ending_term_belief_on_a_book`, reads any other 2019 AUC. That would mean B8's slope
reaches the live desk by a route nobody has named.

**The consequence, recorded against the item's WHY (F11).** Remedy 2, like remedy 1, **cannot
correct the backwards-ranking row**. The live desk does not read B8. That row's cause is between
ending types (`SEAT_RESULT_THE_RENEWAL_BELIEFS_ACROSS_BOTH_ENDING_TYPES_ON_372BEDA92F_2026-11-30.md`).
The item's "same defect family" holds for the method, an inference from a confounded reference. It
does not hold for a shared remedy.

## What the result decides

- **Q0 or Q0b fails.** The run is void and the wiring is re-read.
- **Q1 holds** (small, Q2 still open). The switch is proposed for `VALUE_ARM_LEARNED_POLICY` and its
  capped sibling, on correctness grounds alone: learning and pricing then read the household's actual
  default. This applies only if Q3 is inside its band. It closes Expert Hour Q4 and leaves B8 at L2,
  held on Q2.
- **Q1 refuted large.** No adoption. Find the cause first.
- **Adoption also waits on the director (G9), whatever the grade.** With B8 learned, Q4 prices a
  clean prepayment household differently from a clean DD one. Measured 11 Dec on the cost-shift
  control's own grid: prepayment is 0.75–2.50 GBP/MWh *lower* in 6 of 72 cells (2022, run scope), and
  never higher. The 23 Sep ruling's control is written as "a clean account is not priced for how it
  pays". `for_the_director` row `outside-the-23-oct-ruling-it-touches` asks for a one-sided reading,
  and I recommend yes. A new control,
  `test_q4_never_prices_a_clean_prepayment_household_above_a_clean_dd_one`, refuses the cost-shift
  direction outright. It was mutation-proven by flipping the correction's sign.
- **Remedy 1's grade is independent.** Remedy 1 and remedy 2 are never credited together from one pair.

## Reverse

Revert the build commit. The switch is off on every policy, so no standing run moves. To stop the
queued pair: `systemctl --user stop longjob-b8-q4-own-method-pair-queued.service longjob-b8-q4-own-method-pair.service`.

**Relaunched after the 09:31Z restart (2026-12-12, delivery lane).** `b8-q4-own-method-pair` (ad09063a1): its first launch died in the 09:31:46Z guest restart on 2026-12-12 before writing its artefact, so nothing was read from it. It was relaunched between 12:51Z and 12:58Z through `background.launch_long_job` (delivery lane, `relaunch-the-supplier-readings-the-0931-restart-killed`) at the same sha, command and artefact. **The relaunch is the first reading, not a second look at an answer**; the predictions above stand unedited. It died during `on_61001`. The three probes already written (`probe_off_default`, `probe_on_default`, `probe_off_61001`) are kept and the script skips them, so only the remaining five run. No `failures.log` was written.

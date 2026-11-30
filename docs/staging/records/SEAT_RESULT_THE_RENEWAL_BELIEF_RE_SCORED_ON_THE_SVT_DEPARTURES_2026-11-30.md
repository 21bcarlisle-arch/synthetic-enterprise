**Severity:** S3 (a grade. It moves no switch: see §5) · **Lane:** delivery seat · **Claim:** `the-renewal-belief-is-re-scored-on-the-departures-the-svt-fix-now-reports`

# The renewal beliefs re-scored on the anchor8 capture, which carries the SVT departures the c4117de700 fix now notifies

## 0. Premise, re-measured before any outcome was read

- **Input.** `/var/tmp/se-anchor8-capture/` was captured at base `c4117de70007` with the 2021
  anchor patched to 15.249529 (`run.sh`). It holds two files. `departure_factors_anchor8.json` has
  182 renewal-roll rows. `..._svt_segment_decisions.json` has 6,395 SVT-segment decisions, 166 of
  which departed.
- **The item says "the desk states it logged". That names nothing on disk.**
  `tools/capture_departure_factors.py` wraps `roll_lifecycle_event` and the SVT recorder. It writes
  no book and no `desk_belief_log`, and its worktree (`/var/tmp/se-anchor8-capture-wt`) has been
  removed. So no row carries `ending_term_type`.
- **Every renewal row is a fix ending.** `roll_lifecycle_event` is called only `if _rolled`
  (`simulation/run_phase2b.py:5094`). A default anniversary rolls nothing
  (`departure_rolled_at_renewal`), so it never reaches the wrapper. The 182 rows are therefore all
  of type `fixed`. A default-type state reaches this capture only as an SVT-segment decision, and
  that decision carries `company_svt_drift_estimate`, not the renewal belief.
- **Nothing here is spent.** No earlier record scores either belief on a book whose company was
  notified of occupant SVT exits. `c4117de700` landed on 30 Nov, and `427e5f021`, `5cdb72eb3` and
  the 23 Nov record all predate it.

## 1. Method (fixed before the run)

1. **Newly notified departures.** The fix adds the household's `_move_in_entry` legs to the points
   that `_notify_registration_loss` offers. Before the fix, a household whose legs were only
   move-in legs got no notice. Every `OCC-` id is an incoming occupant, so I count the departed
   `OCC-` SVT decisions, by year. This is an upper bound: an occupant who later won a switch had a
   schedule and was already notified.
2. **Renewal-roll re-score.** Rows go through the 22 Nov grader's own functions, unchanged:
   `tools.grade_ending_term_belief_on_a_book` (`_ledger`, `online_conditioned_beliefs`, `_states`,
   `_point`, `_clustered_bounds`; account-clustered bootstrap, 1,000 draws, seed 7). Each row has
   `ending_term_type="fixed"`, `desk_churn_belief=company_churn_estimate` and
   `left = event_type=="churned"`. The 365-day outcome reads churned renewal rows **and** departed
   SVT decisions, so the notified class is in the outcome. I report 2019, and pooled 2019–2024.
3. **The class the earlier grades left out.** On a book with both types, the conditioned belief
   puts every default state below every fix-ending one (multiplier 0.025 against 0.864 in 2019,
   23 Nov §4.1). The live belief's value at a default state is not in this capture, so no paired
   grade over both types can be taken here. Only the conditioned belief's AUC can be **bounded**
   once default-type SVT states join. One state per (customer, year) on SVT in 2019, left = a
   departed SVT decision within 365 days. The within-default order is unknown, so it is bounded
   over [0, 1].

## 2. Predictions (filed before the run)

| | prediction | confidence |
|---|---|---|
| **R1** departed `OCC-` SVT decisions | 36 in all, 6 in 2019 (counted while checking the premise, so not a prediction) | — |
| **R2** 2019 live AUC on renewal rolls | 0.55–0.85, point 0.70. Void by the grader's floor (fewer than 15 leavers) | 75% |
| **R3** 2019 paired cond − live | exactly 0 (one type, one year, a constant multiplier) | 95% |
| **R4** pooled 2019–2024 paired interval | contains 0 | 85% |
| **R5** conditioned AUC with the 2019 SVT class added | upper bound below 0.857 (23 Nov pooled); lower bound below 0.5 | 60% |

## 3. The read (run 2026-11-30 about 18:10Z; the script is `/var/tmp/se-seat-rescore/rescore.py`, its method is §1)

**Newly notified (R1).** 36 departed `OCC-` SVT decisions, from 36 distinct households:
2017 5, 2018 2, **2019 6**, 2020 8, 2021 7, 2022 1, 2023 1, 2024 4, 2025 2. That is 22% of the
capture's 166 SVT exits, and every one of them was silent to the company before `c4117de700`.

**Renewal rolls, graded by the grader's own functions** (account-clustered bootstrap, 1,000 draws, seed 7):

| subset | states | leavers | accounts | live AUC [95%] | conditioned AUC [95%] | paired cond − live [95%] |
|---|---|---|---|---|---|---|
| 2019 | 17 | 9 | 17 | 0.597 [0.293, 0.885] | 0.597 [0.293, 0.885] | **0.000 [0.000, 0.000]** |
| pooled 2019–2024 | 72 | 40 | 64 | 0.544 [0.412, 0.701] | 0.537 [0.405, 0.694] | **−0.007 [−0.031, 0.013]** |

These figures are identical whether or not the outcome reads the SVT exits. No household that ends
a fix leaves through an SVT segment within 365 days in this capture. **The class the fix newly
notifies never enters a fix-ending state's outcome.** It can reach the grade only through
default-type states.

**The class added as default-type states (R5), conditioned belief only.** 2019 has 17 fix-ending
states (9 leavers) and 207 SVT (customer, year) states (33 leavers within 365 days). With every
default state ranked below every fix-ending one, the conditioned AUC is **0.210** if its
within-default order is perfectly wrong, **0.586** if it is random, and **0.962** if it is perfect.
The bound is uninformative. The live belief's value at these states is not in the capture, so the
paired figure cannot be taken.

## 4. Predictions

- **R2 held.** 0.597 is inside 0.55–0.85, and the year is void (9 < 15 leavers). The point estimate
  of 0.70 was high.
- **R3 held.** The paired figure is exactly 0, as the construction requires.
- **R4 held.** [−0.031, 0.013] contains 0.
- **R5 refuted on the upper leg.** The upper bound is 0.962, not below 0.857. I under-weighted
  that 207 default states dominate the cross term Pf·Nd, which the conditioned belief always wins.
  The lower leg held (0.210 < 0.5).

## 5. What this does to the wrong row and the switch

- **The switch stays off.** The owner rule
  (`docs/direction/wrong_triage.yaml#the-live-renewal-belief-ranks-leavers-backwards`) needs a
  clean-book grade whose **paired-arms departure interval** clears zero. An AUC on a capture is not
  that. Even read as the item read it ("the corrected belief's interval clears the live
  belief's"), it does not clear: within the one type this capture can see, the two beliefs are the
  same ranking. `company/policy/decision_policy.py` is unchanged.
- **The live belief is not backwards where this capture can see it.** It ranks fix-ending leavers
  at 0.544 pooled and 0.597 in 2019, with intervals that straddle 0.5. That agrees with the
  23 Nov record's `within_fixed` of 0.648. The 0.333 headline was a between-type figure: risk given
  to default anniversaries where the world rolls no exit. This capture cannot score that
  between-type comparison.
- **The arms the rule needs have not been taken on a base that notifies these exits.** The 25 Nov
  six-seed arms (`/var/tmp/se-etarms-out`, base `e6be5fec8`) are VOID (`VOID.txt`: the retention
  offer's un-redrawn die), and that base also predates `c4117de700`. In arms with the notification,
  the company's own loss ledger sees 36 more exits. That ledger is what both the ending-term
  multiplier and the live belief learn from. So the next arms must descend from `c4117de700`.
  Handed on as `the-ending-term-arms-re-run-on-a-base-that-notifies-occupant-svt-exits`, gated
  like the other regrades on the fix-0 anchor refit landing.

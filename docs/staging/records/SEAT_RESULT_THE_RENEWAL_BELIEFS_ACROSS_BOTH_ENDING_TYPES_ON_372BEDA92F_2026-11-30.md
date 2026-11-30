**Severity:** S3 (a grade; it moves no switch, §4) · **Lane:** delivery seat · **Claim:** `the-renewal-beliefs-are-graded-across-both-ending-types-on-the-1318-book`

# The renewal beliefs graded across both ending types on 372beda92f: the between-type defect reproduces on a post-fix book

## 0. Premise

- **The book.** `docs/reports/run_output_372beda92f_20261130T131841Z.json` (local, untracked, 105 MB),
  `producing_commit` 372beda92f. That commit descends from `c4117de700`, so the company was notified
  of occupant SVT exits. It also descends from `61c00eeb50`, so the B8 blind holdout is ON.
- **Not spent.** `49eee9cac` graded a capture, which holds fix-ending rolls only. No earlier record
  grades both belief types on a book with default-type states built after `c4117de700`.
- **The grader was run from the repo root unchanged:**
  `python3 -m tools.grade_ending_term_belief_on_a_book <book>`. Exit 0, no refusal. The 2019 and
  within-fixed slices are not printed by the tool. They were taken with its own `_states`, `_point`
  and `_clustered_bounds`: account-clustered bootstrap, 1,000 draws, seed 7, all 1,000 used in every
  slice. The script is `/var/tmp/se-seat-372/slices.py`.

## 1. What the log holds

- **`desk_belief_log` has 370 rows.** By type: 183 `default`, 181 `fixed` and 6
  `default_after_declined_fix`. 312 of the rows carry a desk-asked belief.
- **Graded states: 170 in all, 2019–2024, from 125 accounts.** 71 are fixed (39 leavers), 95 are
  default (**0 leavers**) and 4 are default-after-declined-fix (0 leavers).
- **No 2022 states at all.** The desk logged no renewal state that year.
- **Every leaver ends at a fix end** (`leavers_at_fix_end_share` 1.0).
- **Mean live belief by type.** Default 0.367, fixed 0.195, default-after-declined 0.215.

## 2. The grade

| slice | states | leavers | live AUC [95%] | conditioned AUC [95%] | paired cond − live [95%] |
|---|---|---|---|---|---|
| **pooled 2019–2024, overall** | 170 | 39 | **0.349** [0.256, 0.446] | 0.797 [0.734, 0.852] | **+0.448** [0.365, 0.531] |
| pooled, within_fixed | 71 | 39 | 0.521 [0.378, 0.660] | 0.512 [0.370, 0.653] | −0.009 [−0.030, 0.010] |
| **2019, overall** | 47 | 9 | **0.374** [0.189, 0.580] | 0.822 [0.695, 0.930] | **+0.447** [0.268, 0.614] |
| 2019, within_fixed | 17 | 9 | 0.583 [0.286, 0.871] | 0.583 [0.286, 0.871] | 0.000 [0.000, 0.000] |

Conditioned multipliers for 2019: fixed 0.943, default 0.047, default_after_declined_fix 0.989.

**The reading.** The live belief ranks leavers backwards only *across* ending types. It scores default
states higher than fix-ending ones, but default states do not leave within 365 days and fix endings
do. Within fix endings, the live and conditioned beliefs are indistinguishable: the paired interval
straddles zero, and in 2019 it is exactly zero, because one type in one year gets one constant
multiplier. So `49eee9cac` was right that the 0.333 headline is between-type, and **the defect
reproduces on a post-`c4117de700` book**: 0.349 live against 0.797 conditioned.

## 3. Two checks on the grade, neither of which moves it

- **The grader's outcome misses SVT exits.** `_states` reads only `customer_events` rows marked
  `churned`. This book keeps its 167 SVT-segment departures under a separate `svt_departures` key, so
  the "0 default leavers" was partly blind. I added those departures to the outcome as a sensitivity
  (`/var/tmp/se-seat-372/svt2.py`). Two labels flip, both 2019 default states.
  - Pooled overall: live 0.372 [0.276, 0.464], conditioned 0.785 [0.719, 0.844], paired **+0.413**
    [0.322, 0.503].
  - 2019 overall: live 0.477 [0.278, 0.676], conditioned 0.773 [0.632, 0.894], paired **+0.295**
    [0.066, 0.521].
  - Within-fixed slices are unchanged.

  The finding stands, but the 2019 figure is the one that is sensitive. **Not fixed here:** the item
  said to run the grader unchanged. The next grader edit should read `svt_departures` into the
  outcome, with a leg proving that a default-state SVT exit can be labelled a leaver.
- **The B8 holdout.** The holdout log has 148 renewal decisions: 98 treated and 50 held. It
  **touches only the proactive retention approach at fix-ending renewals.** A held renewal loses the
  approach, never the re-fix tariff (`simulation/run_phase2b.py`, the B8 block around line 4703). The
  belief is logged before the coin, so the scores are unaffected. Only the outcomes of held states
  are untreated.
  - 18 graded (account, year) states were held: 11 default (none left) and 7 fixed (2 left).
  - With those 18 excluded: pooled overall paired **+0.467** [0.376, 0.564]; within_fixed −0.010
    [−0.036, 0.012].
  - Held arm stayed 37/50; treated stayed 78/98.
  - This book predates `6403750a49`, so it has no `would_approach` field on either arm.

## 4. The owner rule, applied as written

`wrong_triage.yaml` → `the-live-renewal-belief-ranks-leavers-backwards`, owner: *"a policy carries
the corrected ending-term belief once a clean-book grade's departure interval clears zero"*.

**Not met.** An AUC is not the paired-arms departure interval. That needs two books, one with the
conditioned belief on and one with it off, differenced on departures. Nothing here is that
interval. The one paired figure that bears on decisions inside a type is the within-fixed one, and
it straddles zero (−0.009 [−0.030, 0.010]). **`company/policy/decision_policy.py` is not changed.**

**What this does establish.** The live belief's between-type error is real on a post-fix book. A
desk that ranks across types with the live belief would approach default-type households first, and
they are the ones that do not leave within the year. Whether conditioning changes departures is
still the arms question.

## 5. Corrections

None to earlier records. `49eee9cac`'s "a capture cannot see default-type states" holds, and this
book is the one that can.

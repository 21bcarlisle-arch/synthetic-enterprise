**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` · **Claim:** `grade-ep1-a4-regrade-on-the-refit-world`

# Result: the EP1 A4 re-grade on the fixed dice and the refit world (6 Dec 2026)

Graded against `docs/staging/records/SEAT_PREREG_THE_A4_EP1_REGRADE_ON_THE_FIXED_DICE_AND_THE_REFIT_WORLD_2026-11-27.md`
(the pre-registration, filed 27 Nov; pin `a184c0cb0e`). Run: `/var/tmp/se-ep1a4-refit-out/{A,ep1}/` (A written 00:47Z, ep1
09:04Z, 6 Dec). Grader: `/var/tmp/se-ep1a4-refit-driver/grade_ep1.py` (sha `0f1156fe…`, unchanged). Its output, quoted
below, is `/var/tmp/se-ep1a4-refit-driver/grade_ep1.out`, rc=0.

## For the director, in plain English

The newer, sourced discount rate (12.3% from Oct 2023, replacing a flat 10%) was tested again on the corrected
harness and the refit world. It changed 26 renewal prices out of 284. It changed **nobody's bill by a penny** and
the company's margin not at all. This is what I predicted, and the old run's reading now stands on valid code.

Four of the 26 prices still moved **up**, which a higher discount rate should not cause on the argument we wrote
down. So the defect on `decide_margin` is a property of the objective, not of the faulty dice. One detail I
predicted did not happen. The households that moved up last time did not move up again. The world's history differs
from the old run's, so each one reached its renewal in a different state.

**Value or transfer (M2):** neither. No pound moved in either direction. Had the 22 price cuts reached a bill, they
would have been a **transfer** to households (the same service, cheaper), not value created, and the 4 rises a
transfer the other way. The result says this arm cannot see the switch. It does not say the switch is worthless. The
question of what a household actually pays goes to the `value_arm_capped` successor (§5 of the pre-registration).

**After 2024, every figure here rests on a named gap.** In this world the 2024 and 2025 departure anchors are
both 20.817509, carried as a named gap (`7d39083e9`). 248 of the 284 priced renewals and 20 of the 26 moves are
dated 2024–25, as are 3 of the 4 up-moves. `d7a4ead9c` then found that the after-2024 fix-end excess is **not
established**: the 1.34× and the record's 0.47× count different things. So nothing is known to be wrong with those
years, and nothing is known to be right. The 2024–25 counts are flagged and **not signed**.

## §6.1 Provenance (checked before grading)

| Check | Reading | |
|---|---|---|
| `producing_commit`, both configs | `030f1838c1f36d205bd856b876165a60e5c26e6d` (A and ep1, member and control) | held |
| One `world_identity.digest`, not `cdba75ebb9197b33` | `3f5d1f61f355e9a3` on A, ep1 and the twin | held |
| Patch sha matches §7 | `tree_patch.diff_sha256` = `e3b0c442…b855`, the empty diff, on A and ep1 | held |
| §6.3: launch after the pin was on origin | pin `a184c0cb0e` reached origin 2026-12-03T03:21Z; the log reads `2026-12-05T16:30:23Z s.7 pin read on origin/main; starting the driver` | held, not void |

The twin, used only for the context line, carries the rankq patch (`486c8b6f…`) on the same base and digest. It is
not a comparator for any registered question.

## §6.2 The registered questions

The grader's own labels come from the 24 Nov record (its "P1" and "P2"). The table maps them onto this record's
V1, V2 and P0 to P4.

| | Predicted | Reading (quoted from `grade_ep1.out` unless marked) | Grade |
|---|---|---|---|
| **V1** | 0 households moved, 0 seeds differ | "control-arm households whose net moved: 0; seeds whose control decisions differ: 0" | **held** |
| **V2** | all pre-2023-10-01 identical | "value-arm renewals before 2023-10-01: 153; differing from A: 0"; "scored value-arm decisions before 2023-10-01: 837; differing from A: 0"; "VALID: True" | **held** |
| **P0** | 324, in 250 to 400 | "priced at 12.3% on/after 2023-10-01: 284; also priced at 0.10: 284". Point 324 missed by 40, inside the range. By year (read from `shadow_flat_rate_log`): 2023 36, **2024 160, 2025 88 (named gap, unsigned)** | **held** (range) |
| **P1** | 0.07 (0.03 to 0.15); wrong above 0.25 | "moved: 26 = 0.092; up 4 / down 22"; "move GBP/MWh: mean -0.183 median -0.250 range [-0.500, +0.250]". By year: 2023 6/36, **2024 12/160, 2025 8/88 (named gap)** | **held** |
| **P2** | ≥1 upward move; point 4 (1 to 8) | "up 4". Point hit exactly. Up-movers: SYN-2016-109 gas 2024-03-14 (seed 13131); PROS-2022-0216 elec 2024-07-21, PROS-2022-0332 gas 2023-11-02, PROS-2022-0305 elec 2024-10-07 (seed 14141). **3 of the 4 are 2024 terms (named gap)** | **held** |
| **P2, recurrence** | each void up-mover that reaches the same renewal date moves up again | Read from `shadow_flat_rate_log`. PROS-2023-0350 elec 2024-11-24 reaches that date: seed 14141 (the void up-mover's seed) **unmoved** (103.25 → 103.25); seed 13131 moved **down** (98.75 → 98.50). SYN-2016-550 renews on 2024-12-21, not 2024-12-18, so it does not qualify (it is down in 13131 and unmoved in 14141). PROS-2023-0273 and PROS-2020-0022 reach no shadow-priced renewal | **missed** |
| **P3 (primary)** | +£0.000 on 0 moved units, [0, 0] | "ep1-A whole_advantage per_seed {13131: 0.0, 14141: 0.0} mean +0.000 ci95 [+0.000, +0.000] households 610 moved units 0". Value arm 599 households and control arm 606, both 0 moved. STRADDLE | **held** |
| **P4** | every moved term billed the default, not the moved fix | **Indirect reading. The artefact carries no world billed-rate field.** For all 26 moved terms, the household's value-arm net is identical in ep1 and A to the penny. 25 of the 26 households were still on supply, and one (PROS-2024-0147) left on its term date. A retained term billed at its moved fix would differ by about £0.25/MWh × annual volume, which is well above the £0.005 threshold. So none was billed at its moved fix. This does not show they were billed the **default** rather than some other rate. 21 of 26 offers sit above the company's own current rate. 5 sit below it, and those 5 were not contracted either | **held**, on the indirect reading |

**Tally: 7 held, 1 missed** (V1, V2, P0, P1, P2, P3 and P4 held; the P2 recurrence sub-claim missed).

## What the miss says

The pre-registration's §2 argued that `decide_margin` is deterministic, so an up-move "should recur wherever the same
household reaches the same renewal." That holds only if the *inputs* recur. On a different world digest the
household arrives with a different history: a different desk belief, retention record and current rate. So the
same account and date is not the same decision. The miss is in my §2 reasoning, not in `decide_margin`. It does not
weaken P2: up-moves arise again, at the predicted count, on different households. That is the stronger evidence
that the objective, not the faulty dice, produces them.

## What this changes (the pre-registration's §4, "as predicted" branch)

- The void grade's reading stands on valid code. **No arm takes `renewal_discount_rate_dated=True`** until
  `the-dated-rate-moves-value-arm-margins-up-and-none-reach-a-bill` is resolved by its own one-variable probe. The probe
  calls `decide_margin` at the recorded inputs at 0.10 and 0.123 and prints each objective term. This run's four
  up-movers above are its new inputs. Use them; the void run's four do not reproduce. `EP1_DATED_DISCOUNT_RATE_IN_THE_STANDING_POLICY`
  stays `False`.
- That finding's point (2), the equivalence reading, is supported again by P3 and P4. It is still not proven to
  be the *default* that is billed; that needs the world's billed rate per term.
- The successor run (`value_arm_capped`) gets its own pre-registration once the `decide_margin` defect is resolved.

## Reverse

Delete this file. It changes no code and no level.

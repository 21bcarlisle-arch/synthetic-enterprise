**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# Result: the rankq re-grade on the refit fix-0 world (5 Dec 2026)

*Delivery seat, claim `the-rankq-regrade-on-the-refit-world-is-graded`. Grades
`SEAT_PREREG_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-11-27.md` (Q1 to Q3, on origin `408d0a7f47`, 27 Nov 13:01Z,
before the twin started on 3 Dec 14:34Z, so it was not filed late), the finding's s.4 R1 to R3, and the K8 end-of-fix page
s.7 R1a to R1c. Run `longjob-rankq-regrade-refit-fix0`, outputs in `/var/tmp/se-rankq-refit-out/{twin,rankq}/`. Every reader's output
is in `/var/tmp/se-rankq-refit-grade/*.out`.*

## For the director, in plain English

On the corrected world, a supplier that picks its retention offers household by household **neither beats nor loses to**
one that follows a flat rule by a margin this run can see: **−£0.15 per household-year (−£0.51 to +£0.13)**. That is
what I predicted, though the prediction put the point slightly above zero rather than slightly below. The flat rule's old win (−£2.45, wholly below zero) was the wiring
fault. The supplier's belief about who will leave also ranks leavers as predicted (AUC 0.69 for the choosing supplier, 0.27
for the flat one). One prediction missed: fewer leavers than forecast, because this book reached far fewer renewals than the
void one. Read by regime, the result cannot be signed: pre-cap slightly positive, cap era slightly negative, both
straddling zero. Two things this run shows that nobody asked: **the after-2024 world was never refit** (its anchor is still
the borrowed 20.8), so the after-2024 leave rate is still too high; and the choosing supplier offered to **11%** of
renewals, not the 28% it was meant to match, so this is "fewer offers", not "the same offers better aimed".

Under your 4 Dec steer, the −£0.15 is a money split, not a verdict on value. No current run scores retention in utility.

## 0. Premise and provenance (s.4 step 1)

| Check | twin | rankq |
|---|---|---|
| `producing_commit`, both seeds | `030f1838c1` (= `/var/tmp/se-fix0-anchor-refit-landed.sha`) | `030f1838c1` |
| `tree_patch.diff_sha256` | `486c8b6f9cd6718e…` on base `030f1838c1` | the same |
| `world_identity.digest` | `3f5d1f61f355e9a3` | `3f5d1f61f355e9a3`, not `cdba75ebb9197b33` |
| book | 61118, **850** accounts at import | the same |

**Void here, unread:** cut − twin (N1), cut − A, A − twin, rankq − A, rankq − cut. No `cut` or `A` configuration ran on this
base (`grade_rankq.py` reports both "not on disk"). EP1 A4 is held separately.

## 1. The pre-registration's Q1 to Q3

`auc.py`, value arm, rows with `desk_asked`:

| | Predicted | Seed 13131 | Seed 14141 | Mean | Grade |
|---|---|---|---|---|---|
| **Q1** rankq AUC | 0.69 (0.60–0.77) | 0.714 (L42/S192) | 0.676 (L34/S199) | **0.695** | **held** |
| **Q2** twin AUC | 0.28 (0.18–0.40) | 0.294 (L42/S192) | 0.245 (L35/S200) | **0.270** | **held** |
| **Q3** rankq leavers among asked | 55–75 per seed; wrong if under 50 | **42** | **34** | | **missed** |

**The Q3 miss, quoted:** "Under 50: the fault did not hold back the leavers this record says it did". 42 and 34 are under
50. **Book size does not explain it on its own.** 850/1027 = 0.83 scales the band to 46–62, and both seeds are still below it.
The asked rows fell much further than the book did: 234/233 per seed against 375/379 on the void run (×0.62). Twin
control household-years fell by the same order: 4,194/4,215 against 5,723/5,666 (×0.74). Scaled by the asked rows, the band
is 34–47, and both seeds fall inside it. The **share** of asked rows that left rose, as the record's mechanism says it should: 17.9% and 14.6%,
against 13.1% and 13.7% on the void run. So the direction holds and the count as registered does not. I cannot yet say why the
asked rows fell more than the book did. The 2021 anchor rose from 7.73 to 12.57, so more households leave before
they reach a later renewal. That is one candidate, and it is not tested here.

**Offered share, beside q = 215/777 = 0.277:** the refit twin offered **109 of 469 asked = 0.232**. Rankq offered **50 of 467 =
0.107** (void: 82/754 = 0.109). The rank gate asked 467 times. 82 asks were on the standing gate (window short), and 82 of the
385 gated asks were at or above the gate (median gate 0.453). Rankq is therefore **not a volume match** to the twin on
either world. It makes 46% of the twin's offers. Offered households sit at the 0.77 (rankq) and 0.31 (twin) percentile of
stayers' beliefs (`offered.py`). The prior was 0.77 and 0.37.

## 2. The finding's s.4 R1 to R3 (`docs/staging/SEAT_FINDING_AN_OFFERED_LEAVER_IS_ANSWERED_ON_A_DIE_THE_FLOOR_DID_NOT_REDRAW_2026-11-25.md`)

`grade_rankq.py` (its docstring's method, `VTN_OUT=/var/tmp/se-rankq-refit-out`), quoted:

```
rankq-twin whole_advantage  per_seed {13131: -0.02, 14141: -0.276} mean -0.148 ci95 [-0.509, +0.134] households 611 moved units 267
rankq-twin value_arm        per_seed {13131: -0.014, 14141: -0.266} mean -0.140 ci95 [-0.502, +0.135]
rankq-twin control_arm      per_seed {13131: 0.006, 14141: 0.009} mean +0.008 ci95 [-0.023, +0.038]
VERDICT on rankq - twin: -0.148 [-0.509, +0.134] -> REFUTED (point below zero); interval STRADDLE
```

| | Predicted | Read | Grade |
|---|---|---|---|
| **R1** rankq − twin ≥ 0 | +£0.13 (−£1.0 to +£1.5) | **−£0.148 (−£0.509 to +£0.134)** | **missed on sign**: the point is below zero. The interval straddles zero and sits inside the predicted one, so the honest reading is **cannot tell** |
| **R2** offered renewals kept on a roll above the offered P(stay) | 0 in both | twin 0 of 103, rankq 0 of 47 (`cutdefect.py`) | **held**: the fault is gone |
| **R3** control arm moves < £0.3/hh-yr between runs | | +£0.008 (−£0.023 to +£0.038); void −£0.973 | **held** |

The movers are concentrated. Three household-seeds account for −£2,202 of the −£1,246 total: SYN-2016-225 (14141, −£921),
SYN-2016-501 (14141, −£738) and SYN-2016-436 (13131, −£543). Seed 14141 carries nearly all of the negative point.
Founders alone read −£0.152 (−£0.509 to +£0.143). Campaign and trickle households read +£0.004 (+£0.001 to +£0.008).

## 3. The K8 page s.7 R1a to R1c, by regime, never pooled

**Rule chosen at grading, not pre-registered** (s.7 named the regimes, not how to date a per-household net). Each
household-seed belongs to the regime of the **first** value-arm renewal at which the two runs differ on whether an offer
was made. Its contribution is the summed difference over twin control household-years, so the rows sum to the whole.
The interval comes from 2,000 within-regime household resamples. Reader: `regime_money.py`.

| Regime | Offer-differing renewals (both seeds) | Households | Contribution £/hh-yr | 95% | 
|---|---|---|---|---|
| 1 pre-cap 2016–18 | 56 | 27 | **+0.008** | −0.177 to +0.191 |
| 2 cap era 2019–H1 2021 | 12 | 6 | **−0.109** | −0.328 to +0.000 |
| 3 crisis H2 2021–23 | **0** | 0 | — | — |
| 4 after 2024 | 6 | 4 | **0.000** | 0.000 to 0.000 |
| no offer difference | — | 579 | −0.046 | −0.253 to +0.083 |
| whole | | | −0.148 | |

- **R1a** (≥ 0 in regime 1 and regime 2, each on its own; differing signs mean "we cannot tell"): **missed.** Regime 1 is
  +0.008 and regime 2 is −0.109, so the signs differ, both intervals reach zero, and **we cannot tell**. Regime 2's figure is 6 households, and seed
  14141 carries it.
- **R1b** (regime 4 favours twin more than regimes 1–2 on the unrefit world, shrinking after a refit): **void.** Regime 4 shows no
  money difference at all (6 decisions, 4 households). And the anchor it was waiting for **was not refit** (s.4).
- **R1c** (regime 3 too few to sign; report a count): **held.** There were 0 offer-differing renewals, and 4 un-offered fix ends per
  arm, all in 2021 (`by_regime.py`). Fix 0 moved 2021 Q4 onto the default route.

## 4. What this run shows that nobody asked: regime 4 was never refit

`world_identity.anchors` on this world: 2021 moved **7.733780 → 12.570731** (fix 0). **2024 and 2025 are unchanged at
20.817509**, the same value as the declared 2016. The K8 page s.7 said "the regime-4 anchor refit rides the same
capture". It did not. `030f1838c1`'s message names the 2021 anchor only. `by_regime.py` on this world:

| Regime | Un-offered fix ends (twin; rankq) | Left | World ÷ cap era | Record ÷ cap era |
|---|---|---|---|---|
| 2 cap era | 98; 97 | 0.50; 0.49 | 1 | 1 |
| 4 after 2024 | 43; 41 | 0.67; 0.66 | **1.34–1.35** | **0.47** |

The world is still wrong after 2024, by a factor of about 2.9, on a different book from s.7's 1.14–1.24. Filed as
`docs/staging/SEAT_FINDING_THE_REGIME_4_ANCHOR_WAS_NEVER_REFIT_AND_THE_WORLD_STILL_LEAVES_TOO_OFTEN_AFTER_2024_2026-12-05.md`.
It is world fidelity, decided on the record, blind to the result above.

## 5. Predictions graded

| | Grade |
|---|---|
| Q1 | held (0.695 in 0.60–0.77) |
| Q2 | held (0.270 in 0.18–0.40) |
| Q3 | **missed** (42, 34 < 50; asked rows fell ×0.62 against book ×0.83) |
| N1 | void (no cut configuration ran) |
| R1 | **missed on sign** (−0.148); interval straddles, cannot tell |
| R2 | held (0 and 0) |
| R3 | held (+0.008) |
| R1a | **missed**: signs differ, cannot tell |
| R1b | void: no regime-4 difference, and no refit |
| R1c | held: 0 decisions |
| "neither wins nor loses by a margin the run can see" (prereg, plain English) | held |

## 6. What comes next

1. **Ending-term-against-flat seeds 2–7**, re-pre-registered on the fixed base. That is the hand-off from this claim. One caution for its
   pre-registration: on this world, rankq makes 46% of the twin's offers, so any "flat vs chosen" comparison has to state whether it
   compares volume or aim.
2. Regime 4's anchor (the finding above). It comes before any thesis reading that leans on after-2024 decisions.
3. The 4 Dec steer applies to every row here. A money split is not a value verdict until it is read per segment of weights and
   affordability (`docs/staging/SEAT_FINDING_THE_MARGIN_STEERS_ASKS_HAVE_NO_CARRIER_2026-12-05.md`).

**Reverse:** nothing to reverse. This is a record. It changes no code.

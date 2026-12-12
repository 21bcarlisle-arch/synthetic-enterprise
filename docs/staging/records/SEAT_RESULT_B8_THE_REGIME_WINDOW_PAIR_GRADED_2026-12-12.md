**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# Result: the B8 regime-window pair graded. The void checks hold and R1 holds as predicted: the window narrows the band residual by 0.025–0.045 and does not close it. R1c is refuted on 2 of 4 seeds. R2's wrong-if fires on one seed, through the caution mechanism the prereg named, at a size it did not predict (2026-12-12)

*Delivery seat, claim `b8-regime-window-pair-grade`. Graded against
`SEAT_PREREG_B8_THE_RENEWAL_BELIEF_LEARNS_INSIDE_ITS_REGIME_2026-12-11.md` in its own words. The
pair ran at `8fdf9018f` and finished with `probes=8 failures=0` (`/var/tmp/b8regime/pair_done.txt`,
01:17Z). The grading scripts are `/var/tmp/b8grade/grade.py` and `r2.py` (local), and their output
is `/var/tmp/b8grade/grade_out.json`.*

## Void checks: both hold on 4 of 4 seeds

- **R0.** I compared every pre-2019 row on all four believed-P(retain) fields, every arm's offer and
  every level-grid belief. **0 rows differ** (132, 132, 125 and 131 rows per seed).
- **R0b.** The (customer, term start, commodity) row set is identical on every seed (234, 234, 218,
  233). The `flat` offer differs on 0 rows, and so does the world's flat P(retain).
- **The switch is live.** The learned belief moved on 97–98 of 102 post-2019 rows (88 of 93 on
  61002).

## R1: band residual, on − off (the primary measure). HOLDS

| seed | low | medium | high | on: low / med / high |
|---|---|---|---|---|
| default | −0.028 | −0.038 | −0.023 | 0.214 / 0.135 / 0.169 |
| 61001 | −0.050 | −0.059 | −0.035 | 0.270 / 0.172 / 0.265 |
| 61002 | −0.036 | −0.032 | −0.009 | 0.160 / 0.119 / 0.179 |
| 61003 | −0.043 | −0.052 | −0.035 | 0.226 / 0.188 / 0.244 |
| **mean** | **−0.039** | **−0.045** | **−0.025** | |

- The residual falls on **12 of 12** band-seeds. The mean falls are inside the registered 0.01–0.10.
- **All 12 stay outside ±0.05.** The smallest is 0.119.
- **So the window does not close Q2.**
- `above_cap` was not a registered band (n 10–14). It rises on 3 seeds and falls by 0.163 on 61001.
  It is reported here and not graded.

## R1b / R1c: year groups (same row filter as the band measure)

| seed | 2019–21 off → on (Δ) | 2024–25 off → on (Δ) |
|---|---|---|
| default | 0.503 → 0.402 (−0.101) | 0.637 → 0.688 (+0.051) |
| 61001 | 0.594 → 0.450 (−0.144) | 0.753 → 0.652 (**−0.101**) |
| 61002 | 0.478 → 0.401 (−0.076) | 0.611 → 0.642 (+0.031) |
| 61003 | 0.527 → 0.366 (**−0.161**) | 0.664 → 0.795 (**+0.131**) |

- **R1b holds by its wrong-if.** The residual falls on all 4 seeds and ends at or above 0.366.
- **R1b's magnitude band misses on one seed.** 61003 falls by 0.161, against the predicted 0.02–0.15.
- **R1c is refuted on 2 of 4.**
  - 61001 moves −0.1009, just over the ±0.10 line.
  - 61003 moves +0.131.
  - The sign is mixed. Every seed stays at or above 0.5.
  - n is 13–18 rows. Under the window those renewal years read only the prior, or 2024 alone.
  - Per the prereg, no 2024–25 reading is credited.
- **2022–23 has 0 probed rows** on every seed, so nothing about that regime is graded here.
- **The learned arm and the value arm now agree in 2019–21.** The learned-minus-value believed
  P(leave) moves from −0.006 to −0.092 off, to −0.019 to +0.001 on. That fits a move carried mostly by
  the slope learner, as §"what this costs" expected.

## R2: `learned_vs_value`, on − off. The wrong-if FIRES on one seed

| seed | off | on | Δ | SD (off) | Δ/SD |
|---|---|---|---|---|---|
| default | −309 | +113 | +422 | 302 | 1.40 |
| 61001 | −799 | −327 | +472 | 400 | 1.18 |
| 61002 | −446 | +29 | +474 | 305 | 1.55 |
| 61003 | −422 | +170 | +592 | 293 | **2.02** |

- **The prediction ("within each seed's SD, sign not predicted") is wrong on 4 of 4.**
- **The wrong-if (beyond 2 SD) fires on 61003**, by £5.
- The sign agrees on all 4 seeds.

**It is not a wiring defect. It is the caution mechanism R13 names, at a size that was not predicted.**
Post-2019, the learned arm's offers fall by a mean of **£19.4–£22.4/MWh**. The value arm's fall by
£2.1–£3.5. On the post-2019 rows, (offer − base) × MWh × world P(retain) gives:

| arm | expected-margin change |
|---|---|
| learned | +£296 to +£606 |
| value | +£43 to +£102 |

That reproduces the probe's Δ in size and sign. The arm that used to lose to the value arm, on every
seed, now draws level with it. **This is not credited** (R13): a margin rise from a more cautious
belief is not a win on its own, and the residual it leaves is still 0.12–0.27.

Not registered: `capped_vs_value` falls by £58–£139 on every seed. The value arm improves slightly
and the capped arm does not follow.

## AUC

Not measured, because this pair cannot reach it (ΔAUC = 0 by construction, prereg §AUC). The prereg's
stronger claim still stands unrefuted and untested: on `CURRENT_POLICY`, the 2019 window is
prior-only and monotone, so it cannot reorder 2019 states. **Remedy 1 does not correct
`the-live-renewal-belief-ranks-leavers-backwards`.** That row is between ending types. Its route is the
conditioned ending-term belief (owner `company/policy/decision_policy.py` in `wrong_triage.yaml`:
live 0.349 against conditioned 0.797 on 372beda92f), not a year window.

## What the result decides (the prereg's own branch: "R1 holds as predicted")

- **The window does not close Q2.** B8 stays at L2. `renewal_belief_regime_window` stays off on every
  policy. It is not proposed for `VALUE_ARM_LEARNED_POLICY`: the R1 branch that would propose it did
  not happen, and R2's fire forbids crediting the margin.
- **The Expert Hour's option 3 is now the recommended move.**
  - The holdout takes B8 at L3 on the third Expert Hour's evidence.
  - The renewal correction moves to its own atom, coupled to the churn belief it corrects.
  - This is a reversible scope call, not the director's. It is handed on as its own continuation,
    because it writes the map.
- **The leading cause of the level offset is unchanged:** §4b's year prior plus §2's saturated cap
  term. After the window, about 0.12–0.27 of the band residual remains. The 2019–21 under-belief stays
  at or above 0.37.

## Corrections to the prereg, kept beside it

- **R2.** I expected the margin to sit inside noise. It moved 1.2–2.0 SD on every seed, in one
  direction. I underrated how far the slope learner sets the learned arm's price, given that the
  value belief barely moves.
- **R1c.** I expected the 2024–25 residual to hold within ±0.10. On two seeds it did not, because
  those years read one year of evidence or none.

## Reverse

This is a docs-only record. Delete it to reverse.

**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# Paired comparisons are not checked as a class for shared state and shared disturbance

Filed by the worker tick on 30 Nov 2026 from the director's steer of 29 Nov
(`docs/staging/advisor/done/DIRECTOR_STEER_EVERY_PAIRED_COMPARISON_SHARES_STATE_AND_DISTURBANCE_AND_WHEN_SAVINGS_COUNTERFACTUALS_HOLD_2026-11-29.md`; "Stage it", 19:09 GMT; item 2.4 "Yes", 20:06 GMT).

## What is wrong

The rankq -2.45 fault was a broken fork: an offer answered on a die the noise floor did not re-draw,
so offers looked about twelve times as effective as the world says
(`docs/staging/records/SEAT_PREREG_RANKQ_BELOW_SPLIT_INTO_RANKING_AND_VOLUME_FROM_ITS_OWN_RECORDS_2026-11-24.md`).
It was fixed as an instance. No control checks that every paired comparison in the harness or the
grader starts both branches from the same restored state and the same random disturbances. Fork-JEPA
(arXiv 2611.28350) shows that a branch mismatch can hide inside totals that look right.

## Done means

1. **Inventory every paired comparison** in the harness, the grader and the decision policy's paired
   draws: offer against no offer, arm against arm, policy against baseline, holdout against treated.
2. **State the requirement once.** Both branches start from the same state and draw common random
   numbers per household and per draw site. Only the action differs.
3. **One control over the whole partition.** A deliberate mismatch at one draw site must be caught
   at every inventoried site. A site the mismatch cannot reach is filed as a finding.
4. **Per-household effect error** is reported beside totals for every paired grade.
5. **K8:** a note on the knowledge page governing the company's savings claims, saying when an
   observed-plus-predicted-difference counterfactual holds. It holds when the effect is additive
   (the same metered usage re-priced on another tariff). It does not hold when the response scales
   with the disturbance (ToU shifting that depends on the temperature), at limits and folds (a
   battery at full or empty, a DD at a cap), or at discontinuities (a heat pump or an EV arriving
   mid-period). In those cases the company publishes a range, or says it cannot tell.
6. **Measure it: the harness computes the interaction ratio ρ** (Balestriero, LeCun & Varaku, arXiv
   2611.24778) for each type of savings claim, against the world's exact fork. A claim type whose ρ,
   or whose bound, crosses 1 is graded as overclaiming. **W7:** the grade is the harness's and is
   published as a diagnostic. The company never sees the true counterfactual or ρ, and must not tune
   to either.
7. Append the steer's five reading-log rows to the reading log.

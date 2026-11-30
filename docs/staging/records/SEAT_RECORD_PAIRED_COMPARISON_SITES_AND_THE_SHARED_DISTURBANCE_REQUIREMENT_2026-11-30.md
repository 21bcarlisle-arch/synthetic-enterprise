**Severity:** LATENT · **Lane:** H_harness · **Item:** `seat-finding-paired-comparisons-are-not-checked-as-a-class-for-shared-state-and-disturbance`

# Paired-comparison sites, and the shared-disturbance requirement stated once (2026-11-30)

Increment 1 of the director's 29 Nov steer
(`docs/staging/advisor/done/DIRECTOR_STEER_EVERY_PAIRED_COMPARISON_SHARES_STATE_AND_DISTURBANCE_AND_WHEN_SAVINGS_COUNTERFACTUALS_HOLD_2026-11-29.md`).

## The requirement, once

Both branches of a paired comparison start from the same world state and read the same disturbance
at every draw site. Only the action differs. In this world a disturbance is a **string-keyed draw**
(`Random(f"{account}_{date}")`), not a position in a shared stream. So common random numbers hold
by construction **as long as**:

1. every branch reads a draw through **one named function**, so a redraw has one place to act; and
2. every reader looks the function up **at call time** (`module.f(...)` or a function-local import),
   never binding it at import time. A module-level `setattr` that re-draws it (the noise floor, the
   paired floor) then reaches both branches.

The rankq -2.45 fault broke rule 2. `retention_offer` imported `churn_roll_for_renewal` by name, so
the floor re-drew the full-rate answer and left the offer's answer on the old die.

## Inventory (read from the tree at `bf937dac69`)

| Site | Pair | Draw read | Through |
|---|---|---|---|
| `simulation/retention_offer.answer_retention_offer` | offer vs no offer | renewal roll | `customer_events.churn_roll_for_renewal`, module attribute (the s.12g fix) |
| `simulation/customer_events.roll_lifecycle_event` | every renewal, any arm | renewal roll, elasticity | module global; elasticity through a function-local import |
| `simulation/run_phase2b.py` 4218, 5221, 5767 | arm vs arm (whole runs) | elasticity, renewal roll | function-local import; `_customer_events.` attribute |
| `simulation/save_on_loss_notice.py` | save offer vs none | renewal roll, re-asking `roll_lifecycle_event` | as above |
| `simulation/coin_drawn_decision_set.py` 245, 512 | holdout vs treated (B8) | renewal roll | function-local import |
| `simulation/move_with_us_answer.py` | move-with-us vs none | renewal roll; **SVT segment roll** | renewal: attribute. **SVT: inline `Random(...)`** |
| `simulation/run_phase2b.py` 4271 | every SVT segment | **SVT segment roll** | **inline `Random(...)`** |
| `simulation/coin_drawn_decision_set.py` 422 | holdout, SVT leg | **SVT segment roll** | **inline `Random(...)`** |
| `company/policy/decision_policy.py` 601, 619 | framing cohort, tone cohort | sha256 of id and date | company-side assignment coin, not a world disturbance; deterministic and arm-independent |
| `tools/run_value_cycle_ab.noise_floor` / `tools/size_term_paired_floor.py` | policy vs baseline, belief vs belief | re-draws `REDRAW_KEYS` = elasticity, renewal roll | `setattr` on the draw module |
| `tools/dd_opening_arms.py` | DD rule vs DD rule | none: both arms are pure functions of one run's bills | n/a |
| `tools/run_price_ladder.py`, `tools/grade_per_customer_switch_seeds.py` | rung vs rung, arm pair by channel | whole runs at one seed | inherit the rows above |

`simulation/run_phase2b.py` 2875 builds a sequential `_payment_rng` that nothing reads. A sequential
stream is the one shape that would break shared disturbance without breaking rule 2 (an action that
changes how many draws are taken shifts every later household). Nothing consumes it today.

## The control

`tests/simulation/test_every_redraw_key_reaches_both_branches_of_every_paired_site.py`. For every key
in `REDRAW_KEYS` (resolved by the harness's own `resolve_redraw_target`, so a new key is covered
without editing the test), it scans `simulation/` and `tools/` for any import-time binding: a
module-scope import (guarded by `try`/`if` or not), an alias assignment, a class attribute, or a
default argument. The partition is proven able to fail: each of the five shapes is flagged on a
synthetic source, and a call-time read is not. On the real tree, appending a module-level
`from simulation.population_draw import price_elasticity_for_customer` to `retention_offer.py`
turned it red and named the line (run 30 Nov). It also asserts the scan reached at least two real
readers of each key, so "no binding found" cannot come from reading nothing.

## What the control cannot reach: a finding

The **SVT segment roll** (`svt_inertia_{account}_{date}`) is spelled inline at three sites and is not
in `REDRAW_KEYS`. No floor can re-draw it, and the three spellings agree only by being typed
identically. A move-with-us answer and the segment it is graded against could drift onto different
dice with no test noticing. Filed as
`docs/staging/SEAT_FINDING_THE_SVT_SEGMENT_ROLL_IS_SPELLED_INLINE_AT_THREE_PAIRED_SITES_AND_NO_REDRAW_CAN_REACH_IT_2026-11-30.md`.

## Still to do under the item

- Per-household effect error beside totals in every paired grade (steer 1.4).
- The K8 note on when the company's what-you-would-have-paid counterfactuals hold (steer 2).
- ρ per savings-claim type against the world's exact fork, harness-only (steer 2.4, W7).

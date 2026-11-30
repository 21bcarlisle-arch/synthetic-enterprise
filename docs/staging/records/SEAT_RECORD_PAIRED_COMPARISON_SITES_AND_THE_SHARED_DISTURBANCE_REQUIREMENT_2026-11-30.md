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

- Per-household effect error beside totals in every paired grade (steer 1.4): increment 4, below.
- The K8 note and ρ per savings-claim type (steer 2, 2.4): done in `897e15ec7`.

## Increment 4: per-household effect error beside the book total (steer 1.4)

**What it is.** A paired grade has no oracle fork, so a household's true effect is not known. Its
best estimate is its mean effect across dice seeds. Its **effect error** is the standard deviation
of its own effect (arm A minus arm B, that household only) across seeds. The **book total** is the
sum over households, per seed. Both are printed side by side, with three more figures:
`independent_total_stdev` = sqrt(sum of the per-household variances), which is what the total's
spread would be if households moved independently; `total_to_independent`, the ratio of the
total's real spread to that; and the worst household. A ratio well below 1 means households cancel
inside the total. That is the Fork-JEPA shape: a calm total sitting on large per-household error.
A household absent from a seed's column counts as zero effect there, because it was in neither arm.

One shared function does this for every grade, `tools/savings_claim_interaction_ratio.redraw_effect_error`.
It also carries `grade_claim_type`'s per-household RMSE, so there is one spelling of that.

**Pre-registration (written 30 Nov, before the function had run on any real run).** The real
family is the 24 Oct section 14 re-take, `/var/tmp/se-s14clean-out/s2..s5`, pair
`ending_term − flat`, household net:
- P1. `total_to_independent` lies in [0.7, 1.3]: 70%. Each household's roll is re-drawn on its own
  key, so I expect roughly independent households.
- P2. The worst household's effect error is above £500: 60%. One departure is worth hundreds to
  low thousands net.
- P3. The worst household holds under 25% of the summed per-household variance: 65%.


**Result (30 Nov, `python3 -m tools.grade_per_customer_switch_seeds` over s2..s5, 23 s).**
`ending_term − flat`, household net: book total **+£3,410, sd £1,795**. 775 households; if they
moved independently the sd would be **£2,676**, so **total/independent 0.67**. The worst household
is **SYN-2016-206, sd £1,811**, holding **46%** of the summed per-household variance.

| | Prediction | Result | |
|---|---|---|---|
| P1 | total/independent in [0.7, 1.3] (70%) | 0.67 | **refuted**, just below |
| P2 | worst household sd > £500 (60%) | £1,811 | held |
| P3 | worst household < 25% of summed variance (65%) | 46% | **refuted** |

What the worst household is: at seeds 3 and 5 it leaves in 2017 under both arms (effect £0). At
seed 2 both arms keep it to 2025 (−£3.61). At **seed 4 flat loses it in 2018 while ending_term keeps
it to 2025: +£3,621.26, which is 66% of seed 4's whole household net (+£5,501.71).** One household's
departure carries most of one seed's reading, and its own spread across seeds is as large as the
book's. So the four-seed interval in section 5 of the 24 Oct record is mostly a statement about
this one household. The placebo pair (save_odds − ending_term) reads 0 and names no worst household.

**The noise floor, on the s1 elasticity families on disk** (`selection_effect_error`, now on every
floor artefact): `value_cycle_ab_s1_noise_floor_20261008r.json`, 3 seeds, `selection_gbp` +£6,765
sd £1,770; 272 accounts, independent sd £1,538, ratio 1.15; worst account **PROS-2019-0136, sd
£1,055, 47%** of summed variance. The 2017 placebo family (4 seeds, sd £117) is a single account,
C5_2, holding all of it. I cannot yet say whether that is the placebo working as designed or a
leak. That is a question for whoever next reads that family; I have not filed it as a finding.

**Wired, this landing:** `grade_per_customer_switch_seeds` (each pair's summary carries
`effect_error`, printed under the channels) and `run_value_cycle_ab.noise_floor`
(`selection_effect_error`). `tools.savings_claim_interaction_ratio` leaves the orphan baseline.
**Second landing, the other two grades.**
- `size_term_paired_floor`: each leg now keeps `net_margin_by_account_gbp`, the value arm's net
  minus the control's for each account. Each pair keeps seeing − blind for each account, and the
  report carries `net_margin_effect_error`. Shards written before today have no column, so they
  read `available: false` and name their seeds. They do not read as a spread of zero.
- `run_price_ladder`: it runs at one seed, with rungs instead of seeds, so there is no error bar.
  Each rung carries `move_from_first_rung_by_customer` (`effect_concentration`): the total, the
  gross absolute movement, `total_to_gross`, and the largest supply point. It is keyed by supply
  point, because that is how the household-share view keys its rows.
- `redraw_effect_error`'s per-seed fields are now `effect_concentration` per seed, so one function
  spells both shapes.

Neither has a real artefact that carries the new columns yet. Both need a fresh run, and I have
started none. The next size-term family or ladder run prints these figures without any further
change. Every new leg was mutation-checked. Dropping the blind leg from the size-term column at
first did NOT fire. That was a missing test, not an equivalence: the stub's account C sits at −1 in
both legs, so its paired move must be 0, and the test now asserts that.

Steer 1.4 is wired into all five paired grades named in the inventory.

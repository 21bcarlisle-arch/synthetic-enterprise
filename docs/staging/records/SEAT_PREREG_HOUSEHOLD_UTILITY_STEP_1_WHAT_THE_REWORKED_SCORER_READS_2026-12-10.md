**Severity:** LATENT · **Lane:** W2_customer_generator · **Work:** `household-utility-build` (step 1 of 5)
**Knowledge:** `how-gb-households-weigh-their-needs` -- `docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md` §9; design `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md` §1.1, §2, §6, §8

# Pre-registration: what the per-household utility scorer reads on the last graded book, written before it runs

*Written 2026-12-10, before `simulation/household_need_weights.py` and `tools/need_weights_value_verdict.py`
were changed. Step 1 of the design's §8 is the only step that does not wait on another.*

## What step 1 changes

1. **The unit.** ΔU_h in utils pinned per household, with no £ rate across households. The published size is the
   money-metric view: ΔU_h over h's utility of one of its own pounds, labelled as derived and never summed.
   The level of β_cost on the logit scale is a GAP (step 2 fits it to the Big Switch saving gradient). Signs, shares
   and the money-metric view do not depend on it, so step 1 publishes only those.
2. **Affordability before attitude (§1.1).** A household under money pressure (structurally negative margin, or a
   buffer under £1,000 per WAS) has its carbon weight and the taste part of its control weight scaled by `a`,
   swept {1, 0.5, 0}. Certainty is not attenuated. m_h (the cost-weight rise) is a GAP carried as 1. Sweeping it would
   attenuate certainty too, which the design rejects.
3. **Time has no £ rate (K8 §9).** The DfT travel-time anchor goes. Time keeps its income gradient (direction
   only) as a relative weight. Its level is None with its reason, so a measured nonzero time delta names `time`
   as unpriced and can never read as "better".
4. **The three-part draw.** Each latent is split into structural, attitudinal and noise parts. The noise share of the
   total is swept {0.5, 0.7} (§9 row 8). The split leaves each household's latent unchanged, so **by construction no
   scoring output moves with the noise share**. It matters from step 2 on, when behaviour and discovery read the parts.
5. **Reporting (§6).** Breaches are counted first. Then come the share better, unchanged and worse, overall and by
   precarity band and payment method, then the median and quartiles of the money-metric view, and the transfer
   part in real £. The verdict reads the **median's** sign and the majority share in every sweep world. The mean
   and the precarity equal-weight mean are removed, because each is a sum across households.

## Predictions, before running

- **P1, the last graded book** (`docs/observability/value_cycle_ab_s1_three_arm_20261201a.json`): `available: false`,
  with the reason "predates the column". The pre-change scorer read exactly this today (checked). No three-arm
  artefact under `docs/observability/` carries `household_paid_by_customer_year`, so **no graded book can be scored
  per household yet**. The continuation `value-run-emits-the-per-household-need-records` is the step that writes one.
- **P2, a cost-only vector** (the reader's only measured need): in every sweep world the share better equals the
  share of households whose cost fell. The median money-metric equals minus the median cost delta to 1e-9. The verdict
  is "we cannot tell" with `floor` named. A uniformly dearer arm is still "worse". No world disagrees, because `a`
  touches only needs that are unmeasured.
- **P3, the noise sweep**: every per-household ΔU is identical between noise share 0.5 and 0.7 (bitwise).
- **P4, the affordability sweep CAN move a verdict**: a carbon gain that pressured households alone would trade
  for a small cost rise is "better" at a=1 for them and "worse" at a=0. The verdict names `affordability`.

If P2 or P3 fails, the rework changed something it says it did not.

## Results

*Run 2026-12-10, after the predictions above were written.*

- **P1 held.** The reworked `tools/need_weights_value_verdict.py` on `value_cycle_ab_s1_three_arm_20261201a.json`
  returns `available: false` with "predates the column". No graded book can be scored per household until a value
  run writes `household_paid_by_customer_year`. That is the continuation `value-run-emits-the-per-household-need-records`.
- **P2 held** (`test_a_cost_only_vector_moves_with_a_sweep_it_cannot_reach`). Across all 17 worlds the share better
  equals the share whose cost fell, and the median money-metric equals minus the median cost change. Cheaper reads
  "we cannot tell" with the floor named, and dearer reads "worse".
- **P3 held** (`test_the_noise_share_moves_a_household_s_score`). ΔU is bitwise identical at noise share 0.5 and
  0.7. At 1,500 households the realised noise variance was 0.51/0.71 (certainty), 0.49/0.68 (control), 0.50/0.71
  (time) and 0.51/0.71 (carbon), against 0.5/0.7.
- **P4 held** (`test_affordability_cannot_bind_before_attitude`). Engaged, pressured households trade £1 for 100 kg
  saved at a=1 and refuse it at a=0, and the verdict names `affordability` alone. Certainty and unpressured households
  do not move with `a`.

**Numbers at real inputs** (1,500 world households): **27.7% are under money pressure** (320 struggling, 96
behind, none in the "none" band). In the carbon 0.135 / control 135 corner, the pressured households' median carbon
weight is £0.0169/kg at a=1, £0.0084 at a=0.5 and 0 at a=0. Their mean control weight is £64.5, £33.7 and
£2.9 a year. At a=0 what remains is the revealed floor of knowing standard-credit payers, which is not attenuated.

**What step 1 did not do:** the engagement-propensity fidelity fix and the engagement-type mixture are step 1b
(`household-utility-step-1b-engagement-fidelity`). The time-pressure state (§9 row 4) goes in the barrier, which
step 2 builds. No behaviour reads any weight. `NEED_WEIGHTS_SCORED_IN_RUNS` is still False.

**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# The world's demand never reads a household's own tariff, so no fork can defeat the savings claim

Found while building ρ, the harness's interaction ratio per savings-claim type (steer 2.4,
`tools/savings_claim_interaction_ratio.py`; record
`docs/staging/records/SEAT_RESULT_RHO_PER_SAVINGS_CLAIM_TYPE_AND_THE_PAPERS_CLAIMS_CHECKED_2026-11-30.md`).

## What is wrong

`household_value_share` prices a household's observed volume at the default tariff. The world's exact
fork is the same household on the default tariff, under the same disturbance. Its volume is the
observed volume on every draw, by construction:

- `simulation.fabric_demand_path.build_fabric_series` and `build_fabric_series_for_site` take no tariff
  input;
- `simulation.price_response` scales demand by the **cap** rate, not the tariff the household is
  charged. Its docstring names this as the W1_12 demand↔tariff coupling;
- `simulation.demand_response.apply_demand_shift` moves ToU load between hours and conserves each
  day's kWh.

So ρ = 0 exactly and the grade is `world_cannot_defeat`. That is the world's silence, not the claim's
validity (K2: zero is the one value we know is wrong). SERL gives a household's own-price response
(median elasticity −0.099 for electricity), and a household whose price we cut uses more.

## What it would read if the world pressed back

The record prints ρ with the fork's volume moved by SERL's own elasticity. At a 30% saving
(default/paid = 1.3) with a 3% volume spread across draws, the claim **overclaims**: ρ 1.16
[1.10, 1.22] at the SERL median, and 6.35 at the lower quartile. The book total it claims is 15%
above the fork's (666,614 against 580,821 in the synthetic book). The paper's mean-difference form
reads ρ 0.04 there. At savings of 10% or less it holds everywhere in the table. The volume spread
across disturbance draws is not measured (GAP), and the result turns on it.

## Done means

Either the world couples demand to the tariff charged (W1_12, a world change made for fidelity and
decided blind to company results), and `household_value_share` is graded on a real fork; or the
K8 note keeps saying the claim is untested in this world, and the claim carries the volume assumption
as a range. `test_household_value_share_today_is_the_worlds_silence_keyed_to_the_coupling` goes red
the day the coupling lands.

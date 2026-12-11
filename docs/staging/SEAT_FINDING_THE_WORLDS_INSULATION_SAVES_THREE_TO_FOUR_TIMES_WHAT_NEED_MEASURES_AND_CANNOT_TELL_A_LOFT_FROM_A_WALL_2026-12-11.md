**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_18_the_housing_joint_the_sample_and_the_ceiling` (blocks its insulation lever)
**Knowledge:** what-a-house-does-to-its-energy (`docs/market_research/housing_joint_phase1_what_the_draw_already_carries.md`, the 2026-12-11 insulation section)

# The world's insulation saves 3-4 times what NEED measures, and it cannot tell a loft from a wall (2026-12-11)

**Found by** a worker tick on W2_18. It was printing the insulation lever's ceiling at real inputs
before building it. The ceiling was not built, because it would have published this defect as a ceiling.

## What was measured

`premise_trace.generate_premise_trace` was run on C1 weather for 2019, seed 42, three people, with a gas
combi. The same home was drawn at each `InsulationLevel`, across four eras and three house types.
POOR→PARTIAL saves **9-22%** of the gas meter, and POOR→FULL saves **20-45%**. For a 1965-80 semi that is
1,203 and 2,636 kWh, out of 8,185. The table is on the knowledge page.

NEED's measured median savings are loft 2-4%, cavity 7.3-9.5%, cavity plus loft 9%, and solid wall plus
loft 14%. Against the matching NEED figure (solid plus loft for pre-1919, cavity plus loft after), the
world's FULL is 2.2-4.7 times measured, median about 3.3. Modelled savings run about 1.4-1.75 times
measured, so the world is still 1.3-3.4 times the modelled figure.

## Why

`fabric_physics._INSULATION_U_MULTIPLIER` (FULL 0.40, PARTIAL 0.70, POOR 1.00) multiplies **every**
opaque element. FULL also cuts infiltration by 15%.
`what_rdsap_and_sap_publish_for_a_homes_fabric_by_age_band.md` already marks PARTIAL as
"contradicted, and conceptually mismatched". RdSAP insulates one element to its own ratio and leaves
the rest as built. The draw already knows which element is missing:
`premise_population.draw_premise_from_joint` computes `loft_present` and `wall_present`, then
collapses them into the enum.

## The fix, and its prediction

Carry `loft_present` and `wall_present` (cavity or solid) on `Household`, and apply RdSAP Table 6's
per-element ratios. For example, cavity fill takes the wall from 1.5 to 0.7. Leave the other elements at
their as-built U. This is a fidelity change to the baseline, decided blind to company results, and it
moves every home's gas.

**Prediction, filed before any run:**
- A cavity-only fill falls to 8-14% of a 1965-80 semi's meter, and a loft-only fill to 3-7%.
- The stock's mean gas moves by under 5%, but its sign is not predicted. PARTIAL homes lose
  roof insulation they never had, or gain wall insulation, depending on which element is missing.

Also note the interaction with the sunlight finding
(`SEAT_FINDING_THE_WORLDS_PV_YIELDS_HALF_AGAIN_...`): heating gas may already be understated through
excess solar gain. So the gas totals should be checked against their TDCV and NEED bands after each
change separately, not after both together.

## What it blocks

- W2_18's insulation lever ceiling (loft, cavity, solid wall), in physical units.
- Any advice or tariff figure the company prices against the world's response to insulation. A
  household that insulates in the world sees 2-5 times the saving NEED measures in GB.

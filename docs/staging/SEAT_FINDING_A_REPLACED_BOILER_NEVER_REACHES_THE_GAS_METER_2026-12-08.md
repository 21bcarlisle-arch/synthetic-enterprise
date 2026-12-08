**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** heat-pumps-and-fabric (`docs/market_research/heat_pumps_and_fabric_measures_2026-10-25.md`, not yet amended: the K8 step is the successor's)

# A replaced boiler never reaches the gas meter (2026-12-08)

`simulation/life_events.py` fires `boiler_replaced` and resets `boiler_age` to NEW. The gas level a leg settles on is `HouseholdDemandRegister.gas_eac_multiplier_for_date` (`simulation/household_demand.py:179`). That function returns the heat-pump residual, 1.0, or `epc_consumption_multiplier()` (EPC band and insulation cap). No branch reads `boiler_age`. `boiler_age` reaches fuel only in `fabric_physics._fuel_for` through `_BOILER_EFFICIENCY`, which is not the path that settles a gas leg's AQ.

**Measured on the ae4fe0cd92 book:** all 7 mid-supply `boiler_replaced` events on gas legs leave the multiplier unchanged on the install day (`/var/tmp/se-rule3/rows.json`). The meter cannot show the effect either way. Single-leg year-on-year gas moves ±25% (placebo p10–p90 0.745–1.311), which is wider than any boiler saving.

**Why it matters (K2):** the omission asserts zero saving. NEED's measured condensing-boiler saving is several percent of gas, and fabric_physics assumes 11% (OLD→NEW). That hides a money and carbon saving (M3) that advice could find. No billing invariant moves.

**Carried by:** `w2-boiler-replacement-reaches-the-gas-meter`. K8 comes first: reconcile `_BOILER_EFFICIENCY` with NEED as a belief with a range by install year, on the heating share. Then the world build goes through the `aq_on` route that ae4fe0cd92 made.

This file was first cited by the tick that wrote that continuation, but it was never landed. It is recreated here from the code and the book.

**Built 2026-12-08.** K8 is on heat_pumps_and_fabric_measures, "A replaced boiler's measured saving". `gas_eac_multiplier_for_date` now multiplies by NEED's measured saving for the install year, as a belief with a range of 2.0–7.4% that fades a tenth by year 5. It lands from the install day through the `aq_on` route. Building it surfaced a second defect, now fixed: the boiler draw was an `elif` of the heat-pump branch, so a heat-pump-eligible gas home never replaced its boiler. On 1,807 drawn gas homes, replacements went from 148 to 698. Control: `tests/simulation/test_a_replaced_boiler_reaches_the_gas_meter_on_its_install_day.py` (both mutations fire). Still open: the E&W per-year values and the failure-rate source, under `w2-need-boiler-saving-by-year-england-and-wales`.

**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** `W1_14_weather_cells_for_household_heat_load` (found by `W2_18_the_housing_joint_the_sample_and_the_ceiling`, which it blocks on the PV lever)
**Knowledge:** what-a-house-does-to-its-energy (`docs/market_research/pv_roofs_orientation_and_yield_2026-10-25.md` §5, which holds the published yields this is measured against)

# The world's PV yields about 1.5 times the published figure, because its sunlight is too strong (2026-12-11)

**Found by** a worker tick on W2_18, while printing the PV lever's ceiling at real inputs before
building it. The ceiling was not built: it would have published the defect as a ceiling.

## What was measured

`premise_trace.pv_generation_kwh` gives 1 kWp a year of the real Open-Meteo archive
(`sim/weather_data/C*.csv`). Latitude is `DEFAULT_LATITUDE_DEG` (53°N), and the result is in
kWh per kWp:

| Cell | 2016 S / E-W / N | 2019 S | 2022 S | 2024 S | E-W ÷ S | N ÷ S |
|---|---|---|---|---|---|---|
| C1 | 1,272 / 910 / 509 | 1,352 | 1,329 | 1,226 | 0.72-0.74 | 0.40-0.44 |
| C2 | 1,218 / 876 / 496 | 1,258 | 1,213 | 1,127 | 0.72-0.73 | 0.40-0.42 |
| C3 | 1,176 / 845 / 477 | 1,218 | 1,149 | 1,136 | 0.71-0.73 | 0.39-0.42 |
| C4 | 1,258 / 902 / 506 | 1,317 | 1,278 | 1,179 | 0.72-0.74 | 0.40-0.44 |

**Published figures, already in the knowledge layer (pv_roofs §5):**

- PVGIS south 35° at Manchester (53.5°N) is **886**. That is modelled, unshaded and well maintained, at 14% losses.
- The DESNZ FiT measured fleet median is **806-920** by year.
- E-W is 0.76-0.81 of south at 35°, and N is 0.50-0.56.

So the world's south yield is **1.27-1.53× PVGIS** at its own latitude, while carrying *more* loss
(a 0.80 derate against PVGIS's 0.86). It is **1.22-1.68× the fleet median**. Its orientation ratios
are low: E-W 0.72 against 0.76-0.81, and N 0.40 against 0.50-0.56.

## Where it comes from: three factors, two of them not yet separable

C1, 2019, 53°N, in kWh/m²/yr:

| | Value | Against |
|---|---|---|
| Clear-sky GHI, the module's `0.75 × I0 × sin(alt)` | 1,774 | 1,670 under the Haurwitz form the docstring names (`1.098 sin α · e^(−0.057/sin α)`). **The envelope is 6% high.** |
| GHI after `cloud_attenuation` on the daily-mean cover | 1,325 (mean factor 0.747) | GAP: there is no sourced annual GHI for the cells. From PVGIS 886 kWh/kWp at 14% loss, plane-of-array is about 1,030, so GHI is about 900-950 **[derived]** |
| Plane-of-array (south 35°) ÷ GHI | 1.28 | `_PV_BEAM_FRACTION = 0.80` and the 3.0 transposition clamp. A UK annual diffuse share near half would give a smaller ratio **[unverified]** |

Together the three must account for the excess at the panel: the world's plane-of-array is
1,352 / 0.80 = 1,690 kWh/m², against about 1,030 implied by PVGIS, a factor of 1.64 **[derived]**.
The envelope's 1.06 is measured. **I cannot yet say** how the remaining factor of about 1.55 divides
between cloud and transposition. That needs a sourced annual GHI at the cells
(MIDAS Open hourly global radiation, or SARAH-3, both named in pv_roofs §6).

One mechanism is a mathematical certainty, not a guess. Kasten-Czeplak is convex in cover
(`cc^3.4`). Applied to a **daily mean**, it understates the attenuation of a day that was clear in
the morning and overcast in the afternoon (Jensen). So it biases GHI upward, with the size of the
bias unmeasured.

## Why it matters beyond PV

GHI is also the solar *gain* into the thermal model (`phi_s = ghi × solar_aperture_m2`).
`the_cell_decision_and_what_the_world_actually_uses.md` measured that solar gain offsets **20.4% of
heating fuel** on a representative semi. If GHI is a third too strong, heating gas is understated
across the world.

The world's gas levels are judged against TDCV and NEED bands. So some other parameter may now be
holding those bands up against an inflated free-heat term. **Correcting the sun alone could move the
gas totals out of their bands, and that would be the instrument revealing a compensating error, not
a reason to leave the sun wrong.**

That makes this a fidelity change to the baseline, decided blind to company results. It moves
published demand, so it needs a measured step of its own, with a written prediction of the gas
movement first.

## What it blocks, and what it does not

- **W2_18's PV lever ceiling is held on this.** The per-kWp yield of each house's own roof is
  straightforward to carry on the trace once the sun is right. Built now, it would be 1.3-1.5× too
  large on every roof.
- Live PV homes' generation and export are overstated by the same factor today.
- The flow-temperature ceiling (`311ab7a818`) is a share of metered heating gas. It inherits
  whatever gas error this causes, but not the irradiance directly.

## The smallest run that answers the next question

Fetch a sourced annual GHI for the cells' locations: MIDAS Open station global radiation, or
PVGIS's horizontal irradiation at the cell coordinates (calibration only, never a runtime input).
Then split the 1.64 into its envelope, cloud and transposition factors, one variable at a time.
Prediction, filed before that: cloud is the largest of the three, and the envelope is the smallest
(6%).

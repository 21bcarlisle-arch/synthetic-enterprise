**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** what-a-house-does-to-its-energy

# The world's electric house against its own gas twin: fabric or fuel? (2026-12-02)

Delivery item `electric-heated-home-heated-zone-level-against-efus-metered`. Hand-off from
`SEAT_FINDING_ELECTRIC_HEATED_HOMES_HEAT_PART_OF_THE_HOME_ARM_2026-12-02.md`. With the partial-home arm
on, the 7 electric houses that have a whole 2022 in the book run at a median of 31.8 kWh/day. SERL's
storage p75 is 17.53, and EFUS 2011 metered all storage homes at a median of 18.4 (E11). Two leads were
handed over: (a) the 2R2C fabric over-reads for these homes, as SAP does (E12); (b) a storage heater's
uncontrolled release differs from the hysteresis delivery model. The K8 page is amended in the same
commit: `docs/market_research/how_electric_heated_homes_heat_by_main_fuel_efus_ehs_2026-12-01.md`,
§"Why the electric house's heated zone runs high".

## What discovery already says, before any new run

1. **The same fabric, heated by gas, reads SERL's gas level for houses.** The gas-level arm
   (4b7ba1008b, `/var/tmp/se-gasscale/`) put 90 gas fabric homes through the same `build_fabric_series`
   on the same C1 weather. Terraced read −14% against SERL Fig 45, semi +8%, detached −10%; NEED bands
   3–5 were within 5%. If the 2R2C fabric over-read in general, as SAP does for storage homes (E12),
   gas houses would overshoot too, and they do not. So lead (a) can only hold if the electric houses'
   fabric draw is worse than the gas houses', or if the fabric over-reads only for electric homes.
   The electric houses' draws are no outlier: heat-loss parameter 1.3–5.1 W/m²K, which is the same
   pre-1919-to-1980s, partly insulated range the gas stock draws.
2. **The world's storage heater releases exactly what a direct heater would.** `fabric_physics`
   (§"A storage heater charges off-peak and releases on demand"): "THE ROOM IS UNTOUCHED". The charge
   is moved to the night on the meter. No standing loss, a controller with perfect foresight. So in
   the world, lead (b) cannot be what makes storage houses high: storage and direct houses deliver
   the same heat. The world's direct-electric houses are as high as its storage houses (SYN-2016-116,
   direct, 42.1; SYN-2016-076, direct, 42.2). Whether a real storage heater gives *more* heat
   (uncontrolled release) or *less* (a charge set too low, heat gone by evening) is the K8 question.

## Pre-registration (written 2026-12-02, before the twin run)

**The run** (`/var/tmp/se-elechz/twin.py {e0,g}`). The 23 electric houses (no flats) of the post book
use the probe of the partial-home arm: own Household, `build_fabric_series` with the price response on,
archive weather C1, 2021–2022. Two arms, partial-home off in both so that only the fuel differs:
- **e0**: as drawn, electric.
- **g**: the same Household with `heating_system = GAS_BOILER_COMBI`. The fabric, occupants, setpoint
  draw and weather are all unchanged.

Readouts, 2022: delivered space heat (kWh/day, the sum of `heat_delivered_kwh`), metered fuel, and the
2022 comfort constraint's rationing intensity.

- **Q1 (how much the world's fuel price already cuts).** In the median house, e0's delivered space heat
  is **10–30% below g's**. The prebound response reads last year's bill. At the electricity reference
  price an electric house's bill pressure gives an intensity of about 0.3 (the K8 page's table). At
  the gas reference price the gas twin sits near zero.
- **Q2 (the fabric does not over-read for these houses).** The g twins' median 2022 gas lands within
  **±25%** of SERL Fig 45's median for the gas stock by built form, weighted to the twins' own mix.
  If the twins overshoot by more than 50%, lead (a) is live for these houses and Q3 is void.
- **Q3 (the conclusion I expect).** The world's electric house delivers **at least 70%** of its gas
  twin's space heat (the complement of Q1). The published like-for-like ratio is about 50% (E13, FHB20,
  a blog only, the paper not read). E11/E12 bound it from the other side: storage homes meter at about
  half what SAP's full-comfort physics says. If Q2 and Q3 both hold, the gap is neither (a) nor (b)
  as framed. It is **(c), how much heat an electric household buys**. The world's electric household
  heats almost like a gas one, and published electric households heat about half as much. The lever is
  then the prebound response's fuel blindness (G3: the £1,200 reference, the 0.35 slope, the
  intensities), and changing it is a K8 question about published behaviour by fuel. No constant is
  touched here.
- **Q4 (storage against direct).** In e0, the median storage house and the median direct house are
  within 20% of each other in delivered heat per W/K. That is a check that the world has no storage
  effect at all, which follows from point 2. It is not evidence about real storage heaters.

## Results

*(filled after the run; nothing above this line is edited after it)*

Probe: `/var/tmp/se-elechz/twin.py {e0,g}`, outputs `e0.json` and `g.json` there. All 23 houses have a whole
365-day 2022 in the trace. One choice was not in the pre-registration: the gas twin needs a boiler age
(a boiler with age `na` refuses), and `MID` was used for all 23. Mechanism off, e0 reproduces the
partial-home arm's `off`: the 7 whole-2022 houses run at a median of 32.8 kWh/day in both.

| 2022, kWh/day, median | e0 (electric) | g (gas twin) |
|---|---|---|
| Delivered space heat, all 23 | 19.7 | 25.0 |
| Space heat ratio e0 / g, per house, all 23 | **0.81** (0.60–0.93) | |
| Space heat ratio, the 7 whole-2022 houses | 0.86 | |
| Rationing intensity (2022 comfort constraint) | 0.67 | 0.05 |
| Electricity that is not space heat, the 7 | 12.0 | 8.7 (the twin's whole meter) |

The twin's gas by built form against SERL Fig 45 (gas-boiler stock):

| | n | twin gas | SERL | twin vs SERL |
|---|---|---|---|---|
| terraced | 5 | 23.2 | 24.19 | −4% |
| semi | 4 | 34.2 | 27.08 | +26% |
| detached | 14 | 42.1 | 35.90 | +17% |
| all, against the mix-weighted SERL mean | 23 | 33.7 | 31.82 | +6% |

- **Q1 HOLDS.** e0 delivers 19% less space heat than its gas twin, at the median house. That is
  inside 10–30%. The world's fuel-blind prebound response already does this: last year's electric
  bill drives the rationing intensity to 0.67, against 0.05 for the twin.
- **Q2 HOLDS overall and fails narrowly for semis.** The twins land at +6% against the mix-weighted
  SERL mean. Semis sit at +26% (n=4, one PRE_1919 POOR home at 62.3 kWh/day), just outside ±25%.
  Nothing is near the +50% that would make lead (a) live. **The same fabric heated by gas lands on
  SERL's gas level, so the fabric does not over-read for these houses as SAP does.** This agrees with
  the 90-home gas arm (4b7ba1008b).
- **Q3 HOLDS.** The ratio is 0.81, which is at least 0.70. The world's electric household buys about
  four-fifths of the heat its gas twin buys in the same house. The published like-for-like figure is
  about a half (E13; FHB20 is a blog only, so this is **not established**).
- **Q4 HOLDS.** Space heat per kW/K of heat loss: storage 69.4, direct 69.2. As point 2 says, the
  world has no storage effect at all.

**One thing the pre-registration did not foresee.** A third of the electric house's meter is not
space heat. Of the 7 houses' 32.8 kWh/day, 19.7 is space heat. The other 12.0 is the 8.7 the gas twin
also meters (lights, appliances, and in some homes an EV or an outlier) plus a median of 3.7 of
electric hot water. So even if electric households bought **half** their twin's heat, as E13 says,
the median house would sit at about 12.5 + 12.0 ≈ 24.5 kWh/day [derived]. That is still above SERL
storage p75 (17.53) and EFUS's all-storage median (18.4, about two-thirds of it flats). The level gap
has two parts, and space heat is the larger one but not the only one.

**Answer.**
- **Lead (a), the fabric over-reads: not supported.** The same 2R2C fabric, heated by gas, lands on
  SERL's gas level (+6% across the mix). E12's "SAP about twice actual" for storage homes is SAP's
  full-comfort physics against electric households that buy less heat. It is the behaviour gap seen
  from the other side, not evidence that the fabric is wrong.
- **Lead (b), storage release: absent from the world, and not the lead.** Storage and direct houses
  deliver identical heat per W/K. Direct-electric houses are as high as storage houses, so no storage
  mechanism could close the gap for them. What a real storage heater does is a K8 GAP (G5 on the
  page).
- **The lead is (c), how much heat an electric household buys.** The world already cuts its heat by
  19% through a fuel-blind bill response. Published evidence says about 50%. Closing that is a change
  to published behaviour by fuel, so it waits for a K8 read of the FHB20 paper (G2) and of any
  by-fuel heating-intensity evidence. The prebound constants (G3) are not touched, and no constant
  is tuned here.
- **The non-space-heat third** (12.0 kWh/day, of which electric hot water is 3.7) is a separate
  measurement against published electric-heated base loads. It is not attributed here.

The comfort cap, the gas E4 arm and the stock-mix reweight were not touched. No company result was read.

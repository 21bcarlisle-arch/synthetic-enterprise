**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** what-a-house-does-to-its-energy

# Electric-heated homes heat part of the home: the arm, pre-registered (2026-12-02)

Delivery item `electric-heated-homes-heat-part-of-the-home-arm`. Builds choice 1 of
`docs/market_research/how_electric_heated_homes_heat_by_main_fuel_efus_ehs_2026-12-01.md` (the K8 page;
evidence E1–E6 and GAP G1 are cited from there). One world arm: electric storage and direct-electric
homes leave part of the home unheated. The comfort cap (0.35 / 3.5 °C / 0.45) is not touched. Gas homes
(choice 2) and the stock-mix reweight (choice 3) are separate later arms.

## The mechanism (what is built)

Each electric-heated premise draws, once, the share `u` of its heat-loss area that the heating leaves
off. That zone floats. It loses heat outside through its own share of the fabric, `u·H`, and gains it
from the heated zone through internal walls, floors and door gaps, `r·u·H`. The zone has no heater and,
in this first cut, no capacity of its own (quasi-steady). The heated zone then sees an effective
heat-loss coefficient:

    H_eff = H · [ (1 − u) + u · r / (1 + r) ]      i.e. H falls by u·H / (1 + r)

and the floating zone sits at `T_u = T_a + (T_i − T_a) · r / (1 + r)`.

The heat source keeps its whole-home size (storage heaters stay installed in the room that is off). The
heated zone's capacities are left whole, as are its gains and solar aperture. The direction of that
simplification is stated in the code.

Drawn by heating type:
- **Whether any room is off.** P = 0.87 for electric-heated homes (E4, EFUS 2011 by main fuel:
  electricity 87%). The low end of the range is 0.44 (E5, EFUS 2017: non-central homes with a
  *habitable* room unheated by *any* system). E4 counts rooms the main heating leaves off even where a
  plug-in heater warms them (E6: 56% of storage homes), so 0.87 errs toward a bigger drop. That is the
  direction that flatters this arm's thesis. The sensitivity at 0.44 is run alongside.
- **How many rooms.** 1 / 2 / 3 with 0.53 / 0.28 / 0.19 (E5, footnote 20; the figures are for all
  households, not by fuel).
- **Each room's share of heat-loss area.** `1 / (bedrooms + 3)` rooms, i.e. the bedrooms plus living
  room, kitchen and bathroom. Halls and landings are not counted as rooms. **GAP G1**: no published
  heated-floor-area fraction by fuel. This is a stated belief, capped at u ≤ 0.6.
- **Coupling ratio r.** A belief with a range, 1.5–5, central 2.5. It comes from a bedroom's
  partition, floor and door-gap conductance (about 70 W/K) against its own exterior (about 25 W/K).
  The derivation is in the code beside the number. It is not sourced: no published inter-zone
  conductance has been read.

The draw applies to the trace generator (`premise_trace.generate_premise_trace`), which is what the
book reads. `fabric_physics.simulate_premise` (tests only) is unchanged.

## Pre-registration (written 2026-12-02, before any run of the arm)

The run: the 39 electric fabric homes of the 89b48166d post-arm book
(`/var/tmp/se-elecfabric/post.json`). Each home's own Household goes through `build_fabric_series` with
the price response on, on archive weather site C1 for 2021–2022. The run is done twice, with the
mechanism off and then on. The readout is 2022 electricity kWh/day.

The physics, before running. With u ≈ 0.17–0.2 for one room and r = 2.5, H falls by about 5–6% in a
home with a room off. Averaged over the draw (13% of homes with none, some with two or three rooms) it
falls by about 6%. Space heat is most of an electric house's electricity, and the following year's
price response gives some of the saving back. So:

- **P1 (size).** The median electric house's 2022 electricity falls by **3–10%**, central about 6%.
  None of the 7 houses with a whole 2022 reaches SERL storage p75 (17.53 kWh/day).
- **P2 (all homes).** Across all 39 homes the median fall is also 3–10%. Flats fall by a smaller
  absolute amount than houses.
- **P3 (the cold-bedroom signature, a sanity check rather than the grade).** In homes with a floating
  zone, its December–February 2022 mean sits **2–5 °C** below the heated zone's mean air temperature.
  For scale: if gas homes gained the same zone at their E4 rate (63%), the expected fuel gap in mean
  bedroom temperature is about (0.87 − 0.63) × 3.4 ≈ 0.8 °C. E1 measures 1.1 °C. Same order.
- **P4 (the conclusion I expect).** The arm closes **less than a quarter** of the gap between the
  world's median electric house (33.8 kWh/day, book) and SERL storage p75 (17.53). Partial-home
  heating is real, and it carries the cold-bedroom signature, but by itself it is not the lead on the
  level. If it closes more than half, my physics reasoning above is wrong and this page must say so.
- **P5 (the 0.44 sensitivity).** At P(any room off) = 0.44 the falls in P1 and P2 roughly halve.

If P4 holds, the next lead is the heated zone itself. EFUS 2011 metered storage homes at a median of
18.4 kWh/day (E11), and SAP-class physics is published as overestimating consumption about twofold
(E12). That points at the fabric or the hours for electric homes, not at rooms.

## Results

*(filled after the run; nothing above this line is edited after it)*

Probe: `/var/tmp/se-partialhome/arm.py {off,on,low}`, outputs `off.json`, `on.json`, `low.json` there. It
covers 39 homes (23 houses, 16 flats) on C1 weather, with the price response on. Mechanism off, the
probe reproduces the book: houses with a whole 2022 have a median of 32.8 kWh/day here, against 33.8 in
the book. 33 of the 39 homes draw a room off.

| 2022 electricity kWh/day, median | off | on (0.87) | low (0.44) | median fall, on |
|---|---|---|---|---|
| All 39 | 22.0 | 21.1 | 21.1 | 4.2% |
| Houses (23) | 29.9 | 29.3 | 29.3 | 5.1% |
| Flats (16) | 12.1 | 11.5 | 12.1 | 3.7% |
| Houses with a whole 2022 in the book (7) | 32.8 | 31.8 | 32.8 | 3.1% |

- **P1 HOLDS, at its low end.** The 7 houses fall by a median of 3.1%. On, they run 22.1, 23.7, 27.0,
  31.8, 36.2, 36.9 and 42.1 kWh/day, and none reaches SERL p75 (17.53).
- **P2 HOLDS.** The median fall over all 39 homes is 4.2% (mean 4.8%). Flats lose 0.76 kWh/day on
  average against 1.51 for houses.
- **P3 HOLDS.** In homes with a floating zone, the zone's December–February mean sits a median of
  3.44 °C below the heated zone's (range 2.6–4.8). The heated zone itself warms by a median of 0.16 °C.
  Its heat-loss coefficient is smaller, and next year's bill pressure eases.
- **P4 HOLDS.** The arm closes 6.6% of the houses' gap to SERL p75 (32.8 → 31.8 against a target of
  17.53), far under a quarter.
- **P5: FAILS as written, holds on the mean.** I wrote "the falls roughly halve" and graded on medians.
  At 0.44, only 17 of 39 homes draw a room off, so the median home has none and its median fall reads
  0.0%. On the mean, the fall goes from 4.8% to 2.6%, which is roughly half. The prediction was loosely
  specified. The median was the wrong statistic for a draw that leaves most homes untouched.

**Answer.** Partial-home heating, at EFUS's published rate, is real and carries the cold-bedroom
signature, but it moves an electric house by about 3–5%. It is not the lead on the level. The world's
electric houses are still roughly twice SERL's storage p75. Since the price response gives some of the
saving back, raising the room count or lowering `r` within its range does not change the conclusion: at
the extreme (u at the 0.6 cap, r = 1.5) H falls by 24%, and the median draw is nowhere near that.

**The mechanism stays in the world.** It is a fidelity change: EFUS publishes the unheated rooms, and
the zone temperature is what comfort and the health floor should read for these homes. It was decided
on the published evidence, not on this result. The company's results were not read.

## What follows

- **Next lead, the heated zone itself (E11, E12).** EFUS 2011 metered storage homes at a median of
  18.4 kWh/day, and Ofgem declines SAP-based storage consumption as roughly twice actual. The world's
  electric house heats its heated zone to a gas house's delivered heat. Two questions are open. Does
  the 2R2C fabric for an electric home over-read, as SAP does? Or does a storage heater's
  uncontrolled release (charge set the night before, heat given whether wanted or not) differ in
  delivered heat from what the hysteresis model assumes? Both need a K8 read first. Hand-off
  `electric-heated-home-heated-zone-level-against-efus-metered`.
- Gas homes' own E4 rate (63%), and the EHS stock-mix reweight, stay separate arms as filed.
- The plug-in top-up heater in the room that is off (E6) is not modelled. Leaving it out errs toward
  a bigger fall here, which only strengthens P4.

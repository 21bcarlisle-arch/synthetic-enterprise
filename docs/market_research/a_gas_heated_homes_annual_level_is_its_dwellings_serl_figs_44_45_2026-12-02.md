**Knowledge:** what-a-house-does-to-its-energy

# A gas-heated home's annual gas level is its dwelling's: SERL Figs 44 and 45 (2026-12-02)

K8 page for delivery item `gas-level-from-the-fabric-trace-not-the-tdcv-draw`, written before the
build. The finding behind it: `docs/staging/SEAT_FINDING_THE_WORLDS_GAS_LEVEL_IS_A_TDCV_BAND_DRAW_AND_THE_FABRIC_TRACE_ONLY_SHAPES_IT_2026-12-01.md`.

## 1. What the published record says

**SERL Statistical Report Vol 2, data release** (Smart Energy Research Lab, UCL; figshare 25472560 v2,
read 2026-12-01). Gas-heated homes, 2022 gas, median kWh/day (n):

| By building type (Fig 45) | | By floor area (Fig 44) | |
|---|---|---|---|
| Purpose-built flat | 13.53 (550) | ≤50 m² | 11.92 (260) |
| Converted flat | 18.28 (100) | 51–100 m² | 21.62 (2,200) |
| Terraced | 24.19 (1,700) | 101–150 m² | 33.12 (880) |
| Semi-detached | 27.08 (2,130) | 151–200 m² | 43.37 (230) |
| Detached | 35.90 (1,770) | >200 m² | 57.19 (120) |

Gas use rises about fivefold from the smallest to the largest floor-area band, and by 2.65× from a
purpose-built flat to a detached house. **The dwelling sets the level.** That is also what physics
says: a home's space-heating gas is its heat-loss coefficient times its degree-days over boiler
efficiency, and the heat-loss coefficient scales with envelope area.

**Ofgem's TDCV** bands (as the world holds them: `population_draw.TDCV_BANDS_KWH["gas"]`) are a
statement about the *distribution* of consumption used for price-cap illustration. They are not a
property of any one home and carry no dwelling in them.

## 2. What the world did until this build

`simulation/live_population._gas_aq_kwh` drew a gas home's AQ uniformly inside the TDCV band of the
home's **electricity** consumption band, blind to the dwelling, and `run_phase2b` settled that times
`epc_consumption_multiplier` (EPC band and insulation, no size). The home's own fabric trace
(`build_fabric_series`) only gave the seasonal split. On the 89b48166d book: corr(heat-loss
coefficient, settled 2022 gas) = 0.23 over 90 homes; by floor-area band the book settled
21.1/19.8/28.6/16.3/29.7 kWh/day against SERL's 11.9/21.6/33.1/43.4/57.2.

## 3. What the homes' own traces say (same 90 homes, C1 weather)

7.7/18.1/34.3/45.4/58.2 kWh/day by floor-area band: within 5% of SERL from band 3 up, −16% at
band 2, −35% at band 1. By built form: flat −39%, terraced −14%, semi +8%, detached −10%.

## 4. The design choice and why

**A gas-heated home with a fabric trace settles its world gas at the trace's own weather-normal
annual level**: hot water and cooking as the trace burns them in a year, plus the trace's space
heating per degree-day times the reference year's HDD (`GAS_HDD_REFERENCE_ANNUAL`, 2,060.9). That is
the same two-term form `run_gas_term` settles, so the settled shape and level are both the
dwelling's. The level is carried as the world base (`_WORLD_BASE_AQ_KWH`) divided by the household's
EPC multiplier on the trace's first day, so a later change in that multiplier (a retrofit, a
heat-pump switch) still moves the settled gas by its ratio, as it did before.

- **Kept on the TDCV draw:** a gas home with no fabric trace (refused by `fabric_eligibility`) or
  whose split was refused. Nothing establishes a better level for them.
- **Unchanged:** electric-heated homes (they already settle on their trace), and what the
  supplier sees: the registered AQ is still made from the meter's own reads
  (`register_gas_premises_on_their_own_reads`), now from this level.
- **A moved gas leg** takes its new dwelling's trace level from the move date; its registered AQ
  is kept until its reads replace it, as Xoserve's would be.
- **Switch:** `run_phase2b.GAS_LEVEL_FROM_THE_FABRIC_TRACE`, default on (a baseline fidelity change,
  R13, decided blind to P&L); off reproduces the TDCV draw for the one-variable pair.

## 5. What is not established (GAP)

- **Small homes run low** in the trace (flats −39%, band 1 −35%). Candidate causes, untested: the
  band→bedrooms round trip gives a band-1 flat 34 m² against the band's ~40 m² midpoint; the flat's
  exposed-envelope fraction ignores heat gained from neighbours. GAP, not a correction.
- **Weather.** The comparison used one London site; a GB stock heats on more degree-days.
- **Price response.** The level is read from the trace's first year; a household's 2022 cut in
  response to price (SERL's own crisis cut) is not carried into the gas level by this build. The
  TDCV path did not carry it either.
- **The two-term normalisation** treats space heating as proportional to HDD at 15.5 °C. The trace's
  own balance point differs by home; the error is in the shape, not the year's total at reference.
- **n is small** at the large end (2 and 3 homes in floor-area bands 4 and 5).

- **The top end (added 7 Dec, item `gas-trace-top-end-prebound-k8-then-probe`).** On the 2 Dec
  pair's `on` arm, 10 of 91 gas-heated fabric homes settle above 2x SERL Fig 45's median for their
  built form, and all 10 have HLC 361-584 W/K. PROS-2024-0325g (detached, pre-1919, band 5, EPC D,
  old combi) has a trace level of 64,761 kWh/yr, which is 3.1x SERL's band-5 median. **A median cannot
  grade a tail.** The published spread is in the commons (`need_domestic_gas_high_tail.md`, DESNZ
  NEED 2024, a 50,000-dwelling record-level sample):
  - **All gas-heated homes:** median 10,000, p90 19,500 and p95 23,500 kWh. About one real home in ten sits above 2x
    the median.
  - **Detached:** p90 is 1.84x the median and p95 is 2.25x.
  - **Detached, pre-1930, over 150 m²** (PROS-2024-0325g's class): median 24,600, and 13.3% are above
    50,000 kWh, where DESNZ stops publishing a reading.

  So "10 of 91 above 2x" is not by itself outside the published spread, and 64,761 is in a class
  where about one home in seven and a half is above 50,000. What is not established is the book's
  spread *by class* against NEED's. NEED is 2024 use, after the crisis cut, and SERL Figs 44/45 publish no
  percentiles. GAP.
- **Prebound** (`gas_boilers_and_heating_controls_2026-10-25.md` §8, Sunikka-Blank & Galvin 2012):
  measured heating is about 30% below calculated on average, about 40% below for the least efficient
  homes and about 17% for efficient ones, with a sixfold spread within a band. The comparison is
  measured use against a *standard-occupancy calculation*. The world's trace is not one: it already
  carries EFUS's set point by EPC band (`setpoint_offset_for_fabric`, E -1.0 °C, F/G -1.8 °C) and a
  bill-pressure response (`comfort_constraint_for`). So the published gap cannot be laid on top
  without double-counting. **How much of the gap those terms already carry is a GAP.**
- **The level reads the one year with no bill pressure.** `run_phase2b` reads the level from the
  trace's first 365 days. That year is generated with `prior_year_bill_gbp=None`, so the world's own
  bill-pressure response never reaches the settled gas level. It acts only on homes whose heating
  costs more than £1,200 a year at 4p/kWh (about 30 MWh), which is exactly the top end.
- **Two named rivals point the other way.** A band-5 home is heated as 144 m² against the band's
  230 m² midpoint (`fabric_physics.floor_area_m2`'s bedroom clamp), and an old boiler runs at 0.80,
  the top of the non-condensing range. Correcting either raises the top end.
- **Rooms left off.** EFUS E4: 63% of mains-gas homes leave at least one room unheated by the main
  system. The world builds this for electric-heated homes only (`partial_home_heating_for`).
  Unbuilt for gas, and it lowers gas homes' heat.
- **Probed 7 Dec, one variable at a time, predictions filed first.** 76 homes, 13 above 2x the built-form
  median. Moves: reading the level from the 2nd year 0; the area round trip +58% at band 5 (wrong-way);
  occupancy hours -4%; old boiler +13% (wrong-way); gas rooms off -5%. None reaches the top end, and
  the published gap laid on top moves the centre 28% and the spread hardly at all. **Against NEED's
  spread the book is about 17% wide at p90, +1.7 sd at n 76: not shown outside it. No world change was
  made.** The control the property wants needs NEED's class-conditioned percentiles by built form and
  age, and the commons has four rows. GAP. Grades and the rest are in
  `docs/staging/SEAT_FINDING_THE_POST_FLIP_BOOK_BREACHES_FOUR_INVARIANTS_TWO_ARE_THE_RUNNER_READING_THE_EXCHANGE_AND_TWO_ARE_GAS_2026-12-07.md`.

Comparator for the build: SERL Figs 44 and 45 above, by band and built form. Never any company
outcome.

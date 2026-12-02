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

Comparator for the build: SERL Figs 44 and 45 above, by band and built form. Never any company
outcome.

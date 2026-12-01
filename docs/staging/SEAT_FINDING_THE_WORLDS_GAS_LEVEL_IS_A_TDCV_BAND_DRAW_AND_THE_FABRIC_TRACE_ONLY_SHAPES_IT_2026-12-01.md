**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** what-a-house-does-to-its-energy

# The world's gas level is a TDCV-band draw; the fabric trace only shapes it (2026-12-01)

Delivery item `gas-heat-demand-does-not-scale-with-dwelling-size`. Continues Q2 of
`docs/staging/SEAT_FINDING_ELECTRIC_HEATED_FABRIC_HOMES_STOCK_MIX_OR_HEAT_DEMAND_AGAINST_SERL_2026-12-01.md`:
the book's gas-heated fabric homes burn about the same gas whatever their size (2022 medians:
detached 22.2 kWh/day against SERL Fig 45's 35.9, flats 21.5 against 13.5). That page asked
whether floor area or built form reaches the heat-loss coefficient. **It does. The heat-loss
coefficient does not reach the gas a home is billed for.**

## What sets a gas home's annual level (read from the code, 2026-12-01)

1. `simulation/live_population._gas_aq_kwh` draws the AQ **uniformly inside Ofgem's TDCV band of the
   home's `consumption_band`**: the electricity band, drawn blind to the dwelling.
2. `simulation/run_phase2b` (gas term, `aq_kwh = _world_gas_aq(...)`) multiplies that by
   `HouseholdDemandRegister.gas_eac_multiplier_for_date`, which is `Household.epc_consumption_multiplier`:
   EPC band and insulation only. No floor area, no built form.
3. `run_gas_term(..., heating_fraction=_gas_split.heating_fraction_for(aq_kwh))` settles that AQ. The
   fabric trace (`build_fabric_series`, `gas_kwh`) contributes only the **seasonal split** (the
   heating fraction and the summer base). `heating_fraction_for`'s own docstring: "Either way the annual
   level is the AQ -- only the shape moves."

Electricity is the other way round: an electric home settles on the trace's own kWh. That is why the
earlier page found electric houses scaling with built form (flats 10.3, houses 33.8 kWh/day) while gas
homes did not. The same physics; the gas level is cut off from it.

## Measured (probes in `/var/tmp/se-gasscale/`)

**The physics scales.** `hlc.py`, era 1945–64, partial insulation, by built form × NEED area band:
heat-loss coefficient runs 59 W/K (flat, band 1, 34 m²) to 448 W/K (detached, band 5). `arm.py`
through `build_fabric_series` on archive site C1 (51.5°N), 2022 gas kWh/day:

| | band 1 | band 2 | band 3 | band 5 |
|---|---|---|---|---|
| flat | 7.4 | 18.7 | 26.2 | 26.2 |
| terraced | 17.0 | 28.7 | 46.1 | 46.1 |
| semi | 23.3 | 30.0 | 56.4 | 56.4 |
| detached | 38.5 | 38.5 | 69.4 | 76.7 |

Every cell carries the same 2.5 kWh/day non-space-heating gas (hot water and cooking). Bands 3–5 of a
flat, terraced or semi are one area because `fabric_physics.floor_area_m2` round-trips the band
through a bedroom count clamped to 1..6 (already recorded in
SEAT_FINDING_HEADCOUNT_GIVEN_DWELLING_SIZE_2026-10-09; not moved here).

**The book does not.** `book.py` on the 89b48166d post-arm book, 90 gas-heated fabric homes with a whole
2022, on `true_consumption_kwh` (the billed figure is estimated on 924 of 1,632 2022 gas bills, so
billed kWh would mix the company's estimate into the world's level; the result is the same either way):
corr(HLC, 2022 gas) = **0.23**; gas per W/K of heat loss is 0.44 kWh/day for flats, 0.19 terraced,
0.12 semi, 0.09 detached. In the trace alone the same ratio is 0.13–0.17 across all four.

## Pre-registration of the arm (written before the arm was measured)

**The arm:** settle a gas-heated fabric home's gas at the trace's own annual level instead of the
TDCV-band AQ × EPC multiplier. Kept apart from any electric-behaviour arm (the earlier page's reason:
raising detached homes moves electric detached homes the wrong way, and the two are different causes).

Measured offline first: each of the 90 book homes' own `Household` through `build_fabric_series`
(price response on, as settled), one weather site (C1) for all, so weather is held fixed and only the
dwelling varies. Predictions:

- **P1 (direction).** Median 2022 gas by built form becomes ordered flat < terraced < semi < detached.
- **P2 (spread).** The detached/flat ratio of medians exceeds SERL Fig 45's 2.65 (35.90 / 13.53): the
  fixed-cell probe gives 5 to 10, so I expect the trace to OVERSHOOT the published spread.
- **P3 (level).** The all-homes median sits within ±30% of SERL's 2022 gas-boiler median of the
  gas-heated stock read by building type (between Fig 45's terraced 24.2 and semi 27.1, so 25.6 ±30%).
- **P4 (summer base).** The trace's non-space-heating gas is under 4 kWh/day for most homes. If so, the
  summer base is a separate defect: a hot-water-and-cooking load that low cannot be right for a
  gas-boiler home, but no published per-household figure is held here yet. **GAP**, not a number.

If P1 fails, the trace is not the fix and the cause is elsewhere. If P1 holds and P2 or P3 fails, the
switch is right in kind and the trace's level needs its own grade before it settles money.

## Results (`arm_book.py`, output `/var/tmp/se-gasscale/arm_rows.json`)

2022 gas kWh/day medians. "Book" is what the world settled (TDCV-band AQ × EPC multiplier); "trace" is
the same home's own fabric trace on C1 weather.

| Built form (n) | book | trace | SERL Fig 45 | trace vs SERL |
|---|---|---|---|---|
| flat (16) | 20.7 | 8.3 | 13.53 | −39% |
| terraced (23) | 29.9 | 20.7 | 24.19 | −14% |
| semi (25) | 28.6 | 29.2 | 27.08 | +8% |
| detached (26) | 21.7 | 32.3 | 35.90 | −10% |
| all (90) | 25.1 | 20.7 | | |

| NEED area band (n) | book | trace | SERL Fig 44 | trace vs SERL |
|---|---|---|---|---|
| 1 (8) | 21.1 | 7.7 | 11.92 | −35% |
| 2 (21) | 19.8 | 18.1 | 21.62 | −16% |
| 3 (15) | 28.6 | 34.3 | 33.12 | +4% |
| 4 (2) | 16.3 | 45.4 | 43.37 | +5% |
| 5 (3) | 29.7 | 58.2 | 57.19 | +2% |

- **P1 holds.** The trace orders flat < terraced < semi < detached, and bands 1 to 5 rise monotonically.
- **P2 holds:** detached/flat ratio 3.9, against SERL's 2.65. But the reason was not the one I gave: the
  large homes do not overshoot (bands 3–5 sit within 5% of SERL). The small homes undershoot.
- **P3 holds:** 20.7 against the 17.9–33.3 band.
- **P4 FAILS.** The trace's non-space-heating gas has a median of 5.45 kWh/day; 19 of 90 homes are under 4.
  The 2.5 in the fixed-cell table was the probe's default headcount, not the book's. The summer base is
  not shown to be a defect.

**What this establishes.** The fabric physics already scales gas with dwelling size, close to SERL's
published gradient from band 2 upward. The book's compression is **entirely the settlement taking its
level from the TDCV draw**: the band-5 homes settle at 29.7 where their own physics says 58.2, and the
band-1 homes at 21.1 where it says 7.7. The question this item asked, "is floor area or built form
reaching the heat-loss coefficient?", has the answer yes. The defect sits one step later.

**What it does not establish.**
- **Weather.** C1 is London. A GB-wide stock heats on more degree-days, so the trace's national level is
  probably a little higher than this table. That would narrow the large-home gaps or overshoot them
  slightly, and would narrow the small-home gaps. It is not measured here.
- **Small homes run low,** and flats −39% is outside the ±30% band. Two candidate causes, neither tested:
  the band→bedrooms round trip gives a band-1 flat 34 m² against the band's 40 m² midpoint, and the
  flat's exposed-envelope fraction 0.42 ignores the heat a flat gains from neighbours. "I cannot yet say."
- **n is small** (2 and 3 homes in bands 4 and 5).

## What the build is, and why it is not in this commit

Settle a gas-heated fabric home's world gas at its trace's annual level (shape and level from one
series), in place of `_gas_aq_kwh` × `epc_consumption_multiplier`. The registered AQ the company sees
then follows from the home's own reads, as `register_gas_premises_on_their_own_reads` already does from
whatever level the world settles. Non-fabric gas homes keep the TDCV draw. This is a baseline fidelity
change made blind to P&L (R13). Its comparator is SERL Figs 44 and 45, not any company outcome.

It is not one edit. The drawn AQ feeds `_WORLD_BASE_AQ_KWH`, `TOTAL_GAS_AQ`, the registered AQ, the
hedge and the gas-leg admission, so it needs a K8 knowledge-page amendment first (topic
`what-a-house-does-to-its-energy`: a gas home's annual level is its dwelling's, and the SERL gradient it
is graded against), then the switch, then a one-variable book pair graded on these two tables. It is
handed off as `gas-level-from-the-fabric-trace-not-the-tdcv-draw`.

**Keep it apart from the electric arm.** That remains the earlier page's rule. Electric homes already
settle on their trace, so this switch does not touch them. It cannot move electric detached homes in
either direction.

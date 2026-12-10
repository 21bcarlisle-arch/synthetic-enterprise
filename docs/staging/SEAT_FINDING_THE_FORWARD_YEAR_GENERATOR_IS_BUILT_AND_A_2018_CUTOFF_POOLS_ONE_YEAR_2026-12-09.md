**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** `W1_6_physics_price_signal`

# The forward-year generator is built with a hard fit cutoff, and a 2018 cutoff pools one year

*Delivery seat, 9 Dec 2026, under `forward-years-generator-build` (director steer 9 Dec 17:29 GMT, "Great, do it";
K8 page `docs/market_research/generating_weather_and_price_years_and_backtesting_them_2026-12-09.md`). Default OFF:
no run path imports `sim/forward_year_generator.py`. Nothing is published.*

## What is built

`sim/forward_year_generator.py`: `fit(fit_cutoff)` reads the four weather cells, daily SAP and the monthly gas proxy,
and every row passes `_on_or_before(cutoff)` before its value is read. `generate_year(fit, year, seed)` draws 7-14
day blocks from the same calendar date +-15 days in a pool year; gas for each day is the year level times the source
day's own log deviation from its source year's mean, scaled so the year's mean is the level. So a cold still block
carries the gas response that block actually had. `derive_year_price(year, case)` prices a forward year through
`derive_price` with `forward_year_inputs(year, case)` and carbon drawn against the gas case (gas C with carbon Low).

Control (`tests/sim/test_forward_year_generator.py`): a 2018 fit over a record whose every 2019+ value is a sentinel
that raises when read passes, and the same fit with the filter removed raises. Two more mutations were run by hand
and each turned a test red: carbon drawn in the wrong direction, and gas taken from a different source day than the
weather.

## Measured at real inputs (`python3 -m sim.forward_year_generator`)

| Fit | Block pool | Joint days | Gas level pool | Daily log vol |
|---|---|---|---|---|
| to 2018-12-31 | 2018 | 365 | 2016, 2017, 2018 (proxy) | 1.90 |
| to 2025-12-31 | 2018-2024 | 2,715 | 2016-2024 | 1.95 |

A generated 2022 from the 2018 fit had gas max £127/MWh on a £21.1 level: the Beast from the East is in the pool,
replayed. Forward 2026 / 2030 / 2035 prices on three seeds (Holistic Transition): means £74-77 / £53-65 / £54-67.

## What the backtest prereg must carry (it is not yet written; nothing was measured against 2019-2025)

1. **The weather pool for a 2018 cutoff is ONE year, not three.** A block needs weather AND daily SAP on the same
   source day, and daily SAP starts 2018-01-01. Every generated 2019-2024 year replays 2018's weather in a new order, so
   annual weather statistics will have almost no spread. A coverage failure on weather would then measure pool depth,
   not the method. The K8 page predicted weather passes "once the pool reaches back decades"; that needs either a
   weather-only pool decoupled from gas before 2018 (losing the record's coupling for those years) or ERA5 / HadUK
   ingestion (GAP 1). This is a design choice for the prereg, made before it is run.
2. **The 2022 gas question is decided by the level stand-in, not by data.** For a record year the level is one of the
   fit window's complete-year proxy means (2016-2018: £11.6-21.1), because DESNZ's 2018 assumptions are not in the
   knowledge layer. No draw can reach 2022's £100.3 annual mean by construction, so the prediction "under 1%" is
   trivially true and tests nothing. The prereg should grade the level model it states (source DESNZ FFPA 2018 first),
   and say so.
3. **Price cannot be backtested yet.** The chain (`fit_chain`, `_fit_price_leg_sap`) is fitted on the full record, and
   `forward_year_levels` refuses a record year. A cutoff chain fit is not built.
4. **Units.** The gas band is real 2024, carbon real 2025, CPS nominal: the CPI reconciliation is the curriculum's own
   GAP (carbon_band gaps), unchanged here.

Not built this turn: the cell-level gather (a block sibling of `WeatherWorld.extended_by_analogue_years`, so all 1,248
cells take each day's `source_day`) and any run wiring. Both wait behind the backtest.

**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** `W1_14_weather_cells_for_household_heat_load` (follows delivery-lane direction `weather-cell-store-era5-columns-on-one-instrument`)
**Knowledge:** generating-weather-and-price-years (`docs/market_research/generating_weather_and_price_years_and_backtesting_them_2026-12-09.md`, §5 GAP 6, amended for this)

# The weather cell store changes instrument on 1 Jan 2017, in every cell (2026-12-10)

**What was measured.** See `docs/staging/records/SEAT_PREREG_THE_WEATHER_CELL_STORE_ERA5_COLUMNS_AGAINST_A_PINNED_INSTRUMENT_2026-12-10.md`.
The store's wind, cloud and precipitation are Open-Meteo `best_match`. At the cells that is ERA5 for
2016 and ECMWF IFS 9 km from 2017-01-01. Against `era5_seamless`, the 2017+ step per cell is
-2.0..+0.4 m/s wind, -2.5..+1.3 points cloud and +0.05..+0.52 mm/day precipitation. One cohort, the
29 Sep re-pull (`f0ba399a48`, at most 118 cells), also carries about 0.1 m/s of mean-zero daily noise
against `best_match`, cause unknown.

**The work.** Pin `models=era5_seamless` in `sim/weather_ingestor.get_daily_weather` and re-pull
every stored cell's ERA5 columns 2016-2025 into a side directory under the quota (`tools/build_weather_world.py`
needs a re-pull mode: today it only fills missing cells). Swap the store and the pin in ONE commit,
with the per-cell diff recorded. Never land the pin alone: it would mix instruments across cells.
Settlement legs that move: fabric wind and cloud, and PV cloud.

**Done when** every stored cell's ERA5 columns equal an `era5_seamless` pull, the ingestor sends
`models`, and the step at 2017-01-01 is gone. Check: for a sample of cells, 2016 vs 2017 store
minus pin is about 0.

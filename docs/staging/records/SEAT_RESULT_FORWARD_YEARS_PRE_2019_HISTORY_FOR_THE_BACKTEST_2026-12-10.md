**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** none (delivery-lane direction `forward-years-pre2019-history-for-the-backtest`)
**Knowledge:** `generating-weather-and-price-years` -- the K8 page whose GAPs 1 and 2 (called F-2 and F-1 in the draw) this closes or narrows

# Forward years: the pre-2019 history the backtest fit needs

*Delivery seat executor, 10 Dec 2026, drawn on `forward-years-pre2019-history-for-the-backtest`.*

**Duplicate check.** The draw flagged `forward-years-generator-build` as a possible second name.
It is not this work: that id builds the generator in `sim/` (default OFF, `fit_cutoff`, a 2019
sentinel control). This id only fetches and pins the pre-2019 record the generator's backtest fit
will read. Both go on; this one is the generator's input, not its code.

## Pre-registration (written 10 Dec 2026, before any pull)

1. **Same pipe.** Open-Meteo's archive called with the parameters `sim/weather_ingestor.get_daily_weather`
   uses reproduces the 2016 rows already in `sim/weather_data/C1.csv`-`C4.csv`. Prediction: every
   variable equal to the stored precision on at least 99% of overlapping days. If not, the long
   record is a different instrument and cannot be pooled with 2016-2025 without saying so.
2. **Variety.** Over 1980-2018 the coldest London winter (Dec-Feb mean `temperature_2m_mean`) is
   in 1981-82, 1985-86, 1986-87, 1990-91 or 2009-10/2010-11, and it is at least 2 C colder than the
   coldest of the three winters the world holds before 2019 (2016-17, 2017-18). That is the claim
   that three years test the record's variety, not the method.
3. **Gas.** A public GB daily gas price before 2018 that may be committed is not found; the monthly
   FRED/IMF Europe series is the depth the fit gets. Its 1992-2018 monthly maximum, converted at the
   world's own rule, is below 2022's annual mean of GBP 100.3/MWh by more than half.

## Results (10 Dec 2026, after the pulls)

1. **Refuted.** Open-Meteo's archive does not reproduce the September 2026 bytes in
   `sim/weather_data/C*.csv`. Over 2016-2018, only 2-53% of values are identical by variable. By
   site, mean temperature differs by -0.26 to +0.25 C (r >= 0.997) and wind by -0.32 to +0.21 m/s
   (r >= 0.979). No named model (era5, era5_land, era5_seamless, best_match) gave the stored row for
   1 Jan 2016. Today's `best_match` equals `era5_seamless`. *(Corrected 10 Dec, later: true at the cells only for
   2016. From 2017-01-01 `best_match` is ECMWF IFS. The C1-C4 bytes date from 8 June 2026, not September. See
   `SEAT_PREREG_THE_WEATHER_CELL_STORE_ERA5_COLUMNS_AGAINST_A_PINNED_INSTRUMENT_2026-12-10.md`.)* So `models=era5_seamless` is pinned, and
   the pull covers 1980-2025, so the fit and the held-out years come from one instrument
   (`sim/weather_long_record/`, sha256 in its `MANIFEST.json`). Consequence for every other reader:
   `sim/weather_ingestor.get_daily_weather` sends no `models`, so a re-pull of the world's four
   files today would silently change them.
2. **Half right.** The coldest winter is 2009-10 (one of the five named), 4-site Dec-Feb mean
   1.74 C. That is 1.99 C below 2017-18 (3.73 C), and in London 1.84 C below, so the ">= 2 C" margin
   just fails. Cold, still winter days reach 27 (1990-91), against 9 and 6 in the two winters the
   world held before 2019.
3. **Confirmed, and worse than predicted.** No committable daily GB gas price before 2018 was found
   (the National Gas portal gave empty bodies; Ofgem's monthly day-ahead data is "not intended for ...
   commercial purposes" and from an unnamed source). The FRED/IMF fallback peaks at GBP 37.8/MWh
   before 2019, under half of 2022's 100.3. It also does not carry the 2005-06 episodes at all,
   which the draw assumed it would: it is quarterly-flat and oil-indexed until 2010.

## What landed, and what did not

- `sim/weather_long_record/C1-C4.csv.gz` + `MANIFEST.json`: 1980-2025 at the four sites. This closes
  F-2 for the four sites, and they are the price chain's weather.
- `sim/gas_data/fred_long_record/PNGASEUUSDM.csv`, `EXUSUK.csv` + `MANIFEST.json`, with the basis
  warning. F-1 is narrowed, not closed.
- K8 page §4 item 2, §5 GAPs 1-2, §6 and §7 amended.
- **Not done:** cell-level pre-2016 weather (48,672+ requests; G5 bars the paid tier; CDS needs an
  account sign-up). No reader of the new files yet: that is the generator build
  (`forward-years-generator-build`), which should read `sim/weather_long_record/` for both the fit
  and the grading.

**Open question for the generator lane:** should `sim/weather_ingestor.get_daily_weather` pin
`models=era5_seamless` too? Today a re-pull of the world's own four files would change the world
without any decision. Recommended: yes, as a world fidelity change, with the stored files re-pulled
in the same commit and the 2016-2025 diff recorded.

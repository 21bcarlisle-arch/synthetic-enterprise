**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** none (delivery-lane direction `weather-cell-store-era5-columns-on-one-instrument`)
**Knowledge:** `generating-weather-and-price-years`

# The weather cell store's ERA5 columns against a pinned instrument

*Delivery seat executor, 10 Dec 2026. Written before any pull.*

**Correction to the draw, beside its claim.** The draw says "the ingestor now pins era5_seamless" and
cites `SEAT_RESULT_WEATHER_INGESTOR_PINS_ITS_REANALYSIS_MODEL_2026-12-10.md`. Neither is true at
HEAD = origin/main (569c585964): no such record exists, and `sim/weather_ingestor.get_daily_weather`
sends no `models` parameter. The pin is only in the long-record pull
(`SEAT_RESULT_FORWARD_YEARS_PRE_2019_HISTORY_FOR_THE_BACKTEST_2026-12-10.md`, which recommends it).
So a top-up today still pulls `best_match`.

**What the store is, read from git.** 1,178 cells carry wind/cloud/precipitation. Every cell's ERA5
values are byte-identical from the commit that first stored them to HEAD (checked across the seven
commits that added cells: 0 changed, 0 dropped). So each cell carries the instrument of its own pull
date, in seven cohorts: 17 Sep (169), 30 Sep (164), 3 Nov (48), 20 Nov (157), 30 Nov (539),
3 Dec (36), 9 Dec (65).

**Sample.** Two cells per cohort, drawn with `random.seed(20261210)`; 14 cells, 2016-2025, re-pulled
with the ingestor's own parameters plus `models=era5_seamless`; two of them also re-pulled with no
`models` (today's `best_match`).

## Predictions

1. **Today's `best_match` equals `era5_seamless`** value for value on both bare re-pulls (the long
   record found this at the four sites).
2. **The store is not on the pin.** Over 2016-2025, mean per-cell wind bias (store minus pin) lies in
   -0.4..+0.4 m/s, |bias| > 0.05 m/s on at least half the cells, and fewer than 60% of daily wind
   values identical on most cells (C1-C4 gave 2-53% identical, wind bias -0.32..+0.21).
3. **The instrument moved with pull date.** Cells from the 30 Nov-9 Dec cohorts are closer to the pin
   (|wind bias| smaller, identical-share higher) than cells from the 17-30 Sep cohorts. If the
   instrument did NOT move within Sep-Dec, the cohorts differ by no more than their within-cohort
   spread, and the cell-to-cell seam is store-versus-today, not cohort-versus-cohort.
4. **Cloud and precipitation** follow wind: per-cell mean cloud bias within +-5 points, precipitation
   within +-0.3 mm/day.

**Decision rule, fixed now.** If (2) holds with any cohort's mean |wind bias| > 0.1 m/s, or (3)
holds, the store mixes instruments and the remedy is: pin the ingestor and re-pull every cell's ERA5
columns in one pass. If every cell is within 0.05 m/s and >= 95% identical, the store is one
instrument already and only the pin is owed.

## Results (10 Dec 2026, after the pulls)

14 cells re-pulled on `era5_seamless`; 12 also re-pulled with no `models` (the hourly quota stopped
the last two bare pulls); 2 also on `ecmwf_ifs`. Scripts and raw responses were kept outside the
repo (`/tmp/wx_seat/`). They are not evidence anyone can re-open, so the numbers are here.

1. **Refuted, and this is the main finding.** Today's `best_match` is NOT `era5_seamless` at these
   cells. It is **ERA5 for 2016 and ECMWF IFS (9 km) from 2017-01-01**: both checked cells equal
   `ecmwf_ifs` on 100% of 2017-2025 wind days, `ecmwf_ifs` has no value before 2017-01-01, and every
   cell equals `era5_seamless` in 2016 and departs from it on 1 Jan 2017. So the store has a seam in
   **time**, at the same date in every cell, not across cells.
2. **Holds against the pin.** Store minus `era5_seamless`, 2017-2024, by cell: wind -2.0 to +0.40 m/s
   (an Orkney cell, E327N1019, is -1.8 to -2.0 m/s in every year; 13 of 14 lie in -0.40..+0.40),
   about 11% of days identical, which is the 2016 share. Cloud -2.5 to +1.3 points (all within +-5).
   Precipitation +0.05 to +0.52 mm/day, so 3 of 14 cells exceed the +-0.3 band in (4). In 2025 the
   offset changes again (wind -0.04 to -0.84 m/s on 11 of 14 cells). `era5_seamless` itself moves in
   its final year, and nothing here says which side moved.
3. **Refuted for best_match drift.** Store equals today's `best_match` on 100.0% of wind, cloud and
   precipitation values in 10 of the 12 cells with a bare pull. Those cover the 17 Sep, 3 Nov, 20 Nov,
   30 Nov, 3 Dec and 9 Dec cohorts. The default did not move between 17 Sep and today. **The
   exception is the 29 Sep re-pull** (`f0ba399a48`, built in `/var/tmp/weather_store_partial_2026-09-27`).
   Both of its sampled cells match `best_match` with mean bias 0.000 m/s but daily wind sd 0.06-0.12
   m/s, only 3-9% of days identical, and the same in every month and every year, ERA5 and IFS years
   alike. Same model, different request. The cause is not established: coordinates are the same in
   every `cells.json` since, and a timezone change would put the noise only in BST months, which the
   data does not show. How many cells it covers is bounded, not counted: at most 118 (the cells that
   re-pull built).
4. Cloud holds; precipitation partly fails (see 2).

**Correction, beside the claim it corrects.** The forward-years record and the K8 page say "the
default model moved between September and December", inferred from `sim/weather_data/C1-C4.csv`.
Those files were pulled on **8 June 2026** (`ddd6888969`, their only commit), not in September.
At the cells, the default did not move between 17 Sep and 10 Dec. That record's "today's `best_match`
equals `era5_seamless`" holds only for 2016 at the cells; the four sites were not re-tested here.

## Decision

The pre-registered rule fires: any cohort's |wind bias| against the pin exceeds 0.1 m/s. But it was
written for a seam ACROSS cells, and the seam measured is ACROSS TIME. Within any one year, every
cell is one instrument, except the 29 Sep cohort's 0.1 m/s noise. So:

- **A rebuild is warranted, on `era5_seamless`, with the ingestor pinned in the SAME commit.**
  Reasons: the 1 Jan 2017 step is an artefact of up to 2 m/s per cell and it lands in every 2016
  vs 2017 comparison. The price chain's four-site long record is already on `era5_seamless`, so
  settlement and the price chain would read one instrument. And it removes the 29 Sep cohort's
  unexplained noise. The cost: 9 years at 0.25 deg ERA5 / 0.1 deg ERA5-Land instead of 9 km IFS. That
  coarsens cell-to-cell contrast, and nobody has measured it against observation (GAP, below).
- **Do NOT pin the ingestor ahead of the rebuild.** Today a top-up adds `best_match` cells to a
  `best_match` store, which is consistent. A pin alone would create the cross-cell mix the draw
  feared.
- **Settlement legs that move:** the fabric heating path (`simulation/fabric_physics.py`: wind into
  infiltration via `params.with_wind`, cloud into solar gains), and cloud into PV through
  `simulation/weather_inputs.py`. No settlement reader of precipitation was found. Temperature is
  HadUK and does not move.
- **Size:** about 1,178 ten-year requests. Today's hourly bucket took about 27 ten-year requests
  before refusing, and November's passes fetched 37-96 cells a day. So it is roughly 2-4 weeks of
  quota-bound pulls into a side directory, swapped in one commit. It is filed as its own finding.

**GAP:** which instrument is closer to observed GB station wind at 1-10 km cell scale (MIDAS
comparison) has not been measured. The rebuild trades resolution for consistency on that unknown.

**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** `W1_6_physics_price_signal`

# A uniform draw inside an official gas band covered two of seven held-out years, and 2022 lies outside it

*Delivery seat, 10 Dec 2026, from the forward-year backtest (result:
`docs/staging/records/SEAT_RESULT_THE_FORWARD_YEAR_BACKTEST_FAILS_ON_A_WARMING_RECORD_AND_A_ONE_YEAR_GAS_POOL_2026-12-10.md`).*

## What was measured

BEIS's Fossil Fuel Price Assumptions 2018 (published 14 Dec 2018, pinned in `sim/gas_data/beis_ffpa_2018/`),
drawn uniform between its low and high cases, as the ruled forward design draws DESNZ 2025's A-C band
(`docs/design/curriculum/forward_years.json`, `sim/forward_year_generator.desnz_band_level`). Against 2019-2025
SAP annual means on the same real-2018 base (ONS GDP deflator outturn):

| | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| SAP, GBP/MWh real 2018 | 11.7 | 8.0 | 36.0 | 62.2 | 28.3 | 22.7 | 23.3 |
| BEIS 2018 low-high | 13.6-24.2 | 11.9-24.6 | 11.9-24.6 | 11.9-24.9 | 12.3-25.2 | 12.3-25.2 | 12.3-25.6 |
| | below | below | above | above | above | in | in |

So 2 of 7 were held, and the misses run both ways. Share of draws at or above 2022: 0. A log random walk from
2018 with the record's own dispersion (sd 0.268 a year, FRED 2010-2018) held 4 of 7 and put 1.4% of draws at or
above 2022 (95% upper 2.3%).

## Why it matters downstream

The forward runs draw a gas level uniformly inside a published band. On the one vintage we can check, that
band was a central range, not a coverage interval. Nothing in a uniform draw inside it can produce a 2021-22, or
a 2020. What BEIS says its range represents was not read (GAP, manifest caveat). DESNZ's 2025 band may be wider
in relative terms (A-C at 2030 is 42-120 p/therm, a factor of 2.9, against BEIS 2018's 36-78 at 2030, a factor of
2.2), so this result does not transfer number for number. It does transfer as a shape: band-uniform has no tails.

## Candidate carriers (K8 page §4 item 5, §5 GAP 3)

1. **A crisis regime**, entered with a probability. No published base rate was found (GAP 3), so the
   probability is the director's curriculum value, swept and labelled.
2. **Tails on the band:** a draw whose central mass is the band and whose tails follow the record's own
   year-to-year log dispersion (0.27-0.29 a year, measured here on pre-2019 data). This is a fidelity model, not
   a curriculum number, but it changes a ruled design.

Both change something the director ruled on 25 Oct, so they wait for his go (G9). Raised with a recommendation
in `for_the_director`. Meanwhile no forward gas figure is published (the backtest failed anyway).

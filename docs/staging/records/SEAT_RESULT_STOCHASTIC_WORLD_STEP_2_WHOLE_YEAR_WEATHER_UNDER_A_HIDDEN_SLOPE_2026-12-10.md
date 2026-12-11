**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** none (delivery-lane direction `stochastic-market-model-build`)
**Knowledge:** `generating-weather-and-price-years` -- K8 page `docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md` §D.6

# Result: stochastic world step 2, whole-year weather under a hidden slope

*Delivery seat executor, 10 Dec 2026. Build step 2 of the approved design
(`docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md`). Code: `sim/stochastic_weather_years.py`,
default OFF, so nothing in the shipped world changes. Graded against the prereg landed before any generator existed:
`SEAT_PREREG_STYLISED_FACTS_THE_STOCHASTIC_WORLD_MUST_REPRODUCE_2026-12-10.md`. Reproduce:
`python3 -m sim.stochastic_weather_years 1000`.*

## What is built

Each target year takes one source year, drawn uniformly from 1980-2025 (the pinned era5_seamless long record, 4 sites,
national mean). Every day takes the same calendar day of that source year, and temperature is shifted by slope × (target
date − source date). The slope is drawn once per run from Normal(0.30, 0.065) °C/decade, truncated to [0.15, 0.45]
(page §D.6). Wind and cloud are not shifted. The slope and the source years are world truth and nothing reads them.

## Graded (M = 1,000 paths over 1980-2025, record inside the 2.5-97.5 band)

| Fact | Record | Generated 95% band | Rank | |
|---|---|---|---|---|
| 13a temperature anomaly ACF, lag 1 (gated) | 0.801 | 0.787-0.808 | 74% | IN |
| 13b annual-mean trend, °C/decade (gated) | 0.297 | 0.147-0.466 | 49% | IN |
| HDD sd, detrended (reported) | 162 | 117-202 | 56% | IN |
| Wind anomaly ACF, lag 1 / lag 7 (reported) | 0.579 / 0.071 | 0.564-0.587 / 0.042-0.083 | 72% / 77% | IN |
| Temperature-wind correlation, DJF / JJA (reported) | +0.521 / −0.259 | 0.483-0.559 / −0.302 to −0.214 | 52% / 49% | IN |

**This grade is weak, and here is why.** The pool is the record being graded, so the gated facts pass almost by
construction. Fact 13a only checks that stitching whole years together does not break the lag-1 autocorrelation.
13b only checks that the slope prior is centred on its own fit. (The HDD sd here is 162, not the 173 in the
prereg: that figure detrended 1980-2018 to a 2018 climate, while this one detrends 1980-2025 linearly. Each
statistic is computed the same way on the record and on every path, which is the prereg's rule.)

## The test that can fail: held out 2019-2025, pool cut at 2018-12-31

On 10 Dec this same test failed for the 7-14 day block: warm misses in 5 of 7 years. Ranks of each held-out
year's annual HDD (M = 1,000; 400 for the one-variable rows), and whether it falls inside the 5-95 band:

| Slope | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | In band |
|---|---|---|---|---|---|---|---|---|
| Drawn, prior centred on the 1980-2025 fit | 65% | 42% | 79% | 23% | 34% | 28% | 34% | **7 of 7** |
| Fixed 0.241, the 1980-2018 fit (blind) | 55% | 35% | 72% | 11% | 20% | 15% | 21% | **7 of 7** |
| Fixed 0, whole years with no trend | 26% | 5% | 46% | 0% | 2% | 0% | 0% | 2 of 7 |

**Attribution.** These rows change one thing at a time. Whole years with no trend fail the same way the block did,
5 misses, all warm. Adding a slope fitted blind to 2019-2025 fixes all of them. So the block backtest's warm misses
were caused by the missing trend, not by the block length. The block length matters for the inter-annual spread
(page §D.4: 109 against 173), and that is a separate defect. The prereg's prediction ("the weather arm passes 13
and the HDD spread") holds. With the blind slope, the held-out ranks lean warm (5 of 7 below the 25th HDD
percentile), which suggests a slope near 0.24 is if anything too gentle for 2019-2025. That is consistent with the
1980-2025 fit, and n = 7 cannot say more.

## Still open

- The 1,248-cell gather (page GAP D2): the cell store changes instrument in 2017, so cell-level whole years before
  2016 need the cells pulled on era5_seamless.
- Gas coupling. The old generator coupled gas through the source day, which cannot work for source years
  1980-2017 because daily SAP starts in 2018. Gas is step 3, as its own two-factor process with a weather term on
  the anomaly this layer produces.
- Facts 1-12 and 14-15, the leak and can-it-be-taken controls at the seam, and the two remaining seam weaknesses
  (generated price history and the weather forecast reaching the company). All of these wait on steps 3-5.

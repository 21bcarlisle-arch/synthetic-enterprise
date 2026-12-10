**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** none (delivery-lane direction `forward-years-backtest-prereg-and-grade`)
**Knowledge:** `generating-weather-and-price-years` -- K8 page §4, result paragraph added beside the prediction

# The forward-year backtest fails: the weather misses warm, and the gas fails on every stated level model

*Delivery seat, 10 Dec 2026. Director steer 9 Dec, step 2. Prereg landed first, in 0f1a9a9bb:
`SEAT_PREREG_THE_FORWARD_YEAR_GENERATOR_BACKTEST_ON_2019_2025_2026-12-10.md`. Runner:
`python3 -m sim.forward_year_backtest 1000` (deterministic seeds; about 25 s). Fit to 2018-12-31, N = 1,000 per
year, held out 2019-2025.*

**Verdict: FAIL. Nothing from the generator is used or published, and step 3 (genuinely future years) is
not handed on.** Power was not graded (prereg fact (c)), so even a pass here would not have covered it.

## Rows (held of 7; "L" = observed below the 5-95 band, "H" = above)

| Row | Held | Misses | Predicted | |
|---|---|---|---|---|
| W1 HDD | 2 | 2020, 2022-2025 all L | fail, all warm | **as predicted** |
| W2 longest cold run | 6 | 2020 L | pass | as predicted |
| W3 cold still days | 7 | - | pass | as predicted |
| W4 mean wind | 5 | 2020 H, 2021 L | pass | as predicted |
| W5 low-wind share | 6 | 2021 H | pass | as predicted |
| W6 mean cloud | 4 | 2022 L, 2024 H, 2025 L | pass | **refuted** |
| W7 inter-annual sd of HDD | held | observed 101 in band 61-164 | held | as predicted |
| G1 annual mean, L1 (as built) | 1 | 2020 L, 2021-2025 H | 5-6 misses | as predicted |
| G1, L2 (random walk, sd 0.268 from FRED 2010-18) | 4 | 2019 L, 2020 L, 2022 H | pass, 2022 only | **refuted** |
| G1, L3 (BEIS FFPA 2018 band) | 2 | 2019-20 L, 2021-23 H | (no prediction) | |
| G2 volatility | 4 | 2022 H, 2024 L, 2025 L | fail | as predicted; 2021 held, not missed |
| G3 winter/summer | 1 | 2019-21 H, 2022 L, 2023 H, 2025 H | pass | **refuted** |
| G4 peak/mean | 7 | - | pass | as predicted |
| G5 annual max, L1 / L2 / L3 | 5 / 5 / 4 | L1: 2021-22 H; L2: 2019-20 L; L3: 2019-20 L, 2022 H | | |
| G6 IQR of daily log deviation | 1 | 2019-2024 all H | 2021-22 only | **refuted** |
| G7 10-90 range | 0 | all H | 2021-22 only | **refuted** |
| C1 HDD-gas coupling | 7 | - | pass | as predicted |

Pooled: 55 misses in 126 graded row-years against 12.6 expected at nominal (description only; rows share days).
Kupiec rejects (LR > 3.84) W1, W6, G1 on every model, G2, G3, G6, G7, and G5 on L3; without 2021-22, W1, G1 L1
and L3, G3, G6 and G7 still reject, so **the failure is not only the crisis.** Christoffersen LR is under 3.84 on
every row; at n = 7 a 2021-22 pair scores 0.37, so it could not have seen a bunch. Convergence: one verdict
(G5 L1, 2020) differs between N = 500 and 1,000; every pass/fail is unchanged.

Within regime (G2, G6, G7): misses fall in calm 2019-20, crisis 2021-22 and after 2023-25 alike. The daily
spread of every year but 2025 exceeds the 2018 pool's (IQR 0.27-1.09 against a band of 0.18-0.23).

## The director's question: how often is a draw at least as extreme as 2022?

2022's SAP: annual mean **GBP 71.2/MWh**, max GBP 193.9. (Correction, beside the claim: the K8 page, the build
finding and the FRED manifest compared with GBP 100.3. That is the monthly IMF/TTF proxy's 2022 mean, not SAP's.
Corrected in the page and the manifest.)

| Level model | Share with annual mean >= 2022 | Share with annual max >= 2022 |
|---|---|---|
| L1 as built | 0 of 1,000 (by construction) | 0 |
| L2 random walk, FRED 2010-18 sd | **1.4%** [95% upper 2.3%] | **17.6%** |
| L2, FRED 1993-2018 sd (0.290) | 2.2% [3.3%] | 19.0% |
| L3 BEIS 2018 band (real 2018) | 0 | 0 |
| Power annual mean | not run, fact (c) | |

My predictions: L2 mean "under 1%", **refuted** (1.4%); L2 max "under 2%", **refuted badly** (17.6%). The max is
reached because the 2018 pool's Beast-from-the-East block gives a peak about 6 times the year mean, and any level
above about GBP 32 then reaches GBP 194. That is a 2018 cold spike replayed on a higher level, not a supply
crisis. **The annual mean is the honest reading: a no-change forecast with the dispersion of 2010-2018 puts
2022 at its 98.6th percentile, and the official 2018 band, drawn as the forward design draws its 2025 band,
puts it outside entirely.**

## What it means, ranked by evidence

1. **Weather needs a trend, or it is graded on the wrong climate (strong).** A linear fit to 1980-2018 annual HDD
   falls 82 HDD per decade; projected to 2022 it gives 2,094, against the pool mean of 2,283 and a band floor
   near 2,100. Every W1 miss is on the warm side. This is the generator's named limit ("no warming trend"),
   now measured. *Post hoc, not preregistered:* the 1980-2018 record's detrended inter-annual sd of HDD is 173,
   above the generator's path band (61-164). So the block draw may also under-disperse, as the literature warns
   (draft §8(a)). The held-out seven years were too alike to show it (W7 held). **I cannot yet say** whether
   under-dispersion survives a trend correction.
2. **The gas shape fails because the pool is one year (strong).** G3, G6 and G7 fail in calm years as well as
   crisis years, and 2018's seasonal and daily spread is simply narrower than every later year's. The prereg said
   so before the run. A fit that ends in 2018 cannot fix this without daily gas before 2018 (K8 GAP 2).
3. **2021-22 is outside the official band and in the far tail of the record's own dispersion (strong, n = 1).**
   And the band also misses LOW: 2019-20 fell below BEIS's 2018 low case. **A uniform draw inside a published
   low-high band covered 2 of 7 years.** The ruled forward design draws DESNZ 2025's A-C band in exactly that way.
4. Cloud (W6) misses both ways. I have no mechanism; it could be the instrument (ERA5 cloud) or real
   brightening. Not acted on.

## What follows

- Finding (crisis regime and band coverage) filed:
  `docs/staging/SEAT_FINDING_A_UNIFORM_DRAW_IN_AN_OFFICIAL_GAS_BAND_COVERED_TWO_OF_SEVEN_YEARS_2026-12-10.md`,
  with the curriculum question raised to the director through `director_concerns --raise`.
- Not done this turn, recommended next: (a) a trend-adjusted weather pool, regraded against the same prereg
  rows as a new one-variable run; (b) a second cutoff (fit to 2021-12-31, hold out 2022-2025), which pools
  four years of daily gas and separates pool depth from method for G3, G6 and G7.

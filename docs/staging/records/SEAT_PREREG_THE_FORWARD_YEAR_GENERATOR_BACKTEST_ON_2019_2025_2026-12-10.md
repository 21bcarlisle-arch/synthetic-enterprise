**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** none (delivery-lane direction `forward-years-backtest-prereg-and-grade`)
**Knowledge:** `generating-weather-and-price-years` -- K8 page `docs/market_research/generating_weather_and_price_years_and_backtesting_them_2026-12-09.md` §4 item 6 (the pass rule) and §5

# Prereg: backtesting the forward-year generator, fitted to 31 Dec 2018, on 2019-2025

*Delivery seat, 10 Dec 2026. Director steer 9 Dec 17:29 GMT, "Great, do it", step 2 (the gate). Written and
landed BEFORE any generated year is compared with any held-out year. Nothing from the generator is published
on the site until this passes.*

## What is under test, and what is not

The generator as built (`sim/forward_year_generator.py`, 29354faa41): seasonally windowed 7-14 day block
draws of whole record days, gas on each day = year level x the SOURCE day's own log deviation. Fitted with
`fit_cutoff = 2018-12-31`. Held out: 2019, 2020, 2021, 2022, 2023, 2024, 2025 (all seven are complete in both
the weather long record and daily SAP, so **n = 7 per row**, not 6 as the K8 page first proposed).

The four facts the build finding named, decided here:

**(a) Pool depth. Two arms, not one.** A block needs weather and daily SAP on the same day, and daily SAP
starts 2018-01-01, so the generator's own fit pools ONE year.
- **Arm W (weather):** the same block mechanism (same lengths, same +-15 day calendar window) over the pinned
  long record `sim/weather_long_record/C1-C4.csv.gz` (era5_seamless), pool 1980-2018 (39 years). Held-out
  weather is read from the SAME file, so fit and truth are one instrument. Gas plays no part in arm W.
- **Arm G (gas and coupling):** the generator exactly as built, `fit(2018-12-31)`, pool 2018, weather from
  `sim/weather_data/` (the file the generator reads). Coupling is kept; depth is one year. **So a gas-shape
  miss may measure one year of pool, not the method.** I do not take the calendar-matched-2018-day option:
  it would hand 39 years of weather a single year's gas shape and test nothing the 2018 arm does not.

**(b) The gas level for a record year is a stated model, graded per model:**
- **L1, as built:** `record_resampled_level`, one of the 2016-2018 proxy annual means (max GBP 21.1).
  **A 2022-scale annual mean has share 0 by construction.** Reported because it is what the code does, not
  as a test.
- **L2, a random walk in the log annual level, fitted on pre-2019 data only.** Start: the 2018 daily-SAP
  annual mean. Zero drift. Innovation sd = sd of the annual log changes of the FRED PNGASEUUSDM annual means
  converted to GBP/MWh at each month's EXUSUK, over 2010-2018 (the years the series is a monthly spot price;
  the pinned manifest's basis warning), normal, k = year - 2018 independent steps. Sensitivity: the same
  sd from 1993-2018. This is the no-change forecast every forecaster can beat, with the uncertainty the
  record to 2018 itself shows. It is the real test of the 2022 question.
- **L3, BEIS Fossil Fuel Price Assumptions 2018, low-high band, uniform** (the ruled forward design applied
  at a 2018 vintage). **Sourced before the run (10 Dec):** BEIS, "Fossil Fuel Price Assumptions: 2018",
  published 14 Dec 2018, workbook sheet "Gas" Table 1, p/therm real 2018, pinned with sha256 in
  `sim/gas_data/beis_ffpa_2018/`. Low-high for 2019-2025: 40-71, 35-72, 35-72, 35-73, 36-74, 36-74, 36-75.
  The observed nominal SAP is put on the real-2018 base with the ONS GDP deflator outturn (YBGB; BEIS
  deflated with HMT's GDP deflator), pinned beside it. Low-high is drawn uniform. What BEIS says the range
  represents was not read (GAP), so L3 grades the band as a coverage claim, which it may never have been.

**(c) Power is not backtested.** The price chain is fitted on 2016-2025 and `forward_year_levels` refuses a
record year; a cutoff chain fit is not built. Every power row (mean, shape, negative hours, spikes, and the
power leg of the coupling and the 2022 question) is **NOT RUN, reason (c)**, and the gate's pass covers
weather and gas only. A pass here does not license a published forward power figure.

**(d)** The cell-level gather is not needed and not built.

## The ensemble

N = 1,000 draws per held-out year per arm, seeds `bt-<arm>-<i>`; draw i across the seven years is a "path"
(years drawn independently, as the generator draws them). Convergence: the 2022 shares and every band edge
are also reported at N = 500; a pass verdict that differs between 500 and 1,000 is reported as unstable.

## The rows

Band = the draws' 5th-95th percentile for that year. A year is **held** if the observed value lies inside
the band (inclusive), else **missed**, with its side. National weather = mean of the four sites.

| Row | Arm | Statistic (per calendar year) |
|---|---|---|
| W1 | W | heating degree days, base 15.5 C |
| W2 | W | longest run of days with mean temperature < 3 C |
| W3 | W | cold still days: Jan, Feb, Dec days with temperature < 3 C and wind < 3 m/s |
| W4 | W | mean wind speed |
| W5 | W | share of days with wind < 3 m/s (the low-output tail) |
| W6 | W | mean cloud cover (the solar input the chain reads; the long record has no radiation column, so solar OUTPUT is not graded) |
| W7 | W | **inter-annual variance:** for each path, the sd of its seven W1 values; observed = sd of 2019-2025 HDD. One row, one value, graded against the paths' 5-95 band. Overdispersion check (draft §8(d)5). |
| G1 | G | gas annual mean, per level model L1 / L2 / L3 |
| G2 | G | realised volatility: annualised sd of daily log changes |
| G3 | G | winter-summer: mean of Jan-Mar + Oct-Dec over mean of Apr-Sep |
| G4 | G | peak ratio: annual max over annual mean |
| G5 | G | annual max, per level model |
| G6 | G | IQR of daily log deviation from its year mean |
| G7 | G | 10-90 range of the same (G6-G7 are Janczura & Weron's quantile measures) |
| C1 | G | coupling: Jan-Mar + Nov-Dec days, HDD and gas each less a centred 31-day mean, correlated (the K8 page §8 definition) |
| P1-P4 | - | power mean, shape, negative hours, spikes: NOT RUN (c) |

**Pass rule, per row (W1-W6, G1-G7, C1):** at least 5 of 7 years held. If the generator is right, each year
is held with probability 0.9, so 5+ of 7 happens 97.4% of the time [derived: binomial]. **This rule can only
reject a badly wrong generator:** one whose true coverage is 0.6 still passes with probability 0.42. A pass
says "not shown wrong on seven years", never "right". W7 passes if its single value is held.

**Pooled coverage:** total misses over all graded row-years against Binomial(n, 0.1). The rows are not
independent (W1, W2, W3 share the same cold days), so the pooled count is a description, not a test.

**Kupiec (1995) POF**, per row: x misses of n at p = 0.10, LR = -2 ln[(0.9)^(n-x) 0.1^x] + 2 ln[(1-x/n)^(n-x)
(x/n)^x], against chi-sq(1) 3.84; reported for n = 7 and again without 2021-22 (n = 5). At n = 7 a
rejection needs about 3 misses; read it as a second statement of the pass rule, not new power.
**Christoffersen (1998) independence**, per row: LR on the 0/1 miss sequence's year-to-year transitions.
At n = 7 it is close to powerless; it is reported so that a 2021-22 bunch is visible, and a bunch in 2021-22
is itself the regime finding. Cited from the draft (`/var/tmp/se-seat-executor-forward-years-research-draft.md`
§6, §8(d)), which marks Christoffersen as not read (L); the test form is the standard Markov LR.
**Within regime (Janczura & Weron 2010):** G2, G6, G7 misses are tabled by regime -- calm 2019-20, crisis
2021-22, after 2023-25 -- rather than KS on autocorrelated daily prices, which the draft notes is not
valid as it stands.

## The director's question: how often is a draw at least as extreme as 2022?

Share of arm-G draws for 2022 with: gas annual mean >= 2022's observed SAP annual mean; gas annual max >=
2022's observed SAP max; power annual mean: NOT RUN (c). Each share with its 95% upper bound (Clopper-Pearson;
at 0 of 1,000 that is 0.37%).

## Predictions (written 10 Dec 2026, before the run)

- **W1 HDD fails, every miss on the warm side** (observed below the band): the pool has no warming trend, a
  named limit, and 2019-2025 are warm years. W2-W6 pass. **W7 held.**
- **G1:** L1 fails with 5 or 6 misses (2021-2025 all above GBP 21.1). L2 passes, missing 2022 only.
- **G2 volatility fails** (3 or more misses): 2021 and 2022 high, and a calm year low against a pool that is
  only Beast-from-the-East 2018. G3 and G4 pass. G6/G7 miss in 2021-22.
- **C1 passes.**
- **2022 shares:** annual mean, L1 exactly 0 (construction), L2 under 1%. Annual max, L1 0, L2 under 2%.
- Overall: the gate **fails on gas**, and the finding is the steer's anticipated one -- the 2021-22 shock is
  outside what history to 2018 implies -- with a second finding that weather needs a trend.

If 2022 lies outside the range: a finding proposing the crisis-regime carrier (K8 page §5, GAP 3 there, C-1 in
the steer) whose entry probability is curriculum, raised with `director_concerns --raise` and a recommendation.

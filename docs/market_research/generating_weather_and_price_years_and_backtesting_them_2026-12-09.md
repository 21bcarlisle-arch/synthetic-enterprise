# Generating weather and price years, and backtesting the generator on held-out history

**Knowledge:** generating-weather-and-price-years

Written 2026-12-09 for the director's steer of the same day
(`docs/staging/advisor/done/DIRECTOR_STEER_START_FORWARD_YEARS_GATED_BY_A_BACKTEST_ON_HELD_OUT_HISTORY_2026-12-09.md`):
start forward years, with a generator fitted only on data up to 31 Dec 2018 and trusted only if a
backtest on 2019-2025 passes. This is step 0 of that steer (K8): published practice, what the world
already has, what is unknown (GAP), and the design choices, written before any build.

Tags: **[read]** the primary source was fetched and its text read on 9 Dec 2026; **[snippet]** seen only in a
search summary of the source, not read, so not a claim; **[measured]** computed here from the files
the world reads (script in §8); **[derived]** arithmetic on figures above.

Neighbouring pages own the mechanisms this page does not repeat: `how-gb-gas-and-power-prices-move`
(how much prices move at each scale, and its gaps 1-9), `gas-wholesale`, `electricity-wholesale`
and `merit-order-residual-demand` (how weather becomes a price), `weather-cells` (the world's
weather). It supersedes `docs/market_research/synthetic_future_generation_w1_2.md` on method and
validation; that note's FES-cadence finding stands.

## 1. What the world already has (read from code, not run)

- **Weather:** `sim/weather_engine.py` is a two-pass synthetic engine: deseasonalised national
  temperature, wind and cloud as an AR(1) with a two-regime innovation covariance, then correlated
  regional deviations. It was fitted on 2016-2025. Nothing in the price generators reads it
  (`docs/design/SYNTHETIC_FUTURES_GENERATION_FRAME.md` §3.3).
- **Prices:** `sim/scenario/bimodal_generator.py` (two-regime Markov electricity price with
  negative-price, Dunkelflaute and crisis overlays) and `sim/scenario/gas_scenario_generator.py`
  (log-normal gas, conditioned on the electricity regime). Both draw price directly, so a cold still
  spell does not cause the price; a scheduled Markov state does.
- **The chain:** `sim/weather_price_chain.py` derives price from one weather draw (degree-day
  demand, fleet wind and solar, residual demand, the SAP-form price leg), and
  `forward_year_inputs` / `forward_year_levels` supply a forward year's net flow, demand term and
  wind fleet from one FES case. This is the link the steer names; it makes electricity a
  consequence of weather and gas, never an independent draw.
- **Validation:** `sim/scenario/fidelity_check.py` compares a generated return series with a
  moving-block bootstrap of the real one on six moments (mean, volatility, lag-1 autocorrelation,
  tail ratio, tail skew, volatility clustering). It checks moments of a pooled series. It does not
  ask whether each held-out year falls inside the generator's spread, which is the question the
  steer asks.

So the parts exist, but nothing ties them together as one weather-then-gas-then-power year,
and no generator has been fitted on a window that leaves later history out.

## 2. What the world's record holds before 2019 [measured]

| Series the world reads | First day | Years before 2019 |
|---|---|---|
| Weather, four cells `sim/weather_data/C*.csv` and the 1,248-cell store `sim/weather_world/daily.csv.gz` | 2016-01-01 | 3 |
| Gas, monthly IMF EU price proxy `sim/gas_data/nbp_sap.csv` | 2015-10-01 | 3.25 (39 monthly values) |
| Gas, daily SAP `sim/gas_data/sap_daily.csv` | 2018-01-01 | 1 |
| Electricity, Elexon system price | 2015-11-07 | about 3.1 |

Year by year (national temperature = mean of the four cells; heating degree days base 15.5 °C;
"cold still" = a Dec-Feb day under 3 °C with mean wind under 3 m/s; gas in £/MWh):

| Year | HDD | Cold still days | Gas proxy mean | Gas proxy max month | SAP mean | SAP annualised vol of daily log change | SAP max day |
|---|---|---|---|---|---|---|---|
| 2016 | 2,204 | 11 | 11.6 | 13.8 | - | - | - |
| 2017 | 2,041 | 9 | 15.3 | 19.2 | - | - | - |
| 2018 | 2,124 | 7 | 21.1 | 25.4 | 20.8 | 1.90 | 127.2 (1 Mar) |
| 2019 | 2,129 | 9 | 11.9 | 19.1 | 12.0 | 1.21 | 20.7 |
| 2020 | 1,999 | 8 | 8.5 | 15.5 | 8.6 | 1.14 | 19.6 |
| 2021 | 2,147 | 11 | 42.6 | 99.6 | 39.0 | 1.13 | 145.0 |
| 2022 | 1,915 | 16 | 100.3 | 186.5 | 71.2 | 4.47 | 193.9 |
| 2023 | 1,953 | 11 | 34.3 | 53.0 | 34.4 | 0.97 | 61.6 |
| 2024 | 1,932 | 6 | 29.1 | 36.8 | 28.7 | 0.53 | 41.7 |
| 2025 (to 7 Jun) | 1,159 | 12 | 35.3 | 41.0 | 30.4 | 0.57 | 49.3 |

What this shows:

1. **The fit window the steer names holds three winters of weather and one year of daily gas.**
   Published practice fits weather on decades (§3). A generator fitted on 2016-2018 alone cannot
   estimate year-to-year weather variance. Three values give a standard deviation, but not one
   anyone should trust.
2. **2022 was a gas year, not a weather year.** Its heating degree days (1,915) were the
   lowest of the nine full years 2016-2024; its annual gas proxy mean (£100.3/MWh) was **3.9 times the
   highest single month in the fit window** (£25.4) [derived]. Whatever the backtest says about
   2022 is a statement about the gas model, not the weather model.
3. **The weather-to-gas coupling is visible on the record and changes by regime.** The
   correlation of daily heating-degree-day anomaly with daily SAP anomaly (both against their own
   centred 31-day mean, Nov-Mar days) is 0.37 in 2018, 0.17 in 2019-21, 0.42 in 2022 and 0.31 in
   2023-25 [measured]. The window has one winter of daily SAP to fit it on.
4. **The window does contain one cold-shock event.** The Beast from the East took daily SAP from
   £24.2/MWh on 26 Feb 2018 to £127.2 on 1 Mar and back to £17.4 by 5 Mar [measured]. That is a
   weather-driven gas spike lasting about four days. It is not a supply regime lasting about
   eighteen months, as 2021-22 was.

## 3. Published practice

### 3.1 Weather years: resample history, at whole-year scale

- **NESO resamples history, at whole-year scale.** Its resource-adequacy model "currently uses 34
  years of historical weather data from 1984 to 2018" (NESO, *Resource Adequacy in the 2030s:
  Modelling Approach*, March 2025, p. 4) [read]. Its Winter Outlook 2026/27 assessment "uses 17
  years of corresponding half-hourly demand and wind data from 2005 to 2022", and builds demand
  net of wind first "to preserve their weather-driven relationship" (NESO, *Winter Outlook 2026/27
  Technical Workbook and Methodology*, October 2026) [read]. Neither document mentions synthetic or
  climate-adjusted weather. NESO's 34-year set also happens to end on 31 Dec 2018, the steer's
  cutoff.
- **ENTSO-E's ERAA 2023** combines 35 climate years with 15 forced-outage patterns per target
  year, giving 525 Monte Carlo years; adequacy metrics are averages across them [snippet: ESIG slides,
  R. Pfeiffer 2024, which returned 403; ACER Decision 06/2024 Annex I.c]. The range of the 35 years
  and the PECD version were not established.
- **Stochastic daily weather generators** (Richardson's WGEN family, LARS-WG) fit day-to-day
  processes. Their known weakness is **overdispersion**: the observed variance of monthly and
  annual totals exceeds what the daily model generates, so generated years are too alike (Wilks & Wilby, *Progress in Physical Geography* 23(3), 1999,
  329-357 [snippet: the host refused the connection]; a NOAA workshop paper by Wilks names the same
  problem [snippet]).
- **Resampling generators** (k-nearest-neighbour, Rajagopalan & Lall 1999 [snippet]; moving-block
  bootstrap, block length chosen by Politis & White 2004, corrected by Patton, Politis & White 2009
  [snippet]) keep the joint structure across variables and places for free, because they replay
  whole real days. By construction they never produce a day the record does not contain: they only reorder
  observed days.

### 3.2 Gas and power prices: mean reversion, regimes and jumps

- The model families in the literature are one- and two-factor mean reversion (Schwartz 1997;
  Schwartz & Smith 2000), Markov regime switching (Hamilton 1989; for power spot, Janczura & Weron
  2010, *Energy Economics* 32, 1059-1073 [snippet]) and mean-reverting jump diffusion with
  seasonality (Cartea & Figueroa 2005, *Applied Mathematical Finance* 12(4), calibrated to England
  and Wales power [snippet]). Parameter values for NBP (mean-reversion half-life, jump frequency
  and size) were not found in any readable source; this is the existing gap 2 on
  `how-gb-gas-and-power-prices-move`, unchanged.
- **Weather as a gas-price driver:** spot gas models with heating degree days as an exogenous term
  exist (Stoll & Wiebauer, *Journal of Energy Markets* [snippet]); no GB coefficient was read.
- **The record's cold-shock print:** Elexon gives 2018's highest system price as £990/MWh, in
  settlement period 27 on 1 Mar 2018 (Elexon Insights, *System Prices in 2018*) [snippet: fetched,
  but the sentence came from a summary of the page's later section]. ICIS reported NBP within-day
  at a record 350 p/th that day (previous record 300 p/th, 17 Dec 1997) [snippet: the page returned
  no text].

### 3.3 Was 2022 foreseeable from history? Nobody publishes a probability

No published return period or probability for a 2022-scale European gas event was found, and no
published base rate for commodity supply shocks (searches: 9 Dec 2026, see GAP 3). What is
published is that it was outside history: "Natural gas price volatility in Europe rose to an
all-time high in 2022 amid the supply shock", and "in 2024, it was 50% above the average seen between
2010 and 2019" (IEA commentary, Molnar and Fernández Alvarez, *What drives natural gas price
volatility in Europe and beyond?*, 21 Jul 2025) [read]. The IEA gives no 2022 figure in the text. The TTF front month
reached a record €319/MWh on 26 Aug 2022 [snippet, Argus].

### 3.4 How generators are validated

No source read gives pass criteria for a weather or energy-price generator. What practice does
compare is the distributions of degree days, capacity factors, autocorrelation, cross-correlation
and extremes. Matching marginals is known to be insufficient for wind (a 2026 preprint [snippet]),
and reanalysis wind needs bias correction (Staffell & Pfenninger 2016 found annual capacity-factor
errors of -30% to +60% uncorrected [snippet]). The ensemble-forecasting test that asks the steer's
question directly is **coverage**: does each observed year fall inside the generated spread, as
often as the spread's nominal width says it should (the rank histogram). That is standard
ensemble-verification practice; no energy-generator paper applying it was read (GAP 4).

## 4. The design choices, and why

The director's ruling of 25 Oct (`docs/staging/advisor/done/DIRECTOR_RULING_FORWARD_YEARS_SIX_CHOICES_APPROVED_WITH_CHECKPOINT_2026-10-25.md`,
curriculum in `docs/design/curriculum/forward_years.json`) already fixed the forward years' frame:
weather by seeded block draws from the record, with the same source day in every cell; gas levels
in the DESNZ A-C band, with a daily path fitted on 2016-2025 NBP, crisis included; price through
the weather chain; and the fleet in the FES band. This page does not reopen those. What the 9 Dec
steer adds is a **second fit of the same generator, ending 31 Dec 2018**, used only for the
backtest. The forward runs keep the ruled 2016-2025 fit.

1. **Weather is resampled, not generated, and whole years are the block** (the ruled choice).
   This is what NESO does (34 historical years, demand and wind kept paired), and ERAA reportedly
   does the same with 35 climate years. It keeps every cell, every variable and the
   weather-to-demand link coherent without a fitted cross-correlation. The cost is that it cannot exceed the record. For a backtest
   question about 2019-2025 that cost is small *if the record is long*.
2. **The fit window is therefore extended for weather, not shortened.** Three years cannot be the
   pool. HadUK daily temperature already reaches back to winter 1991-92 on this machine (GAP 1), so
   temperature can be pooled from 28 winters at once. Wind cannot. The world's weather comes from Open-Meteo, whose historical archive is ERA5 reanalysis
   (its documented start year was not read here; GAP 1); ingesting 1980-2018 through the same pipe is a fidelity change on
   the world side (W6: fetched bytes become the world's record, never a runtime input the company
   reads). The backtest still uses nothing after 31 Dec 2018.
   **Done for the four sites, 10 Dec 2026 [measured]:** `sim/weather_long_record/C1-C4.csv.gz`
   hold 1980-01-01 to 2025-12-31 (16,802 days per site) from the archive with
   `models=era5_seamless` pinned, sha256 in its `MANIFEST.json`. Open-Meteo's archive reaches 1980
   (checked by request, not by documentation). **The file is one instrument for the fit years and the
   held-out years. Do not splice it onto `sim/weather_data/C*.csv`.** Those four files were pulled on
   8 June 2026 (`ddd6888969`), and the archive no longer reproduces them. *(Corrected 10 Dec: this first
   said "the default model moved between September and December". At the cell store, the default did not
   move between 17 Sep and 10 Dec. See §5 GAP 6.)* Over 2016-2018 only 2-53% of values are identical by variable, mean
   temperature differs by -0.26 to +0.25 C by site (r >= 0.997) and wind by -0.32 to +0.21 m/s
   (r >= 0.979). These four sites are what the price chain reads
   (`sim.weather_tail_demonstration.load_national_daily` is their mean), so the gas and power side of
   the backtest has its decades. Cell-level history before 2016 is still a GAP (§5, GAP 1).
3. **Gas is a model, conditioned on weather.** It is a mean-reverting log price with a weather term
   (the day's heating-degree-day anomaly), fitted to pre-2019 data. The steer wants a cold still
   winter to carry the record's gas response. On the record that response is a short spike (§2.4),
   and the weather term is what carries it.
4. **Electricity is never drawn.** It comes through `sim/weather_price_chain.py` from the
   resampled weather and the generated gas, as the steer orders.
5. **In the backtest fit, a crisis regime is not fitted** (the forward fit has 2021-22 in its
   data, as ruled). If the backtest finds 2022 outside the pre-2019 spread (the
   prediction below), the generator carries supply crises as an explicit regime, whose entry
   probability comes from a published base rate. If no base rate is published, the probability is
   the director's curriculum value, swept and labelled, never a tuned number (GAP 3).
6. **The pass rule is coverage, preregistered** (step 2 of the steer, written before the run as its
   own prereg). For each statistic and each held-out year 2019-2024 (2025 is a part year), the
   observed value is ranked among the draws. Proposed rule: a statistic passes if at least 5 of the
   6 years fall inside the draws' 5th-95th percentile band. If the generator is right, each year
   lands inside with probability 0.9, so 5 or more of 6 happens 88.6% of the time [derived:
   binomial]; a generator whose band is too narrow fails. The 2022 question is asked separately, as
   the share of draws whose annual gas mean reaches £100.3/MWh. *(Corrected 10 Dec: £100.3 is the
   monthly IMF/TTF proxy's 2022 mean; the generator's daily path is SAP-shaped, and 2022's daily SAP
   mean is £71.2/MWh (§2's own table). The prereg grades against SAP. Held-out years are 2019-2025,
   n = 7, all complete, so 5 of 7 is 97.4%.)*

**Prediction, written before any generator exists (9 Dec 2026):** a gas model fitted on any
window ending 31 Dec 2018 puts **under 1% of draws** at or above 2022's annual gas mean, so the
generator **fails the 2022 question**. The weather statistics pass coverage once the pool reaches
back decades. Gas volatility fails coverage for 2022 and possibly 2021. The finding will then be
the steer's anticipated one: the gas-shock regime lies outside what history to 2018 implies, and
needs its own regime.

**Backtest result (10 Dec 2026) [measured]: the gate fails, on weather and on gas.** Prereg
`docs/staging/records/SEAT_PREREG_THE_FORWARD_YEAR_GENERATOR_BACKTEST_ON_2019_2025_2026-12-10.md`, result
`docs/staging/records/SEAT_RESULT_THE_FORWARD_YEAR_BACKTEST_FAILS_ON_A_WARMING_RECORD_AND_A_ONE_YEAR_GAS_POOL_2026-12-10.md`,
runner `sim/forward_year_backtest.py`. Heating degree days miss five of seven years, every miss warm: a
pool with no trend centres 2019-2025 near 1980-2018's mean. On gas, the BEIS 2018 low-high band held
2 of 7 annual means (2019-20 below it, 2021-23 above); a log random walk from 2018 fitted on FRED
2010-2018 held 4 of 7 and put 1.4% of draws [95% upper 2.3%] at or above 2022's SAP mean. A one-year
gas pool cannot carry the seasonal shape or daily spread of other years (G3, G6, G7 fail in almost
every year). Cold spells, cold still days, low-wind share, peak ratio and the HDD-gas coupling pass.

## 5. GAPs

1. **Weather depth, half closed (corrected 9 Dec, same day).** This first said the world holds
   nothing before 2016. That is true of the store the run reads, but not of this machine. HadUK-Grid
   1 km **daily** temperature is cached under `~/.cache/synthetic-enterprise/haduk_grid/tas/day/`
   for October-March from 1991 and for every month from 2016 (270 monthly files) [measured]. Wind
   and sunshine are cached **monthly only** (`sfcWind/mon`, `sun/mon`, 1991-2025). So a pre-2019
   pool has **28 daily winters of temperature** (Oct 1991 to Mar 2018), and daily wind still starts
   in 2016. That is enough for degree days and their year-to-year variance, but not for cold *still*
   days or wind output. Daily wind before 2016 needs ERA5 for the same cells. (Pointed out by a peer
   session's draft, `/var/tmp/se-seat-executor-forward-years-research-draft.md`, which also cites
   ERAA 2024's use of WMO's "no less than 20 years" rule [not read here].)
   **Closed for the four sites, open for the cells (10 Dec 2026).** All variables, every month,
   1980-2025, are now pinned at the four sites (§4 item 2). Measured on that record [measured]: the
   coldest Dec-Feb is 2009-10 (4-site mean 1.74 C), then 1981-82 (2.10), 1984-85 (2.51) and 2010-11
   (2.61). The coldest winter the world held before 2019 is 2017-18 at 3.73 C, so the pool gains 2.0 C at the
   cold end. Cold, still winter days (4-site mean temperature below 3 C and wind below 3 m/s) reach 27 in
   the 1990-91 winter, 24 in 1991-92 and 23 in 2009-10, against 9 in 2016-17 and 6 in 2017-18.
   The 1,248 cells were not pulled. At one request per cell-year (a floor: Open-Meteo also weights a
   request by its length), 1980-2018 is 48,672 requests, about five days of its free daily limit of
   10,000 [not re-read here]. The paid tier is real money (G5), and the Copernicus CDS needs an account,
   which is a real-world sign-up that is not ours to make. Winter cell temperature from
   1991 is on this machine already (HadUK, above). What is missing is cell wind, cloud and
   summer temperature before 2016. That matters for household demand, not for the price chain.
2. **Daily gas before 2018.** The world has one year of daily SAP before the cutoff. NBP daily
   history before 2018 is paywalled (ICE) or not yet located as an open series. The monthly IMF
   proxy the world already uses (FRED PNGASEUUSDM, USD/MMBtu, nominal) starts in January 1992
   (FRED's table page: "Date Range 1992-01-01 to 2026-10-01") [read], so a pre-2019 gas fit could
   see 27 years, including 2005-06 and 2008, instead of 3. Its pre-2019 maximum was not read here.
   It is TTF-based and monthly
   (`how-gb-gas-and-power-prices-move` gap 9).
   **Narrowed, not closed (10 Dec 2026), and the fallback is weaker than this page assumed.** The
   full FRED series (1992-01 to 2026-10) and the monthly USD/GBP rate (FRED EXUSUK) are pinned under
   `sim/gas_data/fred_long_record/` with sha256 [read]. **Before 2010 it is not a spot price**
   [measured]: from 1992 to early 2010 it holds one value per calendar quarter in 63 quarters, and it
   rises smoothly into a late-2008 peak of 16.02 USD/MMBtu. That is the shape of an oil-indexed
   contract price. **The 2005-06 NBP episodes are not in it**: it reads 6.96 flat for Oct-Dec 2005
   and 7.66 for Jan-Mar 2006. Its pre-2019 maximum is GBP 37.8/MWh (Jan 2009, at that month's
   rate), against 2022's GBP 100.3/MWh. So a pre-2019 gas fit gets monthly *variation* from 2010 to
   2018 (9 years) and only a *level* before that. The open daily candidates do not reach before 2018:
   - The National Gas data portal returned empty bodies for SAP (PUBOB603) at every date tried,
     2018 included, so it gives no route without a login. This repeats the 2026 finding in
     `docs/data-sources/gas-nbp.md`.
   - Ofgem's wholesale market indicators offer only a monthly average of day-ahead prices. The page
     names no data source and says the data is "not intended for use or to be relied on for any
     commercial purposes". Its copyright page carves third-party material out of the OGL. So it
     cannot go into the repository [read, via a fetch agent; the chart's start date was not
     visible].
   What remains GAP: a daily, or at least genuinely monthly, GB gas spot series for 2005-2009
   that may be committed. If none exists, the backtest's gas statistics are graded on a fit that
   never saw a spike, and that has to be said beside the result.
3. **A base rate for gas supply crises.** No published probability or return period for a
   2022-scale event was found. Candidates to read: OIES and ACER retrospectives on 2021-22.
4. **Published pass criteria for energy-year generators.** None found; this page's coverage rule is
   this project's design choice, stated as one.
5. **NBP mean reversion and jump parameters.** Unchanged from `how-gb-gas-and-power-prices-move`
   gap 2; the Comillas thesis fitting Schwartz models to NBP is located and not read.
6. **The cell store's wind, cloud and precipitation are two instruments in time [measured 10 Dec].**
   Open-Meteo's default (`best_match`) at the cells is ERA5 for 2016 and ECMWF IFS 9 km from
   2017-01-01. 14 sampled cells: store equals `ecmwf_ifs` on 100% of 2017-2025 days and equals
   `era5_seamless` only in 2016. Against `era5_seamless`, the 2017+ wind step is -2.0..+0.4 m/s by
   cell. So the world's settlement weather and the price chain's long record (`era5_seamless`) are
   different instruments from 2017 on. Unknown: which is closer to observed station wind at cell scale
   (MIDAS, not compared). Choice, recommended and filed as
   `SEAT_FINDING_THE_WEATHER_CELL_STORE_CHANGES_INSTRUMENT_ON_1_JAN_2017_2026-12-10.md`: rebuild the
   store on `era5_seamless` with the ingestor pin in the same commit, trading resolution for one
   instrument. Record:
   `docs/staging/records/SEAT_PREREG_THE_WEATHER_CELL_STORE_ERA5_COLUMNS_AGAINST_A_PINNED_INSTRUMENT_2026-12-10.md`.

## 6. What this changes downstream

- The steer's fit window becomes "weather from at least 1980 to 31 Dec 2018; gas and power to 31
  Dec 2018 on whatever depth the world holds". The backtest cannot see 2019 onward either way.
- **Amended 10 Dec 2026, with the depths now pinned.** Weather: 1980-2018 at the four sites
  (39 winters, one instrument, `sim/weather_long_record/`). Grade the held-out years 2019-2025
  against the same file, not against `sim/weather_data/`. Gas: daily SAP for 2018 only, genuinely
  monthly FRED 2010-2018, and a quarterly oil-indexed level for 1992-2009. The steer's "2005-06 gas
  episodes" are therefore NOT in the fit. The prediction in §4 (under 1% of draws reach 2022's
  mean) is made more likely by this, not less: the fit's own maximum month is 38% of the 2022 mean.
  A fail on the 2022 question will be partly a statement about the data, so the backtest result
  must carry that.
- The 2022 question is a question about the gas model.
- Nothing from the generator is published until the coverage prereg passes (the steer, step 3).

## 7. Sources

Read on 9 Dec 2026:
- NESO, *Resource Adequacy in the 2030s: Modelling Approach*, March 2025: https://neso.energy/document/358111/download
- NESO, *Winter Outlook 2026/27 Technical Workbook and Methodology*, October 2026: https://www.neso.energy/document/388731/download
- IEA, *What drives natural gas price volatility in Europe and beyond?*, 21 Jul 2025: https://www.iea.org/commentaries/what-drives-natural-gas-price-volatility-in-europe-and-beyond
- FRED, PNGASEUUSDM: https://fred.stlouisfed.org/data/PNGASEUUSDM

Read on 10 Dec 2026:
- Open-Meteo, licence ("API data are offered under Attribution 4.0 International (CC BY 4.0)";
  reanalysis from Copernicus C3S): https://open-meteo.com/en/licence
- FRED, PNGASEUUSDM notes (IMF, "Reprinted with permission"): https://fred.stlouisfed.org/series/PNGASEUUSDM
- FRED, EXUSUK: https://fred.stlouisfed.org/series/EXUSUK
- Ofgem, wholesale market indicators and its copyright page: https://www.ofgem.gov.uk/energy-data-and-research/data-portal/wholesale-market-indicators

Seen only in search summaries, so not claims:
- ERAA 2023 methodology slides (ESIG, Pfeiffer 2024; 403): https://www.esig.energy/attachment/serve/european-resource-adequacy-assessment-eraa-2023-methodology-and-results-ralph-pfeiffer
- ACER Decision 06/2024, ERAA 2023 Annex I.c: https://www.acer.europa.eu/sites/default/files/documents/Individual%20Decisions_annex/ACER_Decision_06-2024_ERAA_2023_Annex_I.c.pdf
- Wilks & Wilby 1999 (host refused): https://perso.univ-rennes1.fr/valerie.monbet/doc/Wilks&Wilby.pdf
- Rajagopalan & Lall 1999, *Water Resources Research* 35(10), DOI 10.1029/1999WR900028
- Politis & White 2004, *Econometric Reviews* 23(1); correction Patton, Politis & White 2009, 28(4)
- Janczura & Weron 2010, *Energy Economics* 32, 1059-1073; Cartea & Figueroa 2005, *Applied Mathematical Finance* 12(4)
- Elexon, *System Prices in 2018*: https://elexon.co.uk/data/system-prices-analysis-report/elexon-insights-system-prices-2018
- ICIS, 1 Mar 2018 (no text returned): https://www.icis.com/resources/news/2018/03/01/10198518/british-nbp-within-day-gas-breaks-the-300th-barrier/
- Argus on TTF's €319/MWh, 26 Aug 2022: https://www.argusmedia.com/en/news-and-insights/market-opinion-and-analysis-blog/a-year-on-the-ttf-returns-from-the-stratosphere
- Staffell & Pfenninger 2016 (MERRA-2 wind bias); Stoll & Wiebauer, *Journal of Energy Markets* (temperature in a gas spot model)
- Comillas master's thesis fitting Schwartz models to NBP (located, not read): https://repositorio.comillas.edu/jspui/bitstream/11531/4271/1/TFM000071.pdf

## 8. The measurement script (read-only; run from the repo root)

```python
import csv, collections, statistics as st, math
T = collections.defaultdict(list); W = collections.defaultdict(list)
for c in "C1 C2 C3 C4".split():
    for r in csv.DictReader(open(f"sim/weather_data/{c}.csv")):
        T[r["date"]].append(float(r["temperature_mean_c"])); W[r["date"]].append(float(r["wind_speed_mean_ms"]))
hdd = {d: max(0, 15.5 - st.mean(v)) for d, v in T.items()}
g = collections.defaultdict(list)
for r in csv.DictReader(open("sim/gas_data/nbp_sap.csv")): g[r["settlementDate"][:4]].append(float(r["systemSellPrice"]))
sap = {r["settlementDate"]: float(r["systemAveragePrice"]) for r in csv.DictReader(open("sim/gas_data/sap_daily.csv"))}
for y in sorted({d[:4] for d in T}):
    ds = [d for d in sorted(T) if d[:4] == y]
    cold_still = sum(1 for d in ds if d[5:7] in ("01", "02", "12") and st.mean(T[d]) < 3 and st.mean(W[d]) < 3)
    sp = [sap[d] for d in sorted(sap) if d[:4] == y]
    lr = [math.log(sp[i] / sp[i - 1]) for i in range(1, len(sp))]
    print(y, round(sum(hdd[d] for d in ds)), cold_still, round(st.mean(g[y]), 1), round(max(g[y]), 1),
          round(st.mean(sp), 1) if sp else "-", round(st.pstdev(lr) * math.sqrt(365), 2) if lr else "-", round(max(sp), 1) if sp else "-")
# coupling: Nov-Mar days, each series minus its centred 31-day mean, correlated by regime
ds = sorted(d for d in sap if d in hdd)
def anom(s):
    return {k: s[k] - st.mean(s[x] for x in ds[max(0, i - 15):i + 16]) for i, k in enumerate(ds)}
ha, sa = anom(hdd), anom(sap)
for yrs in (("2018",), ("2019", "2020", "2021"), ("2022",), ("2023", "2024", "2025")):
    k = [d for d in ds if d[:4] in yrs and d[5:7] in ("11", "12", "01", "02", "03")]
    print(yrs, round(st.correlation([ha[d] for d in k], [sa[d] for d in k]), 3))
```

# A stochastic model of GB gas, power, carbon and weather, and their forward curves

**Knowledge:** generating-weather-and-price-years

Written 2026-12-10 for the director's steer of the same day
(`docs/staging/advisor/done/DIRECTOR_STEER_RESEARCH_A_REAL_STOCHASTIC_MODEL_OF_GAS_POWER_CARBON_WEATHER_AND_THEIR_FORWARD_CURVES_2026-12-10.md`).
He asked for "a coherent, integrated gas, electricity, wind and temperature model over 10 years", stochastic, with
forward curves linked to spot and hidden variability the supplier cannot predict, researched before anything is
built. This is the K8 page. The design proposal built on it is
`docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md`. The stylised-facts prereg the
build will be graded against is
`docs/staging/records/SEAT_PREREG_STYLISED_FACTS_THE_STOCHASTIC_WORLD_MUST_REPRODUCE_2026-12-10.md`.
**Nothing is built until he approves the design (G9).**

Five sections were researched in parallel (A spot dynamics, B forward curve, C dependence, D weather, E data,
hidden variability and validation). Each starts from the existing pages and says what they already establish.
Tags: **[read]** primary text read on 10 Dec; **[snippet]** seen only in a search summary, so not a claim;
**[measured]** computed here from the files the world reads (scripts in each section); **[derived]**
arithmetic on figures above. **The 2021-23 crisis (Jul 2021 to Jun 2023) is excluded from every fit, by his
ruling, and labelled wherever a fitted figure appears.** The crisis regime is OFF for the next period. Its entry
rate when switched on is 1 in 20 years (his value).

## 0. What the five sections say together

**The answer to "is that what's being built?"** No. The 9 Dec generator draws gas as a uniform level times a
2018 day's deviation, resamples weather in 7-14 day blocks and has no forward model. The pages we already held
(25 Oct volatility by time scale; the 9 Dec page's §3.2 on mean reversion, regimes and jumps) were not used.
The sections below agree on a different structure.

1. **Weather is the outside root.** It drives demand and renewables, and it drives gas through a weather term
   (daily anomaly correlation about -0.23 to -0.33 in winter [measured, C]). Whole weather YEARS are resampled from
   1980-2025, every cell on the same source day, and shifted by a warming trend whose slope is drawn once per run
   and hidden: Normal(0.30, 0.065) °C/decade [measured, D]. The 7-14 day block loses about a third of the
   year-to-year spread in heating degree days (sd 109 against the record's 173) [measured, D]. **That, not only the
   missing trend, is why the 10 Dec backtest failed on weather.**
2. **Gas is a stochastic process, not a band draw.** Two factors (Schwartz-Smith), a Fourier seasonal mean
   (Lucia-Schwartz) and a hidden calm/turbulent volatility state on the short factor. Short shocks halve in 3.8 days
   (CI 3.0-4.8); turbulent volatility is about 4.3x calm, in spells of about 7 days among 39-day calm spells
   [measured, A]. This is the right form of his "fits and starts" intuition: volatility differs by time scale
   (a wavelet breakdown shows it) and switches between states. GARCH overstates persistence on our gas (α+β 0.99
   against week-long spells), so a Markov volatility state is preferred [measured, A].
3. **Power is never drawn as its own price.** It stays derived through the world's merit order (`derive_price`)
   from gas, carbon and weather. Pass-through from the clean-gas floor is slope 1.06 (2018 to mid-2021)
   [measured, C]. On top sits one stochastic residual: a fast factor (half-life about 1-2 days) and a
   three-regime spike layer (Janczura-Weron) whose odds depend on residual demand and the wind fleet [A, C].
   Negative prices are a fleet trend (under 1% of half-hours 2016-19, about 6% in 2023-25), so they must come
   from the wind fleet, not a fixed rate [measured, A, E].
4. **Carbon is a slow separate factor**, entering power only through the floor. Its shock correlation with gas
   is a stated belief, 0 to 0.3, because we hold no daily carbon series to measure it (GAP C-g2).
5. **Forward curves come from the same hidden factors as spot.** Each product (day-ahead to seasons and years,
   baseload and peak) is priced in closed form from the hidden state at the trade date plus a risk premium. No
   forward reads the world's realised future [B, E]. Measured targets: power's 12-month forward barely responds to
   weekly spot (slope 0.01-0.04), gas's responds about 40%; the forward misses realised delivery with a log sd of
   about 0.24 in calm years [measured, B, E]. The gas winter-summer spread needs its own slow factor so it can invert,
   as it did in Feb 2025 [B].
6. **Hidden variability is a test, not a hope.** The world keeps the long-run level, the regime state, the trend
   slope, the premium and every shock. The control: re-draw every shock after day t, and nothing the supplier
   sees at t may change, while the path itself must change. A world whose 12-month forward error comes out
   narrower than the record's fails as surely as one too wild [E].

**Where the sections disagree, and what decides it.**
- **Gas short-factor half-life: 3.8 days [A] against 2.7 days [E].** Different statistics. A fits a two-factor model
  with a Fourier mean. E subtracts each calendar month's mean, which absorbs part of the slow factor and shortens
  the fast one. Both are right for their use. A's is the parameter. E's is a stylised fact, computed the same way
  on generated paths, so the comparison is like with like.
- **Gas long-factor volatility: 0.54-0.63 a year on spot [A] against 0.20-0.45 a year on the 12-month forward [B].**
  In a two-factor model the far forward's volatility tends to the long factor's, so these should be near each other,
  and they are not. I cannot yet say which is wrong. Three explanations the evidence allows: (a) A's long factor is
  absorbing a medium factor (weeks to months), which B proposes as a third factor; (b) the two are measured on
  different years (A's spot includes 2018-21, when gas's daily volatility was about twice the post-2023 level
  [measured, E]); (c) the 12-month strip averages over a year of delivery, which damps it. The design fits spot
  and the 12-month forward jointly, with three factors, and the prereg grades the forward's volatility, so the
  build cannot pass by fitting one and ignoring the other.
- **Weather-gas coupling by resampling against a weather term.** The 9 Dec design carried gas through the source
  day's own deviation. That needs daily gas on every source day, and daily SAP starts in 2018, while the weather
  pool runs from 1980. So the coupling has to be a fitted weather term in the gas process, not paired resampling.

**The GAPs that matter most for the design, in build order.**
1. The residual of `derive_price` against the record has not been measured. The power residual's parameters
   must be fitted on it, not on raw price [A GAP 5, C]. This is measurement, not build, and can go ahead now.
   *Measured 10 Dec [A.8]: sd 0.28 PRE / 0.48 POST on SSP and 0.21 on MID; half-life 0.6-1.2 d; a down regime of
   3% rising to 15% POST, driven by renewables. It is closed, except that POST has no MID.*
2. Whether gas's long level reverts at all: the monthly CI runs from 5 months to never [A GAP 1]. A 10-year draw
   needs an anchor. The proposal asks him to choose it (the DESNZ band as the anchor, with the reversion speed swept
   and labelled), because it changes his 25 Oct ruling.
3. We hold no GB day-ahead power after 2020 and no NBP day-ahead at all. Every daily power figure here is on the
   imbalance price, which is noisier [A, C, E]. Elexon MID 2021+ is public and not yet cached.
4. No daily carbon before 2021, no forward curve by tenor, nothing before 2021 on forwards. So there is no
   GB curve PCA and only a two-point Samuelson reading [B, E].
5. Two licence questions [E]: Ofgem's terms for its NBP day-ahead series (an earlier page kept it out of the
   repo, yet the weekly forward from the same page is committed), and Elexon's wording on commercial use.

**The seam, audited [E].** None of the live callers leaks the future, but four weaknesses were found:
`delivery_date` in the forward function acts as the information cutoff, so a caller passing a real future
delivery start would leak; `monthly_wholesale_prices` takes no as-of date; the company's price history is pinned
to the real record ending 2025-06-07, so in a generated year it would see no world prices; and no weather forecast
reaches the company. Each is filed with the design, not fixed here.

**Several citations were read only as abstracts** and are tagged [snippet]. Carmona-Coulon and Börger et al. are
open access and should be read in full before the build starts [C GAP 6]. *Both read in full, 10 Dec: C.8. Neither
changes the design. Börger et al. carry no gas in their joint set, so the gas-carbon belief stands unmeasured.*

## A. Spot price dynamics and the shapes of volatility

*Fork A, written 2026-12-10 for the director's steer of the same day. Tags: **[read]** primary text
fetched and read today; **[snippet]** seen in a search summary only, so a pointer and not a claim;
**[cite]** a standard reference given from its bibliographic record, text not read today;
**[measured]** computed here on the files the world reads (script in A.7); **[derived]** arithmetic
on figures above.*

**The crisis is left out of every fit.** Every fitted number below excludes **1 Jul 2021 to 30 Jun
2023**, as the director ruled. Each fit runs within one segment and never across the gap. Gas has
two segments: Jan 2018 to Jun 2021 (1,277 days) and Jul 2023 to Dec 2025 (915 days). Power (the
system sell price) also has two: Nov 2015 to Jun 2021 (2,059 days) and Jul 2023 to Jun 2025 (707
days).

### A.1 What the existing pages already establish, and what they leave open

| Page | Establishes | Leaves open |
|---|---|---|
| `how_gb_gas_and_power_prices_move_2026-10-25.md` | NBP front-month monthly realised vol was 8-15% (OIES, 1997-2011). The winter/summer vol ratio is about 1.3. `nbp_sap.csv` moves on only 116 of 3,538 days: it is a monthly IMF/TTF proxy, so its volatility is zero inside each month. SSP statistics by year, including spikes above £500 that match Elexon's count. The seasonal timing of spikes. | Gap 2: mean-reversion half-lives, jumps and kurtosis for NBP and GB power. Gap 1: NBP realised vol by scale. No model family was assessed. **This section closes gap 2 on our own data and part of gap 1.** |
| `how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md` | The drivers of the gas price (UKCS, Norway, LNG, storage, IUK/BBL, weather). SAP is a within-day price. The winter volatility premium is **not stable in SAP**: winter/rest ratios run from 0.55 to 3.5 by year. A cold-day premium switches between regimes (calm about 0.5%/°C, tight about 3%/°C). | No stochastic model. The response to a weather or supply shock is not published (GAP). |
| `how_the_gb_electricity_price_forms_2026-11-24.md` | There are four GB power prices. The world settles at SSP, which is the imbalance price. MID is the nearest traded half-hourly price. Gas sets the price through the merit order (`derive_price`). MID's negative hours are not the day-ahead auction's. | No model of the residual noise around the merit order: how fast it reverts, its spikes, its clustering. |
| `generating_weather_and_price_years_and_backtesting_them_2026-12-09.md` §3.2 | Names the model families: Schwartz 1997, Schwartz-Smith 2000, Hamilton 1989 MRS, Janczura-Weron 2010, Cartea-Figueroa 2005. Its §2 measures SAP annualised vol by year: 2018 1.90, 2019 1.21, 2024 0.53. The Beast from the East (SAP £24 → £127 → £17 in a week) is a spike that lasts about 4 days. | Every parameter value. "No NBP half-life or jump size found in a readable source." The build used none of these families (the steer's finding). |
| `energy_stress_scenarios_june2026.md` | Says the price distribution is regime-switching and not Gaussian (qualitative). Ofgem does not publish its stress paths. | It has no fitted parameter. |

**What the world does now** (read from code):

- **`sim/forward_year_generator.py`** draws the gas level **uniformly** inside the DESNZ A-C band for
  each year. The daily path is the source day's log SAP minus its year's mean, replayed in 7-14 day
  blocks and rescaled to the drawn mean. It has no mean reversion, no persistent long factor and no
  regime. Shapes inside the year are borrowed from history. Between years the level is independent
  noise.
- **`sim/scenario/bimodal_generator.py`** draws power directly. It uses a two-state Markov chain with
  hand-set modes (£120±20, £50±18) and overlays for negatives, Dunkelflaute and crises. Its
  parameters come from a research note, not from a fit.
- **`sim/scenario/gas_scenario_generator.py`** draws gas as log-normal, conditioned on the power
  regime. It has no autocorrelation of its own.

None of the three carries mean reversion, a two-speed structure or volatility clustering fitted to
the record. The measurements below show that all three are present and large.

### A.2 The model families

| Family (primary source) | Captures | Misses | Fitted by | Data needed | GB gas | GB power |
|---|---|---|---|---|---|---|
| **One-factor OU in log price.** Schwartz 1997, *J. Finance* 52(3), 923-973 [cite] | Mean reversion toward a level. Gives closed-form forwards. | Price behaves on two time scales: one half-life cannot fit both the days-long reversion and the slow drift of the level (A.3). No spikes, no clustering. | AR(1) on log price (OLS), or Kalman on futures | Daily spot, or a futures panel | **Poor alone.** One AR(1) gives a 65 d half-life, but the ACF decays faster at short lags and slower at long lags than that implies. | **Poor alone.** The half-life is 1 d, but the ACF is still 0.23 at 90 d. |
| **Two-factor short/long.** Schwartz & Smith 2000, *Management Science* 46(7), 893-911 [snippet: bibliographic and abstract only] | A mean-reverting short factor (χ, an OU) plus a long equilibrium factor (ξ, a random walk with drift). The forward curve falls out: near maturities carry χ and far ones carry only ξ. This is the Samuelson effect, which links to Fork B. | Spikes, regime changes in volatility, and seasonality (must be added). | Kalman filter MLE on spot, or better on a futures panel | Daily spot at minimum; a futures panel identifies ξ properly | **Good.** It fits the record (A.3): χ half-life 3-4 d, ξ about 54-63% a year. | **Good for the slow part.** The slow factor of power should be gas and carbon through the chain, not a free ξ (Fork C). |
| **Seasonal mean with Fourier terms.** Lucia & Schwartz 2002, *Rev. Derivatives Research* 5, 5-50 [snippet] | A deterministic seasonal mean: annual sine and cosine plus day-type dummies, on top of one- or two-factor dynamics (Nord Pool). | It is deterministic: it cannot invert a seasonal spread (Feb 2025) or make seasonal volatility. | OLS on the regressors, jointly with the factors | Daily spot over several whole years | **Use it.** The first harmonic has log amplitude 0.15-0.19, so winter/summer ≈ 1.35-1.47. Weekends are negligible (−0.6 to −1.3%). | **Use it.** Amplitude 0.11-0.13. Saturday −8.8% and Sunday −15% (SSP log). |
| **Jump diffusion.** Merton 1976, *J. Financial Economics* 3, 125-144 [cite]. **Mean-reverting jump diffusion, UK power:** Cartea & Figueroa 2005, *Applied Mathematical Finance* 12(4), 313-335 [read, Birkbeck WP 0507] | Spikes as compound-Poisson jumps that then decay at the mean-reversion speed. Cartea-Figueroa fit England & Wales daily averages of half-hour spot, **2 Apr 2001 to 3 Mar 2004**. They find **α = 0.2853 a day (95% 0.2431-0.3274)**, "mean reverts ... in 3.5 days" (half-life ln2/α ≈ 2.4 d [derived]). Jumps: **8.58 a year**, σ_J = 0.67. Jumps are found by a recursive 3-sd filter. Volatility comes from a 30-day rolling historical vol. | In one-factor MRJD a spike decays at the base speed. Real spikes decay faster: the paper's own fix is a separate spike speed or an MRS model. No clustering. | Recursive 3-sd filter, then OLS for α; forwards for the market price of risk | Daily spot, plus forwards for the risk premium | **Possible.** We find about 16 filtered jumps a year, but they come in up/down pairs: spike and revert. MRS describes that better. | **The UK precedent.** We use the same filter on SSP: 16.4 jumps a year with a 1.1 d half-life. On MID, 2016-20: 16.1 a year, 1.8 d. |
| **Markov regime switching.** Hamilton 1989, *Econometrica* 57, 357-384 [cite]; Janczura & Weron 2010, *Energy Economics* 32(5), 1059-1073 [read, MPRA 20546] | Latent regimes (base, spike, and in 3-regime form a drop) with their own dynamics. The paper's conclusion [read]: "the most universal and robust structure is that of an independent spike 3-regime model with heteroscedastic diffusion-type base regime dynamics and shifted spike regime distributions". Fitted on EEX, PJM and NEPOOL daily baseload, 2001-2009. | Regime probabilities are constant unless made time-varying. JW cite Mount et al. (reserve margin) for time-varying transitions. Out of sample, a regime is hard to label. | EM with the Kim (1994) smoother [read: the paper's method] | Daily spot of several years. Deseasonalising first matters: JW remove the long-term seasonal part with a **wavelet S8 approximation (≈256-day smoothing)** [read]. | **For the volatility state.** A two-state variance MS fits (A.3): calm and turbulent, sd ratio ×4.3. | **Best fit for spikes and negatives.** Use 3 regimes (base, up-spike, down-spike/negative), with transition probabilities driven by residual demand and wind from the weather chain. |
| **GARCH(1,1) / EGARCH.** Engle 1982, *Econometrica* 50, 987-1007; Bollerslev 1986, *J. Econometrics* 31, 307-327; Nelson 1991, *Econometrica* 59, 347-370 [cite]. Knittel & Roberts 2005, *Energy Economics* 27, 791-817, on an electricity "inverse leverage" effect [snippet: not confirmed] | Volatility clustering: big moves follow big moves. EGARCH adds asymmetry. | Persistence comes out inflated when volatility shifts level between regimes [cite: Lamoureux & Lastrapes 1990, *J. Bus. Econ. Stat.* 8, 225-234]. A deterministic recursion does not produce latent hidden variability as cleanly as a stochastic state. | Quasi-MLE (Student-t) on mean-model residuals | Daily returns of several years | **Clustering is real but mixed.** GARCH-t gives α+β = 0.992 (an 86 d shock half-life), while the MS variance model gives turbulent spells of about 7 d. The gap is the regime-shift inflation above. | **Short clustering.** α+β = 0.56 (half-life about 1 d). |
| **Stochastic volatility.** Taylor 1986; Harvey, Ruiz & Shephard 1994, *Rev. Econ. Studies* 61, 247-264 [cite] | Volatility is its own latent process: hidden from the supplier by construction, which is what the director asked for. | Harder to fit (particle filter or QML). Adds little over 2-state MS variance on six years of data. | QML Kalman on log squared residuals, or MCMC | As GARCH | The MS-variance form is a discrete SV. | As for gas |
| **Wavelets / multi-resolution.** Percival & Walden 2000, *Wavelet Methods for Time Series Analysis*, CUP [cite]; used in energy deseasonalising (Weron 2006; Trück et al. 2007, via JW [read]) | This is the correct form of the director's Fourier intuition. It splits variance **by time scale and by time**, so it shows that volatility differs at 2 d, 30 d and 256 d, and that each scale's level wanders. Fourier assumes one stationary spectrum; wavelets do not. | A diagnostic and a deseasonaliser, not a generator by itself. A generator must reproduce the wavelet variance profile (a stylised fact for Fork E). | Haar or LA8 MODWT; variance per level | Daily series, longer than 2× the largest scale | Diagnostic (A.3, profile 4) | Diagnostic (A.3, profile 4) |

### A.3 What our own data say [measured]

| Statistic | Gas SAP, both segments | Gas SAP, 2018-21 only | Power SSP daily mean | Power MID (APX) 2016-20 |
|---|---|---|---|---|
| Days used | 2,192 | 1,277 | 2,766 (6 non-positive daily means dropped) | 1,474 |
| SD of daily log return | 0.060 (annualised 1.15) | 0.073 (1.39) | 0.400 (7.6) | 0.199 (3.8) |
| By segment | 0.073 / 0.036 | — | 0.332 / 0.552 | 0.164 / 0.238 |
| Excess kurtosis | **136** (pre 107, post 4.8) | 107 | 23.5 (pre 7.8, post 21.4) | 10.7 |
| Fourier first harmonic, log amplitude (winter/summer) | 0.149 (1.35) | 0.194 (1.47) | 0.125 (1.28) | 0.112 (1.25) |
| Weekend effect (Sat / Sun, log) | −0.006 / −0.007 | −0.010 / −0.013 | −0.088 / −0.150 | −0.074 / −0.095 |
| **One-factor AR(1) half-life**, deseasonalised log (95% CI) | 65 d (40-171) | 72 d (39-533) | 1.1 d (1.0-1.2) | 1.8 d (1.5-2.1) |
| ACF lag 30 / 90: observed vs AR(1)-implied | 0.87 / 0.66 vs 0.73 / 0.39 | 0.88 / 0.72 vs 0.75 / 0.42 | 0.26 / 0.23 vs 0.00 / 0.00 | 0.43 / 0.33 vs 0.00 / 0.00 |
| **Two-factor (Schwartz-Smith, Kalman MLE): χ half-life** (LR 95%) | **3.8 d (3.0-4.8)** | 3.2 d (2.5-4.0) | **1.1 d (0.8-1.3)** | 0.6 d (0.5-0.6) |
| χ shock sd per day / stationary sd | 0.051 / 0.092 | 0.062 / 0.103 | 0.247 / 0.290 | 0.159 / 0.168 |
| **ξ (long, random walk) sd, annualised** | **0.54** | 0.63 | 0.45 | 0.32 |
| Observation noise sd | ≈0 | ≈0 | 0.197 | ≈0 |
| AR(1) half-life of monthly means (95% CI) | 17 months (5 to ∞) | 24 months (4.5 to ∞) | 2.6 months (1.4-9.1) | 3.0 months (1.6-10.7) |
| Variance ratio at 7 / 30 / 90 / 180 d | 0.72 / 0.40 / 0.39 / 0.43 | 0.66 / 0.37 / 0.36 / 0.43 | 0.20 / 0.05 / 0.02 / 0.01 | 0.20 / 0.06 / 0.03 / 0.02 |
| Jumps (Cartea-Figueroa 3-sd recursive filter) a year; median abs size | 16.0; 0.15 (46 up, 50 down) | 14.9; 0.16 | 16.4; 1.09 | 16.1; 0.59 |
| ACF of squared residual, lag 1 / 5 / 20 | 0.14 / 0.03 / 0.00 | 0.14 / 0.03 / 0.00 | 0.15 / 0.03 / 0.02 | 0.24 / 0.01 / 0.03 |
| ACF of absolute residual, lag 1 / 5 / 20 | 0.38 / 0.16 / 0.07 | 0.37 / 0.14 / 0.04 | 0.24 / 0.05 / 0.04 | 0.29 / 0.07 / 0.05 |
| GARCH(1,1)-t: α, β, α+β, ν | 0.195, 0.797, 0.992, 4.7 | 0.237, 0.751, 0.988, 4.7 | 0.223, 0.335, 0.558, 3.9 | 0.328, 0.187, 0.515, 4.3 |
| **Two-state MS variance:** calm sd, turbulent sd (ratio) | 0.031, 0.136 (×4.3) | 0.038, 0.174 (×4.6) | 0.226, 0.928 (×4.1) | 0.117, 0.400 (×3.4) |
| Mean spell calm / turbulent; share of days turbulent | 39 d / 7 d; 15% | 32 d / 5 d; 13% | 31 d / 3 d; 8% | 36 d / 5 d; 13% |
| Quarterly residual sd: min / median / max | 0.019 / 0.039 / 0.192 (×10) | 0.020 / 0.051 / 0.192 | 0.146 / 0.283 / 0.773 (×5.3) | 0.096 / 0.131 / 0.387 (×4.0) |
| Winter (Q1+Q4) / summer quarterly vol, median ratio | **1.06** | 0.97 | 1.12 | 0.86 |
| Asymmetry: mean abs residual next day after an up-shock vs a down-shock | 0.032 vs 0.036 | — | 0.218 vs 0.229 | — |

**Haar wavelet variance of the deseasonalised log level, by scale** (variance ×10³):

| Scale (days) | 2 | 4 | 8 | 16 | 32 | 64 | 128 | 256 |
|---|---|---|---|---|---|---|---|---|
| Gas SAP | 0.90 | 1.47 | 2.06 | 2.41 | 3.24 | 5.49 | 10.67 | 23.65 |
| Power SSP | 38.95 | 28.27 | 19.22 | 12.14 | 9.91 | 7.34 | 5.74 | 7.79 |
| Power MID | 9.52 | 8.08 | 4.90 | 2.74 | 2.27 | 2.59 | 3.11 | 5.49 |

**Half-hourly SSP, spikes and negatives.** Years 2021 to 2023 are split at the crisis boundary.

| Year | Negative half-hours | Above £500 |
|---|---|---|
| 2016 | 133 | 30 |
| 2017 | 68 | 4 |
| 2018 | 108 | 4 |
| 2019 | 139 | 0 |
| 2020 | 341 | 10 |
| 2021 H1 | 56 | 24 |
| 2023 H2 | 632 | 0 |
| 2024 | 1,073 | 6 |
| 2025 to 7 Jun | 444 | 15 |

After a non-crisis half-hour above £500 (95 cases), the median price goes **£900 → £530 → £126 →
£68 → £68** at +0, +1, +2, +4 and +8 half-hours. A system-price spike is over within about an hour.

What this says, in plain terms:

1. **Gas moves at two speeds.** Daily SAP shocks half-decay in **3-4 days**: that is the Beast from
   the East shape. Under them sits a slow level that behaves like a random walk inside our six years
   (annualised **0.54-0.63**). One AR(1) blends the two into a misleading 65 d. The variance ratio
   flattens at about 0.4 from 30 d onward, which is what a fast factor on top of a slow one looks
   like. The wavelet variance shows the same thing: it roughly doubles with each doubling of scale
   from 32 d upward (random-walk-like), and grows more slowly below 16 d.
2. **Whether gas's slow level reverts at all cannot be told from six years.** The monthly half-life
   CI runs from 5 months to infinity. The answer has to come from longer data (FRED monthly from
   2010, Fork E) or from the forward curve (Fork B). It cannot be assumed.
3. **Power is mostly fast noise around a slow level.** The half-life is about 1 day (MID about 2
   days). Wavelet variance *falls* with scale out to 128 d and then turns up at 256 d. The turn is
   the slow factor, which is gas and carbon (Fork C). An ACF still at 0.23 at 90 days is that slow
   factor, not slow reversion.
4. **The "fits and starts" are real and are a hidden state.** Volatility is not constant:
   quarterly residual sd ranges ×10 for gas and ×5 for SSP. A two-state hidden-volatility model
   fits all four series alike. Turbulent sd is about 4× calm. Turbulent spells average 3-7 days and
   come about once a month or so: calm spells average 31-39 days. That is the director's intuition,
   in the form the literature uses.
5. **GARCH overstates gas persistence.** α+β = 0.99 for gas, against MS spells of about a week.
   This is the known regime-shift inflation. GARCH is the wrong tool for a world that should hide a
   volatility state.
6. **No fixed winter volatility premium in SAP.** The median ratio is 1.06, which corroborates the
   gas page. The OIES 1.3 applies to front-month NBP, a different product. Do not impose 1.3 on
   daily SAP.
7. **No inverse leverage.** Up-shocks do not raise next-day volatility more than down-shocks in
   either fuel. EGARCH asymmetry is not needed.
8. **The tails are extreme in gas's first segment only.** Excess kurtosis is 107 before the crisis
   and 4.8 after. Most of it is 2018Q1 (Beast from the East; quarterly sd 0.192 against a 0.039
   median). One event dominates. This is a small-sample warning, not a parameter.
9. **Negatives are a trend, not a rate.** SSP negative half-hours went from 68-341 a year (2016-20)
   to 1,073 (2024). A stationary negative-price probability is wrong. It must come from the wind
   fleet through the chain.
10. **SAP volatility is not front-month volatility.** Daily SAP's 1.15 annualised is the χ factor
    plus within-day noise. A front-month contract carries almost no χ: at a 3.8 d half-life, χ
    keeps e^(−30·0.18) ≈ 0.5% of its loading at 30 days [derived]. So the model predicts front-month
    vol ≈ ξ ≈ 54-63% a year. That is above OIES's 28-52% for 1997-2011. This is the cross-check
    Fork B must run against the forward record.

### A.4 Recommendation

**Gas (daily SAP, then day-ahead and forwards through Fork B): a two-factor Schwartz-Smith log
model with a Lucia-Schwartz seasonal mean and a hidden two-state volatility regime on the short
factor.**

```
ln S_t = f(t) + χ_t + ξ_t
f(t)   = a + b1 cos(2πt/365.25) + c1 sin(2πt/365.25)        (second harmonic optional; weekend ≈ 0)
χ_t    = φ χ_{t-1} + σ_χ(s_t) ε_t,   s_t ∈ {calm, turbulent}, a hidden Markov state
ξ_t    = ξ_{t-1} + μ_ξ + σ_ξ η_t                             (long factor; reversion GAP, below)
crisis regime: OFF this period; 1 in 20 years when ruled on (director, 10 Dec)
```

| Parameter | Fitted (crisis excluded) | Range / CI | Status |
|---|---|---|---|
| φ (χ half-life) | 0.834 (3.8 d) | 3.0-4.8 d (LR 95%); 3.2 d on 2018-21 only | **[measured]** |
| σ_χ, unconditional | 0.051 a day | 0.051-0.062 | [measured], no formal CI |
| σ_χ, calm / turbulent | 0.031 / 0.136 a day (from residual MS) | ×3.4-4.6 across series | [measured]. Refit jointly with χ in the build. |
| Mean spell, calm / turbulent | 39 d / 7 d (p11 0.974, p22 0.851) | 32-39 / 5-7 d | [measured] |
| σ_ξ | 0.54 a year | 0.54-0.63 | [measured]. Point estimates only. **Bootstrap CI is a GAP.** |
| Long-factor reversion | — | monthly CI 5 months to ∞ | **GAP. An honest None.** |
| Seasonal amplitude (log) | 0.149 | 0.149-0.194 | [measured] |
| Weather term on χ (cold-still) | — | — | **Fork C/D.** The gas page's 0.5-3%/°C by regime is the starting point. |

Why this model: it reproduces the measured two speeds, the wavelet profile, the clustering and the
fat tails (through a mixture of normals). Its latent factors χ, ξ and s_t are exactly the hidden
variability the world can keep from the supplier. And it gives Fork B forwards with a Samuelson
term structure for free. Spikes are best carried by s_t plus a weather input, not by a separate
jump process: our jumps come in symmetric up/down pairs, which is spike-and-revert. If the build
wants explicit jumps, the Cartea-Figueroa filter gives about 15-16 a year with median abs size
0.15, but they overlap with the turbulent state, so do not add both.

**Power: do not draw power as its own stochastic price.** The slow part comes from gas and carbon
through the merit order (`derive_price`, Fork C). The weather chain carries the daily shape. What
stays stochastic is the **residual**: the chain's price against the record. For that residual:

- the Lucia-Schwartz weekday and seasonal terms (if the chain does not already carry them);
- a fast OU, half-life about 1-2 d;
- a Janczura-Weron independent-spike 3-regime layer (base, up-spike, down-spike/negative), with
  transition probabilities that depend on residual demand and the wind fleet. This is needed
  because negatives are a trend (point 9), and spikes are seasonal (62% in autumn, per the 25 Oct
  page);
- half-hourly up-spikes that decay within about 2 half-hours.

Raw-SSP values to start from, all [measured]:

| Quantity | Value |
|---|---|
| Half-life | 1.1 d (1.0-1.2) |
| χ sd | 0.25 a day |
| MS variance, calm / turbulent sd | 0.23 / 0.93 |
| MS spells, calm / turbulent | 31 / 3 d |
| Filtered jumps | 16.4 a year |

MID 2016-20 (a traded price, less noisy) gives a half-life of 1.8 d (1.5-2.1) and a turbulent/calm
ratio of 3.4. **These are fits to raw price, not to the chain's residual.** The build must refit on
the residual, and that refit is not done here (GAP).

### A.5 GAPs (each an honest None)

1. **Gas long-factor reversion speed and target.** Six years cannot say whether ξ reverts. Candidate
   sources: FRED/IMF monthly from 2010 (held, `sim/gas_data/fred_long_record/`) at monthly
   resolution; Ofgem WMI NBP day-ahead and month-ahead (not held, Fork E); the forward curve's slope
   (Fork B). Until then a 10-year draw needs an explicit anchor: the DESNZ band as the ξ target, with
   reversion speed swept and labelled. That is a director curriculum choice, not a fitted value.
2. **No daily gas before 2018 and no day-ahead NBP at all.** SAP is the within-day OCM price. A
   supplier buys day-ahead and forward. SAP's χ may overstate day-ahead χ, and how much is unknown.
3. **No GB day-ahead power series in the cache.** The cache holds SSP (imbalance, 2015-11 to
   2025-06) and MID only for **Sep 2016 to Dec 2020** (`elexon_mid_full.json`, despite later MID
   figures on the electricity page). The power spike and negative parameters above are for the
   imbalance price. The auction's (CfD-relevant) counts are on the electricity page, not fitted here.
4. **Bootstrap CIs for σ_ξ, σ_χ, the GARCH parameters and the MS parameters** are not computed.
   Only φ has a profile-likelihood CI. A block bootstrap (or a parametric one from the fitted model)
   is the next step and is cheap.
5. **The residual of `derive_price` against the record** has not been measured. Its OU, MS and
   spike parameters are the ones the power layer actually needs.
   *Closed 10 Dec, by A.8: ε sd 0.28 PRE / 0.48 POST (SSP) and 0.21 (MID); half-life 0.6 d (SSP) and 1.0-1.2 d (MID);
   down regime 3% PRE to 15% POST, with odds rising in renewables. What remains is narrower: no MID after 2020.*
6. **Published NBP parameters.** No primary source with NBP or TTF half-lives or jump rates was read
   today (still the 25 Oct page's gap 2 for published values). Cartea-Figueroa's E&W 2001-04 power
   values are the only UK published comparator read. Their 2.4 d half-life sits between our SSP
   (1.1 d) and MID (1.8 d) on one side and gas χ (3.8 d) on the other. Their 8.6 jumps a year
   against our 16 uses the same filter on a different, noisier series.
7. **One event dominates gas's tails** (Mar 2018). With one cold-shock winter in the daily record,
   the turbulent-state size is fitted mostly on one week. Fork D's weather model has to carry the
   cold-shock link. The fitted ratio cannot do it alone.

### A.6 Sources

- Cartea, Á. & Figueroa, M. G. (2005). Pricing in electricity markets: a mean reverting jump
  diffusion model with seasonality. *Applied Mathematical Finance* 12(4), 313-335. [read: Birkbeck
  WP 0507, https://econwpa.ub.uni-muenchen.de/econ-wp/fin/papers/0501/0501011.pdf, Table 1, §2.3, §4.3]
- Janczura, J. & Weron, R. (2010). An empirical comparison of alternate regime-switching models for
  electricity spot prices. *Energy Economics* 32(5), 1059-1073. [read: MPRA 20546,
  https://mpra.ub.uni-muenchen.de/20546/1/MPRA_paper_20546.pdf, abstract, §3.2, §4]
- Schwartz, E. S. & Smith, J. E. (2000). Short-term variations and long-term dynamics in commodity
  prices. *Management Science* 46(7), 893-911. [snippet] https://ideas.repec.org/a/inm/ormnsc/v46y2000i7p893-911.html
- Lucia, J. J. & Schwartz, E. S. (2002). Electricity prices and power derivatives: evidence from the
  Nordic Power Exchange. *Review of Derivatives Research* 5, 5-50. [snippet] https://link.springer.com/article/10.1023/A:1013846631785
- Knittel, C. R. & Roberts, M. R. (2005). An empirical examination of restructured electricity
  prices. *Energy Economics* 27(5), 791-817. [snippet; the inverse-leverage claim is not confirmed]
- Schwartz 1997 (*J. Finance* 52(3)); Merton 1976 (*JFE* 3); Hamilton 1989 (*Econometrica* 57);
  Engle 1982; Bollerslev 1986; Nelson 1991; Harvey, Ruiz & Shephard 1994; Lamoureux & Lastrapes
  1990; Percival & Walden 2000. All [cite]: bibliographic records from standard references, text
  not read today.

### A.7 The measurement script (read-only; run from the repo root, about 90 s)

`python3 fork_a_measure.py` (numpy and scipy only; statsmodels, arch and pywavelets are not
installed, so GARCH, MS and Kalman are hand-written MLE).

```python
"""Fork A measurement (read-only). Run from the repo root: python3 /tmp/forkA/fork_a_measure.py
Crisis 2021-07-01..2023-06-30 EXCLUDED from every fit; each fit runs within a segment, never across the gap."""
import csv, json, math, sys, collections, datetime as dt
import numpy as np
from scipy import optimize, stats
sys.path.insert(0, ".")
from sim.cache_store import CACHE_DIR

C0, C1 = dt.date(2021, 7, 1), dt.date(2023, 6, 30)
D = dt.date.fromisoformat

def segments(dates, vals):
    """Split a daily series into contiguous non-crisis segments (calendar gaps > 3 days also split)."""
    segs, cur = [], []
    for d, v in zip(dates, vals):
        if C0 <= d <= C1:
            if cur: segs.append(cur); cur = []
            continue
        if cur and (d - cur[-1][0]).days > 3:
            segs.append(cur); cur = []
        cur.append((d, v))
    if cur: segs.append(cur)
    return [s for s in segs if len(s) > 60]

def design(ds, seg_id, nseg, dow=True):
    t = np.array([d.toordinal() for d in ds], float)
    w = 2 * math.pi * t / 365.25
    cols = [(seg_id == k).astype(float) for k in range(nseg)]          # segment-specific level
    cols += [np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)]          # Lucia-Schwartz Fourier
    if dow:
        wd = np.array([d.weekday() for d in ds])
        cols += [(wd == k).astype(float) for k in (5, 6)]                 # Sat, Sun
    return np.column_stack(cols)

def deseason(segs, dow=True):
    ds = [d for s in segs for d, _ in s]
    y = np.log([v for s in segs for _, v in s])
    sid = np.concatenate([[k] * len(s) for k, s in enumerate(segs)])
    X = design(ds, sid, len(segs), dow)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ b
    out, i = [], 0
    for s in segs:
        out.append(res[i:i + len(s)]); i += len(s)
    amp = math.hypot(b[len(segs)], b[len(segs) + 1])
    return out, b, amp, ds, y

def ar1(xs):
    x0 = np.concatenate([x[:-1] for x in xs]); x1 = np.concatenate([x[1:] for x in xs])
    X = np.column_stack([np.ones_like(x0), x0]); b, *_ = np.linalg.lstsq(X, x1, rcond=None)
    e = x1 - X @ b; n = len(e); s2 = e @ e / (n - 2)
    se = math.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    hl = lambda p: -math.log(2) / math.log(p) if 0 < p < 1 else float("inf")
    return b[1], se, hl(b[1]), hl(b[1] - 1.96 * se), hl(min(b[1] + 1.96 * se, 0.99999)), math.sqrt(s2), e

def acf(xs, lag):
    a = np.concatenate([x[:-lag] for x in xs if len(x) > lag]); b = np.concatenate([x[lag:] for x in xs if len(x) > lag])
    return np.corrcoef(a, b)[0, 1]

def horizon_sd(logs, h):
    ch = np.concatenate([l[h:] - l[:-h] for l in logs if len(l) > h])
    return ch.std()

def haar_var(xs, j):
    """MODWT-style Haar wavelet variance of the LEVEL at scale 2^j days: half-scale mean difference / 2."""
    s = 2 ** (j - 1); out = []
    for x in xs:
        if len(x) < 2 * s + 1: continue
        c = np.cumsum(np.concatenate([[0], x]))
        m = (c[s:] - c[:-s]) / s                      # running means of length s
        out.append((m[s:] - m[:-s]) / 2)
    return np.concatenate(out).var()

def garch_t(e_list):
    def nll(p):
        om, a, b, nu = p
        if om <= 0 or a < 0 or b < 0 or a + b >= 0.9999 or nu <= 2.05: return 1e10
        tot = 0.0
        for e in e_list:
            h = np.empty_like(e); h[0] = e.var()
            for t in range(1, len(e)): h[t] = om + a * e[t - 1] ** 2 + b * h[t - 1]
            z2 = e ** 2 / (h * (nu - 2) / nu)
            tot += -np.sum(stats.t.logpdf(np.sqrt(z2), nu) - 0.5 * np.log(h * (nu - 2) / nu))
        return tot
    v = np.concatenate(e_list).var()
    best = min((optimize.minimize(nll, [v * (1 - a0 - b0), a0, b0, 5], method="Nelder-Mead",
                                  options=dict(maxiter=4000, xatol=1e-7, fatol=1e-6)) for a0, b0 in [(0.1, 0.8), (0.2, 0.6), (0.05, 0.9)]),
               key=lambda r: r.fun)
    return best.x, best.fun

def ms2(e_list):
    """Two-state Markov-switching variance (Hamilton filter): e_t ~ N(0, s_k^2), k in {calm, turbulent}."""
    def nll(p):
        s1, s2, p11, p22 = np.exp(p[0]), np.exp(p[1]), 1 / (1 + np.exp(-p[2])), 1 / (1 + np.exp(-p[3]))
        P = np.array([[p11, 1 - p11], [1 - p22, p22]]); tot = 0
        pi = np.array([(1 - p22), (1 - p11)]) / (2 - p11 - p22)
        for e in e_list:
            xi = pi.copy()
            for x in e:
                f = xi @ P * np.array([stats.norm.pdf(x, 0, s1), stats.norm.pdf(x, 0, s2)]) + 1e-300
                L = f.sum(); tot -= math.log(L); xi = f / L
        return tot
    sd = np.concatenate(e_list).std()
    r = optimize.minimize(nll, [math.log(sd * 0.6), math.log(sd * 2), 3, 1.5], method="Nelder-Mead", options=dict(maxiter=3000))
    s1, s2 = np.exp(r.x[:2]); p11, p22 = 1 / (1 + np.exp(-r.x[2:]))
    return s1, s2, p11, p22, 1 / (1 - p11), 1 / (1 - p22), (1 - p11) / (2 - p11 - p22)

def jumps(e_list, k=3.0):
    """Cartea-Figueroa style recursive filter: returns beyond k sd removed until none remain."""
    r = np.concatenate([np.diff(e) for e in e_list]); keep = np.ones(len(r), bool)
    while True:
        sd = r[keep].std(); new = keep & (np.abs(r) <= k * sd)
        if new.sum() == keep.sum(): break
        keep = new
    return (~keep).sum(), len(r), r[keep].std(), r[~keep]

def two_factor(segs, seas_fn):
    """Schwartz-Smith (2000) in discrete time on log price less its Fourier/weekday seasonal:
    y_t = chi_t + xi_t + v_t; chi_t = phi chi_{t-1} + e1 (short, mean-reverting); xi_t = xi_{t-1} + e2 (long, random walk).
    Kalman MLE; each segment restarts with a diffuse xi, so nothing is learnt across the crisis gap."""
    ys = [seas_fn(s) for s in segs]
    def nll(p, ret=False):
        phi = 1 / (1 + math.exp(-p[0])); s1, s2, sv = np.exp(p[1:4])
        F = np.diag([phi, 1.0]); Q = np.diag([s1 ** 2, s2 ** 2]); H = np.array([1.0, 1.0]); tot = 0
        for y in ys:
            x = np.array([0.0, y[0]]); P = np.diag([s1 ** 2 / (1 - phi ** 2), 1e2])
            for yt in y:
                x = F @ x; P = F @ P @ F.T + Q
                S = H @ P @ H + sv ** 2; v = yt - H @ x; K = P @ H / S
                x = x + K * v; P = P - np.outer(K, H @ P)
                tot += 0.5 * (math.log(2 * math.pi * S) + v * v / S)
        return tot
    best = None
    for p0 in ([3.0, -2.5, -4.0, -4.0], [4.5, -2.0, -4.5, -3.0], [2.0, -3.0, -3.5, -5.0]):
        r = optimize.minimize(nll, p0, method="Nelder-Mead", options=dict(maxiter=4000, xatol=1e-6, fatol=1e-6))
        if best is None or r.fun < best.fun: best = r
    p = best.x
    # profile CI for phi: likelihood-ratio 95% (chi2_1 = 3.84), others re-optimised
    def prof(t):
        f = lambda q: nll([t, *q]); return optimize.minimize(f, p[1:], method="Nelder-Mead", options=dict(maxiter=1500)).fun
    grid = np.linspace(p[0] - 2.0, p[0] + 2.5, 19)
    inside = [g for g in grid if prof(g) - best.fun <= 1.92]
    hl = lambda t: -math.log(2) / math.log(1 / (1 + math.exp(-t)))
    s1, s2, sv = np.exp(p[1:4])
    print(f"Schwartz-Smith 2-factor (Kalman MLE): short phi={1/(1+math.exp(-p[0])):.4f} half-life={hl(p[0]):.1f} d "
          f"(LR 95% ~{hl(min(inside)):.1f}-{hl(max(inside)):.1f} d, grid-resolved); short sd/day={s1:.4f} "
          f"(stationary sd {s1/math.sqrt(1-(1/(1+math.exp(-p[0])))**2):.3f}); long sd/day={s2:.4f} (annualised {s2*math.sqrt(365):.2f}); "
          f"obs noise sd={sv:.4f}")

def report(name, segs, dow=True, scale_name="log"):
    print(f"\n===== {name}: segments", [(s[0][0].isoformat(), s[-1][0].isoformat(), len(s)) for s in segs])
    logs = [np.log([v for _, v in s]) for s in segs]
    r = np.concatenate([np.diff(l) for l in logs])
    print(f"raw daily log return: n={len(r)} sd={r.std():.4f} annualised={r.std()*math.sqrt(365):.2f} "
          f"excess kurtosis={stats.kurtosis(r):.1f} skew={stats.skew(r):.2f}")
    for seg, l in zip(segs, logs):
        rr = np.diff(l); print(f"  segment {seg[0][0]}..{seg[-1][0]}: sd={rr.std():.4f} ann={rr.std()*math.sqrt(365):.2f} exkurt={stats.kurtosis(rr):.1f}")
    res, b, amp, ds, y = deseason(segs, dow)
    print(f"annual Fourier amplitude (1st harmonic) on log price: {amp:.3f}  (winter/summer ratio ~ {math.exp(2*amp):.2f})")
    if dow: print(f"weekend log effect: Sat {b[-2]:+.3f} Sun {b[-1]:+.3f}")
    phi, se, hl, lo, hi, sig, e = ar1(res)
    print(f"AR(1) on deseasonalised log: phi={phi:.4f} se={se:.4f} half-life={hl:.1f} d (95% {lo:.1f}-{hi:.1f}) resid sd={sig:.4f}")
    for lag in (1, 7, 30, 90, 180):
        print(f"  ACF lag {lag:3d}: {acf(res, lag):+.3f}   AR(1) implies {phi**lag:+.3f}")
    # monthly means AR(1): the slow factor
    mm = []
    for s, x in zip(segs, res):
        g = collections.OrderedDict()
        for (d, _), v in zip(s, x): g.setdefault((d.year, d.month), []).append(v)
        mm.append(np.array([np.mean(v) for v in g.values()]))
    pm, sem, hlm, lom, him, _, _ = ar1(mm)
    print(f"AR(1) on monthly means of deseasonalised log: phi={pm:.3f} se={sem:.3f} half-life={hlm:.1f} months (95% {lom:.1f}-{him:.1f})")
    sd1 = horizon_sd(logs, 1)
    print("horizon h: sd of h-day log change | sd1*sqrt(h) | variance ratio")
    for h in (1, 7, 30, 90, 180):
        sh = horizon_sd(logs, h); print(f"  {h:4d}d  {sh:.3f}  {sd1*math.sqrt(h):.3f}  VR={sh**2/(h*sd1**2):.2f}")
    print("Haar wavelet variance of deseasonalised log level by scale (days): var, var/scale")
    for j in range(1, 9):
        v = haar_var(res, j); print(f"  scale {2**j:4d}d  var={v:.5f}  sd={math.sqrt(v):.4f}")
    # clustering
    e_list, i = [], 0
    for x in res:
        n = len(x) - 1; e_list.append(e[i:i + n]); i += n
    for lag in (1, 5, 20):
        print(f"  ACF of squared AR residual, lag {lag}: {acf([q**2 for q in e_list], lag):+.3f}   |resid| lag {lag}: {acf([np.abs(q) for q in e_list], lag):+.3f}")
    # quarterly sd of residual: non-stationarity of vol
    qs = collections.OrderedDict()
    for s, q in zip(segs, e_list):
        for (d, _), v in zip(s[1:], q): qs.setdefault((d.year, (d.month - 1) // 3 + 1), []).append(v)
    qsd = {k: np.std(v) for k, v in qs.items() if len(v) > 60}
    vals = np.array(list(qsd.values()))
    print(f"quarterly residual sd: min {vals.min():.3f} median {np.median(vals):.3f} max {vals.max():.3f} (max/min {vals.max()/vals.min():.1f}); "
          f"winter(Q1+Q4)/summer(Q2+Q3) median ratio {np.median([v for k,v in qsd.items() if k[1] in (1,4)])/np.median([v for k,v in qsd.items() if k[1] in (2,3)]):.2f}")
    print("  ", " ".join(f"{k[0]}Q{k[1]}:{v:.3f}" for k, v in qsd.items()))
    nj, n, sdc, js = jumps(res)
    yrs = len(r) / 365.25
    print(f"jumps (3-sd recursive filter on daily change of deseasonalised log): {nj} of {n} days = {nj/yrs:.1f}/yr; "
          f"filtered sd={sdc:.4f}; jump |size| median {np.median(np.abs(js)):.3f} up {np.sum(js>0)} down {np.sum(js<0)}")
    p, _ = garch_t(e_list)
    om, a, bb, nu = p
    print(f"GARCH(1,1)-t on AR residual: omega={om:.2e} alpha={a:.3f} beta={bb:.3f} a+b={a+bb:.3f} "
          f"shock half-life={math.log(.5)/math.log(a+bb):.1f} d nu={nu:.1f} uncond sd={math.sqrt(om/(1-a-bb)):.4f}")
    s1, s2, p11, p22, d1, d2, sh = ms2(e_list)
    print(f"2-state MS variance: calm sd={s1:.4f} turbulent sd={s2:.4f} (x{s2/s1:.1f}); p11={p11:.3f} p22={p22:.3f}; "
          f"mean spell calm {d1:.0f} d turbulent {d2:.0f} d; turbulent share {sh:.2f}")
    sid = np.concatenate([[k] * len(s) for k, s in enumerate(segs)])
    X = design(ds, sid, len(segs), dow); nseg = len(segs)
    seas = X[:, nseg:] @ b[nseg:]; out, i = {}, 0
    for k, s in enumerate(segs): out[k] = y[i:i + len(s)] - seas[i:i + len(s)]; i += len(s)
    order = {id(s): k for k, s in enumerate(segs)}
    two_factor(segs, lambda s: out[order[id(s)]])
    return res

# ---- gas: daily SAP 2018-2025
gas = [(D(r["settlementDate"]), float(r["systemAveragePrice"])) for r in csv.DictReader(open("sim/gas_data/sap_daily.csv"))]
print("SAP days", len(gas), gas[0], gas[-1], "nonpositive", sum(v <= 0 for _, v in gas))
proxy = [float(r["systemSellPrice"]) for r in csv.DictReader(open("sim/gas_data/nbp_sap.csv"))]
print("nbp_sap.csv days", len(proxy), "days on which it moves", sum(proxy[i] != proxy[i-1] for i in range(1, len(proxy))))
report("GAS daily SAP (crisis excluded)", segments(*zip(*gas)))
pre = [s for s in segments(*zip(*gas)) if s[0][0] < C0]
report("GAS daily SAP pre-crisis only 2018-01..2021-06", pre)

# ---- power: SSP half-hourly -> daily baseload mean
recs = json.load(open(CACHE_DIR / "elexon_ssp_full.json"))
day = collections.defaultdict(list)
for x in recs: day[D(x["settlementDate"])].append(float(x["systemSellPrice"]))
ds = sorted(day); dm = [np.mean(day[d]) for d in ds]
print("\nSSP days", len(ds), ds[0], ds[-1], "nonpositive daily means", sum(v <= 0 for v in dm))
ok = [(d, v) for d, v in zip(ds, dm) if v > 0]
report("POWER daily mean SSP (crisis excluded; nonpositive daily means dropped)", segments(*zip(*ok)))
print("\nhalf-hour spike and negative counts per year (SSP); crisis years marked")
for y in range(2016, 2026):
    hh = [p for d in ds if d.year == y for p in day[d]]
    ex = [p for d in ds if d.year == y and not (C0 <= d <= C1) for p in day[d]]
    print(f"  {y} n={len(hh)} neg={sum(p<0 for p in hh)} >200={sum(p>200 for p in hh)} >500={sum(p>500 for p in hh)} "
          f"| non-crisis part n={len(ex)} neg={sum(p<0 for p in ex)} >500={sum(p>500 for p in ex)}")
# within-day spike decay: after a half-hour > £500, median price k half-hours later relative to the day mean
seq = [(d, p) for d in ds if not (C0 <= d <= C1) for p in day[d]]
P = np.array([p for _, p in seq]); idx = np.where(P > 500)[0]
print("SSP > £500 non-crisis:", len(idx), "median price at +0,+1,+2,+4,+8 half-hours:",
      [round(float(np.median(P[idx[idx + k < len(P)] + k])), 0) for k in (0, 1, 2, 4, 8)])

# ---- power: MID APX (traded within-day, Sep 2016 - Dec 2020, all pre-crisis)
mid = json.load(open(CACHE_DIR / "elexon_mid_full.json"))
md = collections.defaultdict(list)
for x in mid:
    if x["dataProvider"] == "APXMIDP" and x["volume"] > 0: md[D(x["settlementDate"])].append(x["price"])
mds = sorted(d for d in md if len(md[d]) >= 40); mv = [np.mean(md[d]) for d in mds]
print("\nMID days", len(mds), mds[0], mds[-1], "nonpositive", sum(v <= 0 for v in mv),
      "neg half-hours", sum(p < 0 for d in mds for p in md[d]))
report("POWER daily mean MID APX 2016-09..2020-12 (pre-crisis)", segments(*zip(*[(d, v) for d, v in zip(mds, mv) if v > 0])))

# ---- asymmetry ("inverse leverage"): does an up-shock raise next-day volatility more than a down-shock?
def asym(name, segs, dow=True):
    res, *_ = deseason(segs, dow)
    *_, e = ar1(res)
    up = e[:-1] > 0
    a2 = np.abs(e[1:])
    print(f"{name}: mean |e_t+1| after up-shock {a2[up].mean():.4f}, after down-shock {a2[~up].mean():.4f}; "
          f"corr(e_t, e_t+1^2)={np.corrcoef(e[:-1], e[1:]**2)[0,1]:+.3f}")
asym("GAS SAP", segments(*zip(*gas)))
asym("POWER SSP", segments(*zip(*ok)))
```

### A.8 The chain's residual against the record [measured, 10 Dec, closes A GAP 5]

*Pre-registered before it was run:
`docs/staging/records/WORKER_PREREG_THE_RESIDUAL_OF_THE_MERIT_ORDER_CHAIN_AGAINST_THE_RECORD_2026-12-10.md`.
Read-only. Script below, about 50 s.*

**What the residual is.** ε = log(record price) − log(`derive_price` on that day's own record inputs). It uses
`sim.weather_price_chain.derive_price_on_record()` in its default form: 3,337 days, 1 Mar 2016 to 7 Jun 2025. The
record price is labelled in every row:

- **SSP** is the daily mean of half-hourly system sell price, over the whole window. It is the same series as the
  chain's `real_ssp`, with a maximum difference of 0.0.
- **MID** is APX's volume-weighted daily mean, from Sep 2016 to Dec 2020, which is all we hold. It is all PRE.

Days whose mean is not positive are dropped and counted: 6 SSP, 3 MID. Windows: PRE runs to 30 Jun 2021. CRISIS
(Jul 2021 to Jun 2023) is reported but excluded from every fit. POST runs from 1 Jul 2023.

**Level and spread, daily [measured]**

| Series, window | Days | Mean ε | SD ε | p1 / p99 | Excess kurtosis |
|---|---|---|---|---|---|
| SSP PRE | 1,917 | −0.024 | **0.278** | −0.68 / +0.65 | 9.7 |
| SSP CRISIS (excluded, labelled) | 707 | +0.026 | 0.268 | −0.76 / +0.54 | 11.6 |
| SSP POST | 707 | −0.110 | **0.483** | −2.23 / +0.42 | 31.5 |
| MID PRE | 1,517 | +0.025 | **0.215** | −0.41 / +0.75 | 22.3 |
| MID against SSP on the same 1,516 days | | | 0.205 against 0.262 | corr 0.73 | |

**Persistence: the fast half-life, AR(1) within non-crisis segments, segment-demeaned [measured]**

| Series, window | φ | Half-life (95% CI) | Innovation sd | ACF lag 1 / 7 / 30 / 90 |
|---|---|---|---|---|
| SSP PRE | 0.318 | **0.60 d (0.54-0.68)** | 0.263 | 0.32 / 0.16 / 0.05 / −0.01 |
| SSP POST | 0.351 | 0.66 d (0.55-0.79) | 0.424 | 0.37 / 0.03 / −0.05 / 0.07 |
| MID PRE | 0.482 | **0.95 d (0.84-1.08)** | 0.186 | 0.49 / 0.38 / 0.21 / −0.01 |

**Three regimes, daily [measured].** Base is AR(1) on the lagged observed residual. Up and down are Gaussians
shifted at least 0.15 log from the base's long-run mean. This is the independent-spike approximation to
Janczura-Weron (2010), not their full filter. Regime odds are multinomial logits in standardised residual demand
and standardised renewables. Fitted by 12-start L-BFGS-B; SEs from a numerical Hessian.

| | SSP PRE (1,894 d) | SSP POST (705 d) | MID PRE (1,480 d) |
|---|---|---|---|
| Base φ, half-life | 0.325, 0.62 d | 0.288, 0.56 d | 0.567, 1.22 d |
| Base innovation sd | 0.201 | 0.152 | 0.113 |
| Up: shift, sd, mean prior share | +0.55, 0.55, 2.0% | not identified (see below) | +0.34, 0.40, 5.1% |
| Down: shift, sd, mean prior share | −0.46, 0.72, 2.8% | −0.47, 0.53, **15.0%** | −0.39, 0.66, 1.8% |
| Up logit per sd: residual demand; renewables | +0.19 (se 0.32); **−1.78 (0.71)** | — | −0.57 (0.37); **−1.21 (0.44)** |
| Down logit per sd: residual demand; renewables | −0.33 (0.31); **+0.71 (0.26)** | −0.56 (0.29); **+0.84 (0.23)** | −1.22 (0.54); +1.44 (0.66) |
| Classified base: share, sd ε | 97.5%, 0.222 | 87.7%, 0.181 | 95.9%, 0.152 |
| Classified up: days, mean ε, sd ε | 19, +0.95, 0.34 | — | 43, +0.55, 0.42 |
| Classified down: days, mean ε, sd ε | 29, −0.89, 0.69 | 76, −0.62, 0.48 | 17, −0.68, 0.67 |
| Log-likelihood gain over one Gaussian | 354 | 447 | 627 |

POST's "up" component came out as a wide outlier sink (shift at its bound, sd 2.5). Its 11 classified days have
mean ε −2.27, so they are extreme *down* days, not spikes. Read POST as one down regime plus an outlier tail. No
up-spike regime is identified in daily POST data. Residual demand and renewables correlate at −0.60 on the record.
Each slope is therefore conditional on the other: the renewables slope is wind and solar's effect *beyond* what
they remove from residual demand.

**Half-hourly [measured].** ε_hh = log(half-hour price) − log(that day's derived price), over positive half-hours.
Half-hours that are not positive are counted, not dropped.

| Series, window | Half-hours | Share not positive | SD ε_hh | Share ε_hh > +1 / < −1 | Within-day lag-1 autocorrelation (day-demeaned) |
|---|---|---|---|---|---|
| SSP PRE | 92,197 | 1.4% | 0.658 | 1.5% / 6.2% | 0.57 over non-crisis days (half-life about 0.6 h) |
| SSP CRISIS (labelled) | 33,974 | 2.8% | 0.647 | 0.6% / 4.0% | |
| SSP POST | 33,984 | **7.2%** | 0.699 | 0.1% / 6.1% | |
| MID PRE | 73,443 | 0.6% | 0.354 | 0.4% / 1.3% | 0.88 (half-life about 2.6 h) |

The within-day autocorrelation still contains the deterministic daily shape. It is an upper bound on shock
persistence within the day, not a shock half-life.

**Against the predictions** (kept beside the result, as filed):

1. SSP daily sd: PRE predicted 0.28 (0.20-0.35), **0.278**. POST predicted 0.45 (0.35-0.55), **0.483**. POST above
   PRE. **Held.**
2. MID below SSP: 0.205 against 0.262 on the same days. **Held.**
3. Fast half-life 2-5 d, with a slow component (ACF at lag 30 above 0.1). **Failed.** The half-life is 0.6 d for SSP
   and 1.0-1.2 d for MID, *shorter* than raw SSP's 1.1 d and raw MID's 1.8 d in A.3. ACF at lag 30 is 0.05 for SSP,
   so this half fails too; it is 0.21 for MID. The chain's level errors do not persist the way I predicted. The
   chain carries the slow level (gas, carbon and the fleet), and what it leaves is mostly fast noise. The MID
   lag-30 0.21 is a slow component the imbalance price hides. It is small, and fitting it is a choice for the build.
4. Spike and down shares of 3-8% each, with the up odds rising in residual demand and the down odds rising in
   renewables. **Mixed.**
   - Shares: SSP PRE 2.0% up and 2.8% down, just under the range. POST down is 15%, far above. MID is 5.1% up and
     1.8% down.
   - Up odds against residual demand: the sign is not established (+0.19 ± 0.32 SSP, −0.57 ± 0.37 MID).
   - Up odds fall strongly with renewables in both series. That was not predicted.
   - Down odds rise with renewables in all three fits: **held**, at 2.7, 3.7 and 2.2 standard errors.
5. PRE mean within ±0.15: −0.024 SSP, +0.025 MID. **Held.** POST mean −0.110 (not predicted): the chain
   overprices POST on average, and the down regime carries it (base mean +0.002).

**What it changes [derived]**

- **C.5 item 1 stands, with its numbers replaced by the chain's own.**
  - ε sd is 0.28 PRE and 0.48 POST on SSP, against the raw-spread upper bound of 0.32 to 0.53. On MID it is 0.21.
  - φ is 0.32 to 0.35 on SSP and 0.48 on MID, inside the page's 0.3 to 0.5.
  - The layer-4 row of the design proposal said "half-life about 1-2 days". The measured value is 0.6 d on SSP and
    1.0-1.2 d on MID.
- **The POST regime split is the negative-price trend of A.3 item 9, seen through the chain.**
  - The down regime's share rises from about 3% to 15%, and its odds load on renewables.
  - So the down odds must be a function of the fleet, as A.3 said, never a constant.
  - The up-spike regime is thin at daily resolution: 1-5%, and its sign on residual demand is not established.
    The half-hourly layer (A.3's £900 → £68 decay within an hour) is where spikes live.
- **Which series to fit.** For the supplier's purchase cost, the base layer should be fitted on MID where it is held
  (traded, sd 0.21, φ 0.48). SSP gives the POST windows and the down regime. **GAP, narrowed:** we hold no MID after
  2020, so POST has only the imbalance price. Elexon MID 2021+ is public and not cached (§0 GAP 3).

The script (part 1: level, spread, AR(1) and half-hourly; part 2: the regimes, which reads part 1's loaders from the
same directory):

```python
"""The merit-order chain's residual against the record (read-only). Run from the repo root:
python3 <dir>/resid.py
eps = log(record price) - log(derive_price_on_record()['derived_price']), MID (APX, Sep 2016-Dec 2020) and SSP.
Crisis 2021-07-01..2023-06-30 excluded from every fit and reported as a labelled row."""
import collections, datetime as dt, json, math, sys
import numpy as np
sys.path.insert(0, ".")
from sim.cache_store import CACHE_DIR
from sim.weather_price_chain import derive_price_on_record

C0, C1 = dt.date(2021, 7, 1), dt.date(2023, 6, 30)
D = dt.date.fromisoformat
win = lambda d: "PRE" if d < C0 else ("CRISIS" if d <= C1 else "POST")

out = derive_price_on_record()
dates = [D(str(d)[:10]) for d in out["dates"]]
der = dict(zip(dates, np.asarray(out["derived_price"], float)))
resid_mw = dict(zip(dates, np.asarray(out["residual_mw"], float)))
wind_mw = dict(zip(dates, np.asarray(out["renewable_mw"], float)))
print("chain days", len(dates), dates[0], dates[-1], "derived<=0:", sum(v <= 0 for v in der.values()))
# sanity: real_ssp from the chain equals our SSP daily mean
recs = json.load(open(CACHE_DIR / "elexon_ssp_full.json"))
ssp_hh = collections.defaultdict(list)
for x in recs: ssp_hh[D(x["settlementDate"])].append(float(x["systemSellPrice"]))
mid = json.load(open(CACHE_DIR / "elexon_mid_full.json"))
mid_hh = collections.defaultdict(list); mid_vw = collections.defaultdict(lambda: [0.0, 0.0])
for x in mid:
    if x["dataProvider"] == "APXMIDP" and x["volume"] > 0:
        d = D(x["settlementDate"]); mid_hh[d].append(x["price"]); mid_vw[d][0] += x["price"] * x["volume"]; mid_vw[d][1] += x["volume"]
chk = [abs(np.mean(ssp_hh[d]) - r) for d, r in zip(dates, out["real_ssp"]) if d in ssp_hh]
print("max |our SSP daily mean - chain real_ssp|:", round(max(chk), 4))

def series(name):
    rows, dropped = [], 0
    for d in dates:
        if name == "SSP":
            if d not in ssp_hh: continue
            p = float(np.mean(ssp_hh[d]))
        else:
            if d not in mid_hh or len(mid_hh[d]) < 40: continue
            p = mid_vw[d][0] / mid_vw[d][1]
        if p <= 0 or der[d] <= 0: dropped += 1; continue
        rows.append((d, math.log(p) - math.log(der[d])))
    return rows, dropped

def segs_of(rows):
    segs, cur = [], []
    for d, v in rows:
        if C0 <= d <= C1:
            if cur: segs.append(cur); cur = []
            continue
        if cur and (d - cur[-1][0]).days > 3: segs.append(cur); cur = []
        cur.append((d, v))
    if cur: segs.append(cur)
    return [s for s in segs if len(s) > 60]

def ar1(xs):
    x0 = np.concatenate([x[:-1] for x in xs]); x1 = np.concatenate([x[1:] for x in xs])
    X = np.column_stack([np.ones_like(x0), x0]); b, *_ = np.linalg.lstsq(X, x1, rcond=None)
    e = x1 - X @ b; s2 = e @ e / (len(e) - 2); se = math.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    hl = lambda p: -math.log(2) / math.log(p) if 0 < p < 1 else float("inf")
    return b[1], hl(b[1]), hl(b[1] - 1.96 * se), hl(min(b[1] + 1.96 * se, .99999)), math.sqrt(s2)

def acf(xs, lag):
    a = np.concatenate([x[:-lag] for x in xs if len(x) > lag]); b = np.concatenate([x[lag:] for x in xs if len(x) > lag])
    return np.corrcoef(a, b)[0, 1]

def demean_by_segment(segs):
    return [np.array([v for _, v in s]) - np.mean([v for _, v in s]) for s in segs]

for name in ("SSP", "MID"):
    rows, dropped = series(name)
    print(f"\n==== {name}: days {len(rows)} ({rows[0][0]}..{rows[-1][0]}), non-positive dropped {dropped}")
    for wname in ("PRE", "CRISIS", "POST"):
        v = np.array([x for d, x in rows if win(d) == wname])
        if len(v) < 30: continue
        print(f"  {wname:6s} n={len(v):4d} mean {v.mean():+.3f} sd {v.std():.3f}  p1 {np.percentile(v,1):+.2f} p99 {np.percentile(v,99):+.2f}  kurt {((v-v.mean())**4).mean()/v.var()**2-3:.1f}")
    segs = segs_of(rows)
    for wname in ("PRE", "POST", "ALL non-crisis"):
        ss = [s for s in segs if wname.startswith("ALL") or win(s[0][0]) == wname]
        if not ss: continue
        xs = demean_by_segment(ss)
        phi, hl, lo, hi, s_e = ar1(xs)
        a = [acf(xs, L) for L in (1, 7, 30, 90)]
        print(f"  AR(1) {wname}: phi {phi:.3f} half-life {hl:.2f} d (95% {lo:.2f}-{hi:.2f}); innov sd {s_e:.3f}; ACF 1/7/30/90 "
              + " / ".join(f"{x:.2f}" for x in a))
    if name == "MID":
        # same days, MID vs SSP
        sr = dict(series("SSP")[0]); both = [(x, sr[d]) for d, x in rows if d in sr]
        a = np.array(both)
        print(f"  MID vs SSP on {len(a)} shared days: sd {a[:,0].std():.3f} vs {a[:,1].std():.3f}; corr {np.corrcoef(a.T)[0,1]:.2f}")

# ---- half-hourly: log(HH price) - log(day's derived price)
print("\n==== half-hourly (eps_hh = log HH price - log day's derived price)")
for name, src in (("SSP", ssp_hh), ("MID", mid_hh)):
    for wname in ("PRE", "CRISIS", "POST"):
        vals, nonpos, n = [], 0, 0
        for d in dates:
            if d not in src or win(d) != wname or der[d] <= 0: continue
            for p in src[d]:
                n += 1
                if p <= 0: nonpos += 1
                else: vals.append(math.log(p) - math.log(der[d]))
        if n < 1000: continue
        v = np.array(vals)
        print(f"  {name} {wname:6s} n={n} nonpos share {nonpos/n:.4f}; sd {v.std():.3f}; share eps>+1 {np.mean(v>1):.4f} (x2.7); share eps<-1 {np.mean(v<-1):.4f}")
    # within-day persistence: lag-1 HH autocorr of eps_hh after removing the day's mean
    xs = []
    for d in dates:
        if d in src and win(d) != "CRISIS" and der[d] > 0 and len(src[d]) >= 40 and min(src[d]) > 0:
            e = np.log(src[d]); xs.append(e - e.mean())
    phi = np.corrcoef(np.concatenate([x[:-1] for x in xs]), np.concatenate([x[1:] for x in xs]))[0, 1]
    print(f"  {name} within-day lag-1 autocorr (day-demeaned, non-crisis, all-positive days) {phi:.3f}; half-life {-math.log(2)/math.log(phi)*0.5:.2f} h")
```

```python
"""Part 2: 3-regime split of the daily chain residual, per window (read-only; run from the repo root).
Base: AR(1) on the lagged observed residual (the independent-spike approximation to Janczura-Weron 2010);
up and down: Gaussian shifted from the base's long-run mean, shifts bounded >= 0.15 log; regime odds
multinomial-logit in standardised residual demand and standardised renewables. Multi-start L-BFGS-B,
SEs from a numerical Hessian."""
import math, sys
import numpy as np
from scipy import optimize
sys.argv = ["x"]
g = {}
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "resid.py")).read().split("for name in (\"SSP\", \"MID\"):")[0]
exec(compile(src, "resid_head", "exec"), g)
series, win, resid_mw, wind_mw = g["series"], g["win"], g["resid_mw"], g["wind_mw"]
import datetime as dt

def fit(rows, label):
    # consecutive pairs only
    pairs = [(rows[i], rows[i-1][1]) for i in range(1, len(rows)) if (rows[i][0] - rows[i-1][0]).days == 1]
    d = [p[0][0] for p in pairs]; y = np.array([p[0][1] for p in pairs]); yl = np.array([p[1] for p in pairs])
    rd = np.array([resid_mw[x] for x in d]); w = np.array([wind_mw[x] for x in d])
    Z = np.column_stack([np.ones(len(y)), (rd - rd.mean()) / rd.std(), (w - w.mean()) / w.std()])
    phi_ = lambda s: np.exp(-0.5 * s * s) / math.sqrt(2 * math.pi)
    def parts(th):
        c, phi, lsb, mu, lsu, md_, lsd = th[:7]
        sb, su, sdn = math.exp(lsb), math.exp(lsu), math.exp(lsd)
        m0 = c / (1 - phi)
        eu, ed = np.exp(Z @ th[7:10]), np.exp(Z @ th[10:13]); den = 1 + eu + ed
        fb = phi_((y - c - phi * yl) / sb) / sb
        fu = phi_((y - m0 - mu) / su) / su
        fd = phi_((y - m0 + md_) / sdn) / sdn
        return fb / den, fu * eu / den, fd * ed / den
    nll = lambda th: -np.sum(np.log(sum(parts(th)) + 1e-300))
    s = y.std()
    bounds = [(-1, 1), (-0.5, 0.95), (math.log(.02), math.log(2)), (0.15, 4), (math.log(.03), math.log(3)),
              (0.15, 4), (math.log(.03), math.log(3))] + [(-8, 3), (-4, 4), (-4, 4)] * 2
    best = None
    rng = np.random.default_rng(1)
    for k in range(12):
        th0 = np.array([0, 0.3, math.log(s * rng.uniform(.4, .9)), rng.uniform(.2, 1.5), math.log(s * rng.uniform(.5, 2)),
                        rng.uniform(.2, 1.5), math.log(s * rng.uniform(.5, 2.5)), rng.uniform(-4, -1.5), 0, 0, rng.uniform(-4, -1.5), 0, 0])
        r = optimize.minimize(nll, th0, method="L-BFGS-B", bounds=bounds)
        if best is None or r.fun < best.fun: best = r
    th = best.x
    # numerical Hessian
    h = 1e-4; n = len(th); H = np.zeros((n, n))
    for i in range(n):
        for j in range(i, n):
            e_i = np.eye(n)[i] * h; e_j = np.eye(n)[j] * h
            H[i, j] = H[j, i] = (nll(th + e_i + e_j) - nll(th + e_i - e_j) - nll(th - e_i + e_j) + nll(th - e_i - e_j)) / (4 * h * h)
    try: se = np.sqrt(np.abs(np.diag(np.linalg.inv(H))))
    except Exception: se = np.full(n, np.nan)
    pb, pu, pd = parts(th); tot = pb + pu + pd; post = np.column_stack([pb, pu, pd]) / tot[:, None]
    cls = post.argmax(1)
    c, phi = th[0], th[1]
    hl = -math.log(2) / math.log(phi) if 0 < phi < 1 else float("nan")
    single = len(y) * (0.5 * math.log(2 * math.pi * s * s) + 0.5)
    print(f"\n[{label}] n={len(y)}  nll {best.fun:.1f} (single Gaussian {single:.1f})")
    print(f"  base: AR(1) phi {phi:.3f} (se {se[1]:.3f}) half-life {hl:.2f} d; innov sd {math.exp(th[2]):.3f}; long-run mean {c/(1-phi):+.3f}")
    print(f"  up:   shift +{th[3]:.3f} (se {se[3]:.3f}) sd {math.exp(th[4]):.3f};  prior share {np.mean(np.exp(Z@th[7:10])/(1+np.exp(Z@th[7:10])+np.exp(Z@th[10:13]))):.3f}; classified {np.mean(cls==1):.3f}")
    print(f"  down: shift -{th[5]:.3f} (se {se[5]:.3f}) sd {math.exp(th[6]):.3f};  prior share {np.mean(np.exp(Z@th[10:13])/(1+np.exp(Z@th[7:10])+np.exp(Z@th[10:13]))):.3f}; classified {np.mean(cls==2):.3f}")
    for nm, k in (("up  ", 7), ("down", 10)):
        print(f"  {nm} logit per sd: const {th[k]:+.2f}  resid-demand {th[k+1]:+.2f} (se {se[k+1]:.2f})  renewables {th[k+2]:+.2f} (se {se[k+2]:.2f})")
    for ci, cn in enumerate(("base", "up", "down")):
        m = cls == ci
        print(f"  classified {cn}: n {m.sum()}  sd of eps {y[m].std() if m.sum()>2 else float('nan'):.3f}  mean eps {y[m].mean() if m.sum() else float('nan'):+.3f}")

for name in ("SSP", "MID"):
    rows, _ = series(name)
    for wname in ("PRE", "POST"):
        rr = [r for r in rows if win(r[0]) == wname]
        if len(rr) > 300: fit(rr, f"{name} {wname} daily")
```

### A.9 Build step 3: the two-factor gas process, fitted jointly and graded [measured, 11 Dec]

Code: `sim/stochastic_gas.py` (default OFF; `python3 -m sim.stochastic_gas` reruns the fit and the grade, about
9 min). The process is A.4's, plus the weather term on χ: χ_t = φχ_{t-1} + γ·Ta_t + σ(r_t)ε_t, with Ta the
national temperature anomaly from step 2's pool, less a 3-harmonic + trend climatology. The fit is Gaussian Kalman
MLE on daily SAP and, jointly, Ofgem's weekly 12-month gas forward (148 weeks with a delivery start, observed on the
week's Friday as π + seasonal mean over delivery + L(lead)·χ + ξ). Jul 2021-Jun 2023 is excluded, and ξ restarts
diffuse after the gap. The calm/turbulent state is then fitted by a Hamilton filter on the smoothed χ innovations:
two stages, not the Kim filter's joint fit. A one-variable control drops the forward.

| Parameter | Joint (SAP + forward) | SAP alone (control) |
|---|---|---|
| φ, χ half-life | 0.921, **8.4 d** | 0.793, 3.0 d (A.3: 3.8 d, 3.0-4.8) |
| σ_ξ, annualised | **0.46** | 0.54 (A.3: 0.54) |
| γ per °C per day; steady state γ/(1-φ) | -0.0021; **-2.7% per °C** | -0.0034; -1.6% per °C |
| σ_χ calm / turbulent; spells | 0.027 / 0.113; 37 d / 6.2 d | 0.023 / 0.103; 35 d / 5.5 d |
| SAP observation noise; forward noise | ≈0; **≈0 (at its bound)** | ≈0; unidentified |
| π (forward over mean log spot, incl. convexity) | +0.079 | unidentified |

The weather term lands inside the gas page's 0.5-3% per °C. The joint fit settles A.3's disagreement on σ_ξ
between spot (0.54) and forward (0.20-0.45) at 0.46. It does so by moving the spot's non-reverting variance into a
slower χ (8.4 d), and by reading the forward as exact. A zero forward noise for a broker-averaged basket is not
believable: it is a boundary, not a measurement.

**Graded on the prereg's gas facts, crisis OFF, M = 1,000 paths on the record's calm calendar.** Paths restart at
each segment's smoothed state. On the record span there is no DESNZ 2018 central, so the reverting labels revert to
the calm record's mean ξ, a stated stand-in. The record values, recomputed by the code, reproduce E.6.

| Fact | Record | Joint: band95, rank | SAP alone: band95, rank |
|---|---|---|---|
| 1 VR 30 d | 0.401 | [0.409, 0.694], 1.6%: **MISS** | [0.348, 0.576], 24%: IN |
| 2 VR 365 d | 0.322 | [0.066, 0.397], 94%: IN | [0.071, 0.542], 82%: IN |
| 5 tail quantile ratio | 6.77 | [5.18, 6.80], 97%: IN | [4.66, 6.13], 100%: **MISS, outside 99** |
| 7 fast half-life | 2.68 d | [3.59, 5.94], 0%: **MISS, outside 99** | [2.95, 4.50], 0.4%: **MISS, outside 99** |
| 9 ACF of abs return, lag 5 | 0.155 | [0.049, 0.176], 92%: IN | [0.033, 0.152], 98%: **MISS** |
| 14 forward error sd | 0.240 | [0.097, 0.364], 78%: IN | [0.113, 0.415], 61%: IN |

The table shows the "none" label. The 5-year and 2-year labels move only fact 14 (joint: 0.24 at rank 86% and
91%, with the band's top falling to 0.33 and 0.30). Every other row stays within a point of rank.

Reading:
- **Both fits fail the prereg's rule on gas alone**, because fact 7 lies outside the 99 band under each. The joint
  fit misses 2 of 6 gas facts and the control misses 3. Fact 14 is inside under both, and not on the
  too-predictable side: the director's hidden variability holds for gas.
- **Fact 7 is not the forward's doing.** The control's χ half-life is 3.0 d, yet its paths give a month-deviation
  half-life of 3.6 d against the record's 2.7 d. The statistic is pushed up by the within-month part of a
  random-walk ξ. The record's own statistic is lower, which says the record's slow level is less random-walk-like
  inside a month than a two-factor model makes it. **I cannot yet say which** of two explanations it is: a missing
  medium factor (the design's layer 5 already reserves one per fuel, for system tightness), or within-day noise in
  SAP that the Kalman set to zero. Prediction, written before that run: a third, medium factor on gas brings fact 7
  inside the 95 band without pushing fact 1 out. The one-variable test is that factor alone.
- **The prereg's "30-day 0.39" is the 91-day VR.** E.6 gives 0.72 / 0.40 / 0.39 / 0.32 at 7 / 30 / 91 / 365 d. The
  grade uses the 30-day value the prereg names, 0.40. Corrected beside the claim in the prereg.
- My prediction, written after three pilot paths and before the grade, was that the joint fit misses facts 1 and 7,
  passes 2, 5, 9 and 14, and that the sweep moves only 14. It held.

**The medium-factor run, 11 Dec: the prediction above is refuted.** `fit(medium=True)` adds μ_t = ψμ_{t-1} + σ_μ z_t,
observed in SAP and loaded into the forward by its own delivery-mean term, and nothing else. The fit sets ψ to a
266-day half-life, not a medium one, and moves χ back to fast (2.6 d). Fact 7 stays outside the 99 band (band95
[3.02, 4.61] against 2.68 d). Fact 1 comes inside, but facts 5 and 9 fall outside 99, as under the SAP-only control.
That is three gas facts outside 99. The table, the fitted parameters and both filed predictions are in
`docs/staging/SEAT_FINDING_TWO_FACTOR_GAS_CANNOT_REPRODUCE_THE_RECORDS_FAST_HALF_LIFE_UNDER_EITHER_FIT_2026-12-11.md`.
The next one-variable run is SAP observation noise held away from its zero bound.

## B. The forward curve and its link to spot

*Fork B of the 10 Dec steer. Written 2026-12-10. Tags: **[read]** = read in a primary source or a
repo page this session; **[snippet]** = seen only in a search-result abstract or citation, a pointer
and not a claim; **[lit]** = a standard result recalled from the named paper and not re-read this
session, to be checked against the paper before the page is published; **[measured]** = run on the
repo's own data today (method in B.3); **[derived]** = arithmetic or algebra on the above. "Crisis"
means trade or delivery dates from 1 Jul 2021 to 30 Jun 2023. It is left out of every fitted figure
and is shown only where labelled.*

### B.1 What the existing pages establish, and what they leave open

| Page / code | Establishes | Leaves open |
|---|---|---|
| `gb_traded_products_and_the_term_structure_2026-12-09.md` | The ladder the MMO enforced: base and peak M+1, M+2, Q+1, S+1..S+3, base S+4 (Ofgem CfI 2023) [read]. EFA calendar; seasons Apr–Sep / Oct–Mar. Liquidity fell after Nov 2019; quarters grew from Q4 2022 with the cap's move to quarterly indexation. Near (weekly SSP) sat above the 12-month forward in 40% of weeks, 2021–25; quarterly forward/near ratio 0.64–1.83 [measured there]. | The inside of the curve: no dated month, quarter or season prices for GB power or NBP, 2016–2025. No gas near-vs-far. No 2016–2020 forward. |
| `uk_power_forward_curves_2016_2025.md` | The product list (DA, WE, WA, MA, QA, season, year; base and peak) and the sqrt-tenor premium design of 2025. | Its 8–19% contango table and its vol-by-tenor table (12% MA, 15% QA, 18–25% year) have **no dated source**; the first is already marked as a correction. The second should carry the same marker: B.3 measures the 12-month vol, it does not confirm a tenor ladder. |
| `the_worlds_synthetic_forward_against_the_published_forward_..._2026-11-16.md` | The world's synthetic quote is unbiased over the whole record (median ratio 1.00 elec, 1.04 gas) and within 6% in calm years. Its error sits in 2021–23 and runs both ways: 1.65× the dealable price in autumn 2021, 0.51× in summer 2022. Since 23 Nov a world hedge executes at the published price where one exists. | Any tenor other than 12-month baseload. Any model of WHY the curve inverts. |
| `how_gb_gas_and_power_prices_move_2026-10-25.md` §0.2, §3 | The world's forward is a spot EWMA × fixed season × always-positive premium, so it cannot produce structural backwardation or an inverted seasonal spread. Published episodes: Winter-21 opened 55 p/th and expired 236 p/th; summer above winter in Feb 2025; "high or rising spot → backwardation; falling spot → contango". Risk premium positive and larger in winter (Haff 2008; Martínez–Torró 2018). | No published share of backwardated days; no forward RMSE by horizon; no PCA of NBP or GB power. |
| `how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md` | GB storage is about 5% of annual demand against an EU 29%, so GB smooths days, not seasons. The winter premium is set mostly by continental storage economics, plus a GB premium on cold days. Daily SAP from 2018 is now in the world. | No series of the NBP summer–winter spread (Ofgem WMI publishes one; not downloaded). |
| `sim/forward_curve.py` [read] | `generate_forward_price` = EWMA(30-day half-life) of spot × monthly seasonal table × (1 + 6% or 5% × √tenor). `published_forward_quote` = Ofgem's weekly 12-month price, point-in-time, None before 2021-02-08. | No latent state, no mean reversion, no product ladder, no peak. The forward is a function of past spot only, so it carries no information spot did not. |
| Company side [read] | `LiveSimInterface.get_forward_price` calls `company/pricing/tariff_engine.py::get_forward_price`, the company's own estimate from observed spot history (EWMA, premium, seasonal, regime flags). The published 12-month weekly forward reaches the company through `growth_desk`/`renewal_desk.laddered_forward` as `(knowable_from, price)` rows. | The company has no curve to read because the world publishes none. |

The net position: the repo holds **one** traded tenor (12-month baseload basket, weekly, Feb 2021 on),
spot for both fuels, and a world forward with no term structure. Everything about the curve's inside
is a GAP.

### B.2 The literature

#### B.2.1 One set of latent factors for spot and every forward

- **Schwartz (1997, J. Finance 52(3))** [lit]: one-factor log-OU spot. The forward is closed form,
  and its log-vol is σ·e^{−κτ}: a Samuelson effect that decays to zero far out. Too strong: far
  forwards do move.
- **Schwartz–Smith (2000, Management Science 46(7))** [lit]: ln S_t = χ_t + ξ_t. χ is a short-term
  OU deviation (speed κ, vol σ_χ) reverting to 0. ξ is the long-run equilibrium level, an arithmetic
  Brownian motion (drift μ_ξ, vol σ_ξ). Correlation ρ. The forward is
  ln F(t,T) = e^{−κτ}χ_t + ξ_t + A(τ), where A(τ) carries the risk-neutral drift μ_ξ − λ_ξ, the
  short-factor premium λ_χ and the convexity terms. Its log-vol is
  σ_F(τ)² = e^{−2κτ}σ_χ² + σ_ξ² + 2e^{−κτ}ρσ_χσ_ξ [derived from the model]. Near contracts move with
  χ and ξ; far contracts move with ξ only. **This is the bridge the director describes: one set of
  hidden factors, spot as their sum, every forward as a known function of them.** The model is
  equivalent to the Gibson–Schwartz convenience-yield model (they show this) [lit].
- **Lucia–Schwartz (2002, Rev. Derivatives Research 5)** [lit]: the same structure plus a
  deterministic seasonal term f(t) (Fourier or monthly dummies) for Nord Pool power. The forward
  inherits f averaged over its delivery.
- **Clewlow–Strickland (1999 working papers; 2000, *Energy Derivatives: Pricing and Risk
  Management*)** [lit]: model the whole curve directly, dF(t,T)/F(t,T) = Σ_i σ_i(t,T) dW_i, with
  zero drift under the pricing measure. The one-factor version σ e^{−α(T−t)} gives back a
  mean-reverting spot S_t = F(t,t). The multi-factor version takes σ_i from a PCA of curve moves.
  This is the HJM approach (Heath, Jarrow and Morton 1992, Econometrica 60(1)) carried to
  commodities. **Schwartz–Smith is a two-factor HJM with σ_1 = σ_χe^{−κτ} and σ_2 = σ_ξ** [derived]:
  the spot-first and curve-first views are the same model when the vol functions match.
- **Delivery periods.** A GB month, quarter, season or year delivers over a window. Its price is the
  average of the instantaneous forwards over the window's hours (base) or the peak hours (peak),
  F(t;T₁,T₂) = (1/(T₂−T₁))∫F(t,u)du (Benth, Šaltytė Benth and Koekebakker 2008, *Stochastic
  Modeling of Electricity and Related Markets*; Benth–Koekebakker 2008, Energy Economics) [lit].
  Averaging cuts vol: a strip of a fast-reverting factor is quieter than any instant inside it
  [derived]. Geometric models give no closed form for the arithmetic average; the usual fix is
  numerical averaging over daily instants, which is cheap at the world's scale [derived].

#### B.2.2 PCA: how many factors

| Market | Result | Tag |
|---|---|---|
| Typical commodities | 3 factors explain 95–98% of curve variation; level, slope, curvature | [snippet], Koekebakker–Ollmar 2001 WP citing others |
| Nord Pool power | 2 factors explain about 75%; more than 10 needed for 95% | [snippet], Koekebakker–Ollmar 2005, Managerial Finance 31(6); cited by Borak–Weron |
| NBP gas | An NHH thesis (2008) runs PCA on NBP curves for storage valuation; "six factors ... 90%" is a fragmentary snippet | [snippet], not a claim |
| TTF gas | A three-factor HJM with PCA on the TTF curve; the third component carries the temperature-forecast link | [snippet], Jablonowski–Schicks, J. Energy Markets |
| European power and gas (ICE) | PCA used to calibrate a multi-factor HJM | [snippet], arXiv 2305.01485 |

Reading: gas curves look like other commodities, with a few smooth factors plus a seasonal one.
Power curves do not compress: delivery-specific shocks (one winter's tightness, one quarter's
outages) need many factors. **No published GB power or NBP PCA was found.** It cannot be run here
(B.3: one tenor).

#### B.2.3 The Samuelson effect

- Samuelson (1965, Industrial Management Review 6(2)) [lit]: forward vol rises as delivery nears.
  It follows from mean reversion in spot: the e^{−κτ} term above.
- Jaeck–Lautier (2016, Energy Economics 59: 300–313) [snippet]: evidence of the effect in all four
  electricity futures markets tested (Germany, Nordic, Australia, PJM; 2008–2014). Storage is not
  needed for it ("indirect storability"). **GB is not in their sample.**
- Misund on UK gas [snippet]: volatility spills from short to long contracts; day-ahead is the main
  transmitter. Not a test of the Samuelson effect.
- **No published test for NBP or GB power was found.** B.3 gives a two-point reading.

#### B.2.4 Backwardation, contango, storage and the premium

- **Storage theory** (Kaldor 1939, Rev. Econ. Studies; Working 1949, AER; Brennan 1958, AER) [lit]:
  for a storable good, F = S·e^{(r + c − y)τ}, with c storage cost and y the convenience yield. y
  rises steeply as inventories fall, so low stocks mean backwardation and full stocks mean contango
  capped by carry. Fama–French (1988, J. Finance) and Pindyck (2001, Energy Journal) give the
  inventory evidence [lit].
- **Gas** is storable, but GB holds little of it (B.1). So the **seasonal** spread is set by
  continental storage economics, and the GB-specific part is the convenience yield on cold days.
  The record shows the spread is not fixed: Winter-21 traded far above summer; Summer-25 traded
  above Winter-25 on 3 Feb 2025 (existing page §3) [read].
- **Power** cannot be stored at scale, so no cash-and-carry bound holds. Spot and forward link only
  through expectation plus premium (B.2.5). Gas storage gives power an indirect link through the
  fuel (Jaeck–Lautier's "indirect storability").
- **Forward risk premium** = F(t,T) − E_t[S_T] under the real measure.
  - Bessembinder–Lemmon (2002, J. Finance 57(3)) [lit]: premium falls with expected spot variance
    and rises with spot skewness, from hedging pressure between generators and retailers.
    Empirical support is mixed [snippet].
  - Longstaff–Wang (2004, J. Finance, PJM) [lit] find premia significant and time-varying.
  - Redl, Haas, Huber and Böhm (2009, Energy Economics 31) [lit]: EEX and Nord Pool year-ahead
    premia mostly positive; past spot levels and spot volatility drive them.
  - Benth, Cartea and Kiesel (2008, J. Banking & Finance) [lit]: the premium's sign changes with
    horizon (positive short, negative long, in their German data).
  - **GB power:** Bunn–Chen (2013, J. Empirical Finance 23: 173–186) [snippet]: a four-variable VAR
    on British daily and monthly premia; spot variance raises the peak premium, against BL's sign.
  - **UK gas:** Haff, Lindqvist and Løland (2008, Energy Economics 30(5): 2420–2440) [snippet]:
    forwards one to five months out are biased predictors; premium positive (US gas: negative).
    Martínez–Torró (2018, Int. Rev. Econ. & Finance 58: 621–636) [snippet]: day-ahead premium
    0.5% a day; rollover premia 1–10% over 3–6 months; all larger and more volatile in winter;
    storage, weather, liquidity, volatility and skewness explain 21–59% of their variation.

The consistent message: the premium exists, varies over time, can change sign, and is
**small next to the forecast error**. B.3 measures the same thing.

#### B.2.5 The forward is an expectation under a pricing measure, not the world's future

Under no-arbitrage, F(t,T) = E^Q_t[S_T], with Q = P plus a market price of risk λ. In factor form,
the forward is a function of the **current** latent state and the parameters, plus the premium:
nothing in it uses shocks after t [derived]. So a world that builds its curve this way never leaks
its own future, and the supplier's forecast error from the curve is exactly the model's own future
shock variance. That is what the steer requires.

### B.3 Measured on our own data

**Data held** [read]: Ofgem's weekly 12-month baseload basket for both fuels, Feb 2021 – Jun 2026,
with each row's delivery start (`ofgem_forward_weekly_with_delivery_start_2021_2026.json`; 274 of 283
weeks assigned). Spot: Elexon SSP half-hourly, Nov 2015 – 9 Dec 2026
(`elexon_ssp_full.json` + `elexon_ssp_live_rolling.json`, shared cache); daily SAP 2018–2025
(`sim/gas_data/sap_daily.csv`). **One tenor only. PCA and a tenor-by-tenor Samuelson curve cannot be
run.** Instrument caveats: SSP is the imbalance price (noisier than day-ahead); SAP is within-day,
not NBP day-ahead; the Ofgem row is a volume-weighted broker average of the cap's quarterly
reference contracts, not a settlement price. Probes were run read-only from the repo root as
heredocs and were not kept. The method is stated in each table's caption.

#### B.3.1 Forward against realised spot (the ex-post premium)

Method: for each assigned row, ln(F / mean daily spot over the 12 months from its delivery start).
Rows kept only where ≥98% of delivery days have spot.

| Fuel | Trade weeks | Rows | Delivery starts | ln(F/R) median | mean | SD | F > R |
|---|---|---:|---:|---:|---:|---:|---:|
| electricity | Feb–Jun 2021 (delivery in crisis) | 21 | 1 | −1.22 | −1.19 | 0.12 | 0% |
| electricity | crisis trades | 101 | 7 | +0.59 | +0.43 | 0.72 | 72% |
| electricity | **from Jul 2023** | 110 | 9 | **+0.02** | +0.08 | 0.23 | 56% |
| gas | Feb–Jun 2021 (delivery in crisis) | 21 | 1 | −1.44 | −1.39 | 0.15 | 0% |
| gas | crisis trades | 101 | 7 | +0.51 | +0.40 | 0.75 | 73% |
| gas | **from Jul 2023** | 72 | 6 | **+0.04** | +0.09 | 0.25 | 60% |
[measured]

By delivery start, trades from Jul 2023 [measured]:
- Electricity: 2023-10 +0.53, 2024-01 +0.48, 2024-04 +0.01, 2024-07 −0.13, 2024-10 +0.02,
  2025-01 +0.02, 2025-04 +0.14, 2025-07 +0.00, 2025-10 −0.17.
- Gas: 2023-10 +0.41, 2024-01 +0.45, 2024-04 −0.08, 2024-07 −0.21, 2024-10 −0.01, 2025-01 +0.10.

Reading:
- In calm conditions the 12-month forward was an **unbiased-looking** predictor: median ln(F/R)
  +0.02 (power) and +0.04 (gas). The two 2023 trade windows, just after the crisis, still priced
  delivery about 50–60% above what came (+0.41 to +0.53 log): the market's risk memory decayed
  slower than spot.
- **The premium is not identified.** Overlapping windows leave about two to three independent
  delivery years. With a per-row SD of 0.23–0.25, the standard error on the mean is about
  0.23/√2.5 ≈ 0.15 [derived]. A premium anywhere from about −10% to +20% is consistent with the
  record. The literature's few-percent positive premium cannot be confirmed or refuted here.
- **The forecast error is identified, and it is large.** A 12-month forward missed realised spot by
  a log SD of 0.23 (power) and 0.25 (gas) in calm years, and by 0.72–0.75 in the crisis. This is the
  error a supplier reading the world's curve must face. A world whose curve misses by less is a
  defect (steer, Fork E).
- The Feb–Jun 2021 rows (−1.2 to −1.4) are the crisis onset seen from before it. They are why the
  crisis is kept out of the fit and why a 1-in-20 regime exists.

#### B.3.2 Volatility: the 12-month forward against spot (a two-point Samuelson reading)

Method: weekly log changes of the forward (roll weeks, where the delivery start changes, dropped)
against log changes of the Mon–Fri mean spot of the same weeks. Annualised by √52. "Beta" is the
regression slope of the forward change on the spot change.

| Fuel | Trade weeks | n | Forward vol | Spot (weekly mean) vol | Ratio | Corr | Beta |
|---|---|---:|---:|---:|---:|---:|---:|
| electricity | Feb–Jun 2021 | 21 | 0.20 | 2.18 | 0.09 | 0.10 | 0.01 |
| electricity | crisis | 94 | 0.75 | 2.26 | 0.33 | 0.42 | 0.14 |
| electricity | from Jul 2023 | 140 | 0.38 | 1.84 | 0.21 | 0.20 | 0.04 |
| gas | Feb–Jun 2021 | 21 | 0.34 | 0.53 | 0.64 | 0.58 | 0.37 |
| gas | crisis | 94 | 0.94 | 1.97 | 0.48 | 0.50 | 0.24 |
| gas | from Jul 2023 | 117 | 0.39 | 0.57 | 0.69 | 0.60 | 0.41 |
[measured]

The calm post-crisis span split in two [measured]: power forward vol 0.45 (Jul 2023 – Jun 2024)
and 0.34 (Jul 2024 – Jun 2026); gas 0.43 and 0.45. Over 4-week changes: power forward 0.37–0.44
against spot 0.56–0.61; gas forward 0.34–0.49 against spot 0.32–0.44.

Spot alone, 2018–2025 without the crisis, annualised vol of the log change of block means
[measured]:

| Block | Power (SSP) | Gas (SAP) |
|---|---:|---:|
| 1 week | 1.66 | 0.86 |
| 4 weeks | 0.59 | 0.60 |
| 13 weeks | 0.47 | 0.65 |
| 52 weeks | 0.68 (n=4) | 0.93 (n=4) |

Reading:
- **Power shows a very strong Samuelson effect at the weekly scale.** Weekly spot moves of ~170–220%
  annualised barely reach the 12-month strip (beta 0.01–0.04). That noise is weather and wind: it
  reverts within days and is averaged away over a year's delivery.
- **Gas shows a weak one.** About 40% of a weekly SAP move reaches the 12-month strip (beta
  0.37–0.41), and at 4 weeks the forward is as volatile as spot. Gas shocks are persistent
  (LNG, continental storage), as B.2.4 predicts for a storable good priced off a continental hub.
- **The long factor is not slow in log terms.** Calm 12-month forward vol is 0.20–0.45 for both fuels.
  "Moves more slowly" holds in the sense of smoother (no weather noise), not much smaller at
  monthly scale. Spot vol falls from 1 to 13 weeks (fast reversion), then rises again at 52 weeks
  (a persistent level component) [derived from the table]: the signature of at least a fast and a
  slow factor, which is what B.2.1 recommends.
- **The forwards of the two fuels share a factor.** Weekly forward changes correlate 0.50 (Feb–Jun
  2021, n=21), 0.59 (from Jul 2023) and 0.88 (crisis), against weekly spot correlations of 0.58,
  0.27 and 0.67 [measured]. The common long factor is clearer in forwards than in spot. Fork C owns
  the pair; this is its curve-side input.
- Roll weeks: the basket's step when its delivery start moves is small, a median |Δln F| of about
  0.02 and a maximum of 0.33 (gas, one roll) [measured]. Dropping them changes no conclusion.

#### B.3.3 What cannot be measured here (GAPs)

1. **The curve's inside.** No dated month, quarter or season prices for either fuel, any year. So:
   no PCA, no Samuelson curve by tenor, no winter–summer spread series, no share of backwardated
   days. Close with: ICE Endex NBP and UK base/peak futures settlements, or EEX UK power futures
   settlements (both licensed; `gas-nbp.md` says "Do NOT use: ICE", so this needs a licensing
   decision); Ofgem WMI's NBP summer–winter spread chart (free; not downloaded); Ofgem's cap
   wholesale annexes, which may carry season and quarter prices per observation window (to check).
2. **2016 – Jan 2021 forward.** None held. The fitted curve has only ~3 calm years behind it.
3. **Day-ahead power 2021+.** The repo's MID cache stops 2020-12-28. Elexon's MID API continues, so
   this is a cache gap, not a data gap: re-pulling it would replace SSP in B.3.1–2.
4. **NBP day-ahead.** SAP stands in; its stress-day gap to day-ahead is unmeasured.
5. **Peak products.** No GB peak forward or peak/base ratio held; a peak forward needs the world's
   own half-hourly shape (B.4).

### B.4 Recommendation

**The model.** A seasonal multi-factor model in logs, one per fuel, built spot-first and priced
curve-wide in closed form. It is Schwartz–Smith extended to three factors and a seasonal term, which
is the same as a three-factor Clewlow–Strickland/HJM curve (B.2.1).

ln S_t = f(t) + χᶠ_t + χᵐ_t + ξ_t

- **f(t)** — seasonal mean: monthly or Fourier terms, plus day-of-week and the half-hourly shape for
  power (Fork A/D own the shape).
- **χᶠ** — fast factor, half-life of days. Weather, wind and outage noise. For power it carries most
  of the weekly vol and almost none of the curve. Fork D's weather drives it, not a free shock.
- **χᵐ** — medium factor, half-life of weeks to months. System tightness: LNG, storage, Norwegian
  outages, the continental winter. It makes the near curve backwardate when tight and contango when
  slack, and it carries the Samuelson effect into the front months, quarters and seasons.
- **ξ** — long factor, a random walk (or a very slow OU). The level the 12-month and seasonal
  strips mostly move with. For power ξ is driven by gas ξ and carbon (Fork C).
- **Gas seasonal spread** — not a fixed table. A slow factor on the amplitude of f(t) for gas,
  so winter can sit far above summer (2021) or below it (Feb 2025). Calibration is GAP 1.

**The forward at every product.** F(t,T) = exp(f(T) + e^{−κ_f τ}χᶠ_t + e^{−κ_m τ}χᵐ_t + ξ_t + A(τ)),
with A(τ) carrying the premium and convexity. Each traded product is the average of F over its
delivery hours: DA, weekend, EFA months M+1..M+2, Q+1, seasons S+1..S+4 (Apr–Sep, Oct–Mar),
year; baseload over all hours, peak over EFA peak hours (07:00–19:00 weekdays on the EFA calendar;
the MMO's definition should be confirmed when the page is written) using the world's own shape.
Every quote comes from the state at t. None reads a realised future.

**What crosses the wall.** The world keeps χᶠ, χᵐ, ξ, the seasonal-amplitude factor, κ, σ and λ hidden.
The supplier sees the published ladder (and from Feb 2021 the real Ofgem 12-month basket still
anchors the hedge execution, as built on 23 Nov). The curve reveals the market's filtered view of
the current state, as a real curve does. The future shocks stay unpredictable.

**Parameters, crisis excluded.**

| Parameter | Recommended range | Basis |
|---|---|---|
| σ_ξ, power and gas (12-month strip vol) | 0.25–0.40 a year; 0.20 is the floor seen (Feb–Jun 2021) | [measured] B.3.2, 2021 and 2023–26 |
| Beta of 12-month strip on weekly spot, power | 0.01–0.05 | [measured]: a stylised-fact target, not a parameter |
| Beta, gas | 0.35–0.45 | [measured]: target |
| Ratio of 12-month strip vol to weekly spot vol | power 0.1–0.2; gas 0.6–0.7 | [measured]: target |
| ln(F/R) SD at 12 months (forecast error) | 0.20–0.30 | [measured] B.3.1: target the world must not undercut |
| 12-month risk premium | −5% to +10%, central +3%; sign may vary by horizon | literature (B.2.4) [snippet]/[lit]; record cannot separate it from 0 [measured] |
| Short-horizon gas premium | ~0.5% a day at day-ahead; larger in winter | Martínez–Torró 2018 [snippet] |
| κ_f, κ_m, σ_f, σ_m | GAP — Fork A fits them on spot; check they reproduce the betas above | — |
| Correlation of ξ_gas and ξ_power changes | 0.5–0.6 calm; ~0.9 in the crisis regime | [measured] B.3.2; Fork C owns it |
| Gas seasonal-amplitude factor | GAP 1 (Ofgem NBP summer–winter spread) | — |

**How to check it (for the stylised-facts prereg).** On calm simulated years the generator must
reproduce: the beta and vol-ratio rows above for both fuels; a 12-month forecast error with a log SD
of 0.20–0.30; near above the 12-month forward in a real share of weeks (the 2021–25 record shows 40%,
crisis included; a calm-only figure needs GAP 3); and episodes where the gas seasonal spread inverts.
A curve that never inverts, or that predicts realised spot better than the real one did, fails.

**What to retire.** The fixed seasonal tables and the always-positive √tenor premium in
`generate_forward_price`, once the factor model is approved (G9). Also the unsourced vol-by-tenor
table in `uk_power_forward_curves_2016_2025.md` §4, which should get a correction marker now.

**Open GAPs, in the order the build needs them.** (1) Ofgem's NBP summer–winter spread series, to
calibrate the seasonal-amplitude factor. (3) Re-pull Elexon MID 2021+ to replace SSP. (1) A
licensing decision on ICE or EEX settlements for a real curve and a GB PCA. (2) A pre-2021 forward.
(4) NBP day-ahead against SAP.

## C. Dependence between gas, power, carbon and weather

Fork C of the 10 Dec steer. The question: which variables drive which, how strongly, and where in the integrated model each link should sit.

Tags: [read] means the primary text or its abstract was read this session. [snippet] means a search result or a secondary description. A [snippet] is a pointer, not a claim. [measured] means measured on our own data with the script in C.7. [derived] means arithmetic on figures stated here. [code] means read from the repo's code.

The crisis window, Jul 2021 to Jun 2023, is **excluded from every fitted figure**. Where it is shown, it is labelled CRISIS and used only to compare stress with calm.

### C.1 What the existing pages establish, and what they leave open

- **`how_the_gb_electricity_price_forms_2026-11-24.md`** (§1, §1b, §2, §6, §8).
  - *Establishes:* GB power is set by the marginal plant's SRMC. Gas was marginal in about 85% of hours in 2024 (ECIU).
  - *Establishes:* at fleet efficiency, £1/MWh of gas moves SRMC by about £2.04/MWh.
  - *Establishes:* carbon reaches price one for one through the marginal plant's SRMC (CPS of £18/t plus the allowance).
  - *Establishes:* wind moves price by changing which plant is marginal, not at a fixed £ per GW.
  - *Establishes:* a cold, still spell raises price three ways at once: more demand, less wind and dearer gas. Cold-and-still days priced at 1.78 to 1.99 times a typical day.
  - *Establishes:* at a given level of CCGT running, price is the same multiple of the floor (gas plus carbon, over efficiency) in every regime, to within about 0.05. So the **multiplicative form, price = floor × f(how much gas runs), holds on the record.**
  - *Leaves open:* the marginal plant's efficiency and the marginal technology by hour (GAP 4); a price response by residual-demand band (GAP 6); and forward carbon (GAP 12).
- **`how_gb_gas_and_power_prices_move_2026-10-25.md`** (§4, §5).
  - *Establishes:* spark and clean-spark conventions and published levels, e.g. peak clean spark spread (CSS) of about £4-10/MWh before 2021.
  - *Establishes:* wind and price links in spike and negative-price periods.
  - *States outright:* "No GB daily gas-power correlation and no price-per-GW-of-wind elasticity was found." **This section measures the first and gives a coarse version of the second (C.4).**
  - *Warns:* the world's old gas series (`nbp_sap.csv`) is a monthly IMF TTF proxy repeated daily. It has **zero daily volatility by construction**, so it cannot be used for any daily dependence. I used daily SAP (`sim/gas_data/sap_daily.csv`, from 2018) instead.
- **`eu_uk_ets_carbon_price_series_2026-08-03.md`** together with `uk_ets_allowance_auction_clearing_prices_2021_2025.json`.
  - *Establishes:* annual EUA auction averages for 2016-2024, UKA civil-penalty prices, and (on the electricity page) all 116 UKA auctions from May 2021 to Dec 2025.
  - *Leaves open:* any **daily** carbon series. The world's `carbon_on(date)` is CPS plus the EUA **annual** average up to 2020, then the UKA auction VWAP by **month** [code: `sim/merit_order_reconstruction.py:232`]. Carbon takes five distinct values from 2016 to 2020 [measured]. Daily carbon dependence cannot be measured on what we hold.
- **`cold_snaps_arrive_in_blocks_and_britain_has_no_second_weather.md`**.
  - *Establishes:* cold days cluster in time. 51% of cold-decile days fall in runs of five days or more, against 0.45% if days were independent.
  - *Establishes:* cold is synchronous across GB. The mean joint-tail lift is 7.2, against 1.0 for independence.
  - *Establishes:* cold and still go together: +0.507 in time and 2.34× decile lift (W1_COUPLED_WEATHER_CASCADE_DISCOVER).
  - *Consequence:* the weather side is one national factor with persistence. Any dependence model must keep that factor whole, not draw cells or days independently.
  - *Leaves open:* how wind persists.
- **`generating_weather_and_price_years_and_backtesting_them_2026-12-09.md`** (§1-§3).
  - *Establishes:* the chain makes power a consequence of weather and gas, never an independent draw.
  - *Establishes:* the existing price generators (`bimodal_generator`, `gas_scenario_generator`) draw price directly and ignore weather.
  - *Establishes:* the Nov-Mar coupling of HDD anomaly with SAP anomaly is 0.17 to 0.42 depending on regime [measured there; C.4 here agrees in sign and size].
  - *Establishes:* 2022 was a gas year, not a weather year.
  - *Leaves open:* the gas-to-power and carbon links as stochastic objects, and no GB weather-to-gas coefficient has been read.

**What `derive_price` takes** [code: `sim/weather_price_chain.py:726`]:
- Inputs: `temp_c`, `wind_speed_ms`, `cloud_pct`, `day_of_year`, `gas_price`, the required `carbon_price_gbp_per_tonne`, an optional `wind_fleet_mw`, and (in SAP form) `net_export_mw` and `demand_year_term_mw_`.
- Path: demand from temperature (degree days) → wind and solar output through the fleet curve → residual demand → `synthetic_price`.
- `synthetic_price` = gas floor (gas + carbon × 0.1829) ÷ efficiency, times a calibrated multiplier in x = residual demand ÷ dispatchable capacity [code: `sim/price_engine.py:246`].
- **Every driver the steer names is already an input. None of them is stochastic yet.** Gas and carbon arrive as record values or as a forward draw that is "not built".

### C.2 Drivers and driven

The causal structure is not in doubt. The published mechanism (C.1) and the structural literature agree on it.

| Variable | Role | How it reaches power | Notes |
|---|---|---|---|
| Temperature | exogenous driver | demand, and so residual demand; also gas demand, and so gas price | one national factor with persistence (cold-snaps page) |
| Wind speed | exogenous driver | renewable output, residual demand, which plant is marginal, the price shape | coupled to temperature: in winter, cold tends to be still |
| Solar / cloud | exogenous driver | residual demand in daylight | weak in GB winter |
| Gas (NBP/SAP) | driver of power; **partly driven by weather** and by global LNG and storage | the floor, through marginal-plant SRMC | the dominant persistent (slow) factor |
| Carbon (EUA/UKA + CPS) | driver of power; weakly linked to gas | the floor, through marginal-plant SRMC | policy-driven, slow; fuel switching links it to gas |
| Power | **driven** | = f(floor(gas, carbon), residual demand(weather), fleet, imports) | never an independent draw |

- In the US, Mjelde and Bessler (2009, *Energy Economics* 31(3), 482-491) fit a VECM on weekly data. They found that long-run price discovery happens in the fuel markets: fuels are weakly exogenous and power adjusts to them [snippet: abstract via RePEc].
- Coulon and Howison (*J. Energy Markets*, bid-stack model) drive spot power from stochastic fuel prices, demand and capacity. They found "high correlations between the movements of bids and the corresponding fuel prices" in PJM and New England [snippet: abstract].
- Both support **fuel → power, not the reverse**.
- Carbon drivers: Mansanet-Bataller, Pardo and Valor (2007, *Energy Journal* 28(3), 73-92) found energy prices (Brent, gas) to be the main drivers of EUA levels, with only extreme temperatures adding anything [snippet: abstract]. That covers the 2005 pilot phase only. It is evidence that carbon is partly driven by gas, through fuel switching. It is not a GB figure.

### C.3 What the methods are, and what each would add

**Cointegration (Engle-Granger, Johansen, VECM).**
- If gas and power are each non-stationary but a combination of them is stationary, they share a stochastic trend. A VECM then models short-run changes plus a pull back toward that combination.
- For a gas-fired margin, the natural combination is the spark spread. Clean spark is the same thing with carbon included.
- Published evidence:
  - Emery and Liu (2002, *J. Futures Markets* 22(2), 95-122): US western power futures are cointegrated with NYMEX gas futures, with tradeable mean reversion in the spread [snippet].
  - Bosco, Parisio, Pelagatti and Baldi (2010, *J. Applied Econometrics* 25(5), 805-832): four central European power markets share a common trend that "appears to be shared also by gas prices but not by oil prices". They say standard unit-root tests are not robust for power and use robust tests instead [snippet: abstract].
  - Asche, Osmundsen and Sandsmark (2006, *Energy Journal* 27(2), 27-40) test UK gas, oil and electricity decoupling for 1995-98 [snippet: abstract; its finding was not read].
- **No GB cointegration estimate for 2016-2025 was found.** C.4 measures one.

**Time-varying correlation (DCC-GARCH, Engle 2002, *J. Business & Economic Statistics* 20(3)).**
- How it works: fit a GARCH to each series, then let the correlation of the standardised residuals follow its own GARCH-like recursion.
- What it adds: correlation that rises and falls with conditions.
- The `arch` package is not installed here, so C.4 uses rolling and EWMA correlation as a stated stand-in. EWMA is RiskMetrics with λ = 0.94, a special case of DCC.

**Tail dependence (copulas).**
- A copula separates each variable's own distribution from how the variables move together.
- Gaussian copula: zero tail dependence, so joint extremes are rare however high ρ is.
- Student-t copula: symmetric tail dependence, which rises as ν falls.
- Clayton (lower tail) and Gumbel (upper tail): asymmetric.
- Published energy work:
  - Börger, Cartea, Kiesel and Schindlmayr (2009, *J. Futures Markets* 29(3), 197-217) fit multivariate generalised hyperbolic distributions to joint power, gas, coal, oil and carbon futures returns. They find normal-based risk estimates statistically improved on. *Corrected 10 Dec, read in full (C.8): the joint set is power, coal, oil and carbon. Gas is fitted alone and left out of it, so the paper gives no gas-power or gas-carbon correlation.*
  - Benth and Kettler (2010/11, *Quantitative Finance* 11(3), 407-421) build a dynamic copula for gas and power and find spark-spread option values are "significantly influenced by the copula" [snippet].

**Structural, reduced-form and hybrid models.**
- *Reduced-form*: power has its own stochastic process (jumps, regimes), correlated with gas through its shocks. It is easy to fit, but it has no mechanism, so a cold, still spell does not cause a spike.
- *Structural*: power = bid-stack(fuel, carbon, demand, capacity), with stochastic drivers.
  - Burger, Klar, Müller and Schindlmayr (2004, *Quantitative Finance* 4(1), 109-122) fit a spot model to EEX data and use it for Monte Carlo pricing [snippet: abstract]. The steer describes it as using stochastic load and fuel; this session did not read that part of the paper (GAP C-g6).
  - Coulon and Howison drive a bid stack from fuel prices, demand and capacity [snippet].
  - Carmona and Coulon's survey (in *Quantitative Energy Finance*, Springer, 2013/14, pp. 41-83) argues for structural over reduced-form models for power. *Read in full 10 Dec, in the 2012 WPI version, "A Survey of Commodity Markets and Structural Approaches to Modeling Electricity" (C.8). It is a survey with no fitted values.*
- *Hybrid*, which is what the world already half-is: stochastic fuel and carbon, plus stochastic weather, feeding a fitted structural price function, plus a residual noise term for what the stack does not explain.
  - `derive_price` is exactly that price function: the floor times a calibrated multiplier in residual demand.
  - **What is missing is the stochastic layer under it, and the residual.**

### C.4 Measured on our own data

Data:
- Gas: daily SAP.
- Power: daily mean of Elexon's half-hourly **system sell price**. This is the imbalance price, noisier than day-ahead, so daily power noise is overstated. GAP C-g1.
- Weather: national mean of the four Open-Meteo cells.
- Carbon: `carbon_on(date)`.

Windows:
- PRE = 2018-01-01 to 2021-06-30 (1,254 days).
- POST = 2023-07-01 to 2025-06-07 (708 days).
- CRISIS = 2021-07 to 2023-06 (708 days), **labelled, not fitted**.

All figures are [measured] with the script in C.7.

**Gas and power, correlation by horizon.**

| | PRE | POST | CRISIS (labelled) |
|---|---|---|---|
| Level correlation, £ (Pearson / Spearman) | 0.72 / 0.83 | 0.44 / 0.58 | 0.79 / 0.86 |
| Daily Δlog correlation (Pearson / Spearman) | 0.19 / 0.25 | 0.15 / 0.25 | 0.35 / 0.32 |
| Weekly Δlog correlation | 0.55 (n=166) | 0.22 (n=99) | 0.74 |
| Monthly Δlog correlation | 0.79 (n=41) | 0.49 (n=23) | 0.91 |
| Rolling 90-day correlation of daily Δlog, min / p10 / median / p90 / max | −0.01 / 0.09 / 0.22 / 0.44 / 0.52 | −0.05 / 0.09 / 0.17 / 0.36 / 0.46 | 0.07 / 0.15 / 0.36 / 0.68 / 0.73 |
| EWMA(0.94) correlation, p5 / median / p95 | −0.03 / 0.23 / 0.55 | −0.02 / 0.18 / 0.51 | 0.00 / 0.32 / 0.77 |

- **Dependence is a function of horizon.** It is weak day to day (about 0.2) and strong month to month (about 0.8 PRE).
- Reading: day-to-day power moves are mostly weather and the system's own noise, while gas carries the slow component. That is what the multiplicative chain predicts.
- **Dependence is not constant in time.** The 90-day correlation runs from about 0 to about 0.5 in calm years. In the crisis its median rose to 0.36 and its top to 0.73, because gas variance dominated everything else.
- POST is weaker at every horizon. A candidate explanation, not attributed: gas moved little after 2023, and gas was off the margin more often. The electricity page §1b records 241 of 708 POST days under 6 GW of CCGT. **I cannot yet say which.**

**Cointegration (Engle-Granger on daily logs, 7-lag ADF on residuals; MacKinnon 5% critical value −3.34).**

| | PRE | POST | CRISIS |
|---|---|---|---|
| log P on log G: slope, ADF t | 0.65, −9.96 | 0.93, −7.59 | 0.82, −7.05 |
| log P on log clean-gas floor: slope, ADF t | **1.06**, −10.98 | 1.22, −7.62 | 1.06, −7.47 |
| Clean spark P − floor, £: mean, sd | 4.2, 14.5 | −5.0, 31.2 | 16.4, 57.1 |
| Half-life of the residual (AR1) | 0.5-0.8 days | 0.7-1.1 days | 1.0 day |
| ADF on log G alone / log P alone | −1.20 / −4.25 | −2.42 / −6.19 | −2.91 / −3.91 |

- **The stationarity of the spread is overwhelming. Its slope on the clean-gas floor is 1.06 in PRE.** That is the one-for-one pass-through the merit order predicts, and it supports `derive_price`'s multiplicative floor.
- **Caveat on the EG test.** Daily log SSP rejects a unit root on its own (t = −4.25, −6.19), while gas does not (−1.20, −2.42). So daily SSP behaves as stationary noise around a gas-driven level. Textbook EG assumes both series are I(1), and the "cointegration" here is partly that noise. What is established is narrower and more useful: **log(power ÷ floor) is stationary, with sd 0.32 (PRE) to 0.53 (POST) and a half-life of about one day.** This is the residual term a hybrid model needs.
- I ran no Johansen test: statsmodels is not installed. With one gas factor and power derived from it, a Johansen rank test adds little to the imposed-vector result.

**Tail co-movement of daily Δlog.** Independence would give 0.05 at the 5% tail and 0.10 at the 10% tail.

| | PRE | POST | CRISIS |
|---|---|---|---|
| Top-5% power-up days that are also top-5% gas-up days | 0.24 (n=63) | 0.11 (n=36) | 0.19 |
| Bottom-5% (down moves) | 0.17 | 0.08 | 0.28 |
| Top 10% / bottom 10% | 0.30 / 0.21 | 0.17 / 0.18 | 0.30 / 0.21 |
| Top-5% power **level** days that are top-5% gas level days | 0.33 | 0.42 | 0.58 |
| Kendall τ; Gaussian-equivalent ρ | 0.17; 0.26 | 0.17; 0.26 | 0.22; 0.34 |
| Fitted t-copula ν; implied tail λ; ΔlogL against Gaussian | **8; 0.05; +8.1** | 30; ≈0; +0.5 | **5; 0.14; +8.5** |

- In calm PRE years, joint extremes occur 3 to 5 times as often as independence, and somewhat more often than a Gaussian copula at the same ρ allows. The t-copula with ν ≈ 8 beats the Gaussian by 8 log-likelihood points.
- **In stress the tail thickens** (ν 5, λ 0.14) and the level co-exceedance rises to 0.58. This is the "dependence strengthens in stress" pattern. It is measured on the excluded crisis window, so it can inform a crisis regime but not the calm fit.
- POST shows almost no tail dependence (ν 30).

**Weather against prices.** Anomalies are each series minus its centred 31-day mean, which removes season and the slow gas level.

| Correlation of anomalies | PRE all / Nov-Mar | POST all / Nov-Mar | CRISIS all / Nov-Mar |
|---|---|---|---|
| power ~ gas | 0.29 / 0.35 | 0.07 / 0.21 | 0.55 / 0.68 |
| power ~ temperature | −0.11 / −0.30 | −0.10 / −0.30 | −0.23 / −0.48 |
| power ~ wind speed | −0.24 / −0.19 | −0.45 / −0.52 | −0.36 / −0.46 |
| power ~ wind output | −0.28 / −0.26 | −0.46 / −0.52 | −0.37 / −0.50 |
| gas ~ temperature | −0.29 / −0.33 | −0.23 / −0.29 | −0.25 / −0.35 |
| temperature ~ wind speed | 0.16 / 0.34 | 0.29 / 0.50 | 0.28 / 0.51 |

- One regression on the daily anomalies: log P = b1·log G + b2·T + b3·wind GW. It explains R² 0.16 (PRE), 0.21 (POST) and 0.37 (CRISIS).
  - Gas alone explains 0.08 / 0.00 / 0.31.
  - Wind alone explains 0.08 / 0.21 / 0.14.
  - Temperature alone explains about 0.01.
  - Wind coefficient: −0.035 (PRE) and −0.066 (POST) log points per GW of wind-output anomaly, i.e. about −3.5% to −6.6% per GW [derived]. **This is the coarse per-GW wind elasticity the 25 Oct page could not find.** It is a daily average on SSP, not a merit-order curve.
- Top-5% power-anomaly days are in the bottom decile of wind output 22% (PRE) and 14% (POST) of the time, against 10% for independence.
- What this shows:
  - **Within a month, wind is the leading short-term driver of power, and it has grown** (R² 0.08 to 0.21) as the fleet grew.
  - **Temperature reaches power mainly through gas and through wind.** In winter, cold is still: the T~W correlation is +0.34 to +0.50. And cold is dear for gas: G~T is about −0.3.
  - The direct temperature-demand term is small at daily resolution once gas and wind are held fixed.
  - The +0.34 to +0.50 winter T~W correlation agrees with the +0.507 on the cold-snaps page.

**Carbon.** Monthly only, because no daily series is held.
- Monthly Δlog correlation of carbon with power: 0.23 (PRE, n=41, only 7 months with a change); 0.12 (POST, n=23); 0.21 (CRISIS).
- Carbon with gas: 0.13 / 0.18 / 0.14.
- None is significant. The 5% critical |r| is about 0.31 at n=41 and 0.41 at n=23 [derived]. In PRE, carbon changes once a year by construction.
- **Carbon's statistical dependence on gas and power is not established on our data.** Its effect on power runs through the floor, mechanically, and that is a mechanism, not a correlation.

### C.5 Recommendation: the dependence structure for the integrated model

1. **Power is never drawn. It stays derived through `derive_price`.**
   - Power = floor(gas, carbon) × f(residual demand(weather, fleet, net flow)) × exp(ε).
   - The structural link carries the measured one-for-one pass-through: slope 1.06 on the clean-gas floor, PRE.
   - **Add one residual term ε** with sd about 0.32 (PRE) to 0.53 (POST) in log, and a half-life of about one day (AR(1) φ ≈ 0.3-0.5 daily).
   - Without ε, the world's power is too predictable given gas and weather. That is the steer's "hidden variability" point, and Fork E's.
   - ε must be fitted on the **chain's** residual (record price minus `derive_price` on record inputs), not on the raw spread measured here. The raw-spread figures are an upper bound.
   - *Fitted 10 Dec [A.8]: the chain's own ε has sd 0.28 PRE and 0.48 POST on SSP, and 0.21 on MID. φ is 0.32-0.35 on SSP and 0.48 on MID. There is also a down regime whose odds rise with renewables, from about 3% of days PRE to 15% POST.*
2. **Weather is the exogenous root.** One national temperature-wind-cloud factor with persistence and the cold-still coupling (Fork D).
   - Weather drives demand and renewables directly, inside `derive_price`.
   - It also drives gas through a weather term in the gas process: daily anomaly correlation G~T ≈ −0.23 to −0.33, Nov-Mar −0.29 to −0.33. The 9 Dec page measured 0.17 to 0.42 for HDD and SAP.
   - **Do not add a separate weather-to-power correlation.** The chain already carries it, and adding one would double-count.
3. **Gas is the slow stochastic factor (Fork A's process)**, conditioned on weather only through that seasonal and anomaly term.
   - What gas and power share is the gas level itself. The world gets the measured horizon pattern (daily 0.2, weekly 0.5, monthly 0.8 PRE) for free, if the chain and ε are right.
   - **That pattern is the validation target, not a parameter.**
4. **Carbon is a slow, separate stochastic factor** (monthly steps; level from the curriculum's band), entering only through the floor.
   - **Correlated shocks between carbon and gas: a stated belief, not a measurement.** The published fuel-switching link and the measured, non-significant 0.13-0.18 support a small positive correlation of monthly shocks, in a range of 0 to 0.3. Following K2, a small positive value is better than an implicit zero. It should be labelled a belief with that range until daily data close GAP C-g2.
5. **The gas-to-power tail is mostly not a copula problem.**
   - Joint extremes come from the structure: cold-still weather raises gas and residual demand together, and power multiplies the floor.
   - The empirical tail excess (calm λ ≈ 0.05; crisis λ ≈ 0.14) should be **checked as an output** of the coupled model, not imposed.
   - A copula is needed only where a link has no mechanism in the model: gas against carbon, and gas shocks against non-weather supply shocks (LNG, Norway outages).
   - There, use a **Student-t, not a Gaussian**: ν ≈ 8 fits better than Gaussian by 8 log-likelihood points on the analogous gas-power daily pair. Reserve ν ≈ 5 for a crisis regime, which is off for the next period by his ruling.
6. **Time-varying dependence comes from regimes and volatility, not a separate DCC layer.**
   - The 90-day correlation ranges about 0 to 0.5 in calm years, and higher in the crisis. That swing is what a model gets when gas variance changes (Fork A's GARCH or regime component) against roughly constant weather variance.
   - **Fit DCC only if the coupled model's rolling-correlation range comes out narrower than 0-0.5.** That is a validation check, not a build item.

### C.6 GAPs

- **C-g1.** Daily GB **day-ahead** power, as distinct from the system price, for 2016-2025. Every daily figure above is on SSP, which overstates daily power noise and understates daily gas-power correlation.
- **C-g2.** A **daily EUA/UKA futures** settlement series. Without it, carbon dependence (C.4) is unmeasurable below a month, and nothing establishes the carbon-gas shock correlation in C.5 item 4.
- **C-g3.** Daily gas before 2018. The monthly proxy cannot measure daily dependence, so PRE is 3.5 years.
- **C-g4.** No GB cointegration or copula estimate for 2016-2025 was found in the literature. Ours is the only one, on SSP.
- **C-g5.** A proper DCC-GARCH and a Johansen test need `arch` or `statsmodels`, which are not installed. Rolling and EWMA correlation stood in.
- **C-g6.** *Settled for the two that mattered, 10 Dec (C.8). The rest stay [snippet].* Papers cited from abstracts only [snippet]: Burger et al. 2004, Carmona-Coulon, Coulon-Howison, Börger et al. 2009, Bosco et al. 2010, Asche et al. 2006, Emery-Liu 2002, Mjelde-Bessler 2009, Mansanet-Bataller et al. 2007, Benth-Kettler. Reading Carmona-Coulon (open PDF at carmona.princeton.edu) and Börger et al. (open at e-archivo.uc3m.es) is the next step before the design reaches the director.
- **C-g7.** Why POST gas-power dependence is weaker at every horizon. Candidates: low gas variance after 2023, or gas off the margin more often. Not attributed; it needs a one-variable run.

### C.8 C GAP 6: Carmona-Coulon and Börger et al., read in full [read, 10 Dec]

Both texts were fetched as PDFs and extracted with `pdftotext`, then read from first line to bibliography.
- Carmona and Coulon, "A Survey of Commodity Markets and Structural Approaches to Modeling Electricity". This is the
  42-page 2012 WPI version (ed. Benth), from `carmona.princeton.edu/document/81`; the 2014 *Quantitative Energy
  Finance* chapter is the same survey.
- Börger, Cartea, Kiesel and Schindlmayr, Birkbeck working paper BWPEF 0709 (May 2007), from
  `eprints.bbk.ac.uk/id/eprint/26911`. This is the working-paper version of *J. Futures Markets* 29(3), 2009; the
  e-archivo copy returns 403 to a fetch.

**Carmona-Coulon: the layer-4 structure is the one the survey recommends, and it gives no numbers to replace ours.**
- *Fuel enters multiplicatively.* Their per-fuel bid curve is b_j = S^j exp(α_j + β_j D) (eq. 20), and
  Pirrong-Jermakyan's S = G·φ(ln D) is read as "a 'heat rate' curve" when γ = 1 (§4.3). That is `derive_price`'s floor
  × f(residual demand). Zero-bid plant enters through residual demand (§5.1), as ours does. **No change.**
- *The residual is a latent capacity process in the exponent.* Version B, eq. (15), is
  S = (S^g)^δ exp(α + βD − γC). Here C is "an unobserved residual noise process, backed-out from prices and
  implicitly capturing ... outages, reserves, maintenance, market constraints, and imports or exports". That is our ε,
  a log-additive latent AR(1). It supports fitting ε on the chain's residual (A.8), not on raw price.
- *The paper's own caution backs our PRE/POST split.* "Structural or regulatory changes can make market price
  histories unreliable" for a residual backed out of history. One ε sd across 2016-2025 would be exactly that
  error, so the 0.28 PRE / 0.48 POST split stays.
- *Spikes come from a regime mixture whose odds rise with demand.* p_i(D) = p_i + p̄_i Φ((D − μ_d)/σ_d)
  (eqs. 10-12, after Coulon-Powell-Sircar), with negative-price regimes included and the fuel link switched off in
  them (δ = 0).
  - This is the design's three-regime layer, and it fixes the form: **linear in the residual-demand quantile,
    bounded by Σ(p_i + p̄_i) < 1**.
  - ERCOT spikes happen "even at low load". The down regime rising with renewables (A.8) is the GB analogue.
  - It gives no intensities, so ours stay the A.8 measurements.
- *The forward is the risk-neutral expectation of the stack, written in fuel forwards* (§5.3). "No assumption
  regarding risk premia is needed" for fuel, because it sits in the observed fuel forwards.
  - The power premium can be "absorbed into the mean level μ_d", which the authors say "may simply sweep the issue
    under the carpet".
  - Layer 5 keeps the premium as a stated belief with a range (E.3 rule 2), not absorbed into demand. That is the
    honest version of the same choice.
- *Carbon is "an additional fuel"* (§2.6.2), an extra production cost per fuel at its emissions rate. The survey
  leaves it out of its own framework "for simplicity". Ours enters through the floor, which is the cited form.
- *Weaknesses that apply to us.*
  - With only prices, "we only observe one point on the curve each hour", so rarely marginal regions of the stack are
    poorly identified. Our multiplier's top end is one of these: there are few days at the highest residual demand.
  - Capping demand at the top of the stack can pile spikes at the price cap.
  - "The fitting procedure for structural models is typically a fine art."

**Börger et al.: a study of power, coal, oil and carbon. It establishes nothing about gas dependence.**
- *Data.* Daily EEX power, Rotterdam coal (EnBW forwards), constructed Brent and EEX/OTC CO2. The joint set D4 is the
  year-2007 contract, 314-317 days from 2006. "We do not include natural gas in the analysis": ICE UK gas is fitted
  on its own (D3) and left out of the joint set. **The page's earlier description listed gas among the joint
  returns, which was wrong. It is corrected above.**
- *Correlation, year-2007 log returns (Table 1, Pearson).* Power-carbon 0.67, power-coal −0.03, power-oil 0.06,
  coal-carbon 0.11, oil-carbon 0.07, coal-oil 0.15. Kendall's τ for power-carbon is 0.40.
  - This is German power on a contract a year out, before the 2008 EU ETS phase II and on 1-1.5 years of data. It
    is not a GB number and not a parameter.
  - **Use: an output check.** Our carbon enters power only through the floor, so the world's year-ahead power-carbon
    return correlation should come out clearly positive. A value near zero would mean the floor's carbon term is not
    moving power.
- *Distribution.* Mardia's test rejects joint normality for every set (p = 0.000). Likelihood ratios reject the
  Normal against every alternative. On the short D4 set, Student-t cannot be rejected against the skewed GH members,
  and the authors recommend a low-parameter family such as t. **This supports the Student-t copula of C.5 item 5.**
  NIG against HYP "cannot [be] recommend[ed] one over the other".
- *Risk.* For a coal plant, Normal ES is "sometimes up to 30% less" than the GH figures: 2.06 against NIG 3.10,
  €m one-day at 99%. At 95%, Normal VaR is close to or above NIG's. The Normal understates the far tail and not the
  body. That is what the prereg's tail facts test.
- *Not studied.* There is no time-varying correlation (named as future work) and no tail-dependence estimate. One
  common mixing variable gives every marginal the same tail weight, which the authors call a compromise.

**What this settles.**
1. The layer-4 form (multiplicative floor × demand function × exp(ε), with demand-dependent regime odds) is the
   published structural-hybrid form. Nothing in the design changes.
2. The regime odds take the Coulon-Powell-Sircar form, linear in the demand quantile and bounded. The build uses
   that form, not a free one.
3. The gas-carbon shock correlation (C.5 item 4) **stays a stated belief, 0 to 0.3**. Neither paper measures it.
   GAP C-g2 (daily UKA) is still the only route to it.
4. The world's power-carbon return correlation is added as an output check (positive, with Börger's 0.67 on
   German year-ahead as the one published reading). It is not a target.
5. The other [snippet] citations in C-g6 are not load-bearing for the build and stay as abstracts.

### C.7 The measurement script

Read-only. Run from the repo root with `PYTHONPATH=. python3 measure_C.py`. It needs numpy and scipy.

```python
"""Fork C measurement: dependence between GB gas, power, carbon and weather. Read-only.
Gas = daily SAP (sim/gas_data/sap_daily.csv, spliced into the world's record from 2018);
power = daily mean Elexon SSP; weather = national mean of the 4 Open-Meteo cells;
carbon = carbon_on(date) (CPS + EUA annual to 2020, UKA auction VWAP by month from May 2021).
Crisis Jul 2021 - Jun 2023 excluded; segments PRE = 2018-01-01..2021-06-30, POST = 2023-07-01..2025-06-07.
"""
import numpy as np
from math import erf
from scipy import stats
from sim.weather_price_chain import _load_daily_record, carbon_on

r = _load_daily_record(True)
D = r["dates"]; P = r["ssp"]; G = r["gas_price"]; T = r["temperature_c"]; W = r["wind_speed_ms"]
WG = r["wind_gen_mw"]; DM = r["demand_mw"]
C = np.array([carbon_on(d) for d in D])
SEG = {"PRE 2018-01..2021-06": ("2018-01-01", "2021-06-30"),
       "POST 2023-07..2025-06": ("2023-07-01", "2025-06-07"),
       "CRISIS 2021-07..2023-06 (labelled, not fitted)": ("2021-07-01", "2023-06-30")}

def seg(a, b):
    return np.where((D >= a) & (D <= b))[0]

def anom(x, k=15):  # minus centred 31-day mean: removes season and slow level
    out = np.full(len(x), np.nan)
    for i in range(k, len(x) - k):
        out[i] = x[i] - x[i - k:i + k + 1].mean()
    return out

def adf_t(e, lags=7):  # ADF t-stat with constant, fixed lags; returns t, rho(AR1), n
    de = np.diff(e); y = de[lags:]
    X = [np.ones(len(y)), e[lags:-1]] + [de[lags - j:-j] for j in range(1, lags + 1)]
    X = np.column_stack(X); b, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ b; s2 = res @ res / (len(y) - X.shape[1])
    se = np.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    return b[1] / se, 1 + b[1], len(y)

def tail_share(x, y, q=0.95, upper=True):
    if upper:
        tx, ty = np.quantile(x, q), np.quantile(y, q); a, b = x >= tx, y >= ty
    else:
        tx, ty = np.quantile(x, 1 - q), np.quantile(y, 1 - q); a, b = x <= tx, y <= ty
    return (a & b).sum() / a.sum(), a.sum()

def t_copula_fit(x, y):
    u = stats.rankdata(x) / (len(x) + 1); v = stats.rankdata(y) / (len(y) + 1)
    tau = stats.kendalltau(x, y)[0]; rho = np.sin(np.pi * tau / 2)
    best = None
    for nu in [2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 50, 100, 1000]:
        a, b = stats.t.ppf(u, nu), stats.t.ppf(v, nu)
        cov = np.array([[1, rho], [rho, 1]])
        ll = (stats.multivariate_t.logpdf(np.column_stack([a, b]), shape=cov, df=nu)
              - stats.t.logpdf(a, nu) - stats.t.logpdf(b, nu)).sum()
        if best is None or ll > best[1]: best = (nu, ll)
    nu = best[0]
    lam = 2 * stats.t.cdf(-np.sqrt((nu + 1) * (1 - rho) / (1 + rho)), nu + 1)
    za, zb = stats.norm.ppf(u), stats.norm.ppf(v)
    llg = (stats.multivariate_normal.logpdf(np.column_stack([za, zb]), cov=[[1, rho], [rho, 1]])
           - stats.norm.logpdf(za) - stats.norm.logpdf(zb)).sum()
    return tau, rho, nu, lam, best[1] - llg

def weekly(idx, x):
    wk = {}
    for i in idx:
        y, w, _ = np.datetime64(D[i]).astype(object).isocalendar()
        wk.setdefault((y, w), []).append(x[i])
    return np.array([np.mean(v) for k, v in sorted(wk.items()) if len(v) == 7])

aP, aG, aT, aW, aWG = anom(np.log(np.clip(P, 1, None))), anom(np.log(G)), anom(T), anom(W), anom(WG)
for name, (a, b) in SEG.items():
    ix = seg(a, b); ok = ix[(P[ix] > 1)]
    print(f"\n=== {name}: {len(ix)} days")
    lp, lg = np.log(np.clip(P[ix], 1, None)), np.log(G[ix])
    dp, dg = np.diff(lp), np.diff(lg)
    print(" gas-power level corr (pearson £) %.2f ; log %.2f ; spearman %.2f" % (
        np.corrcoef(P[ix], G[ix])[0, 1], np.corrcoef(lp, lg)[0, 1], stats.spearmanr(P[ix], G[ix])[0]))
    print(" gas-power daily dlog corr %.3f spearman %.3f n=%d" % (np.corrcoef(dp, dg)[0, 1], stats.spearmanr(dp, dg)[0], len(dp)))
    wp, wg = np.log(weekly(ix, P)), np.log(weekly(ix, G))
    print(" gas-power weekly dlog corr %.3f n=%d" % (np.corrcoef(np.diff(wp), np.diff(wg))[0, 1], len(wp) - 1))
    # monthly
    mk = np.array([d[:7] for d in D[ix]]); ms = sorted(set(mk))
    mp = np.log([P[ix][mk == m].mean() for m in ms]); mg = np.log([G[ix][mk == m].mean() for m in ms])
    mc = np.log([C[ix][mk == m].mean() for m in ms])
    print(" gas-power monthly dlog corr %.3f n=%d" % (np.corrcoef(np.diff(mp), np.diff(mg))[0, 1], len(ms) - 1))
    if np.std(np.diff(mc)) > 0:
        print(" carbon-power monthly dlog corr %.3f ; carbon-gas %.3f ; months with carbon change %d/%d" % (
            np.corrcoef(np.diff(mp), np.diff(mc))[0, 1], np.corrcoef(np.diff(mg), np.diff(mc))[0, 1],
            (np.diff(mc) != 0).sum(), len(ms) - 1))
    # rolling 90-day corr of daily dlog
    rc = [np.corrcoef(dp[i:i + 90], dg[i:i + 90])[0, 1] for i in range(0, len(dp) - 90, 7)]
    print(" rolling 90d corr of daily dlog: min %.2f p10 %.2f med %.2f p90 %.2f max %.2f" % tuple(np.percentile(rc, [0, 10, 50, 90, 100])))
    # EWMA (RiskMetrics 0.94) correlation range, a DCC stand-in
    lam = 0.94; sxx = syy = sxy = None; ew = []
    for x, y in zip(dp, dg):
        sxx = x * x if sxx is None else lam * sxx + (1 - lam) * x * x
        syy = y * y if syy is None else lam * syy + (1 - lam) * y * y
        sxy = x * y if sxy is None else lam * sxy + (1 - lam) * x * y
        ew.append(sxy / np.sqrt(sxx * syy))
    print(" EWMA(0.94) corr after 60d burn-in: p5 %.2f med %.2f p95 %.2f" % tuple(np.percentile(ew[60:], [5, 50, 95])))
    # Engle-Granger: log power on log gas (+ log carbon floor variant)
    X = np.column_stack([np.ones(len(lg)), lg]); b, *_ = np.linalg.lstsq(X, lp, rcond=None); e = lp - X @ b
    t, rho1, n = adf_t(e)
    print(" EG log P = %.2f + %.2f log G: ADF t=%.2f (EG 5%% crit -3.34, 1%% -3.90) resid AR1=%.3f half-life %.1f d n=%d" % (
        b[0], b[1], t, rho1, np.log(0.5) / np.log(rho1), n))
    fl = (G[ix] + C[ix] * 0.1829) / 0.50
    X = np.column_stack([np.ones(len(lg)), np.log(fl)]); b, *_ = np.linalg.lstsq(X, lp, rcond=None); e = lp - X @ b
    t, rho1, n = adf_t(e)
    print(" EG log P on log clean-gas floor: slope %.2f ADF t=%.2f AR1=%.3f half-life %.1f d" % (b[1], t, rho1, np.log(0.5) / np.log(rho1)))
    css = P[ix] - fl; t, rho1, n = adf_t(css)
    print(" imposed vector, clean spark (P - floor) £: mean %.1f sd %.1f ADF t=%.2f (DF 5%% -2.86) AR1=%.3f half-life %.1f d" % (
        css.mean(), css.std(), t, rho1, np.log(0.5) / np.log(rho1)))
    ratio = np.log(np.clip(P[ix], 1, None) / fl); t, rho1, n = adf_t(ratio)
    print(" log(P/floor): sd %.2f ADF t=%.2f AR1=%.3f" % (ratio.std(), t, rho1))
    tg, _, _ = adf_t(lg); tp, _, _ = adf_t(lp)
    print(" unit-root check on levels: ADF t log G %.2f, log P %.2f" % (tg, tp))
    # tails on daily dlog
    for q in (0.95, 0.90):
        su, nu_ = tail_share(dp, dg, q, True); sl, _ = tail_share(dp, dg, q, False)
        print(" tail q=%.2f: share of top power-move days also top gas-move days %.2f (indep %.2f, n=%d); bottom %.2f" % (q, su, 1 - q, nu_, sl))
    su, nu_ = tail_share(P[ix], G[ix], 0.95, True)
    print(" level tails: share of top-5%% power-price days that are top-5%% gas days %.2f (n=%d)" % (su, nu_))
    tau, rho, nu, lamt, dll = t_copula_fit(dp, dg)
    print(" copula on daily dlog: tau %.3f rho %.3f t-copula nu %s lambda_tail %.3f  dLL(t-gauss) %.1f" % (tau, rho, nu, lamt, dll))
    # weather and price anomalies (31-day centred), all months and Nov-Mar
    jj = ix[~np.isnan(aP[ix]) & ~np.isnan(aG[ix])]
    win = jj[np.isin([int(D[i][5:7]) for i in jj], [11, 12, 1, 2, 3])]
    for lab, J in (("all", jj), ("Nov-Mar", win)):
        cc = lambda x, y: np.corrcoef(x[J], y[J])[0, 1]
        print(f" anomalies {lab} n={len(J)}: P~G %.2f P~T %.2f P~W %.2f P~windgen %.2f G~T %.2f T~W %.2f" % (
            cc(aP, aG), cc(aP, aT), cc(aP, aW), cc(aP, aWG), cc(aG, aT), cc(aT, aW)))
    X = np.column_stack([np.ones(len(jj)), aG[jj], aT[jj], aWG[jj] / 1000]); y = aP[jj]
    b, *_ = np.linalg.lstsq(X, y, rcond=None); R2 = 1 - ((y - X @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    print(" OLS logP anomaly = %.2f*logG anom + %.3f*T anom + %.3f*windGW anom, R2 %.2f" % (b[1], b[2], b[3], R2))
    for lab, xs in (("gas only", [aG]), ("wind only", [aWG]), ("temp only", [aT])):
        X1 = np.column_stack([np.ones(len(jj))] + [x[jj] for x in xs]); b1, *_ = np.linalg.lstsq(X1, y, rcond=None)
        print("   R2 %s %.2f" % (lab, 1 - ((y - X1 @ b1) ** 2).sum() / ((y - y.mean()) ** 2).sum()))
    # cold-and-still tail: top-5% power anomaly days that are bottom-decile wind AND below-median temp
    th = np.quantile(aP[jj], 0.95); top = jj[aP[jj] >= th]
    still = np.quantile(WG[jj], 0.10)
    print(" top-5%% power-anomaly days: share in bottom-decile wind output %.2f (base 0.10), share with gas anomaly in its top 5%% %.2f" % (
        (WG[top] <= still).mean(), (aG[top] >= np.quantile(aG[jj], 0.95)).mean()))
# carbon granularity
print("\ncarbon distinct values 2016-2020:", sorted({round(c, 2) for c, d in zip(C, D) if d < "2021"}))
```

## D. Weather as a stochastic driver (temperature, wind, solar)

*Fork D, 10 Dec 2026. Tags: **[read]** primary text fetched and read today; **[snippet]** seen only in a
search summary, so not a claim; **[measured]** computed here on the world's own record (script in D.7);
**[derived]** arithmetic on figures above. Record: `sim/weather_long_record/C1-C4.csv.gz` (ERA5 via
Open-Meteo, `era5_seamless` pinned, 1980-01-01 to 2025-12-31, 16,802 days per site; C1 London, C2
Manchester, C3 Glasgow, C4 Cotswolds). "National" means the mean of the four sites, as the price chain
reads it. The 2021-23 gas crisis is a gas event, not a weather event, so no weather year is excluded.*

**The answer in four lines.**
1. Temperature is a seasonal mean, a warming trend of about 0.3 °C per decade, and an AR(3) anomaly
   whose shock size doubles from late summer to midwinter. That is the CAR(3) form in the literature.
2. A daily model of that form, and the world's 7-14 day block draw, **both make years too alike**.
   Annual heating degree days (HDD) spread with sd 131 and 109. The record spreads with sd 173
   [measured]. Whole-year resampling keeps the record's spread (sd 168).
3. Cold and still go together in winter (r = +0.53), and reverse in summer (r = -0.25). The four sites
   share one weather: temperature anomalies correlate 0.68 to 0.96 across sites.
4. Recommend a hybrid: **whole-year (or whole-winter) resampling of 1980-2025, every day moved to the
   target year's climate by a trend whose slope is itself a hidden draw**, the same source day in every
   cell. A stochastic CAR layer is kept only as an optional tail generator, labelled and off by default.

---

### D.1 What the existing pages establish, and what they leave open

**`cold_snaps_arrive_in_blocks_and_britain_has_no_second_weather.md`** (HadUK-Grid, 89 cells,
winters 1991-2025).
- Establishes: cold days clump. 51.3% of cold-decile days sit in spells of 5 days or more, against 0.45%
  if they fell independently. Cells do not diversify: mean joint-cold lift 7.21; the least-synchronised
  pair still scores 2.81.
- Consequence for this fork: any generator must keep multi-day runs and near-national synchrony.
  Independent daily draws per cell are refuted.
- Leaves open: wind and sun persistence; trend in spell length; demand cost of a spell.

**`WEATHER_FORECAST_ERROR_BY_HORIZON.md`** (Elexon, two weeks in Jan and Mar 2026).
- Establishes: day-ahead national demand forecast error is small, MAE 1.7-4.2% of demand. Wind
  forecast error sd is roughly flat at 1.6-2.0 GW over 0-73 h.
- Leaves open: the wind comparison is confounded by a metering-scope mismatch (WINDFOR includes
  embedded wind; FUELINST does not). Two weeks are too few for a σ(horizon) curve. There is no
  temperature or solar forecast error, and nothing beyond about 3 days. **The supplier's weather
  forecast error beyond day 3 (week-ahead, monthly, seasonal) is unmeasured.** That is the horizon a
  hedge is priced over.

**`generating_weather_and_price_years_and_backtesting_them_2026-12-09.md`** (the K8 page).
- Establishes: NESO resamples 34 historical weather years (1984-2018) for adequacy and keeps demand and
  wind paired [read there]. Daily weather generators are known to under-disperse monthly and annual
  totals (Wilks & Wilby 1999) [snippet there]. Resampling keeps joint structure for free but never
  exceeds the record. The long four-site record now exists (1980-2025).
- Leaves open: no trend term; whether the block length preserves inter-annual spread; cell-level weather
  before 2016 (GAP 1); the cell store's instrument change on 1 Jan 2017 (GAP 6).

**`SEAT_RESULT_..._FORWARD_YEAR_BACKTEST_FAILS_...2026-12-10.md`.**
- Establishes: HDD missed 5 of 7 held-out years, all warm. A linear fit to 1980-2018 annual HDD falls
  82 per decade. Cold spells, cold-still days, low-wind share and the HDD-gas coupling passed.
- Leaves open (its own words, "I cannot yet say"): whether the block draw under-disperses once the trend
  is fixed. **D.4 answers this: it does, by about a third in sd.**

**Code.**
- `sim/weather_engine.py`: national temperature, wind and cloud, each deseasonalised with two harmonics
  and modelled as AR(1). The innovation covariance switches between Dec-Feb and the rest of the year.
  Regional deviations are i.i.d. daily draws from a Cholesky factor. Fitted on 2016-2025. It has no
  trend, no seasonal variance within a regime, AR(1) only, and no persistence in regional deviations.
- `sim/forward_year_generator.py`: 7-14 day blocks, source start within ±15 days of the same calendar
  day in a pool year, national weather from the four `sim/weather_data` sites, no trend. Its own
  docstring names "no warming trend" and "no weather outside the pool's envelope" as limits.

---

### D.2 Temperature: what the literature does

- **Alaton, Djehiche & Stillberger (2002)**, *Applied Mathematical Finance* 9(1), 1-20 [read, KTH
  working-paper text]. Daily mean temperature at Stockholm Bromma is an Ornstein-Uhlenbeck process
  around a mean `A + Bt + C sin(ωt + φ)`. The trend is linear: "during 40 years it will imply a rise of
  the mean temperature of about 1 °C". Volatility is "a piecewise constant function, with a constant
  value during each month", and "during the winter the quadratic variation is much higher". The
  mean-reversion speed is â = 0.237 per day. That is a daily AR(1) coefficient of exp(-0.237) = 0.79
  [derived]. Ours is 0.80 [measured].
- **Campbell & Diebold (2005)**, *JASA* 100, 6-16 [read, Wharton working-paper text]. Ten US cities,
  1960-2001. Trend, three Fourier pairs and 25 autoregressive lags in the mean. Fourier terms plus ARCH
  in the variance. The first AR lag is "around 0.85" and the second "typically about -0.25". "Seasonal
  volatility appears highest during the winter months"; in some cities it is "roughly triple in winter".
  They find "low-ordered pure ARCH models are adequate", and no GARCH lags are needed "so long as the
  volatility seasonality is modeled adequately". Standardised residuals keep some skew and excess
  kurtosis.
- **Benth & Šaltytė-Benth (2007)**, *Quantitative Finance* 7(5), 553-561: "an Ornstein-Uhlenbeck
  process with seasonal volatility" fitted to about 45 years of Stockholm data [read, abstract only].
  The continuous-time AR(p) form, with p = 3 found sufficient for Stockholm, is in Benth,
  Šaltytė-Benth & Koekebakker (2007), *Scandinavian Journal of Statistics* 34(4) [snippet].

**What these models capture.** Seasonal level, a trend, day-to-day persistence over about a week, and
seasonal shock size. **What they miss.** Low-frequency variability: a cold winter, or a whole mild year,
is more than a run of independent weekly shocks. That is the under-dispersion named by Wilks & Wilby.
D.4 measures it on our record. They also say nothing about cross-site or cross-variable structure
unless that is fitted separately.

### D.3 Wind and solar: what the literature does

- **Wind as a transformed Gaussian AR process.** Brown, Katz & Murphy (1984), *J. Climate Appl.
  Meteorol.* 23, 1184-1195: transform wind speed toward normal, fit an AR model, convert to power
  [snippet]. Šaltytė Benth & Benth (2010), *J. Applied Statistics* 37(6), 893-909: an ARMA model with
  seasonality and seasonal variance for New York wind, three-hourly and daily, with "striking
  resemblances with temperature dynamics" [read, abstract only; the transform was not confirmed].
  Daily-mean wind is less skewed than hourly wind, so a log or Box-Cox transform usually suffices
  [measured below: log skew -0.15].
- **The still-cold coupling.** Thornton, Scaife, Hoskins & Brayshaw (2017), *Environ. Res. Lett.* 12,
  064017, GB winters 1979-2013 [read]. "The average capacity factor reduces by a third between low and
  high demand". At the very highest demand, wind partly recovers because of strong easterlies. About
  two thirds of high-demand days have below-average wind. High demand looks like negative-NAO, blocked
  conditions. So the coupling is a weather-regime effect, not a fixed correlation, and it is not
  monotone in the extreme tail.
- **Solar via a clear-sky index.** Bright, Smith, Taylor & Crook (2015), *Solar Energy* 115, 229-242,
  Leeds and Camborne [read]. Irradiance is a clear-sky envelope times a clear-sky index whose
  distribution is drawn by cloud amount (okta). Cloud follows Markov chains whose transitions depend on
  season, time of day and pressure. They recommend "a minimum of 10 years of observational data". The
  2015 model has no spatial correlation: "individual simulations at nearby locations would not
  correlate". The world's engine already uses this shape at its crudest (clear-sky envelope times
  `1 - 0.446 × cloud`).

### D.4 Measured on the world's record [measured]

**Temperature (national, 1980-2025).**

| Quantity | Value |
|---|---|
| Seasonal mean | 8.92 °C; annual amplitude 6.23 °C (3 harmonics) |
| Trend in daily model | +0.297 °C per decade |
| Annual mean trend, 1980-2025 | **+0.297 °C/decade, 95% CI [0.169, 0.425]** |
| Annual mean trend, 1980-2018 | +0.241 °C/decade, CI [0.072, 0.410] |
| Annual HDD trend, 1980-2025 | **-96 per decade, CI [-135, -57]** |
| Annual HDD trend, 1980-2018 | -82 per decade, CI [-135, -30] (matches the backtest result) |
| Met Office, UK since the 1980s | "approximately 0.25 °C per decade" [read] |

CIs are OLS on annual values, widened for lag-1 residual autocorrelation (0.08-0.16). The ERA5 four-site
trend sits inside the Met Office figure's neighbourhood, so the instrument is not obviously drifting.

**Anomaly order.** BIC falls from AR(1) 14,376 to AR(3) 13,563, then flattens (AR(5) 13,557).
- AR(1): 0.801, residual sd 1.53 °C.
- **AR(3): 0.971, -0.297, 0.119, residual sd 1.50 °C.** Same sign pattern as Campbell & Diebold.
- The engine's AR(1) on 2016-2025 gives 0.783; on 1980-2025, 0.806.

**Seasonal shock size.** A two-harmonic fit to squared AR(3) residuals gives innovation sd **1.02 °C
(late August) to 2.06 °C (late December), ratio 2.0**. By month: Jan 1.93, Apr 1.24, Jul 1.10, Oct 1.50.

**Shape.** Standardised innovations: skew +0.19 (DJF +0.36), excess kurtosis 0.46. Positive winter
skew means the biggest daily moves are sudden mild-ups, not sudden freezes; cold builds over days.
Squared-innovation autocorrelation at lag 1 is 0.074: weak ARCH, as Campbell & Diebold found.

**Low-frequency memory.** Anomaly autocorrelation at lags 21, 30, 45, 60 and 90 days is 0.032, 0.029,
0.038, 0.035, 0.028. The fitted AR(3) implies zero beyond lag 21. That small floor, summed over a year,
is what the daily model misses.

**Inter-annual spread: the central measurement.** 1980-2018, each day moved to the 2018 climate by the
fitted trend; annual HDD (base 15.5 °C):

| Generator | sd of annual HDD | sd of annual mean T |
|---|---|---|
| Record, detrended (39 years) | **173** (95% CI 141-224) | 0.519 °C |
| Whole-year resampling | **168** | — |
| CAR(3) + seasonal sd, fit 1980-2018 (400 simulated years) | 131 | 0.386 °C |
| 7-14 day calendar blocks, ±15 days (2,000 years) | **109** | — |

- Short blocks lose about 37% of the sd (60% of the variance). The CAR model loses about 24% of the sd.
- The DJF-mean anomaly is reproduced by CAR(3): sd 1.01 against the record's 1.07. **So the missing
  spread is not within a winter. It is the persistence across months that makes a whole year mild or
  cold.**
- The missing annual-mean variance is 0.519² - 0.386² ≈ 0.12 °C², an annual component with sd about
  **0.35 °C** [derived].
- This explains why the backtest's W7 band (61-164) held: seven alike years sit easily inside a narrow
  band. The under-dispersion would show over a longer held-out run.

**Wind (national daily mean, 1980-2025).**

| Quantity | Value |
|---|---|
| Mean, seasonal amplitude | 4.14 m/s, 0.56 m/s |
| Trend | -0.041 m/s per decade (no CI computed; may be instrument) |
| Anomaly autocorrelation, lag 1/2/3/7/14 | **0.583** / 0.304 / 0.195 / **0.084** / 0.038 |
| Lag-1 by season | DJF 0.636, JJA 0.545 |
| AR(1) / AR(3) | 0.583 / 0.619, -0.092, 0.061 (BIC prefers AR(3)) |
| Weibull shape k (daily mean) by site | C1 2.58, C2 2.48, C3 2.32, C4 2.61; national 2.80 |
| Skew: raw / sqrt / log | 0.71 / 0.28 / **-0.15** |
| National days below own 10th percentile: runs | mean 1.54 days, max 8, 11.6% of runs ≥ 3 days |

Wind forgets in about three days; temperature takes about a week. A log-wind AR(3) is a good
marginal and persistence model.

**Still-cold coupling (correlation of temperature and wind anomalies).**

| Season | Pearson | Spearman |
|---|---|---|
| DJF | **+0.534** | +0.549 |
| MAM | +0.044 | +0.042 |
| JJA | **-0.251** | -0.247 |
| SON | +0.308 | +0.289 |

- Winter cold goes with still (anticyclones, easterlies, inversions); summer warm goes with still (the
  same highs, now sunny). The engine's DJF figure (+0.53 on 2016-2025) is confirmed on 46 years.
- **The engine's "rest of year" covariance pools +0.31, +0.04 and -0.25 into one.** That is a defect
  of definition: the "warm season" regime is three different relationships averaged.
- DJF joint lowest-decile lift (coldest and stillest 10% together): **1.97**. Earlier measures on other
  instruments gave 2.34 and 2.37. The cold-still count reaches 29 days in 1991 and averages 11.4 a year.

**Cross-site correlation of anomalies** (pairs: London-Manchester, London-Glasgow, London-Cotswolds,
Manchester-Glasgow, Manchester-Cotswolds, Glasgow-Cotswolds):

| Variable | LON-MAN | LON-GLA | LON-COT | MAN-GLA | MAN-COT | GLA-COT |
|---|---|---|---|---|---|---|
| Temperature | 0.885 | 0.678 | 0.963 | 0.845 | 0.934 | 0.750 |
| Wind | 0.768 | **0.414** | 0.956 | 0.732 | 0.845 | 0.504 |
| Cloud | 0.621 | 0.310 | 0.896 | 0.612 | 0.717 | 0.387 |

Temperature is close to one national factor. Wind and cloud decorrelate with distance far faster.
London-Glasgow wind shares only 17% of its variance [derived: 0.414²]. So the wind fleet's geography
matters for wind output in a way it does not for heat demand.

**Cloud (for solar).** Anomaly lag-1 autocorrelation 0.44, lag-7 0.03; trend -0.56 percentage points
per decade. The long record holds no daily radiation (GAP D3).

### D.5 Stochastic model against resampling history

| | Stochastic (CAR/OU, transformed-Gaussian wind) | Short-block resampling (as built) | Whole-year resampling (NESO practice) |
|---|---|---|---|
| Daily persistence, cold spells | Yes, if AR(3) | Yes, within a block | Yes |
| Inter-annual spread | **Too narrow** (sd 131 vs 173) | **Too narrow** (109) | Right (168) |
| Cross-site and cross-variable joint structure, 1,248 cells | Must be fitted; hard at cell scale | Free (same source day) | Free |
| Still-cold coupling, its seasonal sign change, tail non-monotonicity | Must be fitted by season | Free | Free |
| Warming trend | A term | Needs detrending | Needs detrending |
| Tails beyond the record | Yes, but Gaussian tails are not physics | No | No |
| Number of distinct paths | Unlimited | Very large | 46 per year (combinatorial over a decade) |
| Hidden from the supplier | Every shock | Source-day sequence | Source-year sequence |

History wins on realism and joint structure, which is what the price chain and the 1,248 cells need.
The stochastic model wins only on tails the record never shows. Its own tails are an assumption
(Gaussian shocks), not evidence. 46 years already hold 1981-82, 1986-87, 1990-91, 2009-10 and 2010-11.
NESO, with 34 years, and ERAA, with 35 climate years [snippet], both resample history.

### D.6 Recommendation: a hybrid, in three layers

**Layer 1: whole-year resampling, detrended, the same source day everywhere.**
- Pool: every year 1980-2025 (46 years). Weather has no crisis year to exclude.
- Unit: a whole year, or at least a whole October-March winter plus a whole April-September summer from
  possibly different years. Half-year splitting is untested: test whether it keeps the 168 before
  using it (GAP D5).
- Each source day's temperature is shifted by `slope × (target date - source date)`. Wind and cloud are
  not shifted (no established trend).
- Every cell and every variable takes the same source day. This keeps spatial synchrony, cold-spell
  blocks, the seasonal still-cold sign change and Thornton's easterly recovery, all for free.
- **Replace the 7-14 day block.** It costs a third of the inter-annual spread. Gas coupling through
  source days survives if the gas deviation pool covers whole years; that is Fork C's question.

**Layer 2: a hidden trend, drawn once per run.**
- Slope ~ Normal(0.30, 0.065) °C per decade, truncated to [0.15, 0.45]. Centre and spread from the
  1980-2025 fit [measured]; the Met Office's 0.25 [read] sits inside.
- Anchor the level at the fitted 2025 value, with its own uncertainty (GAP D1).
- In HDD this is about -96 per decade (CI -135 to -57); 2030 against a 2018 climate is about -115 HDD
  [derived].
- The supplier never sees the slope. It sees the past record and a climatology, as a real supplier does.

**Layer 3 (optional, labelled, default OFF): an unseen-tail layer.**
- For stress only: a CAR(3) temperature model with the fitted coefficients (0.971, -0.297, 0.119),
  seasonal shock sd 1.02-2.06 °C, plus an annual component with sd about 0.35 °C, and log-wind AR(3)
  with DJF correlation +0.53 to temperature. National only, mapped to cells by the source-day pattern of
  the nearest analogue day.
- Its frequency is a curriculum value, like the gas crisis regime. Do not tune it.
- Better evidence for unseen UK winters may exist in the Met Office UNSEEN large-ensemble method
  (Thompson et al. 2017, on rainfall) [not read; GAP D4].

**Fix in the existing engine if it is kept:** AR(1) → AR(3); one season-dependent covariance per
season, not DJF-vs-rest; add the trend; refit on 1980-2025 on one instrument.

**Ranges to carry.**

| Parameter | Central | Range | Tag |
|---|---|---|---|
| Temperature trend | 0.30 °C/decade | 0.17-0.43 | measured |
| HDD trend | -96 /decade | -135 to -57 | measured |
| Temperature AR(3) | 0.971, -0.297, 0.119 | AR(1) 0.78-0.81 | measured |
| Temperature shock sd | 1.02-2.06 °C, peak late Dec | ratio 2.0 | measured |
| Annual low-frequency component | 0.35 °C sd | not bounded | derived |
| Wind anomaly lag-1 / lag-7 | 0.58 / 0.08 | DJF 0.64, JJA 0.55 | measured |
| Wind Weibull k, daily mean, site | 2.3-2.6 | — | measured |
| Temperature-wind correlation | DJF +0.53; JJA -0.25 | SON +0.31; MAM +0.04 | measured |
| Cross-site temp / wind correlation | 0.68-0.96 / 0.41-0.96 | — | measured |

**GAPs.**
- **D1.** Trend level and shape. Linear since 1980 is a choice; acceleration is not tested. UKCP18
  projections for 2026-2035 were not read.
- **D2.** Cell-level wind and cloud before 2016, and the cell store's instrument step in 2017
  (K8 page GAPs 1 and 6). Layer 1 at cell scale needs the 1,248 cells on `era5_seamless` from 1980.
- **D3.** No daily radiation in the long record. `shortwave_radiation_sum` can come through the same
  pinned pipe; until then solar is cloud × clear-sky envelope, a fitted linear attenuation, not a
  clear-sky index distribution.
- **D4.** Tails beyond the record: no published UK return period for a winter colder than 2009-10 or
  1962-63 was read. 1962-63 is outside the pool (starts 1980).
- **D5.** Whether half-year or whole-winter units keep the inter-annual spread: untested.
- **D6.** Supplier forecast error beyond day 3 (weekly, monthly, seasonal NAO skill) is unmeasured.
  Fork E needs it to keep the world as unpredictable as the real one.
- **D7.** Wind trend (-0.04 m/s per decade) may be real stilling or instrument drift; not attributed.
- **D8.** Thornton's non-monotone tail (wind recovering at peak demand) is kept by resampling but was
  not measured here on our record.

### D.7 The measurement scripts (read-only; run from the repo root)

Part 1 is `/tmp/fork_d_measure_seat.py`; parts 2-4 `exec` its loader section from that path.

```python
# Fork D measurement. Read-only. Run from repo root: python3 /tmp/fork_d_measure_seat.py
import csv, gzip, datetime as dt, numpy as np
from scipy import stats
S = ("C1", "C2", "C3", "C4")
rec = {}
for s in S:
    with gzip.open(f"sim/weather_long_record/{s}.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            rec.setdefault(r["date"], {})[s] = (float(r["temperature_mean_c"]), float(r["wind_speed_mean_ms"]), float(r["cloud_cover_pct"]))
days = sorted(d for d in rec if len(rec[d]) == 4)
D = np.array([dt.date.fromisoformat(d) for d in days])
T4 = np.array([[rec[d][s][0] for s in S] for d in days]); W4 = np.array([[rec[d][s][1] for s in S] for d in days]); C4 = np.array([[rec[d][s][2] for s in S] for d in days])
T, W, C = T4.mean(1), W4.mean(1), C4.mean(1)
yr = np.array([d.year for d in D]); mo = np.array([d.month for d in D])
doy = np.array([d.timetuple().tm_yday for d in D]); t = (D - D[0]).astype("timedelta64[D]").astype(float) / 3652.5  # decades
print("days", len(days), days[0], days[-1])
def X(k=2, trend=True):
    w = 2 * np.pi * doy / 365.25
    cols = [np.ones_like(t)] + ([t] if trend else [])
    for j in range(1, k + 1): cols += [np.cos(j * w), np.sin(j * w)]
    return np.column_stack(cols)
def ols(y, A):
    b, *_ = np.linalg.lstsq(A, y, rcond=None); return b, y - A @ b
# 1. trend: annual means, full years 1980-2025 and 1980-2018
for hi in (2018, 2025):
    ys = np.arange(1980, hi + 1); am = np.array([T[yr == y].mean() for y in ys]); hdd = np.array([np.maximum(0, 15.5 - T[yr == y]).sum() for y in ys])
    for name, v in (("annual mean T", am), ("annual HDD", hdd)):
        r = stats.linregress(ys, v); res = v - (r.intercept + r.slope * ys); rho = np.corrcoef(res[:-1], res[1:])[0, 1]
        neff = len(ys) * (1 - rho) / (1 + rho); se = r.stderr * np.sqrt((len(ys) - 2) / max(neff - 2, 1)) if rho > 0 else r.stderr
        print(f"1980-{hi} {name}: slope/decade {10*r.slope:.3f} 95%CI [{10*(r.slope-1.96*se):.3f},{10*(r.slope+1.96*se):.3f}] resid sd {res.std(ddof=2):.3f} lag1 {rho:.2f}")
# 2. seasonal mean + trend in daily model, residual AR order
b, e = ols(T, X(3, True)); print("daily seasonal(3 harm)+trend coef: mean", round(b[0], 2), "trend C/decade", round(b[1], 3), "annual amp", round(np.hypot(b[2], b[3]), 2))
def arfit(e, p):
    Y = e[p:]; A = np.column_stack([e[p - i:len(e) - i] for i in range(1, p + 1)])
    c, *_ = np.linalg.lstsq(A, Y, rcond=None); u = Y - A @ c; n = len(Y)
    return c, u, n * np.log(u.var()) + 2 * p, n * np.log(u.var()) + p * np.log(n)
for p in range(1, 7):
    c, u, aic, bic = arfit(e, p); print(f"AR({p}) coefs {np.round(c,3)} resid sd {u.std():.3f} AIC {aic:.1f} BIC {bic:.1f}")
c3, u3, *_ = arfit(e, 3)
# seasonal volatility: harmonic fit to squared AR(3) residuals (Benth & Saltyte-Benth)
w = 2 * np.pi * doy[3:] / 365.25
A = np.column_stack([np.ones_like(w), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)])
bv, _ = ols(u3 ** 2, A); grid = np.arange(1, 366); wg = 2 * np.pi * grid / 365.25
sig = np.sqrt(np.column_stack([np.ones_like(wg), np.cos(wg), np.sin(wg), np.cos(2 * wg), np.sin(2 * wg)]) @ bv)
print(f"seasonal innovation sd: min {sig.min():.2f} (doy {grid[sig.argmin()]}) max {sig.max():.2f} (doy {grid[sig.argmax()]}) ratio {sig.max()/sig.min():.2f}")
for m in (1, 4, 7, 10): print(" month", m, "innov sd", round(u3[mo[3:] == m].std(), 2), "anom sd", round(e[mo == m].std(), 2))
z = u3 / np.interp(doy[3:], grid, sig)
print(f"standardised innov skew {stats.skew(z):.2f} exkurt {stats.kurtosis(z):.2f}; DJF skew {stats.skew(z[np.isin(mo[3:],[12,1,2])]):.2f}; JJA skew {stats.skew(z[np.isin(mo[3:],[6,7,8])]):.2f}")
print("acf of squared standardised innov lag1..3", [round(np.corrcoef(z[:-k]**2, z[k:]**2)[0, 1], 3) for k in (1, 2, 3)])
# 3. wind
bw, ew = ols(W, X(2, True)); print(f"wind national: mean {W.mean():.2f} trend m/s/decade {bw[1]:.3f} seasonal amp {np.hypot(bw[2], bw[3]):.2f}")
ac = lambda x, k: np.corrcoef(x[:-k], x[k:])[0, 1]
print("wind anomaly acf lag1/2/3/7/14", [round(ac(ew, k), 3) for k in (1, 2, 3, 7, 14)])
for p in (1, 2, 3):
    c, u, aic, bic = arfit(ew, p); print(f" wind AR({p}) {np.round(c,3)} BIC {bic:.1f}")
print("temp anomaly acf lag1/2/3/7/14", [round(ac(e, k), 3) for k in (1, 2, 3, 7, 14)])
for i, s in enumerate(S):
    k, loc, lam = stats.weibull_min.fit(W4[:, i], floc=0); print(f" {s} daily-mean wind Weibull k {k:.2f} lambda {lam:.2f}  skew {stats.skew(W4[:,i]):.2f}")
k, loc, lam = stats.weibull_min.fit(W, floc=0); print(f" national daily-mean wind Weibull k {k:.2f} lambda {lam:.2f}")
# 4. still-cold coupling: corr of temp and wind anomalies by season
for nm, ms in (("DJF", [12, 1, 2]), ("MAM", [3, 4, 5]), ("JJA", [6, 7, 8]), ("SON", [9, 10, 11])):
    m = np.isin(mo, ms); print(f"{nm} corr(Tanom,Wanom) {np.corrcoef(e[m], ew[m])[0,1]:.3f}  spearman {stats.spearmanr(e[m], ew[m])[0]:.3f}")
m = np.isin(mo, [12, 1, 2]); tq = e[m] <= np.quantile(e[m], .1); wq = ew[m] <= np.quantile(ew[m], .1)
print(f"DJF joint lowest-decile lift (cold & still) {(tq & wq).mean()/0.01:.2f}")
cs = np.array([((yr == y) & np.isin(mo, [12, 1, 2]) & (T < 3) & (W < 3)).sum() for y in range(1980, 2026)])
print("cold-still days per calendar year (DJF days of that year) mean", cs.mean().round(1), "max", cs.max(), "in", 1980 + cs.argmax())
# 5. cross-site correlation of anomalies
def site_anoms(M, k=2):
    return np.column_stack([ols(M[:, i], X(k, True))[1] for i in range(4)])
for nm, M in (("temp", T4), ("wind", W4), ("cloud", C4)):
    R = np.corrcoef(site_anoms(M).T); print(nm, "cross-site anomaly corr", np.round(R[np.triu_indices(4, 1)], 3))
bc, ec = ols(C, X(2, True)); print("cloud anomaly acf lag1/7", [round(ac(ec, k), 3) for k in (1, 7)], "cloud trend %/decade", round(bc[1], 2))
# 6. does a fitted CAR(3)+seasonal sd model under-disperse annual HDD? (1980-2018 fit, trend removed)
f = yr <= 2018; bf, ef = ols(T[f], X(3, True)[f]); cf, uf, *_ = arfit(ef, 3)
wf = 2 * np.pi * doy[f][3:] / 365.25; Af = np.column_stack([np.ones_like(wf), np.cos(wf), np.sin(wf), np.cos(2*wf), np.sin(2*wf)]); bvf, _ = ols(uf**2, Af)
sigf = np.sqrt(np.maximum(np.column_stack([np.ones_like(wg), np.cos(wg), np.sin(wg), np.cos(2*wg), np.sin(2*wg)]) @ bvf, 1e-6))
ys = np.arange(1980, 2019); hddo = np.array([np.maximum(0, 15.5 - T[yr == y]).sum() for y in ys]); r = stats.linregress(ys, hddo)
print(f"record 1980-2018 detrended HDD sd {np.std(hddo-(r.intercept+r.slope*ys), ddof=2):.0f}; annual-mean-T detrended sd", round(np.std([T[yr==y].mean() for y in ys] - np.polyval(np.polyfit(ys,[T[yr==y].mean() for y in ys],1),ys), ddof=2),3))
rng = np.random.default_rng(20261210); grid365 = np.arange(1, 366); w365 = 2*np.pi*grid365/365.25
mean2018 = np.column_stack([np.ones(365), np.full(365, (dt.date(2018,7,1)-D[0]).days/3652.5)] + [g(j*w365) for j in (1,2,3) for g in (np.cos, np.sin)]) @ bf
hs, ams, runs = [], [], []
x = np.zeros(3)
for _ in range(400):
    yv = np.empty(365)
    for i in range(365):
        nx = cf @ x + sigf[i] * rng.standard_normal(); x = np.r_[nx, x[:2]]; yv[i] = mean2018[i] + nx
    hs.append(np.maximum(0, 15.5 - yv).sum()); ams.append(yv.mean())
print(f"CAR(3) sim: annual HDD sd {np.std(hs):.0f}  annual-mean-T sd {np.std(ams):.3f} (n=400 years)")
```

```python
# Fork D, part 2: where the CAR(3) under-dispersion lives. Read-only, run from repo root after part 1's loaders.
exec(open("/tmp/fork_d_measure_seat.py").read().split("# 1. trend")[0])
from scipy import stats
def arfit(e, p):
    Y = e[p:]; A = np.column_stack([e[p - i:len(e) - i] for i in range(1, p + 1)])
    c, *_ = np.linalg.lstsq(A, Y, rcond=None); u = Y - A @ c; return c, u
b, e = ols(T, X(3, True)); c3, u3, *_ = arfit(e, 3)
ac = lambda x, k: np.corrcoef(x[:-k], x[k:])[0, 1]
print("temp anomaly acf lag 21/30/45/60/90", [round(ac(e, k), 3) for k in (21, 30, 45, 60, 90)])
# AR(3) implied acf at the same lags
import itertools
def ar_acf(c, n):
    x = np.zeros(200000); rng = np.random.default_rng(1)
    for i in range(3, len(x)): x[i] = c @ x[i-3:i][::-1] + rng.standard_normal()
    return [round(ac(x[1000:], k), 3) for k in n]
print("AR(3) implied acf", ar_acf(c3, (7, 14, 21, 30, 45, 60, 90)))
# monthly-mean anomaly: observed sd vs AR(3) implied
mk = yr * 100 + mo; um = np.unique(mk); mm = np.array([e[mk == k].mean() for k in um]); mmo = um % 100
print("monthly mean anomaly sd by month (record)", {m: round(mm[mmo == m].std(), 2) for m in (1, 4, 7, 10)})
print("monthly mean anomaly lag-1 acf", round(ac(mm, 1), 3))
# winter (DJF) mean anomaly sd, record
wy = np.where(mo == 12, yr + 1, yr); wm = np.array([e[(wy == y) & np.isin(mo, [12, 1, 2])].mean() for y in range(1981, 2026)])
print("DJF-mean anomaly sd record", round(wm.std(ddof=1), 3), "n", len(wm))
# sd CI for record detrended HDD sd 173 on n-2=37 df
df = 37; s = 173.3
print("95% CI of record HDD sd", round(s*np.sqrt(df/stats.chi2.ppf(.975, df))), round(s*np.sqrt(df/stats.chi2.ppf(.025, df))))
# 2016-2025 AR(1) phi as in weather_engine (2 harmonics, no trend)
f = yr >= 2016; bb, ee = ols(T[f], X(2, False)[f]); print("AR(1) phi 2016-2025 (engine's form)", round(ac(ee, 1), 3), " 1980-2025:", round(ac(ols(T, X(2, False))[1], 1), 3))
# wind: winter vs summer persistence and the share of national low-wind days
m = np.isin(mo, [12, 1, 2]); bw, ew = ols(W, X(2, True))
print("wind lag1 DJF", round(np.corrcoef(ew[:-1][m[:-1]], ew[1:][m[:-1]])[0, 1], 3), "JJA", round(np.corrcoef(ew[:-1][np.isin(mo, [6,7,8])[:-1]], ew[1:][np.isin(mo, [6,7,8])[:-1]])[0, 1], 3))
# wind run lengths: national daily mean below its own 10th percentile; mean and max run length vs iid
lw = W < np.quantile(W, .1); runs = []; r = 0
for v in lw:
    if v: r += 1
    elif r: runs.append(r); r = 0
runs = np.array(runs); print("low-wind (<p10) runs: n", len(runs), "mean len", round(runs.mean(), 2), "max", runs.max(), "share >=3 days", round((runs >= 3).mean(), 3))
# transformed-Gaussian check: Box-Cox/ sqrt of wind anomaly skew
for nm, v in (("raw", W), ("sqrt", np.sqrt(W)), ("log", np.log(W))): print(" wind", nm, "skew", round(stats.skew(v), 2))
```

```python
# Fork D, part 3: DJF-mean and January-mean anomaly sd under the CAR(3)+seasonal-sd fit (1980-2025), vs record.
exec(open("/tmp/fork_d_measure_seat2.py").read().split("ac = lambda")[0])
wg = 2*np.pi*np.arange(1, 366)/365.25; w = 2*np.pi*doy[3:]/365.25
A = np.column_stack([np.ones_like(w), np.cos(w), np.sin(w), np.cos(2*w), np.sin(2*w)]); bv, _ = ols(u3**2, A)
sig = np.sqrt(np.column_stack([np.ones_like(wg), np.cos(wg), np.sin(wg), np.cos(2*wg), np.sin(2*wg)]) @ bv)
rng = np.random.default_rng(7); n = 365*600; x = np.zeros(n); z = rng.standard_normal(n)
for i in range(3, n): x[i] = c3 @ x[i-3:i][::-1] + sig[i % 365]*z[i]
x = x[365:].reshape(-1, 365); djf = np.concatenate([x[:-1, 334:], x[1:, :59]], 1).mean(1)
print("sim DJF-mean anomaly sd", round(djf.std(), 3), " sim Jan-mean sd", round(x[:, :31].mean(1).std(), 3), " sim annual-mean sd", round(x.mean(1).std(), 3))
```

```python
# Fork D, part 4: annual HDD dispersion under (a) whole-year resampling and (b) 7-14 day calendar-block resampling,
# both from the 1980-2018 record detrended to 2018 (temperature shifted by the fitted daily trend). Read-only.
exec(open("/tmp/fork_d_measure_seat.py").read().split("# 1. trend")[0])
f = yr <= 2018; b, _ = ols(T[f], X(3, True)[f]); t18 = (dt.date(2018, 7, 1) - D[0]).days / 3652.5
Td = T + b[1] * (t18 - t)            # each day moved to the 2018 climate
keep = f & ~((mo == 2) & (np.array([d.day for d in D]) == 29))
Tk, yk = Td[keep], yr[keep]; ys = np.arange(1980, 2019); Y = np.array([Tk[yk == y] for y in ys])  # 39 x 365
hdd = lambda v: np.maximum(0, 15.5 - v).sum()
print("whole-year pool: HDD sd", round(np.std([hdd(v) for v in Y], ddof=1)), " mean", round(np.mean([hdd(v) for v in Y])))
rng = np.random.default_rng(11); out = []
for _ in range(2000):
    v = np.empty(365); i = 0
    while i < 365:
        n = min(int(rng.integers(7, 15)), 365 - i); y = rng.integers(len(ys)); s = int(np.clip(i + rng.integers(-15, 16), 0, 365 - n))
        v[i:i + n] = Y[y, s:s + n]; i += n
    out.append(hdd(v))
print("7-14 day block pool: HDD sd", round(np.std(out)), " mean", round(np.mean(out)))
```

### D.8 Sources

Read on 10 Dec 2026:
- Alaton, Djehiche & Stillberger (2002), *On modelling and pricing weather derivatives*, Applied
  Mathematical Finance 9(1), 1-20; KTH working paper: https://math.kth.se/matstat/fofu/reports/weather.pdf
- Campbell & Diebold (2005), *Weather forecasting for weather derivatives*, JASA 100, 6-16; working
  paper: https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2014/04/0219.pdf
- Benth & Šaltytė-Benth (2007), Quantitative Finance 7(5), 553-561, abstract:
  https://ideas.repec.org/a/taf/quantf/v7y2007i5p553-561.html
- Šaltytė Benth & Benth (2010), J. Applied Statistics 37(6), 893-909, abstract:
  https://ideas.repec.org/a/taf/japsta/v37y2010i6p893-909.html
- Thornton, Scaife, Hoskins & Brayshaw (2017), Environ. Res. Lett. 12, 064017:
  https://iopscience.iop.org/article/10.1088/1748-9326/aa69c6
- Bright, Smith, Taylor & Crook (2015), Solar Energy 115, 229-242:
  https://eprints.whiterose.ac.uk/84600/
- Met Office, State of the UK Climate 2024 press release (2025):
  https://metoffice.gov.uk/about-us/news-and-media/media-centre/weather-and-climate-news/2025/annual-climate-stocktake-shows-weather-records-and-extremes-now-the-norm-in-uk-climate

Read on 9 Dec by the K8 page, cited through it: NESO, *Resource Adequacy in the 2030s: Modelling
Approach* (34 weather years, 1984-2018).

Seen only in search summaries, so not claims: Benth, Šaltytė-Benth & Koekebakker (2007), Scand. J.
Statistics 34(4) (CAR(3) for Stockholm); Brown, Katz & Murphy (1984), J. Climate Appl. Meteorol. 23,
1184-1195; Wilks & Wilby (1999); ERAA 2023's 35 climate years; Thompson et al. (2017) UNSEEN.

## E. Data, products, hidden variability and validation

*Fork E, 10 Dec 2026. Read-only. Tags: **[read]** the source text was read (here, or by the repo page named);
**[snippet]** seen only in a search summary, so not a claim; **[measured]** computed here from files the world
reads, script in E.6; **[derived]** arithmetic on figures above. "Calm" means the 2021-07-01 to 2023-06-30
crisis is excluded, as the director ruled. Where a value uses the crisis, it says so.*

### E.1 What the existing pages establish, and what they leave open

| Page | Establishes | Leaves open |
|---|---|---|
| `WEATHER_FORECAST_ERROR_BY_HORIZON.md` | Working Elexon endpoints for wind and demand forecasts. Day-ahead demand error is small: MAE 1.7-4.2% of mean demand, sd of error 590-1,430 MW, no clean growth with horizon over 0-48 h. Wind error sd is close to flat at 1,570-2,023 MW over 0-73 h. | Two weeks of data only. Wind is confounded: WINDFOR includes embedded wind and FUELINST does not, so the raw bias (+250 to +1,918 MW) is a scope gap, not skill. Demand forecasts stop at about 30 h. No temperature forecast error, and nothing past 73 h. |
| `the_worlds_synthetic_forward_against_the_published_forward_2021_2025_2026-11-16.md` | The world's synthetic forward (EWMA of spot plus a fixed premium) has no term structure. It is unbiased over the whole record (median ratio 1.00 for power, 1.04 for gas) but runs 1.65x to 0.51x the published price in the crisis. A world hedge now executes at Ofgem's published 12-month price where one exists (2021-02 to 2026-06). | No anchor for other tenors or for peak. The gas input is monthly. Before 2021 the synthetic model stays, and its error there is only the calm-year range (0.94-1.05). |
| `generating_weather_and_price_years_and_backtesting_them_2026-12-09.md` | The validation design: coverage of each held-out year inside the 5-95 band of draws, pre-registered. The depth of the record: weather 1980-2025 at four sites; daily SAP from 2018; FRED monthly gas is a spot price only from 2010. The HDD-gas coupling is 0.17-0.42 by regime. | No published pass criteria for energy-year generators (its GAP 4). No NBP mean-reversion or jump parameters (GAP 5). No base rate for supply crises (GAP 3). Daily gas before 2018 (GAP 2). |
| `eu_uk_ets_carbon_price_series_2026-08-03.md` | EUA annual auction VWAP 2016-2024 from EEX's own files (EUR 5.26 to 83.24). The UK ETS "civil penalty" price is a forward observed the year before, not a spot price. ECB EUR/GBP. | No daily or weekly carbon series was stored. No UK ETS secondary price. The one-year lag is left as a design question. |
| `uk_power_forward_curves_2016_2025.md` | The product list (DA, weekend, week, month, quarter, season, year; baseload and peak). A qualitative account of crisis backwardation. | Its contango table has no source and is withdrawn (correction of 9 Dec). The vol-by-tenor table ("~12% month-ahead ... 22-30% 2-year") carries no source either and should be read as a GAP. No forward data before 2021. |
| `how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md` | What SAP is and is not: a within-day OCM price, not the day-ahead NBP a supplier buys at. Each driver's mechanism. SAP's response to temperature is -0.24 to -1.15%/°C in calm years and about -3%/°C in tight ones. The winter-to-rest vol ratio in SAP is not stable (0.52-1.36). | Daily NBP-TTF basis, the summer-winter spread series, JKM, daily Norwegian and IUK/BBL flows, and SAP before 2018. |
| Prereg and result of 10 Dec (`SEAT_PREREG_...` and `SEAT_RESULT_...BACKTEST_FAILS...`) | The 2018-fitted generator fails. Weather misses warm in 5 of 7 years, which the record's trend explains. Gas shape (G3, G6, G7) fails in calm years too, because the pool is one year. A no-change log random walk puts 2022's annual SAP mean at its 98.6th percentile. A uniform draw inside BEIS's 2018 band covered 2 of 7 years. | **The lesson for this section:** with n = 7 years, a 5-of-7 coverage rule rejects only a badly wrong generator (true coverage 0.6 still passes 42% of the time). Power was not graded at all. |

### E.2 Data: what we hold, the longest lawful source, and the gaps

"Repo" means committed. "Cache" means `sim.cache_store.CACHE_DIR` (`/home/rich/synthetic-enterprise/sim/cache`).
That directory is gitignored, so it exists on this machine only. All of this is world-side data (W6). None of it may
become a runtime input that `company/` or `saas/` reads, except through the seam as an observable.

| Series | What we hold, where | Span, granularity | Longest lawful public source (licence) | GAP |
|---|---|---|---|---|
| **NBP day-ahead** | Nothing. | - | Ofgem WMI publishes a monthly average of day-ahead. Its page says "not intended for ... commercial purposes" and carves third-party data out of the OGL [read, 9 Dec page §5]. ICE/Heren/Argus are paywalled. | **GAP: no daily NBP day-ahead at any span.** The SAP-to-day-ahead gap on stress days is unmeasured. |
| **NBP month-ahead and forwards** | `sim/data/ofgem_forward_weekly_gas.csv`. A weekly volume-weighted basket of the cap's quarterly contracts in p/therm, with no delivery axis. | 2021-02-01 to 2026-06-29, 283 weeks | Ofgem WMI, from broker data. **Licence tension:** the same WMI page's terms are why the 9 Dec page refused the monthly day-ahead series, yet this weekly series is committed. This needs a ruling, not this fork. | **GAP:** month-ahead, quarter, season and year by tenor; anything before 2021. |
| **Daily SAP** | `sim/gas_data/sap_daily.csv` (£/MWh). | 2018-01-01 to 2025-12-31, 2,922 days | ONS real-time indicators republish NGT SAP under OGL v3 [read, `docs/data-sources/gas-nbp.md`]. NGT MIPI holds SAP before 2018 behind a login. | **GAP:** daily SAP before 2018. |
| **Monthly gas proxy** | `sim/gas_data/nbp_sap.csv` (FRED PNGASEUUSDM spread flat over days, fixed FX) and `sim/gas_data/fred_long_record/` (series plus EXUSUK, sha256). | 2015-10 to 2025-06 (flat daily). Long record 1992-01 to 2026-10, monthly. | FRED/IMF, "Reprinted with permission" [read, 9 Dec page]. | Before 2010 it is a quarterly, oil-indexed level, not a spot price [measured, 9 Dec page]. The 2005-06 NBP episodes are not in it. |
| **TTF (cross-check)** | Only the IMF monthly series, which is TTF-based from 2010. | Monthly | Daily TTF is on ICE Endex (paywalled). EEX's terms are an internal-use licence and need a separate licence to redistribute [snippet]. | **GAP:** daily TTF, and so a daily NBP-TTF basis. |
| **GB power day-ahead or market index** | Cache `elexon_mid_full.json`: Elexon MID, APX half-hourly price and volume. The N2EX rows are zeros. | 2016-09-12 to 2020-12-31, half-hourly | Elexon Insights MID dataset, free to download. The licence wording conflicts: the BMRS Data Licence against Elexon's disclaimer page "commercial use prohibited" [snippet]. **Not read; check before any use beyond the world's record.** | **GAP: MID from 2021 onward is not cached** (it is downloadable). N2EX/EPEX day-ahead auction results are paywalled. |
| **GB system price (SSP/SBP)** | Cache `elexon_ssp_full.json` plus `elexon_ssp_live_rolling.json`, and the daily summary `elexon_ssp_daily.json`. | 2015-11-07 to 2026-12-09, half-hourly | Elexon Insights (licence as above). | It is an imbalance price, not a traded spot price. Its spikes and negatives run above day-ahead's. **The world uses it as "spot", and that should be said beside every fact measured on it.** |
| **GB power forwards** | `sim/data/ofgem_forward_weekly_electricity.csv` (£/MWh), and the delivery-start assignment in `docs/market_research/ofgem_forward_weekly_with_delivery_start_2021_2026.json`. | 2021-02-01 to 2026-06-29, weekly | Ofgem WMI (the same tension). ICE/EEX settlement curves are paywalled. | **GAP:** curves by tenor, peak, and all of 2016-2020. So the Samuelson effect can be measured only at two points (E.4, F5). |
| **UK ETS** | `docs/market_research/uk_ets_allowance_auction_clearing_prices_2021_2025.json`: 116 primary auctions. The annual civil-penalty prices are in the 3 Aug page. | 2021-05-19 to 2025-12-10, fortnightly | UK ETS Authority reports on gov.uk (OGL) [read, by the page that built the file]. | **GAP:** daily secondary UKA (ICE, paywalled). |
| **EU ETS (proxy before 2021)** | Annual VWAP 2016-2024 only, as a table in the 3 Aug page. The daily EEX auction archive (2012-2025) was fetched in August but not stored. | Annual | EEX primary auction reports, 2012 onward, as a free download. Their terms were not read. Before 2012: EEA charts of 2005-2008 OTC closes [snippet]. Phase I allowances (2005-07) were not bankable, so their collapse is not a proxy for later years [not read here; general knowledge, to verify]. | **GAP:** daily EUA before 2021 in the repo. Daily 2005-2011 has no located open source. Carbon Price Support is a flat £18 in the world. |
| **Weather** | `sim/weather_long_record/C1-C4.csv.gz`: four sites, `era5_seamless`, sha256-pinned. `sim/weather_world/daily.csv.gz`: 1,248 cells. HadUK-Grid daily temperature off-repo under `~/.cache`. | Four sites 1980-2025 daily. Cells 2016-2025 daily, but two instruments (ERA5 for 2016, IFS from 2017). HadUK winters from 1991. | ERA5 runs from 1940 on the Copernicus CDS, under CC BY 4.0 per a secondary source [snippet]. ECMWF says agreement is "much better from the mid- to late-1940s" [snippet]. Open-Meteo is CC BY 4.0 [read, 9 Dec page]. Its archive reached 1980 when checked by request. The CDS needs an account, a real-world sign-up that is not ours to make. | **GAP:** 1940-1979 at any site. Cell wind and cloud before 2016. Temperature forecast error by horizon. |
| **Wind and solar outturn** | Cache `elexon_agws_full.json` (transmission wind onshore and offshore, plus solar). `elexon_fuelhh_*`. `neso_embedded_generation.json`. `neso_historic_generation_mix.csv`. | AGWS 2016-03-01 to 2025-06-08. FUELHH 2016-01 to 2025-12. Embedded 2016-2025. Generation mix 2009-01 to 2026-10. All half-hourly. | NESO Open Data Licence, based on OGL v3 and set per dataset [snippet]. Elexon as above. | **GAP:** wind forecast error past two sampled weeks, on a like-for-like scope. |
| **Demand forecast and outturn** | Cache `elexon_demand_full.json` (INDO/ITSDO outturn), and the two-week error CSVs in `docs/market_research/`. | Outturn 2016-03 onward. Forecast error 2 weeks. | Elexon NDF/TSDF history endpoint [read, forecast-error page]. | **GAP:** a multi-year demand forecast error series. |

### E.3 Hidden variability on the wall

**The principle.** The world draws its future. The supplier never sees that draw. It sees only what a real
supplier sees on the day: history to date, the forward prices published to date, and forecasts with real-sized errors.
A world that the supplier can predict better than a real supplier could predict GB is a defect. It would flatter
every hedge and every fixed tariff.

**What stays world-side, and what crosses.**

| World-side only (latent) | Crosses the seam (observable, bounded at as-of) |
|---|---|
| The true long-run level of gas and carbon (the slow factor), and its drift. | Realised spot history to the day before as-of: SAP, the day-ahead or market index, and system prices. |
| The short-term deviation (the fast factor) and every daily shock. | Published forward prices as of the last publication a trader could read: weekly, a row read from the Monday after its week, as now. |
| The regime state (calm, tight, and crisis when switched on), and its transition draws. | Weather observed to date, and a weather forecast whose error grows with horizon to climatology. |
| Jump times and sizes. Outages. Each future weather day. | Published fundamentals at their real publication lag, such as DUKES and storage. |
| The true risk premium, and the market's own estimation error. | Carbon auction results on their auction dates. |

**How the world's forward must be built.** F(t,T) = the market's expected spot for T, given the market's information
at t, plus a risk premium π(t,T). Two rules follow.

1. **The forward never reads the world's realised path after t.** It may read the world's latent state at t, but
   only through a noisy estimate of it. The "market" filters the same observables the supplier has, plus a private
   signal. That signal's noise is set so that the world's forward error matches the record (rule 3). If the forward
   used the true latent state, it would reveal the long-run level exactly. The supplier could then read the world's
   future level off the forward, which no real forward allows.
2. **The premium is a stated belief with a range, not a fitted plug.** The record gives a range only. Over calm
   trade weeks, log(realised/forward) for 12-month power averaged -0.05, and gas -0.11 (E.4, F10). Both are weakly
   identified, and power's realised side is SSP, not the day-ahead, so this is not yet a premium estimate.
3. **The forward's error must be as large as the real one.** Measured on calm trade weeks: sd of
   log(realised 12-month mean / 12-month forward) is **0.24 for power and 0.24 for gas**. In the crisis it is 0.64
   and 0.67 [measured]. The windows overlap, so a calm sample holds about 2.5 independent years for power and
   about 1.5 for gas [derived]. Treat 0.24 as an order of magnitude with a wide band.

**The control that cannot be argued with.** Re-draw every world shock after t with a different seed. The forward
strip, the forecasts and every observable at t must be bit-identical. One leg, keyed to the property: "nothing
observable at t depends on the draw after t". It can fail, and it is cheap. Assert also that the re-draw changes
the realised path. Otherwise the control passes on a world with no randomness.

**The too-predictable test.** Fit the supplier's best plain forecaster on world observables only: the company's own
engine, and a no-change benchmark. Then score it on the world's realised path. Grade the world's error against
the record's for the same forecaster on the same horizons. Weather forecasts are graded against
`WEATHER_FORECAST_ERROR_BY_HORIZON.md`: day-ahead demand MAE of about 2-4% of mean demand, and wind error sd of about
1.6-2.0 GW over 0-73 h, once the scope bias is removed. Both have n of two weeks, so that page's longer pull comes
first. Beyond about two weeks, skill must decay to climatology. The horizon where it does is a GAP (no source read).

**How the seam exposes forwards and forecasts today** [read from code, 10 Dec]:

1. **No leak found in the live callers.** `LiveSimInterface.get_forward_price` calls
   `CompanyTariffEngine.get_forward_price`, which uses spot records strictly before the date it is given. Its callers
   pass the decision day: `notice_date` in `company/pricing/renewal_desk.py`, the in-market day in
   `simulation/live_population.py` (the first-term quote), `mark_date` in `company/risk/counterparty_collateral_desk.py`,
   and `as_of_date` in `company/pricing/tariff_comparison.py`.
2. **A latent hazard:** the parameter is named `delivery_date` but works as the information cutoff. A caller that
   passes a real future delivery start would leak the spot between the decision and that start. It should be
   renamed `as_of`, or asserted to be no later than the decision clock.
   *Fixed 10 Dec: renamed `as_of` through `SimInterface`, its stub, live and recorded forms, and
   `CompanyTariffEngine.get_forward_price`. Every caller passed it positionally, so no call site changed.*
3. **`monthly_wholesale_prices(fuel)` has no as-of** and returns the whole history. Its only consumer found is the
   retrospective `company/analytics/forward_clv.py` backtest, so it is latent, not live.
   *Fixed 10 Dec: `as_of` is now a required keyword, and only months that ended before it are returned.
   Control: `tests/company/interfaces/test_monthly_wholesale_prices_stop_at_the_decision_day.py`.*
4. **The company's price history is hard-coded to the record.** `_load_price_records` reads 2015-11-07 to
   2025-06-07 of the real series. In a generated year the company would see no world spot at all. A stochastic world
   needs one seam method that publishes the world's realised spot, bounded at as-of (the `PointInTimeView` /
   `MarketDataPort(as_of=...)` pattern already exists).
5. **The published forward is clean in time.** `sim.forward_curve.published_forward_knowable_by` bisects on the
   knowable date. But it ends 2026-06-29, and nothing generates a published forward for a synthetic year.
6. **The world's synthetic forward (`generate_forward_price`) does not leak the future,** but it holds no market
   expectation either. It is an EWMA of past spot. A supplier can reproduce it exactly from history, so it
   carries none of the information a real forward does (for example, summer 2022's pricing of the coming winter).
7. **No weather forecast crosses the seam.** `company/interfaces/` has no weather-forecast read, and
   `point_in_time_view.py` names weather as "left for" later. Today the supplier has less weather skill than a real
   one, which buys forecasts. When a forecast is added, it must carry the error in point 3 above.

### E.4 Validation

**Design: rolling-origin, not one cutoff.** Origins at each 1 January and 1 July from 2019 to 2025. Each fit uses
data before its origin only, with the crisis window removed from every fit. Horizons of 1 month, 3 months and
12 months. Score every origin. Report crisis origins (those whose horizon touches Jul 2021-Jun 2023) separately and
label them. With the crisis regime OFF, the generator is expected to miss them. That is recorded as expected, not
scored as a failure. Overlapping horizons make origins dependent, so read a count of origins as a description,
not as n.

**Scoring.**
- **PIT histograms** per series and horizon: is the realised value's rank among the draws uniform? Check for a U shape
  (too narrow), a hump (too wide) and slope (bias).
- **CRPS** (Gneiting & Raftery 2007, *JASA* 102; named, not read here), averaged over origins and reported as skill
  against two benchmarks. The first is a no-change log random walk with the record's own vol. The second is
  climatology (calm-record draws for the same calendar window). A generator that does not beat both has no skill to
  claim.
- **Energy score** (Gneiting et al. 2008) and **variogram score** (Scheuerer & Hamill 2015) on joint paths of gas,
  power, carbon and temperature (named, not read here). The variogram score is the one that sees the dependence
  structure; the energy score is weak on it.

**The stylised-facts checklist, measured on the record** [measured, E.6]. Daily facts use log changes between
consecutive days with both days outside the crisis. "SSP" is the daily mean system price (2015-11 to 2026-12). "MID"
is APX daily (2016-09 to 2020-12), closer to a traded spot price.

| # | Fact | Statistic, how measured | Gas SAP (calm) | Power SSP (calm) | Power MID 2016-20 |
|---|---|---|---|---|---|
| F1 | Volatility by time scale | sd of k-day log change; variance ratio VR(k) = Var(k)/(k·Var(1)). VR below 1 is mean reversion. | sd 0.060 / 0.13 / 0.21 / 0.36 / 0.65 at 1/7/30/91/365 d. VR 0.72 / 0.40 / 0.39 / 0.32 | sd 0.41 / 0.49 / 0.53 / 0.54 / 0.64. VR 0.21 / 0.056 / 0.019 / 0.007 | sd 0.20 / 0.23 / 0.26 / 0.30 / 0.40. VR 0.19 / 0.057 / 0.025 / 0.011 |
| F2 | Fat tails | excess kurtosis; the robust ratio (q99-q01)/(q75-q25), which is 3.45 for a Gaussian; P(\|r\| > 3 sd), which is 0.27% for a Gaussian | kurtosis 135.6, but **5.9 without 19 days around the Beast from the East**. Ratio 6.77 (6.64 without them). P = 1.00% | kurtosis 22.5; ratio 7.67 (7.44 on the series to 2025-06 only); P = 1.87% | kurtosis 10.4; ratio 8.04; P = 2.50% |
| F3 | Mean-reversion half-life, two factors | Fast factor: AR(1) of the log daily price less its calendar-month mean. Slow factor: AR(1) of monthly log means. | fast 2.7 days (φ 0.772); slow 19 months (φ 0.965, n = 70) | fast 0.6 days; slow 12 months (n = 108) | fast 0.6 days; slow 7 months (n = 51) |
| F4 | Volatility clustering | ACF of r² and of \|r\| at lags 1, 5 and 20 | r²: 0.14, 0.03, 0.00. \|r\|: 0.38, 0.15, 0.07 | r²: 0.47, 0.04, 0.03. \|r\|: 0.44, 0.09, 0.06. Lag-1 return ACF is -0.35: spike-and-revert plus the weekly cycle | r²: 0.37, 0.02, 0.04. \|r\|: 0.40, 0.09, 0.08 |
| F5 | Samuelson effect (two points only) | sd of the weekly log change of the 12-month forward over that of weekly-mean spot | 0.78 post-crisis; 0.54 in the crisis | 0.20 post-crisis; 0.37 in the crisis | - |
| F6 | Seasonal volatility | daily-return sd, Oct-Mar over Apr-Sep | 1.48 | **0.72: power is more volatile in summer** | 0.76 |
| F7 | Spikes and negatives | Power: share of half-hours below 0, above 3x the month's median, and above £500. Gas: days above 1.5x the month's median. | Days above 1.5x: 4 (2018), 0, 0, 4 (2021), 29 (2022), 0, 0, 0 | Negative: 0.4-0.8% in 2016-19, 1.9% in 2020, 4.9 / 6.1 / 6.4% in 2023-25. 3x spikes: 5.9% (2016) falling to 0.1-0.25% (2023-26). Above £500: under 0.1% in calm years, 2.66% in 2022 | - |
| F8 | Dependence by regime | gas-power daily and weekly log change, and weekly log level; wind-power daily anomaly (each minus its centred 31-day mean); UKA-gas and UKA-power fortnightly log change between auctions | gas-power daily Δ: pre +0.23, crisis +0.40, post +0.08. Weekly Δ: +0.56 / +0.72 / +0.25. Weekly level: +0.90 / +0.91 / +0.60. UKA-gas: crisis -0.03, post +0.36 (n = 50, 62) | wind-power: pre -0.24, crisis -0.35, post -0.47. UKA-power: +0.11, +0.03. UKA annualised vol about 0.48-0.50 | HDD-gas winter anomaly 0.37 (2018), 0.17 (2019-21), 0.42 (2022), 0.31 (2023-25) [9 Dec page] |
| F9 | Weather | daily temperature anomaly against the 1980-2018 day-of-year mean (four sites): ACF; sd by season; trend | - | - | ACF 0.81 / 0.45 / 0.21 at lags 1/3/7. sd 3.21 °C in Dec-Feb, 2.12 °C in Jun-Aug. Trend +0.30 °C per decade, 1980-2025. Inter-annual HDD sd 173, detrended 1980-2018 [10 Dec result] |
| F10 | Forward error | log(realised mean over the next 365 days / 12-month forward readable that week) | calm: mean -0.11, sd 0.24, median \|error\| 13% (n = 80 weeks, overlapping). Crisis: sd 0.67 | calm: mean -0.05, sd 0.24, median 10% (n = 129). Crisis: sd 0.64 | - |

**What the table says, in short.**
- Gas and power are different animals. Power's fast factor dies in about half a day, and its VR falls to 0.007 at a
  year: almost all of its daily variance is noise around a slow level. Gas keeps a third of its daily variance at a
  year (VR 0.32). A single-factor model cannot do both.
- The slow factor's half-life (7-19 months) rests on 51-108 monthly points. It cannot be told from a random walk on
  this sample. That is a reason to model it as a slow factor with a stated range, not to fit a number.
- Gas fat tails are one event. Kurtosis falls from 136 to 6 when 19 Beast-from-the-East days leave. **Grade tails with
  the quantile ratio, never kurtosis:** the ratio barely moves (6.77 to 6.64), and kurtosis is set by a handful of days.
- Dependence changes with regime. After the crisis, power partly decoupled from gas (weekly level r falls from 0.90
  to 0.60) and coupled more to wind (-0.24 to -0.47). Negative prices rose from under 1% to 6% of half-hours. This
  is the fleet, not the weather. A generator must produce it through its wind fleet, not as a constant rate.
- Calm is not one regime. Gas's annualised daily vol is 1.39 before the crisis and 0.68 after [measured]. Excluding
  the crisis does not leave a stationary record.

**Pass rules, stated before any run.**

The 10 Dec lesson is that coverage of n = 7 years has almost no power. Daily facts have power, so they carry the
gate. The rule matches like with like:

1. **Same-length comparison.** For each fact, generate M = 1,000 world paths over exactly the calendar span of the
   calm record that fact was measured on (gas: 2018-01 to 2021-06 plus 2023-07 to 2025-12; power on the same spans,
   with the world's fleet of those years). Compute the statistic on each path the same way. The record value passes if
   it lies inside the generated 2.5-97.5 percentile band. Generated paths of the same length carry the same sampling
   noise and autocorrelation as the record, so no effective-n correction is needed.
2. **Core facts must all pass:** F1 VR at 30 and 365 days (both fuels); F2 quantile ratio (both fuels); F3 fast
   half-life (both fuels); F4 \|r\| ACF at lag 5 (both fuels); F8 gas-power weekly-level correlation and the wind-power
   correlation, by regime; F9 temperature ACF at lag 1 and the trend; F10 sd of forward error (both fuels).
   That is 15 tests. At 5% false-fail each, independent, all pass with probability about 46% for a correct
   generator [derived]. So the core rule is: **at most one core miss, and none outside the 0.5-99.5 band**. This
   is about 83% for a correct generator, before allowing for the tests being correlated [derived: binomial].
3. **Secondary facts are reported, not gated:** F2 kurtosis, F4 r² ACF, F5, F6, F7, the F3 slow half-life, and the
   F8 carbon rows (n = 50-62, too few). A secondary miss is a finding with its side.
4. **F7 is graded by year against the world's fleet.** The year-by-year negative-price share must be inside the band
   in at least 5 of 7 years 2019-2025. The same 5-of-7 rule as 10 Dec, so it can only reject a badly wrong fleet
   response. Said so here, before the run.
5. **The leak control (E.3) and the "can it be taken" control** must both pass before any fact is graded:
   observables at t are identical under a post-t re-draw, and the re-draw does change the path.
6. **Rolling-origin CRPS skill** must be positive against the no-change benchmark at 1 and 3 months. At 12 months it
   is reported only, because the calm sample holds about two independent years.
7. **Too predictable fails as surely as too wild.** If the world's F10 sd is below the band's 2.5th percentile, the
   world fails. This is the director's hidden variability, as a test.

**What cannot be measured now (GAP).** The Samuelson curve by tenor (no delivery axis; F5 has two points). Peak and
off-peak. The NBP day-ahead against SAP. Daily TTF basis. Daily carbon before 2021 and its dependence on power.
Power day-ahead after 2020 (MID 2021+ not cached). Temperature forecast error by horizon. A multi-year demand and
wind forecast error. Every one of these is a fact a real supplier faces, so each stays on this list until it is
measured or ruled out.

### E.5 Caveats on the measurements

- **SSP is an imbalance price.** Its spikes, negatives and daily vol overstate a day-ahead price. MID (2016-20) runs
  at half SSP's daily sd (0.20 against 0.41). The world settles on SSP, so the facts are right for the world as built.
  They are not the facts of the price a supplier buys forward at.
- **SAP is within-day.** Its 2022 annual mean is £71.2, against the IMF/TTF proxy's £100.3.
- **The forward realised side mixes instruments:** a broker forward basket against the SSP or SAP mean. Part of the
  -5% and -11% calm "bias" may be basis, not premium. **I cannot yet say** which.
- **The crisis edges are the director's:** Jul 2021-Jun 2023. Moving them a quarter would move F1 and F10.

### E.6 The measurement script (read-only; run from the repo root, about 8 s)

```python
"""Fork E stylised facts. Read-only; run from the repo root. Crisis = 2021-07-01..2023-06-30."""
import csv, gzip, json, math, sys, statistics as st, collections, datetime as dt
sys.path.insert(0, ".")
from sim.cache_store import CACHE_DIR
C0, C1 = "2021-07-01", "2023-06-30"; D = dt.date.fromisoformat
crisis = lambda d: C0 <= d <= C1
era = lambda d: "pre" if d < C0 else ("crisis" if d <= C1 else "post")
gas = {r["settlementDate"]: float(r["systemAveragePrice"]) for r in csv.DictReader(open("sim/gas_data/sap_daily.csv"))}
hh = collections.defaultdict(list)
for f in ("elexon_ssp_full.json", "elexon_ssp_live_rolling.json"):
    for r in json.load(open(CACHE_DIR / f)): hh[r["settlementDate"]].append(r["systemSellPrice"])
ssp = {d: sum(v) / len(v) for d, v in hh.items() if len(v) >= 46}
mid = collections.defaultdict(list)
for r in json.load(open(CACHE_DIR / "elexon_mid_full.json")):
    if r["dataProvider"] == "APXMIDP" and r["volume"] > 0: mid[r["settlementDate"]].append(r["price"])
mid = {k: sum(v) / len(v) for k, v in mid.items() if len(v) >= 40}
def rets(s, keep=lambda a, b: True):
    ds = sorted(s)
    return [(b, math.log(s[b] / s[a])) for a, b in zip(ds, ds[1:])
            if (D(b) - D(a)).days == 1 and s[a] > 0 and s[b] > 0 and keep(a, b)]
calm = lambda a, b: not crisis(a) and not crisis(b)
def kurt(x): m = st.mean(x); return sum((y - m) ** 4 for y in x) / len(x) / st.pvariance(x) ** 2 - 3
def acf(x, k): m = st.mean(x); return sum((x[i] - m) * (x[i - k] - m) for i in range(k, len(x))) / sum((y - m) ** 2 for y in x)
def q(x, p): x = sorted(x); i = p * (len(x) - 1); lo = int(i); return x[lo] + (x[min(lo + 1, len(x) - 1)] - x[lo]) * (i - lo)
for name, s in (("gas", gas), ("ssp", ssp), ("mid", mid)):
    dr = rets(s, calm); r = [x for _, x in dr]; sd = st.pstdev(r)
    w = [x for d, x in dr if int(d[5:7]) in (10, 11, 12, 1, 2, 3)]; su = [x for d, x in dr if 4 <= int(d[5:7]) <= 9]
    print(name, "F2 kurt", round(kurt(r), 1), "qratio", round((q(r, .99) - q(r, .01)) / (q(r, .75) - q(r, .25)), 2),
          "P3sd", round(100 * sum(abs(x - st.mean(r)) > 3 * sd for x in r) / len(r), 2),
          "F4 r2", [round(acf([x * x for x in r], k), 2) for k in (1, 5, 20)], "|r|", [round(acf([abs(x) for x in r], k), 2) for k in (1, 5, 20)],
          "F6", round(st.pstdev(w) / st.pstdev(su), 2))
    ds = sorted(d for d in s if s[d] > 0 and not crisis(d)); lg = {d: math.log(s[d]) for d in ds}; v1 = sd ** 2
    for k in (7, 30, 91, 365):   # F1
        ch = [lg[e] - lg[d] for d in ds for e in [(D(d) + dt.timedelta(days=k)).isoformat()] if e in lg and not (d < C0 < e)]
        print("  F1 k", k, "sd", round(st.pstdev(ch), 2), "VR", round(st.pvariance(ch) / (k * v1), 3))
    mm = collections.defaultdict(list)   # F3
    for d in ds: mm[d[:7]].append(lg[d])
    mmean = {k: st.mean(v) for k, v in mm.items()}; dev = {d: lg[d] - mmean[d[:7]] for d in ds}
    pr = [(dev[a], dev[b]) for a, b in zip(ds, ds[1:]) if (D(b) - D(a)).days == 1 and a[:7] == b[:7]]
    phi = sum(a * b for a, b in pr) / sum(a * a for a, _ in pr)
    ms = sorted(mmean); mp = [(mmean[a], mmean[b]) for a, b in zip(ms, ms[1:]) if not (a < C0[:7] <= b)]
    mx = st.mean(a for a, _ in mp); my = st.mean(b for _, b in mp)
    phm = sum((a - mx) * (b - my) for a, b in mp) / sum((a - mx) ** 2 for a, _ in mp)
    print("  F3 fast half-life d", round(math.log(2) / -math.log(phi), 1), "slow half-life m", round(math.log(2) / -math.log(phm), 1))
med = {m: st.median(v) for m, v in ((m, [p for d, vs in hh.items() if d[:7] == m for p in vs]) for m in {d[:7] for d in hh})}
for y in sorted({d[:4] for d in hh}):   # F7
    p = [(x, med[d[:7]]) for d, v in hh.items() if d[:4] == y for x in v]
    print("F7", y, "neg%", round(100 * sum(x < 0 for x, _ in p) / len(p), 2), "3x%", round(100 * sum(x > 3 * m > 0 for x, m in p) / len(p), 2),
          ">500%", round(100 * sum(x > 500 for x, _ in p) / len(p), 3))
def weekly(s):
    w = collections.defaultdict(list)
    for d, v in s.items():
        if v > 0: w[D(d).isocalendar()[:2]].append(v)
    return {k: st.mean(v) for k, v in w.items() if len(v) >= 5}
wg, wp = weekly(gas), weekly(ssp); wera = lambda k: era(dt.date.fromisocalendar(k[0], k[1], 1).isoformat())
def wlr(w): ks = sorted(w); return {b: math.log(w[b] / w[a]) for a, b in zip(ks, ks[1:])}
rg, rp, lg_, lp_ = dict(rets(gas)), dict(rets(ssp)), wlr(wg), wlr(wp)
for e in ("pre", "crisis", "post"):   # F8 gas-power
    d_ = [d for d in rg if d in rp and era(d) == e]; k_ = [k for k in lg_ if k in lp_ and wera(k) == e]; l_ = [k for k in wg if k in wp and wera(k) == e]
    print("F8", e, round(st.correlation([rg[d] for d in d_], [rp[d] for d in d_]), 2), round(st.correlation([lg_[k] for k in k_], [lp_[k] for k in k_]), 2),
          round(st.correlation([math.log(wg[k]) for k in l_], [math.log(wp[k]) for k in l_]), 2))
wind = collections.defaultdict(float)
for r in json.load(open(CACHE_DIR / "elexon_agws_full.json")):
    if r["businessType"] == "Wind generation" and r["quantity"] is not None: wind[r["settlementDate"]] += r["quantity"] / 2
ds = sorted(d for d in wind if d in ssp and ssp[d] > 0)
anom = lambda s: {k: s[k] - st.mean(s[x] for x in ds[max(0, i - 15):i + 16]) for i, k in enumerate(ds)}
wa, pa = anom(wind), anom({d: math.log(ssp[d]) for d in ds})
for e in ("pre", "crisis", "post"):
    k = [d for d in ds if era(d) == e]; print("F8 wind-power", e, round(st.correlation([wa[d] for d in k], [pa[d] for d in k]), 2))
a = json.load(open("docs/market_research/uk_ets_allowance_auction_clearing_prices_2021_2025.json"))["auctions"]
def wmean(s, d1):
    v = [s[d] for d in s if (D(d1) - dt.timedelta(days=7)).isoformat() < d <= d1 and s[d] > 0]; return st.mean(v) if v else None
rows = [(y["date"], math.log(y["clearing_gbp_per_t"] / x["clearing_gbp_per_t"]), math.log(wmean(gas, y["date"]) / wmean(gas, x["date"])),
         math.log(wmean(ssp, y["date"]) / wmean(ssp, x["date"]))) for x, y in zip(a, a[1:])
        if None not in (wmean(gas, x["date"]), wmean(gas, y["date"]), wmean(ssp, x["date"]), wmean(ssp, y["date"]))]
for e in ("crisis", "post"):
    k = [r for r in rows if era(r[0]) == e]
    print("F8 UKA", e, len(k), round(st.correlation([r[1] for r in k], [r[2] for r in k]), 2), round(st.correlation([r[1] for r in k], [r[3] for r in k]), 2))
fe = {r["week_start"]: float(r["price_gbp_per_mwh"]) for r in csv.DictReader(open("sim/data/ofgem_forward_weekly_electricity.csv"))}
fg = {r["week_start"]: float(r["price_pence_per_therm"]) for r in csv.DictReader(open("sim/data/ofgem_forward_weekly_gas.csv"))}
def wk(s, w):
    v = [s[x] for x in ((D(w) + dt.timedelta(days=i)).isoformat() for i in range(7)) if x in s and s[x] > 0]; return st.mean(v) if len(v) >= 5 else None
for name, f, s, conv in (("power", fe, ssp, 1.0), ("gas", fg, gas, 0.01 / 0.029307107)):
    ks = sorted(f)
    for e in ("crisis", "post"):   # F5
        pr = [(math.log(f[b] / f[a]), math.log(wk(s, b) / wk(s, a))) for a, b in zip(ks, ks[1:]) if era(a) == era(b) == e and wk(s, a) and wk(s, b)]
        print("F5", name, e, round(st.pstdev([x for x, _ in pr]) / st.pstdev([y for _, y in pr]), 2))
    out = []
    for w in ks:   # F10: row readable from the Monday after its week
        t = D(w) + dt.timedelta(days=7); v = [s[x] for x in ((t + dt.timedelta(days=i)).isoformat() for i in range(365)) if x in s]
        if len(v) >= 350: out.append((w, math.log(st.mean(v) / (f[w] * conv))))
    for e in ("crisis", "post"):
        k = [x for w, x in out if era(w) == e]; print("F10", name, e, len(k), round(st.mean(k), 2), round(st.pstdev(k), 2))
T = collections.defaultdict(list)
for c in ("C1", "C2", "C3", "C4"):
    for r in csv.DictReader(gzip.open(f"sim/weather_long_record/{c}.csv.gz", "rt")): T[r["date"]].append(float(r["temperature_mean_c"]))
nat = {d: st.mean(v) for d, v in T.items() if len(v) == 4}; clim = collections.defaultdict(list)
for d, v in nat.items():
    if d <= "2018-12-31": clim[d[5:10]].append(v)
cm = {k: st.mean(v) for k, v in clim.items()}; ds = sorted(nat); an = [nat[d] - cm[d[5:10]] for d in ds]
print("F9 acf", [round(acf(an, k), 2) for k in (1, 3, 7)], "sd DJF", round(st.pstdev([nat[d] - cm[d[5:10]] for d in ds if d[5:7] in ("12", "01", "02")]), 2))
```

The kurtosis without the Beast from the East drops 2018-02-20 to 2018-03-10 from the gas series. It was run as a
separate line, and the figures are in F2. The numbers in E.4 come from this script, rerun as written on 10 Dec 2026 against the cache as it
stood that day, and they reproduce.

### E.7 Sources

Read through the repo pages named in E.1 and E.2. Search summaries only, so not claims:
- Elexon licence and disclaimer: https://www.elexon.co.uk/disclaimer-and-reservation-of-rights/ ; https://developer.data.elexon.co.uk
- ERA5 from 1940 and its licence: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels ; https://www.ecmwf.int/node/28725 ; https://docs.rcac.purdue.edu/datasets/meteorological/ERA5
- NESO Open Data Licence and the generation mix: https://www.neso.energy/data-portal/NESO-open-licence ; https://neso.energy/data-portal/historic-generation-mix/historic_gb_generation_mix
- EEA EU ETS prices 2005-2008: https://www.eea.europa.eu/data-and-maps/figures/eu-ets-otc-over-the-counter-closing-prices-2005-2008
- EEX licensing: https://eex.com/en/market-data/licensing-policies
- Named and not read: Gneiting & Raftery 2007 (CRPS); Gneiting et al. 2008 (energy score); Scheuerer & Hamill 2015 (variogram score).

---

## F. A second, independent pass (10 Dec), and where it agrees with A to E

A second session ran the same steer the same afternoon, without sight of A to E. It used five parallel passes
with the same eleven starting pages, the same crisis exclusion and the same record files. Its sections are kept
whole in `a_stochastic_model_second_pass_2026-12-10.md`. Two independent fits of one record are the best
evidence this page has of which numbers are robust. **[measured]** on both sides unless marked.

| Quantity | A to E (this page) | Second pass | Reading |
|---|---|---|---|
| Gas short-factor half-life | 3.8 d (CI 3.0-4.8) | 3.8 d (CI 2.9-5.6) | **agrees** |
| Gas half-life, deviation from the month's mean (E's stylised fact) | 2.7 d | 2.7 d (2.4-3.1) | **agrees** |
| Gas GARCH persistence | α+β 0.99; prefers a Markov vol state | 0.99 (vol half-life 40-90 d); kept GARCH-t | agrees on the number; the model choice is open (stochastic vol / MRS against GARCH, settled by the backtest) |
| Power residual half-life | about 1-2 d | 1.7 d (MID, CI 1.5-1.9); Engle-Granger residual 0.9-1.1 d | **agrees** |
| Pass-through from the clean-gas floor | slope 1.06 (2018 to mid-2021) | 1.00 pre, 0.88 post (SSP on SRMC) | agrees pre-crisis; the second pass finds it lower after |
| Gas weakly exogenous | from the literature: Mjelde-Bessler 2009, US weekly [snippet] | **measured**: VECM α on gas −0.008 (0.014) pre and −0.006 (0.004) post; power −0.53 (0.05); power does not Granger-cause gas (p 0.35 pre, 0.63 post) | the second pass measures what §0 item 3 assumes |
| Carbon-gas shock correlation | belief 0 to 0.3; monthly 0.13-0.18, not significant (GAP C-g2) | UKA auction-to-auction Δln against SAP over the same interval, post-crisis, n = 62: **Pearson 0.35, Spearman 0.26** | **narrows C-g2 at the fortnightly scale.** The positive sign and a value inside 0 to 0.3 are now measured, not only believed. Below a fortnight it is still unmeasured |
| 12-month forward error (log, calm) | sd about 0.24 for both | RMSE 0.27 gas, 0.24 power (about two independent delivery years) | **agrees** within the sample's resolution |
| Gas 12-month strip vol, ex-crisis | 0.20-0.45 a year | **0.47 (se 0.03) pooled**; by year 0.34, 0.42, 0.43, 0.33, 0.81 | bears on §0's open disagreement: the pooled strip vol sits at the low end of A's spot long-factor 0.54-0.63, and the by-year spread is wide. That favours explanations (b) and (c) over (a), but does not settle them |
| Weather trend | Normal(0.30, 0.065) °C/decade | 0.27 (s.e. 0.045), 1980-2025; 0.24 on 1980-2018 | **agrees** |
| Temperature AR(3) | 0.971, −0.297, 0.119 | 0.972, −0.297, 0.119 | **agrees** |
| Year-to-year HDD spread (sd) | record 173; 7-14 day blocks give 109 | record 167; a plain daily AR(3) gives about 133 | **agrees in kind**: both block resampling and a plain daily AR under-disperse. The second pass adds a slow monthly factor (sd about 0.4 °C) to restore it |

**Where the second pass differs in recommendation, not in measurement: weather.** §0 item 1 resamples whole
years from 1980-2025 and adds the trend. The second pass recommends a stochastic daily generator (AR(3), the slow
factor, a seasonally coupled wind AR, and a non-Gaussian cold-and-still tail with a lift of about 2.0, where a
Gaussian model gives 3.4). It keeps whole-year resampling as the benchmark, because resampling cannot produce a
winter colder than 1980-2025 holds. Both are measured positions. The choice belongs with the design proposal's
weather layer, and the backtest decides between them. It is not settled here.

**Also measured only in the second pass:**
- the cold-and-still DJF joint lift (2.0 at the 10% tails);
- cross-cell correlation lengths (temperature about 1,180 km, wind about 520 km, from 1,248 cells);
- a Forbes-Rigobon-corrected stress correlation, which shows no strengthening of gas-power dependence outside
  the crisis;
- power's wind sensitivity of −1.3 £/MWh per GW pre-crisis and −2.5 to −3.6 post.

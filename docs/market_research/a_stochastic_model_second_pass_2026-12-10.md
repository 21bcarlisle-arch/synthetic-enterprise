# A stochastic model of GB gas, power, carbon and weather: the second, independent pass (10 Dec 2026)

**Knowledge:** generating-weather-and-price-years

A second session ran the director's 10 Dec steer
(`docs/staging/advisor/done/DIRECTOR_STEER_RESEARCH_A_REAL_STOCHASTIC_MODEL_OF_GAS_POWER_CARBON_WEATHER_AND_THEIR_FORWARD_CURVES_2026-12-10.md`)
the same afternoon as the session that wrote
`a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md`, without sight of it.
It used five parallel passes (A to E) with the same starting pages, and every fit leaves out July 2021 to June 2023.
That page is the record and carries the design. Its §F compares the two passes number by number. This note keeps
the second pass's sections whole, because a number measured twice, independently, is worth more than one
measured once.

Probe scripts were run read-only against the world's record files. They are not in the repository. Each figure a
build relies on is re-measured by the build's own tested code.

---

## A. Spot price dynamics and the shapes of volatility

Tags: **[measured]** computed on 10 Dec 2026 from the files named below (scripts in `/tmp/se_stoch_A/`, read-only); **[read]** primary text read on 10 Dec; **[cited]** a standard reference named for its model, not re-read here, so no parameter value is taken from it. **Every fitted number below excludes 1 Jul 2021 to 30 Jun 2023 (the director's ruling: a one-off, left out of the fit).** Crisis-window values are shown only for contrast, and labelled as such.

**Series used, said before measuring.**
- **Gas:** daily SAP, `sim/gas_data/sap_daily.csv`, 2018-01-01 to 2025-12-31. SAP is the within-day OCM average, so it is noisier day to day than NBP day-ahead or front-month (see the 24 Nov gas page). The monthly FRED/IMF proxy (`sim/gas_data/fred_long_record/`, converted at the monthly EXUSUK rate) is used only for slow, monthly-scale reversion.
- **Power:** Elexon MID, the volume-weighted short-term traded price, per half-hour, 2016-09-13 to 2025-12-31. It is built from `sim/cache/elexon_mid_full.json` (to 2020) plus two caches outside the repo, `~/.cache/seat_gasleg/guardonly/sim/cache/elexon_mid_{2021_2023,2024_2025}.json`. Zero-volume provider rows are dropped, as `sim/market_index_history.py` does. Daily base is the mean of the half-hours. MID is the traded within-day/prompt index, **not** the N2EX/EPEX day-ahead auction (GAP A1). SSP (`elexon_ssp_full.json` plus `elexon_ssp_live_rolling.json`, to 2026-12-09) is the contrast.
- **Calm windows:** gas, "pre" 2018-01 to 2021-06 (3.5 y) and "post" 2023-07 to 2025-12 (2.5 y); "calm" is both pooled, with a separate level for each side of the gap. Power, "pre" 2016-09 to 2021-06 (4.6 y; MID has gaps in Nov 2020 to Feb 2021), "post" as for gas. Log prices are used. Power days with a daily base ≤ £1 (5 days) are dropped from log fits.

### What our pages already establish

- **`how_gb_gas_and_power_prices_move_2026-10-25.md`:**
  - *Establishes:* published NBP front-month monthly realised vol of 8-15% (OIES, 1997-2011), a winter/rest ratio of ≈1.3, and SSP yearly stats (negatives, >£500 counts, swing). Spikes above £500 in 2016-20 fall 62% in autumn and 0% in summer (Elexon).
  - *Leaves open:* gaps 2 (half-lives, jumps, kurtosis) and 1 (NBP vol by scale). This section measures both on SAP and MID.
- **`how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md`:**
  - *Establishes:* SAP's temperature response, 0.2-1.2%/°C calm and ≈3%/°C tight. The winter/rest SAP vol ratio is unstable (0.52-3.5 by year), so a fixed winter multiplier should not be imposed. The current forward gas draw is i.i.d. two-regime Gaussian, with no persistence.
  - *Leaves open:* any dynamic model.
- **`how_the_gb_electricity_price_forms_2026-11-24.md`:**
  - *Establishes:* power is gas plus carbon at the margin (pre-crisis monthly MAE £2.80). SSP's within-day SD is 1.8-2.1 times MID's, with twice the negatives. Negatives come from RO/CfD bidding rules.
  - *Leaves open:* the stochastic residual of power around its fundamental (Fork C owns the driver link).
- **`generating_weather_and_price_years_and_backtesting_them_2026-12-09.md`:**
  - *Establishes:* names Schwartz, Schwartz–Smith, MRS (Janczura–Weron) and Cartea–Figueroa, but found no NBP parameter values. The 10 Dec backtest failed on gas: a one-year pool, a log random walk, and 1.4% of draws reaching 2022's SAP mean.
  - *Leaves open:* every parameter this section fits.
- **`energy_stress_scenarios_june2026.md`:**
  - *Establishes:* qualitative regime-switching and bimodality at high renewables.
  - *Leaves open:* no fitted values.
- **`uk_power_forward_curves_2016_2025.md`:**
  - *Establishes:* the world's forward is an EWMA with no mean reversion ("mean reversion blindness", §5).
  - *Leaves open:* the forward side belongs to Fork B.
- **The other pages in the steer** (products, synthetic vs published forward, ETS carbon, cold snaps, forecast error) bear on Forks B-E, not on spot dynamics.

### Candidate models

**1. One-factor mean reversion (OU on log price; Schwartz 1997, *J. Finance* 52(3) [cited]).**
- *Captures:* reversion to a level, and a closed-form forward.
- *Misses:* the slow drift of the level itself. Fitted to a series with a moving level, the single speed is a blend of fast and slow. On calm SAP it gives a half-life of 65 days [40, 171] and on monthly FRED 17 months [7.8, unbounded] [measured]. Neither describes the daily behaviour.
- *Fitting:* OLS of Δx on x (AR(1)).
- *Data:* daily spot.

**2. Two-factor short/long (Schwartz & Smith 2000, *Management Science* 46(7) [cited]).**
- *Captures:* log spot = χ + ξ. χ is a mean-reverting short-term deviation; ξ is a random walk equilibrium level, which can be given drift or slow reversion.
- *Misses:* jumps, volatility clustering and seasonality, unless added.
- *Fitting:* Kalman filter, ideally on spot plus forwards. Forwards identify ξ and the correlation ρ. Spot alone identifies the two variances and the speed of χ, but **not ρ**: our fits sat at ρ ≈ 0 in every window, which is its starting value, so ρ is unidentified rather than measured as zero.
- *Data:* daily spot plus the forward curve (Fork B).
- *Note:* this is the natural bridge to forwards. Near forwards load on χ; far forwards load almost only on ξ, which is the Samuelson effect.

**3. Deterministic seasonality (Lucia & Schwartz 2002, *Rev. Derivatives Research* 5 [cited]).**
- *Captures:* annual Fourier terms plus day-of-week dummies under the stochastic part.
- *Misses:* seasons that change year to year (the Feb 2025 summer-over-winter inversion).
- *Fitting:* OLS with two annual harmonics plus Sat/Sun dummies, as here.
- *Data:* daily spot.
- *Precedent:* Cartea & Figueroa fit a 5th-order Fourier to monthly means for England and Wales [read].

**4. Jump diffusion (Merton 1976 [cited]; Cartea & Figueroa 2005, *Applied Math. Finance* 12(4) [read, working-paper version]).**
- *Captures:* rare large moves on top of diffusion.
- *Misses:* in a mean-reverting jump diffusion, a spike decays at the same speed as ordinary shocks. Power spikes die in one or two days, much faster than the base reverts. Jumps are i.i.d., so they do not bunch in cold or still spells.
- *Fitting:* Cartea–Figueroa (England and Wales daily spot) filter returns beyond 3 SD iteratively, then set the jump frequency as count per year and the jump SD from the filtered returns. Mean reversion comes from regressing Δx on x. Table 1 of their paper gives **α = 0.2853/day (95% 0.2431-0.3274), σ_J = 0.67, l = 8.58 jumps/yr** [read]. That implies a half-life of ln2/α ≈ 2.4 days [derived]. They report that MLE "yielded incorrect estimates" for E&W from data scarcity [read].
- *Data:* daily spot.

**5. Markov regime switching (Hamilton 1989; Huisman & Mahieu 2003; Weron 2006 *Modeling and Forecasting Electricity Loads and Prices*; Janczura & Weron 2010, *Energy Economics* 32 [all cited]).**
- *Captures:* a base regime and a spike or drop regime with its own mean, variance and persistence. Spikes revert fast because the regime exits.
- *Misses:* nothing ties the regime to its cause (weather, outages). Janczura–Weron's independent-regime version, where the base keeps evolving during spikes, needs EM. The simpler dependent version is fitted here.
- *Fitting:* Hamilton-filter MLE.
- *Data:* daily, or hourly, spot.

**6. Volatility clustering: GARCH(1,1) (Bollerslev 1986), EGARCH (Nelson 1991), stochastic volatility (Taylor 1986; Heston 1993) [cited].**
- *Captures:* the "fits and starts". Variance is persistent, so calm and wild spells alternate. EGARCH's γ tests asymmetry: in power, rises may raise vol more, the "inverse leverage" (Knittel & Roberts 2005, *Energy Economics* 27 [cited]).
- *Misses:* GARCH reacts to past shocks only. Stochastic volatility has its own latent shock, so vol can rise unannounced, which better fits the director's hidden-variability point. It needs particle or MCMC fitting. Neither model carries seasonality in vol unless it is added.
- *Fitting:* Student-t MLE on the AR(1) innovations of deseasonalised log price, as here.
- *Data:* daily returns.

**7. Multi-scale decomposition: wavelets and MODWT (Percival & Walden 2000, *Wavelet Methods for Time Series Analysis*; for power prices, Conejo et al. 2005, *IEEE Trans. Power Systems* 20(2) [cited]).**
- *Captures:* variance by time scale (day, week, month, season), and lets it change over time. This is the right form of the "Fourier" intuition: a wavelet is local in time as well as scale.
- *Use:* a **diagnostic and a grading tool** more than a generator. The generator must reproduce the record's wavelet-variance spectrum.
- *Fitting:* Haar MODWT wavelet variance. The variance ratio VR(k) = Var(k-day change)/(k·Var(1-day)) is a cruder cousin: VR < 1 means reversion at that horizon.
- *Data:* any regular series.

**8. Arithmetic multi-factor (sum-of-OU) models (Benth, Šaltytė Benth & Koekebakker 2007/2008 [cited]).**
- *Captures:* negative prices, which no log model can produce.
- *Misses:* a log-normal level.
- *Relevance:* matters for power at the half-hour from 2020. It is irrelevant for gas.

### Measured on our data

**Table A1. Mean reversion: half-lives, days (95% CI). Crisis excluded except in the contrast row.**

| Series, window | One-factor AR(1), deseasonalised | Schwartz–Smith short factor χ | σ_χ /day | Long factor ξ, σ annualised | MRS base regime |
|---|---|---|---|---|---|
| Gas SAP pre (2018-01..2021-06) | 72 [39, 533] | **3.2 [2.3, 4.9]** | 0.062 | 0.63 | 237 |
| Gas SAP post (2023-07..2025-12) | 34 [20, 94] | 13 [5.5, unbounded] | 0.031 | 0.33 | 81 |
| **Gas SAP calm, pooled** | 66 [40, 171] | **3.8 [2.9, 5.6]** | 0.051 | **0.54** | 252 |
| Gas crisis (contrast only) | 8.9 [6.4, 14] | 2.7 [1.6, 6.5] | 0.149 | 1.46 | not fitted |
| Gas FRED monthly 2010-2025, calm | 17 months [7.8, unbounded] | not fitted | | 0.38 (monthly σ × √12) | |
| Power MID pre (2016-09..2021-06) | 3.0 [2.6, 3.6] | 0.6 [0.5, 0.7] | 0.165 | 0.41 | 5.2 |
| Power MID post | 1.1 [0.9, 1.3] | 1.0 [0.8, 1.2] | 0.349 | 0.34 | 2.5 |
| **Power MID calm, pooled** | **1.7 [1.5, 1.9]** | 0.8 [0.7, 0.9] | 0.247 | **0.44** | 4.1 |
| Power crisis (contrast only) | 3.5 [2.8, 4.6] | 0.9 [0.6, 1.3] | 0.214 | 1.61 | not fitted |
| Cartea–Figueroa, E&W spot (published) | 2.4 [2.1, 2.9] [derived] | | | | |

Reading:
- **Gas is two-factor.** Daily SAP deviations die with a half-life of about 3-4 days, but they ride on a level that wanders. The one-factor half-life (≈65 days) is an artefact of mixing the two speeds.
- **Over 2010-2025, the level's own reversion cannot be told apart from a random walk:** monthly FRED gives a half-life of 17 months with an unbounded upper limit. Over a 10-year horizon this is the single most consequential unknown (GAP A2).
- **Power reverts in 1-3 days around its seasonal and weekly shape,** in line with Cartea–Figueroa's 2.4 days for England and Wales. Reversion got faster after the crisis (1.1 against 3.0 days). That is consistent with more wind making each day's price its own event.

**Table A2. Fat tails, daily log changes.**

| Window | SD/day | Skew | Excess kurtosis [90% block-bootstrap] | Share beyond 3 SD (Gaussian 0.27%) |
|---|---|---|---|---|
| Gas calm | 0.060 | −3.8 | 136 [4.6, 169] | 1.00% |
| Gas calm without 25 Feb-8 Mar 2018 (Beast from the East) | 0.047 | +0.3 | **5.8 [4.2, 7.1]** | 1.97% |
| Gas post | 0.036 | 0.0 | 4.8 [3.2, 6.0] | 1.64% |
| Gas crisis (contrast) | 0.176 | +1.5 | 43 [11, 75] | 1.92% |
| Power calm (raw daily change) | 0.298 | −0.3 | 13.0 [10.1, 16.0] | 2.59% |
| Power calm, AR innovations | 0.264 | **−1.8** | 13.3 [10.4, 16.1] | 2.04% |
| Power post, AR innovations | 0.347 | −2.1 | 9.1 [6.9, 11.9] | 2.52% |

- Gas's headline kurtosis of 136 is one event. Four days of the Beast from the East carry it: +0.79 log on 1 Mar 2018 and −1.36 on 3 Mar. Without that event, calm gas has an excess kurtosis of about 5-6. One cold-shock event in six calm years is the record's whole sample of gas spikes. That shapes the recommendation: a weather-conditioned jump, not a free Poisson rate.
- Power innovations are **negatively skewed**. In daily base, the big moves are drops (windy, low-demand days), not spikes. Upward spikes live at the half-hour (Table A4).

**Table A3. Volatility clustering, GARCH(1,1) with Student-t errors, on AR(1) innovations.**

| Window | α | β | α+β (persistence) | Half-life of a vol shock | ν (t dof) | EGARCH γ (asymmetry) |
|---|---|---|---|---|---|---|
| Gas pre | 0.235 ± 0.041 | 0.750 ± 0.036 | 0.986 | 48 d | 4.7 | −0.066 ± 0.030 |
| Gas post | 0.090 ± 0.027 | 0.894 ± 0.029 | 0.983 | 41 d | 5.2 | −0.026 ± 0.022 |
| **Gas calm** | 0.190 ± 0.029 | 0.802 ± 0.025 | **0.992** | **88 d** | 4.7 | −0.038 ± 0.020 |
| Gas crisis (contrast) | 0.48 | 0.52 | 1.000 (IGARCH boundary; SE failed) | none | 5.2 | +0.007 ± 0.040 |
| Power pre | 0.087 ± 0.032 | 0.883 ± 0.041 | 0.970 | 23 d | 4.1 | −0.025 ± 0.030 |
| Power post | 0.695 ± 0.202 | 0.111 ± 0.078 | 0.806 | 3.2 d | 2.8 | −0.157 ± 0.079 |
| **Power calm** | 0.398 ± 0.082 | 0.439 ± 0.098 | **0.837** | **3.9 d** | 3.3 | −0.046 ± 0.022 |

- **Gas volatility clusters strongly and lastingly.** Persistence is 0.98-0.99 and a vol shock halves in 1.5-3 months, in both calm sides of the gap. This is the measurable form of "fits and starts".
- **Power's daily clustering is short.** After the crisis, power is closer to jumps on an unclustered base than to GARCH: ν ≈ 3 and a large α.
- EGARCH γ is slightly negative for both, so falls raise vol a little more than rises. That is **not** the inverse leverage reported for some power markets [cited], and it is weak: within 2 SE of zero except gas calm and power post.

**Table A4. Jumps, spikes and regimes.**

| Window | 3-SD filter jumps/yr (up) | Mean abs jump (log) | Jump share of variance | Merton mixture λ/yr | MRS volatile regime: share, mean multiple, duration |
|---|---|---|---|---|---|
| Gas calm | 16.2 (42 of 97 up) | 0.18 | 67% | 30 ± 4 | 3.1%, ×0.94, 2.1 d |
| Gas post | 10.0 | 0.13 | 37% | 52 ± 18 (σ_J only 0.065: fat-tail fill, not jumps) | 3.7%, ×0.96, 2.2 d |
| Power pre | 15.6 (37 of 72 up) | 0.63 | 54% | 54 ± 8 | 9.7%, ×0.90, 3.0 d |
| Power post | 24.4 (**7 of 61 up**) | 1.00 | 68% | 47 ± 8 | 21.7%, ×0.71, 3.9 d |
| **Power calm** | 20.8 | 0.81 | 66% | 50 ± 5 | **15.0%, ×0.78, 4.0 d (base lasts 23 d)** |
| Cartea–Figueroa E&W (published) | 8.58 | σ_J 0.67 | | | |

- At the daily scale, both commodities have a "volatile regime" that is symmetric or drop-heavy, not a spike regime. In power it is the windy spell: in the post window it covers 22% of days, lasts about 4 days and sits 29% below the base.
- Its share has doubled since 2016-21. **That trend is structural (fleet), not stationary noise.** A generator must take the regime share from the wind fleet (Fork C/D), not from a fixed probability.

**Table A5. Half-hourly negative prices and spikes (calendar years; crisis years shown and marked).**

| Year | MID negative half-hours (%) | MID ≤ −£20 | MID > £500 | MID > 3× trailing 30-day median | SSP negative half-hours (%) | SSP > £500 |
|---|---|---|---|---|---|---|
| 2017 | 41 (0.24) | 3 | 0 | 34 | 68 (0.39) | 4 |
| 2018 | 18 (0.10) | 2 | 0 | 64 | 108 (0.62) | 4 |
| 2019 | 60 (0.35) | 27 | 0 | 2 | 139 (0.79) | 0 |
| 2020 | 329 (1.99) | 105 | 1 | 49 | 341 (1.94) | 10 |
| 2021 (crisis from Jul) | 65 (0.39) | 26 | 84 | 154 | 149 (0.85) | 80 |
| 2022 (crisis) | 133 (0.76) | 71 | 280 | 130 | 314 (1.79) | 466 |
| 2023 (crisis to Jun) | 428 (2.45) | 119 | 2 | 2 | 850 (4.85) | 4 |
| 2024 | 495 (2.82) | 55 | 4 | 16 | 1,073 (6.11) | 6 |
| 2025 | 489 (2.79) | 69 | 12 | 24 | 1,121 (6.40) | 15 |

- Negatives cluster at **overnight settlement periods 6-11 and midday SP 23-32** (solar). They fall most in Apr-Sep and in December.
- Run lengths of negative half-hours peak at 27-30 (13-15 h) in 2019-2025.
- 2020's 2% was the lockdown-demand year, before the wind fleet reached that rate structurally in 2023-25.
- The MID negative share is now about **2.8% of half-hours**; SSP's is about 2.3 times that. Which one the world settles on matters (electricity page §0).

**Table A6. Volatility by time scale.** Haar MODWT wavelet variance of deseasonalised log price, ×10⁴; τ is the scale in days. Within-day scales use half-hourly MID relative to its day's mean; τ is in half-hours.

| Scale | 1 | 2 | 4 | 8 | 16 | 32 | 64 | 128 | 256 |
|---|---|---|---|---|---|---|---|---|---|
| Gas calm | 9.0 | 14.7 | 20.6 | 24.1 | 32.4 | 54.9 | 106.8 | 237.4 | 445.5 |
| Gas post | 3.1 | 5.6 | 10.0 | 15.0 | 18.4 | 25.6 | 53.0 | 78.2 | 83.9 |
| Power calm | 210.3 | 185.9 | 127.6 | 97.8 | 87.9 | 57.9 | 58.1 | 73.6 | 22.2 |
| Power post | 397.0 | 349.2 | 246.5 | 189.9 | 150.9 | 80.9 | 60.8 | 74.1 | 19.1 |
| Within-day power pre, τ = 1-16 HH | 44 | 77 | 151 | 220 | 211 | | | | |
| Within-day power post, τ = 1-16 HH | 62 | 119 | 299 | 641 | 654 | | | | |

Variance ratio, deseasonalised: gas calm VR(7) 0.71, VR(30) 0.37, VR(91) 0.31, VR(365) 0.32. Power calm VR(7) 0.24, VR(30) 0.07, VR(365) 0.01.

- **The two commodities have opposite volatility spectra.** Gas is *red*: variance grows with scale, so most of its risk is in months and seasons, which is the slow factor ξ. Power, net of its seasonal and weekly shape, is *blue*: variance is largest at one to two days and falls with scale, with a bump near the seasonal scale.
- So power's long-horizon risk is not in its own residual. It comes from gas (and carbon), which is why power should be driven, not drawn (Fork C).
- Within the day, power's relative variance sits at 2-8-hour scales (the daily shape). After the crisis it roughly tripled at 4-8 hours: within-day SD over the day's mean rose from 0.236 to 0.318. That is the solar and wind shape.
- Monthly realised vol (OIES method, SD of daily log returns × √days): gas SAP calm averages 25% a month (median 20%), post 18%. This is above OIES's 8-15% for front-month NBP, as a within-day price should be. Power MID calm averages 136%.

**Table A7. Seasonality in level and in volatility (calm).**

| | Gas calm | Gas post | Power calm | Power post |
|---|---|---|---|---|
| Fourier annual peak/trough ratio (level) | 1.35 (peak about 12 Dec, trough early Jul) | 1.21 | 1.25 (peak about 13 Dec, trough May) | 1.29 |
| Saturday / Sunday effect | −0.6% / −0.7% | 0 / 0 | −12% / −15% | **−19% / −23%** |
| Winter (Nov-Mar) / rest, innovation SD | 1.43 (March 2018 drives it) | 0.88 | **0.72** | 0.73 |
| Winter / rest, monthly realised vol | 1.12 | 0.93 | 0.70 | 0.63 |

- Power is **more volatile in summer and the shoulder months**, relative to its level. Innovation SD peaks in June and April, against a December level peak. Gas has no stable winter vol premium in SAP, which confirms the 24 Nov page.
- A generator should not impose a winter vol multiplier on either. Seasonal vol in power should come from the renewable shape (Fork D) through the chain.

### Recommendation for this layer

**Gas: a two-factor Schwartz–Smith spot with GARCH-t short-factor shocks, a Fourier season and a weather-conditioned jump. All parameters are crisis-excluded.**
- `ln SAP_t = s(t) + χ_t + ξ_t`.
- s(t): two annual harmonics, peak/trough **1.2-1.35**. No weekday term (≤1%).
- χ: AR(1), **half-life 3-4 days (calm 3.8, 95% CI 2.9-5.6)**. Its innovations are GARCH(1,1)-t with **α ≈ 0.09-0.24, β ≈ 0.75-0.89, persistence 0.98-0.99 (vol half-life 40-90 days), ν ≈ 5**. The unconditional daily SD is ≈0.035-0.05 without the 2018 event.
- ξ: **σ ≈ 0.33-0.54 a year** (post to calm). Its drift or slow reversion is **GAP A2**. It must be anchored to Fork B's forward-curve fit and the long record, never picked. Until then, the ten-year spread of ξ is the largest unsettled number in the whole model. A pure random walk at 0.54 a year gives ±1.7 in log terms at one SD over 10 years [derived], which is almost surely too wide.
- Jumps: not a free Poisson rate. The record has one gas cold shock in six calm years (+0.79 log in one day, gone in four). Tie its intensity to Fork D's cold-and-still state, with SAP's temperature slope (0.5%/°C calm, ≈3%/°C tight) from the 24 Nov page.
- The crisis is a separate regime with a 1-in-20-year entry: **OFF**, per the ruling. Its contrast parameters (χ half-life 2.7 d, σ_ξ ≈ 1.5 a year, GARCH at the IGARCH boundary) say it is a different process, not a tail of this one.

**Power: driven, not drawn. Spot = the merit-order chain's fundamental (gas, carbon, residual demand: Fork C) + a residual process with the following properties.**
- Weekly shape: Sat/Sun −12%/−15% calm, deepening to −19%/−23% post. It should come from demand and renewables in the chain; if it does not, a dummy carries it.
- A residual reverting in **1-3 days (calm 1.7 d, CI 1.5-1.9)**, with heavy tails (ν ≈ 3) and weak clustering (persistence ≈ 0.84, vol half-life ≈ 4 days).
- A **2-regime MRS volatile/drop regime**: about 15% of days calm, about 22% post, lasting ≈4 days, mean −22% to −29%. Its frequency must be a function of the wind fleet, not a constant.
- Half-hourly upward spikes and negatives come from scarcity and subsidy bidding in the chain: an arithmetic, not log, form at the half-hour (Benth et al.). Targets to reproduce: MID negatives ≈2.8% of half-hours (2024-25), clustered overnight and midday in runs up to about 14 h; MID > £500 at 0-12 a year outside the crisis.
- For daily power this is *not* a Merton-style i.i.d. jump. The jump filter's 15-24 "jumps" a year are mostly drops. Cartea–Figueroa's 8.6 a year comes from a different market era and a different price.

**Grading (the stylised-facts set this section contributes):** the generator, crisis regime off, must reproduce on calm years:
- Table A1's half-lives (χ and power residual) within their CIs;
- Table A2's excess kurtosis (gas 4-7 excluding the cold-shock event; power 9-16);
- Table A3's persistence (gas ≥0.97, power 0.8-0.97);
- Table A6's spectral *shape*: gas rising with scale, power falling to τ = 32 d, then the seasonal bump;
- Table A7's seasonal amplitude and the absence of a winter vol premium;
- Table A5's negative-price share and timing.

**Epistemic wall.**
- χ, ξ, the GARCH variance h_t, the MRS state and every jump draw are latent world state.
- The supplier sees only SAP and MID history and published forwards. It can estimate χ and ξ by its own Kalman filter, as a real desk does, and that is legitimate.
- What must not cross is the world's *own* future ξ path or regime schedule, for example through a forward computed from the draw rather than from expectation plus premium (Fork B/E).
- Because gas vol clusters for months, a supplier who reads recent vol has a genuine and realistic edge at 1-3-month horizons. Because ξ's shocks are unforecastable, it has none on the level. That is the right shape of "hidden variability". Stochastic volatility (a latent vol shock), rather than GARCH, would remove even the vol edge. Prefer GARCH unless the backtest shows the supplier forecasting vol better than the record allows.

### GAPs

- **A1. GB day-ahead auction price (N2EX/EPEX hourly), 2016-2025.** MID is the traded within-day index; press negative-hour counts are on day-ahead. Settled by a lawful day-ahead series. The CfD reference makes this the price that matters for negatives.
- **A2. Long-factor drift or reversion for gas over years.** FRED monthly (2010-2025 calm) gives a half-life of 17 months, CI [7.8 months, unbounded]. Daily SAP is too short. Settled by: Fork B's Kalman fit on spot plus the Ofgem weekly forwards (far forwards identify ξ), and a genuinely monthly GB or TTF record before 2010 (the 9 Dec page GAP 2 says FRED before 2010 is oil-indexed and not usable).
- **A3. ρ between χ and ξ** is unidentified from spot alone (every fit sat at 0). Settled by the forward curve (Fork B).
- **A4. NBP day-ahead or front-month daily vol 2016-2025.** SAP is within-day, and its 25%-a-month calm RV is not comparable to OIES's 8-15% front-month figure. Settled by a licensed NBP series.
- **A5. Gas jump intensity.** There is one cold-shock event in the calm record (Mar 2018), so a frequency cannot be estimated from SAP. Settled by linking to the 1980-2025 weather record (Fork D) and SAP's temperature slope. The size of a shock in a colder winter than 2018 is extrapolation, and must be labelled so.
- **A6. Published UK-gas Schwartz-type parameters:** none read. The Comillas thesis on NBP is located and not read (9 Dec page GAP 5). Cartea–Figueroa's E&W values are read, but come from the pre-2005 market.
- **A7. Stochastic volatility against GARCH:** not fitted (needs particle MCMC). Choose after the backtest, by whether the supplier's vol forecast is too good.
- **A8. MRS with independent regimes (Janczura–Weron EM) and a third "spike-up" regime** at the hourly scale: not fitted. The dependent 2-regime daily version fitted here finds only a drop regime.

---

## B. The forward curve and its link to spot

### What our pages already establish

| Page | What it settles for this layer | What it leaves open |
|---|---|---|
| `uk_power_forward_curves_2016_2025.md` | The GB product list: DA, weekend, week, month, quarter, season (EFA Summer Apr-Sep, Winter Oct-Mar), year; baseload and peak. Liquidity thins beyond about 2 years. | Its contango table (§2), seasonal multipliers (§3) and tenor-vol table (§4) carry "~" values and no dated source. §2 already carries a correction marker. §§3-4 should be read the same way: as unsourced. |
| `gb_traded_products_and_the_term_structure_2026-12-09.md` | The Secure-and-Promote market-making ladder (M+1, M+2, Q+1, S+1 to S+4, base and peak) and its suspension on 18 Nov 2019. Measured on the 12-month forward against weekly SSP: the near end is above the forward in 89 of 222 weeks, the sign changes 43 times, and quarterly F/near runs 0.64 to 1.83. | The inside of the curve is a GAP: no free dated month, quarter or season settlements. Gas near-against-far was not measured. Day-ahead 2021+ was not measured. |
| `the_worlds_synthetic_forward_against_the_published_forward_2021_2025_2026-11-16.md` | The world's `generate_forward_price` (EWMA spot × seasonal × (1+premium·√τ)) has no term structure. Against the published price the median ratio is 1.00 over all weeks, but it runs from 0.51 to 1.65 in the crisis. Since 23 Nov the world executes hedges at the published 12-month price where one exists. | Any tenor other than 12-month baseload has no anchor. Peak has no anchor. |
| `the_published_forward_has_an_as_of_axis…` and `…gets_its_delivery_axis_from_the_cap_indexation_rule…` | Ofgem's weekly series is a volume-weighted broker average of the cap's reference quarterly contracts. With the cap indexation rule, each trade week gets a 12-month delivery start (274 of 283 weeks per fuel), at a lead of about 1.5 to 8 months. | The quarter split inside the basket is unpublished, so this is one strip per week, not a curve. |
| `how_gb_gas_and_power_prices_move_2026-10-25.md` §§1, 3, 6 | The qualitative rule: high or rising spot goes with backwardation and a compressed or inverted seasonal spread; falling spot goes with contango. Cited episodes: Winter-21 opened at 55 and expired at 236.30 p/th; Summer-25 traded above Winter-25 on 3 Feb 2025. The forward premium is positive, larger in winter, and grows with horizon (Haff et al. 2008, not re-fetched). | No share of backwardated days. No forward RMSE by horizon. No NBP curve PCA. |
| `how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md` | A supplier's gas cost is forward plus day-ahead NBP. After 2017 the GB winter premium is set mostly by continental storage economics. | The effect of the Rough closure on the seasonal spread is not established. |
| `how_the_gb_electricity_price_forms_2026-11-24.md` | Suppliers buy most energy forward, and the cap indexes a 12-month window. | Nothing on curve dynamics. |
| `eu_uk_ets_carbon_price_series_2026-08-03.md` | The UK ETS "carbon price for year N" is the Dec-N futures price observed in year N-1. It is a forward, not a spot. | No carbon curve, so the carbon term structure is a GAP for Fork C. |
| `generating_weather_and_price_years_and_backtesting_them_2026-12-09.md` §3.2 | Names mean reversion, regimes and jumps for spot. | Says nothing on how forwards are generated from those factors. |
| `energy_stress_scenarios_june2026.md`, `cold_snaps…`, `WEATHER_FORECAST_ERROR_BY_HORIZON.md` | Stress paths and weather-forecast skill. These are inputs to the short factor (Forks A and D). | No forward-curve content. |

### Candidate models

**1. One-factor mean-reverting spot, with forwards as conditional expectations (Schwartz 1997, model 1; Lucia & Schwartz 2002).**
- Form: ln S = f(t) + X, with X an OU process at speed κ. Then ln F(t,T) = f(T) + e^{-κ(T-t)} X_t + A(T-t), and forward vol is σ e^{-κ(T-t)}.
- Captures: the Samuelson effect, the seasonal shape through f(T), and spot-forward consistency.
- Misses: far forwards tend to a constant, but GB year-ahead strips moved 36-47% a year ex-crisis (measured below). One factor cannot make spot mean-revert in weeks while the long end also wanders.
- Fitted: from spot by AR(1) on deseasonalised log price, or from the curve.
- Rejected as the main model.

**2. Two-factor short/long (Schwartz & Smith 2000, *Management Science* 46(7); equivalent to Gibson & Schwartz 1990 with a stochastic convenience yield).**
- Form: ln S_t = f(t) + χ_t + ξ_t. χ is OU (κ, σ_χ) and ξ is arithmetic Brownian motion (μ_ξ, σ_ξ), correlation ρ. Then ln F(t,T) = f(T) + e^{-κτ}χ_t + ξ_t + A(τ), where A carries the risk premia λ_χ, λ_ξ.
- Instantaneous forward vol: σ_F(τ)² = e^{-2κτ}σ_χ² + σ_ξ² + 2e^{-κτ}ρσ_χσ_ξ. That is the Samuelson effect, with a floor σ_ξ.
- Captures: fast spot reversion together with a slowly wandering level (the director's "move more slowly over time"). Backwardation when χ>0 and contango when χ<0, which is the storage-theory reading below. Closed-form forwards for any delivery period.
- Misses: seasonal-spread dynamics, power's spikes (Fork A), and stochastic volatility.
- Fitted: Kalman filter on a panel of tenors. The forwards are noisy linear observations of (χ, ξ), as in Schwartz-Smith 2000 §4. Our data are one tenor, so the panel fit is a GAP. σ_ξ can be bounded from the year strip, and κ, σ_χ taken from spot (Fork A).

**3. Clewlow-Strickland multi-factor forward models (Clewlow & Strickland 2000, *Energy Derivatives*, Lacima, ch. 8).**
- Form: model the whole curve directly, dF(t,T)/F(t,T) = Σ_i σ_i(t,T) dW_i, with the one-factor σ e^{-α(T-t)} as the base case.
- This is HJM (Heath, Jarrow & Morton 1992, *Econometrica* 60) carried over to commodities. The forwards are the state, the initial curve is matched exactly, and the spot is the τ→0 limit.
- The Schwartz-Smith model is one special case, with σ_1 = σ_χ e^{-κτ} and σ_2 = σ_ξ.
- Captures: any vol term structure, including seasonal Samuelson: Borovkova & Geman 2006, *Rev. Deriv. Research* 9; Andersen 2010, *Quant. Finance* 10(8), for gas, where winter contracts are more volatile at the same τ.
- Misses: on its own, a spot with spikes. The τ→0 limit of a lognormal HJM is a diffusion, so spikes must be added at the spot end.
- Fitted: PCA of curve returns gives the σ_i(τ) loadings directly. That needs a multi-tenor curve, which we do not hold (GAP).

**4. Delivery-period (swap) models for power (Benth & Koekebakker 2008, *Energy Economics* 30; Benth, Šaltytė Benth & Koekebakker 2008, *Stochastic Modelling of Electricity and Related Markets*; Kiesel, Schindlmayr & Börger 2009, *Quant. Finance* 9).**
- Form: a power month, quarter or season is an average of daily forwards over its delivery period. Model the daily-delivery forward F(t,d), then take any product as the (load-weighted for peak) average over its days.
- Kiesel et al. use two factors: a Samuelson factor plus a long factor. They show that modelling quarters and years directly breaks no-arbitrage between overlapping products.
- Captures: the whole GB ladder from one curve, kept consistent by construction (a season equals the average of its quarters, and so on).
- Misses: nothing structural. It is the product layer on top of 2 or 3.

**5. PCA of the curve (Cortazar & Schwartz 1994, *J. Futures Markets* 14, copper; Tolmasky & Hindanov 2002, *J. Futures Markets* 22, seasonal petroleum; Koekebakker & Ollmar 2005, *Managerial Finance* 31, Nord Pool).**
- The usual result for storable commodities: the first factor (level) explains most of the variance and three factors (level, slope, curvature) explain nearly all of it.
- For electricity, Koekebakker & Ollmar find the curve much less integrated: two factors explain only about three quarters, so more are needed at the short end.
- Not re-fetched this session. The exact shares are therefore not quoted as established. The qualitative ordering is what this page relies on: gas needs fewer factors than power.
- For GB this is a GAP: no multi-tenor curve.

**6. Storage theory, convenience yield and the risk premium.**
- Storage theory (Kaldor 1939; Working 1949; Brennan 1958; Pindyck 2001, *Energy Journal* 22(3)): F = S·e^{(r+storage−y)τ}. A high convenience yield y (scarce inventory) gives backwardation and a low one gives contango. The winter-summer spread is bounded above by the cost of storing gas from summer to winter.
- Fama & French 1987 (*J. Business* 60) split the basis into expected spot change and premium, and found the premium hard to detect against the noise.
- Power is non-storable, so the storage bound does not hold for it. Its premium is set by hedging pressure: Bessembinder & Lemmon 2002, *J. Finance* 57, find the premium decreases in expected-price variance and increases in skewness, so its sign can switch.
- Measured power premia (not re-fetched this session, so they are not quoted as numbers):
  - Longstaff & Wang 2004, *J. Finance* 59: PJM day-ahead against real-time;
  - Redl et al. 2009, *Energy Economics* 31: EEX and Nord Pool month-ahead;
  - Bunn & Chen 2013, *J. Empirical Finance* 23: UK month-ahead, time-varying with fundamentals.
- For UK gas, Haff, Lindqvist & Løland 2008 (*Energy Economics* 30) find a positive premium, larger in winter. Our page cites this without a re-fetch.
- In model 2 the premium is the λ terms. In the hybrid below it is a separate state.

### Measured on our data

All probes are in `/tmp/se_stochB/m{,2,3}.py` (read-only). Data:
- the forward is `ofgem_forward_weekly_with_delivery_start_2021_2026.json` (gas converted at 10/29.3071);
- gas spot is daily SAP (`sim/gas_data/sap_daily.csv`, to 2025-12-31);
- power spot is daily mean SSP (`sim/cache/elexon_ssp_daily.json` plus `elexon_ssp_live_rolling.json`, to 2026-12-09).

**SSP is the imbalance price, not day-ahead.** That makes power's weekly spot noisier, which matters below.

**Crisis excluded** means trade weeks from 2021-07-01 to 2023-06-30 are dropped. For the premium, any row whose trade week *or* delivery year touches that window is dropped. Ex-crisis vols are pooled over Feb-Jun 2021 (21 weeks) and Jul 2023 to Jun 2026 (140 weeks). "Same-contract" returns drop the weeks where the basket rolls to a new delivery start.

**B-1. Volatility of the 12-month strip against weekly spot (annualised, weekly log returns).**

| Fuel | Sample | n | 12m strip vol (se) | Weekly-mean spot vol | corr(ΔlnF, ΔlnS) | β of ΔlnF on ΔlnS |
|---|---|---:|---:|---:|---:|---:|
| Power | ex-crisis | 161 | **0.36** (0.02) | 1.91 (SSP) | 0.21 | 0.04 |
| Power | crisis, for contrast | 94 | 0.75 (0.06) | 2.08 | 0.47 | 0.17 |
| Power | whole record | 255 | 0.54 | | | |
| Gas | ex-crisis | 161 | **0.47** (0.03) | 0.56 (SAP) | 0.60 | 0.46 |
| Gas | crisis, for contrast | 94 | 0.94 (0.07) | 1.77 | 0.54 | 0.29 |
| Gas | whole record | 255 | 0.68 | | | |

Further readings:
- Ex-crisis strip vol by calendar year:
  - power: 0.20 (2021 H1), 0.46 (2023 H2), 0.35 (2024), 0.27 (2025), 0.51 (2026 H1);
  - gas: 0.34, 0.42, 0.43, 0.33, 0.81.
- The level vol is itself not constant. Vol-of-vol is a feature of the long factor too, not only of spot.
- Excess kurtosis of ex-crisis weekly strip returns: power 2.7, gas 1.5.
- Lag-1 autocorrelation is 0.05 for power and 0.00 for gas (147 pairs each).
- Mean weekly return (gas +0.0034) is under 1 se from zero.
- So the strip behaves like a martingale with fat-tailed, heteroskedastic increments. That is what model 2's ξ plus a stochastic-vol overlay produces.

Reading:
- **Gas is mostly a level factor.** The year strip moves at about 0.84 of the weekly spot vol and correlates 0.60 with it.
- **Power is mostly a short factor at the weekly scale.** The year strip moves at about a fifth of the weekly spot vol and correlates 0.21 with it.
- Part of power's gap is SSP noise (an imbalance price), so the 1.91 overstates day-ahead vol. GAP below.

**B-2. Samuelson effect.** It cannot be measured by tenor: there is one tenor.
- Within the strip, the only variation is the lead to delivery start, about 1.5 to 8 months on a 12-month strip, so the strip's midpoint moves only from about 7.5 to 14 months.
- Binned ex-crisis, power vol is 0.32 at leads of 0-90 days and 0.42 at 91-150 days. Gas is 0.42 and 0.53.
- Leads over 150 days hold only 13 weeks, all from Feb-Jun 2021, a calm stretch: power 0.13 and 0.19, gas 0.29 and 0.17.
- The regression of r² on lead has correlation 0.03 (power) and 0.00 (gas).
- **These bins are confounded with the calendar** and say nothing about Samuelson.
- The one ordering we can read is spot above the year strip, for both fuels (B-1). That agrees with Samuelson, and the gap is far wider for power than for gas. That fits power's faster reversion (the larger κ and σ_χ in model 2).

**B-3. PCA.**
- A curve PCA is not possible. **GAP.**
- As a stand-in, the cross-commodity PCA of the two 12-month strips (power and gas, same-contract weeks):

| Sample | n | corr(ΔlnF_power, ΔlnF_gas) | PC1 share | β power on gas |
|---|---:|---:|---:|---:|
| ex-crisis | 161 | **0.68** (±0.04) | 0.85 | 0.53 |
| crisis, for contrast | 94 | 0.88 | 0.94 | 0.70 |
| whole | 255 | 0.82 | 0.92 | 0.65 |

- One shared level factor carries about 85% of year-ahead covariance in calm times and about 94% in the crisis. Dependence strengthens in stress, which bears on Fork C.
- Power's own long factor carries about 15% in calm times. Carbon, capacity margin and wind build are candidate drivers (Fork C).

**B-4. The forward against realised spot: premium and forecast skill (12-month delivery, realised = mean daily spot over the 12 months).**

| Fuel | Sample | Weeks | Delivery starts (independent n) | mean ln(F/realised) over starts (se) | median weekly | F > realised | Log RMSE, forward | Log RMSE, spot at trade week |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Power | ex-crisis | 110 | 9 | **+0.10** (0.08) | +0.02 | 62/110 | **0.24** | 0.32 |
| Power | with crisis | 232 | 15 | +0.21 (0.16) | +0.05 | 135/232 | 0.68 | 0.57 |
| Gas | ex-crisis | 72 | 6 | **+0.11** (0.11) | +0.04 | 43/72 | **0.27** | 0.23 |
| Gas | with crisis | 194 | 12 | +0.21 (0.21) | +0.12 | 117/194 | 0.78 | 0.65 |

Power, ex-crisis, ln(F/realised) by delivery start:

| Delivery start | ln(F/realised) |
|---|---:|
| 2023-10 | +0.51 |
| 2024-01 | +0.48 |
| 2024-04 | +0.01 |
| 2024-07 | −0.13 |
| 2024-10 | +0.02 |
| 2025-01 | +0.02 |
| 2025-04 | +0.14 |
| 2025-07 | 0.00 |
| 2025-10 | −0.17 |

Gas, ex-crisis:

| Delivery start | ln(F/realised) |
|---|---:|
| 2023-10 | +0.43 |
| 2024-01 | +0.45 |
| 2024-04 | −0.08 |
| 2024-07 | −0.21 |
| 2024-10 | −0.01 |
| 2025-01 | +0.10 |

Reading:
- **The ex-crisis premium is not distinguishable from zero.** About +10% ± 8% (power) and +11% ± 11% (gas), on 9 and 6 overlapping-free delivery starts.
- It is carried by the two delivery years traded in Jul-Nov 2023, just after the crisis window, when the market still priced crisis risk.
- Without those two years, the power mean is about −0.01 and the gas mean about −0.05.
- The with-crisis values (−1.3 to +1.4 by start) show what a crisis does: the forward misses by a factor of 3 or 4, in both directions.

Fama basis regression, ln(realised/S_t) on ln(F/S_t), ex-crisis:
- Power slope 0.79 (corr 0.70). Gas slope 0.09 (corr 0.07).
- **The power slope is very likely an artefact.** Weekly SSP noise in S_t enters both sides with the same sign and pulls the slope toward 1.
- Gas, on the less noisy SAP, shows a basis with no forecasting power over 12 months. That agrees with Fama & French 1987 for storable commodities at long horizons.
- The ex-crisis basis (F over trade-week spot) averaged +0.16 (power) and +0.19 (gas): contango on average. 31/110 power weeks and 5/72 gas weeks sat below spot.

**B-5. Seasonal spread.**
- There are no season forwards (GAP). Realised winter/summer spot ratio (Oct-Mar over the preceding Apr-Sep), with years that touch the crisis starred:
  - gas SAP: 2018 0.95, 2019 0.96, 2020 2.62, 2021* 2.49, 2022* 0.71, 2023* 1.01, 2024 1.40;
  - power SSP: 2016 1.40, 2017 1.31, 2018 1.03, 2019 0.93, 2020 1.81, 2021* 1.92, 2022* 0.71, 2023* 0.91, 2024 1.45.
- Ex-crisis means: gas 1.49 (sd 0.79, n=4) and power 1.32 (sd 0.32, n=6).
- These mix the expected seasonal premium with the year's level drift. 2020 is the COVID summer followed by the 2021 recovery. They are **not** a forward seasonal spread, and the forward spread cannot be recovered from them.
- The one published forward spread on our pages is NBP Winter over day-ahead: about 50 p/th in Q2 2023 and about 19 p/th in Q2 2024 (S&P). An inverted Summer-25 over Winter-25 is also published.

### Recommendation for this layer

**One set of latent factors per fuel; every forward is that state's conditional expectation under a risk-adjusted measure; every traded product is an average of a daily-delivery forward curve.** This is model 2, extended with a seasonal-spread factor for gas and a premium state, and written in the HJM/Clewlow-Strickland form so the volatility term structure is explicit. The product layer is Benth-Koekebakker averaging.

1. **Gas.** ln S_gas(d) = f_g(d) + χ_g + ξ_g + s_g·w(d).
   - w(d) is a winter indicator, or a smooth seasonal loading in the style of Borovkova-Geman.
   - s_g is a slow OU seasonal-spread factor. It lets Winter fall below Summer (Feb 2025) and lets the spread move with storage (Pindyck).
   - The daily-delivery forward is ln F_g(t,d) = f_g(d) + e^{-κ_g(d−t)}χ_g + ξ_g + e^{-κ_s(d−t)}s_g w(d) + A_g(d−t) + π_g(t).
   - σ_ξg ≈ 0.47 a year (ex-crisis; se 0.03; calendar-year range 0.33 to 0.81). This is an upper bound: the 12-month strip still carries a little short-factor and seasonal variance.
   - κ_g and σ_χg come from Fork A's spot fit. This layer cannot identify them.
2. **Power.**
   - Do not give power its own free curve. Its long factor is β·ξ_g + ξ_p. The fuel pass-through comes in through Fork C's merit-order hybrid (`derive_price`) plus carbon. ξ_p is power's own level.
   - Calibrate so that year-ahead ex-crisis corr(Δln F_p, Δln F_g) ≈ 0.68 (range 0.6-0.75), β ≈ 0.53, and total power-strip vol ≈ 0.36 (se 0.02; calendar-year range 0.20 to 0.51).
   - Under the simplest reading (ξ_p independent of ξ_g), this implies σ_ξp ≈ 0.26. That figure is derived, not fitted.
   - The short end (χ_p, spikes and regimes) is Fork A's and Fork D's. Weather enters there, so it reaches only the near curve, which is the Samuelson effect by construction.
3. **Risk premium π(t).**
   - Model it as its own slow state, observed only through F − E[S]. Mean ≈ 0 to +0.10 in log at 12 months, ex-crisis.
   - Spread across delivery years sd ≈ 0.2 log (the ex-crisis by-start sd: power 0.24, gas 0.26). This is a ceiling, since it also contains the shocks that arrive after the trade.
   - Make it rise after high-volatility episodes, in the direction Bessembinder-Lemmon give and as the 2023-H2 deliveries show (+0.45 to +0.51). The exact link is a GAP.
   - Per F11, do not hard-code a positive mean that makes hedging systematically dear or cheap; centre it near zero and carry the range.
4. **Products.**
   - Generate F(t,d) daily to at least S+4, about 2.5 years. Day-ahead, weekend, week, month, quarter, EFA season and year are averages of F(t,d) over their delivery days.
   - Peak is a load-shape-weighted average using a peak/base ratio factor. Its level and dynamics are a GAP.
   - Overlapping products are then consistent by construction (Kiesel et al. 2009). The cap's 12-month basket is one more average, so the world's own Ofgem-style series can be graded against the published one.
5. **The forward is the market's conditional expectation, not the world's future.**
   - The world must not be able to make F equal realised spot. The validation target is the measured ex-crisis 12-month log RMSE: about 0.24 for power and 0.27 for gas. The with-crisis figures are 0.68 and 0.78.
   - A world whose forward misses by much less is a world the supplier can see through.

**On the epistemic wall.**
- In models 2 and 3, the current state (χ, ξ, s) is a deterministic function of today's curve. A real market does reveal its current expectation through the curve, and that is legitimate for the supplier to see. What must stay hidden is:
  - (a) every future shock;
  - (b) the true values of the parameters (μ_ξ, κ, the regime state, the crisis switch, any hidden long-run level);
  - (c) the premium π, which is not separable from expectation without hindsight.
- So the world should form published forwards from a **market agent's filtered estimate** of the state, a Kalman filter on the observables a market has (Schwartz-Smith 2000 §4), plus π. It should not form them from the world's true state.
- If the world draws a latent regime or a long-run level, the market forward should learn it with a lag, never be handed it.
- The supplier sees the published products and history only. It never sees F(t,d) for days the market does not trade, never sees π, and never sees the true κ.

### GAPs

1. **No multi-tenor GB curve** (month, quarter, season) for gas or power, 2016-2025. Without one, PCA, κ from the curve, σ_i(τ), seasonal Samuelson and the seasonal-spread factor's parameters are all unmeasured. Would settle: ICE Endex/NBP settlement history (licensed, and kept out of the company), or a free source of season prices such as the Ofgem WMI monthly charts if digitisable.
2. **Samuelson by tenor:** unmeasured, for the same reason. The model gets it from κ. Grade later against published commodity vol term structures (Bessembinder et al. 1995, *J. Finance* 50; Jaeck & Lautier 2016, *Energy Economics* 55), to be read in full first.
3. **Forwards before Feb 2021:** none, so the only ex-crisis forward sample is Feb-Jun 2021 plus Jul 2023 to Jun 2026, about 3.4 years. The premium has n = 9 (power) and n = 6 (gas) independent delivery years. Every premium figure here has a standard error about as large as itself.
4. **GB power day-ahead 2021+** is not cached. SSP stands in, which inflates power's weekly spot vol (1.91) and biases the power Fama slope toward 1. Would settle: N2EX/EPEX day-ahead or Elexon MID beyond 2020-12.
5. **Peak/base ratio and its dynamics:** no data.
6. **The premium's link to volatility, and its winter skew,** for GB: the cited literature (Haff et al. 2008; Bunn & Chen 2013) was not re-fetched this session. Read it before fixing π's dynamics.
7. **The convenience-yield/storage link for NBP:** the seasonal spread's dependence on storage fill (GIE AGSI+ EU and GB storage) is unmeasured. Rough's effect is already a GAP on the NBP page.
8. **Carbon forward curve:** the UK ETS figure is a one-year-ahead futures average, with no term structure. This needs Fork C.
9. **The weekly broker averaging** in Ofgem's series may damp weekly vol relative to a settlement price. Lag-1 autocorrelation of about 0 suggests the effect is small, but it is not measured against a settlement series.

---

## C. Dependence between gas, power, carbon and weather

*Fork C, 2026-12-10. Every fitted number below excludes the 2021-07-01 to 2023-06-30 crisis (the director's ruling of 10 Dec). Crisis values are shown only for contrast and are labelled as such. Measured with read-only scripts `/tmp/secC/build.py`, `a1.py`–`a6.py`, run from the repo root (numpy/scipy only: statsmodels and arch are not installed, so ADF, Engle–Granger, Johansen, GARCH, DCC and the copula likelihoods are hand-coded, and their critical values are cited).*

**Series and windows.** Gas is daily SAP (`sim/gas_data/sap_daily.csv`, 2018-01-01 to 2025-12-31). Power is the daily mean of the half-hourly System Sell Price (`elexon_ssp_full.json` plus `elexon_ssp_live_rolling.json`). It is an **imbalance price, not day-ahead**, and so noisier. The cached day-ahead Market Index (APX/N2EX MID, 2016-09 to 2020-12) is used as a cross-check where it overlaps. Weather is the national mean of the four `sim/weather_data/C*.csv` cells (`load_national_daily`). Wind output is AGWS onshore plus offshore, and demand is INDO; both run to 2025-06-07. Carbon is the 116 UK ETS auctions (`uk_ets_allowance_auction_clearing_prices_2021_2025.json`, 2021-05 to 2025-12) and the merit-order carbon table (`carbon_price_in_month_gbp_per_tonne`). Forwards are Ofgem's weekly 12-month baseload broker averages (`sim/data/ofgem_forward_weekly_{gas,electricity}.csv`, 2021-02+). Windows: **pre** = 2018-01 to 2021-06; **post** = 2023-07 to 2025-12 (weather pairs end 2025-06); **crisis** = 2021-07 to 2023-06, for contrast only.

### C.1 What our pages already establish

| Page | Establishes for dependence | Leaves open |
|---|---|---|
| `how_gb_gas_and_power_prices_move_2026-10-25.md` | The spark and dark spread conventions (power − gas/0.4913, clean spark subtracts carbon). Gas set the price 65.4% of the time in 2017 and about 85% in 2024. Spike periods are low-wind (1.1 against 3.4 GWh per period). | Its gap 5 (spark spread by year) and gap 6 ("no GB daily gas-power correlation and no price-per-GW-of-wind elasticity was found"). **Both are measured below.** |
| `how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md` | SAP responds to temperature with a negative sign every year: 0.24–1.15%/°C in calm years, about 3%/°C in 2018 and 2022, r = −0.15 to −0.41. A still week raises gas burn and NBP. | The temperature effect is not split between heating, wind and gas-for-power. Wind→gas is not measured. |
| `how_the_gb_electricity_price_forms_2026-11-24.md` | The mechanism: merit order on residual demand, gas SRMC = (gas + carbon × EF)/η, carbon worth £8.5–37.6/MWh at the margin (2017–2022), GB power below gas SRMC after the crisis because gas is off the margin more often. Continental wind moves GB-France spreads about 5× as much as GB wind. DESNZ's carbon cases move **against** the fossil-price cases by construction (§2a), and pairing carbon with gas is "named, not made". | A statistical model of how strongly gas, carbon and power co-move day to day. |
| `generating_weather_and_price_years_and_backtesting_them_2026-12-09.md` | `derive_price` makes power a consequence of weather and gas, never an independent draw. The HDD-anomaly/SAP-anomaly correlation in Nov–Mar is 0.37 (2018), 0.17 (2019–21), 0.42 (2022), 0.31 (2023–25). 2022 was a gas year, not a weather year. | A stochastic gas or carbon input for the chain. Today it is a uniform draw inside the DESNZ band. |
| `cold_snaps_arrive_in_blocks_and_britain_has_no_second_weather.md` | Cold tails are jointly dependent across GB cells, so independence understates the tail. | Cold together with still (temperature only). |
| `energy_stress_scenarios_june2026.md` | Qualitative: "independence assumption fails badly in tails". Cold snap, Norwegian outage and dunkelflaute can coincide. | No numbers. |
| `eu_uk_ets_carbon_price_series_2026-08-03.md` | Annual EUA auction VWAP 2016–2020, UKA from 2021. | **No daily carbon series before May 2021**, so carbon co-movement before 2021 cannot be measured. |
| `gb_traded_products…`, `uk_power_forward_curves…`, `the_worlds_synthetic_forward…`, `WEATHER_FORECAST_ERROR_BY_HORIZON.md` | Forward and product facts (Forks B and E). | The fuel correlation in forwards, measured in C.3.5 here. |

### C.2 Candidate models

**(a) Driver and driven: the causal ordering.** Gas is the GB marginal fuel, and GB takes the NBP price from continental and LNG markets. So gas drives power through the merit order, and carbon drives power through the clean spark. Weather drives demand, and wind and solar drive residual demand, which drive power. Weather also feeds weakly back into gas: cold days and gas-for-power burn on still days. Fezzi & Bunn (2009, *J. Energy Markets* 2(4)) fit a UK VECM of gas, carbon and power and find gas and carbon driving power. Asche, Osmundsen & Sandsmark (2006, *Energy Journal* 27(2)) find UK gas and electricity prices integrated in the long run. (Both are cited from the literature and were not re-fetched this session.) *Captures:* the direction a structural model needs. *Misses:* feedback within the GB system (power→gas through gas burn), which the tests below bound. *Fitted by:* weak-exogeneity and Granger tests inside a VECM.

**(b) Cointegration and the spark spread (Engle–Granger 1987, *Econometrica* 55(2); Johansen 1988/1991; VECM).** ln power and ln gas share a stochastic trend, and the spark spread (or a log-linear combination) is stationary. *Captures:* the long-run anchor of power to fuel, and the speed at which power returns to it. *Misses:* time-varying betas as gas moves on and off the margin, and short-run weather noise. *Fitted by:* OLS of the cointegrating regression, ADF on its residual against MacKinnon (2010) critical values, the Johansen trace test, and an OLS VECM. *Data:* daily or weekly gas and power, several years per regime. Emery & Liu (2002, *J. Futures Markets* 22(2)) and Mjelde & Bessler (2009, *Energy Economics* 31(3)) report US cointegration of the same kind.

**(c) Time-varying correlation, DCC-GARCH (Engle 2002, *JBES* 20(3); Bollerslev 1986).** Univariate GARCH(1,1) per series, then a correlation that follows the lagged product of standardised shocks. *Captures:* correlation that drifts, and correlation conditional on volatility clustering. *Misses:* causality, levels and tails. *Fitted by:* two-step quasi-ML. *Data:* daily returns, 500+ days per regime.

**(d) Copulas and tail dependence (Joe 1997; Demarta & McNeil 2005, *Int. Stat. Rev.* 73(1); Patton 2006, *IER* 47(2)).** Gaussian (no tail dependence), Student-t (symmetric tail dependence λ that rises as ν falls), Clayton (lower tail) and Gumbel (upper tail). Benth & Kettler (2011, *Quantitative Finance* 11(3)) model the spark spread with a dynamic copula, and Grégoire, Genest & Gendron (2008, *Energy Risk*) apply copulas to energy price pairs. *Captures:* whether gas and power spike together more often than their correlation implies. *Misses:* dynamics, unless made conditional. *Fitted by:* pseudo-likelihood on ranks. **Caveat:** correlation measured in high-volatility days is biased upward by the volatility itself (Forbes & Rigobon 2002, *J. Finance* 57(5)), and Longin & Solnik (2001) give the exceedance-correlation alternative. So "dependence strengthens in stress" must be tested after correcting for that bias.

**(e) Structural, reduced-form and hybrid.**
- *Reduced-form* models draw correlated spot processes directly, for example a bivariate Schwartz–Smith model with correlated Brownian motions. They are easy to fit and to price forwards on. But a cold still day cannot *cause* a spike, and the merit-order nonlinearity is lost.
- *Structural* bid-stack models: Barlow (2002); Coulon & Howison (2009, *J. Energy Markets* 2(1)); Aïd, Campi & Langrené (2013, *Math. Finance* 23(3)); Carmona, Coulon & Schwarz (2013, *Math. Financ. Econ.* 7). Power = bid stack(demand, capacity; fuel prices, carbon). Stochastic fuels, carbon and demand are the drivers, and power's dependence on them is *produced* by the stack, not imposed. Carmona & Coulon (2014, in *Quantitative Energy Finance*) survey the family and argue it reproduces fuel–power correlation that changes with which fuel is marginal.
- *Hybrid* (Burger, Klar, Müller & Schindlmayr 2004, *Quantitative Finance* 4(1)): power = a function of stochastic load, plus a fuel-driven long-term factor, plus a mean-reverting short-term residual and spikes.

The world already holds the structural half in `sim/weather_price_chain.derive_price(temp, wind, cloud, doy, gas, carbon, …)`. So the hybrid only needs stochastic **gas and carbon** inputs and a **power residual** on top.

### C.3 Measured on our data

**C.3.1 Gas–power co-movement of log returns.** Daily returns use consecutive days, with day-of-week means removed. 95% CIs are from a 20-day block bootstrap.

| Window | Power series | Daily r [95% CI] | Daily Spearman | Weekly r (n) | Monthly r (n) | Log-level r |
|---|---|---|---|---|---|---|
| **pre (ex-crisis)** | SSP | **0.22** [0.17, 0.29] | 0.25 | **0.53** (182) | **0.77** (41) | 0.77 |
| pre (ex-crisis) | MID day-ahead-like, to 2020-12 | 0.27 [0.18, 0.38] | 0.27 | 0.60 (156) | 0.85 (36) | 0.83 |
| **post (ex-crisis)** | SSP | **0.10** [0.04, 0.17] | 0.20 | **0.07** (131) | **0.32** (29) | 0.29 |
| crisis (contrast) | SSP | 0.40 [0.24, 0.54] | 0.31 | 0.78 (104) | 0.95 (23) | 0.83 |

What the table shows:
- **Dependence grows with the time scale.** Daily moves are dominated by weather and imbalance noise in power. Monthly moves are dominated by fuel.
- **After the crisis, spot gas and spot power almost decouple at the weekly scale.** Gas varied less (the SD of daily ln SAP returns was 0.035 against 0.073 in 2018–21; crisis 0.176), wind grew, and gas was off the margin more often.
- **The fuel link is still there in the forwards.** C.3.5 shows the 12-month forwards co-moving at r = 0.61 in the same post window.
- **On the long monthly record**, the FRED EU gas proxy (converted at monthly FX) against monthly mean SSP gives monthly return r = 0.55 (2015-11 to 2021-06, n = 68) and 0.33 (post, n = 30). With the crisis included, it is 0.68 (n = 122). The FRED proxy tracks monthly SAP at r = 0.96, so it is a usable monthly stand-in for 2015–17.

**C.3.2 Cointegration, VECM and spark spread.** All series are in logs. MacKinnon 5% critical value for the Engle–Granger residual ADF: −3.34. Johansen trace 5% critical values: 15.49 for r = 0 and 3.84 for r ≤ 1.

| Window, frequency | ADF ln gas / ln power | Cointegrating slope β (se) | EG residual ADF t | Johansen trace r=0 / r≤1 | Residual half-life |
|---|---|---|---|---|---|
| **pre, daily** (n=1,273) | −1.05 / −3.05 | **0.620** (0.015) | −9.59 | 252.8 / 4.58 | 1.1 days |
| **pre, weekly** (n=183) | −1.03 / −0.98 | **0.616** (0.021) | −3.81 | 46.0 / 1.07 | 1.5 weeks |
| **post, daily** (n=914) | −2.72 / **−7.60** | 0.838 (0.091) | −10.45 | 212.8 / 10.70 | 0.9 days |
| post, weekly (n=132) | −2.46 / −7.56 | 0.760 (0.195) | −9.30 | 63.7 / 5.29 | 0.4 weeks |
| crisis, daily (contrast) | −3.03 / −3.74 | 0.805 (0.020) | −6.55 | 121.0 / 14.37 | 1.6 days |

- **Before the crisis, this is textbook cointegration.** Weekly ln gas and ln power are each I(1), the residual is stationary, and Johansen finds exactly one cointegrating vector (1, −0.60).
- **After the crisis, cointegration cannot be identified.** Power is already stationary over 2.5 years (ADF −7.6), and Johansen rejects r ≤ 1, meaning both series behave as stationary in this window. The β = 0.84 (se 0.09) is a levels elasticity, not a cointegrating vector. Over a short calm window, gas has not wandered far enough to reveal one.

VECM on daily logs (pre-crisis window, error-correction term from the Engle–Granger fit, 5 lags):

| Equation | α on error correction (se) | Granger: other series' lags |
|---|---|---|
| Δ ln power, pre | **−0.531** (0.049), t = −10.9 | gas → power F = 2.87, p = 0.014 |
| Δ ln gas, pre | **−0.008** (0.014), t = −0.6 | power → gas F = 1.12, p = 0.35 |
| Δ ln power, post | −0.522 (0.053), t = −9.8 | F = 1.92, p = 0.088 |
| Δ ln gas, post | −0.006 (0.004), t = −1.4 | F = 0.70, p = 0.63 |
| crisis (contrast) | power −0.377; gas −0.000 | gas→power p = 3e-5; power→gas p = 0.67 |

**Gas is weakly exogenous in every window.** Power does all the adjusting, closing about half the gap each day, and power does not Granger-cause gas. This is the driver/driven ordering, measured: **gas is a driver, power is driven.**

Clean spark spread on daily SSP: SSP − SAP/0.4913 − carbon × 0.1829/0.4913.
- Pre: mean **£3.5/MWh**, SD 14.3, negative on 37% of days, ADF t = −13.5, half-life 0.6 days.
- Post: mean **−£6.7/MWh**, SD 29.3, negative on 58% of days, half-life 0.7 days.
- Crisis (contrast): mean 14.2, SD 56.3.

The post-crisis negative mean agrees with the electricity page's finding that power sits below gas SRMC. A daily levels regression of SSP on SAP and carbon gives a SAP coefficient of **2.14 (se 0.06) pre** and **2.31 (0.17) post**, against 1/0.4913 = 2.04 for full pass-through at 49% efficiency. The carbon coefficient is **0.45 (0.04) pre** and 0.20 (0.14) post, against an implied 0.37. In pounds, then, the merit order passes gas through about one for one at a CCGT's efficiency. The constant elasticity of 0.6–0.8 in logs is the same fact seen through a non-gas intercept.

**C.3.3 Time-varying correlation and tails, gas–power daily returns.**

| | pre (n=1,268) | post (n=912) | crisis (contrast, n=727) |
|---|---|---|---|
| GARCH(1,1) gas a / b | 0.240 / 0.759 (near-IGARCH) | 0.109 / 0.867 | 0.610 / 0.389 |
| GARCH(1,1) power a / b | 0.242 / 0.589 | 0.785 / 0.214 | 0.294 / 0.448 |
| DCC a / b | 0.051 / 0.544 | 0.008 / 0.983 | 0.036 / 0.885 |
| LR test DCC vs constant correlation (χ²₂, 5% = 5.99) | 5.1 (**not significant**) | 2.9 (**not significant**) | 6.7 (significant) |
| Conditional correlation mean [p5, p95] | 0.22 [0.14, 0.30] | 0.11 [0.00, 0.20] | 0.35 [0.23, 0.51] |
| Kendall τ / Spearman, raw | 0.169 / 0.247 | 0.130 / 0.195 | 0.212 / 0.306 |
| Best copula by log-likelihood (raw returns) | t, ν ≈ 8 (55.6) > Gumbel (53.9) > Gauss (46.1) > Clayton (26.3) | t ≈ Gauss (ν → 50) | t, ν ≈ 5 (54.5) |
| Best copula on GARCH-standardised returns | t, ν ≈ 15 (38.4) ≈ Gauss (36.6) | Gauss | t, ν ≈ 8 |
| t-implied tail dependence λ (raw / standardised) | 0.047 / 0.006 | 0.000 / 0.000 | 0.132 / 0.058 |
| Empirical λ lower/upper at q = 0.05 (independence = 0.05) | 0.19 / 0.25 | 0.07 / 0.11 | 0.28 / 0.17 |
| Spearman: calm days (gas trailing vol below median) / stress days (top quintile) | 0.22 / 0.33 | 0.16 / 0.34 | 0.21 / 0.42 |
| Stress minus calm, 95% block-bootstrap CI | [−0.04, 0.25] | [0.05, 0.32] | [0.01, 0.38] |
| **Pearson in stress after Forbes–Rigobon correction** (calm value in brackets) | **0.09** (0.19) | **0.10** (0.10) | 0.12 (0.18) |

- **Ex-crisis, correlation does not need to be dynamic.** DCC does not beat a constant correlation in either calm window. Only the crisis shows significant time variation.
- **The tail dependence is volatility clustering, not copula tail dependence.** On raw returns the t-copula is preferred, with modest joint tails. Once GARCH clustering is removed, the Gaussian copula is as good, with ν ≈ 15 and λ ≈ 0.
- **Stress raises the raw correlation, and that rise is almost all heteroskedasticity bias.** After the Forbes–Rigobon correction, stress correlation equals or falls below calm correlation in every window.
- So on the ex-crisis record, **dependence does not strengthen in stress beyond what shared volatility produces.** The crisis is the exception: its DCC and t ν ≈ 5 do show stronger joint tails. That is a regime property, and belongs to the crisis regime, which is OFF for the next period.

**C.3.4 Weather pairs.** Each variable is taken as an anomaly against its own centred 31-day mean. CIs are from a block bootstrap.

| Pair (x → y) | Window | r [95% CI], all months | r, Nov–Mar | Slope (se), all months |
|---|---|---|---|---|
| temperature → ln gas | pre | −0.29 [−0.36, −0.20] | −0.33 | **−1.25%/°C** (0.12) |
| | post | −0.23 [−0.32, −0.14] | −0.29 | **−0.65%/°C** (0.10) |
| | crisis (contrast) | −0.24 | −0.34 | −2.51%/°C |
| temperature → ln power | pre | −0.14 [−0.24, −0.03] | −0.35 | −1.6%/°C (all); −3.8%/°C (Nov–Mar) |
| | post | −0.09 [−0.18, +0.04] | −0.31 | −4.3%/°C (Nov–Mar) |
| wind output (GW) → power £/MWh | pre | −0.19 [−0.32, −0.06]; Spearman −0.25 | −0.16 | **−1.32 £/MWh per GW** (0.19) |
| | post | −0.40 [−0.61, −0.28]; Spearman −0.53 | −0.34 | **−3.58 £/MWh per GW** (0.31) |
| wind output → ln power | pre / post | −0.26 / −0.47 | −0.24 / −0.52 | −2.8% / −6.3% per GW |
| wind output → ln gas | pre / post | −0.04 [−0.21, 0.10] / −0.12 [−0.20, −0.04] | +0.08 / −0.23 | −0.16% / −0.24% per GW |
| temperature → wind speed (cold–still) | pre / post | +0.18 / +0.29 | **+0.37 / +0.51** | +0.11 / +0.16 m/s per °C |
| demand (GW) → power £/MWh | pre / post | +0.35 / +0.45 | +0.37 / +0.40 | +2.6 / +6.4 £/MWh per GW |

Daily structural regression of SSP on SRMC = (SAP + 0.1829 × carbon)/0.4913, wind output and INDO demand:

| Window | SRMC coefficient (se) | Wind, £/MWh per GW | Demand, £/MWh per GW | R² (SRMC alone) | n |
|---|---|---|---|---|---|
| **pre** | **1.00** (0.03) | **−1.27** (0.14) | +0.70 (0.09) | 0.60 (0.56) | 1,231 |
| **post** | **0.88** (0.08) | **−2.49** (0.21) | +3.37 (0.26) | 0.39 (0.19) | 706 |
| crisis (contrast) | 1.09 (0.03) | −4.58 (0.50) | +2.48 (0.46) | 0.74 (0.71) | 666 |

**Cold and still together, Nov–Mar.** Days in the bottom quintile of both temperature anomaly and wind output:
- They occur 1.57× (pre) and 1.99× (post) as often as independence implies (crisis: 1.54×).
- On those days SSP sits +£25.1/MWh above its monthly mean pre-crisis (n = 31), against +£6.6 for cold-only days, −£0.2 for still-only and −£3.4 for neither. Post-crisis it is +£16.1 (n = 24).
- Gas on the same days is +3.3% pre and +1.8% post.

The samples are small, but the sign agrees with the gas and electricity pages, and with Thornton et al. (2017, *Environ. Res. Lett.* 12:064017) on GB cold, still winter weather (not re-fetched).

**C.3.5 Carbon, and the fuel link in the forwards.**

| Pair | Window | n | Pearson | Spearman |
|---|---|---|---|---|
| UKA auction-to-auction Δ ln vs Δ ln SAP (5-day means over the same interval) | **post** | 62 | **+0.35** | +0.26 |
| | crisis (contrast) | 50 | +0.02 | +0.22 |
| | all 2021-05 to 2025-12 | 115 | +0.10 | +0.26 |
| UKA vs Δ ln SSP | post | 62 | +0.11 | +0.21 |
| Ofgem 12-month forwards, weekly Δ ln gas vs Δ ln power | 2021-02 to 2021-06 (pre) | 22 | 0.51 | 0.43 |
| | **post** | 131 | **0.61** | 0.59 |
| | crisis (contrast) | 104 | 0.88 | 0.83 |
| Forwards, ln E on ln G: slope (se) / EG ADF t | post | 131 | 0.778 (0.027) / −2.10 (**not cointegrated at 10%**) | |

- **Carbon co-moves weakly and positively with gas over two-week intervals** (rank correlation about 0.2–0.26). Mansanet-Bataller, Pardo & Valor (2007, *Energy Journal* 28(3)) find the same short-run direction for EUAs (not re-fetched).
- **That is the opposite sign to DESNZ's long-run scenario pairing**, where high fossil goes with low carbon (electricity page §2a). These are two different quantities: the short-run correlation of innovations, and the long-run scenario coupling. The model must hold them separately.
- **No daily carbon series is held before May 2021**, so carbon is not measured in the pre window.
- **The 12-month forwards show the fuel link that weekly spot hides post-crisis (0.61 against 0.07).** The forward strips weather noise.

### C.4 Recommendation for this layer

**Use the hybrid (Burger et al. 2004; Carmona & Coulon 2014). Do not use a reduced-form joint draw of gas and power.** The measurements support it directly:
- gas is weakly exogenous and power error-corrects to it;
- SSP passes SRMC through at a coefficient of 0.88–1.00;
- wind and demand enter with the merit-order signs;
- dependence ex-crisis is near-Gaussian and near-constant once volatility is modelled.

Layer by layer:

1. **Drivers, drawn by the world and hidden from the supplier:**
   - **Gas**: the log-level process from Fork A, with its innovations as drivers.
   - **Carbon (UKA)**: a log-level process with innovations correlated to gas, **ρ(gas, carbon) ≈ 0.25, range 0.10–0.35**. That is post-crisis, n = 62, two-week horizon, and Spearman 0.26 is the central value. Its long-run level comes from the DESNZ band (Fork B/E). The scenario-level pairing of gas case with carbon case stays a curriculum choice, as the electricity page says (G9).
   - **Weather**: Fork D.
2. **Weather → gas coupling:** a deterministic term on the daily gas log-deviation, **−1.0%/°C (range −0.5 to −1.6) on temperature anomaly** (pre −1.25 ± 0.12, post −0.65 ± 0.10, Nov–Mar −0.6 to −1.6), plus **−0.2%/GW (range 0 to −0.3) on wind-output anomaly**. The gas innovations stay **independent of weather apart from these terms**. Weather explains under 10% of daily gas variance (r² ≤ 0.11).
3. **Power, driven:** `derive_price(temp, wind, cloud, doy, gas, carbon, …)` as it stands. It already holds the merit-order nonlinearity, so gas–power dependence that changes with the margin *emerges* and is not imposed. Add a **power residual**: a mean-reverting term with a half-life of **about 1 day** (EG residual 0.9–1.1 days; clean spark 0.6–0.7 days), with spikes and negatives from Fork A, and **independent of the gas innovations** once the chain is applied. The weak-exogeneity result (gas α ≈ 0) means power must never feed back into gas.
4. **Validation targets: properties the generated world must reproduce, never tune to.** Each is ex-crisis, measured above:
   - daily gas–power return r 0.22 [0.17, 0.29] pre and 0.10 [0.04, 0.17] post;
   - monthly r 0.77 pre and 0.32 post;
   - one cointegrating vector, slope 0.62 ± 0.02, in 2018–21-like years;
   - SRMC pass-through 0.9–1.0;
   - wind −1.3 to −3.6 £/MWh per GW, rising with the wind fleet;
   - cold-and-still joint frequency 1.5–2.0× independence, with a power premium about 3–4× that of cold-only days pre-crisis;
   - forward gas–power weekly r about 0.6;
   - no DCC significance ex-crisis.

   These go to Fork E's stylised-facts checklist. Because the chain's wind coefficient depends on the fleet, the wind elasticity is a **check of the chain's fleet path**, not a free parameter.
5. **Copula and DCC: do not build them ex-crisis.** Gaussian dependence of innovations, with GARCH volatility in the gas driver (Fork A), reproduces the measured joint tails. When the crisis regime is switched on (1 in 20), its own dependence is tighter: t-copula ν ≈ 5, mean conditional correlation 0.35, gas–power monthly r 0.95. Keep that as a regime parameter set, not a change to the calm model.

**The epistemic wall.**
- The world holds, latent: the gas and carbon factor paths, the innovation correlations (drawn per world from the ranges above, so the supplier cannot read them off the code), the power residual and its spikes, and the regime state.
- The supplier sees only what a real supplier sees: SAP and NBP history, SSP and day-ahead outturn, published weather and forecasts, the UKA auction results, and the published forwards.
- Every dependence measured here was measured from observables, so a real supplier could estimate it too. That is lawful, and it is why the generated world's dependence must sit inside these ranges rather than be tighter: a tighter world would let the supplier predict power from gas better than reality allows.
- The post-crisis decoupling of weekly spot (r 0.07) beside coupled forwards (0.61) is the hidden variability the director asked for. Most of the supplier's short-run power risk is weather and residual noise that the fuel curve does not reveal.

### C.5 GAPs

1. **GAP: day-ahead power after 2020.** The cached MID ends 2020-12, so every post-crisis figure uses SSP, an imbalance price. On 2018–20, MID gives higher correlations than SSP (daily 0.27 against 0.22, monthly 0.85 against 0.77), so the post-crisis spot figures are likely understated. *Settled by:* Elexon MID or N2EX/EPEX day-ahead for 2021–2025.
2. **GAP: carbon before May 2021, and daily carbon at all.** The UKA series is fortnightly auctions, and EUA is held only as annual VWAP (the EEX daily auction file was read but not kept). *Settled by:* keeping the EEX 2012–2025 daily auction file (already fetched once) for an EU-period gas–carbon–power fit; UKA secondary-market daily prices are behind ICE.
3. **GAP: post-crisis cointegration.** 2.5 years is too short and too calm to identify it. The pre-crisis vector (0.62) is the only identified one, and whether it holds after the fleet change is unknown. *Settled by:* more years, or a structural argument via the chain (C.4.3 makes it emergent, which sidesteps the question).
4. **GAP: gas before 2018 at daily resolution.** The pre-2018 dependence uses only the monthly FRED proxy (r = 0.55 monthly, 2015-11 to 2021-06). *Settled by:* daily NBP day-ahead (Fork E data gap).
5. **GAP: continental coupling.** NBP–TTF and GB–continental power spreads move GB prices (the electricity page found continental wind moves the GB-France spread about 5× as much as GB wind does). None are measured here. *Settled by:* TTF daily and an interconnector-flow driver.
6. **GAP: attribution of temperature → gas** between heating demand, gas-for-power and wind. *Settled by:* daily NTS demand by sector (as the gas page already says).
7. **The cold-and-still conditional means rest on 16–31 days per window.** Read them as signs and orders of magnitude, not parameters.
8. **Method caveat:** the copula fits use a τ-inverted ρ with ν profiled on a grid (2–50), and the DCC and GARCH fits are Gaussian quasi-ML with Nelder–Mead. Both are adequate for model selection, not for publishing standard errors on ν or the DCC parameters.

---

## D. Weather as a stochastic driver

Tags: **[measured]** computed on this machine on 10 Dec 2026 from the files named, read-only, scripts under `/tmp/sD/`;
**[page]** settled by an existing page; **[lit]** a published model, cited from the literature and **not re-read on
10 Dec** (author, year, journal given so the next session can fetch it); **GAP** where nothing establishes the value.

**The crisis rule, applied to weather.** The 2021-07 to 2023-06 window is a gas regime, not a weather regime (2022 had
the lowest HDD of 2016-2024, `generating_weather...` §2). Every fit below excludes it anyway, as ruled, and gives the
with-crisis value beside it. In every case the difference is inside the standard error. That is the expected result,
and it confirms the exclusion costs the weather layer nothing.

**Data used.** (1) `sim/weather_long_record/C1-C4.csv.gz`: 1980-01-01 to 2025-12-31 at the four sites (London,
Manchester, Glasgow, Cotswolds), one instrument (`era5_seamless`), 16,802 days, 16,072 after excluding the crisis.
"National" means the mean of the four sites, which is what the price chain reads. (2) `sim/weather_data/C*.csv`,
2016-01 to 2025-06, as a cross-check only. It is a different instrument and must not be spliced onto (1)
(`generating_weather...` §4.2). (3) `sim/weather_world/daily.csv.gz`, the 1,248-cell store, 2016-2025: HadUK
temperature, and ERA5/IFS wind that changes instrument on 1 Jan 2017 (GAP 6 of that page), so wind is used from 2017
only. (4) `sim/cache/neso_embedded_generation.json` (embedded wind and solar output **and capacity**, half-hourly,
2016-2025) and `sim/cache/neso_historic_generation_mix.csv` (transmission `WIND`, `SOLAR`, 2009+), for fleet wind and
solar. `sim/hh_data/*.csv` holds demand load shapes, not weather, so it is not used here.

### What our pages already establish

- **`generating_weather_and_price_years_and_backtesting_them_2026-12-09.md`.** *Establishes* that NESO and ERAA
  resample whole historical weather years. It also establishes that daily weather generators under-disperse at monthly
  and annual scale (Wilks & Wilby 1999), that resampling cannot exceed the record, that 1980-2025 is pinned at the four
  sites, and that the 10 Dec backtest missed warm on HDD in 5 of 7 held-out years because the pool had no trend.
  *Leaves open:* any trend term, any fitted daily process, cell history before 2016, and ERA5 before 1980.
- **`cold_snaps_arrive_in_blocks_and_britain_has_no_second_weather.md`.** *Establishes,* from HadUK Oct-Mar
  1991-2025, that 51.3% of cold-decile days fall in runs of 5 days or more (0.45% if independent), that the mean
  cold-decile lift across cell pairs is 7.21 with a minimum of 2.81, and that the national cold-and-still coupling is
  +0.507 with a 2.34x decile lift (from `W1_COUPLED_WEATHER_CASCADE_DISCOVER`). *Leaves open:* wind persistence,
  trend in spell length, and a parametric model that reproduces the runs.
- **`WEATHER_FORECAST_ERROR_BY_HORIZON.md`.** *Establishes* day-ahead national demand forecast MAE of 1.7-4.2%, and
  wind forecast error confounded by a metering-scope bias (WINDFOR against FUELINST), from two weeks of 2026 data.
  *Leaves open:* σ(horizon) beyond 30 h, seasonal and sub-seasonal skill, and an unconfounded wind error. This is the
  page that sizes what the supplier may know (epistemic wall, below).
- **`how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md` §6** and **`how_the_gb_electricity_price_forms_2026-11-24.md`.**
  *Establish the mechanisms:* gas demand follows National Gas's Composite Weather Variable (temperature plus wind
  chill), and power price follows residual demand (demand less wind and solar). *Leave open* every weather parameter.
- **`how_gb_gas_and_power_prices_move_2026-10-25.md` §5.** Gives the 2021 Elexon spike statistic (wind 1.1 against
  3.4 GWh per period). *Leaves open* (its gap 6) a GB price-per-GW-of-wind elasticity. That belongs to Fork C.
- **`energy_stress_scenarios_june2026.md`.** Covers the January 2026 cold snap (wind down to 2 GW on 8 Jan) and the
  Nov 2024 Dunkelflaute as narrative stress cases. *Leaves open* how often each happens.
- The remaining pages on the steer's list (traded products, forward curves, synthetic forward, carbon) say nothing
  about weather dynamics beyond noting that the cold-spell multiplier is off in the synthetic forward.
- **Code, not a page.** `sim/weather_engine.py` already holds a national AR(1) with a two-regime innovation covariance
  on 2016-2025, plus a Cholesky regional overlay. Nothing in the price generators reads it.

### Candidate models

**D1. Temperature as CAR(p) / OU with seasonal mean and seasonal volatility.** The model is
T(t) = Λ(t) + X(t), with Λ(t) = a + b·t + Σ Fourier terms. The residual X is AR(p), the discrete form of a
continuous-time CAR(p). Its innovation σ(t)·ε has σ²(t) as a truncated Fourier series.
- **Captures:** the seasonal cycle, warming, day-to-day persistence over about 3-10 days, and higher volatility in
  winter.
- **Misses:** low-frequency (monthly to annual) variance, so it under-disperses. Skew that differs by season. Regime
  persistence such as blocking highs.
- **Fitted by:** OLS for Λ, then AR order chosen by BIC, then OLS of squared residuals on Fourier terms for σ².
- **Data:** decades of daily means.
- **Cited:** [lit] Benth & Šaltytė-Benth (2007), *The volatility of temperatures and pricing of weather derivatives*,
  Quantitative Finance 7(5) 553-561 (Stockholm: AR(3) / CAR(3), σ² with Fourier terms). Benth & Šaltytė-Benth (2005),
  Applied Mathematical Finance 12(1) 53-85 (OU with non-Gaussian noise). Alaton, Djehiche & Stillberger (2002),
  Applied Mathematical Finance 9(1) 1-20 (OU, monthly σ). Campbell & Diebold (2005), JASA 100(469) 6-16 (seasonal
  mean, long AR, seasonal GARCH volatility). Härdle & López Cabrera (2012), Applied Mathematical Finance 19(1)
  (AR(3) across many cities).

**D2. The same model plus a slow (monthly-scale) factor.** Adds an AR(1) on monthly anomalies to D1, or conditions
D1's parameters on a monthly index.
- **Captures:** the overdispersion D1 misses, and with it the year-to-year spread of HDD that a tariff and a hedge are
  actually exposed to.
- **Misses:** the physical cause, mainly the NAO and blocking. Its variance has to be calibrated, not derived.
- **Cited:** [lit] Hansen & Mavromatis (2001), *Correcting low-frequency variability bias in stochastic weather
  generators*, Agricultural and Forest Meteorology 109, 297-310. Katz & Parlange (1998), J. Climate 11 (the
  overdispersion phenomenon). Wilks & Wilby (1999) [page].

**D3. Wind as a transformed Gaussian AR / CAR.** Takes √w or wᵏ to near-normality, then applies a seasonal mean and
σ and an AR(p).
- **Captures:** persistence, seasonality, and the Weibull-like marginal after back-transform.
- **Misses:** regime structure (calm blocking highs against the Atlantic storm track), and multi-day low-wind spells
  beyond the AR's reach.
- **Cited:** [lit] Brown, Katz & Murphy (1984), *Time series models to simulate and forecast wind speed and wind
  power*, J. Climate Appl. Meteor. 23, 1184-1195 (power transform plus AR). Benth & Šaltytė-Benth (2010),
  J. Applied Statistics 37(6) (CAR for wind). Cannon et al. (2015), Renewable Energy 75, 767-778 (33 years of GB
  reanalysis wind power extremes and persistence).

**D4. Joint temperature-wind-solar as a multivariate AR with a seasonally varying innovation correlation, or a
weather-regime Markov chain driving it.**
- **Captures:** the still-cold coupling, which reverses sign by season.
- **Misses:** asymmetric tail dependence if the copula is Gaussian (measured below).
- **Cited:** [lit] Thornton, Scaife, Hoskins & Brayshaw (2017), *The relationship between wind power, electricity
  demand and winter weather patterns in Great Britain*, Environ. Res. Lett. 12, 064017: high-demand days are on
  average low-wind, but blocked easterly patterns give windy cold days too. Bloomfield et al. (2016), ERL 11 124025.
  Weather-regime approaches: van der Wiel et al. (2019), ERL 14 094010.

**D5. Spatial field: national factor plus spatially correlated cell residual,** with correlation that decays with
distance (exponential), or PCA/EOF factors.
- **Captures:** the "no second weather" synchrony.
- **Fitted by:** cell anomaly correlations against distance, and an eigen-decomposition.
- **Data:** the cell store. This is what `weather_engine.py` pass 2 approximates with four sites.

**D6. Block resampling of history (the ruled 25 Oct method), whole years or k-NN days.**
- **Captures:** every joint structure for free: multivariate, spatial, skew, regimes.
- **Misses:** the trend (unless years are shifted), and any day or year beyond the record.
- **Cited:** [lit] Rajagopalan & Lall (1999), WRR 35(10). Politis & White (2004). NESO and ERAA practice [page].
- **Data:** the longer record is the lever. ERA5 is published from 1940 [lit: Hersbach et al. (2020), QJRMS 146,
  1999-2049; the 1940-1958 back-extension was released by ECMWF in 2023, and pre-1979 fields carry fewer satellite
  observations]. Open-Meteo was checked to reach 1980 by request; 1940 was not tried (GAP D2).

**D7. Solar as a clearness-index process.** Daily clearness index (or capacity factor over its seasonal envelope) as
a bounded AR or a Markov transition matrix, driven by cloud.
- **Cited:** [lit] Aguiar, Collares-Pereira & Conde (1988), Solar Energy 40(3) 269-279 (Markov transition matrices
  for daily radiation). Pfenninger & Staffell (2016), Energy 114 (Renewables.ninja PV).

### Measured on our data

**Table D-1. National daily mean temperature, seasonal mean plus trend**
(Λ = a + b·t + 2 harmonics, t in years from 2000; Newey-West s.e., lag 60) [measured]

| Fit | n days | a (°C at 2000) | Trend °C/decade (s.e.) | Annual amplitude °C |
|---|---|---|---|---|
| 1980-2025, crisis excluded | 16,072 | 9.50 (0.06) | **0.27 (0.045)** | 6.22 |
| 1980-2025, with crisis | 16,802 | 9.51 | 0.30 (0.041) | 6.23 |
| 1980-2018 (the backtest window) | 14,245 | 9.48 | 0.24 (0.059) | 6.23 |
| Annual means, OLS, 1980-2024 | 45 years | — | 0.285 (0.057) | — |
| By site, crisis excluded: C1 London / C2 Manchester / C3 Glasgow / C4 Cotswolds | 16,072 | 10.57 / 9.33 / 8.49 / 9.59 | 0.33 / 0.27 / 0.20 / 0.29 (s.e. 0.04-0.05) | 6.69 / 6.10 / 5.73 / 6.37 |

- A third harmonic adds nothing (coefficients -0.01 and 0.04, s.e. 0.08).
- The short 2016-2025 store (`sim/weather_data`) gives the same harmonics (amplitude 6.20) and a mean of 10.14 °C.
  That agrees with the long-record intercept carried forward by the trend (9.50 + 0.027 × 20.5 = 10.05).
- [lit] The Met Office's *State of the UK Climate* series (Kendon et al., Int. J. Climatol., annual) reports UK
  warming of the same order since the 1980s. Its figure was not re-read here.

**Table D-2. AR order for deseasonalised national temperature, crisis excluded** [measured]

| Model | Coefficients (s.e.) | BIC |
|---|---|---|
| AR(1) | 0.801 (0.005) | 13,762 |
| AR(2) | 0.950, -0.185 | 13,210 |
| **AR(3)** | **0.972, -0.297, 0.119 (0.008, 0.011, 0.008)** | 12,982 |
| AR(5) | 0.974, -0.306, 0.143, -0.049, 0.036 | 12,977 |
| AR(3), GLS on σ(t)-scaled residuals | 1.004, -0.323, 0.116 | lowest of AR(1-5) |

- With the crisis included, AR(3) is 0.971, -0.297, 0.119.
- On 1980-2018 alone, AR(3) is 0.967, -0.288, 0.117.
- On the 2016-2025 store, AR(3) is 0.973, -0.314, 0.097 and is also BIC-best.
- AR(3) is the choice: AR(5) wins unweighted BIC by 5 points and loses once the residuals are scaled by σ(t). The
  same order is what Benth & Šaltytė-Benth found for Stockholm.
- **CAR(3) form** (α₁ = 3−b₁, α₂ = 2α₁−b₂−3, α₃ = α₂−α₁+1−b₃): α = (2.028, 1.354, 0.207). The eigenvalues are
  -0.215 (a slow mode, e-folding 4.7 days) and -0.907 ± 0.377i (fast, damped).
- The AR(1) equivalent is φ = 0.801, κ = 0.221 per day, half-life **3.1 days**.
- Autocorrelation of the deseasonalised temperature at lags 1, 2, 3, 5, 7, 10, 15, 30 days: 0.80, 0.58, 0.44, 0.28,
  0.20, 0.11, 0.05, 0.03.

**Table D-3. Seasonal volatility**
(σ²(t) = c₀ + Σₖ Fourier terms, on AR(3) residuals, crisis excluded) [measured]

| Term | c₀ | cos 1 | sin 1 | cos 2 | sin 2 | cos 3 | sin 3 | cos 4 | sin 4 |
|---|---|---|---|---|---|---|---|---|---|
| Coefficient (°C²) | 2.240 | 1.410 | -0.095 | 0.536 | -0.284 | 0.103 | -0.114 | 0.032 | -0.088 |

R² of ε² on the terms: 0.064 with K=1, 0.076 with K=2, 0.077 with K=4. **K=2 is sufficient.**

Implied innovation σ by month, °C:

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.95 | 1.65 | 1.43 | 1.26 | 1.19 | 1.18 | 1.09 | 1.08 | 1.20 | 1.47 | 1.87 | 2.10 |

Winter σ is about 1.9x summer σ.

Standardised residuals after scaling by σ(t):
- Skew +0.19 and excess kurtosis 0.40 overall; skew +0.36 in DJF and +0.19 in JJA.
- Autocorrelation of z at lags 1-5 is under |0.035|.
- Autocorrelation of z² falls from 0.118 (raw ε²) to 0.069 at lag 1 once σ(t) is applied. A little volatility
  clustering remains, which Campbell & Diebold model as GARCH. It is small enough to leave out at first.
- **Skew sign.** The winter *level* anomaly is negatively skewed (-0.25; 1st percentile -7.8 °C, 99th +6.3) and the
  summer level anomaly is positively skewed (+0.63; heatwaves). The *innovations* are positively skewed in both
  seasons. A Gaussian AR cannot produce the winter cold tail's skew. Either skewed innovations by season (bootstrap of
  z by season) or a regime is needed.

**Table D-4. Does a daily model reproduce year-to-year spread? (overdispersion)** [measured]

The model is D1 with the AR(3) and σ(t) above, simulated for 1,000 years at the 2000 level, against the observed
record detrended to 2000. The observed sample is 41-45 years, crisis years excluded.

| Statistic | Observed | D1, Gaussian ε | D1, bootstrapped z |
|---|---|---|---|
| Annual HDD (base 15.5) s.d. | **166.8** | 133.6 | 131.2 |
| Annual mean temperature s.d. °C | **0.502** | 0.382 | 0.381 |
| Monthly mean anomaly s.d. °C / lag-1 month autocorrelation | 1.273 / **0.20** | 1.206 / 0.10 | — |
| DJF mean s.d. °C | 1.09 | 0.99 | 1.00 |
| Coldest 7-day mean per winter: mean / 5th percentile / minimum, °C | -0.52 / -3.91 / -4.78 | -0.68 / -3.55 / **-6.59** | -0.56 / -3.33 / **-8.28** |
| P(DJF mean ≤ 1.74 °C, the 2009-10 value) per winter | about 1 in 45 in the record | 0.3% | 0.7% |

**D1 under-disperses at annual scale by about 20% in s.d.,** a variance ratio of 1.7. That is Wilks & Wilby's
overdispersion, now measured on our data.

The missing variance is equivalent to a monthly-scale slow factor with s.d. of about **0.40 °C** (observed minus
simulated monthly variance = 0.164 °C²). Its month-to-month persistence must take the lag-1 monthly autocorrelation
from 0.10 to 0.20.

D1 also produces single cold weeks colder than anything in 1980-2025: down to -6.6 °C Gaussian and -8.3 °C
bootstrapped, against -4.8 °C observed. So D1 has the stochastic generator's advantage, tails history does not show,
and its defect, too few cold *winters*, at the same time.

**Table D-5. The warming trend and the 10 Dec backtest** [measured]

Analogue-year resampling of the 1980-2018 anomaly years onto a fitted seasonal mean, with or without the fitted
trend. HDD are for the first 365 days of each year, base 15.5 °C, four-site national mean. The band is the 5th-95th
percentile over 39 analogue years. Parameter uncertainty in the trend is not included.

| Year | Observed HDD | No trend: centre [band] | With trend: centre [band] |
|---|---|---|---|
| 2019 | 2,136 | 2,280 [2,044-2,635] in | 2,128 [1,921-2,415] in |
| 2020 | 2,016 | 2,280 **out (warm)** | 2,121 [1,914-2,408] in |
| 2021 | 2,176 | in | 2,113 [1,908-2,400] in |
| 2022 | 1,927 | **out** | 2,106 [1,901-2,393] in |
| 2023 | 1,962 | **out** | 2,099 [1,894-2,386] in |
| 2024 | 1,936 | **out** | 2,091 [1,887-2,378] in |
| 2025 | 1,944 | **out** | 2,084 [1,881-2,371] in |

- **Without a trend, 5 of 7 years fall warm of the band. This reproduces the 10 Dec failure.**
- With the 1980-2018 trend (0.24 °C/decade), all 7 fall inside.
- 5 of 7 still sit below the trend centre, so the trend fitted to 2018 is, if anything, slightly too slow.
- The trend moves annual HDD by about -7.5 per year (about -75 per decade).

**Table D-6. Wind: national 10 m wind (four-site mean), crisis excluded** [measured]

| Quantity | Value |
|---|---|
| Mean, s.d. and skew of daily wind | 4.14 m/s, 1.58, +0.71 |
| Transform | √w (anomaly skew 0.14) is better than raw (0.53) or log (-0.25) |
| Seasonal mean of √w | 2.002 + 0.124 cos + 0.029 sin (annual) |
| Trend | -0.0007 √(m/s) per year, about zero |
| s.d. of √w anomaly by month | Jan 0.44 … Jun-Jul 0.31 … Dec 0.43 (winter about 1.4x summer) |
| AR(1) | **0.574** (s.e. 0.006); half-life **1.25 days** |
| AR(3) | 0.619, -0.106, 0.058 (BIC-best with AR(4), which differs negligibly) |
| Autocorrelation at lags 1, 2, 3, 5, 7, 10 days | 0.57, 0.28, 0.17, 0.11, 0.07, 0.04 |
| Fleet cross-check, 2016-2025 | AR(1) of √(embedded wind CF) anomaly 0.564 (0.575 with crisis). AR(1) of √(transmission wind) anomaly 0.568. Correlation of four-site wind anomaly with embedded CF anomaly 0.943, with transmission 0.894. |

Fleet low-wind runs (transmission wind over its trailing-year 99th percentile, a crude CF proxy):
- Days under 0.15: 9.3%, in runs averaging 1.8 days with a maximum of 8; 43% of those days sit in runs of 3 or more.
- Days under 0.10: 4.3%, with a maximum run of 6.

**Wind decorrelates about 2.5 times faster than temperature.** Calm spells of a week exist, but they are rarer than
cold spells.

**Table D-7. Temperature-wind coupling** (temperature anomaly against √wind anomaly, crisis excluded; 95% CI from
Fisher z with effective n adjusted for autocorrelation) [measured]

| Season | Correlation (four sites, 1980-2025) | With crisis | Embedded wind CF, 2016-2025 | Transmission wind, 2016-2025 |
|---|---|---|---|---|
| DJF | **+0.528 [0.49, 0.56]** | +0.531 | +0.462 | +0.406 |
| NDJFM | +0.458 [0.43, 0.49] | +0.459 | — | — |
| JJA | **-0.253 [-0.30, -0.21]** | -0.257 | -0.251 | -0.246 |
| All days | +0.185 | +0.185 | — | — |

- In winter, cold days are still days. In summer, warm days are still days. **The sign reverses with the season,**
  so a single all-year correlation (0.19) is wrong in both seasons.
- In DJF the innovation correlation is 0.509, so the coupling is mostly same-day. The lagged correlations are 0.38
  at ±1 day and 0.25-0.28 at ±2.
- **Tail dependence is weaker than a Gaussian copula implies.** At the DJF 10% tails, P(cold decile and still
  decile) shows a lift of **1.96** (four sites), 2.07 (embedded CF) and 1.66 (transmission). A Gaussian copula at
  r = 0.528 implies a lift of 3.42. At 5% tails the observed lift is 2.52 against 5.22 implied.
- The coldest days are often windy easterlies (Thornton et al. 2017 [lit]; 1 Mar 2018). **A Gaussian joint model
  would overstate cold-and-still co-extremes by about 1.7-2x.** That error favours the supplier's risk, but it would
  make the world's Dunkelflaute-and-cold tail too frequent.
- This agrees with the existing 2.34x lift [page].

**Table D-8. Spatial correlation of daily anomalies across the 1,248-cell store** (crisis excluded; temperature
2016-2025, 2,923 days; wind 2017-2025, 2,557 days, √w; 70 cells with wind missing on most days dropped) [measured]

| Separation | Temperature mean r (5th percentile) | Wind mean r (5th percentile) |
|---|---|---|
| < 50 km | 0.988 (0.969) | 0.966 (0.895) |
| 50-100 km | 0.962 (0.929) | 0.920 (0.827) |
| 100-250 km | 0.901 (0.842) | 0.836 (0.730) |
| 250-500 km | 0.793 (0.695) | 0.644 (0.450) |
| 500-750 km | 0.622 (0.540) | 0.334 (0.218) |
| 750-1,200 km | 0.505 (0.452) | 0.161 (0.060) |
| e-folding length, r = a·exp(-d/L) | **L ≈ 1,180 km** | **L ≈ 520 km** |
| PCA: PC1 / PC2 / PC3 share of variance | **0.867** / 0.061 / 0.020 | **0.774** / 0.105 / 0.027 |
| Cell R² on the national mean: median (5th percentile, minimum) | 0.904 (0.634, 0.398) | 0.826 (0.372, 0.095) |

Four-site anomaly correlations, 1980-2025:
- Temperature: London-Glasgow 0.68, London-Cotswolds 0.96.
- Wind: London-Glasgow **0.39**, London-Cotswolds 0.95.

**Temperature is one national factor** (87% of variance), which agrees with the cold-snap page's lift of 7.2.
**Wind is more regional**: a north-south second factor carries 10%, and the correlation is near zero at the length
of the island. This matters for fleet output, which sits largely offshore and in Scotland. Four-site 10 m wind is a
proxy for it, with r = 0.89 against transmission output.

**Table D-9. Solar (embedded PV capacity factor, NESO, 2016-2025, crisis excluded)** [measured]

| Quantity | Value |
|---|---|
| Mean CF | 0.100 |
| CF by month | Jan 0.032 … May 0.167 … Dec 0.024 |
| Anomaly s.d. by month (CF) | Dec 0.015 … May 0.048 (scales with the envelope) |
| AR(1) of deseasonalised CF anomaly | **0.313** (weak persistence) |
| Correlation with four-site cloud cover | DJF -0.79, MAM -0.76, JJA -0.78 |
| Correlation with temperature anomaly | DJF -0.38 (clear winter days are cold), JJA **+0.37** |
| Correlation with transmission wind anomaly | DJF -0.10, MAM -0.17, JJA -0.20 |

### Recommendation for this layer

**A stochastic daily generator, D1 + D2 + D3 + D4 + D5, held against a whole-year-resampling benchmark (D6) and
graded by the same coverage test.** Neither alone is enough:
- The record has 45 winters, one 2009-10 and no 1963. Resampling cannot produce the cold tail a 10-year solvency
  question needs.
- D1 alone under-disperses by 20% at the annual scale and has the wrong winter skew.

**The generator:**

1. **National temperature.** T = 9.50 + 0.027·(yr−2000) + harmonics (−5.72, −2.45; 0.16, 0.51) + X.
   - X is AR(3) (0.972, −0.297, 0.119).
   - σ²(t) has K=2 Fourier terms (2.24, 1.41, −0.10, 0.54, −0.28).
   - Innovations are drawn from the empirical standardised residuals **by season** (to carry the skew), not Gaussian.
   - Ranges: trend 0.18-0.36 °C/decade (±2 s.e., NW). AR(3) coefficients ±0.02.
   - **Trend is the world's latent choice per run within that range.** The supplier sees only published climatology
     and published trend statements.
2. **Slow factor S.** A monthly AR(1) added to X with s.d. ≈ 0.4 °C and persistence chosen so that the annual-mean
   s.d. reaches 0.50 °C and the lag-1 monthly autocorrelation reaches 0.20 (observed). Calibrate, then verify; do not
   pick. A winter regime switch (blocked against zonal) is the physically grounded alternative. Decide that at build,
   against Table D-4.
3. **National wind.** √w with seasonal mean (2.002, 0.124, 0.029), seasonal σ (winter 0.44, summer 0.31) and AR(3)
   (0.619, −0.106, 0.058). No trend.
4. **Coupling.** The innovation correlation of temperature and wind varies by season, about +0.51 in DJF and −0.25
   in JJA. It should be interpolated by Fourier term, not stepped.
   - **The joint tail must not be Gaussian.** Target a DJF 10% joint lift of about 2.0 (range 1.7-2.3). A mixture by
     weather regime (blocked anticyclone: cold and still; easterly: cold and windy) is the route that matches both r
     and the lift. A Gaussian copula fails one of them by construction.
5. **Solar.** Clearness index driven by a cloud anomaly with AR(1) about 0.3. Correlated with temperature (−0.38 in
   DJF, +0.37 in JJA) and weakly with wind (−0.1 to −0.2).
6. **Cells.** Cell anomaly = loading × national factor + spatial residual.
   - Exponential correlation: L ≈ 1,180 km for temperature, ≈ 520 km for wind.
   - Plus a north-south second factor for wind (10% of variance).
   - Cell levels come from `cells.json` `level_c`, as now.
7. **Benchmark and grading.** Run D6 as a benchmark: whole years from 1980 onward (or 1940; GAP D2), each shifted by
   the trend. Grade both generators by the 9 Dec coverage rule plus these stylised facts, each in this section's
   tables:
   - annual HDD s.d. 167;
   - monthly autocorrelation 0.20;
   - winter level skew −0.25;
   - cold-decile ≥5-day spell share 51%;
   - wind AR(1) 0.57;
   - DJF temperature-wind r 0.53 with lift 2.0;
   - spatial e-folding lengths;
   - calm-run lengths.

**On the epistemic wall.**
- **The world keeps hidden:** the realised trend draw, the slow factor S, the regime path, every innovation, and the
  cell residuals.
- **The supplier observes:**
  - past weather (Met Office / ERA5-like published history);
  - published climatology and trend;
  - a **forecast** whose error grows with horizon as `WEATHER_FORECAST_ERROR_BY_HORIZON.md` measures for days 0-2;
  - beyond about 10 days, climatology plus at most a weak seasonal signal (GAP D4).
- **S is the component a real supplier cannot forecast well.** It is the main source of irreducible volume risk in a
  fixed tariff, which is exactly the director's "hidden variability".
- A world whose weather the supplier can predict from its own fitted AR beyond about a week (ACF at 10 days is
  0.11) is a defect.

### GAPs

- **GAP D1, the trend's future slope.** 1980-2025 gives 0.27 ± 0.045 °C/decade. Whether 2026-2035 continues
  linearly is a climate-projection question. UKCP18 regional projections would settle it (not read).
- **GAP D2, ERA5 1940-1979.** Open-Meteo was confirmed to reach 1980 by request only. Whether `era5_seamless` serves
  1940-1979, and how homogeneous pre-satellite 10 m wind is, are both unknown. A one-year test request per site and a
  comparison with the HadCET or HadUK monthly series would settle it. It adds 1947 and 1963 (the cold tail) to the
  benchmark pool. Temperature is the only defensible use; wind before 1979 is suspect.
- **GAP D3, cell wind before 2016 and the 2017 instrument step.** This is `generating_weather...` GAP 6. The spatial
  wind figures above are on IFS-era data only.
- **GAP D4, supplier forecast skill beyond 2 days.** We hold σ(horizon) for 0-73 h from two weeks of 2026 data. ECMWF
  medium-range skill (days 3-15) and seasonal skill for the winter NAO were not measured or read. [lit] Scaife et al.
  (2014), GRL 41, report useful seasonal NAO skill; that is not re-read. These figures set how much of S the supplier
  may glimpse.
- **GAP D5, fleet wind and solar capacity factors at fleet scale.** The transmission CF here is a trailing-percentile
  proxy, not output over installed capacity. Settle it with a capacity series (DUKES / REPD) or Renewables.ninja
  (Staffell & Pfenninger 2016 [lit]) for 1980+. Note that Staffell & Pfenninger found uncorrected reanalysis wind CF
  errors of −30% to +60% [page].
- **GAP D6, slow-factor mechanism.** Whether S is better carried by a monthly AR(1) or by a blocking-regime Markov
  chain was not tested. Fit both, then compare on Table D-4 and the cold-still lift.
- **GAP D7, Benth-family parameters for GB.** No published CAR fit for a GB site was read. Our fit is the first we
  hold; a published GB fit (for example in the weather-derivatives literature on London Heathrow, as in CME HDD
  contracts) would be the cross-check.
- **Not measured here:** half-hourly wind and solar shape within the day (the half-hourly layer already exists in
  `weather_engine.py`), precipitation, and humidity.

---

## E. Data, products, hidden variability and validation

Every fitted number below is measured on files this machine holds, read-only, by the scripts `/tmp/se_e/m1.py` to `m5.py` (10 Dec 2026). **"Excl crisis" means every observation from 2021-07-01 to 2023-06-30 is dropped, and so is any change that spans that window** (director's ruling, 10 Dec). The with-crisis value is given for contrast where it differs. Literature tagged **[lit]** is cited from the standard reference. It was not re-fetched on 10 Dec.

### E.0 What our pages already establish for this layer

| Page | Establishes | Leaves open |
|---|---|---|
| `how_gb_gas_and_power_prices_move_2026-10-25.md` | The world's long gas proxy is monthly-flat, so it has no daily volatility (§0.1). NBP front-month monthly realised vol was 8-15% in 1997-2011, with a winter/summer ratio of about 1.3 (OIES). Counts of system prices above £500 by year and season. Published negative-hour counts for day-ahead. | Its gaps 1, 2, 4, 6 and 7: NBP vol by scale for 2016-25, half-lives and kurtosis, share of backwardated days, gas-power correlation, and forward RMSE by horizon. Several of these are measured below. |
| `how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md` | SAP is the only free licensed daily GB series, so SAP is the graded reference. The record's response of gas to temperature is in §6a. | Daily NBP-TTF basis, the summer-winter spread, JKM, and SAP before 2018. |
| `how_the_gb_electricity_price_forms_2026-11-24.md` | The merit-order chain from gas and carbon to power (fork C's subject). | Day-ahead power for 2021-25 is not held. |
| `gb_traded_products_and_the_term_structure_2026-12-09.md` | The traded product ladder (Ofgem CfI 2023). The 12-month forward sat between 0.64x and 1.83x of near power by quarter and was inverted in 40% of weeks (2021-25). | The inside of the curve: no month, quarter or season settlements. Gas near against far. |
| `uk_power_forward_curves_2016_2025.md` | Product list. Its 8-19% contango table is already marked unsourced. | Its whole term-structure table is unsourced. |
| `the_worlds_synthetic_forward_against_the_published_forward_2021_2025_2026-11-16.md` | The EWMA synthetic forward is unbiased over the whole record but has no term structure. From Feb 2021 the world hedges at Ofgem's published forward. | Every tenor other than the 12-month strip. |
| `eu_uk_ets_carbon_price_series_2026-08-03.md` | EUA annual VWAP for 2016-2024 from EEX auction files, and UK ETS statutory prices for 2021-25. Every UK ETS auction is in `uk_ets_allowance_auction_clearing_prices_2021_2025.json`. | Daily secondary-market EUA and UKA prices, and anything before 2012. |
| `cold_snaps_arrive_in_blocks_and_britain_has_no_second_weather.md` | Cold blocks are national, so there is no spatial diversification (fork D). | — |
| `WEATHER_FORECAST_ERROR_BY_HORIZON.md` | Demand day-ahead MAE is 1.7-4.2%, with no clean growth over 0-48h. Wind error SD is about 1.6-2.0 GW and roughly flat over 0-73h, but this comes from **two weeks** of data and has a scope confound (WINDFOR includes embedded wind; FUELINST does not). | A long sample, temperature forecast error, and every horizon beyond 73h. |
| `generating_weather_and_price_years_and_backtesting_them_2026-12-09.md` | ERA5 1980-2025 is pinned at four sites. FRED gas is genuinely monthly only from 2010. The coverage rule (5 of 7 held-out years inside the 5-95% band). The 10 Dec backtest failed. | Gas before 2018, a crisis base rate, published pass criteria. |
| `energy_stress_scenarios_june2026.md` | Named stress paths. | These are scenarios, not a distribution, so this layer has nothing to fit from them. |

### E.1 Data inventory: what is held, what could be fetched, what is missing

| Series | Granularity | Longest lawful record | Held on this machine | Status |
|---|---|---|---|---|
| GB gas SAP (NGT via ONS, OGL v3) | daily | 2018-01-01 onward | `sim/gas_data/sap_daily.csv`, 2,922 days to 2025-12-31 | Held. **GAP:** before 2018, NGT MIPI needs a login and the portal returned empty bodies. |
| NBP day-ahead (Heren/ICIS, Argus, ICE) | daily | 1996+ commercially | none | **GAP.** Paywalled. Ofgem WMI shows only a monthly day-ahead chart, its third-party data is carved out of the OGL, and it is "not to be relied on". It can be *read* as knowledge, never committed as data. |
| NBP month-ahead and season | daily | ICE, licensed | none | **GAP.** Same route. OIES NG60 publishes realised monthly vol for 1997-2011 (already on the 25 Oct page). |
| Ofgem forward, 12-month baseload strip, gas and power | weekly | 2021-02-01 to 2026-06-29 | `sim/data/ofgem_forward_weekly_{gas,electricity}.csv`, 283 weeks each. Delivery start is assigned to 274 (`ofgem_forward_weekly_with_delivery_start_2021_2026.json`). | Held. **GAP:** 2016 to Jan 2021, and every other tenor. |
| EU gas, IMF via FRED (TTF-based) | monthly | 1992-01 to 2026-10 | `sim/gas_data/fred_long_record/` with EXUSUK monthly FX 1971+ | Held. Genuine monthly variation exists only from 2010. Before 2010 it is a quarterly, oil-indexed level. |
| TTF front-month or day-ahead | daily | ICE Endex, licensed | none | **GAP.** It would serve as the cross-check on NBP basis. No open daily source has been located. |
| BEIS FFPA 2018 gas scenarios | annual | 2010-2040 | `sim/gas_data/beis_ffpa_2018/` | Held. Levels, not dynamics. |
| GB power, APX market index (MID) | half-hourly | 2016-09-19 to 2020-12-28 in cache | `sim/cache/elexon_mid_full.json` (APX rows with volume > 0) | Held. Elexon publishes MID after 2020. **GAP: 2021-25 is not pulled**, a fetch by the harness from the same endpoint. N2EX hourly day-ahead auction is licensed. |
| GB power, system sell price (imbalance) | half-hourly | 2015-11-07 to 2026-12-09 | `elexon_ssp_full.json` plus `elexon_ssp_live_rolling.json` | Held. It is the noisier imbalance price, not day-ahead. |
| GB power forwards beyond the 12-month strip (base, peak, M/Q/S) | daily | ICE, licensed | none | **GAP.** |
| UK ETS (UKA) primary auctions | fortnightly | 2021-05-19 to 2025-12-10 | `docs/market_research/uk_ets_allowance_auction_clearing_prices_2021_2025.json`, 116 auctions | Held. **GAP:** daily secondary UKA (ICE). |
| EU ETS (EUA) primary auctions | daily auction days | 2012-2025 (EEX archive zip) | Annual VWAPs only, on the 3 Aug page | Fetchable as documentation, but the daily rows were not kept. **GAP: 2005-2011.** Phase 1 (2005-07) collapsed to near zero by design flaw (no banking into Phase 2), so it is not a usable proxy for later dynamics. The Phase 2 secondary series is ICE-licensed. |
| Carbon Price Support | annual statutory | 2013+ | constant in `sim/forward_year_generator.py` (£18/t) | Held. |
| Weather, ERA5 (`era5_seamless`), four price-chain sites | daily | 1980-01-01 to 2025-12-31 | `sim/weather_long_record/C1-C4.csv.gz`, 16,802 days each | Held. **GAP:** whether Open-Meteo serves ERA5 for 1940-1979 was not tested. CDS needs an account, which is a real-world sign-up (G5). |
| Weather, 1,248 cells | daily | 2016-2025 | `sim/weather_world/daily.csv.gz` | Held. Two instruments: ERA5 in 2016, IFS from 2017 (12-09 page, GAP 6). |
| HadUK-Grid temperature | daily | Oct-Mar from 1991; all months from 2016 | `~/.cache/synthetic-enterprise/haduk_grid/` (270 files) | Outside the repo by design. Wind and sun are monthly only. |
| Wind and solar outturn (AGWS), FUELHH, demand (INDO) | half-hourly | 2016-2025 | `sim/cache/elexon_*` | Held. |
| Wind and demand forecasts (WINDFOR, NDF) | hourly, half-hourly | the API holds history | two weeks of 2026 in `weather_forecast_error_*_by_horizon.csv` | **GAP: a multi-year pull.** The endpoints are proven to work. |
| Temperature forecasts by lead | — | ECMWF/Met Office archives, licensed | none | **GAP.** |

No byte in this table is read by `company/` or `saas/` at run time (W6). The harness fetches documentation. The world reads its own record. The company reads only what crosses the seam (E.3).

### E.2 Candidate methods for this layer

**Forward = market expectation plus risk premium.** F_t(T) = E^P_t[S_T] + π_t(T).
- **Captures:** the bias the record shows, where forwards sit above later spot on average (Fama & French 1987; Bessembinder & Lemmon 2002 for power; Haff, Lindqvist & Løland 2008 for NBP, a premium of 4-20% annualised at 3-6 months, already on the 25 Oct page) [lit].
- **Misses:** the premium's sign changes with regime (Bessembinder-Lemmon: positive when demand variance and skew are high).
- **How fitted:** from the mean of log(realised/F) by horizon.
- **Data needed:** dated forwards by tenor. We hold only the 12-month strip.

**Partially observed latent state, filtered by the supplier.** The Schwartz-Smith short/long factors are estimated with a Kalman filter from futures prices (Schwartz & Smith 2000) [lit].
- **Captures:** exactly the director's "hidden variability". The world knows the factors; the supplier must infer them from prices.
- **Misses:** regime state, unless an MRS filter is added (Hamilton 1989) [lit].
- **How fitted:** maximum likelihood on the curve history.
- **Data needed:** several tenors. With one strip, the long and short factors are weakly identified.

**Rolling-origin evaluation.** Re-fit at each origin and forecast the next h (Tashman 2000, *IJF* 16) [lit].
- **Captures:** performance across regimes, not one cutoff.
- **Costs:** compute.

**PIT histogram.** The u_t = F̂_t(y_t) are i.i.d. U(0,1) if and only if the forecast distribution is correct (Dawid 1984; Diebold, Gunther & Tay 1998) [lit]. For ensembles, use the rank histogram (Hamill 2001) [lit].
- **Captures:** calibration. A U shape means too narrow; a hump means too wide; a slope means bias.
- **Misses:** sharpness. With overlapping h-step forecasts, u is autocorrelated, so test non-overlapping origins only.

**CRPS.** CRPS(F,y) = ∫(F(x) − 1{y ≤ x})² dx. It is proper, in the units of y, and has a closed form for an ensemble: E|X−y| − ½E|X−X′| (Matheson & Winkler 1976; Gneiting & Raftery 2007; Hersbach 2000) [lit].
- **Captures:** calibration and sharpness together.
- **How to use it:** report it as a skill score against climatology and against the published forward as a point forecast.

**Energy score and variogram score for the joint vector** (gas, power, carbon, temperature, wind). See Gneiting et al. 2008 and Scheuerer & Hamill 2015 [lit].
- **Captures:** dependence that marginal PIT and CRPS cannot see. The variogram score is the more sensitive of the two to a wrong correlation.

**Stylised-facts coverage.** For each statistic, the record's value is ranked among the same statistic computed on generated samples of equal length and window. This is the 9 Dec page's coverage rule, extended from annual means to dynamics.
- **Captures:** the director's "volatility at every time scale" (wavelet or variance-ratio terms).
- **Main strength:** the band comes from the generator's own sampling spread, so no pass band has to be picked by hand.

### E.3 Hidden variability on the epistemic wall

**What crosses today (read 10 Dec):**
- `SimInterface.get_forward_price` (`company/interfaces/sim_interface.py:230,717`). The live form passes the world's spot records to the engine's EWMA forward, so it is a deterministic function of history the supplier already holds.
- `monthly_wholesale_prices`.
- The hedge seam `company/interfaces/hedge_desk.py`. Two forwards cross there: the company's own belief, and the market quote, which is Ofgem's published strip from Feb 2021.
- `PointInTimeView` spot, forward and history, bounded by decision date.
- **No weather forecast object crosses the seam.** A grep of `company/` for weather or temperature forecasts found none. `point_in_time_view.py` lists weather as "left for a later pass".

**So today the supplier can predict the world's forward exactly. That is a defect against the steer.**

*Corrected (delivery seat, 10 Dec): seeing the published forward exactly is not the defect, because a real supplier sees it too. The defect is that the world's forward is only an EWMA of history the supplier already holds, so it carries no market expectation and no premium.*

**Proposed partition:**
- **The world draws and keeps:**
  - the long-run level (Schwartz-Smith ξ) and its drift;
  - the short-term deviation (χ);
  - the regime state, with crisis off for this period;
  - every future innovation (gas, carbon, weather) and the premium process π_t(T).
- **The supplier observes:**
  - spot history (SAP-like gas, day-ahead and imbalance power, weekly carbon);
  - the published forward ladder, F_t(T) = E[S_T | X_t] + π_t(T), with X_t the *current* latent state, never the future path;
  - weather observations and forecasts whose error matches the real one by lead.
- **Inference:** the supplier may invert the curve to estimate X_t (real traders do). What it cannot know is the future shocks or the size of the premium.

**Controls that prevent foresight (one leg each):**
1. **Future-seed invariance.** Re-draw every innovation after t with a different seed, and F_t must not change by a single bit.
2. **The partition can fire.** Assert that the forward error log(S̄/F) is non-zero in a positive share of draws *and* has the record's spread (below). A forward that equalled the outcome would pass leg 1 if it read the future through a cached path, so leg 2 is needed.

**Measured: how wrong the real forward was (target for the world's forward and the supplier's error).** The outcome is the mean of realised spot over the strip's 12 delivery months, against the published 12-month price at its trade week. Gas uses SAP; power uses SSP (noisier than day-ahead, which biases power error upward). Only fully observed delivery years are used.

| Fuel | Sample | Weeks | Lead (days) | mean log(real/F) | RMSE (log) | MAE | Naive spot RMSE | Share F > real |
|---|---|---:|---|---:|---:|---:|---:|---:|
| Gas | trade and delivery outside crisis (trades 2023-07 to 2024-11) | 72 | 48-135 | −0.09 | **0.27** | 0.21 | 0.23 | 0.60 |
| Gas | crisis-touching | 122 | 47-242 | −0.09 | 0.97 | 0.86 | 0.80 | 0.61 |
| Power | trade and delivery outside crisis (trades 2023-07 to 2025-08) | 110 | 48-135 | −0.07 | **0.24** | 0.17 | 0.30 | 0.56 |
| Power | crisis-touching | 57 | 47-242 | +0.09 | 0.99 | 0.95 | 0.89 | 0.54 |

- **The sample size must be read with these figures.** Weekly rows share delivery windows, so the non-crisis rows rest on about six cap-period starts (Oct 2023 to Jan 2025) and **roughly two independent delivery years**.
- **Reading:** a 12-month strip bought 2-4 months ahead missed realised spot by about ±25% (1 SD, log) in calm conditions and by about ±100% when the crisis was touched. The mean of −0.07 to −0.09 is consistent with a positive premium, but over a falling post-crisis market drift and premium cannot be told apart. **I cannot yet say** what the premium is.
- **No lead structure can be measured.** In non-crisis weeks every lead falls in 48-135 days. By bucket, gas 0-120d is RMSE 0.27 (n=60) and 120-240d is 0.26 (n=12); power 0.24 and 0.23. No growth with lead is visible, and the leads are too narrow to test.
- **Forward against naive spot.** For gas, the forward did not beat the trade-week spot (0.27 against 0.23). For power it did (0.24 against 0.30).
- **What the world must reproduce:** a forward whose error SD sits near these figures, and a supplier who cannot do better than the published forward on average.

**Weather forecast error (from `WEATHER_FORECAST_ERROR_BY_HORIZON.md`, two weeks, confidence L-M):**
- Demand day-ahead: SD of error 590-1,430 MW on about 26-29 GW, with no growth over 0-48h.
- Wind: SD about 1.6-2.0 GW, flat over 0-73h after removing the scope bias.
- **GAP:** temperature forecast error by lead, and skill beyond about two weeks. For the latter, the standard result is that skill tends to climatology after about 10-15 days, with modest seasonal NAO skill (Scaife et al. 2014) [lit, not read here]. Until a multi-year pull exists, the recommended default beyond 14 days is a supplier forecast equal to climatology plus the published forward.

### E.4 Measured on our data: the stylised facts

**Volatility by time scale, gas (SAP 2018-2025, log price):**

| Scale (overlapping k-day changes) | Ann. vol, excl crisis | Variance ratio VR(k) | Excess kurtosis | Ann. vol, with crisis |
|---|---:|---:|---:|---:|
| 1 day | 1.15 (n=2,178) | 1 | 136 | 1.95 |
| 7 days | 0.97 | 0.72 | 53 | 1.52 |
| 30 days | 0.73 | 0.40 | 13 | 1.17 |
| 91 days | 0.72 | 0.39 | 1.1 | 0.98 |
| 182 days | 0.75 | 0.43 | 0.7 | 0.89 |
| 1 day, also excluding 26 Feb-7 Mar 2018 | 0.90 | 1 | **5.8** | — |

- A variance ratio well below 1 means strong mean reversion at the daily-to-monthly scale.
- The kurtosis of 136 is one event: dropping the Beast from the East's ten days takes it to 5.8.
- By year, annualised daily vol was 1.21 (2019), 1.15 (2020), 0.97 (2023), 0.53 (2024) and 0.57 (2025). The calm years differ by a factor of two, so the level of volatility itself needs a slow stochastic or regime component.
- Monthly IMF/FRED EU gas in GBP:
  - 2010-2018: annualised 0.24 (n=107), kurtosis 1.9, winter/summer ratio 1.27. This agrees with OIES's 1.3.
  - 2010-2025 excl crisis: 0.40 (n=176).
  - With crisis: 0.55, kurtosis 7.7.

**Power (daily means):**
- **Clean day-ahead (MID APX, 2016-09 to 2020-12, wholly pre-crisis):**
  - daily SD around the month mean is £8.1 (19%), in line with UCL's published £6-13;
  - weekly-mean log change annualised 0.83 (n=171, kurtosis 4.2);
  - monthly-mean 0.40 (n=51);
  - weekly vol winter/summer 0.78.
- **SSP, excl crisis:** SD around month mean £21.6 (31%), weekly 1.60, monthly 0.59. The imbalance noise roughly doubles short-scale vol, so **grade a day-ahead generator on MID, not SSP**.

**Mean reversion (AR(1) by OLS; 95% interval from the asymptotic standard error; OLS φ is biased down at small n):**

| Component | φ | Half-life | 95% interval |
|---|---:|---:|---|
| SAP daily deviation from its month mean, excl crisis | 0.772 | **2.7 days** | 2.4-3.1 days |
| SAP monthly mean, excl crisis (n=70) | 0.965 | 19 months | 7 months to ∞ |
| FRED gas monthly, 2010-2018 (n=107) | 0.968 | 21 months | 8 months to ∞ |
| MID power monthly mean, 2016-20 (n=51) | 0.906 | 7 months | 3 months to ∞ |
| SSP power monthly mean, excl crisis (n=108) | 0.943 | 12 months | 5 months to ∞ |

This is the two-factor signature: a fast factor of a few days, and a slow factor whose half-life cannot be told from a random walk on our sample. That matches Schwartz-Smith's non-stationary long factor, so the slow factor should be modelled as a driftless random walk with a GAP on its drift.

**Clustering:**
- ACF of |r| for SAP, excl crisis: lag 1 = 0.38, lag 5 = 0.16, lag 20 = 0.07. With crisis: 0.51, 0.21, 0.13.
- MID: lag 1 = 0.40, lag 20 = 0.08.
- FRED monthly: lag 1 = 0.21 (2010-18).

**Seasonal vol (winter Oct-Mar / summer):**
- SAP daily 1.48 excl crisis (0.94 with); SAP weekly 1.73.
- MID weekly 0.78: power is *more* volatile in summer, from solar and low demand.

**Spikes and negatives:**
- SAP days above 1.5 times the trailing 30-day median: 0.65% of non-crisis days. They cluster: 2018 4, 2020 10 (low-price base), 2022 46.
- MID APX negative half-hours: 2017 41, 2018 18, 2019 60, 2020 334. Above £150: 2017 13, 2018 72, 2019 2, 2020 38.
- SSP negative half-hours: 2019 139, 2023 850, 2024 1,073, 2025 1,121.
- SSP above £500: 0-10 a year in 2017-20, 4-15 in 2023-25.
- Published day-ahead negative hours: 0 to 2018, about 190 in 2025 (25 Oct page).

**Samuelson effect (one point only):**
- Weekly log change of the 12-month strip against spot weekly-mean, excl crisis: gas 0.49 against 0.56 (ratio 0.88); power 0.36 against 1.90 (ratio 0.19, with spot on SSP).
- In the crisis: gas 0.95 against 1.77; power 0.76 against 2.09.
- **GAP:** vol against tenor needs at least three tenors.

**Correlations by regime:**

| Pair | Measure | Pre (2018-01 to 2021-06) | Crisis | Post (2023-07 to 2025-12) |
|---|---|---:|---:|---:|
| Gas-power | weekly-mean log change, SAP and SSP | 0.55 [0.44, 0.64], n=183 | 0.72 [0.61, 0.80], n=102 | 0.25 [0.09, 0.41], n=129 |
| Gas-power | monthly level, power on gas | slope 2.21, r=0.93 | 2.33, r=0.97 | 2.21, r=0.85 |
| Carbon-gas | fortnightly log change, UKA auctions | — | −0.09 (n=47) | 0.38 (n=59) |
| Carbon-power | fortnightly | — | 0.06 | 0.05 |

- The monthly slope of about 2.2 is close to 1/0.49 (heat rate), as the merit order implies.
- The post-crisis fall in weekly gas-power correlation is partly SSP noise. Re-measure on MID once 2021-25 is pulled.
- UKA annualised vol: 0.51 excl crisis, 0.48 in the crisis.
- HDD-SAP anomaly correlation in Nov-Mar is 0.17-0.37 in non-crisis years (12-09 page §2).

### E.5 The stylised-facts checklist (prereg draft)

**Pass rule for every row:** the record's statistic must lie inside the 5th-95th percentile of the same statistic on at least 200 generated paths of **identical length, window and crisis exclusion**. This is the coverage rule from the 9 Dec page. The band therefore comes from the generator's own sampling spread and is not chosen by hand. The "indicative band" column is the record's own 95% interval, where one could be computed, and is a sanity check only.

| # | Fact | Series, window (excl crisis) | Target on record | Indicative band |
|---|---|---|---|---|
| S1 | Daily gas vol | SAP 2018-25 | 1.15 ann. (0.90 without BfE) | 0.85-1.25 |
| S2 | Variance ratio, 30d and 91d | SAP | 0.40, 0.39 | 0.3-0.6 |
| S3 | Monthly gas vol | FRED 2010-18 / SAP | 0.24 / 0.55 | 0.18-0.60 |
| S4 | Day-ahead power weekly vol | MID 2016-20 | 0.83 | GAP: 2021-25 MID not pulled |
| S5 | Daily kurtosis, gas | SAP | 5.8 (136 with BfE) | must exceed 3 |
| S6 | Fast half-life, gas | SAP deviation from month mean | 2.7 days | 2.4-3.1 days |
| S7 | Slow half-life | SAP and FRED monthly | ≥7 months, not distinguishable from a random walk | lower bound only |
| S8 | Power monthly half-life | MID | 7 months | 3 months to ∞ |
| S9 | Vol clustering | ACF of \|r\| at lag 1 and 20, SAP | 0.38, 0.07 | lag 1 ≥ 0.2 |
| S10 | Seasonal vol ratio | SAP weekly / MID weekly | 1.73 / 0.78 | gas > 1, power < 1 |
| S11 | Gas spike-day share | SAP > 1.5x trailing 30-day median | 0.65% | 0.3-1.2% |
| S12 | Negative day-ahead hours a year | published | 0 (≤2018) to about 190 (2025) | by fleet year (fork C/D) |
| S13 | Samuelson, strip vol over spot weekly vol | gas | 0.88 | tenor slope GAP |
| S14 | Gas-power weekly correlation | pre-crisis | 0.55 | 0.44-0.64 |
| S15 | Power-on-gas monthly slope | all regimes | 2.21 | 1.9-2.5 (heat rate 0.49) |
| S16 | Carbon-gas fortnightly correlation | post-crisis UKA | 0.38 | GAP: n=59, no daily |
| S17 | Forward error, 12-month strip, lead 48-135 days | 2023-25 | log RMSE 0.27 gas, 0.24 power; mean −0.08 | about 2 independent years only |
| S18 | Winter/summer monthly vol | FRED 2010-18 | 1.27 | OIES 1.3 |

**Probabilistic scores beside the checklist:**
- **Rolling-origin backtest:** annual origins from 2019-01 to 2025-01 on the long weather and FRED records, and quarterly origins for daily SAP from 2019, each re-fitted on data to the origin with the crisis excluded from the fit.
- **At horizons** of 1 week, 1 month, 3 months and 12 months: report PIT histograms on non-overlapping targets and CRPS skill against two references, climatology and the published forward as a point forecast.
- **For the joint vector:** report energy and variogram scores.
- **A PIT histogram that passes coverage but is U-shaped is a fail.** The generator is then too confident.

### E.6 Recommendation for this layer

1. **Grade against MID day-ahead, not SSP.** Pull Elexon MID for 2021-25 through the harness as world record. It is a fetch, not a purchase.
2. **Spot and forward from one latent state.** The world's forward is E[S_T | X_t] + π_t(T), with X_t holding the fast factor, the slow factor and the regime. Fit the premium π as a GAP-labelled curriculum range, starting from the measured mean of −0.07 to −0.09 log at 2-4 months and Haff et al.'s 4-20% annualised. The supplier sees F, history and forecasts. Future shocks, the premium and the regime stay hidden.
3. **Two controls only:** future-seed invariance, and forward-error spread inside S17.
4. **Adopt S1-S18 as the prereg**, with generator-sampled bands and with PIT and CRPS on rolling origins. Report each held-out year and never only the pool.
5. **Add a weather-forecast object to the seam** whose error matches the real one by lead, as soon as a multi-month WINDFOR, NDF and temperature pull exists. Until then the supplier gets climatology.

### E.7 GAPs

1. Daily NBP day-ahead and month-ahead before 2018, and SAP before 2018. No open source. This blocks any daily fit spanning 2005-06 or 2008.
2. Daily TTF, for the NBP-TTF basis cross-check.
3. GB day-ahead (MID) for 2021-25: fetchable, not pulled.
4. Dated forwards by tenor (M/Q/S, base and peak) for both fuels, and anything before Feb 2021. Without them the Samuelson slope, the curve PCA and the lead structure of forward error cannot be measured.
5. Forward risk premium. The sample is about two independent post-crisis years in a falling market, so premium and drift are confounded.
6. Daily UKA and EUA secondary prices, and EUA before 2012. Phase 1 is not a usable proxy.
7. Weather forecast error: only two weeks of wind and demand. No temperature forecast error exists by lead.
8. ERA5 1940-1979: not tested on Open-Meteo, and CDS needs an account.
9. Slow-factor half-life: our sample cannot tell it from a random walk. Settling it would need daily or monthly NBP over two decades.

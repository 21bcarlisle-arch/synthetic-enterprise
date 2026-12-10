**Severity:** BLOCKING · **Lane:** G_data_learning · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Research a real stochastic model of gas, power, carbon, weather and their forward curves before building anything more

**Type:** STEER, through the advisor channel. The director's words, from chat, Thu 10 Dec:

- 12:11 GMT: "I think 1 in 20 is about right for crises, but for simplicity I suggest we turn that off for the next period. I'm not very happy with only using 2018 data though. I'm happy to ignore the crisis year as a kind of one-off and just use the other data, but really what I want is to understand gas price volatility and then have that drive electricity with other factors like carbon and so on, and then the weather drive the kind of shorter term stuff. So yeah, I want to sort of a coherent, integrated gas, electricity, wind and temperature model over 10 years. Is that what's being built?"
- 14:18 GMT: "Yes, let's start with knowledge. What I want is a real sort of, probabilistic or stochastic model. Let's research how to do a really good job of this, how to really model the sort of different types of volatility. The fact that probably it goes in little fits and starts, almost like a Fourier transform or something. I know that's not quite right, but I bet there are really good statistical methods for modeling this kind of time-based volatility. And remembering that we have forward prices as well, and those will be linked. You'll have backwardation, and they'll move more slowly over time. It's quite a complicated set of shaped products and drivers. What I want is a sophisticated statistical understanding of these products, so that we can model them and their interrelation, independent variables and dependent variables, their degree of dependence, and make sure to keep the sort of randomness and unpredictability in there, because that's the other thing, is it can't also on the supplier side, the supplier will try and predict these things, so there has to be sort of hidden variability as well. So yeah, it's really important to research this properly, the statistical techniques, the data themselves, the products that we need, the forecasting of those products. Yeah, do a really good research and knowledge job first, and look at the existing knowledge that we've got, right? We've already done a lot of knowledge on this, so I'm surprised that what's being proposed is so basic."

## His rulings in these words

- **The crisis regime is OFF for the next period.** Its entry value, when it is switched on, is **1 in 20 years**.
- **The 2021–23 crisis is left out of the fit** as a one-off, and labelled as such wherever a fitted parameter is published.
- **A coherent, integrated, stochastic gas, power, carbon, wind and temperature model over 10 years**, with forward curves linked to spot. Knowledge first. This replaces the 25 Oct "uniform draw inside the DESNZ band" for the gas level. That is his ruling being changed, so **the design comes back to him before it is built (G9).**
- **The backtest result of 10 Dec stands as the finding** that the current generator is too basic. He is right that the build under-used what is already known: `how_gb_gas_and_power_prices_move_2026-10-25.md` measured volatility by time scale, and `generating_weather_and_price_years_and_backtesting_them_2026-12-09.md` §3.2 names mean reversion, regimes and jumps. The build used none of it, because the 25 Oct design fixed the gas level as a uniform draw.

## The research: K8, deep, before any build

Run it as **five parallel forks** (opus, because each weighs evidence). Each writes one section of a single page:
`docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md`.

**Every fork starts from the existing pages and says what each already establishes and what it leaves open:**
- `how_gb_gas_and_power_prices_move_2026-10-25.md`;
- `how_the_gb_gas_price_forms_nbp_and_sap_2026-11-24.md`;
- `how_the_gb_electricity_price_forms_2026-11-24.md`;
- `gb_traded_products_and_the_term_structure_2026-12-09.md`;
- `uk_power_forward_curves_2016_2025.md`;
- `the_worlds_synthetic_forward_against_the_published_forward_2021_2025_2026-11-16.md`;
- `eu_uk_ets_carbon_price_series_2026-08-03.md`;
- `cold_snaps_arrive_in_blocks_and_britain_has_no_second_weather.md`;
- `WEATHER_FORECAST_ERROR_BY_HORIZON.md`;
- `generating_weather_and_price_years_and_backtesting_them_2026-12-09.md`;
- `energy_stress_scenarios_june2026.md`.

**Fork A: spot price dynamics and the shapes of volatility.** Assess for GB gas and power, against the measured stylised facts:
- mean reversion: Ornstein–Uhlenbeck, Schwartz 1997;
- two-factor short/long models: Schwartz–Smith 2000, a mean-reverting short-term factor plus a slowly moving long-term factor;
- seasonal means: Lucia–Schwartz 2002, with Fourier seasonal terms;
- jumps and spikes: Merton jump diffusion, Cartea–Figueroa 2005 on UK power;
- Markov regime switching for spikes: Weron's MRS family, Janczura–Weron;
- volatility clustering, the "fits and starts": GARCH and EGARCH, and stochastic volatility;
- multi-scale decomposition: wavelets and multi-resolution analysis. This is the right form of the director's Fourier intuition: volatility that differs by time scale and is not stationary.

For each, give what it captures, what it misses, how it is fitted, and the data it needs.

**Fork B: the forward curve and its link to spot.**
- Multi-factor forward-curve models: Clewlow–Strickland, the HJM-type family.
- PCA of the curve: level, slope and curvature, and how many factors GB gas and power need.
- The Samuelson effect: volatility rises as delivery approaches; far contracts move more slowly.
- Backwardation and contango: storage theory and convenience yield, seasonal winter–summer spreads, and the forward risk premium (forward against realised spot).
- GB's traded products: day-ahead, weekend, months, quarters, seasons and years; baseload and peak.
- How each forward is consistent with the spot model, so that spot and forwards come from one set of latent factors.

**Fork C: dependence between gas, power, carbon and weather.**
- Which variables are drivers and which are driven (gas → power through the merit order, carbon → power through the clean spark, weather → demand, wind and solar → power shape).
- Cointegration of gas and power (the spark spread, VECM).
- Time-varying correlation (DCC-GARCH).
- Tail dependence (copulas: Student-t, Clayton or Gumbel), and whether dependence strengthens in stress.
- Structural against reduced-form models, and the hybrid: a stochastic fuel and carbon layer feeding the world's existing merit-order chain (`derive_price`), in the tradition of Burger et al. 2004 and Carmona–Coulon.
- For each pair, say how strongly they depend, measured on our own data where we hold it.

**Fork D: weather as a stochastic driver.**
- Temperature as a CAR or Ornstein–Uhlenbeck process with seasonal mean and seasonal volatility (Benth and Šaltytė-Benth), with the warming trend (the 10 Dec backtest missed warm in 5 of 7 years).
- Wind as a stochastic process: persistence, the still-cold coupling, and spatial correlation across the world's cells.
- Solar.
- How a stochastic weather model compares with block resampling of history: the trade-off between realism and the tails history never shows.

**Fork E: data, products, hidden variability and validation.**
- **Data:**
  - the longest records we can lawfully use for each series, with their granularity: NBP day-ahead and month-ahead (Ofgem's wholesale market indicators and any longer public series), daily SAP from 2018, TTF as a cross-check;
  - GB power day-ahead and forwards (the existing curves page);
  - UK ETS 2021+ and EU ETS from 2005 as the proxy before that;
  - ERA5 weather from 1940.

  Name what is missing as a GAP. No real-world bytes enter `company/` or `saas/`.
- **Hidden variability (the director's point), on the epistemic wall:**
  - The world draws latent factors the supplier never sees: the true long-run level, the regime state and every shock.
  - The supplier sees only what a real supplier sees: history, published forwards and forecasts.
  - The world's forward curve must embed a market expectation plus a risk premium, not the world's own future. The supplier's forecast error must then be as large as the real one, measured against `WEATHER_FORECAST_ERROR_BY_HORIZON.md` and the forward-versus-realised record. A world the supplier can predict too well is a defect.
- **Validation:**
  - a rolling-origin backtest, not one cutoff;
  - probabilistic scoring: PIT histograms and CRPS;
  - a **stylised-facts checklist** the generator must reproduce, each measured on the record with the crisis excluded: volatility by time scale, fat tails, mean-reversion half-lives, volatility clustering, the Samuelson effect, seasonal volatility, spike and negative-price frequency, and the gas–power–carbon correlations by regime.

## What comes back to the director

1. **The page,** with each layer's recommended model, why, its parameters fitted on our data (crisis excluded) with ranges, and its GAPs.
2. **A one-page design proposal:** the integrated model, layer by layer, with what is a driver and what is driven, the latent variables the world keeps hidden, and what the supplier observes.
3. **The stylised-facts prereg** the build will be graded against.

**No build until he says yes to the design (G9).** The 9 Dec generator stays default OFF. The 400-account scaling work and the hidden-weights value run continue in parallel.

## Done

Delivery seat, 10 Dec 2026.

- **His answer is recorded** on `the-forward-year-backtest-failed-fit-to` as *changed*: crisis entry 1 in 20 years
  but OFF for the next period; the 2021-23 crisis left out of every fit; the band-tails fix replaced by a coherent
  stochastic model. The focus row that would have built the band tails and swept the crisis regime is retired to
  `not_now`, with this steer as its reason.
- **The research ran as five parallel Opus sections**, each starting from the eleven existing pages, and is on one
  page: `docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md`.
  Its §0 says where the sections agree, where two of them disagree (the gas long factor's volatility on spot
  against the 12-month forward) and the GAPs in build order.
- **The one-page design proposal:** `docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md`.
  Weather is the root (whole years resampled from 1980-2025 with a hidden warming trend); gas is a two-factor process
  with a hidden volatility state and a weather term; carbon is a slow separate factor; power stays derived through
  `derive_price` with a stochastic residual and spike layer; forwards are priced from the same hidden factors plus
  a premium.
- **The stylised-facts prereg**, landed before any build:
  `docs/staging/records/SEAT_PREREG_STYLISED_FACTS_THE_STOCHASTIC_WORLD_MUST_REPRODUCE_2026-12-10.md`.
  It has 15 core facts at most one of which may miss, a leak control, and a too-predictable fail.
- **The design is with him** on a new `for_the_director` row (G9). Nothing is built until he approves it. The one
  measurement that needs no approval (`derive_price`'s residual against the record) is handed on.

Decision: curriculum changed

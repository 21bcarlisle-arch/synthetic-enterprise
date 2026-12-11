**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** none (delivery-lane direction `research-a-stochastic-model-of-gas-power-carbon-weather`)
**Knowledge:** `generating-weather-and-price-years` -- K8 page `docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md` §E.4

# Prereg: the stylised facts the stochastic world must reproduce

*Delivery seat, 10 Dec 2026, for the director's steer of 10 Dec. Written and landed BEFORE any model in the design
proposal (`docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md`) is built, so no
generated path exists yet. Every record value below was measured on 10 Dec with the crisis (Jul 2021-Jun 2023)
excluded. The values and scripts are in the page's §E.4 and §E.6, with §B.3 for the forwards and §D.4 for
weather.*

## The test

For each fact, generate **M = 1,000 world paths** over exactly the calendar span the record value was measured on
(gas and power: 2018-01 to 2021-06 plus 2023-07 to 2025-12, with the world's fleet of those years). Compute the
statistic the same way on each path. **The record passes if it lies inside the generated 2.5-97.5 percentile
band.** Paths of the same length carry the same sampling noise as the record, so no effective-n correction is
applied.

## Gated: the core facts (15)

| # | Fact | Record value (calm) |
|---|---|---|
| 1-2 | Variance ratio of the 30-day and 365-day log change, gas | 0.39 / 0.32 *(corrected 11 Dec: 0.39 is E.6's 91-day VR; the 30-day is 0.40, and the grade uses 0.40. K8 page A.9)* |
| 3-4 | The same, power (daily mean SSP) | 0.019 / 0.007 |
| 5-6 | Tail quantile ratio (q99-q01)/(q75-q25), gas / power | 6.77 / 7.67 (Gaussian 3.45) |
| 7-8 | Fast half-life (log price less its calendar-month mean, AR(1)), gas / power | 2.7 d / 0.6 d |
| 9-10 | ACF of absolute daily return at lag 5, gas / power | 0.15 / 0.09 |
| 11 | Gas-power weekly log-level correlation, by regime | pre-crisis 0.90, post-crisis 0.60 |
| 12 | Wind-power daily anomaly correlation, by regime | pre -0.24, post -0.47 |
| 13 | Temperature anomaly ACF at lag 1, and the 1980-2025 trend | 0.81; +0.30 °C/decade |
| 14-15 | sd of log(realised next 365 days / 12-month forward), gas / power | 0.24 / 0.24 |

**Pass rule: at most one core miss, and no core value outside the generated 0.5-99.5 band.** For a correct
generator with independent tests, that passes about 83% of the time [derived: binomial]; the tests are correlated,
so the true figure is not computed. Stated now so a fail cannot be read as bad luck afterwards.

## Before any fact is graded: two controls

1. **Leak control.** Re-draw every shock after day t. Everything the supplier observes at t must be byte-identical.
2. **Can-it-be-taken control.** The same re-draw must change the world's path after t. A world that refuses
   everything passes the leak control trivially.

## Too predictable fails

If the world's 12-month forward-error sd (facts 14-15) lies below the generated band's 2.5th percentile, the
world fails, whatever else passes. This is the director's hidden variability, as a test.

## Reported, not gated

- Excess kurtosis (gas 135.6, but 5.9 without 19 days around the Beast from the East; graded by the quantile
  ratio for that reason).
- ACF of squared returns; seasonal volatility (gas winter/summer 1.48; power 0.72, more volatile in summer); the slow
  half-life (7-19 months, which cannot be told from a random walk on this sample); the carbon rows (n = 50-62).
- Forwards [B.4]: slope of the 12-month forward on weekly spot (power 0.01-0.05, gas 0.35-0.45); the ratio of
  forward volatility to spot volatility (power 0.1-0.2, gas 0.6-0.7); at least one episode in which the gas
  winter-summer spread inverts.
- Weather [D.4]: inter-annual HDD sd 173 (detrended 1980-2018); wind lag-1 / lag-7 ACF 0.58 / 0.08; the
  temperature-wind correlation by season (DJF +0.53, JJA -0.25).

A reported miss is a finding with its direction, not a fail.

## Graded by year

Negative-price share of power half-hours, year by year 2019-2025, against the world's fleet: inside the band in at
least 5 of 7 years. This can only reject a badly wrong fleet response. Said so here, before any run.

## Rolling origin

Origins every 1 January and 1 July, 2019-2025, each fitted only on data before it, with the crisis removed. CRPS
skill against a no-change random walk and against climatology must be positive at 1 and 3 months. At 12 months it
is reported only, because the calm sample holds about two independent years. Origins whose horizon touches the
crisis are reported apart and are expected to miss with the crisis regime OFF.

## Predictions, written before any run

- The weather arm passes 13 and the HDD spread once whole-year resampling replaces the 7-14 day block (the block
  gives an HDD sd of 109 against 173 [measured, D]).
- Facts 14-15 are the most likely core miss, on the too-predictable side, because a forward built from the hidden
  state could read the state too well.
- Fact 11 post-crisis (0.60) is the second most likely miss. Calm years are not one regime, and the post-2023 fleet
  takes power off the gas margin more often.

## Gas fact 7, the one-variable medium-factor run: predictions filed 11 Dec, before the run

Two-factor gas misses fact 7 (2.68 d) outside the 99 band under both fits (K8 page A.9). The run adds ONE medium
factor, μ_t = ψμ_{t-1} + σ_μ z_t. It is observed in SAP and loaded into the forward by its own delivery-mean term.
Nothing else changes. The run refits jointly and regrades facts 1-2, 5, 7, 9 and 14 at M = 1,000 under all three
reversion labels.

- **A.9's prediction (seat, 11 Dec):** fact 7 comes inside the 95 band without pushing fact 1 out.
- **The worker's prediction (11 Dec, before any code):** it fails. Fact 7 stays outside the 95 band, and its
  generated median falls by less than 0.5 d. The reason: the statistic is the AR(1) of the price less its month
  mean. A medium factor with a half-life of weeks adds within-month persistence, so it can only lower the statistic
  by letting χ turn fast again, as in the SAP-only control. That control still gives a median of about 3.6 d. Fact 1
  stays inside. If this holds, the next one-variable run is the finding's second one: SAP observation noise held
  away from its zero bound.

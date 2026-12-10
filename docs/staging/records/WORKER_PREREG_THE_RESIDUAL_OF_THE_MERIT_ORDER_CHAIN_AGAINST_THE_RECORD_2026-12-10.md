**Severity:** RECORDED · **Lane:** W1_market_weather · **Atom:** `W1_6_physics_price_signal`

# Pre-registration: the residual of the merit-order chain against the record (2026-12-10)

Held by `derive-price-residual-against-the-record` (successor row `derive-price-residual-measured`).
Filed and landed before the measurement is run. It closes or narrows A GAP 5 of
`docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md`
and feeds C.5 item 1 (the ε term) and build step 1 of
`docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md`.

## What the residual is

ε_d = log(record price on day d) − log(`derive_price` on day d's own record inputs), from
`sim.weather_price_chain.derive_price_on_record()` in its default form, which returns `derived_price`
beside `real_ssp` on every aligned day. The record price is:

- **MID** (APX, `elexon_mid_full.json`, daily volume-weighted mean) where held, Sep 2016 to Dec 2020;
- **SSP** (daily mean of half-hours) everywhere, so the two can be compared on their overlap.

Each figure is labelled MID or SSP. Days with a non-positive daily mean are dropped and counted.
Half-hourly: ε_hh = log(half-hour price) − log(that day's derived price), positive half-hours only,
with the non-positive ones counted as the down regime's floor rather than dropped silently.

**Windows.** PRE = 2016 to 30 Jun 2021; CRISIS = 1 Jul 2021 to 30 Jun 2023, excluded from every fit
and reported only as a labelled row; POST = 1 Jul 2023 onwards.

## Predictions (written before any number was computed)

1. **Daily residual sd (log), SSP:** PRE about 0.28 (0.20-0.35); POST about 0.45 (0.35-0.55).
   POST above PRE.
2. **MID sd below SSP sd** on the same days (MID is a traded price without imbalance noise).
3. **Fast half-life of ε (AR(1) within non-crisis segments):** 2-5 days for SSP, longer than raw
   SSP's 1.1 d, because the chain's level errors (fleet, interconnector, outages) persist.
   A visible slow component: ACF at lag 30 above 0.1.
4. **Three regimes (Janczura-Weron style: base, up-spike, down), daily SSP:** up-spike share 3-8%,
   down share 3-8%. Spike odds rise with residual demand (positive logit slope) and the down odds
   rise with wind (positive slope); each slope's sign is the prediction, not its size.
5. **Mean of ε** within ±0.15 PRE (the chain was fitted on this record); POST mean not predicted.

A prediction that fails is kept beside the result.

## Result (10 Dec, after the prereg landed as 8863ef687)

Written up in §A.8 of the stochastic page. Predictions 1, 2 and 5 held: SSP sd 0.278 PRE / 0.483 POST, MID 0.205
below SSP 0.262, PRE mean −0.02. Prediction 3 **failed**: the half-life is 0.6 d (SSP) and 1.0-1.2 d (MID), not
2-5 d, and SSP's lag-30 ACF is 0.05. Prediction 4 was mixed: the down odds rise with renewables in every fit; the
shares are 2.0-2.8% PRE and 15% down POST; the up odds' sign on residual demand is not established.

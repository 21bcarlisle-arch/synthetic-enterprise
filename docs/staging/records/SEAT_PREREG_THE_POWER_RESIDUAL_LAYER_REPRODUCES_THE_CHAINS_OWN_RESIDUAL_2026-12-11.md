**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** none (delivery-lane direction `stochastic-market-model-build-remainder`)
**Knowledge:** `generating-weather-and-price-years` -- K8 page `docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md` §A.8

# Prereg: the power residual layer reproduces the chain's own residual

*Delivery seat, 11 Dec 2026. Filed BEFORE any generated residual exists.*

## What is being tested

Layer 4 of the approved design is `derive_price` × exp(ε). ε is drawn from the three-regime model that A.8 fitted on
SSP: an AR(1) base on the lagged residual, plus up and down components whose odds are multinomial logits in
residual demand and renewables, each standardised within its window. The parameters are A.8's own fit. It was re-run
on 11 Dec to recover the two logit intercepts and the standardisation means and sds, which the page does not print.
The re-run reproduced every printed A.8 figure to the last digit.

This is a test of the **generator against the fit it came from**, on the record's own residual-demand and
renewables days. It is NOT the 15-fact grade: facts 3-4, 6, 8, 10 and 12 need gas paths (step 3, another claim).

## Test

M = 1,000 paths of ε on the SSP PRE days and, separately, the POST days. Each statistic is computed as A.8
computed it on the record. The record passes if it lies inside the generated 2.5-97.5 band.

| Statistic | Record PRE | Record POST |
|---|---|---|
| sd ε | 0.278 | 0.483 |
| AR(1) φ (segment-demeaned) | 0.318 | 0.351 |
| p1 / p99 | −0.68 / +0.65 | −2.23 / +0.42 |
| excess kurtosis | 9.7 | 31.5 |
| ACF lag 7 | 0.16 | 0.03 |

## Predictions, written before any run

1. sd, φ, p1 and p99 pass in both windows. They are what the mixture was fitted to.
2. Kurtosis passes PRE. POST is the likeliest of the fitted statistics to miss: one outlier component (sd 2.5,
   11 classified days) carries it, so its band will be very wide, and the record could still sit in either tail.
3. **ACF at lag 7 FAILS PRE, with the record above the band.** An AR(1) with φ 0.32 leaves about 0 by lag 7. I
   think the record's 0.16 is a weekday pattern that the chain does not carry (page A.4 names the Lucia-Schwartz
   weekday term "if the chain does not already carry them"). If it fails, the next one-variable step is to measure
   the mean ε by day of week per window. A weekday term is added only if that measurement shows one.
4. Can-it-be-taken: on the same days, raising renewables by one window sd raises the generated down share. Lowering
   it lowers the share.

## Result (run 11 Dec, after the predictions above were written; `python3 -m sim.stochastic_power_residual`, 18 s)

3,331 record days kept, 6 non-positive dropped. M = 1,000.

| Window | Statistic | Record | Generated 2.5-97.5 | |
|---|---|---|---|---|
| PRE | sd | 0.278 | 0.259 to 0.300 | inside |
| PRE | φ | 0.318 | 0.262 to 0.351 | inside |
| PRE | p1 / p99 | −0.68 / +0.65 | −1.03 to −0.63 / +0.56 to +0.85 | inside |
| PRE | kurtosis | 9.7 | 4.5 to 11.9 | inside |
| PRE | ACF 7 | 0.161 | −0.05 to +0.05 | **MISS** |
| POST | sd | 0.483 | 0.354 to 0.597 | inside |
| POST | φ | 0.351 | 0.096 to 0.308 | **MISS** |
| POST | p1 | −2.23 | −1.92 to −1.13 | **MISS** (the record is deeper) |
| POST | p99 | +0.42 | +0.48 to +1.95 | **MISS** (the record is lower) |
| POST | kurtosis | 31.5 | 11.7 to 77.4 | inside |
| POST | ACF 7 | 0.033 | −0.08 to +0.09 | inside |

Generated down share: PRE 2.8%, POST 15.0%, which matches A.8's priors.

**Against the predictions:**

1. **Held for PRE. Failed for POST:** φ, p1 and p99 all miss. The cause is in the data. POST's "up" component is a
   symmetric Gaussian (sd 2.5) centred near zero, so it draws large POSITIVE outliers as often as negative ones.
   The record's are one-sided: its 12 lowest days run from −5.08 to −1.91, and its highest is +1.67 with the
   next at +0.52. The record's deep-down days also cluster: P(ε < −1 | the day before was < −1) = 0.29, against
   0.044 unconditionally. Regimes drawn independently each day cannot cluster, and the outlier draws break the
   AR chain, so the generated φ falls.
2. Kurtosis passed in both windows. The POST band is as wide as predicted.
3. **Failed as stated: the miss came, but its predicted cause is refuted.** PRE ACF at lag 7 is above the band,
   as predicted. The day-of-week means are real: PRE Sat −0.055 (se 0.017), Sun −0.093 (0.020); POST Sat −0.23
   (0.06), Sun −0.35 (0.07). But removing them moves the PRE lag-7 ACF only from 0.161 to 0.148. The record's
   PRE ACF is 0.32 / 0.19 / 0.12 / 0.09 / 0.10 / 0.12 / 0.16 / 0.15 at lags 1-8, then 0.14 at 10, 0.12 at 14,
   0.14 at 21, 0.05 at 30 and 0.07 at 60. That is a **slow component, with a half-life of weeks, carrying about
   12-15% of the PRE variance**. A.8 checked lags 1, 7, 30 and 90 and read it as absent. POST shows no slow
   component: ACF 0.03 or less from lag 4 to lag 14.
4. **Held.** POST down share is 8.2% / 14.9% / 23.8% at renewables −1 / 0 / +1 sd.

**What it means for the layer.** PRE's parameters are usable now, with one known miss: no slow residual
component. POST's are not yet a generator for forward years, which is exactly where POST is used. Three changes
are owed, each a one-variable refit graded on this same table:

- (a) a POST tail that is one-sided and persistent;
- (b) a slow AR component in PRE;
- (c) a weekday term, which is measured above and is large in POST.

The module stays default OFF, and nothing reads it.

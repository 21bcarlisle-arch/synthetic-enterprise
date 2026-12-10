# Design proposal: one stochastic model of weather, gas, carbon, power and their forward curves

*Delivery seat, 10 Dec 2026, for the director's steer of 10 Dec 14:18. A PROPOSAL: it changes his 25 Oct ruling
(the gas level as a uniform draw in the DESNZ band), so nothing is built until he says yes (G9). Evidence:
`docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md`
(sections in brackets). Grading: `docs/staging/records/SEAT_PREREG_STYLISED_FACTS_THE_STOCHASTIC_WORLD_MUST_REPRODUCE_2026-12-10.md`.
All fits exclude Jul 2021-Jun 2023. The crisis regime is OFF. When it is on, its entry rate is 1 in 20 years.*

## The layers, drivers first

| Layer | What drives it | Model | What the world keeps hidden | What the supplier sees |
|---|---|---|---|---|
| 1. Weather (temperature, wind, cloud, every cell) | nothing: it is the root | Whole years resampled from 1980-2025, every cell on the same source day, temperature shifted by a warming trend [D.6] | the trend slope, drawn once per run from Normal(0.30, 0.065) °C/decade; which source year each target year is | the past record, climatology, and published-quality forecasts with the real error by horizon |
| 2. Gas (NBP) | its own two factors, plus a weather term | Schwartz-Smith two factors in logs, a Fourier seasonal mean, a hidden calm/turbulent volatility state on the short factor, and a weather term on the short factor [A.4, C.5] | the long level, the short factor, the volatility state, every shock | realised day-ahead/SAP prices and the forward curve (layer 5) |
| 3. Carbon (UKA) | its own slow factor | A slow random walk in monthly steps, with shocks correlated with gas at 0 to 0.3 (a stated belief, not a measurement) [C.5] | the level and shocks | auction and secondary prices |
| 4. Power | gas, carbon and weather, through the merit order | `derive_price` unchanged, times exp(residual). The residual is a fast factor plus a three-regime spike layer whose odds depend on residual demand and the wind fleet [A.4, C.5]. *Corrected 10 Dec: the half-life was "about 1-2 days". Measured on the chain's own residual it is 0.6 d (SSP) and 1.0-1.2 d (MID). The sd is 0.28 PRE / 0.48 POST (SSP) and 0.21 (MID). The down regime rises from 3% to 15% of days with renewables, and up-spikes are 1-5% at daily resolution [A.8]* | the residual and its regime | realised prices and the forward curve |
| 5. Forward curves | the same hidden factors as layers 2-4 | Every product priced in closed form from the hidden state at the trade date plus a risk premium. A third, medium factor per fuel carries system tightness. A slow factor on the gas winter-summer spread lets it invert [B.4] | the state, the premium (central +3% at 12 months, range -5% to +10%) | the published ladder: day-ahead, months, quarters, seasons, years, baseload and peak |

**What stays as it is.** `derive_price`, the fleet path, and the 9 Dec generator, default OFF until this replaces it.

**What it retires, once approved.** The uniform band draw for the gas level; the 7-14 day weather block; the
fixed seasonal forward table and the always-positive √tenor premium in `generate_forward_price`.

## What I need him to decide

1. **Approve the structure above.** It replaces his 25 Oct gas design. That is a change to a ruling he made.
2. **The anchor for gas's long level over ten years.** The record cannot say whether the long level reverts (the
   CI runs from 5 months to never [A GAP 1]). **I recommend the DESNZ central projection as the level the long
   factor reverts to, with the reversion speed run at three labelled values (no reversion, a 5-year half-life,
   a 2-year half-life) as a sweep, never a chosen value**, the same way the crisis regime was to be swept. That
   keeps his band as the anchor and lets the randomness around it come from the fitted process.
3. **Nothing else waits on him.** The steps below are fidelity or measurement and go ahead in order once he says
   yes to 1.

## Build order after his yes

1. Measure `derive_price`'s residual against the record, so the power layer is fitted on the chain and not on raw
   price. This is measurement and goes ahead NOW, before his answer. *Done 10 Dec: page §A.8.*
2. Weather: whole-year resampling and the hidden trend, replacing the block. Regrade the weather arm on the
   10 Dec prereg.
3. Gas: the two-factor process with the weather term, fitted jointly to SAP and the 12-month forward. The two
   disagree on the long factor's volatility (0.54-0.63 on spot against 0.20-0.45 on the forward), and only a joint
   fit can settle it.
4. The power residual, then carbon, then the forward curve.
5. The seam: close the four weaknesses found in the audit (§0 of the page). The forward function's
   `delivery_date` must stop acting as the information cutoff; `monthly_wholesale_prices` needs an as-of date;
   the company's price history must read the world's generated years and not stop at 2025-06-07; and a weather
   forecast with the real error must reach the company.
6. Grade against the stylised-facts prereg. Publish nothing forward until it passes.

## The risks I see

- **Too predictable.** If the hidden state is too easy to read from the forward curve, the supplier will look
  skilful in a world that hands it the answer. The prereg makes this a fail, not a footnote.
- **Fitting on the imbalance price.** Every daily power figure is on SSP, which is noisier than day-ahead.
  Pulling Elexon MID 2021+ (public, not yet cached) comes before the power layer is fitted.
- **Calm is not one regime.** Gas volatility after 2023 is about half its 2018-21 level. Excluding the crisis does
  not leave a stationary record, and the volatility state has to carry that.

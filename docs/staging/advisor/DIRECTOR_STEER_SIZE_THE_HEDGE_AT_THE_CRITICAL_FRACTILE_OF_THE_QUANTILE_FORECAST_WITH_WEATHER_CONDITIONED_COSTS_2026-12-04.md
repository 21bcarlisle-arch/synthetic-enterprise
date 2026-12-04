**Severity:** LATENT · **Lane:** G_data_learning · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Size the hedge at the critical fractile of the quantile forecast, with shortfall and surplus costs conditioned on weather (2026-12-04)

**Type:** STEER, through the advisor channel. It adds one item to `done/DIRECTOR_STEER_REBUILD_THE_COMPANY_DEMAND_FORECAST_FROM_FIRST_PRINCIPLES_LEARNING_FROM_OPENSTEF_2026-11-24.md`, as amended by the 16 Nov hedge-cost steer. It builds nothing new outside that work.

The director's words, from chat on Fri 4 Dec:

> 19:45 GMT: shared Mejia et al., "Inventory Model with Stochastic Demand Using Single-Period Inventory Model and Gaussian Process" (Processes 10(4):783, 2022)

> 21:03 GMT, on the advisor's proposal below: "Stage it"

## Why

The 24 Nov steer orders quantile forecasts because "hedge sizing needs the band, not only the centre". Nothing yet says how the band becomes a hedge volume.

Today, `company/trading/hedge_decision.py` sizes each hedge on a single EAC (`decide_term_hedge(volume_kwh=eac_kwh)`), and its VaR limit looks at price volatility only. **Volume uncertainty does not enter the hedge.** The advisor read this in the code on 4 Dec; please confirm it.

The newsvendor result supplies the missing link. When over-buying and under-buying cost different amounts, the volume that minimises expected cost is a quantile of the demand distribution, the **critical fractile**:

- q* = Cu / (Cu + Co)
- **Cu** is the cost of a shortfall per MWh: buying the gap at the system price, above the hedge price.
- **Co** is the cost of a surplus per MWh: selling the excess back below the hedge price, plus spread.

This is a textbook result (newsvendor), not the paper's contribution. The paper itself is weak evidence: simulated demand only, weak baselines, small gains.

## The design

1. **Hedge volume = the critical-fractile quantile of the company's own quantile forecast**, per term and per shape block as the forward book holds it.
   - Cu and Co come from observables only: published system prices and the company's own forward and spread costs.
2. **Cu and Co are conditioned on weather, not averaged.** This is the point of the steer.
   - The plain newsvendor assumes the cost of a shortfall does not depend on demand. In GB it does: a cold, still spell raises demand and system prices together. A shortfall therefore costs most exactly when it happens, and the right quantile is higher than the unconditional fractile gives.
   - Estimate the costs given the weather state the company can see, or at minimum by season and temperature band.
   - **State the conditioning used and why** (K2: omitting it asserts the costs are uncorrelated with demand, which is the one value we know is wrong).
3. **It is one more arm in the queued forecast benchmark**, judged as the 16 Nov steer says, by hedge and imbalance cost in forward years. Compare three arms:
   - (a) today's EAC-sized hedge;
   - (b) the unconditional fractile;
   - (c) the weather-conditioned fractile.

   Write the prediction down before the run. The advisor's prediction: (c) ≤ (b) ≤ (a) on cost, with the gap widest in winters with cold, still spells and in 2021–22.
4. **The world has to be able to defeat it.** If the world lets weather and price move independently, (b) will look as good as (c) and the result means nothing. This depends on the 11 Nov steer (forward weather and prices move together, and spells last).
   - Check that coupling holds in the run before reading the result.
   - If it does not hold, say "we cannot tell", not "the simple fractile is enough".

## Rules

- **Wall:** the costs are the company's estimates from published prices and its own book. The harness grades realised cost against truth and never passes that grade back.
- **No Gaussian process.** The quantile model already planned gives the band. A GP adds a kernel choice the paper itself calls its major challenge. Revisit only if the quantile model's bands fail their calibration check.
- **No new constants without origin.** Cu and Co are derived from data, never picked.

## Risk

Touches: `company/trading/hedge_decision.py` sizing, behind a benchmark arm.
Blast radius: hedge volume and therefore hedge and imbalance cost, only once an arm is adopted. Reversible.
Probable failure modes:
- **A world too gentle to show the difference.** Mitigated by item 4.
- **Poorly calibrated quantiles move the fractile.** Mitigated by the 24 Nov calibration check.

## Reading-log entries to append

| Date | Source | Shared by | What we took | Verdict |
|---|---|---|---|---|
| 4 Dec | Mejia, Avelar-Sosa, Mederos & García-Alcaraz, "Inventory Model with Stochastic Demand Using Single-Period Inventory Model and Gaussian Process" (Processes 10(4):783, 2022) | Director | The critical fractile turns a forecast band into an order quantity. The evidence is weak (simulated demand, weak baselines, ~$250–300 gains); the GP is not needed. For energy the costs must be conditioned on weather because price and volume move together. | ADAPT (this steer) |
| 4 Dec | A synthesis on battery dispatch: spread-weighted rank correlation versus MAE, shadow-price deadbands, stochastic MPC. Its 73% vs 18% headline is attributed to Electricity Maps; the advisor did not find it on their public white-paper page (one German battery, Oct 2025–Jun 2026, 85% round trip, 90.7% capture), and the seller has an incentive. | Director | It confirms the 16 Nov rule (judge a forecast by what acting on it earns). For the planned EV and battery row: EV charging picks the cheapest slots; a home battery needs a rolling plan with a terminal state-of-charge value that only cycles when the spread beats losses and wear. Our DFS dispatch triad already scores in £ and overlap, not MAE. | NOTE (file against the planned EV and battery row) |

— Director steer, 4 Dec 2026, his words above; the reading and drafting are the advisor's.

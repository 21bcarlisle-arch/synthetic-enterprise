**Severity:** LATENT · **Lane:** G_data_learning · **Epoch:** unassigned · **Atom:** `unminted`

# The forward CfD levy is the last year's rate carried flat, and its endogenous build has five inputs

*Worker, 7 Dec 2026. This is item 5 of the advisor steer "grade the weather-to-price chain on the record"
(`docs/staging/advisor/done/DIRECTOR_STEER_GRADE_THE_WEATHER_TO_PRICE_CHAIN_ON_THE_RECORD_NOW_SO_FORWARD_YEARS_ARE_NOT_HELD_BY_IT_2026-11-24.md`),
given its own item. The umbrella that carried it,
`worker-finding-the-weather-to-price-chain-steer-is-half-answered-and-its-rest-had-no-work-item`, closes with
items 1-4 and 6 landed. Its 1,050 lines of progress notes are the history. This page is the remaining ask.*

## What is true now

- `simulation/policy_costs.get_cfd_levy_per_mwh` returns 2024's 11.0 £/MWh for every later date. That includes
  2025, which is a record year, and every forward year. A flat carry-forward asserts that the strikes, the
  fleet and the reference price all stay at 2024's values. The steer asks for the opposite: (strike − the
  world's own reference price) × volumes.
- **The formula is graded on the record.** (Strike − the world's daily price) × real generation gives each
  year's net CfD cost within ±2% outside the crisis
  (`docs/staging/records/WORKER_RESULT_THE_CFD_LEVY_BUILT_FROM_THE_WORLDS_PRICE_MATCHES_THE_RECORD_TO_A_FEW_PERCENT_2026-11-24.md`).
- **Nothing consumes a forward levy yet.** No production caller passes forward levels to
  `sim.weather_price_chain` (`forward_year_inputs` has only test callers at `9c51a104a`). That is why this is
  LATENT and not BLOCKING. It becomes BLOCKING when a forward-year world run is wired to price.

## The five inputs, each with where it stands

Source: `docs/market_research/the_forward_cfd_fleet_from_lccc_contract_portfolio_2026-11-24.md` §4.

1. **CfD-paying capacity by year and technology.** LCCC's pipeline (§2) is read, and the attrition band is in §3.
   **It must be reconciled with the wind fleet the chain now draws per FES case** (`forward_wind_fleet_mw`,
   `9c51a104a`). Otherwise the levy and the price assert two fleets. Fleet page GAP 4 (capacity under no CfD) is
   the split that is needed, and it is unread.
2. **Output per MW.** This comes from the chain's fleet-aggregate curve on the world's own weather, so the levy
   and the price agree about the same windy day.
3. **Strike by unit.** Read for AR1-AR7 (§4a), with the join made (§4b). **The table is not in the repo.** The
   probe fetches it from LCCC (OGL). A committed aggregate is needed (round × technology × start year: MW and
   capacity-weighted strike in 2012 prices), plus CPI indexation to the forward year. Forward CPI is curriculum.
4. **The reference price.** This is the chain's forward price. It is **not a forecast yet**. The SAP form is
   solar-out (electricity page GAP 6b-ii), so forward prices are biased high and a levy built on them is biased
   low. The leg also prices residuals below any it was fitted on.
5. **Negative-hour rules by round.** These are read from text for every round: IC and AR1 pay every hour, AR2-AR3
   lose six-hour runs, AR4 onwards lose any negative hour. The world has no hourly day-ahead price. The draw
   must match the auction's counts (22 / 98 / 155 / 168 hours in 2022-25) and its run structure, graded on LCCC
   `imrp-actuals`.

## Also found: 2025 is a record year served a carried value

2025 has no row in `_CFD_LEVY_BY_YEAR`, so the world bills 2025 at 2024's 11.0. LCCC's reconciled 2025 rates
were in the on-the-record probe's `levy.json`. The 2025 row should be read from that data, inside the
historical-policy-costs page's band, rather than built. It is the smallest piece of this item and needs no forward
input.

## Order

(a) the 2025 record row; (b) the committed strike aggregate; (c) the CfD and non-CfD split of the case's fleet (GAP 4);
(d) the forward levy, with its prediction filed against the solar-out bias first; (e) the hourly negative-price
draw. The ILR stays floored at zero as a separate quantity from the reconciled rate (result record, note 3).

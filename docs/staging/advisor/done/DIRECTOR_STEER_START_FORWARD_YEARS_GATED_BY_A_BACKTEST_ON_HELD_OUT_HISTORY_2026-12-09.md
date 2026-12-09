**Severity:** BLOCKING · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Start forward years now: a generator of weather and price years, gated by a backtest on held-out history

**Type:** STEER, through the advisor channel. The director's words, from chat, Wed 9 Dec:

- 17:28 GMT: "Ok. 60%. Let's also not forget that once we reset we have a full week's allowance to use by a Sunday 3am...so we need to keep the pace up. Maybe its time to do some of the big piece we spoke about?"
- 17:29 GMT, on the advisor's recommendation (forward years, gated by a backtest): "Great, do it"

His earlier direction, for the record: 24 Nov, "How far are we away from being stable and accurate enough to start simulating new years of weather and prices and not just history?"; 26 Nov, "watch out for weird energy crisis years".

## The capacity

- He triggers the free reset at about **21:30 tonight**. A full weekly allowance then runs to **Sun 13 Dec 03:00**, about 77 hours.
- Using it needs about **1.3 points an hour** [derived]. The five-hour window allows about 2.
- So keep the machine continuously busy from 21:30, at `normal`, with this as the large block of work. Stop at 97% weekly.

## The work, in order

**0. Knowledge first (K8).** Write or amend the page before any build. It covers how published practice generates synthetic weather and energy-price years:
- weather generators, and resampling with block bootstrap;
- the NESO FES weather-year method;
- ENTSO-E ERAA climate years;
- stochastic gas-price models used in GB and EU risk work (mean reversion, regime switching, jump terms);
- how they are validated.

Name the GAPs.

**1. The generator.** It produces **coherent weather-and-price years**: weather, then gas, then the chain the machine built this week (`forward_year_inputs`, `forward_year_levels`, the FES wind fleet and net flow, SAP from 2018), then electricity prices.
- Weather and gas must stay jointly consistent: a cold still winter carries the gas and price response the record shows.
- The generator is fitted **only on data up to 31 Dec 2018** for the backtest.
- It lives in `sim/` or `simulation/`, never in `company/` or `saas/`. Generated years are world truth, and the company sees only what a supplier would see of them.

**2. The backtest: this decides whether it is trusted.**
- Generate many synthetic versions of 2019–2025 from the pre-2019 fit.
- Compare their distributions with what actually happened:
  - weather: degree days, wind and solar output;
  - gas: level, volatility, winter-summer spread;
  - electricity: level, shape, negative-price hours and spikes;
  - the coupling between these.
- **Name in advance what would count as passing**, as a prereg before the run, against the record.
- **The test the director named:** can the pre-2019 generator produce a year like 2022 inside its range? Ask it as a stated question, with the share of draws as extreme as 2022.
  - If it cannot, the finding is that the gas-shock regime is outside what history up to 2018 implies. That is useful in itself.
  - In that case, say how the generator should carry crisis regimes (an explicit regime with a published-evidence probability, not a tuned number).

**3. Only after the backtest passes:** generate genuinely future years (2026 onward) on each FES case. **Nothing from the generator is published on the site until step 2 passes**, and every forward figure carries its case and its "synthetic" label.

## Alongside, continuing

- **The 400-account ceiling:** land the trace spill now that the weather store is in (`dda0636a`), then the identical-results pair, then the 800/1,600/3,200 curve.
- **The hidden household weights** (`7fd725e4`): switch them on in a value run, and give the 4 Dec steer's **per-segment verdicts** (money split, utility change, long-term reputation, per segment of weights and affordability).
- **The test audit** batches b3–b9.

Work under the advisor's 00:30 delegation. Decisions go in `for_the_director` with a recommendation, and the advisor answers them unless they are G5, mission or director-doc intent.

## Done

Actioned 2026-12-09 by the delivery seat (executor). The steer is routed, not finished: its work is in
the queue in the order it asks.

- **Step 0 (K8):** the knowledge page is landed, 27134be66
  (`docs/market_research/generating_weather_and_price_years_and_backtesting_them_2026-12-09.md`). It
  names GAPs 1-4 and predicts that a pre-2019 fit puts under 1% of draws at 2022's gas level.
- **Step 1 (the generator):** focus row `forward-years-generator-build` in `docs/direction/DIRECTION.yaml`.
  It is to be built in `sim/`, off by default, with a `fit_cutoff`, and with a control showing a 2018-12-31 fit never reads 2019.
- **Steps 2-3:** `forward-years-backtest-prereg-and-grade` is released by that build's landed .sha.
  Nothing forward is published until the preregistered coverage backtest passes.
- **His two questions** now have dispositions in `docs/observability/open_question_register.json`
  (33fa592c83e7 and d78e4f3855f9).
- **Alongside:** the 400-account ceiling, the hidden household weights and test-audit batches b3-b9
  stay as live continuations.

Decision: curriculum yes

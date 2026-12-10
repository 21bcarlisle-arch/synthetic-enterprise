# EP15 — A forward view the company is allowed to have — DISCOVER/FRAME

**Atom:** `EP15_forecast_feed` (`docs/design/maturity_map.yaml`, lane `W1_market_weather`, epoch 3,
level 0 → 3, `block_reason`: director-reserved curriculum sequencing, R13). **DISCOVER/FRAME only. No
build code was written.** Every claim cites a file read on 2026-12-10.

The atom names three forward views: the forward curve, a weather forecast and a demand outlook.
They are in different states, so this frame takes them one at a time.

---

## 1. What crosses today

### 1.1 Forward curve: already crosses, as-of bound. EP15 has nothing to build here.

- `sim/forward_curve.py:273` `published_forward_knowable_by(trade_date, fuel)` returns Ofgem's
  weekly 12-month forward rows. Each row becomes readable on the Monday after its week
  (`:262`), and a `bisect_right` on that date (`:277`) means nothing later crosses. This is the
  point-in-time shape EP15 asks for, already built.
- The first-term quote receives it at the decision day: `simulation/live_population.py:1231`
  passes `published_forward_knowable_by(day, ...)` with `term_start=day`.
- The company's own spot-led estimate `CompanyTariffEngine.get_forward_price`
  (`company/pricing/tariff_engine.py:428`) bounds itself by `delivery_date`. It uses records
  up to `delivery_date - 1` (`:468-470`). It does **not** bound by the decision date.
  - That is safe only while every caller passes a date that is not after its decision date.
  - The callers read on this pass do pass such a date: `tariff_comparison.py:71` passes
    `as_of_date`, `renewal_desk.py:346/527` pass `notice_date`,
    `counterparty_collateral_desk.py:246/297` pass `mark_date` or dates before it, and
    `renewal_desk.py:468` passes `term_start`, which equals the decision day at its one live
    caller.
  - **The bound is held by the callers, not by the API.** This is the hedge-volatility shape
    (`company/interfaces/point_in_time_view.py:5-12`). If a caller ever passes a future delivery
    date, spot history between its decision and that delivery would leak. The control that
    belongs here is §4's leak test applied to this method, not a new feed.
- Before 2021-02-08 there is no published forward. The spot-led estimate stands in
  (`published_forward_quote` docstring). The real world before 2021 did have a forward market;
  what is missing is our copy of it. That is a data gap, not a wall question.

### 1.2 Weather forecast: nothing crosses. The company has no feed and no consumer.

- `company/interfaces/sim_interface.py` has no weather or temperature method. Grepped on
  2026-12-10: none.
- `PointInTimeView`'s own scope note leaves weather and demand "for a later pass … not yet
  audited" (`point_in_time_view.py:26-30`).
- **Observed outturn weather does reach company beliefs, as caller-supplied data.** This is
  allowed: past weather is published.
  - `company/pricing/weather_price_belief.py:18` and `weather_normalisation_belief.py` are pure
    estimators, fitted on weather the harness supplies.
  - `thermal_inference.py:6` reads "published weather".
  - None of them imports `sim/`. As with §1.1, the as-of bound on what the harness supplies is
    held by the caller.
  - These modules use outturn **after the day**. That is not a forecast, and a forecast feed must
    not be confused with it.
- The 24 Nov OpenSTEF steer's main finding still holds: **no decision in the run reads a
  short-term forecast.**
  - The hedge is sized on EAC.
  - The imbalance ledger has no caller.
  - A 2016–2025 domestic book settles on Elexon profiles computed from outturn temperature after
    the day.
  - Source: `docs/staging/advisor/done/DIRECTOR_STEER_REBUILD_THE_COMPANY_DEMAND_FORECAST_FROM_FIRST_PRINCIPLES_LEARNING_FROM_OPENSTEF_2026-11-24.md:100-109`.

### 1.3 Demand outlook: nothing crosses, but the published error is already measured.

- B3 owns the error side. `docs/market_research/published_forecast_error_by_horizon_neso_2026-11-21.md`
  and `published_demand_forecast_error_by_lead_day_bmrs_2021_2026.csv` measure NESO's own published
  demand-forecast error by horizon.
- `WEATHER_FORECAST_ERROR_BY_HORIZON.md` measures day-ahead wind and demand error over a two-week
  Elexon pull.
- B3's frame (`docs/design/B3_PUBLISHED_FORECAST_ERROR_HORIZONS_FRAME.md`) is the error model.
  **EP15 is the delivery: the typed, as-of-bound message that carries a forecast across the
  wall.** EP15 should not re-derive B3's error curve.

---

## 2. What the thing is (say it before building it)

A forecast is a point-in-time artefact with four fields:

- **issued_at:** when it became readable.
- **valid_for:** the period it describes.
- **value**, and **horizon** = valid_for − issued_at.

Its error against outturn is unknown at `issued_at` and is never a field.

This definition rules out two things:

- **A forecast equal to the outturn.** That is the leak under a new name.
- **A forecast with no `issued_at`.** That cannot be bounded, so it cannot cross.

A demand outlook and a weather forecast are different experiences for the company:

- A demand outlook is the system operator's published view of national load. A real supplier
  reads it.
- A weather forecast is an input to the supplier's own model of its own book.

They share the message type. They do not share a consumer, and §5 sequences them apart.

---

## 3. Where the issued forecasts come from

- **Archived issued forecasts.** These carry their own `issued_at` and their real error, so they
  are the best source.
  - Open-Meteo, already a project data source, offers an archive of past model runs. **The
    span it covers for GB is UNVERIFIED on this pass.** The belief is that it starts around
    2021–2022. **GAP:** fetch its documentation before the build and cite the start date.
  - NESO's published demand forecasts carry their own publication time
    (B3 knowledge page, above).
- **Synthetic issued forecasts** fill the years with no archive: outturn plus a horizon-dependent
  error draw at the published skill (B3's σ(horizon)).
  - This is legitimate only if two things hold. The error draw must be independent of anything
    the company can read. And the company must never see the seed or the outturn behind it.
  - Its information content is then what a real forecast's is: correlated with outturn at
    published skill.
  - **It is also exactly the construction that leaks if the noise is dropped**, so it is what §4
    must be able to catch.
- **Which source covers which years is a curriculum choice** (R13 and the atom's own block). It
  waits for the director's epoch-3 sequencing. This frame names the choice and does not make it.

---

## 4. The leak test comes before the feed

The map row's origin note asks for this: "Build the leak test before the feed."

**Proposed shape: an invariance test, which can fail.**

1. Run a company decision at decision time `t`.
2. Perturb every world value with `valid_for > t` that is not carried by a forecast with
   `issued_at ≤ t`. This covers outturn weather, outturn demand and spot after `t`.
3. Assert the decision is byte-identical.

**The mutation that must turn it red:** a feed that returns outturn as the forecast, or that drops
the `issued_at` filter.

**Assert the test can be taken first.** Run one positive control where the perturbation does reach
the decision, by deliberately unbounding the read. This shows the test is not vacuously green.

Apply the same test to `CompanyTariffEngine.get_forward_price` with a delivery date after `t`
(§1.1). That is the cheapest first leg, because the method already exists.

---

## 5. Recommendation (stated, not asked)

1. **Level 1 is the leak test and the message type alone, with no feed behind it.**
   - Apply the test first to the existing `get_forward_price` path. That gives the control a live
     subject today, and it would catch the one caller-held bound found in §1.1.
   - This is world-agnostic infrastructure. It changes no curriculum value.
2. **Do not build a weather feed before a decision consumes it.** There is no consumer today
   (§1.2), so a weather feed would publish into nothing. The first consumer the 24 Nov steer names
   is the quantile volume band for VaR sizing, and that does not need weather. Weather follows
   once the day-ahead or imbalance arm has a caller.
3. **The demand outlook follows B3**, which owns its error curve. EP15 carries it across the wall
   once B3 publishes a forecast object with an `issued_at`.
4. **The source-by-year choice in §3 is the director's** (epoch-3 sequencing, R13). It goes to
   him with this recommendation once the leak test exists: archive where one exists, and a
   synthetic forecast at published skill elsewhere, labelled `data_regime: synthetic`.

**GAPs carried:**

- The span of Open-Meteo's archive of past model runs for GB.
- Our copy of pre-2021 forward prices.
- Which harness callers bound the outturn weather they pass to the belief estimators in §1.2, and
  at what date. Census of `company/` and `saas/` on 2026-12-10: 14 files mention weather or
  temperature, and none of the five read here imports `sim/`. The callers' bounds were not traced
  on this pass.

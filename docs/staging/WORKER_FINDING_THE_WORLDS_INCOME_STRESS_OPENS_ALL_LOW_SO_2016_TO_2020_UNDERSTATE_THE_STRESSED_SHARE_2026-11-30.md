**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 4 · **Atom:** `W2_38_the_worlds_debt_is_graded_against_ofgems_quarterly_series` · **Claim:** `the-budget-decides-how-much-of-each-bill-is-paid`
**Knowledge:** debt-and-collections -- `docs/market_research/moderate_income_stress_duration_after_birth_separation_retirement_2026-11-30.md`, `docs/market_research/income_shock_depth_and_duration_b7.md`

# The world's income stress opens at LOW for every household, so 2016-2020 understate the stressed share while five-year spells fill

*Found while grading the MODERATE-exit fix (`docs/staging/done/WORKER_FINDING_THE_WORLDS_MODERATE_STRESS_HAS_NO_EXIT_SO_STRESS_DRIFTS_FROM_8_TO_20_PERCENT_2026-10-16.md`,
section "2026-11-30: the fix"). Kept apart from it so the two moves can be attributed separately.*

## What was measured

Once every route into MODERATE ends, the share of households in MODERATE or HIGH settles at about
**12%** from 2021 in every build era (2,000 households per era, `generate_life_events` 2016-2025). It
climbs to that level from **6-7% in 2017**, because `Household.income_stress` defaults to LOW and
no roster draw sets any other opening tier. A job-loss scar and a separation each last five years,
so their stock takes five years to fill from empty: the scar column goes from 2% (2017) to 7% (2021).

## Why it matters

2016-2020 includes the years before the 2022 crisis that the book's debt shape is graded against
(W2_38). Over that window the world carries about half its own steady-state stress, so arrears and
payment failure in those years are understated, and the rise into 2022 looks steeper than the
world's own mechanism implies.

## What a fix needs (K8)

- Open each household at the world's own steady-state tier, with the elapsed time of any spell
  drawn on its own substream, so the opening stock does not move any existing draw (C-S2). This is
  the stationary distribution of the chain the world already runs, so it needs no new published
  figure.
- **GAP:** the opening HIGH stock's elapsed spell (already named in `life_events.py`).

## Prediction (filed before any fix)

With a stationary opening, MOD+HIGH stays within ±2 points of 12% in every year 2016-2025, and the
billed-account debt in 2016-2019 rises relative to today's book.

**Fate:** open, for a build after the MODERATE-exit fix has published.

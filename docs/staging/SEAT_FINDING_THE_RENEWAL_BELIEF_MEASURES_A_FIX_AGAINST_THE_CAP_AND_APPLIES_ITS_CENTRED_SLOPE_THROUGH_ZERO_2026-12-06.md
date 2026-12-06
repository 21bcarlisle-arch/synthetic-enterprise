**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# The renewal belief measures a fix against the cap, and applies B8's centred slope through zero: three builds, each with its prediction already filed

*Delivery seat, 6 Dec 2026. The successor of seat continuation `b8-belief-level-k8-page`, which landed
its K8 page as 251095cd7 and was released. The design, its evidence and its GAPs are in
`docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md`.
This file is the build that page licenses (K8: the page first, then the build).*

## What is wrong

- From 2019, `churn_model.estimate_churn_probability` measures the offer against the cap. The cheapest
  fix sat 17–33% below the cap, so the belief is 0 for every offer more than about 12% below the
  default, and it has no gradient across the competitive range (page §2, table).
- `enriched_churn_estimate` applies B8's centred slope as `result += delta * move`, through zero. That
  shifts the level by `delta × x̄`, which is the cause record's C1 gap of +0.07 to +0.35 (page §3).
- `competitive_pressure`'s observed-over-expected level pools every closed year, so the 2019 regime opens
  on a multiplier learned from 2016–18 (page §3b).

## The builds, in order, one probe each, each behind a default-off switch

1. The reference becomes `default × (1 − published_best_deal_gap_share)`. Graded against **P1**.
2. The slope is applied centred at its window's mean exposure. Graded against **P2**.
3. The level window restarts at the published regime breaks. Graded against **P3**.

The predictions and the R13 direction are in the page's §4. They were filed before any build. Grade each
one beside its prediction, and keep any refutation.

## The end-to-end check

- *Is the world wrong?* Possibly, and the design does not depend on it. Its level is not calibrated to
  the world (page §1, F11).
- *Is it not that simple?* A two-stage belief, P(look) × P(leave | look), would follow the record more
  closely, but it waits on a GAP (page §5).

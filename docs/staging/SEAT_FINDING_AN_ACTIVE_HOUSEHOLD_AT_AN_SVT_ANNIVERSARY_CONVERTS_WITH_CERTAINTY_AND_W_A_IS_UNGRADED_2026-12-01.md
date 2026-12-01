**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `PB4_engagement_separated_from_elasticity` (row untouched) · **Subjects:** `EP17_varied_population_draw`

# An active household at an SVT anniversary converts to our fix with certainty, and W-A's prediction is still ungraded

*Autonomous worker, 2026-12-01. These are the two pieces of
`done/SEAT_FINDING_THE_WORLDS_PAYMENT_GRADIENT_IS_LOST_ON_THE_SVT_DRIFT_ROUTE_AND_ITS_TARIFF_GRADIENT_IS_AN_ERA_2026-10-17.md`
still open after W-A landed in `a30305710b`. That finding is closed against W-A. Its era question
(W-C) closed on 2026-10-17 as a GAP, with the reason proved.*

## 1. W-B: convert or shop (no proposal yet)

`simulation/customer_events.departure_rolled_at_renewal` returns False when the previous term was an
SVT segment. That change came from `91214c720`, so that SVT exits are not counted on two routes. The
result: a household that is active at an SVT anniversary converts onto our fix with certainty and
never rolls a departure. In the 2026-10-17 book this happened 328 times. Where engagement is highest
on the default tariff, it buys retention and never produces an external switch.

The evidence that would set the split is φ, the published share of active renewers who leave
(`docs/market_research/gb_domestic_switcher_split_cim_2022_2025.md`, `EXTERNAL_SHARE_OF_ACTIVE_RENEWALS`).
Any change has to keep the double-count fix: an exit added here has to come out of the inertia
hazard, not be stacked on top of it.

**Next:** K8 knowledge page section first. Then file a prereg that predicts the move in SVT exits
against the band, and in the route split (`tools.published_route_split.svt_internal_conversion_floor`).
Build only after that.

## 2. W-A's filed prediction is graded on a fresh run, and none exists yet

Before W-A was built, the prediction was filed in the parent finding. On a fresh run of the same
seed:

- whole-book drawn PPM:DD moves from 0.88 into 0.50–0.70;
- SC:DD stays within 0.85–1.20;
- total drawn switches move by less than 3%.

The static read gave about 0.51, just inside the floor. The newest book,
`docs/reports/run_output_latest.json`, comes from `372beda92f` (2026-11-30). That is before
`a30305710b`, so it cannot grade W-A. Grade W-A on the first book whose `producing_commit` contains
`a30305710b`, using the parent finding's "Method, for the next session". Record each result beside
its prediction, keeping any that were wrong.

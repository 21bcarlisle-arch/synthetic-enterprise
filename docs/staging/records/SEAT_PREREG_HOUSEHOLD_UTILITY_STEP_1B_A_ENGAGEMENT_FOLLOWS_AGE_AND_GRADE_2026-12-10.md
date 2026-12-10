**Severity:** LATENT · **Lane:** W2_customer_generator · **Work:** `household-utility-step-1b-engagement-fidelity` (step 1b(a) of the design's §8 as amended by §9)
**Knowledge:** `how-households-weigh-their-needs` -- `docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md` §9.9; design `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md` §9 row 2

# Pre-registration: engagement follows age and social grade, and how the change shows up in a run

*Written 2026-12-10, before any value run or graded run on the changed world. The static figures below were
measured on the world's own draws before landing, and no company result was read. The change is decided blind to
company results, as a fidelity change must be.*

## What changes

`simulation.household_segments.engagement_level_for_customer` and `engagement_propensity_for_customer` now come
from one ordered-probit latent, `z = b_p·pensioner_present + b_c·C2DE + ε`. ε is the existing `engagement_{id}`
roll. b is fitted at import to the Ofgem 2019 survey's two odds ratios, unengaged against engaged: **1.63** on 65+ and
**1.93** on C2DE. The fit gives b_p = −0.311 and b_c = −0.412. `ENGAGEMENT_COVARIATE_COUPLING = False` is the
uncoupled twin, and with b = 0 every household keeps its old bin (0 mismatches in 50,000).

## What was measured before landing (static, no run)

| quantity | uncoupled | coupled | reading |
|---|---|---|---|
| shares over 200,000 ids, D / P / A | 0.20 / 0.35 / 0.45 by construction | 0.202 / 0.351 / 0.448 | the ratified shares hold |
| odds ratio, pensioner, unengaged against engaged | 1.00 | 1.65 (target 1.63) | |
| odds ratio, C2DE | 1.00 | 1.94 (target 1.93) | |
| households that change bin | | 14.3% of 200,000; 122 of the 804-household live book | |
| live book mean active-renewal probability | 0.3418 | 0.3452 | +0.003, a reshuffle, inside the book's sampling noise |
| ACTIVE share: no pensioner and not C2DE, against pensioner and C2DE | 0.45, 0.45 | 0.551, 0.275 | analytic |

**The untargeted check failed on size and held on direction.** Tenure was not fitted. In the survey the
owner-occupier share is 70% of the engaged against 58% of the unengaged, and renting from a local authority is 14%
against 24%. In the coupled world, owner-occupiers are 67.0% against 63.4% and social renters 14.5% against 17.4%.
About a third of the published tenure gradient comes through grade, so tenure carries an engagement effect of its
own that this change does not model. It is filed as the next fidelity question, not fitted here. It is not one of
the two traits the direction named, and fitting a third trait to the same survey page should be its own
preregistered change.

## Predictions for the first graded run on this world, filed before it runs

1. **The switching marginal holds.** The book-level active-renewal and switching rates move by no more than the
   seed spread the noise-floor artefact already measures. The static shift is +0.003 in mean probability. A move
   larger than the seed spread is a defect in this change, not a finding.
2. **Who switches moves.** On the run's renewal rolls, the share of active renewals made by pensioner-present and
   C2DE households falls. Expected size: pensioner-present C2DE households renew actively at about 0.30 against 0.38
   for households with neither trait, where the uncoupled world gave both 0.35.
3. **Acquisition moves a little.** The engagement-separation sample changed from 465 to 471 households, so the
   campaign's funnel reads engagement and the book's composition changes slightly, not only its ordering. Expect
   per-arm book sizes to differ from the uncoupled twin's by a few households per thousand.
4. **Comparisons across this change are not comparisons.** A value-arm contrast or noise floor measured on the
   uncoupled world must not be set against one measured on this world (the defect class filed 2026-08-31 for
   `c30b98048`). Any run that straddles this commit is re-run on one side.

## What is not in this landing

(b), the three-type mixture keyed on the corrected propensity, and `engagement_type` in `SEGMENTS`. (c), the monthly
time-pressure state in the barrier. Both remain on the same work id. A pre-existing red,
`tests/simulation/test_opening_book_subset.py::test_the_same_prospects_win_with_and_without_the_stock`, reproduces
with the coupling off and is not this change's.

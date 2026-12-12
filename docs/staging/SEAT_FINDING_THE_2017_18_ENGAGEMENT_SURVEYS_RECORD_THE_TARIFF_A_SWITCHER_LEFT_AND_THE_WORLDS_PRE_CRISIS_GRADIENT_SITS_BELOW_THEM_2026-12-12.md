**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `unminted`

**Knowledge:** how-households-choose

# The 2017–18 engagement surveys record the tariff a switcher left, and the world's pre-crisis gradient sits below them

Found 12 Dec 2026 by the seat executor (claim `b14-year-prior-engagement-survey-read`), reading §4c GAP 3 of the renewal-belief page.
The full reading is in
`docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md` §4e.

**What changed.** On 17 Oct the record said no consumer survey records the tariff a household was on *before* it switched, so the
world's pre-crisis fixed:default departure ratio could not be graded
(`docs/staging/done/SEAT_FINDING_THE_WORLDS_PAYMENT_GRADIENT_IS_LOST_ON_THE_SVT_DRIFT_ROUTE_AND_ITS_TARIFF_GRADIENT_IS_AN_ERA_2026-10-17.md`,
"Done 2026-10-17. Neither has a pre-switch split, and no consumer survey can supply one"). That is wrong for 2017–18. Ofgem's
engagement survey question **SwitTa** asks past-year switchers which tariff they switched from. The knowledge page has been
corrected beside the claim.

**The reading against the world.** Among supplier switchers, 0.62 (2017) and 0.64 (2018) left a fix. The bounds are 0.51–0.71, with
every refused or don't-know answer put on one side and then the other. Through the identity `L(1−F)/((1−L)F)`:

| F basis | fixed ÷ SVT departure ratio, point (bounds) |
|---|---|
| published contract-state share (0.26–0.415) | 2.5–4.7 (1.5–6.5) |
| the survey's own self-reported share (0.40–0.59) | 1.25–2.5 (0.75–3.4) |

The world's drawn hazard for 2016–20 is fixed 0.120 /yr against default 0.205 /yr, a ratio of **0.59**. That is below every cell,
including the floor of 0.75.

**Why this is LATENT and not a grade.**
1. **The answers are self-reported.** CMA App. 9.1 ¶47: only 44% of variable-tariff customers knew their tariff. If the
   recalled pre-switch tariff is misreported the same way, `L` is overstated, so the published-share row reads high. The
   own-share row pairs two self-reports and is the conservative one. It still sits above 0.59 in every cell.
2. **The two sides define a just-rolled leaver differently.** A household that leaves a few weeks after its fix rolls may answer
   "from a fixed term tariff". The world counts that departure in default exposure, which lifts the world's default hazard and lowers
   its ratio. This could explain part of the gap or all of it. That is unknown.
3. 2019 is asked but not tabulated in the published tables, so the reading covers two waves.

**What would settle it (the next item, not built here).** Emulate SwitTa in the world: for each 12-month window ending at
the 2017 and 2018 fieldwork dates, take the external leavers' tariff at departure, and classify a leaver within N weeks of a roll
both ways (N = 0 and N = 6, the end-of-fix-trial window). Report `L_pre` beside 0.62 / 0.64 and its bounds. **Prediction, filed
before any run:** at N = 0 the world's `L_pre` is below 0.51 in both years. At N = 6 it rises, but stays below 0.62. *Wrong if*
N = 0 already reads 0.51 or more. In that case the gap is mostly in how the stock share F is defined, not in the hazard.

**Do not touch `SVT_INERTIA_ANNUAL_RECENT` or the fixed-term hazard before that emulation** (the 17 Oct finding's own rule, still standing).

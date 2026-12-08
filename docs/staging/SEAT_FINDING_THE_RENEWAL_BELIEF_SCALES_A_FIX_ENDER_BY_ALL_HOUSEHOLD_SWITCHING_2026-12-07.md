**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# The renewal belief scales a fix-ender by all-household switching, so after 2024 it falls back to its bare rate term and believes a third of what the world leaves

*Delivery seat, 7 Dec 2026, claim `renewal-belief-2024-25-under-belief-cause`. The cause, its evidence and the
pre-registered predictions are in §4b of
`docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md`.
This file is the next item that page names.*

## What is wrong

`enriched_churn_estimate` scales every renewal belief by `derived_market_pressure_multiplier`. Its prior is
`market_conditions_multiplier`: all-household electricity switching per account-year, normalised to
2024 = 1.0 (2019: 2.31). On P1's probe pair, the multiplier implied by each row tracks that prior in every
year (2024: 0.91 against 1.00; 2019: 2.02 against 2.31). The rate term at the arm's offer hardly moves
between 2019–21 and 2024–25 (0.42–0.47 against 0.36–0.37). So the fall in the belief, to 0.33 / 0.37 against
the world's 0.93 / 0.92, is the multiplier's fall.

The 2024 / 2019 ratio of that series is 0.43. It counts a population whose default-tariff share rose from
0.51–0.53 to 0.80–0.86. Per **fixed** account-year the record admits 0.60–1.43 (d7a4ead9c). A fix-ender is
scaled by a quantity that counts somebody else. Under P1 the multiplier also counts the "nowhere to go"
effect a second time, because the cheapest-fix reference already carries it.

## The build, gated on one knowledge read

1. **Knowledge first (K8).** Read the default-tariff household departure rate for 2022–25 from CIM waves 3–6,
   crossed by tariff, into the commons. With R = s·H_svt + (1 − s)·H_fixed and the published s, that yields a
   fixed-account switching series. Until it is read, the build carries `None` with that reason. It is not
   filled with 2019's multiplier.
2. **Build, default-off.** For fixed-term renewals only, the multiplier's prior becomes the fixed-account
   series, normalised to the same reference year. SVT-roll renewals keep the all-household prior. The ledger's
   update is unchanged.
3. **Grade on P1's probe pair** against §4b's three predictions: 2024–25 belief rises to 0.45–0.70, P3 alone
   moves it by under 0.05, and neither build closes the gap below 0.15.

**8 Dec 2026, the gate read and it did not open.** The CIM read in step 1 is done: K8 page §4c. CIM's tariff banner
is self-reported. It puts 49–64% of households on a fix in every wave, including July 2023, when about 90% were on
the default. So it does not count contract state, and it cannot be `H_fixed`. No fixed-account series is
established for any year, so step 2 is **not built**: a switch whose prior is `None` everywhere could not change a
belief. Read at face value, the banner says self-described fixed households fell 0.62× from W1 to W6, against the
market's 0.58× over 2021→24. That weakens this finding's thesis for the 2021→24 leg. The 2019→24 leg is untouched.
The remaining routes, and a pre-registered prediction for the own-book route (`ending_term_multiplier` applied to
the pricing belief), are in §4c's GAP list.

## What it blocks

The per-customer renewal arm's result in the fix-end years after the 2022 shock. Those are the years where
per-customer renewal pricing matters most. There the arm prices as if almost nobody leaves, offering 30–60%
above the cap. The open row "the per-customer arm does not beat the flat twin" cannot be read for 2024–25
until this is fixed.

## Not a world finding

The world's 0.92–0.93 is P(leave) at an offer above the cap. On the quantity the record bands count, the world
reads 1.05 against 2019 at the landed anchors and 0.72 at a refit, both inside 0.60–1.43 (§4b, (c)).

**8 Dec 2026, the own-book route graded (K8 page §4c, GAP 2).** Prediction (filed 8 Dec, before the probe): applying
`ending_term_multiplier` to the pricing belief "does not lift 2024–25"; *wrong if* it moves 2024–25 believed P(leave)
at the value offer by 0.08 or more. Probe: offline, over P1's probe pair (`/var/tmp/p1probe/probe_{off,on}.json`, no
new book), with the ledger's own formula and constants (`/var/tmp/p1etm/grade.py`). Closed rows are every probed,
non-riding electricity renewal before the year (148 for 2024, 156 for 2025). Observed is the world's expected loss,
not coins.

| Half | Booked at | 2024 m | 2024 believed (world 0.94) | 2025 m | 2025 believed (world 0.92–0.93) |
|---|---|---|---|---|---|
| P1 off | struck offer* | 0.61 | 0.31 → **0.21** (−0.105) | 0.61 | 0.28 → **0.18** (−0.093) |
| P1 on | struck offer* | 0.68 | 0.33 → **0.24** (−0.090) | 0.67 | 0.37 → **0.27** (−0.098) |
| P1 off | value offer | 0.97 | 0.31 → 0.30 (−0.009) | 1.02 | 0.28 → 0.28 (+0.005) |
| P1 on | value offer | 0.75 | 0.33 → 0.26 (−0.069) | 0.81 | 0.37 → 0.32 (−0.055) |

\*The ledger books the belief at the offer the reference path struck. Here that is read at the level grid's +£5/MWh
point, the nearest recorded, which slightly overstates expected losses. The live ledger books the churn desk's
belief, which keeps the channel. These rows do not record the ending term, so every probed renewal is counted as a
fix-end.

**Grade: refuted on its letter, held on its direction.** On the variant closest to the live ledger, the move is
0.09–0.105, past the 0.08 line. *My rationale was wrong.* I said the ratio would sit near 1. It is 0.61–0.68, because
at the struck offer the belief overstates leaving in every closed year (o/e 0.47–0.69 in 2017–21; only 2016's 3 rows
and P1-on 2021 sit above 1). At the value offer it is about right (0.97–1.02, P1 off). The book shows the belief too
high at a near-cost offer and far too low 30–60% above the cap. That is the slope cause §4b recorded as the
remainder. A level multiplier cannot separate it, so it pulls 2024–25 **away** from the world. "Does not lift" holds
in all eight readings.

**Consequence: not built, parked.** The brief said a refutation would file the default-off build. I have not filed
it, because the only way this one is refuted is a move away from the world. Built, it would cut 2024–25 belief from
0.31 to 0.21 against the world's 0.94. The Held branch's conclusion stands: the own book cannot carry a 2024–25 level
change. Its closed years carry the pre-2019 overbelief at the struck offer, and 2022–23 has no renewals. This item
waits on the fixed-account series GAP (K8 page §4c, GAP 1 and GAP 3). The slope above the default is the
separate, second cause, and it is now the better-evidenced one. It is not designed here.

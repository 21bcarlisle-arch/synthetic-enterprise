# What happens at the end of a fixed term, and does the world do it?

**Knowledge:** acquisition-and-retention-economics

*K8 page for the 25 Nov ruling, s.3 part 2 (director, 12:31: "What should we really expect to happen? … What is
the knowledge here we are seeking replicate?"). Written 25 Nov, before any world change it may lead to.*

## 1. The quantity

At the end of a household's fixed term, three things can happen. The household **rolls onto the default** (standard
variable or capped default) by doing nothing. It **re-fixes with the same supplier** (internal). Or it **switches
away** (external). A supplier's retention offer is an attempt to move a household from "switch away" to
"re-fix". It is paid for by every household that would have re-fixed or rolled over anyway. The thing to replicate
is the split across those three outcomes, by period, and how far a cheaper offer moves it.

## 2. What the published record says

| What | Figure | Source (in the tree) | Read as |
|---|---|---|---|
| End-of-fix outcome, six weeks, inert incumbent book | **external 6%**, internal 14%, default 81% | 2019 end-of-fixed-term trial, control arm (`first_renewal_departure_rate_small_gb_supplier.md` §1) | a FLOOR for a 17-year-tenure book, conditional on no action by T−2 days |
| Same, better notice | internal 23%, **external still 6%** | same trial, treatment arm | better communication moves people to re-fix, not to leave |
| Looked into options after the notice | 32% with own supplier, 25% switching | 2017 end-of-fix consultation ¶2.8 (same page) | an upper bound on intent, not on action |
| Customers on a default tariff | about 70% of the six large firms' customers | CMA 2016 (`what_a_kept_household_is_worth_beyond_one_term_2026-11-24.md` §2) | inertia was the norm, and paid for |
| Switching, all households, six months, 2024 | 13% internal, 6% external active, 4% passive | 2024 tariff-choices survey (`first_renewal_departure_rate…` §2) | an all-household base, not per fix end |
| Switching in 2021–23 | collapsed; "91k switches in May [2022], all-time low"; recovery of 78% in 2023 | ElectraLink market insights (`a_save_offer_against_the_switching_rules_and_the_seam.md` S9) | in 2021–23 there was almost nothing cheaper to switch to |
| Response of P(stay) to a cheaper offer | about 1.3–1.6 pp per £10 a year of saving | Deller et al. 2021 (`retention_slope_per_pound_of_renewal_cut.md` §1) | a small slope: a 3–8% discount moves few households |
| A proactive retention offer can RAISE churn | 10% churn offered against 6% control | Ascarza, Iyengar & Schleicher 2016, JMR (same page) | an offer's sign has to be measured against a held-out twin |
| Who to target | target by the offer's effect (uplift), not by churn risk | Ascarza 2018, "Retention futility" (`a_save_offer_against_the_switching_rules_and_the_seam.md` §1027) | the highest-risk household is often not the saveable one |

**GAP (not verified in the tree this pass).** These were quoted in the ruling and are not yet sourced here: the
53% and 51% shares on default in April 2019, and the CMA's detriment figure of about £1.4bn a year. They are
consistent with the CMA's 70% above and do not change any reading below. The **first-renewal external leave rate for a
small supplier's book** is still unpublished (`FIRST_RENEWAL_DEPARTURE_PRIOR = None`). Every household in a small
supplier's book arrived by switching, so its rate sits above the 6% floor by an unknown amount. Ofgem's 2018 RFI
collected it by supplier and did not publish it. This is trade knowledge, a third-side question.

## 3. The world, set beside it (s.12g records, both seeds, control arm, fix ends with no offer)

| Era (term start) | Left at the fix end | World P(leave) |
|---|---|---|
| pre-cap (to 2018) | 0.37–0.38 | 0.34 |
| cap era before 2021 | 0.41–0.43 | 0.44 |
| 2021–23 *(2021 only: see the correction below)* | 0.44–0.47 | 0.46 |
| 2024–25 | 0.50–0.52 | 0.59 |

Reader: `/var/tmp/vtn-driver/s12g-decomp/defect_share.py`.

**Correction, 26 Nov (§6).** The 2021–23 row holds no 2022 or 2023 decision. In both records, every un-offered fix
end in that bucket falls in 2021. Through 2022 every renewal is crisis-forced passive and goes to the SVT route
(`renewal_engagement.CRISIS_PASSIVE_YEARS`), so no end-of-fix roll fires there. The row is "2021", and the rise in
it comes from 2021 H2.

**Three readings.**
1. **The level is high.** It is five to seven times the 6% external floor of an inert incumbent book. Against a
   small switcher-built book it is not shown wrong, because that rate is the GAP above. The world's level was fitted
   to a published departure band (`year_level_anchor`, 0.45 residential). So this is a disagreement between two
   sources, not a defect. It stays open.
2. **The direction in 2021–23 is wrong.** Real switching collapsed in 2021–22, when fixes were dearer than the
   capped default and few suppliers sold any. The world's leave rate *rises* into that era. A world in which
   households leave fastest exactly when the record says they could not leave overstates every offer's value then.
   Too few renewals fall in that era for it to matter to s.12g (8 per run), but it would matter to any later test.
3. **The offer's effect, as the world states it, matches the record.** The world's own uplift from a 3–8% offer is
   +0.012 to +0.021 in P(stay), across every era. That is the order of Deller's slope. **But the run did not deliver
   that uplift** (§4).

## 4. What the run actually did: the offer was answered on a different die

The member runs that s.12g grades re-draw each household's renewal roll by patching
`simulation.customer_events.churn_roll_for_renewal`. `simulation/retention_offer.py` had imported that function by
name, so the patch reached the household's full-rate decision but not its answer to the offer. An offered
household that was leaving was therefore re-asked on an independent die, and stayed with probability about P(stay).
The world's uplift says it should have stayed with probability about 0.02.

Measured: 52 of the twin's 211 offered renewals, and 23 of rankq's 77, renewed on a roll **above even the offered
P(stay)**. Of the 88 offered renewals that sat above it, 52 renewed: 0.59, against a mean P(stay) of about 0.6. The
fix (both by-name importers now read the module at call time) and its control are in the commit that lands this page.

## 5. What this means for the question

What should we expect at the end of a fix? Most households stay, by inertia. A modest offer moves only a few
percent of the leavers. And a large share of the offer goes to households who were staying anyway. So **offering
less should make more money**, exactly as the director expected. The world's stated physics agrees. Read on the
real die, the offers' expected direct economics are negative in every era. The discount paid to households who
would have stayed is about 8.6 times the margin the offer keeps.

The s.12g run said the opposite only because of §4. The finding
`docs/staging/SEAT_FINDING_AN_OFFERED_LEAVER_IS_ANSWERED_ON_A_DIE_THE_FLOOR_DID_NOT_REDRAW_2026-11-25.md` carries the
decomposition and what it means for the thesis.

## 6. Which hazard input carries the 2021 rise (26 Nov, reading 2 answered; no run launched)

**What was measured.** The s.12g control arms (both seeds, un-offered fix ends), split by half-year. Then the hazard
inputs, row by row, from the latest capture that carries them (`docs/reports/qep_g_second_qep_pass_anchor_departure_factors.json`,
82 renewals, 4 Oct world). The twin and rankq control arms share their households, so the two columns are not
independent samples.

| Half | Fix ends (twin) | World P(leave) | Level anchor | Market opportunity | Price response | Our renewal vs the default |
|---|---|---|---|---|---|---|
| 2019 H1–H2 | 52 | 0.43–0.45 | 8.08 | 2.31 | 0.50–0.77 | −11% to −28% |
| 2020 H1–H2 | 58 | 0.42–0.45 | 8.40 | 2.24 | 0.62–0.78 | −15% to −18% |
| 2021 H1 | 23 | 0.40 | 7.73 | 1.72 | 1.57 | +7% |
| **2021 H2** | 18 | **0.54** (Oct–Dec only: 0.58) | 7.73 | 1.72 | 1.81 | **+21%** |

The anchor, opportunity and price columns come from the capture. The P(leave) column comes from the s.12g records.

**The record, by quarter.** DESNZ QEP 2.7.1, the quarterly sheet of the edition the commons cites, reports domestic
electricity transfers in thousands. 2020 ran at 1,454 / 1,331 / 1,512 / 1,515 a quarter. 2021 ran at 1,375 / 1,325 /
1,223 / **579**. 2022 ran at 225 / 201 / 244 / 223. In the commons (`gb_best_deal_gap_to_default.json`), Ofgem's
cheapest-deal gap to the default is 0.246 in 2021-Q3, then **0.0 in every quarter from 2021-Q4 to 2023-Q2**. No deal
anywhere sat below the default.

**Which input carries it.**
- **The level anchor does not.** 8.40 → 7.73 (×0.92), in the right direction.
- **Market opportunity moves the right way but sees the wrong clock.** 2.24 → 1.72 (×0.77) is the record's 2021/2020
  ratio, 15.6% against 20.2%. It is a calendar-year term, so 2021 Q4 inherits the whole year's 1.72. On the record's
  own quarterly shape, that quarter ran at 0.51× its year and 0.40× of 2020.
- **Price position carries the rise.** Its response rises from 0.6–0.8 to 1.6–1.8 (×2.5) because the company's
  renewal went from 11–28% below the default to 7–21% above it. The reference is the household's own capped default
  (`customer_events._reference_level_gbp_per_mwh`). A fix priced above the default is scored as a reason to leave for
  a rival. In real 2021 Q4, that household rolls onto our default: no rival had anything cheaper.

So the cause is two clocks and a reference. The world's market term is annual where the collapse was quarterly.
Its price term measures our renewal against our own default and never asks whether anyone outside undercut that
default.

**Fix 0, the smallest, and the one to build first. Start the FTC withdrawal window on 2021-10-01, not 2022-01-01.**
The world already has the mechanism. `simulation/renewal_engagement.FTC_WITHDRAWAL_WINDOW` sends every fix end
inside it to the default (SVT) route, because "no fixed deal was available to take". It runs from 2022-01-01 to
2023-06-30. Its end comes from Ofgem's statement that fixed deals re-emerged in H2 2023. Its start has no quarterly
source: it is the "2022: near zero" sentence, read as a calendar year. The published gap series in the commons is
0.0 from **2021-Q4** to **2023-Q2** inclusive. Moving the start to 2021-10-01 makes the window *exactly* the
published zero-gap interval. That uses the same class of evidence as its end, and the same series the supplier
already reads for its save offers. It also makes fix 2 below redundant, because the zero-gap quarters and the window
become the same set. Predicted: the s.12g control arms' 29 un-offered 2021-Q4 fix-end rolls (both arms, both seeds)
go to **0**, and those households take the SVT route. The SVT-route hazard is the published 10–20% a year ×
action propensity, with no level anchor, which is about 3% over a quarter, against 0.58 today. 2021 H2's
end-of-fix rate is then the Jul–Sep rows alone (P ≈ 0.4, in a quarter that still ran at 1.09× its year).
**Cost, stated:** the 2021 level anchor was fitted with those rolls in its account-year union, so this is a
capture → refit → capture change, not a one-line edit. The direction runs against the company (R13): fewer
households reach a roll, so the offer reaches fewer households.

**The further fixes, in order, with their predicted moves**, written before fix 0 was found and kept as the
fallback if fix 0 is refused. These figures are filed before any build and before any
run. They are approximations: each row's λ = −ln(1 − P) is split by the realised cause mix (bill shock 0.40, price
0.41, the rest 0.19), because the s.12g records carry the total and not the parts.
1. **Market opportunity reads the quarter.** Use the year's multiplier × that quarter's DESNZ transfers over the
   year's quarterly mean. The year's mean is unchanged, so the anchor fit is disturbed only by where in the year the
   renewals fall. Predicted: 2021 Q4 fix ends 0.58 → **0.44**; 2021 H1 0.40 → 0.45; 2019–20 within ±0.01.
2. **No price motive to leave when nothing outside undercuts the default.** When the quarter's best-deal gap is 0.0,
   the price differential that drives the external price hazard is capped at 0, so the household rolls onto our
   default. Predicted, with (1): 2021 Q4 **0.39**.
3. **The residual, stated.** The record implies about 0.2 for 2021 Q4: the 2019–20 λ × 0.40. Both fixes reach about
   0.39. What is left is dissatisfaction, which is deliberately not opportunity-scaled, and the price term above its
   neutral. The candidate explanation is that in Q4 2021 most suppliers had stopped taking new customers, so even a
   dissatisfied household had nowhere to go. That is a GAP: nothing in the tree says what share of suppliers were
   closed to acquisition by quarter. It is not filled with a number.

**And 2024–25, which the item did not ask about.** The rise there (0.59–0.68 per renewal, against a record at 9–10%,
half of 2019–20) is carried by the **level anchor**: 20.8, fitted on 4 renewal decisions and borrowed by 2025. Its
own note already lists this as rung-1 debt. It is the same disagreement in a different input. It is recorded here
and not proposed as a fix: an anchor refit is capture → refit → capture, and the next capture should run on fixes
1–2.

**What none of this changes.** §5 stands. These fixes lower the world's 2021 Q4 leave rate. That lowers what a
retention offer is worth there, so the conclusion that offering less makes more money gets stronger, not weaker.

## 7. The check by regime, forced apart from chosen, and the re-grade pre-registered (26 Nov ruling; no run launched)

*The director, 26 Nov 05:47: "Yes. But watch out for weird energy crisis years." His regimes: pre-cap 2016–18, cap
era 2019 to mid-2021, crisis mid-2021 to 2023, after 2024. Reader: `/var/tmp/vtn-driver/regime/by_regime.py`, the
same s.12g control records as §3 and §6. Decided blind to company results.*

**What the record can and cannot give each regime.** No source publishes a small supplier's end-of-fix leave rate in
any regime (§2, the GAP). What the record does publish, per regime, is how hard the whole market was switching: DESNZ
QEP 2.7.1, electricity transfers over accounts (`gb_domestic_switching_rate.json`; the 2021 halves from the quarterly
sheet in §6). So the target each regime gets is a **ratio to the cap era**, not a level. That is a reading, and it
assumes the share of switching that happens at a fix end is steady across regimes. It is labelled as such.

| Regime | Record, switching a year | Record ÷ cap era | World un-offered fix ends (twin; rankq) | Left | World ÷ cap era | Verdict |
|---|---|---|---|---|---|---|
| 1 pre-cap 2016–18 | 15.8–19.1%, mean 17.7% | **0.86** | 202; 222 | 0.38; 0.37 | **0.84–0.90** | agrees |
| 2 cap era 2019–H1 2021 | 20.8, 20.2, H1 2021 ≈ 19%; mean ≈ 20.5% | 1 | 133; 133 | 0.42; 0.44 | 1 | the reference |
| 3 crisis H2 2021–2023 | H2 2021 ≈ 12.4% (Q4 alone ≈ 8%), 2022 3.1%, 2023 6.3% | **≈ 0.15–0.6** | 18; 20, all in 2021 H2 | 0.39; 0.45 | **0.93–1.02** | **wrong**, fix 0 (§6) |
| 4 after 2024 | 9.0%, 10.4% | **0.47** | 46; 44 | 0.52; 0.50 | **1.14–1.24** | **wrong**, and in the wrong direction |

The rankq and twin control arms share households, so the two columns are not independent samples. Regime 3's
world rows are 18–20 decisions; a figure from that sample earns a wide bound, and the verdict rests on direction, not
on the second decimal. The world holds no 2022–23 roll at all: those fix ends go to the SVT route
(`CRISIS_PASSIVE_YEARS`, `FTC_WITHDRAWAL_WINDOW`), which is the right outcome for those years.

**Forced apart from chosen.**
- *In the world, on our book:* a SoLR move can only happen to a household that is not ours
  (`supplier_failures_2021_22.solr_transfer_for`, "NOT the company's customer"), and the company does not fail. So
  nothing forced is being counted as our churn. The forced outcome that IS on our book is the crisis roll onto the
  default; fix 0 moves 2021 Q4 into it. What regime 3 still counts as chosen leaving is mostly `price_position`
  (4 of 7; 5 of 9): households leaving for a rival who, on the record, had nothing cheaper (§6).
- *In the record:* whether DESNZ counts SoLR moves as transfers is a GAP
  (`gb_supplier_failures_and_solr_transfers_2021_22.md` Q4). One thing narrows it. The world's own failure table puts
  2.20m customers through SoLR in H2 2021 (1.73m in Q3, 0.47m in Q4), of which 0.85–0.99 domestic, so 1.87–2.17m.
  DESNZ records 1.80m electricity transfers in the whole of H2 2021. **If** Oxera's counts are households rather than
  meter points of both fuels, the series cannot contain them, and regime 3's record is chosen switching. If they are
  meter points, it may contain about half, and chosen switching in H2 2021 was lower still. Either way, the record's
  chosen-switching ratio for regime 3 is at or below the table's figure, so the world's error there is at least as large
  as shown. The GAP stays open. It is narrowed, not closed.

*Correction, 6 Dec, beside the claim (§8): the 0.47 below is a whole-book ratio per account-year. It was applied to a per-fix-end-decision quantity, and its steady-share assumption is contradicted by the published default-tariff share (0.51–0.53 in 2019 against 0.80–0.86 in 2024). On the record's own identity, regime 4's fixed-route ratio is not established. It lies in 0.60–1.43 if SVT churn fell with the market, and in 0.01–1.39 on the trial and CIM readings. The world reads 0.72 per fixed account-year at a full refit. "Wrong by more than a factor of two" is withdrawn as unestablished.*

**Regime 4 is the larger defect, and nobody had asked about it.** On the record, after 2024 the market switched at
under half the cap era's rate. In the world, households leave 14–24% *more* often at a fix end than in the cap era.
§6 already traced this to the level anchor (20.8, fitted on 4 decisions and borrowed by 2025). Read by regime, it is
not a borrowed-anchor footnote: it is the one regime where the world is wrong by more than a factor of two, on 90
decisions. It makes every offer after 2024 look worth more than it is.

### The re-grade, pre-registered before any build or run

**The thesis result rests on regimes 1 and 2, read separately.** They are the only regimes where the world's leave
rate passes this check. They hold about 85% of the un-offered fix ends (335 of 399; 355 of 419). And they are a
market with somewhere to go, which is what a retention offer is a bet on. Regimes 3 and 4 are reported beside them,
each with its own figure, and never pooled into the headline:
- regime 3, because it fails the check until fix 0 lands, holds about 20 decisions a run, and on the record is a
  market in which leaving was close to impossible;
- regime 4, because it fails the check by more than a factor of two until its level anchor is refit.

**Predictions (the R1–R3 of the finding's s.4, now by regime).**
- **R1a.** rankq − twin ≥ 0 in regime 1 and in regime 2, each on its own. If the two differ in sign, the result is
  "we cannot tell", and that is what is published.
- **R1b.** In regime 4 on today's world, the gap favours twin (more offers) more than in regimes 1–2, because the world
  overstates who is leaving. Expected to shrink toward the regime 1–2 figure once the anchor is refit.
- **R1c.** In regime 3, too few decisions to sign. Reported as a count and a bound, not a figure.
- R2 and R3 stand as filed.

**Order.** Fix 0 (the window start) first, then the capture → refit → capture it costs. The regime-4 anchor refit rides
the same capture, because both are the same three-step change and two captures would cost twice. The re-grade runs on
the refit world. Both are world fidelity changes, decided on the record above and blind to the s.12g result. Both run
against the company (R13): fewer households reach a roll, so an offer reaches fewer of them.

**Graded, 5 Dec, on the refit fix-0 world `3f5d1f61f355e9a3`** (`docs/staging/records/SEAT_RESULT_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-12-05.md`).
- **R1a missed:** regime 1 +£0.008/hh-yr (−0.177 to +0.191), regime 2 −£0.109 (−0.328 to +0.000). The signs differ, so **we cannot
  tell**.
- **R1b void:** no regime-4 money difference.
- **R1c held:** 0 crisis decisions differ.

**Correction beside the order above:** the regime-4 anchor refit did **not** ride the fix-0 capture. In that world, 2024 and 2025
are still 20.817509, and after 2024 the world's un-offered fix ends leave at 1.34–1.35× the cap era's rate, against the record's 0.47×.
That is GAP-owed in `docs/staging/SEAT_FINDING_THE_REGIME_4_ANCHOR_WAS_NEVER_REFIT_AND_THE_WORLD_STILL_LEAVES_TOO_OFTEN_AFTER_2024_2026-12-05.md`.

## 8. Where the after-2024 level belongs, the SVT route or the fix end (6 Dec; no run launched)

*K8 page for item `svt-route-carries-the-after-2024-level-not-the-fix-end`, written before any world change. It
follows the Result of 6 Dec in
`docs/staging/SEAT_FINDING_THE_REGIME_4_ANCHOR_WAS_NEVER_REFIT_AND_THE_WORLD_STILL_LEAVES_TOO_OFTEN_AFTER_2024_2026-12-05.md`.
Pre-registered:
`docs/staging/records/SEAT_PREREGISTRATION_THE_AFTER_2024_FIXED_ROUTE_PER_ACCOUNT_YEAR_AGAINST_THE_RECORDS_IDENTITY_2026-12-06.md`.
Decided on the record and blind to company results.*

**The quantity, said before it is divided.** §7 compared two different things.
- The **record's** 0.47 is whole-market electricity transfers per account-year, 2024–25 over the cap era.
- The **world's** 1.22–1.35 is P(leave) per *un-offered fix-end decision*.

The record's identity is `R = s·H_svt + (1−s)·H_fixed`, per account-year. `s` is the published default-tariff share,
and `H_fixed` is departures per *fixed* account-year. P(leave | fix end) is `H_fixed` divided by fix ends per fixed
account-year. Nothing publishes that conversion, and in the world it moves between eras: 0.229 in 2019, a mean of 0.295
over 2019–21, and 0.202 in 2024.

**What the rules require.** Nothing at this level of detail. The end-of-term notice rules are covered in §2 and in
`switching_gradient_by_tariff_and_payment_what_the_record_can_grade.md` §5.

**What the published record says.**

| Input | 2019 | 2024 | Source |
|---|---|---|---|
| R, switching per account-year | 20.82% | 9.03% | DESNZ QEP 2.7.1 (`published_route_split.json`) |
| s, default-tariff share | 0.51–0.53 | **0.80–0.86** | `tools/published_tariff_mix` |
| H_svt, structural band (M) | 0.094–0.144 | same, if held constant | `svt_rates_active_passive_2016_2025.md` s.4, tenure-composed |
| H_svt, direct readings | 0.085–0.17 (CMOL 2017, CMOC 2018 control arms) | ≈0.049 a year (CIM w6 C4, variable tariff, 2.5% in six months, self-report) | `switching_gradient_…` s.6.1 and s.1 |

**The steady-share reading in §7 fails on a published input.** `s` rose from about 0.52 to about 0.83. Even if both
routes' hazards fell by the same factor, the whole-book ratio would not equal the fix-end ratio.

Solving the identity for `H_fixed` gives the band each reading of `H_svt` admits. The computation reads published inputs
only and uses no world code. It runs as a 30-line read of `published_route_split.json`; the script is kept in the
pre-registration's Result.

| Reading of H_svt | H_fixed 2019 | H_fixed 2024 | **2024 ÷ 2019** |
|---|---|---|---|
| (a) structural band, held constant | 0.275–0.337 | 0.004–0.075 | **0.01–0.27** |
| (b) structural band × the market (×0.434) | 0.275–0.337 | 0.201–0.394 | **0.60–1.43** |
| (c) trial arms 2017–18; CIM w6 widened ×1–2.4 for the survey-to-trial gap | 0.248–0.347 | 0.005–0.344 | **0.01–1.39** |
| record alone (admissible H_svt) | 0.002–0.362 | 0.005–0.49 | unbounded |

The ×2.4 in (c) is the ratio of the CMA 2015 survey (SVT, 7.0% a year) to the 2017–18 trial arms (8.5–17%). It is a
stated belief, not a measurement, and the same instrument gap is assumed to hold in 2025.

**What the world does** (anchor10 capture, world `3f5d1f61f355e9a3`, the fitter's own `_sum_probability`, at a full
refit of every year to the record):

| | 2019 | cap era 2019–21 | 2024 |
|---|---|---|---|
| s (SVT account-day share) | 0.645 | | 0.737 |
| H_svt | 0.211 | | 0.070 |
| H_fixed | 0.203 | 0.203 | 0.147 |
| **H_fixed ratio to 2024** | 0.72 | 0.72 | 1 |

At the landed anchors the same ratio is 1.05 against 2019 alone, and 0.75 against 2019–21.

**Verdict.**
1. **The world's fixed route after 2024 is inside the record on readings (b) and (c), and outside only on (a).** Reading
   (a) holds the default-household churn constant through the crisis. CIM w6's 2025 reading, about 4.9% a year, sits
   below that band's floor at face value, so (a) is the least supported of the three.
2. **The "factor of 2.9" in the finding is not established.** It divided a per-decision rate by a per-account-year
   ratio, and the per-decision rate exceeds the per-account one because the world's fix ends per fixed account-year
   fall after 2024.
3. **Neither candidate change is supported.** *Raise the SVT floor:* the world's 2024 `H_svt` of 0.070 is inside
   reading (c) and above (b), and only reading (a) asks for more. *An anchor that reaches both routes:* that solves
   one equation for each year with one lever, and it collapses the cap era's fix-end leaving. In 2019 the whole book
   at anchor 1.0 reads 14.13%, so the shared anchor is about 20.82 / 14.13 ≈ 1.5 against today's 8–23. The renewal route
   would then give about 1.5 × 0.53pp over a 0.355 fixed share, so `H_fixed` ≈ 0.02. That is far below every
   reading's 0.25–0.35, which trades one break for a larger one. This is arithmetic on the attribution file's own
   figures (`departure_level_route_attribution.json`), linear in the anchor, and was not re-driven.
4. **What the record does contradict is the world's composition, in both eras.** The world's s is 0.645 against the
   published 0.51–0.53 in 2019, and 0.737 against 0.80–0.86 in 2024. That is already measured in
   `docs/reports/svt_composition_vs_published.json` and is a separate question from the fix-end level.

**What is unknown (GAP).**
- **The default-household external departure rate, 2022–2025, measured directly.** It is the input that decides
  between (a), (b) and (c). Ofgem's CIM data tables cross C4 (switched supplier, past six months) with A13 (tariff
  type), and only wave 6 has been read. Waves 3–6 by tariff would give the trend through and after the crisis on one
  instrument. That is the next knowledge step, and it needs only the published XLSX that
  `gb_domestic_switcher_split_cim_2022_2025.md` s.6 names.
- φ, as before (`published_route_split.json`).
- Fix ends per fixed account-year in the record (term-length mix by era).

**Which choices the design makes, and why.** **No world change.** The anchor table, the SVT drift and the digest stay
as they are. The regime-4 fix-end reading is carried as *not established* rather than *wrong*. That reverses part of
§7's verdict, and it reverses it against the company's interest only in the sense that §7's error claim no longer
discounts after-2024 offer value: no world number moves, so no company figure moves. The by-regime check should be
graded per fixed account-year against the band for the reading that applies, not per decision against 0.47. If the
CIM waves 3–6 by tariff put 2024's `H_svt` inside reading (a), this section's verdict reverses, and the SVT drift's
market scaling (`departure_risks.svt_inertia_hazard`, `× market_switching_multiplier / base`) is the term to change.

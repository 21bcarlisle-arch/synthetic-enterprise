"""The year's departure LEVEL is the published record's; the mechanism decides which households.

Record: `docs/domain_artefact_library/regulatory/gb_domestic_switching_rate.json`.
Derived by: `tools/fit_year_level_anchor.py`.  Judged by: `tools/measure_departure_level.py`.
Write-up: `docs/market_research/gb_switching_rate_denominators.md` §8-§11.

WHAT THIS IS FOR. `market_departure_rate` made the world's market term a quantity with units again,
and the world still ran 3.45x below the published GB domestic switching record -- because the term
reaches the churn chain as a dimensionless RATIO, normalised to 1.0 at 2024, so correcting what the
ratio is a ratio OF moves the shape across years and cannot move the level at all. The level needs a
term with units in the churn chain itself. This is that term.

WHY IT IS A TABLE AND NOT A CONSTANT, AND THAT WAS MEASURED. `56718a719` established that no single
multiplicative scale reaches the band: the derived 1.99x puts 2022 at 6.0% against a published
2.9-4.3% and 2016 at 29.2% against 17.0-17.6%, while leaving 2020 still low, and the per-year
divisors that would fix each year individually have an EMPTY intersection. A constant would be
choosing which years to be wrong about. The reason is structural rather than a bad fit: the
non-market factor product runs 0.0198 at 2017 to 0.1193 at 2022, a 6x spread whose shape is
unrelated to the record's -- the record's trough year carries the largest product.

WHAT IT IS NOT. It is not a churn dial and it is not the curriculum. It scales every hazard in
`departure_risks.build_departure_risks` by the SAME factor, so it moves the year's LEVEL and cannot
move the reason MIX within that year. The published rate says how many households left in 2020; the
hazards say which ones and why; the company's own price position still moves the total, because the
anchor is a constant and not a renormalisation at roll time. Had it been the latter, the year's
departure count would come out at the record's whatever the company charged -- which is the
"over-pricing has no consequence" defect `churn_position_multiplier` was wired in to remove.

R13, AND THIS IS THE SIDE THAT MATTERS. It is BASELINE, not curriculum: the level is taken from the
published record, an external anchor this tree does not generate, and it was decided blind to
company results. It moves hard AGAINST the company -- the book goes from losing 4.50% per renewal
to losing the record's 15.50%, which is 3.4x more revenue at risk and 3.4x more re-acquisition
spend. A book that loses 4.5% a year is trivially easy to hold, and easy-to-hold flatters us in the
one dimension the thesis is about.

HOW STALE THIS GOES, AND WHAT NOTICES. The values are fitted on a captured run, so a change to the
churn model, the pricing desk or the population draw moves the factor population out from under
them. Nothing here is keyed to today's answer: the control is
`tests/architecture/test_switching_rate_commons.py::test_the_worlds_realised_departure_rate_is_inside_the_published_band`,
which asserts CONTAINMENT in the published band, so a refit that moves a year within its band passes
and drift that takes one outside it fails. When it fails, re-capture and re-fit -- do not widen it.
"""
from __future__ import annotations

import hashlib
import json

from simulation.market_switching_propensity import (
    MULTIPLIER_REFERENCE_YEAR,
    _published_departure_rates,
)
from simulation.world_home_identity import home_demand_identity, home_stock_identity

#: The years the fit is SCOPED TO, and the third of the three sets this file has to keep apart.
#:
#: THE FITTED TABLE, THE PUBLISHED RECORD AND THE COMPARISON WINDOW ARE THREE DIFFERENT SETS.
#: `9fd700366` fixed a defect in which the fallback's CONDITION was the first and its
#: JUSTIFICATION was the second. It replaced the condition with the record and stopped there --
#: but the fit's own scope is neither: `tools.measure_departure_level.COMPARISON_YEARS` restricts
#: the comparison to 2017-2024 because 2016 carries 1-3 renewal decisions in every capture on disk
#: and 2025 is a partial year, and a three-account year must not weigh as much as a 131-account
#: one. A year the fit never CLAIMED is not a year the fit FAILED to identify, and reading the
#: record's edge years as failures is what turned a scope statement into a crash.
#:
#: Duplicated from `measure_departure_level` rather than imported, because `simulation/` must not
#: acquire a `tools/` edge on its import graph, and held to it by
#: `tests/architecture/test_switching_rate_commons.py::test_the_anchors_fit_window_is_the_window_the_comparison_is_taken_over`.
FIT_COMPARISON_WINDOW = range(2017, 2025)

#: A YEAR WHOSE ANCHOR IS NOT IDENTIFIED APPLIES NO LEVEL CORRECTION, and 1.0 is not a number
#: picked to fill a slot -- it is the IDENTITY of this parameter and `build_departure_risks`'s own
#: default for it, i.e. the arithmetic form of "no calibration is identified". The alternative on
#: offer was the reference year's anchor, and this file's own docstring below already establishes
#: that borrow is wrong on the one year it fires on: 1.98x, on the record's LOWEST year, in the
#: direction that ADDS departures. A borrowed calibration is a claim; the identity is the absence
#: of one, and a reader can tell it from a fit at a glance in the capture's `sim_level_anchor`
#: column -- which is precisely how the last unfitted block was detected at all.
NO_LEVEL_CORRECTION = 1.0

#: `{calendar year: anchor}`, fitted by `tools/fit_year_level_anchor.fit_year_anchor_on_book` on the
#: TWO-ROUTE capture `docs/reports/ladder_churn_factors.json` + its `_svt_segment_decisions.json`
#: sibling, at the declared (a_shock, scale) pair, by bisection onto `market_departure_rate(year)`.
#:
#: THE PROVENANCE IS MEASURED, NOT CITED, because the block this replaced could not be followed.
#: Its docstring named `docs/reports/c2_departure_factors.json` as its fit input; that file was
#: overwritten in place by `b46318106` a day after the block landed, and the artefact carrying the
#: name today RAN UNDER THIS BLOCK. The citation resolved, at HEAD, to a capture produced two steps
#: later by its own successor -- `figures_on_a_superseded_clock`, with a stable path over a moving
#: run. So the direction here was established from the artefacts instead: every capture records the
#: anchor it executed under in its `sim_level_anchor` column, and reading that column across every
#: capture on disk gives ten-year block -> `ladder` capture -> THIS block -> `c2` capture. The
#: retired ten-year table, the side-by-side against this one and why it could not be re-cited are in
#: `docs/design/THE_LEVEL_ANCHOR_COLLISION_ANSWERED_2026-09-02.md`; this block's own byte-exact
#: preservation, taken on 2026-09-01 when it was in no commit, is in
#: `docs/design/UNLANDED_WHOLE_BOOK_LEVEL_ANCHOR_BLOCK_2026-09-01.md`.
#:
#: THOSE WERE ONE CITATION UNTIL 2026-09-02 AND IT POINTED AT THE WRONG DOCUMENT. The single pointer
#: named the `UNLANDED_...` preservation as the home of the retired table. That document holds THIS
#: block -- the live one -- and carries none of the retired table's ten values. So the sentence
#: directly above, which exists to say that the block this replaced could not be followed, sat one
#: line above a citation that could not be followed either: a real, committed, on-origin document
#: that does not contain the thing it is cited for. Note what would NOT have caught it -- a link
#: checker asserting the path resolves passes, because the path does resolve. Held by
#: `tests/simulation/test_departure_risks.py::test_the_document_cited_for_the_retired_table_contains_the_retired_table`,
#: which reads the cited document for the values rather than for its existence.
#:
#: THE DENOMINATOR IS ACCOUNT-YEARS AND THAT IS THE WHOLE CHANGE HERE. The block this replaced was
#: fitted on a renewal-only capture -- and since C1b a renewal decision is a SELECTED
#: sub-population, the households that took a fixed deal, because an SVT account can leave without
#: ever reaching a renewal roll. Anchoring their mean onto a whole-population published rate fits
#: the world to the households that demonstrably shop. The union combines an account's decisions on
#: both routes within the account (`1 - PROD(1-p)`) and means over ACCOUNTS, not decisions; a mean
#: over decisions reads 3.6-7.5% and inverts the sign of the error in 2022. It is an UPPER bound,
#: per `departure_population.BOOK_BOUND`.
#:
#: THREE YEARS ARE ABSENT ON PURPOSE. They are enumerated in `UNFITTED_YEARS` below with a cause
#: each, and they must NOT be interpolated: an absence nobody explains and an absence nobody
#: thought about are the same hole in the block.
#:
#: THE FIT IS EXACT ON THE RUN IT WAS FITTED TO AND APPROXIMATE ON THE NEXT ONE, which is a
#: property of the thing and not a defect in the fit: raising the level changes the book, so the
#: population the following year is not the one the anchor was solved against. The iteration is
#: capture -> fit -> capture; the band is what says when it has converged.
#: RE-FITTED 2026-09-03, AND THE PREVIOUS BLOCK WAS FITTED IN THE WRONG DIRECTION'S EVIDENCE.
#: The block this replaces was solved against a reading taken off `c2_departure_factors.json`,
#: whose SVT half is in no commit and whose 2022 SVT rows ran at the retired reference-year borrow
#: of 3.053619 against a live `NO_LEVEL_CORRECTION` of 1.0. That reading said the world departed
#: HARDER than the record in 8 of 8 years; the committed capture says it departs LESS hard in six
#: of eight. `5554c2910` repointed the instrument and added the two refusals that make a capture
#: prove it ran under the live block before a band verdict can be read off it.
#:
#: FITTED ON `docs/reports/c4_whole_book_departure_factors.json` + its SVT sibling — 156 renewal
#: and 1,373 SVT decisions, both halves tracked, both executed under the block above this one — by
#: `tools/fit_year_level_anchor.fit_whole_book`, which solves
#: `(expected departures on BOTH routes) / (accounts on the book) == published rate` by bisection.
#: Six anchors rise and 2020 falls, which is what
#: `SEAT_PREREGISTRATION_WHETHER_REPOINTING_THE_INSTRUMENT_AT_THE_COMMITTED_CAPTURE_HOLDS_2026-09-03.md`
#: predicted per year, before the fit was run, and it is graded in that file.
#:
#: WHAT IT MOVED, ON A ONE-VARIABLE PAIR. Two captures of the same book at the same seed differing
#: only in this block: mean distance OUTSIDE the published band falls 0.875pp -> 0.425pp, the worst
#: year 2.40pp -> 1.30pp, and years in band 1 of 8 -> 2 of 8. SIX YEARS ARE STILL OUT, so this is a
#: convergence step and not an arrival — the iteration is capture -> fit -> capture, and one pass
#: of it does not land a world inside a band.
#:
#: AND IT MOVED AGAINST THE COMPANY, which is the direction a baseline change has to be able to go.
#: Net margin GBP 126,487.72 -> GBP 120,932.62 (-4.4%), gross GBP 401,580.43 -> GBP 386,196.20
#: (-3.8%). No headline improved, so §8 prediction 3 of `gb_switching_rate_denominators.md` — "any
#: headline company result improving after the change is a defect in the change" — did not fire,
#: and it was deliberately NOT inverted beforehand despite the drawn instruction to invert it.
#:
#: ─────────────────────────────────────────────────────────────────────────────────────────────
#: SECOND PASS, RE-FITTED 2026-09-03 ON `c5`. The block above is kept in place because the values
#: below replace it and the reader has to be able to see which way one iteration of the loop
#: moved; everything above this line describes the FIRST pass and is now history.
#:
#: FITTED ON `docs/reports/c5_refitted_departure_factors.json` + its SVT sibling — **139 renewal
#: and 1,338 SVT decisions**, both halves tracked, both executed under the block this replaces —
#: by `tools/fit_year_level_anchor.fit_whole_book`. That is a THIN capture and it is stated rather
#: than hidden: the seven fitted years stand on 13 to 21 renewal decisions each (2019 is the
#: thinnest at 13, 2021 the fattest at 21) against 113 to 205 SVT decisions each. The SVT route is
#: where the denominator is, and the renewal route is where the anchor does its work, so a year's
#: anchor is solved off a dozen-odd rows. A move of a few tenths of a point in such a year is not
#: distinguishable from the draw.
#:
#: WHAT IT MOVED, AND THE SIGN WAS PRE-REGISTERED PER YEAR BEFORE THE FIT WAS RUN, in
#: `SEAT_PREREGISTRATION_WHAT_THE_SECOND_REFIT_PASS_ON_C5_MUST_MOVE_2026-09-03.md` (P1). Five
#: anchors rise and two fall, matching the sign of each year's gap between where `c5` sat and the
#: published rate the fit aims at:
#:
#:     2017  7.249189 -> 7.372584   2018  3.249206 -> 2.945347   2019  5.253168 -> 6.637286
#:     2020  5.477177 -> 6.359296   2021  5.268609 -> 5.641346   2023  2.053916 -> 2.033232
#:     2024  4.120424 -> 4.259915
#:
#: AND THE NET MOVE IS UPWARD, WHICH IS WHY §8 PREDICTION 3 IS STILL UNINVERTED. On `c5` five of
#: the seven fitted years sat BELOW their target and two above, summing to +3.26pp of expected
#: departures across the window. So this pass makes the book HARDER to hold, not easier, and the
#: trap detector — "any headline company result improving after the change is a defect in the
#: change" — stands exactly as written. The drawn instruction for this pass asserted the opposite
#: ("this move *lowers* churn toward the record") and told the seat to invert the detector; that
#: premise was read off the RENEWAL-ROUTE table, which is 7-of-7 out and high, and the whole book
#: is the comparable quantity. Inverting it would have disarmed the detector in the one direction
#: it can fire.
#:
#: ─────────────────────────────────────────────────────────────────────────────────────────────
#: THIS BLOCK IS A CLAMP, IT IS DECLARED AS ONE, AND THE BAND IS NOT A CHECK ON IT. Added
#: 2026-09-04 on `DIRECTOR_CANON_WORLD_VALIDATION_LADDER_2026-08-31` rung 1.
#:
#: Each value below is bisected onto that year's published departure rate, so a run under it
#: achieves the record to four decimal places in every fitted year BY CONSTRUCTION. Whatever else
#: is true of this table, "the world's level is inside the published band" is not a finding about
#: the world -- it is the definition of the solver. Every control in this tree that reads a band
#: verdict off a capture taken under this block is therefore asking whether the world has DRIFTED
#: off its anchor, which is a real and useful question and a different one.
#:
#: THE QUESTION THOSE CONTROLS CANNOT ASK IS ANSWERED IN
#: `docs/reports/departure_level_rung1_verdict.json`, measured at `NO_LEVEL_CORRECTION` -- no
#: fitted scalar and no invented one -- and it is a check the world can fail. IT FAILS IT. Measured
#: 2026-09-04 on `c6_second_pass_departure_factors.json`:
#:
#:     2017  -6.6pp    2018  -5.2pp    2019  -7.8pp    2020  -9.0pp
#:     2021  -7.6pp    2023  IN BAND   2024  -3.3pp
#:
#: **Six of seven fitted years are outside their band, every one of them LOW, by 3.3pp to 9.0pp.**
#: Held live by `tests/architecture/test_switching_rate_commons.py::test_the_committed_rung_1_
#: verdict_still_reproduces_and_names_every_year_it_fails`, which reds in EITHER direction -- a
#: repair that brings a year in reds exactly as hard as a regression that pushes one out, because
#: in both cases the record here has stopped being true.
#:
#: WHY THE CLAMP IS STILL HERE RATHER THAN DELETED, AND IT IS NOT AN OVERSIGHT. The canon repairs a
#: rung 1 failure DOWNWARD, into the individual model's hazards, never sideways into a different
#: scalar. The failure's shape is known: the mechanism's ordering of the years is roughly right
#: (rho +0.68 to +0.79, n=7, suggestive and not established) and its SPREAD is compressed about
#: twofold, 9.1-19.6 against a record 12.5-23.0. The repair is to give the hazards their own
#: year-to-year amplitude -- and the household-level amplitude of switching response is a GAP THIS
#: PROJECT HAS DECLARED THREE TIMES AND ESTABLISHED NOWHERE
#: (`docs/market_research/household_switching_response_amplitude.md` is its single home; the Ofgem
#: Consumer Survey route is closed, not merely coarse, because its "engaged" segment is the
#: switching outcome under another name). Replacing seven fitted scalars with one invented constant
#: would trade a clamp for a placeholder, which is the failure CLAUDE.md's knowledge-first rule
#: exists to stop. So the clamp stays, DECLARED, until the mechanism under it has a source -- and
#: the verdict file is what stops the clamped number travelling alone in the meantime.
#: ─────────────────────────────────────────────────────────────────────────────────────────────
#: ─────────────────────────────────────────────────────────────────────────────────────────────
#: THIRD PASS, RE-FITTED 2026-10-01 FOR THE PB4 SWAP. The bill-shock base now counts one experienced
#: shock a year instead of shocked months, which cut the renewal route's mean base about fourfold
#: (0.100 -> 0.026 at later renewals) and lowered the whole book in all seven fitted years on a
#: one-variable pair (`e9b79073d` with and without the swap, same seed). Fitted by `fit_whole_book`
#: on the swapped capture. Six anchors rise and 2017 falls (7.372584 -> 7.031166), because 2017
#: already sat 0.39pp over its target before the swap. 2023 keeps its value: on both captures the
#: fit refuses it (the renewal route cannot carry the residual at any anchor), so the swap did not
#: create that gap. 2020 and 2024 now stand above 15 on 13-14 renewal decisions each, so the clamp
#: is carrying more of the level than before. That is the cost of the swap, and it is stated rather
#: than smoothed. Pre-registration and grading:
#: `docs/staging/done/SEAT_PREREGISTRATION_WHAT_THE_PB4_BILL_SHOCK_SWAP_MUST_MOVE_2026-10-01.md`.
#: FOURTH PASS, the same day, and these are the values below. One pass does not reach the fixed
#: point, because the anchor changes who is left on the book. The third-pass capture left 2020 and
#: 2021 low. Refitted on C2, which is origin `0407ce0e3` (the ex-VAT standing charge) plus the swap
#: under the third-pass block. C2's level sat within 0.07pp of C's in every year, so the
#: standing-charge change did not move this fit. 2020, 2021 and 2024 now all stand above 17, on
#: 8-12 renewal decisions each. The values are graded on capture D:
#: `docs/staging/records/SEAT_PREREGISTRATION_THE_PB4_FOURTH_PASS_IN_THE_EX_VAT_STANDING_CHARGE_WORLD_2026-10-01.md`.
#: ─────────────────────────────────────────────────────────────────────────────────────────────
#: FIFTH AND SIXTH PASSES, 2026-10-03, AND THE TARGET ITSELF MOVED. The commons was re-sited from
#: the refuted version-1 bands onto DESNZ QEP 2.7.1 (`gb_domestic_switching_rate.json` version 2),
#: so every block above was fitted to a record the publisher contradicts in 8 of 10 years. The
#: correction reaches the world twice: `market_departure_rate` (this fit's target) fell in every
#: year but 2017, and `market_switching_multiplier`, a ratio over 2024, roughly doubled in
#: 2017-2021 because 2024 fell the most. So the world departs harder before 2022 at ANY anchor,
#: the book is smaller after it (2024: 49 accounts and 4 renewal decisions, against 65 and 12 under
#: the fourth pass), and 2024's anchor ROSE although its target fell 16.1 -> 9.03.
#: Captured E (new record, fourth-pass block), fitted, captured F, re-fitted 2021 and 2024 only
#: (2017-2020 sat on target to 0.01pp), captured G. On G every fitted year is within 0.3pp of the
#: record, which is under 0.15 of one expected departure on its book. 2023 now has NO renewal
#: decisions in the capture and sits at its SVT floor, 4.52% against 6.33%, LOW, with no lever;
#: its value is kept and multiplies nothing. 2024's 20.8 stands on 4 renewal decisions: the clamp
#: carries more of the level than ever, and that is the rung-1 debt, stated. Captures and grades:
#: `docs/staging/records/SEAT_PREREGISTRATION_THE_LEVEL_ANCHOR_REFIT_ONTO_DESNZ_QEP_2_7_1_2026-10-03.md`
#: and its sibling result.
#: ─────────────────────────────────────────────────────────────────────────────────────────────
#: SEVENTH TO TENTH PASSES, 2026-11-30 TO 12-01: 2021 ONLY. Fix-0 stopped the world re-asking one
#: account at an offer and counting it twice, and production went back to 400 supply points. 15.249529
#: was a fixed point on that world but was never landed. The default-tariff drift's payment gradient
#: (W-A), `d04d7b2949` and the Census cohort traits (`115e591a59`) then moved the book, and it missed
#: by +0.82pp (16.39%). Re-fitted to 12.570731 and captured at `ccbf092701`. 2021 lands at 15.571%
#: against 15.571%, and its whole-book refit returns the same value, so it is a fixed point on 199
#: accounts and 19 renewal decisions. The other years were not re-fitted. On this book they sit 0.8
#: to 3.6pp low, and their refits swing up to 3x (2019: 22.9 on 18 decisions), which is a
#: sample-size result, not a level. Grades P9-P21:
#: `docs/staging/SEAT_FINDING_THE_FIX0_CAPTURES_TWICE_COUNTED_DEPARTURES_ARE_THE_WORLD_RE_ASKED_AT_AN_OFFER_NOT_TWO_FUELS_2026-11-27.md`.
#: ─────────────────────────────────────────────────────────────────────────────────────────────
#: 2024 IS A NAMED GAP, KEPT AT ITS 3 OCT VALUE ON PURPOSE (2026-12-06). It was not borrowed from
#: 2016: 2016 borrows 2024, as the reference year. On the committed anchor10 capture 2024 stands on
#: 12 renewal decisions. Its whole-book level is 8.02% against the record's 9.03%, and
#: `fit_whole_book` returns 32.389163. A refit RAISES it and makes the after-2024 fix-end
#: over-departure worse: un-offered fix ends after 2024 against the cap era run 1.22x now, about
#: 1.6x with 2024 alone refit, and 1.11x with every year refit, while the record reads 0.47x. No
#: value of this lever is right on both. It is fitted to the whole book and reaches only the renewal
#: route, and the SVT floor sits below the record in every year (2024: 5.17% against 9.03%). So the
#: fix end carries the residual, and the residual is not what the record says the fix end did. The
#: cause is on the SVT route or in where the anchor reaches. Neither is a refit:
#: `docs/staging/SEAT_FINDING_THE_REGIME_4_ANCHOR_WAS_NEVER_REFIT_AND_THE_WORLD_STILL_LEAVES_TOO_OFTEN_AFTER_2024_2026-12-05.md`.
YEAR_LEVEL_ANCHOR: dict[int, float] = {
    2017: 6.202429,
    2018: 4.295421,
    2019: 8.081564,
    2020: 8.402043,
    2021: 12.570731,
    2023: 2.033232,
    2024: 20.817509,
}

#: `{year inside the published record with no fitted anchor: WHY}`. This is the half of the
#: partition that makes the guard below liveable, and every entry is a claim an artefact can
#: contradict -- `test_switching_rate_commons` corroborates each against the capture and the record
#: rather than taking it on trust, because a producer that can retire a year by NAMING it refused
#: is the catalogued *refusal names a cause the checker never observed*.
#:
#: THE THREE CAUSES ARE NOT ALIKE AND THE FALLBACKS DIFFER ACCORDINGLY. 2016 and 2025 are outside
#: the comparison window and take the reference year's anchor; 2022 is inside it, is unidentified,
#: and takes `NO_LEVEL_CORRECTION`. A reader shown one cause for all three would go looking for
#: renewal decisions in 2016, which would not help.
UNFITTED_YEARS: dict[int, str] = {
    2016: (
        "2016 is OUTSIDE the comparison window (2017-2024) the fit is scoped to: it carries 1 "
        "renewal decision in `c2` and `ladder` and 3 in `c3`, and solves to an anchor near 16 to "
        "six decimals. An edge year cannot carry a fit and this one was never asked to."
    ),
    2022: (
        "2022 is INSIDE the comparison window and is UNIDENTIFIED. ONE cause binds, and until "
        "2026-09-02 this entry said two did. (i) THE ONE THAT BINDS, and it is STRUCTURAL -- until "
        "2026-09-03 this entry called it capture-scoped and pointed the next reader at a "
        "re-capture that cannot work: 2022 is 100% crisis-forced-passive "
        "(`renewal_engagement.CRISIS_PASSIVE_YEARS`), C1b routes every passive roll to the SVT "
        "segment table, and the capture family therefore carries ZERO 2022 renewal decisions, so "
        "the anchor multiplies nothing and floor equals ceiling. NO CAPTURE OF THE LIVE WORLD CAN "
        "CARRY ONE, at any seed and for any household: the forcing is unconditional in "
        "`rolls_active_renewal` and the divert is unconditional in `renewals.build_renewal_"
        "schedule`, so no fixed term can START in a crisis year and no renewal roll can fire. THE "
        "SENTENCE THIS REPLACES READ: 'c3_shown_price_departure_factors.json carries 53 renewal "
        "rows in 2022 under the retired ten-year block, so a re-capture CAN close this one.' The "
        "row count is right and the inference is wrong, and it is kept here rather than deleted "
        "because a Lane 0 direction was drawn on it. ALL 53 OF THOSE ROWS CARRY "
        "`passive_churn_cap = 0.1`: every one is a forced-passive roll that the pre-C1b world "
        "settled as a fixed term anyway, which is the exact defect C1b was landed to remove. They "
        "are not a population a re-capture restores -- restoring them means re-introducing the "
        "defect. WHAT CLOSES THIS IS A CHANGE TO THE WORLD, not to the capture, and the smallest "
        "one that reaches the anchor is on the SVT route rather than the renewal route: "
        "`run_phase2b` builds every SVT segment's risks with `bill_shock_base=0.0`, "
        "`price_response=0.0` and `dissatisfaction_response=0.0`, and those three are the only "
        "hazards `level_anchor` multiplies. In 2022 the whole book is on SVT, so the year has no "
        "calibration lever of any kind -- which is what `NO_LEVEL_CORRECTION` here actually "
        "records. (ii) THE "
        "SECOND CAUSE WAS VOIDED BY THE MARKET TERM AND IS KEPT HERE RATHER THAN DELETED, because "
        "a refusal whose superseded reason is erased takes the evidence that it was ever checked "
        "with it. It read: 'its SVT floor was 12.09% against a published 4.30% ceiling, and "
        "`build_departure_risks` deliberately does not scale `svt_inertia`, so NO anchor >= 0 "
        "brought 2022 to the record.' The middle clause is still true and is not what moved: the "
        "ANCHOR still does not reach `svt_inertia` -- `departure_risks`'s `CAUSE_SVT_INERTIA` line "
        "carries no `level_anchor`. THE FLOOR IS WHAT MOVED. `c628cb37d` gave `svt_inertia_hazard` "
        "a required `market_switching_multiplier`, and recomputed under that hazard its SVT floor "
        "was 2.54% against a published 4.30% ceiling -- BELOW the target, not 7.8pp above it. "
        "Since the commons moved onto DESNZ QEP 2.7.1 (2026-10-03) the same rows gave a floor of "
        "1.94%, and since the drift gained its sourced engagement gradient (2026-10-07; held on "
        "PB4's drift mix, and c4's 2022 rows carry fewer disengaged households than that mix) they "
        "gave 2.04%, and since the drift carries the payment channel's CIM factor (W-A, 2026-12-01) "
        "they give: SVT floor is 1.91% against a published 3.06% ceiling -- still BELOW, so the "
        "conclusion stands. THAT "
        "FIGURE READ 2.34% UNTIL 2026-09-02 AND ITS CAPTURE WAS NOT COMMITTED: it was re-driven "
        "from `c2_departure_factors.json` paired with an UNTRACKED SVT sibling, which is why the "
        "leg holding it was green in one worktree and red at clean HEAD in every other. It is now "
        "re-driven from `c4_whole_book_departure_factors.json`, the first capture whose two files "
        "describe ONE run with every producer committed. The conclusion is unchanged and was "
        "reached twice independently: a fresh whole-book capture from a clean stem of `19e68169b` "
        "measures 2022's expected departure rate at 2.54% against the same band, and the retired "
        "`ladder` pair re-drives to 2.33%. Every route puts the floor near 2.5%, not near 12%. "
        "THE UNREACHABILITY ARGUMENT THEREFORE INVERTED: 2022 is "
        "now SHORT of the record, which is the direction an anchor exists to close, and the only "
        "thing stopping it is the absent renewal population in (i). The present-tense floor above "
        "is held against a live recomputation by `test_switching_rate_commons.py::test_every_"
        "declared_svt_floor_reproduces_under_the_hazard_the_world_actually_runs`; the past-tense "
        "one is a quotation and is deliberately outside that leg's grammar. Do not clamp it, do "
        "not widen the band, do not interpolate."
    ),
    2025: (
        "2025 is OUTSIDE the comparison window (2017-2024) the fit is scoped to: it is a PARTIAL "
        "year in every capture on disk (15-35 rows against a full year's 49-59), so its realised "
        "rate is not a year's rate and an anchor fitted onto it would be calibrating to a stub."
    ),
}


def year_level_anchor(year: int) -> float:
    """The level anchor for a calendar year.

    OUTSIDE THE RECORD IT IS THE REFERENCE YEAR'S, AND THAT IS NOT A SHRUG. Every hazard already
    carries `market_switching_multiplier(year)`, which is the record's own level ratio inside the
    window and the scaled savings curve's outside it -- so the year-to-year LEVEL movement for a
    synthetic future is already accounted for by that term, and what this has to supply is the
    calibration of the factor population to a rate, which is a property of the population and not
    of the year. Taking the reference year's value says exactly that.

    INSIDE THE RECORD, A MISSING YEAR IS A REFUSAL AND NOT A FALLBACK -- AND UNTIL 2026-09-01 THIS
    BRANCHED ON THE WRONG SET. The condition was `YEAR_LEVEL_ANCHOR.get(year, ...)`, i.e. absence
    from the FITTED TABLE, while the paragraph above justifies the fallback by absence from the
    RECORD. Those are two different sets. They coincide exactly today -- both are 2016-2025 -- which
    is why it went unseen; `market_departure_rate` two files over already branches the right way,
    on `if year in published`.

    THE NATIVE SVT CAPTURE IS THE PROOF THEY COME APART. `9a03f3b44` measured
    `year_level_anchor(2022)` at 3.053619 in a run whose (uncommitted) block was missing 2022,
    against 1.524110 committed. 2022 is squarely INSIDE the record; it silently took the reference
    year's value under an argument written only for synthetic futures, and nothing said so.

    AND THE SENTENCE THAT USED TO END THIS DOCSTRING WAS FALSE ON THE CASE IT FIRED ON. It claimed
    the fallback "fails toward the record rather than toward the 3.45x-short world, which is the
    direction a fallback should fail in". Against each year's own fitted anchor the reference year's
    is 0.657x at 2016 and 1.982x at 2022 -- it overshoots on three of the nine non-reference years
    and undershoots on six, so it has no direction at all. On 2022, the record's LOWEST year at
    4.30%, it nearly doubles the anchor and therefore pushes departures UP, away from the record.
    The old claim holds only against the alternative of no anchor at all, which is not the live
    alternative. It is corrected here rather than deleted so the next reader can see it was made.

    AND "REFUSE OR FALL BACK" WAS A FALSE CHOICE, SETTLED 2026-09-02. The guard above was keyed to
    the RECORD, so the whole-book re-fit -- which honestly identifies seven years of ten -- made the
    accessor raise on 2016, 2022 and 2025 term starts. Those occur in every capture on disk, and
    `year_level_anchor` is on the run's hot path (`customer_events:610`, `run_phase2b:1634/1667/
    1719`), so refusing crashes the world on the record it exists to run. Falling back silently is
    the 1.98x defect above. NEITHER IS THE ANSWER: it is a PARTITION, the shape
    `measure_departure_level.realised_rate_coverage` already uses. A record year is FITTED, or it is
    UNFITTED WITH A DECLARED CAUSE. The guard is unchanged in condition and can still fire -- an
    undeclared gap inside the record still raises -- and what lifts it is a named reason an artefact
    can contradict, never a value.

    So: fitted, return it. Inside the record and undeclared, fail closed and name the reason.
    Inside the record and declared, return the declared value and say so through `anchor_coverage`.
    Outside the record, the reference year's value, unchanged.
    """
    if year in YEAR_LEVEL_ANCHOR:
        return YEAR_LEVEL_ANCHOR[year]
    if year in _published_departure_rates():
        if year not in UNFITTED_YEARS:
            raise ValueError(
                f"no fitted level anchor for {year}, which is INSIDE the published switching "
                f"record ({min(_published_departure_rates())}-"
                f"{max(_published_departure_rates())}), and no declared cause for its absence. "
                "The reference year's anchor is NOT a stand-in: it is fitted to that year's factor "
                "population, and against 2022's own value it runs 1.98x. Either re-fit with "
                "`tools/fit_year_level_anchor.py` and land the block, or declare the year in "
                "`UNFITTED_YEARS` with a cause the capture corroborates -- do not let the fallback "
                "cover a gap inside the record."
            )
        return _unfitted_anchor(year)
    return YEAR_LEVEL_ANCHOR[MULTIPLIER_REFERENCE_YEAR]


def _unfitted_anchor(year: int) -> float:
    """The declared value for a record year the fit does not carry -- and the case decides it.

    Inside the comparison window the fit CLAIMED the year and could not identify it, so no level
    correction is applied. Outside it the fit never claimed the year, and the reference year's
    anchor carries the same justification it carries for a synthetic future: the year-to-year LEVEL
    movement is already in `market_switching_multiplier(year)`, and what this supplies is the
    calibration of the factor population to a rate -- a property of the population, not of the year.
    """
    if year in FIT_COMPARISON_WINDOW:
        return NO_LEVEL_CORRECTION
    return YEAR_LEVEL_ANCHOR[MULTIPLIER_REFERENCE_YEAR]


def anchor_coverage() -> tuple[dict[int, float], dict[int, tuple[float, str]]]:
    """`({year: fitted anchor}, {year: (declared value, why there is no fit)})`, a PARTITION.

    WHY A SECOND FUNCTION AND NOT A WIDER RETURN. `year_level_anchor` hands back a float and a float
    cannot say whether it was fitted. That is not a hypothetical loss: the previous unfitted block
    was detected ONLY because its three unfitted years all read `3.053619` in a capture's
    `sim_level_anchor` column, which is a coincidence of the fallback and not a disclosure. A
    consumer that publishes a per-year level must be able to ask which years are fits, and every
    record year must appear in exactly one side -- a year that is in NEITHER has left the subject
    silently, which is how an emptied subject reaches a constant PASS.
    """
    record = _published_departure_rates()
    fitted = {y: YEAR_LEVEL_ANCHOR[y] for y in record if y in YEAR_LEVEL_ANCHOR}
    unfitted = {
        y: (_unfitted_anchor(y), UNFITTED_YEARS[y])
        for y in record
        if y not in YEAR_LEVEL_ANCHOR and y in UNFITTED_YEARS
    }
    return fitted, unfitted


def world_level_identity() -> dict:
    """WHICH WORLD a run executed in, as something a later artefact can be compared against.

    THE DEFECT THIS EXISTS FOR, and it is a class rather than an instance. A run's artefact records
    `generated_at` and `producing_commit`, and neither answers the only question that matters to a
    reader six days later: is the world this was measured in still the world? A commit hash is not
    an answer -- it moves for every reason, so an artefact whose hash differs from HEAD is the
    normal case and carries no signal at all. The LEVEL is the answer, because departure rate is
    what decides how much book there is to win or lose, and it is the surface every value figure on
    the page is measured over.

    MEASURED ON 2026-09-03, and this is why it is a digest of the whole block rather than a version
    string somebody remembers to bump. `value_cycle_ab_s1_three_arm.json` (2026-08-31) and its two
    floor artefacts were published as the company's standing beat over a flat-rule baseline. The
    anchor was re-fitted twice after they were written, and on ONE population -- the capture the
    arms themselves ran on -- swapping the old block for the live one moves whole-book expected
    departure by **+19.06pp summed across 2017-2024**, a mean absolute **2.70pp/yr**, up to
    **+6.23pp in 2019**. Every published band is 0.5-3.6pp wide, so that is several bands' worth.
    Nothing on the page could notice, because every control in this area asks whether a figure is
    arithmetically right and none asked whether its world still existed.

    A DIGEST AND NOT A DATE. Two runs an hour apart are the same world; two runs either side of a
    re-fit are not, however close their stamps. `_staleness_caveat` in
    `tools/generate_value_arms_data.py` compares two artefacts' timestamps to each other and is
    right to -- but it can only ever say which of two runs is older, never whether either is
    current. This says the second thing, and it says it about the quantity rather than the clock.

    KEYED TO THE PROPERTY. The digest covers every year the accessor can answer for, fitted and
    declared alike, so a re-fit changes it, retiring a year changes it, and a change that moves no
    departure rate anywhere does not. It names no year and no value, so it cannot go stale: a run
    in the live world matches whatever the live world happens to be, and there is no number here to
    update when the block is re-fitted again.

    `fitted` is carried beside the digest because a digest can only ever say SAME or DIFFERENT, and
    a reader who is told "different" is owed which years and by how much.

    TWO PARTS SINCE 2026-09-15, EACH SAYING IN ITS OWN WORDS WHAT IT COVERS. Everything above is the
    DEPARTURE part and is unchanged, including `digest`, which still means exactly what it meant to
    the eighteen places that compare it. What was wrong was not the digest but the NAME it is
    published under: `run_annual_report.run_identity_fields` stamps this whole dict as
    `world_identity` at the top of every artefact, and a reader who reads a matching `world_identity`
    as "same world" was being told half an answer. `39a192ce04c1eda8` is the same on `3957ba848` and
    on this tree, and those two trees hold different HOMES -- the anchor module is byte-identical
    across the change, so this digest could not have moved and the houses moved anyway
    (`SEAT_FINDING_THE_WORLD_IDENTITY_DIGEST_IS_BLIND_TO_THE_HOME_STOCK_2026-09-15.md`). `homes` is
    the second part and answers that question; `what_this_does_not_cover` on each part names the
    other, so neither can be read as the whole.
    """
    record = sorted(_published_departure_rates())
    anchors = {year: year_level_anchor(year) for year in record}
    fitted, _ = anchor_coverage()
    canonical = json.dumps(
        {str(year): f"{value:.6f}" for year, value in sorted(anchors.items())},
        sort_keys=True, separators=(",", ":"),
    )
    return {
        "digest": hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16],
        "anchors": anchors,
        "fitted_years": sorted(fitted),
        "declared_years": sorted(year for year in record if year not in fitted),
        "what_this_identifies": (
            "the departure LEVEL the world was running at -- `year_level_anchor` for every year "
            "inside the published switching record, fitted and declared alike. Two runs sharing "
            "this digest ran over the same departure surface; two that do not are different "
            "worlds however close their timestamps, and no figure from one bounds a figure from "
            "the other."
        ),
        "what_this_does_not_cover": (
            "the HOMES. `_published_departure_rates` is the observed switching record and does not "
            "know what houses this world contains, so a re-drawn housing stock cannot move this "
            "digest and provably has not: `39a192ce04c1eda8` spans the population of `3957ba848` "
            "and the population of this tree, which hold different homes. That question is the "
            "`homes` part beside this one, and this part alone is NOT the world."
        ),
        "homes": home_stock_identity(),
        "demand": home_demand_identity(),
        # Deferred: the payment draw imports the arrears engine, which this module must not load
        # for every reader of a departure rate.
        "payment_methods": _payment_method_identity(),
    }


def _payment_method_identity() -> dict:
    from simulation.payment_behaviour_source import payment_method_identity

    return payment_method_identity()


__all__ = [
    "FIT_COMPARISON_WINDOW",
    "NO_LEVEL_CORRECTION",
    "UNFITTED_YEARS",
    "YEAR_LEVEL_ANCHOR",
    "anchor_coverage",
    "world_level_identity",
    "year_level_anchor",
]

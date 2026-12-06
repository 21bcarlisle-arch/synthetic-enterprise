**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted`

# The regime-4 anchor was never refit, and the world still leaves too often after 2024

*Delivery seat, 5 Dec 2026, found while grading the rankq re-grade
(`docs/staging/records/SEAT_RESULT_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-12-05.md` s.4).*

**What was promised.** The K8 end-of-fix page s.7
(`docs/market_research/what_happens_at_the_end_of_a_fix_and_whether_the_world_does_it_2026-11-25.md`) said: "The regime-4
anchor refit rides the same capture, because both are the same three-step change". The re-grade was to run "after fix 0
and the regime-4 anchor refit".

**What happened.** Fix 0 landed alone (`030f1838c1`: "Fix-0's 2021 anchor lands at 12.570731"). In world
`3f5d1f61f355e9a3` the anchors for 2024 and 2025 are still **20.817509**, which is the value declared for 2016. 2024 is
listed as fitted, and 2025 borrows 2024's value.

**What it costs.** On the refit world (book 61118, 850 accounts, seeds 13131/14141), the un-offered fix ends left at **0.66–0.67** after
2024, against 0.49–0.50 in the cap era. So the world's rate is **1.34–1.35×** the cap era's, where the record says **0.47×** (DESNZ
QEP 2.7.1, 9.0% and 10.4% against about 20.5%). That is off by a factor of about 2.9. On these readings the error is larger than s.7's 1.14–1.24, though on a different
book. Every retention offer after 2024 looks worth more than it is.

**Candidate causes, ranked by evidence.**
1. *The 2024 fit has too few decisions to move off the 2016 value* (s.6 of the K8 page: "fitted on 4 decisions"). The
   value equals 2016's declared figure to six decimals, which fits that cause and is hard to explain otherwise.
2. *The fit is right on its own capture, and the book reaching 2024 is a different population* (survivors of an 8-year
   book). This is untested. A capture of the 2024–25 fix ends on this world would separate 1 from 2.

**Done means.** The 2024 (and borrowed 2025) anchor is refit against QEP 2.7.1 on a capture with enough after-2024 fix ends
to move it, or the code carries the gap by name. The by-regime check (`/var/tmp/vtn-driver/regime/by_regime.py`) then reads
regime 4's world ÷ cap-era ratio within the record's band. This is a world-fidelity change, decided on the record and blind
to company results. It runs against the company (fewer leavers to win back).

**Reverse:** a record; it changes nothing.

## Result, 6 Dec 2026: cause 1 is refuted, and no refit of this lever reaches the record

*Delivery seat. No run was launched. The inputs are the committed anchor10 capture
(`docs/reports/qep_g_second_qep_pass_anchor_departure_factors{,_svt_segment_decisions}.json`, which is byte-identical
to `/var/tmp/se-anchor10-capture/departure_factors_anchor10.json`, world `3f5d1f61f355e9a3`), and the rankq-refit
outputs in `/var/tmp/se-rankq-refit-out`. Decided on the record, blind to company results. Nothing in EP1-A4's pinned
tree was touched.*

**Two corrections to the finding above, beside it.**
- "Equal to 2016's declared figure to six decimals ... hard to explain otherwise." It is explained by construction. 2016
  is an unfitted edge year and takes the reference year's anchor (`MULTIPLIER_REFERENCE_YEAR = 2024`). So 2016 borrows
  2024, not the other way round, and the equality says nothing about the fit. 2024's 20.817509 is the 3 Oct
  fifth/sixth-pass fit (capture G, 4 renewal decisions).
- "Fitted on 4 decisions" was true of capture G. On the current world's capture, 2024 carries **12** renewal decisions,
  226 accounts and 783 SVT decisions.

**The by-regime check, re-run.** `/var/tmp/vtn-driver/regime/by_regime.py` reads `/var/tmp/vtn-out` (the 23–24 Nov
books). Run as written, it gives regime 4 at 0.52/0.42 (twin) and 0.50/0.44 (rankq), which is **1.14–1.24×**. The same
script pointed at the refit world (`/var/tmp/regime4-anchor/by_regime_refit.py`, only `OUT` changed) gives:

| Regime | twin n, left, rate | rankq n, left, rate |
|---|---|---|
| 2 cap era | 98, 49, 0.50 | 97, 48, 0.49 |
| 4 after 2024 | 43, 29, 0.67 | 41, 27, 0.66 |

On the refit world, regime 4's **world ÷ cap era is 1.34 (twin) and 1.35 (rankq)**, against the record's **0.47**. The
world's own P column reads 0.58/0.48 = 1.21. This reproduces the finding.

**Separating the causes on the capture, without a run.** `fit_whole_book` on anchor10 gives, for 2024: whole-book
expected level **8.02%** against the record's **9.03%** (LOW, not high), an SVT floor of **5.17%**, and a refit anchor
of **32.389163**, up from 20.817509. So the 2024 anchor is not high because it was fitted on too few decisions. On the
current book it is too LOW for its own target. The mean un-offered fix-end P(leave) on the capture's renewal rows,
through the fitter's own `_mean_probability`:

| | cap era (2019–21) | after 2024 (2024–25) | ratio |
|---|---|---|---|
| anchors as landed | 0.485 | 0.592 | **1.22** |
| 2024 (and borrowed 2025) refit to 32.39 only | 0.485 | ≈0.78 | **≈1.6** |
| every year refit to the record | 0.701 | 0.779 | **1.11** |
| the record (QEP 2.7.1, steady-share reading) | | | **0.47** |

**Verdict.** Cause 1 is refuted on direction: doing what it asks moves regime 4 away from the record. Cause 2 (the
survivor population) is not needed to explain it and was not tested. The cause is a third one, structural. The anchor
is fitted so the WHOLE BOOK hits QEP 2.7.1, but it multiplies only the renewal-route hazards. The world's SVT route
sits below the record in every year (2019: 13.6% against 20.8%; 2024: 5.17% against 9.03%). So each year's fix ends
carry the residual, record minus SVT floor, spread over however many fix ends that year holds. That quotient has
nothing to do with the record's steady-fix-end-share reading, and at a full fixed point it gives 1.11×, not 0.47×.

**What was done.** The 2024 value is **not** refit, and **not** replaced with `NO_LEVEL_CORRECTION`. At 1.0 the 2024
whole book would fall to about its 5.2% SVT floor, which swaps one wrong measure for another. Either change would also
move `world_level_digest`, which is about an 18h arms retake (P13 shape), and both make the world less faithful on at
least one published measure. The value stays. The gap is carried by name in `simulation/departure_level_anchor.py`,
beside the table: what it stands on, what a refit would do, and why no value of this lever is right. This is the
"carry the gap by name" branch of done-means. The literal `None` was not used, because `year_level_anchor` is on the
run's hot path and every in-window `None` already resolves to a value (`NO_LEVEL_CORRECTION`), and that value is
itself wrong here.

**What follows (handed on, not built here, K8 first).** The lever that can bring regime 4 toward the record is on the
SVT route, or in where the level is applied: an SVT floor nearer the published segment churn (`published_route_split`
puts it at 9.4–14.4% tenure-composed), or an anchor that scales both routes. Either way it is a world design change. It
needs a knowledge page before any build, because the record cannot separate the routes on its own (`phi` is a named
GAP in `docs/reports/published_route_split.json`). Until then, every after-2024 retention reading on these worlds
overstates what an offer saves. That runs in the company's favour, and it is stated rather than corrected.

## Correction, 6 Dec 2026, beside "off by a factor of about 2.9" and "the record says 0.47×"

The record's 0.47 is whole-market switching per **account-year**. The world's 1.34–1.35 is P(leave) per **un-offered
fix-end decision**. These are different quantities, and the steady-share reading that joins them fails on a published
input: the default-tariff share went from 0.51–0.53 in 2019 to 0.80–0.86 in 2024.

Solved per **fixed account-year** on the record's own identity, the after-2024 ÷ 2019 band is:
- **0.60–1.43** if SVT churn fell with the market;
- **0.01–1.39** on the trial and CIM readings;
- **0.01–0.27** only if SVT churn held constant through the crisis, which is the least supported of the three.

The world reads **0.72** at a full refit. So "every retention offer after 2024 looks worth more than it is" is **not
established**, and neither handed-on candidate (a higher SVT floor, an anchor on both routes) is supported. What decides
it is the 2022–25 default-household departure rate, and CIM waves 3–6 crossed by tariff can read that. K8 page §8:
`docs/market_research/what_happens_at_the_end_of_a_fix_and_whether_the_world_does_it_2026-11-25.md`.

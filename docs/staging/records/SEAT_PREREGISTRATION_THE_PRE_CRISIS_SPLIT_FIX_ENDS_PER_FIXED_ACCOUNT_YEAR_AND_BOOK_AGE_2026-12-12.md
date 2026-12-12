**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `unminted`

**Knowledge:** how-households-choose

# Pre-registration: is the world's low pre-crisis fixed:default ratio in the hazard, or in the book's age?

Filed 12 Dec 2026 by the seat executor (claim `w2-k8-pre-crisis-fix-end-vs-default-hazard-split`), BEFORE any read
of the quantities below. Read only, and no world value changes.

**Why.** The SwitTa finding (`docs/staging/SEAT_FINDING_THE_2017_18_ENGAGEMENT_SURVEYS_..._2026-12-12.md`, MEASURED)
concluded that "the gap is in the hazard". But the comparison is between a WHOLE-MARKET survey and ONE small supplier's
book, which every household joined by switching and which began on 1 Jan 2016. A per-fixed-account-year hazard is
`H_fixed = P(leave | fix end) x (fix ends per fixed account-year) + in-term exits`. In a book that is growing, much
of the fixed exposure is first terms that have not ended yet, so ends per fixed account-year sit below 1/term. On
6 Dec the world read 0.32-0.47 ends per fixed account-year for 2017-18
(`SEAT_PREREGISTRATION_THE_AFTER_2024_FIXED_ROUTE_..._2026-12-06.md`). On the default side, every default
household in such a book rolled off a fix recently, so it sits on `SVT_INERTIA_ANNUAL_RECENT` (0.20) and not on the
market's tenure mix (56% long-stayers at 0.05-0.10). If both hold, the world's ratio is low because the book is young,
and the market comparison cannot grade either hazard.

**What is read** (book `390df04279`, `docs/reports/run_output_latest.json` in the shared tree; residential; one leg per
household, electricity preferred; the 2018 SwitTa window, 1 May 2017 to 1 May 2018):
(i) fixed term lengths (`fixed_term_end - start` of the term's first row); (ii) fix ends per fixed household-year;
(iii) P(leave | fix end), external; (iv) the realised H_fixed and H_svt; (v) default household-years by years on default
(< 3 against >= 3).

**Predictions, filed before the read.**
1. Fixed terms are about 12 months (the modal length is 360-370 days).
2. Fix ends per fixed household-year in the window are **below 0.75**. *Wrong if* 0.75 or more. In that case, book age
   does not explain the low fixed hazard.
3. Under 10% of default household-years are at 3 or more years on default.
4. Re-weighting is a STATED BELIEF and not a measurement. Hold the world's P(leave | fix end) and its own recent/long
   SVT rates, give the book the market's term ends (0.5-1.0 a year for 12-24 month fixes) and the market's tenure mix
   (0.56 long-stayers), and the ratio rises into the survey's own-share row (0.75-1.7) or above. *Wrong if* it stays below
   0.75. In that case the per-decision fix-end probability is low against the market as well.

Result goes beneath, and the K8 reading goes in
`docs/market_research/the_pre_crisis_split_between_the_fix_end_and_default_drift_hazards_2026-12-12.md`.

## Result, 12 Dec 2026 (same session, after filing). `/var/tmp/se-k8split/split.py`

1. **HELD.** Every fix that ends in 2016–19 is a 12-month fix.
2. **REFUTED for 2018, held only for 2017.** Fix ends per fixed household-year are 1.29 in the 2018 SwitTa window,
   1.03 in calendar 2018 and 1.19 in 2019. Only the first-year 2017 window reads 0.47. Book age does not explain the
   2018 gap. (`account_state_log` gives 138 distinct fix ends in the 2018 window against 80 electricity fix-end events,
   which is unexplained and is filed as a GAP on the K8 page. H_fixed does not use the count.)
3. **HELD.** 0% of default household-years are at three or more years on default through 2018, and 6.5% in 2019.
4. **MIXED.** At the market's tenure mix (`H_svt` ×0.72), the 2018 ratio is 1.11 in the SwitTa window, inside 0.75–1.7,
   and 0.62 in calendar 2018, below it. The two windows on one book differ by more than the re-weighting does.

What it changes: the SwitTa finding's "the gap is in the hazard" overstated it. Between a fifth and a third of the gap is
book composition, and the self-report misreport measured from Q11 (m = 0.30–0.36) can close most of the rest if it
carries fully into recall. Reading and decision:
`docs/market_research/the_pre_crisis_split_between_the_fix_end_and_default_drift_hazards_2026-12-12.md`.

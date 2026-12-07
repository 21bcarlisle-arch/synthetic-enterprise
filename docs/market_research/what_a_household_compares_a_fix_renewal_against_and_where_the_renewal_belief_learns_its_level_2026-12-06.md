# What a GB household compares a fixed-term renewal against, and where the renewal belief should learn its level

**Knowledge:** acquisition-and-retention-economics

*K8 page for seat continuation `b8-belief-level-k8-page`, written 6 Dec 2026 before any build. It
answers two questions from the cause record in
`docs/staging/done/SEAT_FINDING_THE_LEARNED_RENEWAL_BELIEF_BELIEVES_TOO_FEW_LEAVE_IN_EVERY_SIZE_BAND_2026-12-04.md`
("The cause: result", landed 50906744c7). (1) Which reference does a household measure a renewal offer
against? From 2019, `churn_model.estimate_churn_probability` measures the offer against the cap, and the
belief falls to 0.03–0.13 where the world gives 0.44–0.67. (2) Should B8's `slope_reading` learn an
intercept and weight closed years by recency? No run was launched for this page. The one table below was
printed by `/var/tmp/b8level/table.py` from the commons series and the live belief function.*

## 0. The quantities, defined before the evidence

- **The reference.** The price the household compares the renewal offer against when it decides whether
  to leave the supplier. Three candidates can be read: (a) the **default** it rolls onto if it does
  nothing (the cap from 2019), (b) **its supplier's cheapest tariff**, and (c) **the cheapest fix on the
  market**. A fourth, its own last price, is what the belief used before 2019.
- **The level.** P(leave) at an offer priced at parity with the reference. That is the belief's value when
  the rate term is zero.
- **The fix-end leave rate.** The share of fixed-term enders who switch supplier at or soon after the fix
  ends. This is not the annual all-household switching rate, and the two must not be divided by each
  other (CLAUDE.md, "say what each one counts").

## 1. F11 first: is the world's 2019–21 fix-end leave rate too high?

| What | Figure | Source (in the tree) |
|---|---|---|
| World, un-offered fix ends, cap era 2019 to H1 2021 | **0.42–0.45** | `what_happens_at_the_end_of_a_fix_and_whether_the_world_does_it_2026-11-25.md` §3, §7 |
| World at a near-cost fix (base + £5/MWh), 2019 / 2020 | 0.44 / 0.44 | cause record, fixed-offer grid |
| Published: external leavers in six weeks after a roll, inert incumbent book (17-year tenure) | **6%**, unchanged by a better notice | 2019 end-of-fixed-term trial, `first_renewal_departure_rate_small_gb_supplier.md` §1 |
| Published: looked into switching after an end-of-fix notice | 25% (against 10% after a bill) | Ofgem 2017 EFTC consultation ¶2.8 |
| Published: all-household electricity switching, cap era | ≈ 20.5% a year | DESNZ QEP 2.7.1, `gb_domestic_switching_rate.json` |
| Published: fix-end leave rate for a small supplier's switcher-built book | **GAP**, collected by Ofgem's RFI and never published | `FIRST_RENEWAL_DEPARTURE_PRIOR = None` |

**Verdict: the 2019–21 level is not shown wrong, and not shown right.** It passes the only check the
record supports, which is the regime ratio to the pre-cap era: 0.84–0.90 in the world against 0.86 on the
record (end-of-fix page §7). It is seven times the one published fix-end figure. That figure is a floor for
a book unlike ours, because every household in a small supplier's book arrived by switching. After 2024 the
world is wrong by more than a factor of two (end-of-fix page §7, regime 4: the level anchor of 20.8 was fitted
on 4 decisions). So the 2024–25 "truth" of 0.67–0.95 that the cause record quotes is inflated by a known defect.

**What follows for the design (F11).** Neither remedy below may move the belief towards the world's level
by setting a constant. Both have to reach the level from what a real supplier observes: published series and
its own closed renewals. Then, when the world's regime-4 anchor is refit downwards, a learned level follows
it down, and a calibrated constant would not. A remedy keyed to the world's present answer is the failure
named in "key a control to the property".

## 2. Question 1: the reference a household compares a renewal against

### What the law puts in front of the household

SLC 22C (`docs/domain_artefact_library/regulatory/slc_22c_end_of_fixed_term_statement.md`, in force
6 Dec 2017) requires a statement 42–49 days before the fix ends. It shows three things:

- 22C.3(c)(vii): the **Estimated Annual Cost on the default** the household rolls onto. This is the cost of
  doing nothing.
- 22C.3(c)(viii)–(ix): the **supplier's own Relevant Cheapest Tariff** and Alternative Cheapest Tariff, with
  the Estimated Annual Savings against them.
- 22C.3(c)(ii): "Remember – it might be worth thinking about switching your tariff or supplier", and
  where to get impartial advice.

The comparison a household makes when it shops outside its supplier is the **Estimated Annual Cost** on
Confidence Code comparison sites, in pounds (`pounds_or_percent_…_2026-12-02.md` §1). Those sites rank the
whole market, so the household compares against **the cheapest fix it can get**.

### What the published behaviour says

1. **The default is the cost of inaction. It is not the alternative a household leaves for.** In the 2019
   trial the treatment arm's clearer notice moved households from the default into a **re-fix with the same
   supplier** (internal, 14% → 23%). External leaving stayed at 6%. Being told what the default costs makes
   households act. It does not make them leave.
2. **Households that leave are the ones that shop, and they compare against the market.** After a notice,
   25% looked into switching supplier (2017 ¶2.8). The Ofgem/BMG conjoint (2024, n = 3,235) measured the
   choice between tariffs and found that savings in pounds carry 41% of the weight. A saving is always the
   difference between two tariffs' annual costs, so the household is comparing tariffs it could actually
   take.
3. **When the market had nothing below the default, switching collapsed.** Ofgem's cheapest-deal gap was
   0.0 from 2021-Q4 to 2023-Q2 (`gb_best_deal_gap_to_default.json`). Domestic transfers fell from about
   1.4m a quarter to 0.2m (DESNZ QEP 2.7.1, end-of-fix page §6). Households were facing the same cap as
   before. What had changed was the cheapest deal on the market. The collapse is the record's clearest
   natural experiment on the reference.

**Answer: established in direction, by triangulation.** A household that leaves at a fix end judges the
renewal offer against **the cheapest fix on the market**. The default enters as the cost of doing nothing,
which drives *whether it looks*, and not as the price it leaves for. No published source states a
household's reference point as a parameter. The answer is read from the three behaviours above, so it is
held as a stated belief and not as a fitted figure.

**The cap reference fails the record on its own terms.** In the cap era the cheapest fix sat 17–33% below the
cap (`cheapest_fix_…_2016_2025.md` §2). Measured against the cap, an offer at market parity reads as a
25%-below-cap bargain. Measured against the market, it is an ordinary price that one shopper in four can
beat by looking.

### The belief at real inputs, under each reference

`estimate_churn_probability`, one-year tenure, size scale 1, no stress terms. The default is normalised,
because the belief is scale-free in it. The gap is the year's mean of the commons quarters. Each cell is
believed P(leave) **against the cap / against the cheapest fix**, followed by the offer as a share of the
default. Before 2019 the live belief uses neither reference (it uses its own last price net of the market),
so the cap column for 2016–18 is hypothetical.

| year | gap | at the cheapest fix | cheapest + 5% | default − 10% | at the default |
|---|---|---|---|---|---|
| 2016 | 0.304 | 0.00 / 0.09 (0.70) | 0.00 / 0.13 (0.73) | 0.01 / 0.32 | 0.09 / 0.44 |
| 2017 | 0.244 | 0.00 / 0.09 (0.76) | 0.00 / 0.13 (0.79) | 0.01 / 0.24 | 0.09 / 0.35 |
| 2018 | 0.286 | 0.00 / 0.09 (0.71) | 0.00 / 0.13 (0.75) | 0.01 / 0.30 | 0.09 / 0.41 |
| 2019 | 0.266 | 0.00 / 0.09 (0.73) | 0.00 / 0.13 (0.77) | 0.01 / 0.27 | 0.09 / 0.38 |
| 2020 | 0.287 | 0.00 / 0.09 (0.71) | 0.00 / 0.13 (0.75) | 0.01 / 0.30 | 0.09 / 0.41 |
| 2021 | 0.167 | 0.00 / 0.09 (0.83) | 0.00 / 0.13 (0.87) | 0.01 / 0.15 | 0.09 / 0.25 |
| 2022 | 0.000 | 0.09 / 0.09 (1.00) | 0.13 / 0.13 (1.05) | 0.01 / 0.01 | 0.09 / 0.09 |
| 2023 | 0.022 | 0.07 / 0.09 (0.98) | 0.11 / 0.13 (1.03) | 0.01 / 0.03 | 0.09 / 0.11 |
| 2024 | 0.076 | 0.03 / 0.09 (0.92) | 0.07 / 0.13 (0.97) | 0.01 / 0.07 | 0.09 / 0.16 |
| 2025 | 0.116 | 0.00 / 0.09 (0.88) | 0.03 / 0.13 (0.93) | 0.01 / 0.10 | 0.09 / 0.19 |

**What the table shows.**

- **Against the cap, the belief has no gradient across the competitive range.** Every offer more than
  about 12% below the default saturates at 0. In 2016–21 and 2025 that covers every price a competing
  supplier actually charged. A desk cannot price on a belief whose derivative with respect to the offer is
  zero, and a multiplicative learner cannot lift it either, because 1 − (1 − 0)^m = 0 for every m. This is
  why the cause record finds the level "saturates near its floor". It is a structural defect, not a
  learning defect.
- **Against the cheapest fix, the belief is the same function in every regime.** Parity gives 0.09 and
  +5% gives 0.13 in all ten years. Only the gap to the default moves between years, and in the crisis the
  two references coincide. A household that "has nowhere to go" in 2022 then falls out of the cheapest-fix
  reference by construction. The existing `market_move_pct` netting and the 2022 docstring argue for that
  property in prose.
- **Neither reference reaches the world's 0.44 at a near-cost offer.** Against the cheapest fix, the twin's
  2019–20 renewals (11–28% below the default, end-of-fix page §6) read 0.10–0.25. That sits between the
  published 6% floor and the world's 0.44. The rest is level, which is question 2.

### Is it observable? Yes

`company/crm/save_offer.published_best_deal_gap_share` already gives the company the commons gap
series, for price-match saves. The cheapest fix is `default × (1 − gap_share)`, both published. Nothing
crosses the wall that does not cross it today.

### Design choice and its GAPs

- **Choice:** the rate term's reference becomes the published cheapest fix (default × (1 − gap)) on the
  renewal date, for both fuels, in every year in which the series has a reading. In a quarter with no
  reading, the term falls back to today's path and says so.
- **GAP, pre-2019 default level.** The series' default before 2019 is the large-legacy SVT average. The
  company reads `cap_ceiling_ex_vat`, which returns None before 2019, so the pre-2019 path stays on its own
  last price until an SVT-average reading is in the commons. Whether to put it there is a separate
  knowledge item. It is not filled with the 2019 cap.
- **GAP, dual fuel.** The series is quoted for a typical dual-fuel customer. Splitting the gap by fuel is not
  published. The design applies one share to both fuels, as `price_match_save_rate` already does.
- **Not claimed:** that 0.10 at parity is the right base. The base rate is a separate constant with its
  own origin (`BASE_CHURN_RATE`). Question 2 decides how the level is learned.

## 3. Question 2: should `slope_reading` learn an intercept and weight closed years by recency?

### What the code does (read 6 Dec on origin/main 50906744c7)

- `slope_reading` (`company/pricing/discovered_price_sensitivity.py`) fits a centred slope:
  `raw = cov(left − believed, x) / var(x)`. That is correct for a slope: the mean residual does not leak
  into it.
- `learned_correction` returns `delta`, and `enriched_churn_estimate` applies it as `result += delta * move`, **through x = 0**. A
  centred fit has to be applied centred, `delta × (x − x̄_window)`. Applied through zero, it shifts the
  level by `delta × x̄`. With delta −0.28 to −0.90 and the learned arm's x well above the value arm's
  (margin over base 109–195 against 81–129 £/MWh), that shift is the cause record's C1 gap of +0.07 to
  +0.35. **This is a defect in the arithmetic, not a modelling choice.**
- The level already has a learner. `competitive_pressure.reading` is an observed-over-expected multiplier
  over every closed year, never forgotten, applied in survival space.

### Answer

**(a) Do not give `slope_reading` an intercept.** The level has a learner already. A second one would
assert the same claim twice, which is the shape `churn_model` refuses for its two distress terms. Fix the
centring instead: apply `delta × (x − x̄)` with the window's own x̄. This is a correctness fix with no new
constant, and it moves no belief at x = x̄.

**(b) The level is learned in one place, `competitive_pressure`, and that learner weights by recency.**
The record supports the need for recency, not a rate. GB domestic retail changed regime three times in
seven years, each visible in a published series the company already reads: the cap (2019-01), the zero gap
(2021-Q4), and fixes returning (2023-Q3). A window that pools all closed years always straddles at least
one of those breaks. The cause record shows the cost: the 2019 regime opens on a multiplier learned from
2016–18, when the belief erred the other way.

- **GAP, the forgetting rate.** No published figure fixes how quickly a supplier should discount its own
  past renewal experience. That is a method parameter, and it still needs an origin. The design's choice
  is to **restart the level window at a regime break read from the published gap series**: a quarter where
  the gap crosses zero, or the cap's start. Inside a regime, years are pooled. This uses no free decay
  constant, its breaks are published, and it can be audited. The alternative, exponential decay with a
  stated half-life, is kept as the fallback if a regime window proves too short to resolve. It would carry
  a labelled range, not a point.
- **The slope uses the same window.** B8's slope from 2017 was the slope of a regime whose level erred the
  other way. Under (a) and (b), the slope is fitted on residuals after the level correction, inside the
  same regime window.

**(c) Order.** Question 1 first, because a learner cannot scale a belief stuck at 0. Then the centring fix
(a), because it is arithmetic and removes the learner's own push in the wrong direction. Then the regime
window (b).

## 4. What a build would be graded against (pre-registered here, before any build)

One probe pair on the B8 rows, changing one thing at a time, with the residual = world − believed as in
`learned_residual_by_size_band`:

- **P1 (reference only).** For 2019–20 fix-end renewals, believed P(leave) at the value arm's offers
  rises from 0.08–0.11 to **0.15–0.30**, and the belief's derivative over the competitive range is
  non-zero in every year with a gap reading. *Wrong if* the 2019–20 believed level stays below 0.12, or if
  2022 beliefs move by more than 0.02 (in 2022 the two references coincide).
  *Correction, 7 Dec (P1 probe pair): the 0.08–0.11 baseline is the bare reference term, not the
  belief the value arm prices on, which read 0.36 off and 0.61 on (n = 38). The kill condition held, but
  the band did not. Grade and R13 trip: the 2026-12-06 renewal-belief finding, "P1: graded".*
- **P2 (centring only).** The learned arm's band residual falls to within ±0.05 of the value arm's in
  bands with n ≥ 30 (C1's original prediction, now with a stated mechanism). *Wrong if* the learned − value
  gap stays above 0.05 in a majority of band-seeds.
- **P3 (regime window).** The 2019 observed-over-expected multiplier, read at the start of 2020, sits
  above 1 where today it is pooled with 2016–18. *Wrong if* it is at or below 1.
- **Against the thesis (R13).** Each of P1–P3 raises believed leaving. That makes the per-customer arms
  more cautious, and it should *lower* their headline advantage in 2019–21. If the advantage rises without
  being predicted, treat it as a defect in the build or the grade, not a win.

## 5. What is not established

- A small supplier's fix-end leave rate in any regime (GAP, §1). It is the number that would settle
  whether the world's 0.44 or the belief's level is the one that is wrong.
- Whether the share of fix-enders who look (the 25% of ¶2.8) differs for a switcher-built book. A
  two-stage belief, P(look) × P(leave | look, gap to cheapest), would follow the record more closely
  than one linear term, but it needs that share. It is recorded as the next knowledge question, not
  designed here.
- Whether DESNZ transfers include SoLR moves (end-of-fix page §7, GAP). This affects regime 3 only.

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

### 2a. Whose default: the household's own payment method (Q4, added 11 Dec 2026, before any run)

B8's third Expert Hour (Q4) found the slope's own move measured against the published (DD) level for
every channel. **What the rules require** is already established in
`default_tariff_cap_and_epg_on_the_bill.md` (S4, choices 6–7). The cap is set per payment method, and
this company's default tariff for a household is min(the published level, the method's own column).
The world prices that household's default at that level, and the company clamps it there.

- **Choice.** Behind `DecisionPolicy.renewal_belief_own_payment_method`, which is off on every policy,
  B8's own move is booked and applied against that same min(). The one definition of it is
  `discovered_price_sensitivity.slope_reference_rate`, and the churn desk and the rate chain both
  read it. The method is the supplier's own record, so nothing new crosses the wall.
- **What moves, at real inputs (read 11 Dec).** Only prepayment moves, and only where its column is
  lower: an offer 5% over DD reads as 6–10% over the prepayment default in 2019–21 and 2024. Direct
  debit is the published level. **Standard credit never moves**, because its column is above
  published in every window and min() keeps the DD level, which is what this company charges it. Oct
  2022 – Jun 2023 does not move either.
- **The rate term's own reference is not changed.** Only B8's slope exposure is, so one variable
  moves.
- **Not claimed.** That a prepayment household *compares* against its default rather than the
  cheapest fix (§2 says a shopper compares against the cheapest fix). Q4 corrects which default the
  slope is measured against. It does not reopen §2.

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
  *Correction, 7 Dec (P2 probe pair, one seed): not refuted, but it did not hold in every band. Low went
  +0.064 → +0.015 and medium +0.084 → +0.035. High went +0.168 → +0.120 and stays outside ±0.05: centring
  removes about 0.05 in every band, a level shift rather than a fix in proportion to each band's gap. No
  money is credited (learned vs value +£22, SNR 0.9). Grade: the 2026-12-06 renewal-belief finding, "P2: graded".*
- **P3 (regime window).** The 2019 observed-over-expected multiplier, read at the start of 2020, sits
  above 1 where today it is pooled with 2016–18. *Wrong if* it is at or below 1.
- **Against the thesis (R13).** Each of P1–P3 raises believed leaving. That makes the per-customer arms
  more cautious, and it should *lower* their headline advantage in 2019–21. If the advantage rises without
  being predicted, treat it as a defect in the build or the grade, not a win.

## 4a. P1 at book scale: the paired run, pre-registered (7 Dec 2026, before launch)

*Delivery seat, claim `renewal-belief-p1-book-pair`. Written before any of the four configurations ran.*
P1's probe was one seed, had no renewal in 2022, and graded margin only. This run grades the open row
"the per-customer arm does not beat the flat twin" at book scale, and puts the household side next to the
company side (M2).

**Design. One variable only.** `renewal_belief_against_cheapest_fix` is off in the `*_off` configurations
and on in the `*_on` ones. It is set on `CURRENT_POLICY` and `VALUE_ARM_POLICY` alike, as this driver family
sets every switch. P2 (`renewal_belief_slope_centred`) is held off in all four.
- `cut` is the per-customer arm: `renewal_belief_by_ending_term` plus `retention_cut_at_the_flips`, the 0.12 cut.
- `twin` is the flat twin, with both of those off. The twin runs in both halves, because its value arm also
  prices on the belief P1 moves.
- Book 61118, churn pair 13131/14141, which is the refit grade's (`7e139a06a`).
- Base `fefd760fc7`, unpatched. The pin is the empty diff (`e3b0c442…`).
- `world_identity.digest` on that base is **`3f5d1f61f355e9a3`**, the refit grade's own world. It was read
  before launch. Book 850 accounts, 400 founders, confirmed by dry run.
- Driver `/var/tmp/p1book-driver/driver.py` (sha256 `b8780950…`), run serially by `run.sh`. Grader
  `/var/tmp/p1book-grade/grade.py` (sha256 `f59966b8…`).
- The money rows use `grade_new_book.py`'s method: 2,000 household resamples, seed 20261117, divided by
  `twin_off`'s control household-years.
- Grader self-test on the refit rankq/twin files: it reproduces the filed point, −0.148. Its interval reads
  [−0.498, +0.146] where the filed one was [−0.509, +0.134], because it is the same method on a different
  resample draw. Identical halves read exactly 0.

**R13, as re-stated after P1's probe trip.** Raising the belief costs the company margin only where the
belief sits at or above the world. Where it sits below, as P1's probe found in 2019–20 (0.36 against
0.78–0.84), a higher belief lowers the offer, keeps households, and can raise the headline. So a headline
rise is **not** by itself a defect. It is credited only if all three of these hold:
- (a) C0 and G4b below hold. That means nothing moved that P1 cannot reach.
- (b) In G4, the believed-minus-world gap shrinks in the years where the value arm's money moved.
- (c) The household side (G1) does not fall. A company gain bought by charging households more would be
  transfer, not value created (M2).

If the headline rises while (b) fails, that is a defect in the build or in the grade, as §4 says.

| | Measure (grader section) | Predicted | Wrong if |
|---|---|---|---|
| **C0** | Flat control arm, ON − OFF, both configurations | **exactly £0**, 0 moved units | Any moved unit. That would mean P1 reaches `flat_rules`, the halves differ by more than one thing, and G1–G3 are void |
| **G4b** | Value-arm rows with a term start before 2019, ON against OFF | **identical** (no cap reading, so no gap) | Any row differs. The run is then void |
| **G1** | Household saving against the default tariff, value arm, ON − OFF, £/hh-yr (mean of seeds, 95%) | **+£2.0 (+£0.5 to +£5.0)** in both `cut` and `twin`. Lower gap-year margins mean stayers pay less | Point at or below 0 in either configuration, or a lower bound below 0 in both. Above +£8 is a defect to find before reading anything else |
| **G2** | Company margin: value-arm net, ON − OFF, £/hh-yr | **+£0.35 (−£0.15 to +£1.0)** per configuration. This is the probe's sign at book scale, damped by real lifetimes. The point is not expected to clear zero | Point below −£0.5 in either (R13's old direction, when it applies). Above +£2.0 is a defect to find first |
| **G3 off** | `cut` − `twin`, advantage over the flat book, P1 off | **−£0.15 (−£0.60 to +£0.30)**, cannot tell. This is the refit grade's reading on the same book and world | Lower bound above 0 (the open row is closed without P1), or upper bound below −0.6 |
| **G3 on** | `cut` − `twin`, advantage over the flat book, P1 on, with its interval | **−£0.10 (−£0.60 to +£0.40)**, cannot tell. P1 moves both value arms the same way, so the difference moves by under £0.30 | Shift ON − OFF in (cut − twin) beyond ±£0.50. A lower bound above 0 would close the open row in the per-customer arm's favour, credited only under R13 (a)–(c) |
| **G4** | Believed against world P(leave) by year, value arm. The world's P is the one it states at the offered rate | See the four rows below | See the four rows below |
| G4 2019–20 | | OFF believed ≈ 0.30–0.45 against world ≥ 0.70. ON believed **0.50–0.70**. The gap \|believed − world\| shrinks by ≥ 0.15 | ON believed below 0.45, or the gap shrinks by less than 0.10 |
| G4 2021 | | ON − OFF believed rises **+0.05 to +0.20** (gap 0.167 is smaller) | Falls, or rises more than 2019–20 does |
| G4 2022–23 | | ON − OFF believed within **±0.03** (the two references coincide) | Beyond ±0.05 |
| G4 2024–25 | | ON − OFF believed rises **+0.02 to +0.12**. The gap to the world stays above 0.35. P1 does not reach the after-2024 under-belief, and that world is not refit | The gap closes below 0.25. That would be a surprise, to be explained before anything is credited |

**What would change what we do.**
- If G3-on's interval sits above zero and R13 (a)–(c) hold, P1 is a candidate for the standing value
  policy, as its own decision with its own record. It is not made one by this grade.
- If C0 or G4b fails, the run is void and P1's wiring is re-read.
- If G1 is negative while G2 is positive, P1 is a transfer and is not adopted.
- Whatever the result, the after-2024 world is still unrefit, so no reading of 2024–25 is credited
  as fidelity.

**Launch:** `longjob-renewal-belief-p1-book-pair`. Artefact `/var/tmp/p1book-out/pair_done.txt`, which is
written only when all four configurations are on disk. It is queued behind the P2 probe pair
(`longjob-renewal-belief-p2-probe-pair`, 11.5 GB). Expected wall time is about 36 h: four configurations at
the serial rankq rerun's measured 8 h 58 min and 10.1 GB peak. The grade is the seat continuation
`renewal-belief-p1-book-pair-grade`, keyed to this artefact.

**Relaunched, 7 Dec 2026 ~23:40 UTC, with nothing changed.** The 12:43 launch never ran a configuration. It
exited 3 at `run.sh`'s own pin check ("worktree HEAD is not fefd760fc7") because the worktree had moved off its
pin before the job reached it. Its log is kept at `/var/tmp/p1book-out.died-20261207T1243/`. The relaunch
recreates `/var/tmp/p1book-wt` detached at `fefd760fc758a082cdd50a1092e67373257c6c7c`, git-locks it
(reason `renewal-belief-p1-book-pair`) before launch, and re-asserts HEAD in the launch line ahead of `run.sh`.
A dry import on that tree read book seed 61118 with 850 accounts, and the code diff hashes to the empty-diff
pin (`e3b0c442…`). Driver, grader, configurations, seeds and predictions are unchanged. The P2 pair has
cleared, so the job now queues for memory behind the d48 same-period pair (12.5 GB), in
`longjob-renewal-belief-p1-book-pair-queued`.

*Graded, 9 Dec 2026: not void (C0 and G4b held). **G1 refuted**: the household side is about £0, at −£0.01 in `cut` and +£0.26 in `twin`, against +£2 predicted. **G4 2021 refuted**: it rose +0.23, more than 2019–20's +0.16. G3 cannot tell, with P1 off and with it on (+£0.06 [−0.06, +0.24]), so P1 is not a policy candidate and the open row stays open. The 2019–20 gap shrink is partly the lower offer moving the world's stated P(leave), not only the belief rising. The full grade is in the 2026-12-06 renewal-belief finding, under "P1 at book scale: graded".*

## 4b. Why P1 does not reach 2024–25: the leading cause (7 Dec 2026, before any build)

*Delivery seat, claim `renewal-belief-2024-25-under-belief-cause`. Read only. Nothing was run except two
scripts over P1's probe pair (`/var/tmp/p1probe/probe_{off,on}.json`, built from 53e8811dbc):
`/var/tmp/p1y24/rows.py` and `/var/tmp/p1y24/implied_m.py`.*

**The quantity.** "The arm believes 0.33 / 0.37 where the world leaves at 0.93 / 0.92" is the 2024 / 2025
mean P(leave) at **the value arm's own offer**, on electricity rows that do not ride on another leg (n = 8 / 10).
Those offers are **281–362 £/MWh against a default of 213–257**, so they sit 30–60% above the cap. The world's
0.97 on most of those rows is the world's ceiling at a price above the default. It is not a fix-end level.

**What each candidate predicts, against the rows.**

| Year | Rate term at the offer (P1 on) | Believed | World | Implied multiplier, median (range) | Published prior `market_conditions_multiplier` |
|---|---|---|---|---|---|
| 2019 | 0.42 | 0.64 | 0.58 | 2.02 (0.50–6.19) | 2.31 |
| 2020 | 0.47 | 0.58 | 0.68 | 1.49 (0.36–3.17) | 2.24 |
| 2021 | 0.44 | 0.66 | 0.68 | 1.69 (0.84–7.95) | 1.72 |
| 2024 | 0.36 | 0.33 | 0.94 | 0.91 (0.48–2.08) | 1.00 |
| 2025 | 0.37 | 0.37 | 0.92 | 0.96 (0.28–4.17) | 1.15 |

The implied multiplier m solves 1 − believed = (1 − rate term)^m. The rate term is `estimate_churn_probability`
at the row's own offer, old rate, published default and gap. Tenure is read from the account id's join year,
which is approximate, so the ranges are wide. The engagement factor is folded into m.

- **(b) is the leading cause: the company's level, not its learner.** The rate term at the arm's offer is about
  the same in 2024–25 (0.36–0.37) as in 2019–21 (0.42–0.47). What changes is the multiplier, and the median
  implied multiplier tracks the **published prior** in every year (0.91 against 1.00 in 2024, 2.02 against 2.31
  in 2019). That prior is all-household switching per account-year, normalised to 2024 = 1.0 (DESNZ QEP 2.7.1).
  Its 2024 / 2019 ratio is 0.43. d7a4ead9c showed that this ratio carries a change in composition. The
  default-tariff share went from 0.51–0.53 to 0.80–0.86, and per **fixed** account-year the record admits
  0.60–1.43, or 0.01–1.39 on the trial and CIM readings. So a fix-ender's belief is scaled by a whole-market
  ratio that counts a different population. That is the "say what each one counts" defect. In 2019–21, the
  multiplier of about 2 lifted a too-low base level up to the world. After 2024 it does not, so the belief
  falls back to the bare rate term. Under P1 the multiplier also counts opportunity twice, because the
  cheapest-fix reference already carries it ("nowhere to go" in 2022, §2). That is the same shape §3(a)
  refused for a second intercept.
- **(a) P3 does not predict it.** P3 changes only the window of the ledger's observed-over-expected update.
  The ledger is armed in the run loop (`run_phase2b.py`, beside the loss booking). But the implied multiplier
  sits at or just below the prior in every year, so the pooled update carries little weight here. A regime
  window starting at 2023-Q3 would hold fewer closed decisions than the pooled one: the probe has no renewal
  starting in 2022–23. With fewer decisions the reading falls back towards the prior, which is 1.00 / 1.15.
  P3 can move 2024–25 by little, in either direction.
- **(c) does not hold at the quantity the bands count.** The bands from d7a4ead9c are 2024 / 2019 ratios of
  departures per fixed account-year. The world's reading on that measure is 1.05 against 2019 at the landed
  anchors, and 0.72 at a refit. Both are inside 0.60–1.43. The 0.92–0.93 is P(leave) per decision at an
  offer above the cap, which no band counts. At the market's cheapest fix (the nearest level-grid point) the
  world reads a mean of 0.67 in 2024 (0.49–0.82), against 0.28–0.58 on the 2019 rows. That ratio, about 1.5,
  is a per-decision reading, so it is set beside the bands, not graded against them. No world finding is filed.

**How much (b) can explain, at real inputs.** If the 2024–25 rate term of 0.36 were scaled by a fixed-account
multiplier at the band's 2024 / 2019 range against 2019's 2.31 (m from 1.39 to 3.30), the belief at the arm's
offer would be **0.46–0.77**, against 0.33 today and 0.93 in the world. It closes some of the gap, not all of it.
What is left is the rate term's slope above the default. The world leaves at 0.97 at offers 30–60% above the
cap, and the belief gives 0.36. That is a second, smaller cause, recorded but not designed here. A higher
belief also lowers the arm's own offer, which lowers the world's P(leave) at that offer, so the 0.93 target
moves when the belief moves.

**Prediction, filed before any build. Each line could fail.**
1. A build that replaces the multiplier's prior **for fixed-term renewals** with a fixed-account switching
   prior read from published series, on P1's probe pair otherwise unchanged, raises 2024–25 believed P(leave)
   at the value offer from 0.33 / 0.37 to **0.45–0.70**. 2016–18 rows stay bit-identical. *Wrong if* the rise is
   under 0.08, or if 2019–21 beliefs rise by more than 2024–25's do.
2. P3 alone (the regime window) moves 2024–25 believed P(leave) by **under 0.05**. *Wrong if* it moves by 0.10
   or more. In that case (a) was the leading cause and this section is wrong.
3. Neither build brings the 2024–25 believed-minus-world gap below 0.15. *Wrong if* it does. That would mean
   the slope above the default is not the remainder.

**GAP that gates the build.** A fixed-account switching prior needs the departure rate of default-tariff
households for 2022–25 (d7a4ead9c's open GAP), because R = s·H_svt + (1 − s)·H_fixed. CIM waves 3–6 crossed
by tariff can read it. Until that is in the commons, the build carries `None` with that reason. It is not
filled with 2019's multiplier. The next item is that knowledge read, then the build:
`docs/staging/SEAT_FINDING_THE_RENEWAL_BELIEF_SCALES_A_FIX_ENDER_BY_ALL_HOUSEHOLD_SWITCHING_2026-12-07.md`.

## 4c. The gating read: CIM waves 1–6 crossed by tariff cannot supply a fixed-account prior (8 Dec 2026, before any build)

*Autonomous worker, item `seat-finding-the-renewal-belief-scales-a-fix-ender-by-all-household-switching`. This is
the knowledge read §4b names as the gate. Nothing in `company/` moved.*

**The quantity wanted.** `H_fixed(y)`: external departures per **fixed** account-year, for 2022–25, so that a
fix-ender's prior counts fix-enders. §4b's identity `R = s·H_svt + (1−s)·H_fixed` gives it if `H_svt` is read.

**Source.** Ofgem, *Consumer impacts of market conditions survey*, wave 6 data tables (XLSX, 27.4 MB, the URL in
`gb_domestic_switcher_split_cim_2022_2025.md` §7, fetched again 8 Dec 2026). Sheet `W2W Tables`, **Table 109**, C4
"I/we have switched to a new supplier", banner *Tariff type*, columns W1–W6 Fixed and W1–W6 Variable. The numbers are
weighted, six-month, self-reported, and cover either fuel. Only the internal row of this table had been read before
(switcher-split §4b). Its external row is below.

| Wave | Fieldwork (six months back from) | Fixed: switched supplier | Variable: switched supplier | Fixed ÷ Variable | **Self-reported fixed share of base** | Published fixed share (1 − s) |
|---|---|---|---|---|---|---|
| W1 | Mar 2022 | 205.0 / 1825.1 = 11.23% | 62.9 / 1048.6 = 6.00% | 1.87 | 0.635 | not established (2021) |
| W2 | Jul 2022 | 182.0 / 1697.6 = 10.72% | 63.1 / 1256.9 = 5.02% | 2.14 | 0.575 | 0.10–0.20 |
| W3 | Nov–Dec 2022 | 147.3 / 1778.7 = 8.28% | 105.1 / 1678.3 = 6.26% | 1.32 | 0.515 | 0.10–0.20 |
| W4 | Jul 2023 | 93.6 / 1673.9 = 5.59% | 64.2 / 1760.1 = 3.65% | 1.53 | 0.487 | 0.10–0.20 |
| W5 | Jan 2024 | 111.6 / 1724.1 = 6.47% | 80.4 / 1714.9 = 4.69% | 1.38 | 0.501 | 0.14–0.20 |
| W6 | Jan–Feb 2025 | 149.9 / 2141.3 = 7.00% | 33.0 / 1300.8 = 2.54% | 2.76 | 0.622 | 0.30–0.36 |

The published share comes from `tools/published_tariff_mix.default_tariff_share`, all-domestic basis.

**What the table cannot do, and why.** The banner does not count fixed contracts. In W4, fieldwork July 2023, 48.7%
of households call themselves fixed. The published record puts about 90% of households on the default tariff at
April 2023, and fixes did not come back onto the market until the second half of 2023. The self-reported share stays
between 0.49 and 0.64 in every wave, while the published share moves by about 25 points. So "Fixed" in this banner is
a household's own description, probably including the capped default felt as fixed. It is not the contract state
the identity needs. Switcher-split §4b recorded this conflict at W6 only and said that any use of the banner as a
population share must settle it first. Settled: it is not admissible here. Solving the identity with these columns
as `H_fixed` and `H_svt` would divide two correct figures whose ratio is not a quantity. That solve is not done.

**What it says if read at face value. Recorded because it runs against this page's thesis (F11).** From W1 to W6,
households calling themselves fixed fell to **0.62×** in external switching. Households calling themselves variable
fell to **0.42×**, and all households to **0.57×**. The all-household multiplier fell to 0.58× from 2021 to 2024
(15.57% to 9.03%). If the banner meant contract state, the per-fixed-household fall over 2021→24 would be about the
all-household fall, and composition would explain almost none of the 2021→24 leg. §4b's thesis rests on the
2019→24 leg (0.43×), which CIM does not reach, because wave 1 is already inside the crisis. So the reading neither
supports nor refutes §4b, and it weakens the thesis's reach into 2021.

**Effect on §4b's predictions.** None is graded, because no build ran. Prediction 1's band (0.45–0.70) assumed a
fixed-account prior read from published series. **No such series is established**, so the band has no build to
grade yet. This is written before any build, and it is not moved to fit anything.

**Design consequence (K2, K8).** A default-off switch whose fixed-account prior is `None` in every year cannot
change a single belief. It would be a guard that refuses everything, and building it now would pass every test while
proving nothing. **The switch is not built until a fixed-account series exists for at least one year in 2022–25.**
The open item stays open with this as its blocker.

**GAP. Where the series could still come from:**
1. A published survey that asks contract state at the move with a contract-end date, not a self-description. None
   was found in the switcher-split search (§6 there).
2. **The company's own book.** `CompetitivePressureLedger.ending_term_multiplier` already learns observed over
   expected losses by ending-term type, and `churn_desk` reads it. The renewal belief that prices does not read it.
   Applying it to the pricing belief is observable and needs no published series. *Prediction, before any probe:* it
   does not lift 2024–25. Its expected counts already carry the year prior, and it pools closed years, so a book whose
   2019–21 fix-end losses matched the belief (§4b table: 0.64 / 0.58 / 0.66 believed against 0.58 / 0.68 / 0.68 in
   the world) reads a ratio near 1. *Wrong if* it moves 2024–25 believed P(leave) at the value offer by 0.08 or more.
   If that prediction holds, the book route also cannot carry a level change that arrives in a year with no closed
   renewals, and the fix needs a year-specific observable.
   **Graded 8 Dec 2026, offline on P1's probe pair. Refuted on its letter, held on its direction.** At the struck
   offer, which is what the ledger books, the multiplier reads 0.61–0.68, not near 1. It moves 2024–25 belief by
   −0.09 to −0.105, away from the world's 0.92–0.94. At the value offer it moves by −0.07 to +0.01. The closed years'
   belief overstates leaving near cost and understates it far above the cap. That is §4b's slope remainder, and a
   level multiplier cannot separate it. This route is closed for the level. The table is in the finding.
3. The pre-2022 per-tariff readings (Ofgem consumer engagement surveys 2017–2019) for a 2019 `H_fixed` on the same
   kind of instrument. They are not read here, and they would carry the same self-report caveat. **Read 12 Dec 2026 (§4e):** 2017–18 record the tariff a switcher left, which is a better instrument than CIM's. They give a
   pre-crisis `H_fixed`. 2019 is not tabulated. The 2024 term is still missing, so the gate is unchanged.

## 4d. B14's level remedy: one reference for the whole belief, and the year prior still gated (12 Dec 2026, before any run)

*Delivery seat, claim `b14-level-remedy-year-prior-and-saturated-cap-term`. The regime-window grade
(`docs/staging/records/SEAT_RESULT_B8_THE_REGIME_WINDOW_PAIR_GRADED_2026-12-12.md`) leaves 0.12–0.27 of
band residual and names this page's §4b year prior plus §2's saturated cap term as the cause. This
section decides what of that can be built now.*

**§2's saturated cap term: its remedy is already built, and the pair that left the residual ran without it.**
P1 (`renewal_belief_against_cheapest_fix`) moves the rate term off the cap. The regime-window pair held it
off in both halves, so the cap was the reference there (that prereg's "the cap stays, for this pair"). P1's
own book pair (§4a) did not earn adoption on the value arms. It has never been run on the learned arm inside
the regime window, which is the configuration B14's band residual is measured on.

**Does the cap stay the slope reference? No, not once the rate term reads the cheapest fix.** B8's own move
(`slope_reference_rate`) still reads the default when P1 is on (`enriched_churn_estimate`'s comment: "P1
changes the rate term's reference only"). Printed at real inputs (`/var/tmp/b14level/table.py`, cap ex VAT,
DD, mid-June, gap from `gb_best_deal_gap_to_default.json`):

| year | gap | own move of an offer at the cheapest fix, against the cap / against the cheapest fix | at the cap | at the cap + 30% |
|---|---|---|---|---|
| 2019 | 0.298 | −0.30 / 0.00 | 0.00 / +0.42 | +0.30 / +0.85 |
| 2020 | 0.327 | −0.33 / 0.00 | 0.00 / +0.49 | +0.30 / +0.93 |
| 2021 | 0.246 | −0.25 / 0.00 | 0.00 / +0.33 | +0.30 / +0.72 |
| 2022–23 | 0.000 | 0.00 / 0.00 | 0.00 / 0.00 | +0.30 / +0.30 |
| 2024 | 0.089 | −0.09 / 0.00 | 0.00 / +0.10 | +0.30 / +0.43 |
| 2025 | 0.140 | −0.14 / 0.00 | 0.00 / +0.16 | +0.30 / +0.51 |

Gas reads the same shares. Against the cap, an offer at market parity reads a different own move in every
regime: −0.30 in 2019, 0 in 2022, −0.09 in 2024. The slope learner is then fed the year's published gap as
if it were the household's response to this supplier's price. Pooled, or applied through zero, that
becomes a level error that changes sign between regimes, which is the shape of the cause record's
"the slope is learned from 2017's over-belief" read from the other side. Against the cheapest fix, parity
is 0 in every year, and the move is only the offer's position against what the household could get.
Measured against two references, the belief's two terms count two different things.

- **Choice.** Behind `DecisionPolicy.renewal_belief_slope_against_cheapest_fix`, which is off on every
  policy, B8's own move is booked and applied against default × (1 − gap). The gap is the quarter's
  published reading, the same one P1 reads. A quarter with no reading keeps the default. Before 2019 there
  is no default, and the fallback is unchanged. It composes with Q4: the method's own default, then less
  the gap. Nothing new crosses the wall (`published_best_deal_gap_share` is already read for P1 and the
  price match).
- **It is a separate switch from P1, not a consequence of it**, so that the pair can attribute P1's move
  and the slope reference's move separately (prereg below).
- **GAP, carried from §2.** The gap is quoted for a typical dual-fuel customer, so one share is applied to
  both fuels.

**§4b's year prior: still not built. The gate in §4c has not opened.** The remedy §4b names replaces the
all-household multiplier with a fixed-account switching prior. No published series counts fixed contracts in
any year (§4c: CIM's tariff banner is self-described). The own-book route was graded and moves 2024–25 away
from the world (§4c GAP 2). A switch whose prior is `None` in every year would refuse every renewal and prove
nothing. Nothing has changed since 8 Dec that would open it, so it is not built, and the residual it explains
is predicted to remain (§4b prediction 3). The open route is §4c GAP 3: the 2017–19 consumer engagement
surveys for a pre-crisis per-tariff reading, carrying the same self-report caveat. That is a knowledge read,
filed as the next item, not a build.

**Pre-registration:** `docs/staging/records/SEAT_PREREG_B14_THE_RENEWAL_BELIEF_HAS_ONE_REFERENCE_2026-12-12.md`.

## 4e. §4c GAP 3, read: the 2017–18 engagement surveys record the tariff a switcher LEFT (12 Dec 2026, read only)

*Seat executor, claim `b14-year-prior-engagement-survey-read`. Nothing in `company/` or `simulation/` moved. No
prediction was filed before this read. It is a lookup of published tables. §4c's one expectation ("the same
self-report caveat") held. Arithmetic: `/var/tmp/ces1719/scripts/table.py`.*

**Sources, fetched and read 12 Dec 2026.** Ofgem, *Consumer engagement survey* 2017 (GfK, n = 4,001, fieldwork 21 Mar–26 Apr
2017) and 2018 (GfK, n = 4,064, fieldwork 26 Mar–6 Jun 2018): reports, technical reports and data tables (XLSX). Ofgem,
*Consumer survey 2019* (Ipsos MORI, n = 4,001, fieldwork Jun–Sep 2019): the same three items.

**The instrument is not the one §4c read.** In 2017 a new question was added, **SwitTa** (technical report 2017, question changes, "New33"):
*"Can I just check, the last time you <switched supplier>, which of these best describes what you did? 1. Switched from a
variable tariff to a fixed term tariff · 2. … variable to another variable · 3. … fixed term to a variable · 4. … fixed term to
another fixed term."* A definitions screen runs first: fixed means "a definite end date, after which you will usually be
rolled onto your supplier's variable or standard rate". The question is asked of everyone who switched or compared in the past 12
months, about one recent event. Supplier switches take priority over tariff switches (`Dummset` routing), so the "switched
supplier" base is external movers. **It records the tariff each switcher left.** This is the quantity
`switching_gradient_by_tariff_and_payment_what_the_record_can_grade.md` §1 said no consumer survey records. That page is
corrected beside the claim.

**The reading.** Table SwitTa(3), base: switched supplier in the past 12 months, weighted counts.

| Wave | Base (unw / wtd) | var→fix | var→var | fix→var | fix→fix | refused + DK | **left a fix: L_pre**, point (all unknown variable … all fixed) | landed on a fix |
|---|---|---|---|---|---|---|---|---|
| 2017 | 670 / 703 | 134 | 82 | 44 | 311 | 133 (19%) | **0.62** (0.51–0.69) | 0.78 |
| 2018 | 685 / 751 | 122 | 96 | 59 | 327 | 147 (20%) | **0.64** (0.51–0.71) | 0.74 |
| 2019 | 4,001 | asked (questionnaire p. 70) | — | — | — | — | **not tabulated** in the published tables | — |

**Is the banner a contract state? Settled: no. Q11 is self-described, as CIM's is, but it tracks the market where CIM's does
not.** Q11 has a definite end date in its wording, so it is a better question than CIM's A13. Its fixed share runs above the
published contract-state share in every year: 0.40 / 0.50 / 0.53 / 0.57 (2016–19, technical-report trend table; 0.56 / 0.59 of
those who answered in 2017 / 2018), against 0.26–0.34 / 0.36–0.38 / 0.41 / 0.41–0.43 from
`tools/published_tariff_mix.fixed_share`. The excess is 12–16 points and roughly stable, and the trend runs in the market's
direction. CIM's self-report share stayed between 0.49 and 0.64 while the market moved 25 points. CMA App. 9.1 ¶47 gives the
mechanism: 84% of fixed customers knew their tariff, against 44% of variable-tariff customers. The same misreport plausibly enters the
recalled pre-switch tariff, so **L_pre is likely overstated**. Neither Q11 nor SwitTa is used as a population share. Each is set beside
the contract-state share and beside its own instrument's share, and both pairings are printed.

**Per fixed account-year, from the identity.** `H_fixed = L_pre·s / F` and `H_svt = (1 − L_pre)·s / (1 − F)`. Here `s` is the past-12-month
supplier-switching share on the same survey (0.176 / 0.185), and `F` is the fixed share over the 12 months the switches came from.

| Wave | F basis | F | H_fixed /yr | H_svt /yr | fixed ÷ SVT, point (L bounds) | **H_fixed ÷ H_all** |
|---|---|---|---|---|---|---|
| 2017 | published | 0.26 / 0.38 | 0.42 / 0.29 | 0.09 / 0.11 | 4.7 (2.9–6.5) / 2.7 (1.7–3.7) | 2.39 / 1.64 |
| 2017 | own Q11 | 0.40 / 0.56 | 0.27 / 0.19 | 0.11 / 0.15 | 2.5 (1.5–3.4) / 1.3 (0.80–1.8) | 1.55 / 1.11 |
| 2018 | published | 0.36 / 0.415 | 0.33 / 0.29 | 0.10 / 0.11 | 3.2 (1.9–4.4) / 2.5 (1.5–3.5) | 1.78 / 1.54 |
| 2018 | own Q11 | 0.56 / 0.59 | 0.21 / 0.20 | 0.15 / 0.16 | 1.4 (0.82–1.9) / 1.25 (0.75–1.7) | 1.14 / 1.09 |

"Left a fix" includes a fix-ender who switched in its end window, or who left shortly after rolling and recalls the fix. For the
renewal belief that is the population wanted: a fixed account-year includes its own end. The 2017 report gives a related
figure: an end-of-fixed-term notice was the prompt for **36%** of supplier switchers.

**What it establishes, at the strength it earns.**
1. **Pre-crisis, a fixed account-year left its supplier at about 1.1–2.4× the all-household rate. The point is 1.5–1.8 on the
   contract-state share and 1.1 on the instrument's own share.** The self-report pairing is the conservative one, because
   both its terms carry the same misreport. That makes it the floor (F11). No reading puts a fixed household below the all-household rate.
2. **The 2024 term is still missing. The gate §4c set on the build is not opened.** §4b wants `m_fixed(y) = H_fixed(y) / H_fixed(2024)`.
   This read gives `H_fixed` for 2017–18 only: about 0.19–0.42 per fixed account-year, 0.20–0.33 at the points. 2019 is asked but not
   published. No instrument records a pre-switch tariff for 2022–25. CIM records the tariff after the switch, and its banner is
   inadmissible (§4c). The switch stays unbuilt, for §4c's reason. A `None` for 2024 would refuse every renewal.
3. **It narrows what the 2024 term could be, but does not bound it from above.** If 2024's fixed-to-all ratio equalled 2017–18's,
   the all-household multiplier would already be the fixed-account one, and §4b's composition cause would vanish. §4b's thesis
   is that 2024's ratio is much higher, because the default share rose to 0.80–0.86 and fixed households are the active minority. That is
   a claim about 2024, and this read cannot test it.

**Two consequences beyond B14, filed and not built here.**
- **The world's pre-crisis tariff gradient sits below the whole of this range.** The world draws a fixed-term hazard of 0.120 /yr
  against a default hazard of 0.205 /yr for 2016–20, a ratio of **0.59** (`docs/staging/done/SEAT_FINDING_THE_WORLDS_PAYMENT_GRADIENT_IS_LOST_ON_THE_SVT_DRIFT_ROUTE_AND_ITS_TARIFF_GRADIENT_IS_AN_ERA_2026-10-17.md`).
  The lowest reading in the table is 0.75 (2018, own Q11 share, every unknown counted as variable). This is not a grade, because the two
  quantities are drawn on different definitions of a just-rolled leaver. It is a test that the 17 Oct finding said could not exist, and now
  does. Finding:
  `docs/staging/SEAT_FINDING_THE_2017_18_ENGAGEMENT_SURVEYS_RECORD_THE_TARIFF_A_SWITCHER_LEFT_AND_THE_WORLDS_PRE_CRISIS_GRADIENT_SITS_BELOW_THEM_2026-12-12.md`.
  **MEASURED 12 Dec 2026, beside the claim:** the definitions of a just-rolled leaver differ, and that difference is small. The world was read the way
  SwitTa asks, on book `390df04279`, one seed. 0.375 of external leavers left a fix (N = 0, both waves). That rises to 0.41–0.44 when a leaver
  within six weeks of a roll is counted as fixed. In 2018 the world's F (0.41) matches the published share, so the implied ratio is 0.86–1.0.
  Against the published-share row that is below its range (1.5–3.5). It sits at the bottom of the own-share row. The gap is in the hazard,
  not in how a leaver is classified. The result is in the finding's MEASURED section. **K8 reading, 12 Dec:** `the_pre_crisis_split_between_the_fix_end_and_default_drift_hazards_2026-12-12.md` measures the misreport (m = 0.30–0.36) from Q11 against the contract share and finds the book's default stock has no long-stayers. No world value moves.
- **2019's SwitTa exists in Ofgem's microdata** ("raw data … on request"). Asking for it is a request to a real organisation (G5), so it is
  recorded as a GAP and not acted on.

## 5. What is not established

- A small supplier's fix-end leave rate in any regime (GAP, §1). It is the number that would settle
  whether the world's 0.44 or the belief's level is the one that is wrong.
- Whether the share of fix-enders who look (the 25% of ¶2.8) differs for a switcher-built book. A
  two-stage belief, P(look) × P(leave | look, gap to cheapest), would follow the record more closely
  than one linear term, but it needs that share. It is recorded as the next knowledge question, not
  designed here.
- Whether DESNZ transfers include SoLR moves (end-of-fix page §7, GAP). This affects regime 3 only.

# The pre-crisis split between the fix-end hazard and the default-drift hazard: what the 2017–18 SwitTa reading supports moving

**Knowledge:** how-households-choose

*K8 page for claim `w2-k8-pre-crisis-fix-end-vs-default-hazard-split`, written 12 Dec 2026. This is knowledge only:
nothing in `simulation/`, `company/` or `saas/` moved, and `SVT_INERTIA_ANNUAL_RECENT` is untouched. It was decided
blind to company results. The only book read was for world-side quantities (term lengths, exposure, leavers), and no
P&L or retention outcome was opened. Pre-registration, filed before the read, with its Result:
`docs/staging/records/SEAT_PREREGISTRATION_THE_PRE_CRISIS_SPLIT_FIX_ENDS_PER_FIXED_ACCOUNT_YEAR_AND_BOOK_AGE_2026-12-12.md`.
Scripts: `/var/tmp/se-k8split/split.py` (the book) and `misreport.py` (the survey arithmetic).*

## 0. The quantities, defined before the evidence

- **H_fixed**: external changes of supplier per *fixed-tariff* account-year. This includes the fix end and any
  departure in the term. The world's per-account-year hazard is `(active share at the fix end) × P(leave | active
  decision) × (fix ends per fixed account-year)`, plus in-term exits.
- **H_svt**: external changes of supplier per *default-tariff* account-year. In the world this is the drift route,
  `departure_risks.svt_inertia_hazard`: `SVT_INERTIA_ANNUAL_RECENT` (0.20, under 3 years on default) or
  `_LONG_STAYER` (0.10), times the market multiplier, the engagement factor and the payment-channel factor.
- **The ratio** `H_fixed ÷ H_svt`. The survey gives it through `L(1−F)/((1−L)F)`. Here `L` is the share of supplier
  switchers who left a fix (SwitTa), and `F` is the fixed share of accounts.
- **m, the misreport rate**: the share of households truly on a default tariff who describe themselves as on a fix.
  In this page it is *measured* from the instrument and is not picked (§2).

## 1. What the rules require

Nothing at this level of detail. The end-of-fixed-term notice rules (SLC 22C/31F) govern what a household is told
at the fix end, not how often it leaves. They are covered in
`what_happens_at_the_end_of_a_fix_and_whether_the_world_does_it_2026-11-25.md` §2 and
`switching_gradient_by_tariff_and_payment_what_the_record_can_grade.md` §5.

## 2. What the published evidence says, with the self-report bias carried as a measured belief

From §4e of `what_a_household_compares_a_fix_renewal_against_…_2026-12-06.md`: SwitTa `L` = 0.62 / 0.64 (bounds
0.51–0.71). Q11 self-described fixed share 0.56 / 0.59 of those who answered. Contract-state fixed share 0.26–0.38 /
0.36–0.415 (`tools/published_tariff_mix`). Past-12-month supplier switching `s` = 0.176 / 0.185.

**The misreport, measured.** CMA App. 9.1 ¶47 says only 44% of variable-tariff customers knew their tariff. The Q11
banner runs 12–16 points above the contract-state share in every year. If that excess is true-default households
calling themselves fixed, then `m = (Q11 − F) / (1 − F)`, which is **0.29–0.41 in 2017 and 0.30–0.36 in 2018**.
That is the instrument's own error rate, read against a published stock.

**The stated belief.** The same misreport enters the *recalled* pre-switch tariff with a carry `c` between 0.5 and 1.
Switchers are more engaged than the average default household, so they are likelier to know their tariff, so `c` is
plausibly below 1. Nothing published measures it (GAP 1). With `c·m` of true-default leavers recalling "fixed",
`L_true = (L − c·m)/(1 − c·m)`.

| 2018, F = 0.415 (published) | L_true, point (L bounds) | ratio, point (bounds) | H_fixed /yr | H_svt /yr |
|---|---|---|---|---|
| c = 0 (as read on 12 Dec) | 0.64 (0.51–0.71) | 2.51 (1.47–3.45) | 0.285 (0.23–0.32) | 0.114 |
| c = 0.5 | 0.58 (0.42–0.66) | 1.92 (1.04–2.72) | 0.257 (0.19–0.29) | 0.134 |
| c = 1 | 0.49 (0.30–0.59) | 1.33 (0.61–2.00) | 0.217 (0.13–0.26) | 0.162 |

The F = 0.36 column and the 2017 rows are in `misreport.py`. They move each cell by less than the c step does. 2017 is
printed and not graded: the world's 2017 book is in its first year (§3).

**How the correction changes the reading.** It does not remove the survey's gradient. At every `c` the survey's point
puts a fixed account-year above a default one. It does move the gradient's *size* from 2.5 to 1.3–1.9, and at `c = 1`
its lower bound reaches 0.61. Correcting `L` also *raises* the market `H_svt` (0.11 → 0.13–0.16), because the leavers
moved out of "fixed" are default leavers.

## 3. What the world does: book `390df04279`, one seed, residential, one leg per household

| window | F | fix ends per fixed hh-yr | H_fixed | H_svt | ratio | default hh-years at ≥ 3 yrs on default |
|---|---|---|---|---|---|---|
| SwitTa 2018 (1 May 2017 – 1 May 2018) | 0.41 | 1.29 | **0.186** | **0.233** | **0.80** | 0% |
| calendar 2018 | 0.37 | 1.03 | 0.121 | 0.269 | 0.45 | 0% |
| calendar 2019 | 0.29 | 1.19 | 0.146 | 0.212 | 0.69 | 6.5% |
| SwitTa 2017 (first year of the book) | 0.66 | 0.47 | 0.032 | 0.186 | 0.17 | 0% |

Every fix that ends is a 12-month fix. Here is the fix end decomposed (electricity events):

| window | fix ends (events) | passive roll to default (`svt_conversion`, leave 0) | active decisions | left | P(leave \| active) | external per fix end |
|---|---|---|---|---|---|---|
| SwitTa 2018 | 80 | 27 + 4 declined | 49 | 18 | 0.37 (mean drawn 0.345) | 0.225 |
| calendar 2018 | 70 | 32 + 14 declined | 24 | 11 | 0.46 (mean drawn 0.316) | 0.157 |

Retention offers were made at 7 of 145 fix ends in 2016–18, so the company's offers do not carry this. Unexplained, and
recorded: `account_state_log` shows 138 distinct household fix ends in the 2018 window, against 80 electricity
fix-end events plus gas-only households. `H_fixed` above divides leavers by exposure and does not use the end count,
but the "ends per fixed hh-yr" column may overstate the true figure (GAP 3).

> **Corrected beside the claim (12 Dec, same day, GAP 3 read; `docs/staging/SEAT_FINDING_THE_FIX_END_COUNT_AND_THE_RECENT_DRIFT_ABOVE_0_20_ARE_BOTH_MEASUREMENT_2026-12-12.md`).** The table above is wrong in its
> third column and in its denominators. `svt_conversion` is NOT the roll to default at a fix end: it is a household
> already ON default taking a new fix (all 29 in the SwitTa window sit at the end of an SVT row, none at a fix end).
> The real roll at a fix end writes no `customer_event` at all. On the decision leg (gas-only households included), the
> 138 are 54 active decisions + 72 silent rolls to default + 12 ends the household never reached (it had moved out or
> left first). Nothing is double-counted. Read again: SwitTa 2018 has 126 reached ends, a passive share of 0.57,
> P(leave | active) 20/54 = 0.37 and **external per reached end 0.159 (not 0.225)**. Calendar 2018 has 71 reached ends,
> passive 0.62, P(leave | active) 11/27 = 0.41 and external 0.155. Counting only reached ends, the fix ends per fixed
> hh-yr in the SwitTa window are 126/107.4 = 1.17 (not 1.29), which still supports structural fact 1. `H_fixed` is unchanged.

**Two structural facts, both measured.**
1. **Book age does not explain 2018.** Fixes end about once a year per fixed household-year from the second year on.
   The young-book confound is confined to the 2017 wave, as the SwitTa finding already said.
2. **The book's default stock has no long-stayers.** Every default household in 2017–18 is under three years on
   default, so the world draws the recent rate (realised 0.21–0.27, above the constant's 0.20 because of the
   multipliers). *[Corrected 12 Dec (GAP 4): not because of the multipliers. Their product is 0.91–0.93, so the drawn
   annual probability is 0.182–0.189. Leavers per hh-year is an intensity, ×1.11 an annual probability, so the expected
   count is 0.198–0.205. The rest is chance: 36 leavers against 32.0 expected in the SwitTa window, and 42 against 32.1
   in calendar 2018 (p ≈ 0.05, one seed).]* The market's default stock is 56% long-stayers (2018 survey split). Re-weighted to the market's tenure
   mix at the world's own long:recent ratio (0.10:0.20), the book's `H_svt` would be ×0.72. The 2018 ratio would then
   be 1.11 in the SwitTa window and 0.62 in calendar 2018. **Between a fifth and a third of the apparent gradient gap (on a log scale,
   against the uncorrected 2.51) comes from comparing one switcher-built book with the whole market. It is not a hazard defect.**

## 4. Which world values the evidence supports moving, by how much, and with what range

**`SVT_INERTIA_ANNUAL_RECENT` (0.20): no move is supported.** The market `H_svt` is a mix of 56% long-stayers at
0.05–0.10, and decomposing it admits a recent rate of 0.08–0.14 at the uncorrected `H_svt` of 0.09, 0.12–0.19 at 0.11,
and **0.24–0.30 at the misreport-corrected 0.16**. The constant sits inside the span. The bias in the reading runs
towards a *higher* recent rate, not a lower one. The world's realised recent drift (0.21–0.27) is above the constant
because the engagement and payment-channel factors multiply into it. That is not established as wrong, but it is above
the top of the published recent band (0.15–0.20, M), and §5 names it as a lead. *[Corrected 12 Dec, GAP 4 read: the
world's drawn recent drift is an annual probability of 0.182–0.189 in 2017–18, which is **inside** the band. The market
re-reference is ×0.89–0.93, engagement × channel over the actual default stock is ×1.02–1.04 and action propensity is
×0.98–0.99. The "0.21–0.27" is an intensity (expected 0.198–0.205) plus one seed's noise. Nothing is above the band
by construction.]*

**The fix-end route (per fixed account-year): the evidence points up, and its size is not established.**

| survey reading, 2018 | H_fixed it asks for | world, SwitTa 2018 window (0.186) | world, calendar 2018 (0.121) |
|---|---|---|---|
| c = 0 | 0.285 (0.23–0.32) | ×1.5 (1.2–1.7) | ×2.4 (1.9–2.6) |
| c = 0.5 | 0.257 (0.19–0.29) | ×1.4 (1.0–1.6) | ×2.1 (1.6–2.4) |
| c = 1 | 0.217 (0.13–0.26) | ×1.2 (inside bounds) | ×1.8 (1.1–2.1) |

At the full carry the world's SwitTa-window `H_fixed` is inside the survey's bounds. Below it, and in calendar 2018,
the world is low by ×1.2–2.4. **The supported statement: the world's pre-crisis fixed-route hazard is at or below the
bottom of what the survey admits. A move would be upward, by ×1.0–2.4, point about ×1.5.** That is not established
enough to act on, for three reasons.
1. **The carry `c` decides whether there is a gap at all** (GAP 1). At c = 1 the 2018 ratio band (0.61–2.00) contains
   the world's 0.80.
2. **N is small and there is one seed.** 49 active decisions and 18 leavers in the 2018 window. Calendar 2018 and the
   SwitTa window differ by ×1.5 on the same book.
3. **The survey constrains a product, not a factor.** The world's fix end is (passive share, 0.39–0.66 *[0.57–0.62 on reached ends, GAP 3 read, 12 Dec]*, leave 0) ×
   (P(leave | active), 0.32–0.46). Raising `H_fixed` could go through either factor, and they mean different households.
   The published per-decision figures do not pick between them. The 2019 trial's 81% default and 6% external are for an
   incumbent book with 17-year tenure, and the 2017 consultation's 25% "looked into switching" is intent. A
   switcher-built book's passive share is a practitioner question (GAP 2).

**F11.** Raising fix-end leaving puts more departures where the company has a renewal lever. That enlarges the
retention value the company could show, so it is the direction that flatters the thesis, and the evidence for it has
to be stronger than it is here. **Decision: no world value moves on this page.** The SwitTa finding stays LATENT. What
was "the gap is in the hazard" is narrowed to: *a fifth to a third of it is book composition (measured), and whether the rest
exists depends on a recall carry nobody has published.*

## 5. What is not established (GAP)

1. **The recall carry `c`.** It is the share of the current-tariff misreport (m = 0.30–0.36) that enters the recalled
   pre-switch tariff. No instrument measured it. Ofgem's microdata could, by crossing SwitTa with Q11 within
   respondent, but a request to Ofgem is a real-world action (G5), so it is recorded and not acted on.
2. **The passive share at a fix end for a switcher-built book.** The world has 0.39–0.66 *[0.57–0.62, GAP 3 read]* rolling to default with no
   decision. Ofgem's 2018 RFI collected fix-end outcomes by supplier and did not publish them. This is a third-side
   (practitioner) question.
3. *[ANSWERED 12 Dec: no double count. The extra ends are silent passive rolls and ends never reached. See the note in §3.]* **The fix-end count in `account_state_log` against the fix-end events.** 138 against about 80 plus gas-only in
   the 2018 window. This is a discovery question about the world's own record, small, and it does not affect `H_fixed`.
4. **Why the realised recent drift sits above 0.20.** The factors multiplying the constant (engagement and payment
   channel) lift it ×1.05–1.35 in 2017–18. Whether their product should average 1 over a default stock is not checked here. *[ANSWERED 12 Dec: it does not sit above 0.20.
   Over the actual default stock the product is ×0.91–0.93, and the drawn rate is 0.182–0.189. The "lift" was an intensity
   read as a probability (×1.11) plus noise. Engagement and channel are each normalised elsewhere (a measured SVT hazard
   share, and the drawn population), and over this stock they average 1.02–1.04. That is near enough to 1 that it is not a defect. See §3 and §4.]*
5. **A second seed.** Every world figure here is one seed.

**What would change a world value.** A published or practitioner reading of (1) or (2) that puts the carry below
about 0.5 *and* identifies which fix-end factor is low. Then a one-variable world run, pre-registered, on two seeds.

# Switching by tariff and by payment method: what the published record can grade, and the two drift-route changes it supports

**Knowledge:** how-households-choose

**Researched 2026-10-17, delivery seat, Lane 0, claim `w2-switching-gradient-knowledge-before-the-drift-fix`.**
Opened by `docs/staging/SEAT_FINDING_THE_WORLDS_PAYMENT_GRADIENT_IS_LOST_ON_THE_SVT_DRIFT_ROUTE_AND_ITS_TARIFF_GRADIENT_IS_AN_ERA_2026-10-17.md`.
This is the K8 page for its W-A and W-B, and the research pass for its W-C. **No world value is
changed by this page.** W-A is built after the 19 Oct publish, against the prediction already filed
in the finding.

Sources fetched and read this pass (the text quoted below was read from the documents themselves,
not from a search summary):

- CMA, *Energy market investigation, final report*, **Appendix 9.1: CMA domestic customer survey
  results** (24 June 2016), and the provisional-findings rendering of the same GfK survey,
  **Appendix 8.1: Customer survey** (July 2015). Same sample, same numbers where both state them.
  n = 6,999 weighted. Tariff and payment type are **from supplier records**, not self-report.
- Ofgem, *Consumer engagement in the energy market 2018* (report, October 2018), n ≈ 4,000.
- Ofgem, *Consumer impacts of market conditions survey wave 6 data tables* (XLSX, fetched again and
  parsed): sheet `Index` for the question wording; sheet `Tables`, Tables 28, 56, 57 and 65.
- Added for §2a, read 2026-10-17: CMA, *Energy market investigation, final report* (24 June 2016),
  ¶9.58, ¶9.212–9.230; Ofgem, *Prepayment review* (June 2015); Ofgem, *Vulnerable consumers in the
  energy market* 2017, 2018 and 2019; Ofgem/TNS, *Consumer engagement in the energy market* 2016
  (§3.4.5); Ipsos MORI, *Consumer engagement in the energy market 2019, technical report* (Table 4.1,
  CHNGG/CHNGE); CIM w6 Tables 16, 17 and 21 and the `W2W` sheet.

---

## 1. The question W-C asked, and the answer: the published split does not exist, and the surveys that look like one cannot be one

**CORRECTED 12 Dec 2026, beside the claim.** "No consumer survey can supply one" is wrong for 2017–18. Ofgem's engagement surveys
added **SwitTa** in 2017. It asks past-year switchers which tariff they switched **from**. Among supplier switchers, 62% (2017)
and 64% (2018) left a fix, which gives a fixed:SVT departure ratio of 1.25–4.7 at the point estimates. The lowest reading is 0.75, with every
unknown counted as variable. The answers are self-reported, and the pre-switch fixed share is likely overstated (¶47 below). The CMA and
CIM instruments are still as described here. Full reading:
`what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md` §4e.

**Wanted:** the annual rate at which households leave their supplier, by the tariff they were on
**before** leaving (fixed term vs default/SVT), for 2016–2020. That is the quantity the world's
"fixed 0.120 /yr vs default 0.205 /yr, ratio 0.59" is.

**What is published, pre-crisis:**

| source | year | what it cuts | result |
|---|---|---|---|
| CMA App. 9.1 ¶48, Table 25 | 2015 | tariff from supplier records × switched supplier in the last year | 68% of respondents on SVT, 27% fixed; **37% of last-year supplier switchers on SVT**; 13% switched in the last year |
| CMA App. 9.1 Table 4 | 2015 | tariff × *ever* switched | fixed: 23% never switched supplier or tariff; SVT: 52% |
| Ofgem 2018 survey §3.5 | 2018 | "not switched supplier or tariff in 4 years" by payment method | SC 68%, PPM 57%, DD 42% |
| Ofgem 2018 survey §3.1–3.3 | 2018 | supplier and tariff switching, last 12 months, all households | supplier 18%, tariff 15%, either 26% |

The 2018 report does **not** cut switching by tariff type anywhere in its text. The CMA figures give
an implied fixed:SVT ratio of 12-month supplier switching, computed here:

```
P(switched | SVT now)   = 0.37 x 0.13 / 0.684 = 0.0703
P(switched | fixed now) = L x 0.13 / 0.271,  L = fixed share of last-year switchers
L lies in 0.28-0.63 (all "mixed/other/unknown" respondents switchers .. none of them)
ratio fixed:SVT  = 1.9 (L = 0.28)   3.7 (L = 0.54, proportional)   4.3 (L = 0.63)
```

and CIM w6 C4 gives 2.8 (fixed 7.0%, variable 2.5%). So **both** survey families, a decade apart,
show fixed-tariff households switching more. Neither says anything about the world's 0.59, and the
reason is exact rather than a caveat:

### 1a. The survey ratio is an identity in where switchers LAND, and the pre-switch gradient does not enter it

Both instruments record the tariff **after** the switch:

- **CIM w6, verified this pass.** Tariff type is question **A13**, *"A fixed term tariff is one
  where your unit rates and standing charge stay the same for the length of the contract you agree
  with your energy supplier. … Are you on a fixed term tariff for gas and electricity / gas /
  electricity?"*: present tense, asked in section A, before C4. The finding's §"tariff gradient"
  item 4 labelled this **unverified**. It is now verified. `gb_domestic_switcher_split_cim_2022_2025.md`
  §3 had already stated it for Table 109.
- **CMA 2015.** Tariff is from the supplier records the sample was drawn from (Annex C ¶13(b)(i)),
  and respondents *"who changed provider between when we received customer records from suppliers
  and when fieldwork was conducted"* were excluded. The record is the **current** supplier's, so a
  last-year switcher's tariff is the one it switched **onto**.

Write `L` for the share of recent switchers on a fix at interview and `F` for the fixed share of the
stock at interview. Then, from the survey's own margins:

```
ratio = [L·s / F] / [(1−L)·s / (1−F)]   =   L(1−F) / ((1−L)F)
```

The switching level `s` cancels, and **nothing about which tariff the switchers left appears**.
Both read on the fixed+SVT base (CMA's mixed/other respondents dropped). Checked against both
instruments: CMA (L = 0.593, F = 0.284) gives 3.68, the same as the direct calculation; CIM
(L = 0.822, F = 0.619) gives 2.84, against the published 2.8. Any
pre-switch gradient from 0 to infinity is consistent with the published margins, because the
pre-switch split of `s` is the one quantity the survey does not record.

**CIM's own internal-switch row shows how much landing contributes.** *"Switched tariff with the same
supplier"* reads **24.7% fixed vs 4.6% variable, 5.4×**. An internal switch is almost by definition a
move onto a fix, so that row is close to pure landing. The external row's 2.8 sits between that
5.4 and 1.

**A second distortion runs the other way and is not sized.** CMA ¶47: against supplier records,
84% of fixed-tariff customers identified their tariff correctly, and only **44%** of variable-tariff
customers did. CIM's self-reported base is 62% fixed against the market's 30–36%
(`gb_domestic_switcher_split_cim_2022_2025.md` §4b). SVT households that report "fixed" put
low-switching households into the fixed column. That pulls the CIM ratio **towards 1**. The CMA
figures use supplier records and do not carry this distortion.

### 1b. What this does to the finding, corrected there beside the claim

The finding's table sets the world's **drawn, pre-switch** ratio (0.59 in 2016–20, 2.61 in
2024–25) against the published 2.8 and reads the 2024–25 agreement as the world matching the survey
in the survey's years. **That comparison is not admissible in either era.** What the world would
show on the survey's instrument depends mainly on `L`. Printed on the finding's own exposure and rates
(one horizon, ignoring roll-off inside the window; arithmetic only, **not a measurement and not a
grade**):

| world era | fixed stock share | world pre-switch ratio | instrument ratio at L = 0.5 / 0.6 / 0.7 / 0.8 |
|---|---|---|---|
| 2016–20 | 0.41 | 0.59 | 1.3 / 1.8 / 2.5 / 4.1 |
| 2024–25 (6-month) | 0.21 | 2.61 | 3.8 / 5.5 / 8.3 / 13.8 |

At the CMA's own landing shares (L = 0.43–0.63 on the fixed+SVT base, 0.59 proportional), the
world's pre-crisis 0.59 gives 1.0–1.95, and about 1.7 at the proportional point. That sits at and
just below the bottom of the CMA's 1.9–4.3. Part of the gap is the stock-share difference between
the world (0.41 fixed) and the CMA's 2015 sample (0.28), because the identity scales with (1−F)/F. At CIM's L = 0.82, the world's 2024–25 rates
give well above the published 2.8. This printed table **inverts the finding's reading**: on the
instrument, the pre-crisis world is roughly where the CMA is, and the late world is the one that
would read high. The table is only suggestive. `L` for the world's own leavers is not modelled,
because the world does not follow a departed household onto its next tariff, and the 6-month CIM
window is approximated by halving annual rates.

**MEASURED 2026-10-17, same day, beside the claim: the arithmetic above was wrong.** The instrument,
emulated on the same book (closed cohort, 12 months, March 2016 – February 2021 pooled), reads
**1.98 / 3.27 / 3.70** at L = 0.43 / 0.593 / 0.63: inside the CMA's 1.9–4.3, just under the CMA at
each matched L. The 0.41 above is the exposure share; the fixed share at interview is 0.31, because
fixed terms roll to default inside the year. A power control then shows the instrument barely sees
the pre-switch gradient (g from 0.3 to 2.8 moves it 3.06 → 3.40), so the pass grades the stock share
F, not the split. See
`docs/staging/SEAT_FINDING_READ_THROUGH_THE_SURVEY_INSTRUMENT_THE_PRE_CRISIS_WORLD_SITS_INSIDE_THE_CMA_BAND_AND_THE_INSTRUMENT_CANNOT_SEE_THE_GRADIENT_2026-10-17.md`.

### 1c. The GAP, restated with its reason

**A pre-switch fixed vs default departure split is not published for any GB year this pass could
reach**, and the consumer-survey family **cannot** supply one, because it records tariff at
interview. The only instrument that could is supplier-returned: losses by the tariff the account was
on when lost. The CMA had those records and published no such cut in Appendix 9.1. Ofgem's RMI
publishes default-tariff stock and tenure, not losses by tariff. `SVT_INERTIA_ANNUAL_RECENT` stays as
it is. Nothing on file is a reason to move it in either direction, and that now includes the 2.8.

**What would close it:** a supplier-returned loss series cut by tariff at loss; or CIM microdata
with a "tariff before you switched" item. CIM w6 has no such item. C5b (reasons for switching) has
no "my fixed term ended" code, which was the other possible route and was checked.

**What the measurement can do instead, filed for a prereg and not run here:** emulate the instrument
in the world. Take `L` from the CMA (0.28–0.63, supplier records, 12 months) as an exogenous input.
Compute the world's post-switch ratio over 2015-like years. Grade it against 1.9–4.3. That is a test
the world can fail, and the drawn-ratio comparison was never one.
**Run 2026-10-17:** it passes, and the power control shows the pass grades F, not the gradient.
No emulation of this instrument can grade the pre-switch split either; the GAP's only closure is a
supplier-returned loss series cut by tariff at loss.

---

## 2. W-A: a payment-channel term on the SVT drift hazard

### What the rules require

Nothing prescribes a switching rate by payment method. The rules that bear on it set direction
only, and they apply on **every** exit route, the default tariff included:

- **Domestic objections** (Ofgem, *Decision on review of domestic objections*, 2016): a supplier may
  object to the transfer of a domestic customer in debt to it.
- **Debt Assignment Protocol** (since 2012): an indebted prepayment customer switches through the DAP,
  and above its debt threshold the switch is blocked.

Both are read in `svt_drift_by_payment_behaviour.md`. Neither is specific to a fixed-term end, so a
world in which the channel gradient exists at the term end and vanishes on the default tariff
contradicts the mechanism the rules describe.

### What published evidence says

- **CIM w6 C4 by payment method** (Table 56, all tariffs; the 2025 base is mostly variable for PPM):
  DD 5.6%, SC 5.7%, PPM 3.1% switched supplier in 6 months. PPM:DD **0.55**. This is
  `household_segments.CIM_SWITCH_RATE_BY_CHANNEL`.
- **Pre-crisis, on the default stock itself** (Ofgem 2018 §3.5): households that had not switched
  supplier or tariff in four years, the CMA-database proxy for 3+ years on default, are **SC 68%,
  PPM 57%, DD 42%**. CMA 2015 ¶50: the SVT share is lower among DD payers than among other payment
  types. So the payment gradient is present **on the default tariff** pre-crisis, in the direction
  W-A gives it. This is a stock measure, not a rate, and it is not used as a number.
- **CIM w6 C4B** (Table 57, households that had not switched in the past 6 months): "switched
  supplier in the last 2 years" is DD 22.1%, SC 22.2%, PPM 8.9%. That is a longer window with the
  same direction and a steeper gradient (0.40).

### What is unknown (GAP)

- **No published payment split of the SVT drift band** (`svt_drift_by_payment_behaviour.md`). The
  band itself is a structural inference (`svt_rates_active_passive_2016_2025.md` §4, confidence M).
- **The payment-method field has the same contamination as tariff type, in a known direction.**
  CIM records payment method at interview. A household that left a PPM and set up a direct debit
  with its new supplier is counted in DD. That makes the published 0.55 **more extreme** than the
  pre-switch gradient. Its size is not published. Credit→PPM migration is not a switching event and
  is not part of this (`gb_payment_method_migration_rates.md` row 3: PPM→credit has no published
  rate). **Researched 2026-10-17 (claim
  `w2-payment-gradient-instrument-sees-only-non-migrating-switchers`); see §2a.**

### 2a. How often a household changes payment method AT a supplier switch: GAP, bounded, and what it does to 0.55

**The identity.** Write `m` for the share of PPM-origin switchers who land on credit, and `q` for the
share of SC-origin switchers who land on DD. With stocks `P, D, S` at interview and pre-switch rates
`r_P, r_D, r_S` (flows over 6 months are small against stocks):

```
observed PPM rate = r_P (1 − m)
observed DD rate  = r_D + (m·r_P·P + q·r_S·S) / D
observed PPM:DD   = g (1 − m) / (1 + k),   g = r_P / r_D,  k = (m·r_P·P + q·r_S·S) / (r_D·D)
```

So CIM's 0.55 **equals** the pre-switch gradient `g` only when `m = q = 0`. Otherwise `g` is less
extreme than 0.55. A DD-origin switcher landing on PPM pushes the other way and is not sized either
(see the mechanism below for why it is believed small).

**Printed at CIM w6's own margins** (arithmetic on published figures, not a measurement): A10 stock
DD 0.736, SC 0.126, PPM 0.125 (Table 16); C4 6-month supplier switching DD 5.6%, SC 5.7%, PPM 3.1%
(Table 56). Solved for the pre-switch `g`:

| m \ q | 0 | 0.1 | 0.3 | 0.5 |
|---|---|---|---|---|
| 0 | 0.55 | 0.56 | 0.60 | 0.67 |
| 0.05 | 0.59 | 0.60 | 0.63 | 0.71 |
| 0.1 | 0.62 | 0.63 | 0.67 | 0.75 |
| 0.2 | 0.71 | 0.72 | 0.77 | 0.86 |
| 0.3 | 0.82 | 0.84 | 0.89 | 1.01 |
| 0.5 | 1.22 | 1.25 | 1.33 | 1.51 |

The SC→DD landing `q` moves `g` little, because SC is a small stock and DD a large one. **The PPM→credit
landing `m` decides it.** Unlike the tariff case (§1a), this instrument does see the pre-switch
gradient. It sees it scaled by `(1 − m)`.

**What the published record says about `m`, read this pass:**

- **Mechanism, pre-smart: a dumb-PPM switcher keeps PPM.** CMA final report ¶9.213: *"Customers on
  dumb prepayment meters can only access prepayment tariffs with their current meter, and would need to
  change to a credit meter to access direct debit or standard credit tariffs."* Changing meter takes a
  credit check or deposit and an engineer visit, ¶9.216–9.218. Indebted PPM switches through the DAP
  land on a prepayment tariff by construction: Ofgem, *Vulnerable consumers 2017*, "switched to
  prepayment tariffs with a different supplier". By the same logic a gaining supplier fitting a PPM
  to a DD switcher also needs an exchange. That is the stated reason the reverse landing is believed
  small. It is a belief, not a figure.
- **The whole PPM→credit flow is small, and it bounds `m` from above.** Ofgem's supplier-returned
  Social Obligations data: about 3% of electricity and 3% of gas PPM customers changed to a credit meter
  in 2013 (Ofgem *Prepayment review*, June 2015) and in 2014 (130,000 elec + 103,000 gas, CMA ¶9.215).
  Accounts, both fuels: 297,132 in 2016, 240,128 in 2017, 212,880 in 2018 (Ofgem *Vulnerable consumers
  2019*. The 2018 report gave 213,582 for 2017, revised the next year). By supplier in 2016, 1% to
  10% of each large supplier's PPM book (*Vulnerable consumers 2017* fn 67). These figures are **not
  cut by whether the household was switching supplier**. Most are conversions at the incumbent: the
  footnote's denominator is "all PPMs at the supplier". If **every** conversion happened at a switch
  and the count includes conversions by the gaining supplier, then with PPM supplier switching near
  the market's 13–15% a year (Ofgem engagement survey 2014–16), `m ≤ 0.03–0.04 / 0.13–0.15 ≈ 0.2–0.3`.
  That is a ceiling, not an estimate, and it assumes the SOR count includes gains. That is not stated.
- **Movers who also change payment method are a few percent of households.** Ofgem engagement survey
  2016 §3.4.5: 4% changed payment method in 12 months, and "just under half of these" also switched
  supplier or changed tariff, against 28% who switched or changed tariff. That gives about 2% of
  households, **≤ about 7% of movers**, all directions and all methods, and not necessarily at the
  move itself. Caveat: that survey's definitions say "changed their payment method **with their current
  supplier**". The 2019 technical report's CHNGG/CHNGE wording is unqualified ("Changed payment method",
  4% in 2014–16, 6% in 2017–19, mode change in 2017). So whether a change made at a switch was counted
  in 2016 is not certain. This bound is supporting evidence, not load-bearing.
- **CIM w6 cannot answer it.** A10 (payment) is asked at interview, and nothing asks for the method
  before the switch. A15's "my supplier made me" (4.6%) and "this was the default" (6.4%) are not tied
  to a switch. The `W2W` sheet is wave-on-wave cross-sections, not a panel. Checked in the workbook.
- **Era.** All the figures above are pre-crisis and mostly pre-smart. CIM's 0.55 is 2025, when a smart
  PPM can be moved to credit mode remotely (CMA ¶9.217 anticipated it). So `m` in the window that
  produced 0.55 is plausibly **higher** than the pre-crisis mechanism suggests. No figure was found.

**GAP, stated:** the share of PPM-origin supplier switchers who land on credit is **not published for
any GB year**. Pre-crisis, the mechanism and the size of the whole flow place it low, with a soft
ceiling of about 0.2–0.3. For 2025 it is unbounded by anything read. **What would close it:** a
supplier-returned gains series cut by meter mode at gain against mode on the losing supplier's last
read (the industry flows carry both). Or a survey item "how did you pay before you switched". None was
found.

**What this does to W-A's grade.** The finding's filed prediction grades the world's **drawn,
pre-switch** PPM:DD against 0.50–0.70. On the identity, that band is the published 0.55 read as `g`
only if `m ≲ 0.12` (with `q` up to about 0.3). Over the pre-crisis ceiling (`m` up to 0.3), the
record admits `g` from 0.55 to about 0.82–0.89. So:

- **The grade is admissible as a test of the prediction.** It was filed before any run, and it stands
  unchanged.
- **It is not a test against the published record above 0.70.** A drawn result in 0.70–0.85 misses the
  prediction but is consistent with CIM w6 at an `m` of 0.2–0.3. It must be reported that way, and
  not as the world disagreeing with the survey.
- **Below 0.55 the record does reject it**, unless DD→PPM landing is material, which the mechanism
  above argues against. The prediction's floor of 0.50 is therefore slightly generous. Design choice 3
  ("aim below the full 0.55, not at it") is the correct direction, and this section supplies the size:
  the aim is a stated belief that `m` is small, at about 0.1 or below.
- Unlike the tariff pass, **no instrument emulation can settle this inside the world**. The world does
  not follow a departed household to its next payment method, so `m` would have to enter as an
  exogenous input, and `m` is the GAP.

### Which choices the design makes, and why

1. **Use the existing factor, `engagement_multiplier_for_channel`, unchanged.** No new number. The
   gate and the drift route then carry one statement of the gradient rather than two that could
   diverge.
2. **Normalise over the population's drawn channel mix, as the gate does, not over the SVT stock.**
   The SVT stock holds a little more PPM than the population, so the book's total drift falls
   slightly. The finding's prediction (total drawn switches move by less than 3%) grades exactly
   that. Normalising over the SVT stock instead would hold the band level exactly. It would also need
   a second normaliser computed from a population the world builds as it runs, which is the shape
   `_channel_population_shares` was written to avoid.
3. **Aim below the full 0.55, not at it (F11).** Because of the contamination above, the true
   pre-switch gradient is at or above 0.55 (less extreme). The finding's band of 0.50–0.70 is kept.
   A result below 0.50 would be over-correction, and it would count against the build, not for it.
4. **Named double-count risk, to be measured in W-A's run rather than argued.** On the fixed-term
   route, the archetype mix already carries part of the published marginal (drawn PPM:DD 0.52 =
   factor 0.59 × mix). On the drift route the archetype contributes ~0.98 net, because low-E PPM
   households stay longer on SVT. So the factor should land near 0.58 there and not compound.
   If the whole-book ratio comes in below 0.50, this is the first suspect.

---

## 3. W-B: an active household at an SVT anniversary converts to our fix, and never shops

### Correction to the direction, beside it

The work item says W-B would use *"phi from gb_domestic_switcher_split_cim_2022_2025.md"*. **φ is not
a value there.** `EXTERNAL_SHARE_OF_ACTIVE_RENEWALS` is `None` with a named reason. It is also the
wrong quantity: φ is the external share at a **fixed-term end**, and W-B is about the **default
tariff**. The quantity W-B needs is the external share of default-tariff movers, `H_svt / (H_svt +
J_svt)`, in the notation of that note's §3.

### What the code does now, and why it is not simply a leak

`customer_events.departure_rolled_at_renewal` returns False after an SVT segment **on purpose**
(91214c720). SVT exits are carried whole by the drift hazard (`inertia_hazard_for_term`), whose
all-cause band is what SVT departures are graded against. A second roll at the anniversary ran SVT
exits about 29% above the band. So the **level** of default-tariff exits is held. What W-B questions
is **who** leaves. An active household is offered a conversion at each anniversary and takes it, so
it leaves the drift-hazard population. The households left drifting are disproportionately the
low-engagement ones. That is the second leak the finding names (PPM mean years on SVT 2.06 against DD
1.85).

### What published evidence says

- **J_svt is bounded, H_svt sits inside the band, and their ratio is not published.** J_svt floor
  0.0449 and ceiling 0.2659 (`tools.published_route_split.svt_internal_conversion_floor` /
  `_ceiling`). The world runs J at 0.1859.
- **The external share of all switching moved by era, for all households and all routes:**
  - Ofgem 2018: supplier 18% against tariff 15% over 12 months. External is the larger, about 0.55
    of the union ignoring overlap.
  - CIM W1 (March 2022): 9.3% against 13.2%.
  - CIM W6 (2025): 5.3% against 17.0%. φ_survey 0.24.

  So pre-crisis, households that moved were more likely to leave than to re-fix with their supplier.
  In 2025 it is the reverse. A world where an engaged household on the default tariff **always**
  converts internally is closer to 2025 than to 2016–19. Not established: how much of each
  survey's internal row is default-tariff households (§4 of the switcher-split note says most of it,
  in every wave).

### What is unknown (GAP)

The route-conditioned split: of default-tariff households that act, the share that leave. No source
located. The era series above is route-mixed, and its rows carry the same tariff-at-interview
contamination as §1, so its tariff banner cannot be used either.

### The design choice it supports, and what waits

**No build proposal yet, and not because of caution.** The change would make the conversion at the
anniversary a competing exit: active households either convert or leave, with the leave share set by
era. That needs a number for that share, and §3's GAP is that number. Inventing one is what K8
forbids. What can go ahead without it is a **diagnostic**: per year, the drawn share of SVT movers who
convert against those who leave, printed beside the published era series as two route-mixed
shapes. That is the next measurement, and it is filed as a hand-off, not built here.

---

## 4. Summary for the next session

| item | status after this pass |
|---|---|
| Pre-crisis fixed vs SVT departure split (W-C) | ~~GAP, now proved unclosable from consumer surveys~~ **Corrected 12 Dec 2026:** the CMA and CIM instruments record the tariff after the switch, as stated. Ofgem's 2017–18 SwitTa records the tariff before it: self-reported, ratio 1.25–4.7 at the points, floor 0.75. See the renewal-belief page §4e. |
| CIM w6 C4 tariff at interview | **Verified**: A13, present tense. The finding's item 4 is no longer unverified. |
| Finding's "the era is most of it" | **Corrected beside the claim**: the world's drawn ratio and the survey's are different quantities in both eras. |
| W-A (channel on the drift hazard) | Knowledge page done (§2). Build after 19 Oct against the finding's filed prediction. Aim 0.50–0.70, not 0.55. |
| PPM→credit landing at a switch (`m`, §2a) | **GAP, bounded pre-crisis**: dumb-PPM switchers keep PPM (CMA ¶9.213), and the whole PPM→credit flow is about 3–4%/yr of PPM accounts, so `m` ≲ 0.2–0.3 pre-crisis and unbounded for 2025. 0.55 grades W-A's 0.50–0.70 only if `m` ≲ 0.12. A drawn 0.70–0.85 misses the prediction but not the record. |
| W-B (convert vs shop) | Knowledge page done (§3). Needs the default-route external share, which is a GAP. φ was the wrong quantity. Diagnostic first. |
| Annual default-tariff departure rate, and the world's drift and anniversary rule (§6, 2026-10-21) | **Sourced from three RCT control arms**: external 12–23%/yr recent on the default, 7–15%/yr at 3+ years (2019–20 market). World drift 0.20/0.10 is **inside**; the anniversary's missing roll is **inside**; the post-roll spike stays the one named gap (outside, about 3× low). Fix-end annual rate is a GAP. |
| Leaving at fix end vs from the default (§5, 2026-10-21) | **Direction sourced** (EFTC 2019 against CMOL 2017: exposure is at the fix's end). **The annual ratio is a GAP**, and so is decline-then-default vs rolled. The company's switch learns the size from its own book. |

---

## 5. Leaving at the end of a fix against leaving from the default tariff (added 2026-10-21)

**Wanted.** The company's renewal churn belief is asked once per renewal. At that point the
company knows the tariff of the term that is ending: a fix, a default-tariff stint, or a default
stint that began when the household refused our fix. The belief ignores this. This section asks
what the published GB record says about how leaving differs between those three. It is the K8
page for the default-off switch `DecisionPolicy.renewal_belief_by_ending_term`
(`company/crm/churn_desk.py`, `CompetitivePressureLedger.ending_term_multiplier`).

### What the rules require

The rules set the prompt, not a rate. A fixed-term household gets an end-of-term notice inside a
fixed window before the fix ends, carrying its options. The company models this as SLC 22's 42–49
day window in `company/crm/renewal_notice_register.py`. A default-tariff household gets no
term-end prompt at all, because it has no term. So the two populations are prompted differently
by construction. Nothing in the rules sizes the difference in who leaves.

### What published evidence says

| source | what it measures | result | kind |
|---|---|---|---|
| Ofgem, *End of Fixed Term Communications Trial* (27 Sep 2019), Fig. 4.1, ¶4.1 (control arm; already on file at `svt_rates_active_passive_2016_2025.md` §4a) | ~20,000 one-year fixes at one supplier ending 28 Feb 2019, households that had not acted a few days before; switch **requests** in the 6 weeks after | 19% any change: ~14 pts re-fix with the same supplier, **6 pts to another supplier**; the rest stayed on the default | supplier records, RCT; a 6-week flow; one supplier, one month |
| Ofgem, *Cheaper Market Offers Letter* trial (Nov 2017), Fig. 11–12, control arm (on file, §4a) | households on the default for at least a year, 30 days | **~1%** any change: ~0.7 pts external, ~0.3 pts internal | supplier records, RCT; a 30-day flow; two suppliers |
| CMA, *Energy market investigation, final report* (24 Jun 2016), ¶8.242 and fn 128 (research pass 2026-10-21) | the share of the Six Large Energy Firms' default book on it for a year or less | at least 22% (gas) and 18% (electricity), "which partly reflects the effect of such reversion" from fixes | supplier records; a **stock**, and an upper bound (three suppliers measured tenure with the supplier, not on the default) |
| CMA App. 9.1, Ofgem 2018, CIM w6 (§1 above) | switching by tariff **at interview** | fixed households switch 1.9–4.3× more | survey; the tariff after the switch, so an identity in where switchers land (§1a) |

**What the record establishes.** In the weeks after a fix ends, households act at a far higher
rate than settled default households do over a comparable window: 6% external in 6 weeks against
about 0.7% in 30 days. The mix also reverses. At fix end, re-fixing with the incumbent outweighs
leaving by about 2:1. On a settled default, leaving outweighs re-fixing. The direction is sourced
and is what the renewal belief should carry: **the end of a fix is the moment of exposure, and a
default anniversary is not one.** The levels cannot be divided into a ratio. The windows, years
and suppliers differ, and the end-of-fix figure counts requests, not completions.

### What is unknown (GAP)

- **GAP: the annual pre-switch departure rate at the end of a fix against from the default.** No
  GB source publishes losses cut by the tariff the household was on when it left (§1c restates
  why the surveys cannot supply one). The two trials give a direction and no annual ratio.
- **GAP: whether a household that refused a fix and sat on the default leaves differently from
  one that rolled there passively.** No source cuts by this. The CMA's "reversion" stock and the
  EFTC control arm both pool the two.
- **GAP: how fast the end-of-fix spike decays** (as §4a of the SVT page already says).

### Which choices the design makes, and why

- **The size is learned from the company's own book, never set.** Per ending-term type, it
  takes the company's own observed-over-expected renewal losses over closed years, with the
  Jeffreys correction the competitive-pressure ledger already uses. It applies the result in
  survival space. A type the company has never lost anyone from reads small, not zero.
  *Corrected 2026-10-21, beside the claim:* this bullet first said that with no published ratio
  "there is no prior to put on it", so the switch applied no prior and no shrinkage. In the run
  that let two closed fix-end renewals from 2016 set a multiplier of 3.39 for all of 2017
  (prereg §11). There is no published *level* for the multiplier. There is a published *width*
  for it, and §5a sets it out. The multiplier now shrinks towards 1, meaning the belief left as it
  was, by the ledger's own precision-weighting rule.
- **The third type is a refusal at an EARLIER roll, never at this one.** A fix declined at this
  roll is written only for a household that stayed, so it would mark non-leavers by construction.
- **It stays off** until the out-of-sample grade
  (`docs/staging/records/SEAT_PREREG_THE_PER_CUSTOMER_SWITCHES_ON_TOGETHER_AGAINST_FLAT_2026-10-21.md`
  §10) and an arms run that carries it say otherwise. Whether the world is right to roll no departure
  at a default anniversary is a world question, decided blind to that grade. The EFTC external 6% is
  the published check on it, and is already a named gap (§4a of the SVT page).

### 5a. The width the record gives the multiplier, and the shrinkage it supports (added 2026-10-21)

**Wanted.** A prior the ending-term multiplier can be weighed against, so that one closed year of
a young book cannot set it alone. The multiplier is observed-over-expected *against the company's
own belief*, so its centre is not a published quantity. "The belief was right for this type" is
`m = 1`, and that is the only centre with no number picked in it. What is wanted from the record
is the **scale**: how far apart can the leaving of two ending-term types be?

**Published rates a supplier could hold, per comparable window** (all on file above or in §6):

| type of term now ending | source | external move | per 30 days |
|---|---|---|---|
| a fix | EFTC 2019, control arm (§5) | 6% in the 6 weeks after the fix ended | **4.3%** (`1 − 0.94^(30/42)`) |
| a default stint, 3 months+ | CMOC 2019, control arm (§6.1) | 1.5% in 30 days | **1.5%** |
| a default stint, 1 year+ | CMOL 2017, control arm (§6.1) | ~0.7% in 30 days | **0.7%** |

So the record puts the fix-end window at **2.9× to 6.2×** the default flow over a window of the
same length. Each is one supplier-records RCT control arm, so this range is the record's own
spread, not a confidence interval.

**From ratio to width.** A belief that ignores the type is calibrated, at best, on the pooled book.
If two types differ by a factor `R`, then on an even split each sits `ln(R)/2` in log space from the
pooled level. So the scale on which one type's multiplier can sit away from 1 is `ln(R)/2`. The
design takes `R` at the **lower** published end (2.9). That gives a prior standard deviation of 0.53
in log space and a variance of **0.28**. The upper end gives 0.83. The lower end shrinks harder, which
errs against the switch (F11).

**The rule** is the one `CompetitivePressureLedger` already uses for its other two beliefs:
`m = ratio^w` with `w = V_prior / (V_prior + V_evidence)`, and `V_evidence = (1 − p̄)/(n·p̄)`
evaluated under the null at the type's mean belief. No minimum count is used. A minimum count would
be a picked number (K2), and the weight already falls to near 0 at small `n` for the same reason a
count floor would exist.

**Printed at real inputs** (the desk-state reconstruction of the in-run ledger. Counts are n renewals,
L losses and Σ belief, then the multiplier with no prior → with the prior):

| fit | n | L | Σ belief | no prior | w | with prior |
|---|---|---|---|---|---|---|
| `fixed`, for 2017 (2016 closed) | 2 | 1 | 0.46 | 2.17 | 0.14 | **1.12** |
| `default`, for 2018 | 1 | 0 | 0.59 | 0.42 | 0.29 | 0.78 |
| `fixed`, for 2019 | 132 | 52 | 51.8 | 1.006 | 0.96 | 1.006 |
| `default`, for 2019 | 46 | 0 | 22.6 | 0.022 | 0.93 | 0.029 |
| `default_after_declined_fix`, for 2019 | 4 | 0 | 2.01 | 0.20 | 0.53 | 0.42 |

The prior bites where the book is young and leaves the established years almost where they were.

**GAPs this leaves.**
- **GAP: the per-ender share of fix-ends that leave, and an annual ratio** (as §5 and §6.2 say).
  The width above uses windows of equal length, not a per-renewal ratio.
- **GAP: any published difference between a `default` stint and a `default_after_declined_fix`
  stint.** That type takes the same width, which is a stated belief, not a source.
- **GAP: whether the even-split step holds.** It is exact only for an even split in log terms.
  An uneven book puts the minority type further from the pooled level. That would argue a wider
  prior for the minority type, and the design does not take it.

---

## 6. How often a default-tariff household leaves in a year, against a household at the end of a fix, and whether the world's rule is inside the record (added 2026-10-21)

**Wanted.** The annual rate at which GB households on a default tariff leave their supplier,
2016–2025, set against the rate for households at the end of a fixed term. Then a verdict on the
world's rule, read without looking at any company result: C1b's drift
(`svt_product.inertia_hazard_for_term` → `departure_risks.svt_inertia_hazard`, called from the SVT
branch of `run_phase2b`), and the absence of any departure roll at a default anniversary or after a
declined fix (`customer_events.departure_rolled_at_renewal`, `renewal_outcome`). Claim
`size-the-departure-risk-on-a-default-tariff-roll`. Nothing in `simulation/` is changed by this
section.

### 6.1 What the record measures directly: three randomised control arms

No GB source publishes an annual departure rate cut by the tariff a household was on (§1 shows why
the surveys cannot supply one). Three Ofgem trials, though, each ran a **no-contact control arm drawn
from supplier records of default-tariff households**. A control arm is a direct reading of how fast
those households move with nobody prompting them.

| trial (fetched and read) | population | window | control arm, any move | external (left the supplier) |
|---|---|---|---|---|
| **CMOL**, *Cheaper Market Offers Letter trial* (Nov 2017), Fig. 11–12; on file in `does_a_disengaged_household_leave_the_default_tariff_less_at_the_same_tenure.md` §1 | 2 suppliers, dual-fuel SVT for ≥ 1 year; debt, opt-outs and non-standard meters excluded | 30 days, Jun–Aug 2017 | 1.0% (1–3 yrs 1.3%, 3+ yrs 0.7%) | ~0.7% (text: external 0.4 pts above internal) |
| **CMOC**, *Cheaper Market Offers Communications trials* report (Sep 2019), ¶3.22, Fig. 6, Fig. 14–15, Table 2. `ofgem.gov.uk/sites/default/files/docs/2019/09/cmoc_report_final_updated_template_0.pdf`, read 2026-10-21; Fig. 14–15 read off the rendered page 45 | 5 suppliers (3 large, 2 medium), N ≈ 581,000, default for ≥ 3 months, **minimal exclusions** (PPM 28%, debt 7%) | 30 days, summer 2018 | **2.9%**. By time on default: 3–6 months **5.9%**, 6 months–3 yrs **3.6%**, 3+ yrs **2.2%**. Price-capped (PPM/vulnerable) 1.8% | **1.5%** (internal 1.4%) |
| **Collective switch**, *Active Choice Collective Switch Trial* (Nov 2018); on file in `is_a_newly_rolled_default_household_as_sticky_as_svt_stock.md` | 1 Big Six supplier, SVT ≥ 3 yrs (mean 6.5) | ~9 weeks, Feb–Apr 2018 | 2.6% | not published |

**Annualised.** Constant hazard, `1 − (1 − p)^(365.25/days)`. A summer window is corrected by
1/0.964, because Jun–Aug switching averages 0.964 of the annual monthly mean (`gb_domestic_
switching_by_calendar_month.md`, 2016–2025 monthly means). Each figure is then restated to the
2019–20 market by the world's own whole-market series (`market_switching_multiplier`, 2017 = 0.887
and 2018 = 0.929 of the 2019–20 mean). That restatement is the only step that uses world code, and
it uses only the published series the code holds.

| external departures from the default, per year, 2019–20 market | recent on default | 3+ years on default |
|---|---|---|
| CMOL 2017 (assumes the 0.7 external share of the pooled arm holds in each band) | 1–3 yrs: **12%** | **7%** |
| CMOC 2018 (assumes the 0.52 external share of the pooled arm holds in each band) | 6 months–3 yrs: **23%** (3–6 months: 35%) | **15%** |
| Collective switch 2018 (all-route, so an upper bound on external) | — | ≤ 15% |
| **Published range** | **12–23%** | **7–15%** |

Pooled across bands, without restatement: **8.5%** external a year (CMOL 2017) and **17%** (CMOC
2018). The two trials disagree by about 2× in consecutive summers. The likeliest causes are stated
in the reports themselves: CMOL excluded debt and non-dual-fuel accounts and drew from two suppliers,
while CMOC took almost everyone, from five suppliers, in the summer the cap was legislated. This
2× spread is the record's own spread. It is the range, and neither end is the answer.

**Confidence.** H that default households leave at a steady rate of order 1% a month with nobody
prompting them, and that the rate falls with time on the default (CMOC's 5.9 → 3.6 → 2.2 is
monotone; CMOL's 0.54 ratio agrees). M on the annual level, since each figure is one summer
annualised. The per-band external shares are assumptions, labelled above, because neither report
splits external by tenure.

### 6.2 What the record says about the end of a fix

- **EFTC 2019** (on file, §5 and `svt_rates_active_passive_2016_2025.md` §4a): of households that
  had not acted a few days before their fix ended, **6% external and 14% internal in the 6 weeks
  after**. Supplier A's own baseline is 16% any move in 30 days.
- **TNS BMRB/Ofgem 2016 engagement survey**, quoted in Ofgem, *Default tariffs for domestic customers
  at the end of fixed-term contracts* (Aug 2017) ¶2.8. Read 2026-10-21 at
  `ofgem.gov.uk/system/files/docs/2017/08/default_tariffs_for_domestic_customers_at_the_end_of_fixed-term_contracts.pdf`.
  After an end-of-fixed-term notice, **25% "looked into switching supplier"**, against 10% after a
  bill. These are self-reports of looking, not switches. The same paragraph says default-tariff
  households "continue to receive bills and annual summaries, which contain the cheapest tariff
  message, so they will receive some prompts".
- **GAP: the share of fixed-term enders who leave the supplier**, per term end or per year. Ofgem
  gathered suppliers' roll-over rates by RFI for EFTC (¶3.13) and did not publish them. No other
  source was found.
- **GAP: an annual ratio of fix-end departures to default departures.** The direction is sourced
  (§5): 6% external in 6 weeks after a roll, against about 1.5% in 30 days for settled default
  stock, so roughly 3× per unit time in the weeks after the end. CMOC's 3–6 month band shows the
  same mobility still decaying months later. The level over a year is not published.

### 6.3 The world's rule, read at real inputs

**The drift** (`svt_inertia_hazard`). 0.20 a year under 3 years on the default and 0.10 a year
from 3 years, both re-levelled by the market series to 2019–20. Each is multiplied by an
engagement factor that preserves the mean (active/passive 1.153, disengaged 0.623) and by
`action_propensity`. This was printed at the rule level with the live constants. In the
2019–20 market the bands run 0.23 / 0.12 for active households and 0.13 / 0.06 for disengaged ones,
before propensity.

**Realised**, census of the latest world run (`docs/reports/run_output_latest.json`, producing commit
`76a29bd92`, `svt_decisions`, decision leg, 9,197 SVT segments). The census reads only world-side
fields: `realized_churn_probability`, `event_type`, `sim_years_on_svt` and `sim_segment_days`.

| market year | SVT account-years | exits | per account-year | recent band (expected) | 3+ yrs band (expected) |
|---|---|---|---|---|---|
| 2017 | 223.5 | 46 | 0.206 | 0.200 | — (no stint is 3 yrs old yet) |
| 2018 | 264.5 | 58 | 0.219 | 0.206 | — |
| 2019 | 233.1 | 57 | 0.245 | 0.221 | 0.097 |
| 2020 | 179.6 | 35 | 0.195 | 0.215 | 0.102 |
| 2021 | 191.0 | 19 | 0.099 | 0.160 | 0.076 |
| 2022 | 220.5 | 5 | 0.023 | 0.030 | 0.014 |
| 2023 | 229.2 | 13 | 0.057 | 0.063 | 0.031 |
| 2024 | 203.6 | 11 | 0.054 | 0.091 | 0.044 |
| 2025 (part) | 89.9 | 4 | 0.045 | 0.103 | 0.052 |
| **2019 on** | **1,346.9** | **144** | **0.107** | | |

**The anniversary and the declined fix.** A household on the default draws no departure at its
anniversary. The anniversary carries only the conversion to a fix, and all of the household's exits
come through the drift. A household that declines a fix has already had its departure roll at that
fix's end, since the decline is one of `renewal_outcome`'s three outcomes. It then starts a fresh
stint on the default, in the recent band.

### 6.4 Verdict

1. **The drift is INSIDE the published range in both bands, and errs against the company where it
   errs at all.** Recent band: 0.20–0.22 against 12–23%, at the top. 3+ years: 0.10 against 7–15%,
   mid-range. Above CMOL 2017 and level with CMOC 2018. The world's 2017–18 SVT book is all recent
   band. That is faithful for a supplier founded in 2016, whose default customers cannot yet have
   been there three years. It is a composition fact, not a rule defect.
2. **No departure roll at a default anniversary is INSIDE.** No published source puts a spike there.
   A default tariff has no term, so the rules give no end-of-term notice (§5). The three control arms
   are flat 30-day and 9-week flows that already contain the prompts a default household does get
   (bills, annual summaries, the cheapest-tariff message), and the drift is sized against those flows.
   A roll at the anniversary would also count twice what the drift already carries. 91214c720 measured
   that double count at +29%.
   *Caveat, GAP:* a supplier's own fix offer to a default household is itself a prompt. CMOC shows that
   a prompt naming cheaper tariffs moves external switching from 1.5% to 3.9% in 30 days, but CMOC
   letters always listed competitor tariffs. **No source measures an own-supplier-only offer's effect
   on leaving.**
3. **No second roll after a declined fix is INSIDE by construction.** The exposure at the fix's end
   was rolled. What is outside is the weeks that follow. The fresh stint runs about 1.3–2.1% over
   42 days against EFTC's 6% external, so it is about 3× low. That was filed and sized on 2026-10-02
   at 2–4 exits a run
   (`docs/staging/done/WORKER_FINDING_THE_END_OF_FIX_SPIKE_IS_WORTH_TWO_TO_FOUR_EXITS_A_RUN_AND_IS_A_NAMED_GAP_2026-10-02.md`),
   and stays a named gap. It does not touch the anniversary rule: the missing exits fall in the first
   weeks after a roll, not at the next anniversary.
4. **No world finding is filed, because the rule is not outside the record.** This section is the
   evidence for the unblock the work item names: on the published evidence, a default-tariff roll that
   loses almost nobody at the roll itself is how the GB market behaves. Default households leave
   steadily through the year, at 7–23% a year depending on time on the default, and not at their
   anniversary.
5. **The work item's "6 in 176 a year from 2019" is not reproduced here,** and its source was not
   read, because the claim keeps this pass blind to company results. The whole world book drifts at
   **0.107 a year from 2019** (144 exits in 1,347 SVT account-years, 2019 to mid-2025, crisis
   included). Whoever holds the 6-in-176 figure should check its denominator before comparing it with
   §6.1. If it is per SVT account-year over 2019–20, 3.4% would be below the 7% floor of the
   long-stayer band. Averaged over 2019–2025, it would sit inside the crisis-scaled record.

### 6.5 GAPs this pass leaves

- Default-household departures in 2022–2025 measured directly. No control arm ran in those years.
  The world scales the 2019–20 bands by the whole-market series, so in those years it tracks the
  market, not a default-specific figure.
- The external share by tenure band in either trial (assumed equal to the pooled arm, above).
- Fix-end departures per ender, and their annual ratio to default departures (§6.2).
- An own-supplier fix offer's effect on a default household's leaving (§6.4 item 2).

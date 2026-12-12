# Bad-debt provisioning: what a GB domestic supplier provides for, how, and what our code does

**Knowledge:** bad-debt-provisioning

**2026-10-06, knowledge pass (the director, 2026-10-06: bad-debt provisioning "deserve[s] proper
knowledge work, not a re-check of a toggle value").** This file sits beside
`debt_and_collections.md` (the debt itself: populations, stocks, rules, collections) and answers a
narrower question: **how a supplier turns that debt into a number in its accounts and its price.**
It builds on, and does not repeat:
- `dd_failure_basis_and_live_arrears_provision_rates.md`, which first read Centrica's 2024-25 table;
- `how_a_gb_supplier_decides_to_write_off_a_failed_payment.md`, provision versus write-off;
- `practitioner_questions_as_assumption_toggles.md` Q3, the toggles this pass revisits.

**New in this pass:**
1. Centrica's UK residential age x method x live/final provision table, **2019 to 2025, seven
   year-ends**, read from each year's Annual Report Note 17 at source. Earlier passes had two years.
2. Centrica's residential provision roll-forward (opening, charge, write-offs, closing),
   **2015 to 2025**, and its recoveries after write-off, 2017 to 2025.
3. Centrica's published default definitions, write-off trigger, macroeconomic overlay by year,
   and its prepayment-recovery balances and their provision (the "no published prepayment row"
   gap is partly closed).
4. IFRS 9 read at source (EUR-Lex text of the standard): the simplified approach, the provision
   matrix, forward-looking adjustment, the 90-day default presumption, the write-off rule.
5. Ofgem's May 2025 debt-cost decision on what the "bad debt charge" is and why it is noisy.
6. Other suppliers' disclosures (section 3.4).
7. A discovery pass over our code (section 5), which finds the published bad-debt figure is the
   company's own flat assumption, and the harness grades the company on a different quantity
   from the one the company believes.

Every figure carries its source. Anything derived is labelled derived. Anything not established
is marked **GAP**. Text extraction was done with `pdftotext` on the primary PDFs; no figure here
comes from a web summary.

---

## 1. Definitions: what a provision is, and what it is not

Say what each thing counts before splitting or dividing anything. Five quantities get called "bad
debt", and they are not interchangeable.

| Quantity | What it counts | Kind | Where it shows |
|---|---|---|---|
| **Gross receivable** | Money billed and not yet paid, at a date. Includes balances not yet due (a DD customer's in-course balance; a bill inside its 14-day terms) | Stock, GBP, at a date | Balance sheet |
| **Provision (loss allowance)** | The supplier's estimate, at a date, of how much of the gross receivable it will never collect. Under IFRS 9 for trade receivables, a **lifetime expected credit loss**, measured at every reporting date | Stock, GBP, at a date | Balance sheet, netted off receivables |
| **Coverage** | Provision / gross receivable, for a group or bucket | Ratio of two stocks at one date | Notes (Centrica Note 17 "percentage of credit risk") |
| **Bad-debt charge (impairment charge, credit loss)** | The P&L cost of the year: the **change in provision plus write-offs, less recoveries of amounts previously written off** | Flow, GBP, over a year | Income statement |
| **Write-off** | The accounting derecognition of a receivable when there is "no reasonable expectation of recovering" it (IFRS 9 5.4.4). It uses up provision already made; on its own it costs nothing in the year it happens if the provision was adequate | Event, GBP | Movement in the provision |
| **Cash loss** | Money billed and never received, net of anything later recovered. Known only in hindsight, for a closed cohort | Flow over a cohort's life | Nowhere directly; a cohort study |

Three consequences follow, and each is a mistake this repository has made at least once:

1. **The charge is not the write-off.** Ofgem defines the cap's bad-debt cost as *"costs of
   write-offs and provisions in suppliers' accounts"* and measures it as *"Profit and loss charge
   incurred. Costs include write-offs and recoveries, movements in provisions and credit balance
   recognition"* (Ofgem, *Decision, Appendix 2: Debt-related costs*, May 2025, §2.3 and §3.14,
   Option A.2). A model that books only write-offs measures a narrower and much later quantity.
   At Centrica the gap is large: in 2022-2025 the residential charge was GBP 1,160m and residential
   write-offs GBP 391m (section 3.1, derived by summing).
2. **A write-off is not forgiveness and not the end of collection.** *"Enforcement activity
   continues in respect of balances that have been written off unless there are specific known
   circumstances (such as bankruptcy) that render further action futile"* (Centrica ARA, Note 17,
   every year 2018-2025). IFRS 7 35F(e) requires a supplier to disclose *"information about the
   policy for financial assets that are written-off but are still subject to enforcement
   activity"*. At Centrica, GBP 105m of 2025's GBP 135m written off was still under enforcement
   (Note 17 (iv)).
3. **Coverage is a ratio of stocks; the charge rate is a ratio of flows.** "Bad debt is 2% of
   revenue" (a charge over revenue) and "the provision is 40% of receivables" (a coverage) are
   different numbers with different denominators. Neither can be substituted for the other, and
   neither is a probability that a household defaults.

**Provisioning by account type.** The populations of `debt_and_collections.md` §1 are provisioned
on different curves, and the evidence says so directly:
- **Live, direct debit.** Lowest coverage. Much of the balance is not overdue at all: *"Direct
  debit customers typically pay in equal instalments over a twelve-month period"* (Centrica Note 17
  (ii)), so a DD account carries a receivable in the course of normal payment.
- **Live, pay on receipt (standard credit).** Due *"typically within fourteen days of invoicing"*
  (same note). The bulk of the provision.
- **Final (closed) accounts.** *"Final bill customers are those who are no longer customers of the
  Group and have switched energy supplier. These balances are deemed to have the highest credit
  risk"* (Note 17 (iv)). No supply lever remains.
- **Prepayment.** Debt being recovered through a prepayment meter is excluded from Centrica's aged
  table as a *"low residual credit risk amount"*, but it is provisioned, and the provision is
  disclosed in the footnote (section 3.1). It is not aged.
- **Unbilled.** Energy supplied and not yet billed is an asset too, provisioned separately (Centrica
  2020: GBP 324m gross unbilled residential, GBP 17m provision; Note 17). This is where
  `unbilled_energy_and_revenue_assurance.md` meets provisioning.

---

## 2. Method: IFRS 9 as suppliers apply it

### 2.1 What the standard requires (read at source)

Source: IFRS 9 *Financial Instruments*, as adopted in Commission Regulation (EU) 2016/2067
(EUR-Lex CELEX 32016R2067), fetched 2026-10-06. UK-adopted IFRS carries the same text.

- **The simplified approach, 5.5.15.** *"Despite paragraphs 5.5.3 and 5.5.5, an entity shall always
  measure the loss allowance at an amount equal to lifetime expected credit losses for: (a) trade
  receivables or contract assets that result from transactions that are within the scope of IFRS
  15, and that: (i) do not contain a significant financing component ..."* Energy receivables are
  exactly this. So there is **no stage 1/stage 2 test** for a supplier's customer book: every
  receivable carries a lifetime loss allowance from the day it arises.
- **Measurement, 5.5.17.** The ECL must reflect *"(a) an unbiased and probability-weighted amount
  that is determined by evaluating a range of possible outcomes; (b) the time value of money; and
  (c) reasonable and supportable information that is available without undue cost or effort at the
  reporting date about past events, current conditions and forecasts of future economic
  conditions."*
- **The provision matrix, B5.5.35.** *"An example of a practical expedient is the calculation of
  the expected credit losses on trade receivables using a provision matrix. The entity would use
  its historical credit loss experience (adjusted as appropriate in accordance with paragraphs
  B5.5.51-B5.5.52) ... A provision matrix might, for example, specify fixed provision rates
  depending on the number of days that a trade receivable is past due (for example, 1 per cent if
  not past due, 2 per cent if less than 30 days past due, 3 per cent if more than 30 days but less
  than 90 days past due, 20 per cent if 90-180 days past due etc.). Depending on the diversity of
  its customer base, the entity would use appropriate groupings if its historical credit loss
  experience shows significantly different loss patterns for different customer segments."*
  **The percentages in that paragraph are the standard's illustration, not evidence about energy.**
  Two of our unwired tables look like copies of its shape (section 5.1).
- **Forward-looking adjustment, B5.5.52.** Historical loss experience is *"an important anchor"*,
  but must be adjusted *"to reflect the effects of the current conditions and its forecasts of
  future conditions that did not affect the period on which the historical data is based"*, and
  changes in ECL *"should reflect, and be directionally consistent with, changes in related
  observable data ... (such as changes in unemployment rates ... payment status ...)"*.
- **Default, B5.5.37.** Default is defined as for internal credit-risk management, with *"a
  rebuttable presumption that default does not occur later than when a financial asset is 90 days
  past due"*. This is a provisioning definition, not a write-off date (the confusion is recorded in
  `how_a_gb_supplier_decides_to_write_off_a_failed_payment.md` (a)).
- **Write-off, 5.4.4.** *"An entity shall directly reduce the gross carrying amount of a financial
  asset when the entity has no reasonable expectations of recovering a financial asset in its
  entirety or a portion thereof. A write-off constitutes a derecognition event."*

### 2.2 How a supplier actually applies it (Centrica, the one supplier that publishes the detail)

Centrica's Note 17 text, unchanged in substance from 2018 (first IFRS 9 year) to 2025:

- **Matrix by group, then by age.** *"For residential and business customers default rates are
  calculated initially by considering historical loss experience and applied to trade receivables
  within a provision matrix. The matrix approach allows application of different default rates to
  different groups of customers with similar characteristics. These groups are determined by a
  number of factors including: the nature of the customer, the payment method selected and, where
  relevant, the sector in which they operate."* (2025.) 2018 adds: *"The rate of default increases
  once the balance is 30 days past due and subsequently in 30-day increments."*
- **Ageing is by the customer's OLDEST unpaid invoice.** *"This ageing analysis is presented
  relative to invoicing date and presents receivables according to the oldest invoice outstanding
  with the customer."* (Note 17 (ii), 2020-2025.) A customer's whole balance sits in the bucket of
  its oldest invoice. **This matters for our code (section 5.4).**
- **Inputs beyond age.** *"using a combination of the age of the receivable in question, internal
  ratings based on a customer's payment history, and external data from credit rating agencies and
  wider macroeconomic information"* (2025). And *"disposable income analysis from a credit rating
  agency"* (2025).
- **Default definitions.** *"The Group applies different definitions of default for different
  groups of customers, ranging from sixty days past the due date to six to twelve months from the
  issuance of a final bill."* (2018-2025.) Receivables are *"generally considered to be credit
  impaired when the payment is past the contractual due date"*.
- **Write-off trigger.** *"Receivables are generally written off only once a period of time has
  elapsed since the final bill."* (2018-2025.) The length of that period is **not disclosed (GAP)**,
  and Ofgem says suppliers differ on it (Appendix 2, May 2025, §2.19: *"how long they chase up bad
  debt before writing it off"*).
- **Releases flow through the charge.** *"Due to the large number of individual receivables and the
  matrix approach employed, any reduction in provision is reflected in a reduced charge for the
  relevant period, rather than in separately identifiable reversals of previous provisions."*
- **Forward-looking overlay.** A separate "macroeconomic provision" on top of the matrix, sized by
  judgement (section 3.2). In 2024: *"there is a delayed impact on customer payments, such as
  forward-looking macroeconomic challenges ... Accordingly, management includes a macroeconomic
  provision adjustment"*, reduced *"as a result of the initial matrix model starting to more
  accurately reflect some of these forward-looking challenges."*
- **The model itself changes.** 2025's auditor's key audit matter: the provision was produced by
  *"an Ensek model being applied for the first time rather than the previous, well established,
  SAP model"*, and the auditor *"assessed historical debt collection patterns over 2024 and 2025 in
  order to estimate an expected profile of the recovery"*. A supplier's provision is a model
  output, re-estimated from its own cash collections; it can move because the model moved.

### 2.3 What Ofgem says about using provisions as a cost (May 2025)

From *Decision, Appendix 2: Debt-related costs*, May 2025:
- §4.29: *"the bad debt charge includes both provisions in relation to current consumption and
  changes to provisions made in relation to previous consumption. As provisions are refined over
  time, the bad debt charge in any period does not necessarily reflect expected costs in relation
  to consumption in that period. For example, we note one supplier's comment that it made high
  provisions in 2023, leading to a subsequent downward correction in 2024. Second, suppliers'
  provisioning methodologies can change over time."*
- §4.7: 2023 showed record debt-related costs, *"likely leading to rapid changes in provisioning
  policies and large additions to the bad debt charge"*.
- §5.12: *"debt costs will reflect suppliers' own provisioning rates at the time of billing as
  opposed to at the point of consumption"*. The correlation between a supplier's standard-credit
  share and its bad debt plus admin cost is weak, and *"particularly weak when we control for
  suppliers' changes in provisioning methodologies"* (§5.13).
- §3.19: *"Over time provisions will likely converge as revisions to previous provisions are
  made."*

**What this establishes.** The charge in a single year is a noisy, model-dependent, partly
backward-looking number. Grading a world against one year's charge is weak; grading against a
multi-year sum, or against coverage by bucket, is stronger.

---

## 3. Scale and method by supplier and year

### 3.1 Centrica / British Gas, UK residential: provision by age, method and live/final, 2019-2025

Source: Centrica plc Annual Report and Accounts, Note 17, *"Trade receivables due from [British Gas]
residential energy customers as at 31 December"*, each year's report (2025 from centrica.com; 2020-2024
from the annualreports.com archive copies of the same reports), the 2019 column read from the 2020
report's comparative. Provision / gross receivable, %, by days beyond invoice date (oldest invoice).
Coverage is **derived** from the GBP m figures printed in the note; the totals are as printed.

| 31 Dec | DD <30 / 30-90 / >90 | DD all | Pay on receipt <30 / 30-90 / >90 | PoR all | Final bill <30 / 30-90 / >90 | Final all | Gross GBP m (DD / PoR / final) | All three |
|---|---|---|---|---|---|---|---|---|
| 2019 | 0.0 / 0.0 / 2.6 | 1.1 | 3.2 / 15.8 / 38.0 | 24.9 | 22.2 / 50.0 / 75.5 | 70.9 | 94 / 285 / 158 | 34.3 |
| 2020 | 0.0 / 0.0 / 5.9 | 2.4 | 2.6 / 14.3 / 47.7 | 34.8 | 18.2 / 50.0 / 81.4 | 75.2 | 82 / 319 / 161 | 41.6 |
| 2021 | 0.0 / 0.0 / 3.8 | 1.5 | 3.4 / 18.2 / 52.6 | 36.0 | 28.6 / 50.0 / 83.0 | 79.0 | 136 / 303 / 162 | 39.8 |
| 2022 | 0.0 / 0.0 / 34.8 | 6.9 | 3.4 / 13.0 / 62.9 | 41.7 | 25.0 / 46.2 / 79.5 | 74.1 | 333 / 458 / 201 | 36.6 |
| 2023 | 0.0 / 0.0 / 4.1 | 1.3 | 3.5 / 12.7 / 63.4 | 50.9 | 19.0 / 44.4 / 85.8 | 76.8 | 536 / 835 / 280 | 39.2 |
| 2024 | 0.0 / 0.0 / 4.4 | 1.7 | 4.5 / 14.3 / 54.6 | 47.6 | 36.8 / 63.6 / 89.6 | 85.6 | 597 / 960 / 388 | 41.1 |
| 2025 | 0.0 / 1.4 / 7.4 | 2.8 | 4.5 / 15.1 / 50.3 | 44.7 | 31.6 / 57.6 / 87.8 | 84.0 | 674 / 1,270 / 537 | 41.8 |

Pages: 2020 ARA p.139; 2021 Note 17 (British Gas Energy credit risk); 2022 p.168-169; 2023 p.170;
2024 Note 17; 2025 p.175. Small figures are rounded to GBP 1m in the source, so a 0.0% bucket means
"under GBP 0.5m", not exactly zero.

**Prepayment-recovery balances** (Note 17 (i), excluded from the table above, not aged): gross /
provision, GBP m, and coverage (derived): 2019 195/139 (71%); 2020 168/126 (75%); 2021 201/136
(68%); 2022 203/138 (68%); 2023 154/117 (76%); 2024 114/92 (81%); 2025 103/65 (63%). Centrica calls
these *"low residual credit risk amounts"* while provisioning them at 63-81%; the wording is theirs.

**What the table establishes (derived from it):**
- **Method and live/final dominate age.** In every year a final-bill balance under 30 days old is
  provisioned at 18-37%, more than a pay-on-receipt balance 30-90 days old (13-18%). A DD balance
  more than 90 days old is provisioned at 2.6-7.4% (except 2022), and in 2019 and 2024 at less than a PoR
  balance under 30 days old.
- **The shape is stable; the level drifts.** PoR >90 days ran 38% -> 63% (2019 -> 2023) and fell
  back to 50% by 2025. Final >90 ran 75% -> 90% -> 88%. DD stayed in single digits throughout,
  except 2022.
- **2022's DD >90 coverage of 34.8% is an outlier** (GBP 23m on GBP 66m). The same year Centrica
  added GBP 95m of macroeconomic provision (section 3.2); whether the overlay was booked against DD
  balances is **not disclosed (GAP)**. Do not read 34.8% as a matrix rate.
- **The receivable grew 4.6x in six years** (GBP 537m -> GBP 2,481m gross), DD receivables 7x.
  Coverage of the whole book moved only from 34% to 42%. Most of the growth in GBP of provision is
  growth in the receivable, not in the rate.
- **Final bills are 17-29% of gross receivables** (derived: 29% in 2019, 17% in 2023, 22% in 2025),
  and they carry 33-61% of the provision (derived: 61% in 2019, 33% in 2023, 43% in 2025). As the
  live pay-on-receipt book swelled after 2021, the provision's centre of gravity moved from closed
  accounts to live ones.
- **The closed-account rate is 71-86% across the seven years** (84.0% in 2025, the figure the
  brief calls "about 84%"; 70.9% in 2019 is the low end).
- **Most of the provision sits on old debt.** 2025's auditor: of GBP 1,038m credit losses
  recognised on UK residential billed receivables, *"£812m (2024: £609m) relate to customer
  balances in excess of 360 days old"* (Independent auditor's report, key audit matter, ARA 2025).
  Centrica's buckets stop at ">90 days"; the 90-360 and 360+ split is published only in that line.

### 3.2 Centrica: charge, write-offs, recoveries, overlay, charge as % of revenue

**Provision roll-forward, residential customers, GBP m** (Note 17, "Movements in the provision for
credit losses by class", residential column, as published in each year's report).

| Year | Opening | Charge (increase in impairment) | Written off | Closing |
|---|---|---|---|---|
| 2015 | 388 | 109 | 138 | 359 |
| 2016 | 359 | 117 | 81 | 395 |
| 2017 | 395 | 102 | 150 | 347 |
| 2018 | 347 | 85 | 89 | 343 |
| 2019 | 343 | 145 | 101 | 387 |
| 2020 | 387 | 174 | 129 | 432 |
| 2020 restated | 346 | 132 | 78 | 400 |
| 2021 | 400 | 84 | 58 | 426 |
| 2022 | 426 | 234 | 93 | 567 |
| 2023 | 567 | 396 | 113 | 850 |
| 2024 | 850 | 245 | 111 | 984 |
| 2025 | 984 | 285 | 74 | 1,195 |

**Scope caution.** Until 2020 the "residential customers" column is Group-wide and includes North
America (Direct Energy, sold 2021) and Ireland; the 2021 report restated 2020 for continuing
operations (the "2020 restated" row). From 2021 it is UK and Ireland residential. 2016 and 2017 are
IAS 39 incurred-loss years (*"The provision for credit losses is based on an incurred loss model"*,
2016 and 2017 Note 17); IFRS 9 applies from 2018. So the decade is not one consistent series, and
these rows are not a UK-only charge before 2021.

**Recoveries of amounts previously written off, Group, GBP m** (Note 17 footnote, excluded from the
charge): 2017 5 (*"in respect of the sale of debt that had been written off in prior years"*); 2018
7; 2019 6; 2020 15; 2021 7; 2022 7; 2023 8; 2024 10; 2025 3. Against Group write-offs (all classes)
published in the same report: 235, 180, 183, 216, 81, 119, 173, 160, 135. Same-year ratio
(derived; the recovered amounts come from earlier cohorts): 2.1%, 3.9%, 3.3%, 6.9%, 8.6%, 5.9%,
4.6%, 6.3%, 2.2%. **Pooled 2017-2025: GBP 68m / GBP 1,482m = 4.6%** (derived). 2017's line is the
only direct evidence found that Centrica sells written-off energy debt; the price is not given.

**The charge as a share of revenue, and coverage of UK gross receivables** (Audit and Risk Committee
report, "Credit provisions", each year; Note 17 sensitivity paragraph):

| Year | Bad-debt charge / UK energy supply revenue (UK Downstream) | Closing provision / UK energy supply gross receivables | Macroeconomic overlay, GBP m |
|---|---|---|---|
| 2019 | 1.2% | 28% | not disclosed |
| 2020 | 2.2% | 34% | 30 (booked for COVID-19) |
| 2021 | 1.1% | 29% | 30 (maintained) |
| 2022 | 2.1% | 26% | 125 (+95) |
| 2023 | 2.7% as published; 2.9% as restated in the 2024 report | 34% | 175 (+50) |
| 2024 | 2.6% | 38% | 49 |
| 2025 | 2.6% for Retail (Note 17: 2.7% of Retail IFRS 15 revenue) | 38% of Retail gross receivables | 11 |

Residential alone (2024 Strategic Report, British Gas Energy): *"bad debt as a percentage of customer
revenue falling to 2.3% (2023: 3.1%) and 6.1% (2023: 8.0%) for residential and small business
respectively"*. UK Home Energy Supply bad debt: GBP 277m in 2025 (2024: GBP 237m); residential plus
small business GBP 541m in 2023 and GBP 352m in 2024.

**What the series establishes (derived):**
- **The residential charge rate ran 1.1% to 3.1% of revenue over 2019-2025**, at a supplier with a
  standard-credit-heavy legacy book. 2021 is the low (COVID overlay released, support schemes);
  2023 the high.
- **From 2022 the provision stopped being consumed by write-offs.** Charge 2022-2025: 234 + 396 +
  245 + 285 = GBP 1,160m. Written off: 93 + 113 + 111 + 74 = GBP 391m. The stock rose GBP 426m ->
  GBP 1,195m. Before the crisis the two were close (2016-2021: charge GBP 707m, written off GBP
  608m; GBP 665m and GBP 557m with 2020 restated; pre-2021 rows include North America). This is the accounting face of what Ofgem's series shows as arrears: old debt not
  collected and not yet written off.
- **The overlay is the forward-looking leg of IFRS 9, made visible.** It rose with the crisis
  (GBP 30m -> 175m) and was run down as the matrix itself caught up. At its 2023 peak it was 13% of
  Centrica's total credit-loss provision (175 / 1,309, derived; the overlay covers billed and
  unbilled debt across the Group, so the ratio is indicative).

### 3.3 The price cap's allowance against reality

Detail in `debt_and_collections.md` §2.6; the comparison only is drawn here.
- **What the cap allowed.** Cap 13a (Oct-Dec 2024), excluding additional adjustments: DD GBP 25
  (1.4% of the DD cap), standard credit GBP 121 (6.5%), prepayment GBP 10 (0.6%) (Ofgem App. 2
  consultation Dec 2024, Table 2.1). From 1 July 2025 a distinct allowance of **GBP 71 per dual-fuel
  customer, about 3.6% of bills**, covering bad debt, debt administration and debt-related working
  capital together (Ofgem decision overview May 2025, §2.9; App. 2 decision §4.32). The working-
  capital part is benchmarked at about GBP 22 per customer (App. 2 decision §7.13). **The split of
  the remaining GBP 49 between bad debt and administration was not found in the decision text
  (GAP).**
- **What happened.** Centrica's UK residential bad-debt charge alone: 2.3% (2024) and 3.1% (2023) of
  customer revenue. Ofgem's own industry series peaked in summer 2023 *"at well over twice the level
  seen in the previous year"* (App. 2 decision §2.20).
- **The gap that funded the float.** Ofgem found under-recovery for April 2022 to March 2024, set a
  GBP 31 "float" allowance from April 2024, and found the first float over-recovered by about GBP
  2.50 per customer per year (`debt_and_collections.md` §2.6).
- **Like for like.** The allowance is bad debt plus admin plus working capital, per customer, set
  on an industry weighted average of a 2023-24 baseline. Centrica's ratio is bad debt only, one
  supplier, per GBP of revenue. They can be compared in direction and rough size, not equated.

### 3.4 Other suppliers

Read from Companies House statutory accounts, 2026-10-06. **Every filing reached was a scanned
image with no text layer** (`pdfinfo` Creator `go-tiff2pdf`), so these figures were transcribed
from the rendered page images, not extracted by `pdftotext`. Octopus FY2024 Note 14, Octopus FY2023 Note 13 (ageing), OVO FY2024 Note 3 and E.ON Next FY2024
Note 18 were re-read by eye against the page images for this file; the rest are as
transcribed by a delegated read and are marked **[transcribed, single read]**. All figures are
**whole-book** (domestic and business together) unless stated; none of these suppliers publishes a
method x live/final x age table like Centrica's.

| Supplier, entity, year | Gross trade receivables | Provision | Coverage (derived) | Charge in year | Charge / revenue (as stated) | Method text |
|---|---|---|---|---|---|---|
| **Octopus Energy Ltd**, FY to 30 Apr 2024 (Note 14, pp. 38-39) | GBP 1,596.9m | GBP 696.6m | 44% | GBP 211.2m charged to admin expenses; written off GBP 20.3m; GBP 236.3m provision acquired with Shell Energy Retail | 2.9% (FY2023: 1.6%), Strategic Report [transcribed] | *"Provision rates are calculated based on historic non-payment trends ... applied to the different ages, payment methods and supply status of customers"*; ageing by *"payment obligation"* shortfall, not by bill |
| Octopus Energy Ltd, FY to 30 Apr 2023 (Note 13, p. 45; ageing verified) | GBP 825.8m | GBP 270.8m | 33% | GBP 159.6m; written off GBP 35.8m | 1.6% | Ageing table of OVERDUE debtors only (GBP 350.3m gross): 0-3 months 35% covered (37.1/105.1), 3-6 months 56%, 6-12 months 77%, >12 months 92% (127.4/138.2); *"The ageing is based on historic payment behaviour of accounts rather than the age of the specific debt"* |
| **OVO Energy Ltd**, FY2024 (Notes 3, 4, 5, 22; Note 3 verified, figures transcribed) | GBP 1,168m (trade debtors and accrued income) | GBP 651m (2023: 510m; 1 Jan 2023: 252m) | 56% (2023: 47%) | Net impairment GBP 212m (2023: 214m) | 3.9% of revenue excluding EPG income, *"consistent"* with 2023 | IFRS 9 simplified approach; portfolio *"split into segments"* on *"collection rates experienced within each segment"*; 10% worse rates = +GBP 60m. Rise attributed to *"continued suspension of warrant activity increasing the impairment risk on aged debts"* |
| **E.ON Next Energy Ltd**, FY2024 (Notes 2, 5, 18, pp. 30, 41, 50) | GBP 1,787m (2023: 2,001m), of which GBP 1,023m unbilled and accrued (2023: 1,358m) | GBP 1,073m (2023: 1,061m) | 60% (2023: 53%) of gross including unbilled | GBP 284m (2023: 604m) [transcribed] | Not stated; turnover GBP 7,941m (2023: 12,325m) gives 3.6% (2023: 4.9%), derived | *"expected loss rates are based on available external and internal information as well as historical default ratios"*; takes the FRS 101 exemption from IFRS 7, so no ageing table. Its auditor named *"a fraud risk related to inappropriate calculation of the expected credit loss for trade receivables in response to possible pressures to meet profit targets"* [transcribed] |

**What this adds (derived):**
- **The method is the same everywhere it is described:** a matrix by age, payment method and supply
  status (live or closed), rates from the supplier's own collection history. Octopus states the
  three axes in almost Centrica's words.
- **Ageing conventions differ between suppliers.** Centrica ages by oldest invoice; Octopus by the
  shortfall against a payment obligation, explicitly *"rather than the age of the specific debt"*.
  Neither ages bill by bill. That supports section 5.4's finding about our per-bill ageing.
- **Charge rates of 1.6-3.9% of revenue across four suppliers in 2023-2024** (Centrica UK 2.6-2.9%,
  Octopus 1.6-2.9%, OVO 3.9%, E.ON Next 3.6-4.9% derived). The `prov_charge_share_of_revenue_resi`
  band (1.1-3.1%) is Centrica's and sits at the lower half of this; OVO and E.ON Next are higher, on
  whole books and with EPG-distorted denominators. The band's high end is kept at Centrica's 3.1%
  because it is the only residential-only figure; OVO's 3.9% is recorded as the higher witness.
- **Coverage of whole-book receivables of 33-60%** at 2023-24 year-ends, consistent in size with
  Centrica's 41-42% residential. Not comparable bucket by bucket.
- **The pattern of 2022-25 holds across suppliers:** provisions grew much faster than write-offs
  (Octopus wrote off GBP 20.3m against a GBP 211.2m charge in FY2024; OVO's provision went 252 ->
  651 in two years). Everyone named the paused warrant / PPM route as a cause.

**SSE plc (GB household supply until the sale to OVO, January 2020)**, Annual Reports FY2017,
FY2019 and FY2020 (annualreports.com archive copies, text layer, `pdftotext`; key lines re-grepped
for this file):
- FY2019 KPI table, SSE Energy Services (held for disposal), GB domestic: *"Aged debt (GB domestic)
  82.8 76.9"* and *"Bad debt expense (GB domestic) 40.5 42.5"* (GBP m, March 2019 and March 2018).
  FY2017 KPI, GB and Ireland household and small business: bad debt expense GBP 47.9m (2016: 44.0m),
  aged debt GBP 80.2m (2016: 103.2m).
- FY2019 Note A6.2: the discontinued (GB domestic) book's trade receivables GBP 379.2m gross, of
  which GBP 128.4m more than 90 days past due, against an allowance of GBP 79.1m: **21% coverage**
  (derived) of a book whose "not past due" part is GBP 125.9m.
- Method, FY2019 onwards: *"A provision matrix is utilised to estimate the lifetime expected credit
  losses - based on the age, status and risk of each class of receivable - which is periodically
  updated to include changes to both forward-looking and historical inputs."* IFRS 9 adoption
  *"has not resulted in any movement on the calculated impairment provisions"*.
- Not disclosed: a default definition, write-offs separately from the allowance movement, a charge
  as % of revenue, recoveries.

**Not reached (GAP):** ScottishPower Energy Retail Ltd (SC190287) and EDF Energy Customers Ltd /
EDF Energy Holdings Ltd statutory accounts, 2016-2025: every filing sampled is a scanned image and
was not transcribed this pass; years before FY2022 for OVO, Octopus and E.ON Next; OVO Group and Octopus Energy
Group consolidated accounts (downloaded, not read). No supplier other than Centrica publishes a
domestic-only provision.

---

## 4. What a supplier sees and decides

### 4.1 Setting the provision from its own book

Everything a supplier provisions on is its own observation, which is why this is a lever the
company can legitimately hold under the epistemic wall:
- **Grouping:** payment method, live or final, customer type (residential, small business, I&C),
  and, at Centrica, an internal rating from payment history plus bureau data (section 2.2).
- **Age:** days beyond invoice date of the oldest unpaid invoice, in 30-day steps (Centrica 2018).
- **Rates from its own history:** *"recalculation of management's provision rates based on
  historical cash collection ... validation of key metrics such as debt ageing and historical
  recovery rates by customer class"* (Centrica 2025, auditor's response to the key audit matter).
  In credit-risk practice this is a roll-rate or cohort-recovery calculation. **Published roll
  rates and cure rates for GB energy: none (GAP, unchanged from `debt_and_collections.md` §2.5).**
  What is published is the output of that calculation (the coverage table), not its inputs.
- **Forward-looking overlay:** a judgement on top, informed by macroeconomic forecasts and
  affordability data (section 3.2).
- **Default and write-off clocks:** 60 days past due at the earliest; final bills six to twelve
  months after issue; write-off "a period of time" after the final bill (Centrica).

**A practitioner frame we have not checked (third side).** It is ordinary credit-risk practice to
derive bucket rates as the product of roll rates (current -> 30 -> 60 -> 90 -> charged off) from a
supplier's own monthly ageing reports, and to treat a balance whose customer has entered a payment
arrangement as a separate group. Nothing published confirms either for a GB energy supplier. The
director is the source for whether an arrangement re-ages a balance, and whether an account on a
plan sits in its age bucket or its own group. **Asked, not assumed.**

### 4.2 How the provision feeds pricing and forward CLV

- **Pricing.** Ofgem prices bad debt into the cap per customer, by payment method (section 3.3).
  A supplier's own tariff must cover the same cost. The expected loss on a customer's NEXT year of
  billing is a charge rate (flow) from the matrix applied to what that customer is expected to owe,
  not the coverage of today's balance.
- **The leaving premium.** A balance moving from live to final is re-provisioned from the live row
  to the final-bill row. At Centrica 2025: a PoR balance aged 30-90 days goes from 15.1% to 57.6%.
  This is the mechanism `company/pricing/value_based_renewal.py` already prices (section 5.5).
- **Forward CLV (canon step 3).** A customer's forward value is margin less cost to serve less the
  expected credit loss on future billing, with a discount. Three provisioning facts constrain it:
  1. the loss rate depends on payment method and on whether the customer leaves;
  2. the time to recover is long (more than 22 months on average for eligible debt, Ofgem DRS
     impact assessment Nov 2025 §3.10), so time value matters (IFRS 9 5.5.17(b));
  3. Ofgem uses 12.2% a year for the cost of carrying debt (same source).
- **What the supplier cannot see.** The household's true ability to pay. A provision built from the
  company's own ledger is legitimate; one keyed on the world's income-stress draw would cross the
  wall.

---

## 5. What our code does (discovery, the third side)

Read at worktree HEAD `bfa6715d1`, 2026-10-06. Line numbers as found.

### 5.1 The three provision and recovery tables in `company/finance/`

| Module | What it holds | Right | Wrong or missing |
|---|---|---|---|
| `company/finance/bad_debt_provision.py` | `_PROVISION_RATES` by age only: <=30d 0.5%, 31-60 5%, 61-90 20%, 91-180 50%, 180+ 90% (l. 18-24) | Ages a receivable and reports coverage | **No method and no live/final axis**, the two factors Centrica and Ofgem treat as primary. Uncited. Its 31-90-day rates (5-20%) are 3-20x Centrica's DD rows and its 91-180 rate (50%) is 7x Centrica's DD >90 (7.4%). Closest to a PoR-only book |
| `company/finance/debt_age_analysis.py` | `_PROVISION_RATE` by age: 2/5/15/40/80% (l. 44-50). Docstring: "based on UK energy debt recovery experience" | Same shape as IFRS 9 B5.5.35's illustration | Uncited despite the docstring. No method, no live/final. `age_bucket()` measures days since **invoice date** but labels the buckets "days overdue", so a 14-day-terms bill is "31-60 days overdue" at 31 days old |
| `company/finance/debt_collection.py` | `_RECOVERY_PROBABILITY` by collection stage: 0.95 reminder -> 0.65 DCA -> 0.40 legal -> 0 write-off (l. 19-26); docstring cites "Agency recovery rate 60-75p/GBP for energy debts" | Stage-based expected recovery is a legitimate frame | **Uncited and contradicted**: no published source found for 60-75p per GBP on energy debt; the nearest published signals are the final-bill >90-day complement (10-25p, section 3.1) and Lowell's 5.4p all-sector purchase price (`practitioner_questions_as_assumption_toggles.md` Q3) |

All three are **wired to nothing**: no production import outside tests
(`company/finance/bad_debt_reconciliation.py` reports two of them as `unwired`). They disagree with
each other (0.5% vs 2% current; 50% vs 40% at 91-180 days) and with the published table.
**Recommendation: retire them, do not re-source them.** The sourced matrix already lives in
`company/pricing/value_based_renewal.py` (l. 444-460) and is used by
`company/pricing/default_belief.py`. A second sourced copy would be the VAT shape (one rule, several
implementations, one fixed). If a finance-side provision report is wanted, it should import those
rows.

### 5.2 `saas/cost_to_serve.BAD_DEBT_RATE` and `saas/payment_behaviour.py`

- `saas/cost_to_serve.py` l. 69: `BAD_DEBT_RATE = {"resi": 0.02, "SME": 0.01, "I&C": 0.005}`,
  commented *"Bad debt provision as a fraction of revenue"*. **It is a charge rate, not a
  provision**: provision is a stock against receivables. Against published charge rates the resi 2%
  is inside Centrica's 1.1-3.1% (section 3.2), so the LEVEL is defensible as a whole-book charge
  rate. The module docstring (l. 25) says Phase QD *"found the flat BAD_DEBT_RATE formula below
  overstated true bad debt ~30x"*. **That finding compared 2% against the world's write-off-only
  emergent figure, not against any published charge.** On the published record the world's figure
  was the outlier, not the 2% (section 5.3). The docstring should not be read as evidence that 2% is
  too high.
- `saas/payment_behaviour.py` l. 37-42: `DEFAULT_PROBABILITY_BY_CREDIT_RISK` 0.5/2/5/8% of revenue,
  called "default probability" and "provision rate" in one breath. It is applied per bill as a
  haircut (`bad_debt_provision_gbp`). Uncited; four hand-typed customers carry segments, everyone else
  is "medium" 2% (`company/pricing/default_belief.py` docstring says the same).

### 5.3 `saas/ledger.py`: provision, write-off and cash loss in one event

- l. 118-128: `make_payment_received_event` books cash collected = billed minus the provision.
- l. 132-145: `make_bad_debt_event` posts the same provision as a **write-off**, 30 days after the
  expected payment date.
- l. 460-471: every bill gets both events whenever a credit-risk segment is supplied.

So one number is at once the provision, the write-off and the cash shortfall, on every bill,
immediately. That is three of section 1's quantities collapsed into one, and it **cannot be wrong**,
because nothing that happens later feeds back into it (`bad_debt_reconciliation.py`'s own docstring
says so: *"Structurally incapable of ever being wrong"*).

**What the site publishes.** `site/data/dashboard.json` (generated 2026-10-05) carries two
bad-debt series and declares the ledger one authoritative:
- the ledger (management accounts) reads 1.6-3.1% of revenue in every year 2016-2025, 2.0-2.3% in
  most (derived from `management_accounts.annual`);
- the world's realised series (`financial.annual`, arrears-engine write-offs) reads 0.2% to 14%,
  lumpy: 2021 14.0%, 2022 0.0%, 2024 5.3% of revenue (derived).

The "authoritative" figure is the company's own flat assumption. It sits in the published band
because it was set there, not because the world produced it. The world's figure is write-off-timed
on a small book, so a few leavers move it by whole percentage points, and a year with no leaver
reads zero (2022, the crisis year). **Neither series is a provision-based charge.**

### 5.4 The own-book default belief, and what the harness grades it against

- **`company/pricing/default_belief.py`: right in kind.** It computes, per account-year, the
  bad-debt CHARGE (change in provision plus write-offs) the company books off its own ledger, using
  Centrica's 2025 rows for live accounts and the final-bill row once the account reads as closed,
  then shrinks the money-weighted charge share by arrears state towards a 2.0% prior. That is the
  IFRS 9 / Ofgem Option A.2 quantity, built only from company observables. The knowledge map
  (row "The company's own default belief", 2026-10-03) measured it at 2.05% book-wide, monotone in
  arrears state (0.42% clean to 5.55% worsening).
- **Three method gaps against the published practice:**
  1. **Ageing per bill, not per customer.** It ages each unpaid bill FIFO
     (`fifo_unpaid_bills`) and provisions each at its own age. Centrica ages the **whole balance by
     the oldest invoice**. Per-bill ageing provisions the recent bills of a long-standing debtor at
     the <30-day rate (4.5% PoR) where Centrica's convention would put them at the >90-day rate
     (50.3%). It therefore under-provisions persistent debtors relative to the source it cites.
  2. **DD past 30 days is re-rated onto the PoR row** (`value_based_renewal._live_rate`, l. 508-514,
     `DIRECT_DEBIT_REPRESENTATION_WINDOW_DAYS = 30`). Centrica's own table holds GBP 243m of DD
     receivables more than 90 days old at 7.4%, so DD accounts DO carry old balances on a DD footing
     in the source. The re-rating is a modelling choice about what a returned DD becomes, not
     something the table says, and it raises a DD stayer's >90-day rate from 7.4% to 50.3%. **This
     is a practitioner question** (what is a DD balance over 90 days: a live DD customer whose
     instalments run behind consumption, or a returned DD?), not a defect to fix blind.
  3. **One year (2025) held for every year.** Section 3.1 now gives seven year-ends. PoR >90 days
     ran 38-63%, final >90 days 75-90%. A world graded in 2019 against 2025's coverage is graded
     against a post-crisis book.
- **`tools/decision_probe.py`: the harness grades on a different quantity.** Its truth term
  (l. 241-275) charges each renewal decision with the world's **write-offs** on that term's bills
  (`term_bad_debt_shares`, from `simulation.arrears_engine.balance_write_offs`). The world's
  stayer provision (leg 4b, `LIVE_ARREARS_PROVISION_RATES`, `arrears_engine.py` l. 654) is **off by
  default** (`SIM_STAYER_FAILED_DD_BUCKET` unset). So the company believes a provision-based charge,
  and is scored against write-offs, which for a stayer are zero. Before dividing or differencing
  the two, say what each counts: they are not the same quantity, so their gap is not an estimation
  error. Its module docstring (l. 31) still says bad debt is not counted, which is stale.
- **The 2.0% prior** (`PRIOR_LOSS_RATE`, l. 74) cites ASSUMPTIONS.md's 1-3% range, which matches
  Centrica's published 1.1-3.1% charge rate (section 3.2). Keep it, and re-cite it to the series.

### 5.5 `company/billing/dd_collections_desk.py`

- l. 115-127: `DD_STOP_THRESHOLD_CONSECUTIVE_RETURNS = 2`, single-source (British Gas help page),
  the reading caveated. Correct to carry as a named, single-source rule.
- Its provisioning consequence is the point: the stop moves the account from the DD row to the PoR
  row, and in `value_based_renewal` that multiplies by about seven to eleven the provision on the same
  money (DD >90: 7.4%; PoR >90: 50.3%). So this threshold is a provisioning input, and its
  sensitivity should be printed on the charge, not only on collections.

### 5.6 The atoms

- **W2_38 (world debt graded against Ofgem's series):** grades stocks and balances (accounts in
  arrears, average arrears, PPM share). **Add the provisioning shape to its acceptance criteria:**
  the world's own book, provisioned with the company's matrix, should land coverage by method and
  live/final inside the 2019-2025 ranges of section 3.1, and the world's bad-debt CHARGE (not its
  write-offs) inside the published charge band (`prov_charge_share_of_revenue_resi`). Graded, never
  fitted.
- **EP4 (collections journey):** `collections_journey.UNREACHED_EXITS` names write-off as
  unreachable. A provision needs the write-off trigger as a dated event; the published one is "a
  period of time after the final bill" with default at six to twelve months after the final bill
  (`prov_final_bill_default_months`).
- **B11 (forward CLV):** `company/analytics/forward_clv.py` l. 9 and l. 483 state its margin is
  *"before cost-to-serve and bad debt"*. The expected credit loss on future billing is absent from
  the spine every lever is judged against. A forward CLV that omits it values a standard-credit
  household like a DD one, and a likely leaver's final balance at face value.

---

## 6. Gaps

**Knowledge gaps (not estimated):**

| Gap | Where the answer probably is | Route |
|---|---|---|
| Roll rates and cure rates behind any supplier's matrix | Supplier MI; Ofgem SOR flows (unpublished) | Practitioner (the director) |
| How a balance on a repayment arrangement is grouped and aged (re-aged on agreement, or own group) | Supplier policy | Practitioner |
| What a DD balance aged over 90 days is (live DD behind consumption, or a returned DD) | Supplier MI; Centrica's own table implies the former exists at scale | Practitioner |
| The close-to-write-off period | Supplier policy; Centrica says only "a period of time" | Practitioner |
| Bucket coverage beyond 90 days (90-360, 360+) | Centrica publishes only the GBP 812m >360-day line (2025) | Further reads of auditors' reports; practitioner |
| A second supplier's age x method x live/final table | Octopus FY2023 publishes overdue debt by age only (35% at 0-3 months to 92% past 12 months), aged by payment behaviour; no one else splits method or live/final | ScottishPower and EDF filings are scanned images, not transcribed; SSE publishes only a blended allowance |
| The split of the GBP 71 cap allowance into bad debt and administration | Ofgem cap model workbook | A further pass on the model file |
| Debt-sale prices for GB energy | Debt-purchaser disclosures; Centrica 2017 confirms sales happen | **Partly closed 2026-10-08 (section 9):** all-sector purchase prices found (5.4p Lowell 2004-13; 9.3p Arrow 2017); energy-specific price still GAP |
| Whether the 2022 DD >90 coverage (34.8%) carries the overlay | Centrica 2022 report does not say | Leave as an outlier |
| NAO material on supplier debt provisioning | Not re-fetched this pass (search budget exhausted); NAO's 25%-on-plans restatement is re-cited in `debt_and_collections.md` | A further pass |

**Code gaps**, in the order they block:
1. **No provision-based bad-debt charge exists on the world side by default**, so the world cannot
   be graded on the quantity Ofgem and every supplier report. (Leg 4b exists, sourced, off.)
2. **The harness grades the company's provision-based belief against write-offs** (section 5.4).
3. **The published bad-debt figure is the company's flat assumption**, which cannot be wrong
   (section 5.3).
4. **Ageing convention differs from the cited source** (per bill vs oldest invoice).
5. **Forward CLV omits expected credit loss** (B11).
6. **Three unwired, uncited, mutually inconsistent tables** in `company/finance/`.
7. **Prepayment debt has a published (unaged) coverage** (63-81%) and the code treats it as having
   none.

---

## 7. Toggles set

All in `docs/market_research/assumption_toggles.yaml`, file schema unchanged (scalar `default`,
`low`, `high`, each with a basis). Coverage toggles are provision / gross receivable at a year-end,
by days beyond invoice date of the oldest unpaid invoice, from Centrica Note 17 2019-2025 (section
3.1). Default = 2025 (the latest year-end); low and high = the extremes of the seven year-ends, each
named.

**Revisited (Q3):**
- `q3_post_write_off_recovery_share`: default 0.05 kept, now on a nine-year pooled basis (Centrica
  2017-2025, 4.6%). Low 0.02 kept (2017 2.1%, 2025 2.2%). **High lowered 0.10 -> 0.086** (2021,
  the highest same-year ratio): the old high rested on "fresher debt fetches more", which has no
  source. **Meaning tightened**: this is recovery after a Centrica-style LATE write-off (after the
  final bill has aged). The world writes off at the final bill's due date
  (`WRITE_OFF_DATE_CONVENTION`), much earlier, so its post-write-off recovery is properly compared
  with the final-bill >90-day complement (1 - coverage: 10-25%, section 3.1), not with this toggle.
  **This corrects Q3's code finding** that the world's DCA 20-30% "sits above every published
  signal": net of 15% commission it is 17-26%, which overlaps that 10-25% band. The constants
  remain unsourced; they are not shown to be wrong.
- `q3_plan_take_up_share`, `q3_instalment_miss_probability_monthly`: **unchanged.** Nothing in the
  provisioning record bears on them. Centrica's shrinking prepayment-recovery balance (GBP 203m ->
  103m, 2022-2025) reflects the paused PPM route, not plan take-up.

**Added (provisioning):**

| Toggle | Default | Low | High | Basis (each end) |
|---|---|---|---|---|
| `prov_coverage_live_dd_30_90d` | 0.014 | 0.0 | 0.014 | 2025; 2019-2024 all under GBP 0.5m |
| `prov_coverage_live_dd_over_90d` | 0.074 | 0.026 | 0.348 | 2025; 2019; 2022 (outlier, overlay year) |
| `prov_coverage_live_por_under_30d` | 0.045 | 0.026 | 0.045 | 2025; 2020; 2024-25 |
| `prov_coverage_live_por_30_90d` | 0.151 | 0.127 | 0.182 | 2025; 2023; 2021 |
| `prov_coverage_live_por_over_90d` | 0.503 | 0.380 | 0.634 | 2025; 2019; 2023 |
| `prov_coverage_final_bill_under_30d` | 0.316 | 0.182 | 0.368 | 2025; 2020; 2024 |
| `prov_coverage_final_bill_30_90d` | 0.576 | 0.444 | 0.636 | 2025; 2023; 2024 |
| `prov_coverage_final_bill_over_90d` | 0.878 | 0.755 | 0.896 | 2025; 2019; 2024 |
| `prov_coverage_prepayment_recovery` | 0.63 | 0.63 | 0.81 | 2025; 2025; 2024 (unaged) |
| `prov_forward_looking_overlay_share` | 0.006 | 0.0 | 0.134 | 2025 (11/1,818); pre-2020 none disclosed; 2023 (175/1,309) |
| `prov_charge_share_of_revenue_resi` | 0.022 | 0.011 | 0.031 | median UK Downstream 2019-2025; 2021; 2023 residential |
| `prov_final_bill_default_months` | 9 | 6 | 12 | midpoint (not a measurement); Centrica's stated range |

DD under 30 days is 0.0 in all seven years and is not a toggle (RESOLVED). Every coverage toggle is
one supplier; the verdicts say so.

**What changed, in one line:** Q3's recovery high came down and its meaning was pinned to write-off
timing; twelve provisioning toggles were added, the first ones in the register that describe how a
supplier accounts for debt rather than how a household behaves.

---

## 8. What this says about the order of work

The canon's step 3 is the forward CLV every lever is judged against; step 5 puts debt forecasting
and negotiating first among levers; W2_38 grades the world's debt before any debt lever is drawn.
The provisioning evidence changes the order inside that, in four ways. Raised, carried on; the
director rules.

1. **Fix the definition before the grading.** W2_38 should grade the world's bad debt as the
   quantity Ofgem and every supplier report (charge = change in provision + write-offs -
   recoveries), not write-offs alone. Concretely: turn the world's stayer provision on (its rates
   are sourced) and settle which row a failed-DD stayer sits in by asking the practitioner question
   in section 5.4 item 2, then grade. Grading write-offs against Ofgem's arrears stocks compares a
   late flow with a stock.
2. **Make the harness and the company measure the same thing before any A/B on default belief.**
   `tools/decision_probe.py` should score the company's belief against the world's charge, not its
   write-offs. Until then a "better" belief can read as worse.
3. **Put expected credit loss into B11 now, from the company's own ledger.** The machinery exists
   (`default_belief.py`). The forward CLV is the spine; a spine without bad debt mis-ranks exactly
   the households a debt lever would target. This is cheaper than EP4 and unblocks it.
4. **Retire before building.** Delete the three unwired `company/finance/` tables and point any
   finance report at the one sourced matrix. Re-key the published board figure from the flat 2%
   haircut to the provision-based charge the company already computes, with the bound its sample
   earns. Both are reversible and small.

Negotiating tools (plan terms, DCA versus sale) stay after the knowledge exists, as
`debt_and_collections.md` §9 already argues; provisioning adds no evidence on take-up or keep.

---

## 9. What GB energy debt sells for, and how that enters provision, CLV and price

*Added 2026-10-08 at the director's request ("what GB domestic energy debt sells for to debt
purchasers, and how that and near-zero recovery after write-off feed provisioning, CLV and
pricing"). Sources fetched 2026-10-08 and read as text with `pdftotext`. The session had no
web-search budget left, so only documents reachable by known URL were read; FCA material,
Cabot/Encore and Intrum filings were **not reached**.*

### 9.1 What has been published about the price

| Source | What it counts | Price, pence per GBP of face value |
|---|---|---|
| Lowell Group, *Year-end report 2013* | All portfolios bought May 2004 - Sep 2013: "an aggregate face value of approximately £11.0 billion, having invested £597 million at an average price paid of 5.4 pence per pound sterling". Unsecured, low-balance consumer debt, all sectors. The same report records first purchases "from both utilities and insurance companies" in 2013 | **5.4p** [H] |
| Arrow Global Group plc, *Annual Report 2017* | Portfolios bought in 2017 "with a face value of £2.4 billion for a purchase price of £223.9 million"; "40.7% related to secured accounts"; UK and continental Europe. Its business-model page lists utilities among the asset classes, and it bought Parr Credit, a servicer "diversified into small ticket utilities and telecoms" | **9.3p** [D, 223.9 / 2,400], mixed secured and unsecured, so an upper bound for unsecured consumer debt |
| Centrica, *ARA 2017*, Note 17 | GBP 5m "in respect of the sale of debt that had been written off in prior years" | **Price not given (GAP)**. The face value sold is not disclosed |
| Ofgem, *DRS policy update working paper*, Aug 2025, ¶5.1, ¶5.18-5.20, Tables 0-2, 0-3 | Not a sale. Ofgem's valuation of crisis-era debt it would have suppliers write off: "the real value of the debt is lower than the face value … as suppliers have recognised through provisioning". A weighted provisioning rate of "approximately 75%" gives a gross value of 25p; net of a 5% customer contribution, reimbursement of **20%**. A hybrid option with a 56.7% provisioning floor caps reimbursement at "~38%" | **20-25p**, regulator's value of debt still held (mostly live, much on plans), not a market price [H] |
| Ofgem, *DRS Impact Assessment*, 6 Nov 2025, fn 6 and ¶3.16 | "The average cost for collecting debt is 3 pence per £1 of debt and arrears" (2024 debt administration cost). Funding = write-off × (1 - average provisioning rate) + admin + interest | **3p** to collect, per GBP [H] |

**What is established.** Unsecured consumer debt sold to a purchaser fetched about **5p in the
pound** on average over 2004-2013 across sectors (Lowell), and under **10p** for a 2017 mixed
book including secured loans (Arrow). Written-off energy debt is sold (Centrica 2017). Ofgem values
crisis-era energy debt still on suppliers' books at about **a quarter** of face.

**GAP.**
1. **No published price for GB domestic energy debt sold to a purchaser**, by year, by age, or for
   live against closed accounts.
2. Whether energy debt sells above or below the all-sector average. Small balances and no security
   point below; a known address and a regulated collection history could point above. Neither is
   evidenced.
3. What share of written-off energy debt is sold rather than kept with a DCA. Centrica's
   recoveries (section 3.2) mix the two after 2017.

### 9.2 How a low sale price and near-zero post-write-off recovery enter the three uses [D]

Everything below is derived from section 1's definitions, IFRS 9 5.5.17 and the figures in 9.1 and
section 3. Each step says what each number counts.

**Provisioning (expected loss).** For a closed account, the lifetime ECL is the face value less the
present value of what will still be collected: in-house, by a DCA, or by sale. A sale at *s* pence
is one probability-weighted outcome under 5.5.17(a), and the last one.
- Centrica's final-bill coverage over 90 days, 75.5-89.6% (2019-2025), implies 10-25p of expected
  collection on that balance. That is above any sale price in 9.1, which is consistent: most of
  what is collected comes before the debt is old enough to sell.
- Recoveries after write-off of **4.6p** pooled (2017-2025) and sale prices of **5-9p** mean the
  provision must already be about **90-95%** [D, 1 minus 5-9p] when a balance is written off, or
  the write-off itself costs money in the year. A model that writes off at the final bill's due
  date (the world's `WRITE_OFF_DATE_CONVENTION`) and then credits 12p of sale proceeds books the
  loss too early and the recovery too high.

**Forward CLV (expected margin net of loss).** The expected credit loss on a customer's future
billing is, per account-year: P(a balance is left unpaid at exit) x E(that balance) x (1 - the
share of it ever collected). The evidence puts the last factor near **0.75-0.90 of an exit balance**
(the final-bill coverage band), and near **0.95** of anything that reaches write-off. So:
- a likely leaver's final balance should enter CLV at **10-25p** in the pound, not at face value
  and not at the 60-75p that `company/finance/debt_collection.py`'s docstring claims (section 5.1);
- the sale route adds at most about **5-9p** on the written-off part, and only after a long delay,
  so discounting (IFRS 9 5.5.17(b); Ofgem's 12.2% a year) takes a further share of it;
- collection costs about **3p per GBP** (Ofgem 2025), so net of cost the post-write-off leg is near
  zero. That is the "near-zero" in the brief, now with its parts named.

**Pricing (the cap as a ceiling).** Ofgem's debt allowance is built from suppliers' P&L charge,
which already nets "write-offs and recoveries" (App. 2 decision §3.14, Option A.2; section 2.3).
So sale proceeds and post-write-off recoveries are **already inside** the allowance; a supplier
cannot price them a second time. For a capped tariff, the allowance (GBP 71 per dual-fuel customer
from July 2025, covering bad debt, administration and working capital, section 3.3) is a
**ceiling** on the bad-debt cost recoverable through price. A supplier whose book loses more (more
standard credit, more leavers with balances) carries the difference; one that loses less keeps it.
The cap's true-up corrects the industry average, not one supplier's position (DRS working paper
¶5.3). A better collection or sale price therefore improves the supplier's margin against the cap;
it does not lower the cap.

### 9.3 What our code does with it

- `simulation/arrears_engine.py` l.191: `DEBT_SALE_HAIRCUT_PCT = 0.12`, "proceeds as % of face value
  when sold", commented "illustrative". It is **above both published purchase prices** (5.4p
  all-sector; 9.3p for a book 41% secured) and is applied to debt the world has written off at the
  final bill's due date. World code; not changed here. It is now comparable with the new toggle
  `q3_debt_sale_price_share_of_face` (default `null`, low 0.054, high 0.093).
- `company/finance/debt_collection.py`'s "60-75p/GBP" remains contradicted (section 5.1); 9.1 adds
  that even the purchase market pays an order of magnitude less.
- `company/analytics/forward_clv.py` still omits expected credit loss (section 5.6, B11). Section
  9.2 gives the parts it needs; all are company observables or published rates.

**Toggles.** `q3_post_write_off_recovery_share` **stands** at 0.05 (0.02-0.086): the sale prices in
9.1 (5.4p, 9.3p) bracket it and are consistent with Centrica's 4.6p pooled recovery. One new toggle,
`q3_debt_sale_price_share_of_face`, with `default: null` because no energy-specific price is
published.

---

## Sources

All fetched 2026-10-06 and read from the text layer with `pdftotext`, unless stated.

- **Centrica plc, *Annual Report and Accounts 2025*.**
  <https://www.centrica.com/media/ckfb0qxj/annual-report-and-accounts-2025-untagged.pdf>
  Note 17 (pp. 171-176); Audit and Risk Committee report ("Credit provisions"); Independent
  auditor's report (key audit matter on billed debt provision); Strategic report (Retail).
- **Centrica plc, *Annual Report and Accounts* 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023,
  2024**, archive copies at `https://www.annualreports.com/HostedData/AnnualReportArchive/c/LSE_CNA_<year>.pdf`
  (the published reports as filed). Note 17 in each; Audit and Risk Committee reports 2020-2024;
  2024 Strategic Report (British Gas Energy).
- **IFRS 9 *Financial Instruments*** as in Commission Regulation (EU) 2016/2067,
  <https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R2067>: 5.4.4, 5.5.15,
  5.5.17, B5.5.35, B5.5.37, B5.5.52; IFRS 7 35F(e) (same regulation).
- **Ofgem, *Decision - Appendix 2: Debt-related costs*, May 2025.**
  <https://www.ofgem.gov.uk/sites/default/files/2025-05/Appendix-2-Decision-Debt-related-costs.pdf>
  §2.2-2.6, §2.19-2.22, §3.14, §3.18-3.19, §4.7, §4.18, §4.29-4.33, §5.12-5.13, §7.13.
- **Companies House statutory accounts (scanned images, read from page images):** Octopus Energy
  Limited (09263424), Annual Report and Financial Statements FY2023 (Note 13) and FY2024 (Note 3.1,
  Note 14); OVO Energy Ltd (06890795), year ended 31 December 2024 (Notes 3, 4, 5, 22, Strategic
  Report); E.ON Next Energy Limited (03782443), year ended 31 December 2024 (Notes 2, 5, 18,
  auditor's report). <https://find-and-update.company-information.service.gov.uk/>
- **SSE plc, *Annual Report* 2017, 2019, 2020**, archive copies at
  `https://www.annualreports.com/HostedData/AnnualReportArchive/S/LSE_SSE_<year>.pdf` (2020 file
  name carries a suffix): KPI tables (Retail / SSE Energy Services), Note A6.2.
- **Added 2026-10-08 (section 9), fetched that day, `pdftotext`:**
  - Lowell Group, *2013 annual financial results*:
    <https://www.lowell.com/hubfs/lowell-group-2013-annual-financial-results.pdf>
  - Arrow Global Group plc, *Annual Report and Accounts 2017* (archive copy):
    <https://www.annualreports.com/HostedData/AnnualReportArchive/a/LSE_ARW.L_2017.pdf>
    (the 2018 and 2019 reports were read and give no comparable face-value-to-price line).
  - Ofgem, *Debt Relief Scheme (DRS): Policy update working paper*, August 2025, section 5:
    <https://www.ofgem.gov.uk/sites/default/files/2025-08/DRS-working-paper-final.pdf>
  - Ofgem, *Impact Assessment – Debt Relief Scheme*, 6 November 2025, ¶1.9, ¶3.4, ¶3.16, fn 6:
    <https://www.ofgem.gov.uk/sites/default/files/2025-11/Debt_Relief_Scheme_Impact_Assessment.pdf>
- **Re-cited, not re-fetched this pass:** Ofgem App. 2 consultation Dec 2024 (Table 2.1); Ofgem
  decision overview May 2025 (§2.9); Ofgem DRS working paper Aug 2025 (§5.20, the 75% blended
  provisioning rate) and impact assessment Nov 2025 (§3.10); Lowell Group year-end report 2013;
  all via `debt_and_collections.md`, `dd_failure_basis_and_live_arrears_provision_rates.md` and
  `practitioner_questions_as_assumption_toggles.md`.

---

## 10. 2026-10-11 pass — the Minimum Capital Requirement and Customer Credit Balance ringfencing (Ofgem, 2022-2025), and why "credits and debits net out across the portfolio" is not quite true

*Knowledge pass for the director's personal-payment-plan design ("credit risk sets how far a
balance may drift from zero... across the portfolio, credits and debits net out; cash and risk are
managed there, within Ofgem's capital rules"). Written into THIS file, not `company_debt_management.md`,
because the subject is the supplier's own balance sheet and regulatory capital, which is where this
file already treats provisioning and the price-cap allowance — the same "what a supplier holds and
owes" frame. Read at source: Ofgem's *Operational Capability and Financial Responsibility
Principles* guidance, Nov 2025 edition (sites/default/files/2025-11/...), which sets out SLC 4A, 4B
and 4D and quotes the decision timeline directly; retrieved and `pdftotext`'d in full this pass.*

### Rules (ESTABLISHED, cited)

**The three licence conditions.** SLC 4A is the Operational Capability Principle. SLC 4B is the
Financial Responsibility Principle (FRP) — "enforceable overarching rules" requiring a licensee to
manage risk, be well-capitalised, and withstand "severe but plausible" shocks. SLC 4D is "Protecting
Domestic Customer Credit Balances" — the clause under which Ofgem can direct CCB ringfencing.
[H, guidance §1.1-§1.2]

**The decision timeline** (guidance §2.1, a table, read verbatim):

| Modification | Decided | In force |
|---|---|---|
| FRP/OCP: sufficient control of material/economic assets | 26 Aug 2022 | 21 Oct 2022 |
| FRP: Trigger Point framework + Annual Adequacy Self-Assessment (from the *Strengthening Financial Resilience* consultation) | 5 Apr 2023 | 1 Jun 2023 |
| FRP: the common Minimum Capital Requirement (compliance by March 2025) + the power to direct CCB ringfencing | 26 Jul 2023 | 20 Sep 2023 |

So "Ofgem's 2023 financial resilience decisions" is, precisely, the **26 July 2023** decision — the
Minimum Capital Requirement and the CCB ringfencing power both originate there, with suppliers given
to **31 March 2025** to comply with the capital levels themselves. [H]

**The Minimum Capital Requirement, in the published numbers (SLC 4B.16-4B.18; guidance §3.38-3.45):**
- **Capital Floor**, from 31 March 2025: a domestic licensee's Adjusted Net Assets (ANA) must not
  fall below the Floor *at any time*; doing so is a licence breach with a 7-day notification duty.
  The guidance states the obligation but this pass did not reach a stated £ value for the Floor
  itself distinct from the Target — see GAP 1.
- **Capital Target**, from 31 March 2025: **£115 Adjusted Net Assets per domestic dual-fuel
  customer — i.e. £57.50 per domestic electricity customer and £57.50 per domestic gas customer**
  (guidance §3.40, quoting SLC 4B.16 directly). Below Target but above Floor is the "Intermediate
  Position": not a breach, but the licensee must follow default Transition Controls until Ofgem
  accepts a Capitalisation Plan (§3.41, §3.59-3.67).
- Applies to new entrants from day one of trading (§3.42): a growing new entrant is expected to
  enter *above* the Target, not build up to it.
- ANA is Net Assets less intangibles plus permitted Alternative Sources of Capital; Ofgem's stated
  preference is equity (§3.46).

**The Cash Coverage Trigger — the one that bears directly on the PPP design (§3.33, §4.2(a)):**
a licensee must notify Ofgem if its **cash in the bank falls below 20% of the value of its GROSS
Domestic Customer Credit Balances, net of unbilled consumption, owed to FIXED DIRECT DEBIT
customers (based on the average across the month).** Two things in that sentence matter and are
easy to misread:
- **"Gross", and scoped to fixed-DD customers' credit balances only** — not the supplier's whole
  book, and not net of what customers in debit owe. A debit balance on a high-risk account does
  **not** reduce the Gross CCB figure that the 20% test is computed against.
- **"Net of unbilled consumption"** reduces the CCB by energy already used but not yet invoiced —
  not by other customers' arrears.

**The CCB ringfencing direction mechanism (SLC 4D; guidance §4.1-§4.10):**
- **Triggers** (§4.2): (a) cash < 20% of the Gross CCB test above; (b) the licensee is below, or at
  Material risk of being below, the Capital Target; or (c) Material risk that (a) will fail within
  12 months.
- **Process**: notice of intent to direct → the licensee gets ≥7 days to make representations →
  Ofgem applies a **Consumer Interest test** (Resilience, Prices, Quality & Standards, Low-Cost
  Transition to Net Zero, §4.7) → direction issued or not.
- **The Adjustment Percentage** (the share of CCBs the licensee must ringfence into a Credit Balance
  Support Arrangement) defaults to **100% unless Ofgem decides that would not be in the Consumer
  Interest**, in which case a lower percentage is directed (§4.9).
- Ofgem does **not** expect to direct ringfencing in every case that trips a trigger (§4.3) — the
  triggers are notification/engagement points, not an automatic sanction.

**RO ringfencing is a separate, earlier mechanism**, not CCB ringfencing: `/guidance/ringfencing-ro-receipts`
covers Renewables Obligation payment protection and was not read in depth this pass — the existing
repo note (`ofgem_regulation.md`, "RO Credit Cover Mechanism... from Q3 2023") is consistent with
what this pass found but was not independently re-verified against its own primary source.

### A figure conflict to flag, not to fix here

`docs/market_research/ofgem_regulation.md` (outside this task's scope to edit) states the Capital
Floor as **"£0 net assets per dual-fuel customer equiv"** and the Capital Target as **"£130 net
assets per dual-fuel customer (£65 per single-fuel)."** The primary-source guidance read this pass
states the Capital Target as **£115 ANA per dual-fuel customer (£57.50 per fuel)**, cited directly
to SLC 4B.16. These are not the same number. [confidence: H on the £115/£57.50 figure, since it is
Ofgem's own Nov 2025 guidance quoting the licence paragraph number directly; the £130/£65 figure's
source was not found in this pass and may be an earlier consultation-stage proposal, a different
measurement basis, or an error — **this is a finding to raise, not a value to silently overwrite**,
since this file's scope does not extend to editing `ofgem_regulation.md`.]

### GAPs

1. **The Capital Floor's own £ value was not pinned down.** The guidance states the obligation
   (ANA must never go negative relative to the Floor) but this pass did not locate an explicit
   positive figure for the Floor distinct from "not below it" — it may simply be £0 ANA, consistent
   with the repo's existing (possibly otherwise-wrong) note, but that specific point needs its own
   check against the underlying 26 July 2023 decision letter, not just the guidance document.
2. **The RO ringfencing mechanism's own terms (deadline, % held, enforcement) were not re-verified
   at source this pass.**
3. **No published figure for how many/which suppliers have actually been directed to ringfence CCBs**,
   or at what Adjustment Percentage, was looked for this pass.

### What this means for a risk-based personal payment plan

- **"Credits and debits net out across the portfolio" is true for the supplier's own accounting
  balance sheet, and NOT true for the Cash Coverage Trigger.** The 20% test is computed against
  **gross** CCBs owed to fixed-DD customers; a book of high-risk debit accounts does not offset a
  book of low-risk credit accounts for that specific regulatory test. A PPP design that deliberately
  widens the credit side for low-risk customers (smoothing, prompt refunds held back as a buffer,
  no catch-up shocks) **increases the Gross CCB figure the 20% test is measured against**, even
  while the high-risk side is kept near zero. This is the single most load-bearing correction this
  pass makes to the framing in the brief: the portfolio nets for cash management purposes, but the
  *regulatory* trigger does not net, and widening one side of the book moves the company toward (not
  away from) a notification threshold and, beyond that, a possible ringfencing direction.
- **Lawful, within that:** holding bigger credit balances for low-risk customers is not itself
  forbidden — Ofgem's framework is a notify-and-engage regime (§4.3-§4.4) with a Consumer Interest
  test before any direction, not a hard cap. The design question is whether the company's cash
  coverage and capital position stay comfortably clear of the 20%/Capital Target triggers as the
  book's credit side grows, which is a treasury-sizing question for the company, not a licence
  prohibition.
- **Not established either way:** whether a ringfencing direction, if issued, would be computed
  against the SAME portfolio-wide Gross CCB figure or could be scoped to the specific risk tier
  that caused the trigger. The guidance's definitions (§4.2) are written at the whole-book level;
  nothing read this pass suggests a tier-level carve-out exists.

## Capital target: the conflict settled (2026-10-11)

*Follow-up pass on the figure conflict flagged in section 10. Primary sources read in full this pass
(downloaded and `pdftotext`'d): the decision itself, the consolidated licence, and the CMA appeal.*

**Verdict: £115 / £57.50 is right. £130 / £65 is the CONSULTED figure that the decision cut. The
Capital Floor is £0. ESTABLISHED.**

1. **The decision.** Ofgem, *Decision: Strengthening Financial Resilience - Minimum Capital
   Requirement and Ringfencing CCBs by Direction*, published **26 July 2023**,
   https://www.ofgem.gov.uk/sites/default/files/2023-07/FRC%20Decision%20doc%20-%20July%202023.pdf
   - "Our decisions" box: *"The Capital Floor will be £0 Adjusted Net Assets per dual fuel customer
     equivalent and the Capital Target will be £115 per domestic dual fuel equivalent customer (i.e.
     £57.50 per domestic electricity customer and £57.50 per domestic gas customer)."*
   - §1.1 records what was CONSULTED (5 Apr-5 May 2023): *"a Capital Floor of £0 Adjusted Net Assets
     per customer from 31 March 2025 and ... a Capital Target equivalent to £130 Adjusted Net Assets
     per dual fuel customer equivalent (i.e., £65 per domestic gas customer and £65 per domestic
     electricity customer)"*. §1.2: £130 was itself cut from a £145 figure derived from 5th-percentile
     historical EBIT losses.
   - §1.28: *"We have therefore decided that the Capital Target should be set at £115."* §1.36: *"The
     total target level has been reduced from the consulted £130 to £115 in recognition that the
     common risks across differing business models may be overestimated in this average loss."*
   - §1.8: £0 is "not to say that £0 is a sufficient level of capital or the level we expect".
   - So the repo's £130/£65 is the April 2023 consultation number, not the rule.

2. **The licence text.** Electricity Supply Standard Licence Conditions, "Consolidated to 1 August
   2025" (Ofgem's URL `sites/default/files/2025-08/Electricity-Supply-Standard-Consolidated-Licence-Conditions.pdf`
   now 301-redirects to a landing page; read via the Wayback copy of 30 Jul 2026,
   http://web.archive.org/web/20260730084410/https://www.ofgem.gov.uk/sites/default/files/2025-08/Electricity-Supply-Standard-Consolidated-Licence-Conditions.pdf).
   - SLC 4B.16: *"If the licensee supplies to Domestic Premises, with effect from 31 March 2025, the
     licensee's Adjusted Net Assets must not be below the Capital Floor."*
   - SLC 4B.17: notify the Authority "not more than 7 days" after becoming aware ANA is below, or at
     Material risk of being below, the Capital Floor.
   - SLC 4B.18: between Floor and Target is the "Intermediate Position": notify within 7 days; give 28
     days' notice of any Non-essential Payment; follow Transition Controls until a Capitalisation Plan
     is approved (4B.20), then follow that plan.
   - Definitions (SLC 4B): *"'Capital Floor' means licensee Adjusted Net Assets of £0 per Domestic
     Customer."* *"'Capital Target' means licensee Adjusted Net Assets of £57.50 per Domestic
     Customer."* The licence is per fuel, so per electricity-licence customer. £57.50 x 2 fuels = the
     £115 dual-fuel figure. (So the earlier pass's "SLC 4B.16 = £115" was right on the number and a
     little loose on the clause: 4B.16 sets the Floor obligation, and the £ values are in the
     definitions.)

3. **Timetable.** Decided 26 Jul 2023. Licence modifications in force 20 Sep 2023 (Nov 2025 guidance
   §2.1, section 10 above). The Floor and Target both bind **from 31 March 2025**. The first Annual
   Adequacy Self-Assessment had to show how each would be met by that date (decision §3.40). Ofgem had
   to be told in writing "no later than 8 weeks ahead of 31 March 2025" (decision, around l.1760 of the
   text). New entrants must meet them from day one (guidance §3.42).

4. **Did it change later? No.**
   - Utilita appealed the Capital Target to the CMA on three grounds: objective, level, and
     proportionality. The CMA *Final Determination, Financial Resilience Appeal 2023*, **19 January
     2024**, §7.2: *"we do not allow the appeal. Accordingly, we confirm the Decision."*
     https://assets.publishing.service.gov.uk/media/65afc1c770218e000fb41f88/Final_Determination_AMENDS_pdfa.pdf ;
     case page https://www.gov.uk/cma-cases/financial-resilience-appeal-2023
   - The July 2023 decision has no indexation clause: a grep for index/inflation/CPI found none. The
     licence definition is still a flat £57.50 in the Aug 2025 consolidation. The Nov 2025 guidance
     §3.40 still quotes £115 (section 10).
   - Ofgem gave OVO more time to reach the Target (Energy Voice, 10 Nov 2025,
     https://www.energyvoice.com/renewables-energy-transition/grid-retail/583720/ofgem-gives-ovo-reprieve-with-capital-target-extension/).
     That is a firm-specific Capitalisation Plan timing agreed "case-by-case". The level stays "£115
     adjusted net assets per dual fuel equivalent customer". [secondary press, M]
   - Decision §1.3 reserves a re-consultation if retail reforms change common risks. None was found
     this pass. NOT ESTABLISHED that one has happened since the Aug 2025 consolidation. The 2026
     consolidated text was not reachable: the Ofgem URL redirects and the EPR is bot-blocked.

**What is wrong in `docs/market_research/ofgem_regulation.md` (origin copy), for correction beside
the claim:**
- l.38: `| Capital target | **£130 net assets per dual-fuel customer** (£65 per single-fuel) | Below target: must have credible capitalisation plan |`
  should be **£115 Adjusted Net Assets per dual-fuel customer (£57.50 per fuel)**. £130/£65 was the
  April 2023 consultation proposal.
- l.56: "...if per-customer equity falls below £130 (plan required) or £0 (breach)." should read £115.
- l.135: `| Capital target (self-assessment) | £130 net assets / dual-fuel customer |` should be £115.
- l.37 (Floor £0, 7-day notification) is right. "net assets" should be "Adjusted Net Assets" (Net
  Assets less intangibles plus permitted Alternative Sources of Capital).

---

## An expected-loss provision from a forward cash forecast -- rules, practice, GAPs, the build's choices (2026-10-11)

*Knowledge pass for the director's instruction of 2026-10-11 ("the provision, as expected loss per
customer rolled up to the book, replacing the flat assumption"; "measure ... provision accuracy against
held-back outcomes"), before the first piece of the cash-forecast engine is built
(`docs/staging/SEAT_PROPOSAL_A_PERSONAL_PAYMENT_PLAN_AND_DEBT_AS_A_NEXT_BEST_ACTION_DESIGNED_AS_ONE_2026-10-11.md`
§9b). IFRS 9 re-read at source this pass: Commission Regulation (EU) 2016/2067, EUR-Lex CELEX
32016R2067, HTML text fetched 2026-10-11. Sections 2.1-2.2 above stand; this adds what they did not
quote and what follows for a cash-forecast build.*

### Rules (ESTABLISHED, quoted at source)

1. **A credit loss IS a cash-flow shortfall.** Appendix A: *"credit loss: The difference between all
   contractual cash flows that are due to an entity in accordance with the contract and all the cash
   flows that the entity expects to receive (ie all cash shortfalls), discounted at the original
   effective interest rate"*. B5.5.28: *"Expected credit losses are a probability-weighted estimate of
   credit losses (ie the present value of all cash shortfalls) over the expected life of the financial
   instrument ... a credit loss arises even if the entity expects to be paid in full but later than
   when contractually due."* So a provision computed as *the balance owed today less the cash the
   supplier expects to receive against it* is the standard's own definition, not an analogy to it. The
   age-band matrix (B5.5.35) is a **practical expedient** for that quantity.
2. **Lifetime, for trade receivables.** 5.5.15 (simplified approach, quoted in 2.1); Appendix A:
   *"lifetime expected credit losses: The expected credit losses that result from all possible default
   events over the expected life of a financial instrument."* For an energy receivable the life is
   short (bill to cash, or bill to write-off), so a twelve-month forecast covers most of it.
3. **Probability-weighted, not worst case, and simple models are allowed.** B5.5.42: the estimate must
   be *"unbiased and probability-weighted ... In practice, this may not need to be a complex analysis
   ... the average credit losses of a large group of financial instruments with shared risk
   characteristics may be a reasonable estimate of the probability-weighted amount."*
4. **Discounting.** B5.5.44: ECL *"shall be discounted to the reporting date ... using the effective
   interest rate determined at initial recognition or an approximation thereof."* A trade receivable
   with no significant financing component carries no contractual interest; what rate approximates its
   EIR is **not stated in the standard (GAP for us)**. Practice for short receivables is not to discount;
   **NOT ESTABLISHED from a published supplier note** -- Centrica's Note 17 does not mention it.
5. **Forward-looking, from the entity's own history.** 5.5.17(c) and B5.5.52 (quoted in 2.1): history
   is "an important anchor", adjusted for current conditions and forecasts, and *"directionally
   consistent with ... payment status"*.
6. **Scope: today's receivable only.** The loss allowance is held against recognised financial assets
   and contract assets (Appendix A, *loss allowance*). **Bills not yet issued are not in it.** The
   expected loss on NEXT year's billing is a pricing and forward-value quantity (section 4.2), not a
   provision. A cash forecast that runs twelve months forward therefore serves two different
   quantities, and they must not be added: (a) the provision = expected shortfall on the balance owed at
   the forecast date; (b) the expected loss on the bills the forecast expects to issue. This build
   computes (a).

### How GB suppliers do it (practice)

- **Centrica (Note 17, 2018-2025):** a provision matrix by customer group (*"the nature of the
  customer, the payment method selected"*), live or final, and age of the OLDEST unpaid invoice, rates
  from *"historical loss experience"* and recalculated from *"historical cash collection"* (2025
  auditor), plus a judgemental macroeconomic overlay; *"internal ratings based on a customer's payment
  history"* also enter (sections 2.2, 3.1). That is a matrix expedient with a payment-history input, not
  a per-customer cash forecast.
- **2025: the model changed** (an Ensek model replacing SAP), and the auditor estimated *"an expected
  profile of the recovery"* from 2024-2025 collection patterns (section 2.2) -- a recovery-curve
  (cash-collection) frame, which is what a forward cash forecast is.
- **No GB supplier publishes a per-customer cash-forecast provision, its roll rates or its cure rates
  (GAP, unchanged from section 4.1).** Roll-rate matrices built from a lender's own monthly ageing are
  ordinary consumer-credit practice; no published source confirms their use in GB energy (practitioner
  question, section 4.1).

### GAPs this build carries rather than fills

| GAP | What the build does instead |
|---|---|
| Published GB monthly roll / cure rates by payment method | learns them from the company's own book, point in time; until a cell has observations, it shrinks to the book's pooled rate; with no observation anywhere it returns None ("cannot tell"), not a number |
| Whether a rolling balance's cash is allocated oldest-first for provisioning (the ledger's FIFO) or a DD in-course balance is provisioned on its own instalment schedule | FIFO, the ledger's own convention (`company/billing/arrears_engine.fifo_unpaid_bills`); **practitioner question for the director** |
| The close-to-write-off period | the write-off point is a horizon from the forecast date (12 months), inside Centrica's stated *"six to twelve months from the issuance of a final bill"* default range (`prov_final_bill_default_months`, 6-12) |
| Recovery after an account closes, before the book has seen any | prior = 1 - final-bill >90-day coverage (2025: 1 - 0.878 = 0.122, `prov_coverage_final_bill_over_90d`, range 0.104-0.245); replaced by the book's own observed post-close recovery once it has one |
| The EIR for discounting | not discounted, a named simplification inside a twelve-month horizon |
| A forward-looking macroeconomic overlay | none; `prov_forward_looking_overlay_share` (0-0.134) is the toggle a later step reads |

### The build's choices (company side; the build follows in its own commit)

1. **Monthly grid, twelve months forward** from each forecast date.
2. **Expected bill** per month from the company's own billed history: the trailing twelve months' bills
   where a year exists (their level and their monthly shape, so the account's own last-year shape), else
   the bills so far scaled to a year on equal monthly weights, a named simplification until the
   consumption forecast of the forecast finding (one forecast per property, rates in force and forward)
   lands and replaces it.
3. **Expected payment** = amount due x P(paid), where amount due is the account's recent instalment (a
   direct debit) or the previous month's bill (pay on receipt), and P(paid) is a monthly **roll-rate**
   probability learned from the company's own book: P(an account pays in month m+1 | its payment
   method on its own register, and its track record = consecutive months without a payment, 0 / 1 / 2 /
   3+), with a separate learned P(the account closes). A month counts as paid when cash received is at
   least half the account's median monthly bill (a named threshold).
4. **Loss given default is not a parameter**: it is what the forecast's expected cash leaves unpaid.
   After an account closes, recovery is the learned post-close share (prior as in the GAP table).
5. **The provision** = the probability-weighted expected unpaid part of the balance owed at the forecast
   date (FIFO), at the write-off point, rolled up to the book.
6. **Graded, not used.** The run's provision is not switched; the engine is graded beside the flat age
   bands of `company/finance/bad_debt_provision.py` against the held-back realised shortfall over the
   next 12 and 24 months, a measurement the company never sees.

## One payment truth: the world's losses come from the households' own payments (2026-10-12)

**2026-10-12, the world lane, on the coordinator's finding of the same day.** A world correction,
not new evidence: no new source was needed, because the domain rules the change uses are already
on this project's pages. It is recorded here because it decides which bills the world writes off.

**The defect.** The run drew whether a household paid a bill twice, from two models that never
met. The payment triad (`background/live_payment_triad.py`) is the run's declared canonical payment
truth; every household mechanism acts on it (agreed and broken plans, pauses, lower payments,
early-contact payments, mandate cancellations, re-presented and later-settled bills). The arrears
engine (`simulation/arrears_engine._resolve_bills`) drew its own outcomes, by a different
substream, and its balance rule held "arrangement paydown" and re-presentation as None. So the bad
debt the P&L books came from different households' failures than the days-behind the supplier
saw, a re-presented DD the household paid was still written off at close, and a kept plan reduced
no write-off. A debt engine graded on bad debt would be graded against losses its own actions
could not reach.

**The correction (`simulation/world_payment_truth.py`, switch `UNIFIED`).**

| Choice | Rule | Basis |
|---|---|---|
| Whether and when a bill was paid | the triad's record for that leg and month; the engine draws only where the triad has none (counted, published) | one truth by construction: the triad is what the household mechanisms act on |
| How much a bill was | the issued bill's amount (`bill_assembly`), unchanged | the bill is the supplier's document; only the paying is the household's |
| What a later settlement repays | the issued amount of the bill it settled | the triad settles a whole bill |
| What a plan instalment repays | its share of the plan's debt (instalment over debt) times the issued amounts of the bills the plan covered; a broken plan repays only what was paid before it broke | the plan's debt is those bills; the scale is the issued bills' |
| Which arrears a repayment discharges | the oldest outstanding bill on the same fuel's contract first | Clayton's Case, the running-account default the company ledger already uses (`account_hierarchy_payment_allocation.md` s.1) |
| The limitation clock | a repayment restarts it | Limitation Act 1980 s.29(5): a payment by the debtor acknowledges the debt, as the engine's own payments already do |

**Shipped off, and why that is said plainly.** Unifying cannot leave the shipped book unchanged:
the engine's failure draws are replaced by the triad's, and failed bills the household repaid stop
being written off. So the switch ships off (the book is byte-identical) and the change it makes is
measured on 40 founders and recorded in the freeze record as a world correction. Making it the
shipped default is the seat's decision, because controls elsewhere pin today's book.

**What it still leaves (GAPs and named limits):** the rails' collection book
(`dd_collection_book.py`) keeps its own outcomes, matched to the engine's draw, so the rails do not
yet follow the unified truth; a mover's final bill keeps the engine's B7 exit; the stayer provision
leg (off) does not net repayments; no prepayment repayment exists because no meter is changed for
debt in the run.

**Payment channel and income, tenure, vulnerability (re-checked 2026-10-12).** The English Housing
Survey 2021-22 energy annex tables (chapters 1-4, downloaded and read as data) carry no payment-
method table. DESNZ, *Annual fuel poverty statistics report 2025*, s.3.4: households paying for
electricity by prepayment meter had a 22.3% fuel-poverty rate (standard credit 18.5%, direct debit
8.8%) and the lowest median income, GBP 18,500. The world already conditions fuel poverty on the
channel at exactly those rates (`household_segments.FUEL_POVERTY_RATE_BY_CHANNEL`). A channel-by-
tenure or channel-by-income-distribution crosstab, which a coupling of the run's payment stress to
the channel would need, was not reached: it stays the named GAP, with the Consumer Impacts survey
tables and the EHS household-level energy tables as the next places to look.

## Fidelity check after one payment truth (2026-10-12)

**The question, defined first.** Does the corrected world's realised bad debt sit where the
published record puts it? Two quantities, kept apart because they count different things:
(1) the *write-off flow*: GBP written off in a period over GBP billed in it (the world's
`BAD_DEBT_BASIS` is write-offs only; its stayer provision leg is off); (2) the *arrears stock*:
accounts with a bill unpaid more than 91 days at a quarter end over accounts billed
(`tools/grade_world_debt_against_ofgem.py`).

| Quantity | Published anchor | What the anchor counts | World before (engine draw) | World after (one truth) |
|---|---|---|---|---|
| Write-offs / residential revenue | Centrica UK & Ireland residential, 2021-2025: written off GBP 58m-113m a year against revenue of about GBP 7.6-12.8bn (derived from s.3.2: the charge over its published share of revenue) = **about 0.7-1.0%** (2021 0.76%, 2022 0.84%, 2023 0.88%, 2024 1.04%, 2025 0.67%; derived, UK and Ireland) | one large, standard-credit-heavy supplier; write-offs of closed accounts' debt mostly, after a final bill | 160 founders, budget 0: GBP 1,639 / 588,358 billed residential = **0.28%** (27 cases) | **0.15%** (874.43; 14 cases), 40 founders 0.08% |
| Bad-debt charge / revenue | Centrica residential 1.1-3.1% (2019-2025) | provision movement plus write-offs, less recoveries | not comparable: the world books no provision (leg 4b off) | same |
| Cap allowance per customer | DD GBP 25 (1.4% of the DD cap), standard credit GBP 121 (6.5%), prepayment GBP 10 (0.6%) | bad debt plus debt administration plus working capital, industry average | below the DD allowance's whole share | further below |
| >91-day arrears stock, electricity 2019 | Ofgem arrears plus debt, **5.1%** of accounts (Q4 2019) | stock, accounts per fuel | 400 founders: 4.3-6.1% across captures, MET | **4.4%** (51/1,155 account-quarters, 22 accounts; clustered 2.4-6.8%), **MET**, 0.87x |

**Reading.** The STOCK of unpaid debt matches the record before and after; one truth leaves it in
place (the triad, which the grader reads, was always the truth; only a mover's final bill changed,
and an account that has left is no longer counted). The FLOW written off undershoots the record
by about **5-7x** after the correction (2.5-3.6x before): GBP 874 against an anchor that would put
GBP 4,100-5,900 on the same residential billing. Fewer than twenty write-off cases at 160 founders,
so the factor is wide; the direction is not in doubt. *(Corrected 2026-10-25: the 5-7x was true of
the 12 Oct world only. The same measure reads 0.665% on the 24 Oct book and 0.725% with the
gone-household rule acting; `debt_realism_three_world_fidelity_gaps.md` s.1a, "The 0.15% baseline,
settled".)*

**This is a finding about another part of the world, not a reason to restore the double draw.**
The double draw wrote off bills the households had paid. Candidate causes, ranked by the evidence
on the pages:
1. **A leaver's ordinary arrears are repaid after it has gone at the STAYER's rate.** The triad's
   later settlement (repaid share by method from Centrica's live-balance provisions, re-dated up to
   Ofgem's 22-month window) does not know the account closed. Published final-bill evidence says a
   gone household pays far less: final bills more than 90 days old recover 10-25p in the pound
   (s.3.1), Centrica provides 32-37% on final bills (`home_moves.md` s5.1). Most likely the largest
   part of the gap, because write-offs fall almost wholly on leavers.
2. **No stayer debt is written off inside the window** except at the six-year bar, while a supplier
   writes off long-aged stayer debt too; the world's provision leg that would book its cost is off.
3. **Book mix**: 72% direct debit and mostly LOW stress, against a standard-credit-heavy anchor
   (the cap's SC allowance is 4.6x DD's).

**Not fixed.** The pages say a gone household repays less; they do not say how a closed account's
ordinary arrears, as distinct from its final bill, are repaid after it leaves. Carried as a named
gap, size above, with cause 1 as the next build to weigh (a practitioner question: what share of a
closed account's pre-final-bill arrears is ever recovered, and how late).

## A provision matrix whose loss rates come from the company's own roll rates, and the forward-looking overlay at its two ends (2026-10-14)

*Knowledge pass before the roll-rate build in `company/finance/bad_debt_provision.py`, on the
finding that the crisis bad-debt control had skipped since the run went gzip
(`docs/staging/SEAT_FINDING_THE_CRISIS_BAD_DEBT_CONTROL_HAS_SKIPPED_SINCE_THE_RUN_WENT_GZIP_AND_THE_PUBLISHED_RUN_SHOWS_NO_STEP_UP_2026-10-14.md`).
No new source was fetched: the rules are IFRS 9 as quoted in section 2.1, the practice is Centrica's
Note 17 as quoted in 2.2 and 3.2. This section says what follows from them for a matrix the company
learns from its own book, and what is still GAP.*

### What the simplified approach and the provision matrix require (ESTABLISHED, section 2.1)

- **Lifetime loss from day one, no staging** (5.5.15): every energy receivable carries a lifetime
  expected-loss allowance the day it is billed.
- **A provision matrix is a permitted expedient** (B5.5.35): fixed rates by days past due, from
  *"its historical credit loss experience"*, grouped where loss patterns differ (Centrica groups by
  customer type, payment method and live or final, section 2.2).
- **History is the anchor, adjusted forward** (5.5.17(c), B5.5.52): the rates must reflect *"current
  conditions and ... forecasts of future conditions that did not affect the period on which the
  historical data is based"*, and move *"directionally consistent with ... payment status"*.
- **A write-off is a derecognition** (5.4.4), not a cash recovery: a written-off balance is a loss
  outcome when the rates are learned.

### How loss rates come from the supplier's own roll rates (PRACTICE, partly GAP)

The standard says "historical credit loss experience"; it does not say how a supplier turns its
ledger into a rate per band. Two calculations are ordinary credit-risk practice (section 4.1):
- **Cohort (vintage) loss rate:** of the money in band *b* at a past date, the share still unpaid at
  the write-off point. It needs the whole horizon to have elapsed, so at a December 2022 provision
  date a twelve-month horizon reads only cohorts from 2021 or earlier: **it lags a shock by the
  horizon, by construction.**
- **Roll-rate (flow) chain:** the share of money in age state *k* that is still unpaid one month
  later, in state *k+1*; the loss rate of state *k* is the product of the monthly rolls from *k* to
  the write-off point. Every factor is a one-month observation, so a chain read at December 2022
  is built from rolls observed up to November 2022. **It responds to a shock in about a month for
  the early states, but the late factors are still read from money that entered the late states
  before the shock.**

Centrica's 2025 auditor *"recalculat[ed] management's provision rates based on historical cash
collection"* and *"assessed historical debt collection patterns over 2024 and 2025"* (section 2.2):
a cash-collection frame over a **two-year** window. **No GB supplier publishes its roll rates, cure
rates or the window it learns them over (GAP, unchanged).**

### The forward-looking overlay (ESTABLISHED for one supplier)

The overlay is the judgemental top-up a supplier adds when it believes its matrix, learned from the
past, does not yet reflect what is coming (B5.5.52). Centrica's, from section 3.2, GBP m, with the
share of total credit-loss provision where the page has the total:

| Year-end | Overlay | Total credit-loss provision (Group) | Share | Stated reason |
|---|---|---|---|---|
| 2019 | not disclosed | -- | -- | -- |
| 2020 | 30 | GAP (not on this page) | GAP | COVID-19 |
| 2021 | 30 | GAP | GAP | maintained |
| 2022 | 125 | GAP | GAP | crisis (+95) |
| 2023 | 175 | 1,309 | **13.4%** (derived) | crisis (+50) |
| 2024 | 49 | GAP | GAP | "the initial matrix model starting to more accurately reflect" the same challenges |
| 2025 | 11 | 1,818 | **0.6%** (derived) | run down |

Indicatively, against the **residential** closing provision in 3.2 the overlay would be 7.5% (2020
restated), 7.0%, 22.0%, 20.6%, 5.0% and 0.9% (derived). Those overstate the share, because the
overlay covers billed and unbilled debt across the Group and the residential column does not, so
they are recorded and not used.

**What the record shows about timing:** the overlay was largest in exactly the two years a learned
matrix lags most (2022-2023), and was released as the matrix caught up (2024). That is the
directional consistency B5.5.52 asks for, and it is why an overlay cannot be left out: omitting it
asserts zero, and Centrica's own record says zero was wrong in 2022 (K2).

### GAPs this build carries rather than fills

| GAP | What the build does instead |
|---|---|
| GB roll rates, cure rates and learning windows | learned from the company's own ledger, point in time; window two years (the 2025 auditor's span), a named choice |
| The write-off point for a live balance | twelve months unpaid is the terminal (loss) state: `cash_forecast_provision.HORIZON_MONTHS`, the far end of Centrica's "six to twelve months from the issuance of a final bill"; a named simplification, since a live balance's clock starts at its bill, not at a final bill |
| How a supplier sizes its overlay | **not sized.** It is run at both ends at every date: none (0.0) and the published high, `prov_forward_looking_overlay_share` = 0.134 (Centrica 2023). Never a midpoint, never a picked strength |
| A year-by-year overlay share | not used: four of six years lack the Group total on this page, and Centrica's year-Y overlay is published in year Y+1, so reading it at a December-Y date would be look-ahead |
| Discounting (B5.5.44) | not discounted, as in the cash-forecast build |

### The build's choices (company side; the build follows in its own commit)

1. **States:** each bill's unpaid residual, oldest bill first (the ledger's FIFO), aged in whole
   months from its bill date, 0 to 11; twelve months is terminal.
2. **Rolls are cash-only.** The residual used for learning is reduced by cash and adjustments but
   **not by write-offs**, so a written-off bill rolls on to the terminal state as the loss it is
   (5.4.4), rather than reading as a cure.
3. **Footings:** live direct debit, other live, closed (unbilled for `CLOSED_IF_UNBILLED_DAYS`, the
   convention `default_belief.provision_stock` uses). A footing's roll is shrunk to the pooled roll
   at the same age with `cash_forecast_provision.PRIOR_TRANSITIONS` of weight.
4. **Point in time:** a roll from month-end *s* to *s'* is read only where *s'* is on or before the
   provision date and inside the two-year window. With no observation at an age the money could
   reach, the rate is None with its reason, never a prior dressed as an answer.
5. **The stock** is the ledger's receivable (write-offs derecognised) times the learned loss rate
   for its footing and age, then grossed up so the overlay is its stated share of the total.
6. **Shipped off** (`ROLL_RATE_PROVISION = False`): the run's published provision stays the
   Centrica-rate matrix of `default_belief.provision_stock`. With the switch on, the roll-rate
   stock at both overlay ends is published beside it, with the company's own write-offs to date so
   a charge (closing - opening + written off) can be read off the run.

**What the measurement must answer before the switch is ever turned on:** does the learned matrix
charge 2022's arrears in 2022 (the charge step-up arriving in the year the arrears build, not the
year they are written off), at each overlay end; and how far it sits from the published matrix the
run already holds, which is a real supplier's rates and therefore not this world's.

## When a GB supplier charged and wrote off 2022-era arrears, and which crisis window a control should grade (2026-10-15)

**The question.** The crisis bad-debt validator (`company/compliance/crisis_bad_debt_validator.py`)
graded 2021-22 against 2016-19. Our world's step-up lands in 2023. Is the world's lag wrong, or the
window? The answer is in sections 2.3 and 3.2 above; this section draws it out.

**ESTABLISHED (Centrica, section 3.2; Ofgem, section 2.3 and 3.3):**
- **The charge stepped up in 2022 and peaked in 2023.** UK bad-debt charge as a share of UK energy
  supply revenue: 1.2% (2019), 2.2% (2020), **1.1% (2021, the decade low)**, 2.1% (2022), **2.7%
  published, 2.9% restated (2023, the high)**, then 2.6% (2024, 2025). Residential alone: 3.1% in 2023.
  Ofgem's industry debt-cost series peaked in summer 2023, "well over twice" the year before (App. 2
  decision, May 2025, §2.20), and 2023 showed "record debt-related costs" (§4.7).
- **Write-offs did not step up.** Centrica residential written off: GBP 58m (2021), 93m (2022), 113m
  (2023), 111m (2024), 74m (2025), while revenue roughly doubled. From 2022 the charge ran through
  the provision, not the write-off: charge 2022-25 GBP 1,160m against GBP 391m written off.
- **Write-off timing:** "a period of time" after the final bill (Centrica), and write-off does not end
  collection. 2022 debt was largely still held, provided for and not written off, through 2025.

**Decision.**
1. **The window was wrong. It is now 2022-23.** 2021 is the real trough and sat inside the old window,
   so the old window understated the real step-up (about x1.33 on Centrica's own series, against about
   x2.0 on 2022-23). This is a factual correction to the harness, not a world change. Graded before the
   change on the committed run: P&L accrual x1.02 on the new window (x0.88 on the old), headline x0.57
   (x0.64). Both still fail, so the move was not tuned to pass.
2. **The world's write-off lag is not wrong in itself.** A real supplier's write-offs of 2022 debt land
   in 2023 and later, or not at all. What the real 2022 charge had and ours lacks is the provision
   movement in the year the arrears build. The validator's two bases are write-offs (headline) and
   our P&L accrual. **Grading write-offs against a charge step-up compares two different quantities.**
   The real write-off share fell. So the headline leg's failure is the expected shape, not a defect.
3. **The open gap is the P&L charge's definition.** Ofgem measures bad-debt cost as "Profit and loss
   charge incurred. Costs include write-offs and recoveries, movements in provisions and credit
   balance recognition" (App. 2, §3.14). On our run the company's own Note 17 provision stock moves
   most in 2022 (+GBP 627, against +34 to +317 in 2017-21). A P&L charge built as the change in
   provision plus write-offs, less recoveries, would carry that movement into 2022. This build has
   not been done or measured.

**GAP.** Only one supplier publishes the charge by year on a consistent UK basis. Octopus, OVO and
E.ON Next publish 2023-24 only (section 3.4), so the 2021 trough is one company's evidence. The
2016-18 UK-only ratio is not published, so the baseline rests on 2019 alone. [L]

## When the company writes off its own closed-account debt, and what the recoveries line counts (2026-10-15)

Written before the company's write-off is built (K8). The build makes the company post a
`WRITE_OFF_CREDIT` to its own ledger. Until now nothing did, so a closed account's unpaid final bill
stayed on the books forever at the final-bill rate.

### What the rules and the published practice say (ESTABLISHED, sections 2.1-2.3 and the write-off note)

- **When a write-off is allowed.** IFRS 9 5.4.4: when there is *"no reasonable expectations of
  recovering"* the asset. A write-off is a derecognition event. It uses up provision already made,
  so it costs nothing extra if the provision was adequate.
- **Which debt gets written off.** Centrica: *"Receivables are generally written off only once a
  period of time has elapsed since the final bill"* (2018-2025). So it is closed-account debt. A
  stayer's arrears are written off only by an event: a scheme, redress, or the statute bar
  (`how_a_gb_supplier_decides_to_write_off_a_failed_payment.md` (c)). No supplier publishes a
  voluntary write-off of a live, still-billed account.
- **Collection continues after write-off.** Centrica: GBP 105m of 2025's GBP 135m written off was
  still under enforcement (section 1).
- **The charge.** It is the movement in provision, plus write-offs, less recoveries (Ofgem App. 2,
  May 2025, para 3.14). Centrica's recoveries were 4.6% of its write-offs, pooled 2017-2025 (section
  3.2). The one recovery it describes is a sale of written-off debt, and its Note 17 footnote keeps
  recoveries out of the charge it reports.

### GAPs this build carries rather than fills

- **The clock from final bill to write-off is NOT PUBLISHED** (C4 in the 2026-09-27 write-off
  design; Ofgem App. 2 Dec 2024 §2.22, *"how long they chase up bad debt before writing it off"*).
  Re-searched 2026-10-15: nothing new. The 12-month write-offs Ofgem reported in 2026 come from the
  back-billing rule (the supplier was at fault). That is a different write-off and does not give
  this clock.
- **Bounds.** The lower bound comes from the default definition. Centrica's ranges from 60 days past
  due to *"six to twelve months from the issuance of a final bill"*, and a write-off follows default.
  The upper bound is the six-year statute bar (Limitation Act 1980 s.5).
- **Recoveries after write-off: rate not established for any supplier's own collection.** Centrica's
  4.6% is mostly debt-sale proceeds.

### The build's choices (company side)

1. **Only a closed account's balance is written off.** "Closed" means the company's own reading: no
   bill in `CLOSED_IF_UNBILLED_DAYS` (62). Live arrears are never written off on a clock. Their cost
   is the provision.
2. **The clock is a labelled CONVENTION: 365 days after the final bill.** That is the far end of
   Centrica's published default range, and the range runs from 182 days to six years. It is a
   convention and not an estimate, so it is declared as one. **Why the choice is cheap (measured on
   the committed run, 2026-10-15):** closed debt over 90 days old is already provisioned at 87.8%.
   Writing it off moves the charge by only the other 12.2% of its face value. The year-end
   final-bill receivable never exceeds GBP 1,723 in that run, so for any clock in the range the
   write-off moves the decade's charge by a few hundred pounds, on about GBP 2.2m of revenue.
3. **The write-off is dated the day the company sweeps its book.** Each month the company sweeps
   every account whose final bill is at least the clock old. The amount is the balance unpaid that
   day, under the FIFO walk the provision uses. Reason: `uneconomic_to_pursue`, with the final-bill
   date in the note.
4. **Recoveries are counted, not assumed.** Cash the company receives on an account after writing
   it off is a recovery, up to the amount written off. It is published beside the write-offs as
   `recovered_to_date_gbp`, and the IFRS 9 basis subtracts its movement. If the world never pays a
   final bill late, the line reads 0 and the run says so. It is not an estimated rate.

**What this does not fix, said here so the build is not read as fixing it.** The company's charge
is about a tenth of the real level. That is because the company's receivable is small and young:
its year-end final-bill debt is at most about 0.5% of revenue, and live pay-on-receipt debt over 90
days at most about 0.2%. At Octopus the gross receivable is 44% covered, against about 16% here.
The 2026-10-12 fidelity check puts the cause in the world: the world writes off a fifth to a
seventh of what a large supplier does per pound billed. A write-off cannot create a loss the world
never produced.

## How the company's write-off reaches the account page (2026-11-10)

Written before the page posts the desk's write-off (K8). The section above builds the write-off on
the company's ledger. This one says how it shows on the account page and in `balance_gbp`.

**What is established.** A write-off is an accounting derecognition (IFRS 9 5.4.4). It does not
release the debt in law, and collection may continue (Centrica: GBP 105m of 2025's GBP 135m written
off was still under enforcement, above). **GAP:** no published source says whether a GB supplier's
customer statement shows a written-off balance as owed or as closed. The page's existing convention
(`tools/generate_payment_ledger_data.py` docstring) is that a write-off closes the line on the
statement. This build keeps that convention, and the convention is a question for a practitioner.

**The design's choices.**
1. **One event, one posting.** The desk writes off the account; the engine's per-invoice
   `WRITTEN_OFF` dated the same day is the same event. The page posts the desk's figure less what it
   already wrote off that day, never both. **Amended the same day**, once the 28 accounts with an
   unposted excess were traced: "the same day" was too narrow. The engine dates each fuel leg's
   write-off a year after **that leg's** final bill. The desk dates the account's write-off a year
   after the **account's** last bill. On a dual-fuel account those are days apart, and they are still
   one closing event (SYN-2016-285: 41.95 on 31 Mar 2019 and 41.95 on 4 Apr 2019). So the page nets
   every engine write-off dated after the account's last bill and on or before the desk's day, each
   one once. No source is needed for this. It is the same debt, and posting it twice would write off
   money nobody owes. **GAP, not chosen here:** which date is right for the account. One account is
   one debt (SLC 27.16 treats the account as one balance), which points to the account's date. The
   page keeps both dates as each side made them.
2. **The split across fuel legs.** It is made once, in the ledger generator, where both legs are in
   hand. The share goes to the legs that owe on the day, largest debit first, each up to what it
   owes. The page and the statement walk post the stored share.
3. **When the desk and the page disagree on the amount.** If the desk wrote off less than the page
   shows owed, the rest stays owed on the page, because that is what the company did. If it wrote
   off more, the excess is not posted, because it would print a credit the household never held.
   The excess is listed in the ledger's `desk_write_off_unposted`. Either way the disagreement is a
   defect in one of the two figures, and the page shows it rather than resolving it.
4. **Money the household paid is money in, whether or not a case opened.** (Added the same day,
   once the 49 accounts where the desk wrote off less were traced.) The first defect found was on the
   page, not the desk. A returned level collection that the household later settled opened no
   arrears case. The page shows a repayment only as a case stage, so it dropped the money, and the
   balance stayed above the desk's (PROS-2016-0117: GBP 30.00 settled on 6 Nov 2017). This is the
   same rule as a part payment on a failed collection: the payment record carries it and the page
   posts it. **Established:** a payment received reduces the balance (SLC 27.16 treats the account
   as one balance). Nothing here needs a practitioner.
5. **A repayment is posted at the cash that crossed, once.** (Added 2026-11-10, written before
   the change was measured.) The world's payment truth records what each household sent, and when.
   The page posts every repayment at that cash, on the day it was received. It does so whatever case,
   return or paid bill the walk applied it to, and never twice. **Established:** a level direct-debit
   customer is asked the level amount, not the bill: "a level direct debit is collected monthly at a
   set amount, whatever that month's bill is" (`payments_and_direct_debit_2026-10-25.md`, "What a level
   direct debit must be"). So the settlement of a
   returned level collection is the level amount, whatever the month's bill was. Money paid above
   what is owed is credit on the account (SLC 27.16). The world's walk credits that cash, and keeps
   what finds nothing owed as credit. A later level collection does not use that credit, because the
   household paid that collection in full. So it waits for a later debt, or for the refund when the
   account closes. **Choice:** where several repayments arrive on one day they are posted as one line
   per payment record. The day, not the instalment, is what the household's bank statement shows.

## Early warning in the forward-cash-forecast provision: which signals move P(paid) before the age band, and by how much (2026-10-21)

*The second slice of the payment-and-debt engine, §9c of the 2026-10-11 seat proposal. The build is
`company/finance/cash_forecast_provision.py`, the section above's first slice. Its control is
`tests/company/finance/test_the_early_warning_signals_move_the_provision.py`.*

### What the rules require (ESTABLISHED, already quoted on this page)

- **The estimate must use what the entity knows now.** IFRS 9 5.5.17(c) and B5.5.52 (rule 5 in the
  section above): history is the anchor, adjusted for current conditions, and *"directionally
  consistent with ... payment status"*. A returned direct debit or a missed due date is a change in
  payment status that the company holds on the day it arrives. A provision that ignores it until the
  bill is 91 days old fails the "current conditions" leg. It does not fail the arithmetic.
- **A shortfall is a shortfall whenever it is learned** (B5.5.28, rule 1). The signal moves the
  expected cash. It does not move the definition of loss.

### What is published on each signal's lift (the evidence)

| Signal (§9c) | Arrives | Published P(default or cure) given the signal | Source |
|---|---|---|---|
| 1. A cancelled mandate (ADDACS 0/1) | the working day after the bank inputs it | **NOT ESTABLISHED** | `dd_failure_basis_and_live_arrears_provision_rates.md` §6 |
| 2. ARUDD code 0, "refer to payer" | about S+3 to S+4 | **NOT ESTABLISHED**: no published P(default given a first code 0) | same, §2 and §6 |
| 3. A re-presentation returned code 0 again | inside one month of the original | **NOT ESTABLISHED**: cure share vendor-only (22% Jellyfish SME; up to 70% a ceiling) | same, §3 |
| 4. A missed manual payment | its due date | **NOT ESTABLISHED** for GB domestic energy | none found |

No row has a published figure. So none is typed in. **Each lift is learned from the company's own
book**, the way `company/pricing/default_belief.py` learns default by method and arrears state. The
learned quantity is P(pays / misses / closes in the monthly step a reading applies the signal to |
payment method, signal, that step's lag from the month the signal is about), counted from accounts
in missed state 0 at that step's start (choice 6, amended 2026-10-21). Each cell is shrunk to the book's pooled outcome
after that signal across methods (`PRIOR_TRANSITIONS`). **A signal the book has never resolved is a
GAP**: the account's provision is None with that reason, and the book total is None. It is never
filled with a prior. The vendor cure figures above are not used. They are SME or a ceiling, and
using them would be a picked number.

### The build's choices (company side)

1. **Signals 2-4 only.** Signal 1's whole value is that it arrives *before* a collection fails. The
   world does not yet produce that. A household's cancellation reaches the company as an ARUDD 1 on
   the next collection, with an ADDACS a day behind it (`simulation/payment_seam_adapter.py`,
   `MandateNotificationStream`; `simulation/dd_shock_response.py`). Atom `W2_41` (a household cancels
   its mandate as its own act, seen the way Bacs tells it) is at level 0. A reader for an advice that
   never leads would add no lead time, so it waits for `W2_41`.
2. **Only code 0 is about money, and only code 0 is read.** The code is the real ARUDD code the seam
   carries (`interface/contracts/payment_observable_seam.py::arudd_reason_code_for`, read through `payment_observation_consumer.is_refer_to_payer`). Codes 1, 2, 3
   and the unsourced categories are administration, the company's own errors, a death or a departure
   (§6 implication 3). They are never pooled into a "DD failure" signal. The control parametrises
   over every other category.
3. **Signal 3 is "a second code 0 on the same mandate inside one month of the first collection"**
   (the Bacs re-presentation window, §3). This company does not yet re-present
   (`company/billing/dd_collections_desk.py`, PB8). On its book, then, a second return is next
   month's collection. That always follows a missed month, so by choice 5 the signal is never read
   there. It becomes readable when the company re-presents inside the month.
   **Corrected 2026-10-21, graded on a run:** not always. A household that settles last month's
   returned collection on the same 28th this month's is returned has a paid month, so it is in
   state 0 and signal 3 is read (105 account-dates on the default run's book).
4. **A missed manual payment** means: on a bill billed on a method other than direct debit, less than
   half the bill (`PAID_MONTH_SHARE_OF_MEDIAN_BILL`, the chain's own threshold) arrived between the
   bill and its due date (`PAYMENT_TERMS_DAYS`, 14), while the account owed money. "The bill is
   unpaid by FIFO on its due date" was tried first and rejected when its numbers were printed. It
   fires every month on a household that fell one bill behind and pays every bill since.
5. **A signal is read only while the account's missed-month state is 0.** It is early warning only
   while the track record does not yet carry it. After a missed month, the roll-rate chain has it.
   Reading the signal as well would count one miss twice, and it would apply a cell learned mostly
   on fresh misses to chronic debtors. **The chain is learned beside the signals, never with them
   taken out.** The first draft took signalled months out of the chain. Printed at the fixture, that
   stripped the bad history from missed states 1-3, and a fresh code 0 then provisioned at *less*
   than no signal.
6. **The signal sets the first monthly step only, and is learned on that same step, from the same
   population.** *(Amended 2026-10-21, the build's fix for D1 and its answer to D2.)* A signal now
   carries the month it is ABOUT: the returned collection's value date, or the missed bill's due
   date. A forecast reads it only if it arrived in the 31 days to the forecast date
   (`SIGNAL_WINDOW_DAYS`) and the forecast's first step is that month (lag 0, a read inside it) or
   the month after (lag 1). The book learns each lag on exactly that step, from accounts in missed
   state 0 at the step's START, which is the reading's own guard (choice 5) at the reading's own
   position. A lag-1 cell is never pooled with a lag-0 cell (`SIGNAL_LAGS`, a named
   simplification: lag 2 and later are the chain's). Later steps run on the chain.
   - **Why the lag is keyed rather than fixed at "the next month".** In the run's world every
     collection is on the 28th and every read is a month-end or a 15th, so every read there is lag
     1. A supplier collecting on a household-chosen date (real GB practice) and reading inside the
     month is lag 0, and for that read the failed month IS the step being forecast. One cell for
     both is the original defect from the other side.
   - **The original label, kept beside its correction (graded 2026-10-21 on a run):** the step
     learned was the one the signal arrived in, while the reading applied it to the next month.
     With every collection on the 28th, the learned outcome was mostly the failed collection
     itself: P(miss | DD, code 0) was 80% as built and 18% when learned on the next month. As
     built, the on arm's error was about twice the off arm's.
   - **D2: the guard stays on the chain's missed state, not on the FIFO age of the oldest unpaid
     bill.** A household one collection behind that pays every month is in state 0 (31% of code-0
     months on the run's book: cash for an older bill made the month "paid"). A FIFO-age guard
     would be a second definition of "behind" beside the chain's, read at the forecast date and
     learned on a population the chain does not use. With learning guarded at the step's start,
     the lag-1 cell is learned on exactly the households the month-end reading applies it to,
     these ones included, so whatever they do is what the cell says. The household whose returned
     month left it unpaid is in state 1 at the month-end: the chain carries it and the signal is
     neither read nor learned at lag 1. **GAP:** whether a FIFO-age guard would forecast better is
     untested; it is a one-variable arm on the same capture if a caller ever wires the switch.
7. **Point in time**: a return is dated when the company observed it, not by its collection's value
   date.
8. **Off by default.** The signals reach the provision only when a caller passes `signals_of`. The
   module has no production caller: the run's provision is the age-band stock in
   `company/pricing/default_belief.py`, and this engine is graded beside it (choice 6 of the first
   slice). So no queued arm's book can move. A `DecisionPolicy` field would have no reader. The
   switch is the argument.

**Printed at the fixture (2026-10-21), as a sanity check, not evidence about the world:** a
direct-debit account 16 days into a bill whose collection came back code 0 provisions GBP 21.54 of
GBP 60 owed, against GBP 0.56 with the signals off. A manual payer past a missed due date provisions
GBP 40.39 against GBP 0.65 (both unchanged by the choice-6 fix: that fixture reads at lag 0). A code 1 return moves nothing. Accounts with no signal are unchanged to
the penny.

### Graded on the default run's book (2026-10-21)

One run at `cda47a346`, read off and on at 37 quarter-ends and 113 fifteenths, against each account's
realised 12-month shortfall. **Not worth wiring anywhere on this book.** Where a signal is read, the
on arm's mean absolute error is 3.75 against the off arm's 1.70 at quarter-ends, and 6.12 against 3.51
mid-month. With the label of choice 6 corrected it is 1.86 against 1.70 and 3.68 against 3.51: about
neutral. The chain alone is already near the realised shortfall (GBP 773 provisioned against GBP 725
lost mid-month). This world's code-0 households mostly settle the returned amount a month or two
later, and its bad debt runs 5-7x low (`553d7c855`), so this says nothing about real GB signals. Grade: `docs/staging/done/SEAT_FINDING_THE_EARLY_WARNING_DOUBLES_THE_PROVISIONS_ERROR_BECAUSE_IT_LEARNS_THE_FAILED_MONTH_AS_THE_SIGNALS_OUTCOME_2026-10-21.md`.

**Re-graded with choice 6 amended (2026-10-21, same capture, pre-registered).** On the account-dates
every arm reads (120 quarter-end, 415 mid-month), MAE is off 1.81 / 3.52, as built 3.89 / 6.13,
fixed 1.95 / 3.73. The worst book-total move is 0.7% / 1.1%, against 10.4% / 11.1% as built. The
lag-1 cell learns P(miss | DD, code 0) = 22% (19 of 87), and the failed month, lag 0, 84%. The
early warning is now honest about what it predicts, and on this book it predicts slightly worse
than the chain alone. It stays off. Grade: `docs/staging/records/SEAT_PREREG_THE_EARLY_WARNING_LEARNED_ON_THE_STEP_IT_IS_READ_FOR_2026-10-21.md`.

### GAPs this build carries rather than fills

| GAP | What the build does instead |
|---|---|
| P(default) given a first code 0, a second code 0, a missed manual payment | learned from the book; None until the book has resolved one |
| P(default) given an ADDACS cancellation | not read; waits for `W2_41` |
| The cure share of a plain Bacs re-presentation on domestic energy | the company does not re-present, so it is not needed yet |
| Whether a supplier's provision reads payment status inside the month or only at month-end | read on the forecast date; a month-end read already has the miss in the chain. **Corrected 2026-10-21:** for 31% of code-0 months it does not (cash for an older bill made the month "paid"); choice 6 now learns those households at lag 1, on the month the reading applies the signal to |

## The expected loss on new billing, kept apart from the release of earlier provision (2026-10-22)

**Why this section.** The retention-netting pair (`df9792c57`) found `default_belief` reading a
negative expected loss on three thin cells (GOOD -0.0083; POOR -0.0046 and -0.0053). One
account-year's observation was the year's whole bad-debt CHARGE: closing provision less opening
provision plus write-offs. A cell of accounts that start the year in arrears and pay it down books
a negative charge, and with one account-year of prior weight a thin cell crosses zero. A realised
charge can be negative, but a forward expected loss on next year's bill cannot.

### What the rules and published practice say (ESTABLISHED, quoted at source above)

- **The charge mixes two things, and Ofgem names both.** *"the bad debt charge includes both
  provisions in relation to current consumption and changes to provisions made in relation to
  previous consumption. As provisions are refined over time, the bad debt charge in any period does
  not necessarily reflect expected costs in relation to consumption in that period"* (Appendix 2,
  May 2025, §4.29; section 2.3). A downward correction (*"high provisions in 2023, leading to a
  subsequent downward correction in 2024"*) is the second component, and it is negative.
- **A matrix supplier does not separate them in its accounts.** Centrica: *"any reduction in
  provision is reflected in a reduced charge for the relevant period, rather than in separately
  identifiable reversals of previous provisions"*, *"due to the large number of individual
  receivables and the matrix approach employed"* (section 2.2). That is a statement about the
  REPORTED charge, and about why a portfolio matrix cannot split it, not a statement that the split
  does not exist.
- **The price is a rate on new billing.** Section 4.2: the expected loss on a customer's next year
  is *"a charge rate (flow) from the matrix applied to what that customer is expected to owe, not
  the coverage of today's balance"*. Ofgem's allowance is set per customer on consumption in the
  cap period (§5.12: *"provisioning rates at the time of billing"*).
- **The cohort view is ordinary practice** (section on the provision matrix, 2026-10-14): the loss
  on money billed in a period is read off that money, by vintage.

### What the company can read (discovery)

The company's provision is per BILL: `fifo_unpaid_bills` returns each unpaid bill with its date,
and `_provision` rates each one at its own age. So at any reading the company knows which part of
its provision sits on bills issued in the year being observed and which on earlier bills. A
write-off is a credit that FIFO applies to the oldest unpaid bill, so it too splits by the bills it
cleared. **The split is readable from company data, so no floor is needed.** A floor at 0 would
hide the defect rather than remove it, and it would still let a release drag a cell's positive
rate towards zero.

### The build's choices (company side, `company/pricing/default_belief.py`)

1. **One account-year's learned loss is the provision on THAT YEAR's bills plus the write-offs FIFO
   applied to them, read by vintage.** It is a sum of non-negative terms, so it cannot be negative.
2. **Each later resolution of the account re-reads every earlier year**, and a reading that moved
   is kept as a revision. The belief takes each year's latest reading known before the decision.
   So a release lowers the reading of the year whose provision is released, and never shows up as
   a gain on another year's billing.
3. **Why not split one year-end reading into "this year's bills" and "earlier bills"?** It was
   drafted that way first and printed wrong before it shipped. FIFO moves a rolling balance onto
   the newest bills every year. A household that owes the same GBP 200 for five years would then be
   charged it five times as new loss, and released four times on the side the belief never reads.
   That double-counts exactly the debtors. Read by vintage, last year's reading falls to zero as its
   bills are paid, and an account's latest readings sum to the old telescoped charge (its provision
   now, plus write-offs). Nothing is lost or counted twice
   (`test_the_latest_readings_sum_to_the_telescoped_charge`).
4. **No floor.** The split is readable from company data, so a floor at 0 would hide the defect,
   not remove it.
5. **The invariant is a class rule** (`domain_invariants.EXPECTED_LOSS_BELIEF_WITHIN_ZERO_AND_ONE`).
   It is refused where the belief is built (`default_belief`) and where it reaches a price
   (`value_based_renewal`), whatever built it.

### GAPs this build carries rather than fills

| GAP | What the build does instead |
|---|---|
| Whether a supplier's pricing rate is read by vintage, or off the reported charge that nets releases in | Not published. Read by vintage, because a release is not a cost or a gain of the next year's consumption (§4.29) |
| A year is re-read only when a later year of the same account resolves, so the newest year carries its year-end reading. A pay-on-receipt bill inside its terms then carries the 4.5% under-30-day rate (DD: 0%) until the next anniversary | Not corrected: re-reading on every decision date would cost a ledger walk per account per renewal. Its size is printed with the before/after table |

## Sizing the forward-looking overlay from what a supplier held in 2022 (2026-10-24)

*Knowledge pass before the overlay build in `company/finance/bad_debt_provision.py`, on the crisis
bad-debt finding as 6dcea614d split it: the 2022 step in the published charge is Centrica's
macroeconomic overlay (+GBP 95m on a GBP 234m charge, section 3.2), not formed debt, so the step is
the company's question. No new source was fetched. The overlay by year is in "The forward-looking
overlay" above, and IFRS 9 B5.5.52 is quoted in section 2.1. Neither is re-derived here. The EBSS
work this leans on is aa4bf9525 (K8: how the GBP 400 reached each payment route) and d8129f3f6 (the
credit nets into both of the world's amount paths).*

### What a supplier actually held, inside 2022

| Signal | What it is, and when it was known | Published? | Read by the build? |
|---|---|---|---|
| **The announced cap level** | Ofgem published each window before it began: Feb 2022 for April (+54%), Aug 2022 for October, then the Government's EPG replaced the October level from 1 Oct 2022 at the household's side. The level in force on a provision date is always known on that date. | ESTABLISHED: the windows are in the regulation commons (`ofgem_default_tariff_cap_windows.json`), with EPG levels | **Yes**, the in-force window on the date, net of EPG, from `company/pricing/ofgem_price_cap.get_cap_unit_rate_for_date` |
| **Its own DD re-sets** | The supplier's own instalment reviews, which move with the cap. Ofgem pressed suppliers in 2022 to set direct debits fairly as prices rose. | Practice. No supplier publishes a re-set series, and no lift from a DD rise to non-payment is published (GAP) | No. A re-set is the company's own response to the same cap, so reading both counts one shock twice |
| **Arrears per account** | The supplier's own book. Ofgem's series (`debt_and_collections.md` §2.1, Q4): +18% 2020, +17% 2021, **+14% 2022**, +27% 2023, +24% 2024. Heads were flat across 2022. | ESTABLISHED for the market. Each supplier's own series is private | No, not in this build. The matrix already reads the book's arrears. Arrears per account is the signal that held Centrica's overlay up through 2023 while prices fell, and it is the named next step (GAP below) |
| **The EBSS credit passed on** | GBP 400 per domestic electricity account, Oct 2022 to Mar 2023, known from the scheme's announcement (aa4bf9525) | ESTABLISHED | No. The world already nets the credit from what households owe (d8129f3f6). The matrix sees it through the arrears it lowers, and netting it again here would count the relief twice |

### How an overlay is sized from those signals

**The rule says what it must do, not how big it is.** B5.5.52: historical rates are adjusted for
current conditions and forecasts that did not affect the period the history comes from, and the
adjustment moves "directionally consistent" with the signals. Centrica's narrative ties its overlay
to "increasing energy prices and cost of living", but **no GB supplier publishes the method or the
function from a signal to an overlay (GAP)**. The record has one usable pattern (section 3.2): the
overlay was largest when prices had just stepped and the matrix had not yet seen the loss
(2022-23), and it was released as the matrix caught up (2024).

**What a supplier could compute at each year end, on one consistent definition.** Take the cap
unit rates in force on 31 December, net of EPG and weighted at Ofgem's typical consumption
(2,700 kWh electricity, 11,500 kWh gas). Divide by the same quantity a year earlier:

| 31 Dec | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|
| ratio to a year earlier | none (no cap in 2018) | 0.89 | 1.27 | **2.04** | 0.73 | 0.90 |

The ratio is unit rates only. Standing charges also rose (electricity about 25p to 46p a day by
late 2022), but they are not in the commons artefact. That is a named simplification, and it errs
low in 2022.

### The build's choices (company side; the build follows in its own commit)

1. **Shape: linear in the rise, zero when prices did not rise.** The overlay share of the total
   provision is `high x max(0, R - 1) / (R_2022 - 1)`, capped at `high`. Two points fix it: no
   overlay in a year whose cap did not rise, which is when the history the matrix reads already
   holds conditions at least as hard, and the published high at the crisis year end. This is a stated
   belief, not a fit. It is the simplest monotone line through the two points B5.5.52 and the record
   support.
2. **Size: the published high, 0.134** (Centrica 2023, Group, the one year with a Group
   denominator), already `OVERLAY_SHARE_ENDS["published_high"]`. **This is look-ahead in size and
   is labelled as such:** Centrica's year-Y overlay is published in year Y+1, and the 2022 Group
   share is GAP. When and how strongly the overlay fires comes only from in-year observables. How big
   it is at full strength is borrowed from the record. A larger provision lowers every margin, so the
   borrowing errs against the thesis (F11).
3. **The anchor ratio** is the same quantity, read off the same commons table on 31 Dec 2022 (2.04).
   It is not a free parameter. The table can produce it on that date, and the company is never
   handed the future.
4. **Pre-cap dates have no ratio.** The overlay is then zero, with the reason recorded on the stock
   ("no published cap a year earlier"). Before 2019 there is no published level to read.
5. **Where it sits:** on the provision stock the run publishes (`company_provision`), grossed up so
   the overlay is its stated share of the total. The matrix-only stock is kept beside it, so a single
   run's ledger grades both arms. Default off: `DecisionPolicy.provision_crisis_overlay`.

### What this predicts before any run (arithmetic, then the uncertain part)

The overlay is a reading after the run. It changes no world input and no company decision, so its
effect on any run is the stock times `share / (1 - share)`. On the run committed at d909b6933
(stocks GBP 601 at end-2021 and GBP 1,126 at end-2022, revenue GBP 354k in 2022), the overlay adds
about GBP 22 to end-2021 and GBP 174 to end-2022, and releases the GBP 174 in 2023. **So it moves the
2022 charge and not the pooled 2022-23 crisis window**, because the price signal is back under 1 by
end-2023. Centrica held its overlay through 2023 on arrears, and that is the signal this build
does not read yet.

### GAPs this build carries rather than fills

| GAP | What the build does instead |
|---|---|
| How any GB supplier maps signals to an overlay | A stated linear belief through two points, choice 1 |
| Centrica's 2022 Group overlay share | The 2023 Group share, 0.134, borrowed and labelled look-ahead |
| The overlay's dependence on arrears per account (Centrica 2023: prices falling, overlay up GBP 50m) | Not read. The next section, "The arrears-per-account signal", sizes it on the record before any build |
| Standing charges in the cap ratio | Unit rates only, which errs low in 2022 |
| A lift from a DD re-set to non-payment | Not read (it double-counts the cap) |

## The arrears-per-account signal: what it would add to the overlay, and what it cannot explain (2026-10-24)

*Knowledge pass before any arrears term is built into `company/finance/bad_debt_provision.py`. The
cap-only overlay above predicts (its prediction 4) that it cannot move the validator's pooled
2022-23 window, because the price signal is back under 1 by end-2023. Centrica held its overlay up
through 2023 as prices fell. This section asks whether arrears per account is what held it up, read
on the record that is already on this page. No new source was fetched. The Ofgem series is
`debt_and_collections.md` §2.1. Centrica's overlay and coverage are §3.2 above.*

### What the signal is, said before it is differenced

**Arrears per indebted account**: the total owed with no repayment plan and more than 91 days old,
divided by the number of accounts owing it. That is Ofgem's definition of "arrears", per fuel
account, and its average-arrears chart is exactly this quantity. It is not debt on a repayment plan,
which Ofgem publishes separately and which barely moved (GBP 425 to 529 to 678 over 2021-23). It is
not total receivables over accounts, which mixes in every live account that is up to date. Its
growth splits into two experiences that need different remedies: **more households falling behind**
(heads) and **the ones behind falling further behind** (intensity). The record says 2022-24 was
intensity (§2.1, "intensity, not incidence").

### The record, year end on year end (derived from the two tables, printed before this was written)

| Q4 of | Avg elec arrears GBP | Change on a year earlier | Arrears heads, change | Centrica overlay GBP m | Centrica coverage of UK receivables |
|---|---|---|---|---|---|
| 2019 | 654 | +11.0% | +7.1% | not disclosed | 28% |
| 2020 | 774 | +18.3% | +1.1% | 30 (COVID) | 34% |
| 2021 | 905 | +16.9% | +10.6% | 30 | 29% |
| 2022 | 1,028 | +13.6% | +0.4% | 125 | 26% |
| 2023 | 1,303 | **+26.8%** | +29.1% | **175** | 34% |
| 2024 | 1,617 | **+24.1%** | +4.0% | **49** | 38% |
| 2025 | 1,773 | +9.6% | +9.7% | 11 | 38% |

The pre-COVID baseline growth (2017-2019 mean) is +4.8% a year.

**What it shows.**
- **2022: the arrears signal is weak, and the overlay step is the price.** Intensity rose 13.6%,
  below 2020 and 2021, and heads were flat. Ofgem attributes the end-2022 dip in heads to EBSS and EPG
  (§2.1), so it is policy, not cure. A supplier reading its own book at end-2022 saw no arrears
  shock. The cap overlay above is the only one of the two signals that fires there.
- **2023: the arrears signal is what holds the overlay up.** It is the steepest year on the record,
  +26.8%, while the cap ratio is 0.73. This is the year the cap-only overlay releases in full, and
  the year Centrica added GBP 50m.
- **2020-21: the arrears signal fires, and so did Centrica.** It booked GBP 30m for COVID in 2020
  and held it through 2021. That is about 7% of the residential column's closing stock (30 / 432 and
  30 / 426, derived). The denominators are not like for like: 2020 is Group-wide, and the overlay
  covers billed and unbilled debt. So this is indicative only.
- **2024: the arrears signal does NOT explain the release.** Intensity was still +24.1%, but Centrica
  ran its overlay down from 175 to 49 as its coverage rose from 34% to 38%. The overlay was released
  because the matrix had caught up: the 2022-23 losses were now in the loss rates. Arrears had not
  turned. **No published source states this mechanism (GAP).** It is the reading that fits both
  columns, and it is what B5.5.52 implies: the overlay adjusts for what the history does not yet
  hold.

### What a linear arrears term would produce, at the overlay's own scale

The term is the same shape as the cap term, `0.134 x max(0, g - 0.048) / (g_2023 - 0.048)`, capped at
0.134, where `g` is the year-on-year change in arrears per indebted account. It is printed here
against the market series, as an illustration only. The company would read its own book:

| 31 Dec | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| arrears term | 0.038 | 0.083 | 0.074 | 0.054 | **0.134** | **0.118** | 0.029 |
| cap term (above) | none | 0 | 0.035 | **0.134** | 0 | 0 | — |
| max of the two | 0.038 | 0.083 | 0.074 | 0.134 | 0.134 | 0.118 | 0.029 |

So `max(cap, arrears)` puts the step in 2022 and holds it through 2023, which is the record. It fires
about 7-8% in 2020-21, which matches Centrica's COVID overlay to the stated caution. **But it holds
0.118 at end-2024, where Centrica held about a quarter of its peak.** That errs toward a larger
provision, which is against the thesis (F11). So it is the safe direction, and it is named rather
than tuned away.

### What it predicts for the pooled 2022-23 window (arithmetic, before any run)

The pooled charge moves by the change in overlay between end-2021 and end-2023. With the cap term
alone that change is `-0.0362 x S21`, so the cap-only overlay cannot pass (prediction 4 above).
With `max(cap, arrears)` it is `0.1547 x S23 - 0.0799 x S21`, where `S` is the matrix stock. That is
positive whenever S23 > 0.52 x S21, so the pooled window rises. **Whether it rises enough is not
arithmetic. It depends on whether the company's own book shows a 2023 intensity step at all.** The
crisis finding records that the world's error is 2020-21 and persistence (2026-10-23 section). If
the world's arrears per account do not step in 2023, the arrears term reads near zero there and the
pooled window does not move. In that case the gap is the world's, and no overlay can honestly carry
it.

### The choices a build would make, and which are open

1. **Read the company's own book, not Ofgem's series.** The market series is published a quarter
   late, it is per fuel account across all suppliers, and it is the check, not the input. The
   company's own residuals by account and age (`_residuals`, `_snapshot`) already give it. Inside
   the epistemic wall.
2. **Take the max of the two terms, not the sum.** Both respond to one shock, so summing them counts
   it twice. This is the same reasoning that keeps DD re-sets out of the cap term.
3. **The baseline growth is the company's own pre-crisis book, never the market's 4.8%.** A book
   that is younger than three years has no baseline. The term is then `None`, with the reason, not
   zero (K2).
4. **The release in 2024 is OPEN.** Two honest options: (a) leave it, and the overlay stays high
   through 2024 and errs safe; or (b) scale the arrears term by how far the matrix's own coverage
   still sits below its level at the last overlay peak, which is the mechanism the table fits but no
   source states. (b) is a model of Centrica's judgement fitted to one supplier's two columns, so
   **the recommendation is (a)** until the run shows whether the world produces a 2023 step for it
   to hold.
5. **The size at full strength stays the borrowed 0.134**, labelled look-ahead, as above.

### GAPs

| GAP | What a build does instead |
|---|---|
| How any supplier maps arrears per account to an overlay | The same stated linear belief as the cap term, through baseline and peak |
| The mechanism of the 2024 release (matrix catch-up) | Inferred from coverage 34% to 38%. Not built (choice 4a) |
| Centrica's own arrears per account | The market series stands in, as an illustration only |
| Whether the company's book shows the 2023 intensity step | **Answered (2026-10-26): not at this book size.** The default cast steps at end-2023 and seed 61101 at end-2022. See the next subsection. The term is off |
| The 30-91-day tranche (Energy UK: about GBP 1bn more than Ofgem's 91 days) | Not read. The term uses 91 days, which is Ofgem's definition |

### What two re-drawn casts showed: the 2023 step did not survive (2026-10-26)

The term was built default off, and it was graded against a switch-on rule filed before any arm (the
crisis finding, 2026-10-25). The rule's leg (c) asks for the 2023 step on the company's own book:
end-2023 growth in arrears per indebted account above both the book's 2017-19 baseline and its
end-2022 growth.

| Cast | Indebted accounts, end-2021 / 2022 / 2023 | Growth at end-2022 / 2023 | Baseline | (c) | Year the term drives |
|---|---|---|---|---|---|
| Default book (`e623c3354a`) | 10 / 15 / 33 | -0.11 / **+2.29** | 0.557 | held | end-2023 (`arrears`) |
| Seed 61101 | 13 / 7 / 11 | **+1.88** / +0.17 | 0.943 | **failed** | never: it ties the cap at end-2022 and the tie reads `cap` |

On the second cast the arrears term never binds. `driver` reads `cap` at every year end, and the
on arm equals the cap-only arm. **The step's year belongs to the cast, not to the book.** On 7 to
33 indebted accounts, growth in their average arrears reflects which few accounts cross 91 days in
a given year. A three-year baseline built from the same counts swings from 0.56 to 0.94 between
casts. Ofgem's market series rises steadily (+14% in 2022, +27% in 2023), and a book this small
cannot resolve that against its own noise.

So `provision_arrears_overlay` is off again. The crisis-share gap stays the world's, as this page
says above: the off arms pool 0.99% and 0.69% of revenue, both under the 1% floor. Two consequences
for any later build:

- **A book-read growth signal needs a count floor.** It must be filed before its arm runs, and set
  from how many indebted accounts make a year-on-year growth in their mean distinguishable from
  re-drawing the cast. GAP: no figure is established, and the two casts are not enough to set one.
- **Choice 4's release is moot while the term is off.** It is still a GAP. On the default cast the
  whole overlay was released in 2024, because the term reads growth and the level held at GBP 302.

### The 2022 leg on the 6fe7827ab2 book: no provision method at published sizes can carry it (2026-11-13)

The crisis finding (2026-10-28) handed E6 one build question: the charge steps up in 2023, not in
2022 itself (`test_live_run_output_ifrs9_charge_steps_up_in_2022_itself`, strict xfail). The cap
term is a reading after the run, so both arms were graded on the published book without a run. The
charge is the validator's own `_ifrs9_charge_series`, as a % of revenue:

| Arm | 2016-19 pooled | 2018 | 2021 | **2022** | 2023 | 2022-23 pooled |
|---|---|---|---|---|---|---|
| Matrix alone (published) | 1.762 | 2.855 | 0.179 | **0.489** | 0.830 | 0.689 |
| Matrix + cap term (share 0.035 end-2021, 0.134 end-2022, 0 end-2023) | 1.762 | 2.855 | 0.198 | **0.583** | 0.756 | 0.685 |

The cap term at the published high (Centrica's 13.4%) lifts 2022 by 0.09 points against a 1.27-point
gap to the 2016-19 base. That closes about 7%, and it lowers the pooled crisis window. The gap is in
the book, not the method. The end-2022 matrix stock is GBP 2,926, against GBP 9,783 at end-2018. The
world's book carries less 2022 debt than its 2018 debt, so any provision that reads the book reads
that. An overlay large enough to pass would be a number chosen to pass, which is the shape K2 forbids.

*Correction (2026-12-12, seat, same book, `company_provision.by_date`): "carries less 2022 debt" is
wrong. The end-2022 receivable is GBP 27,926, the highest year end in the run, against GBP 23,737 at
end-2018. The stock is lower because of what the debt is, not how much there is. The rates are the
same at both dates (Centrica's rows, unchanged). At end-2018, GBP 7,321 of the 9,783 is the final-bill
row: 45 closed accounts, at 88% beyond 90 days. At end-2022 that row holds GBP 305 on 4 accounts. The
2022 debt sits on live accounts. Pay on receipt holds GBP 15,738, 53% of it 30-90 days old at 15.1%,
and live direct debit holds GBP 10,806 at 0%. The live pay-on-receipt provision is about the same at
both dates (2,461 and 2,621), and it trebles from end-2021 (876). So the provision does see the 2022
build. The 2016-19 base it is compared with is a closure wave: GBP 18,261 of write-offs from 2017 to
2020, against 436 in 2022. The trace is in
`docs/staging/SEAT_FINDING_THE_LEDGER_KEEPS_THE_2022_DEBT_ON_LIVE_ACCOUNTS_AND_THE_2018_STOCK_IS_A_CLOSURE_WAVE_2026-12-12.md`.*

**Disposition.** E6's 2022 leg now depends on the world's payment draw reading price
(`W2_38_the_worlds_debt_is_graded_against_ofgems_quarterly_series`;
`WORKER_FINDING_THE_WORLDS_PAYMENT_DRAW_HAS_NO_PRICE_INPUT_*`). The cap term stays off, because
switching it on moves 2022 without passing and makes the pooled window worse. The 2016-19 base
also moved since the 10-28 reading: it was 0.69% on 4ae8da9b0 and is 1.76% here, with 2018 at 2.86%.
Whether that is a cast or a world change is not established here (GAP). It is the first thing to
read when W2_38 moves.

**Which base the strict xfail compares with, and the 2022 step on the live rows (2026-12-12, same
book, read only).** `test_live_run_output_ifrs9_charge_steps_up_in_2022_itself` compares the whole
book's 2022 charge (0.489% of revenue) with the whole book's pooled 2016-19 charge (1.762%). That base
is mostly a closure wave: at end-2018, 75% of the stock is the final-bill row, and 2017-20 wrote off
GBP 18,261. Restricted to the live rows (live pay on receipt + live direct debit; live-row write-offs
are zero by construction, since the company writes off only closed-account and statute-barred debt),
the charge steps up in 2022 itself: 0.405% against 0.300% pooled 2016-19, x1.35; 0.298% for 2017-19;
and above each of 2017-19. That reading is biased towards passing, because a closing account's live
provision moves to the final-bill row and reads as a release, most in the closure-wave years. So the
live-origin step lies between x0.28 (whole book) and x1.35 (live rows), and the flow between the rows
is not in the book's output (GAP). Both sit below the record (2.1% in 2022 against 1.2% in 2019,
x1.75). The xfail is kept on the whole book. Pre-registration and table:
`docs/staging/SEAT_FINDING_E6_THE_2022_STEP_GRADED_ON_THE_LIVE_ROWS_2026-12-12.md`.

## The roll-rate matrix graded against what the book went on to lose, not against its arrears (2026-11-27)

*Correction to the 2026-10-15 grade of the matrix above (`WORKER_FINDING_THE_ROLL_RATE_PROVISION_TRAILS_THE_RUNS_ARREARS_BY_THREE_QUARTERS_2026-10-15.md`).
That grade asked whether the matrix stock rises in the quarter the book's arrears (money more than
30 days unpaid) rise. It found a three-quarter lag and called it a defect. The clock was the wrong
one. IFRS 9 asks for the expected cash shortfall (Appendix A, B5.5.28, quoted above). Arrears that
cure are not a shortfall. The right comparison is the loss the book actually realised on the same
receivable.*

**What was measured.** Run seed 61109 (all_wins, 12 founders, 751184c75). The ledger was pickled
when the run was graded. Held-back realised loss at a quarter end means this: of the money each bill
owed (with write-offs derecognised, as the stock treats them), the part still unpaid in cash 365 days
later. A write-off counts as unpaid. This is an instrument, and the company never reads it. The book
ends on 2025-09-25, so the series stops at 2024Q2. That gives 18 rated quarters, 2020Q1 to 2024Q2.

| Stock | Mean of stock / realised - 1 | Mean absolute error | Worst quarter | Lag to arrears (xcorr) |
|---|---|---|---|---|
| Roll-rate matrix (overlay none) | **-1.5%** | **7.7%** | 0.73 (2023Q2) | 3 |
| Centrica-rate matrix (published) | +56.9% | 56.9% | 2.46 (2023Q1) | 0 |
| Realised loss itself | -- | -- | -- | **4** |

**What it shows.**
- The 2022Q4 arrears doubling (GBP 769 to 1,668) realised **no extra loss**. The realised loss was
  GBP 207.71 on every quarter-end receivable from 2022Q1 to 2023Q1. The matrix said 212.20 at
  2022-12-31. The published stock said 467.23.
- The lag is the outcome's own. The arrears were bigger winter bills at 2022 prices, and they cured
  at the book's usual rate.
- The forward-looking term proposed on 2026-10-15 was tried on the same book: the young-age rolls
  floored at the last 3 or 6 months' rolls. It leaves 2022-12-31 unchanged, because the recent young
  rolls were no higher than the 24-month pool. **A forward-looking term keyed to arrears inflow would
  have charged a loss this book did not take.**
- Both stocks trail the realised loss by one quarter (xcorr 1). Age alone cannot see a household
  about to stop paying on a current bill. That is the early-warning section's question (2026-10-21),
  not the matrix's.

**What it does not show.** One seed and 279 homes, so the realised series moves in steps as single
debtors stop paying. The world's non-payment does not step up with price in 2021-22, so a book that
cures normally through 2022 is partly the world's gap
(`W2_38_the_worlds_debt_is_graded_against_ofgems_quarterly_series`). On a world whose draw does read
price, the young rolls should rise, and the matrix should respond within about a month (section
"How loss rates come from the supplier's own roll rates" above). That is the prediction to grade
when W2_38 publishes such a book.

**Decision.** `ROLL_RATE_PROVISION` stays off. The published stock over-provides on this world. That
lowers margins and errs against our own thesis, which is the safe direction (F11). The control is
re-keyed to the property: the matrix is nearer the held-back loss than the published stock, and the
outcome trails arrears at least as far as the matrix does
(`tests/company/finance/test_the_provision_charges_expected_loss_as_arrears_build.py`).

## Booking the forecast as the charge, behind a switch (2026-12-12)

*Amends "An expected-loss provision from a forward cash forecast" (2026-10-11) with the choices of the
build that lets the forecast be the figure a run books. No new rule is read: the rules quoted in that
section and in s.2.1-2.2 stand. Code: `company.finance.bad_debt_provision.with_forecast_provision`,
switch `FORECAST_PROVISION_CHARGE`, shipped off; read by `PaymentObservationConsumer.provision_stock`.*

**What changes with the switch on.** The stock the run books (`provision_gbp`) is the sum of the
per-account expected loss of the forward cash forecast at that date, early warning off. The charge for
a period is then what it already was, read off two stocks: the movement, plus write-offs less
recoveries (Ofgem App. 2, May 2025, para 3.14; `crisis_bad_debt_validator` `ifrs9_charge`). The
aged-band stock is kept beside it as `aged_band_provision_gbp`, so one ledger grades both. Off, the
stock is byte-identical to before.

**Choices the build makes, and why.**
1. *The forecast replaces the stock, not the charge.* IFRS 9 books the change in the loss allowance
   (5.5.8); a charge computed some other way would not reconcile with the balance sheet.
2. *Early warning stays off.* Its lifts are learned and the book has not yet been shown to resolve
   them (section "Early warning ...", GAPs); the first question is whether the forecast alone moves.
3. *A live account with no method on the register is unprovisioned, its receivable published with the
   reason* -- the aged band's convention for a live row with no published rate, so both charges sum
   the same kind of money.
4. *An owing account the book cannot yet forecast makes the whole stock None, with the reason.* A
   partial sum read as the book's would assert zero for the accounts left out (K2), and in a crisis
   the unresolved missed states are the new ones. A None stock carries no overlay. NAMED GAP: the
   validator reads a None stock as 0.0 (`charged`), so a run with the switch on must be read with that
   in mind until the validator drops None stocks.
5. *The overlays, if on, gross onto the forecast's stock.* B5.5.52's overlay answers conditions the
   history did not hold; the forecast is still learned from history, so it does not replace them.

**GAP: how a GB supplier's booked charge relates to a per-account cash forecast.** No supplier
publishes whether its charge is a matrix, a forecast, or both; Centrica describes a matrix plus
overlays (s.2.2). The switch is how the run tests the alternative, not a claim of practice.

**What is being asked first.** Does the forecast's charge rise in the quarter the book's arrears
build, and by more than the aged band's against its 2016-19 base? Pre-registered in
`docs/staging/records/SEAT_PREREG_E6_THE_FORECAST_CHARGE_AGAINST_THE_AGED_BAND_QUARTERLY_2021_23_2026-12-12.md`.
On the stepped test book the forecast charges GBP 1,155 in the step quarter against the band's
GBP 374, then releases as the accounts resume paying.

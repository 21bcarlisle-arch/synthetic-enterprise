# Debt and collections — what a GB domestic energy debt is, how big it is, the rules, and what our code does

**Knowledge:** debt-and-collections

**2026-10-05, knowledge pass (director's canon of 2026-10-05, step 1).** This file CONSOLIDATES
five notes already on disk and fills their gaps. It does not repeat their working; it cites them.
- `company_debt_management.md`: the lifecycle and the PPM terms. §7 is marked UNSUPPORTED.
- `gb_domestic_bill_payment_failure_and_arrears_prevalence.md`: the six quantities, and the Ofgem
  dashboard read as text.
- `dd_failure_basis_and_live_arrears_provision_rates.md`: there is no DD failure rate; the Centrica
  provision table.
- `how_a_gb_supplier_decides_to_write_off_a_failed_payment.md`: provision versus write-off.
- `domestic_debt_objection_rates_gb.md`: the SLC 14 objection.
- `domestic_repayment_plan_take_up_and_keep_rates.md`: plan take-up and breakage.

**New in this pass:**
1. **The full Ofgem quarterly series, 2006–Q2 2026, reached as data.** Earlier notes said it was
   unreachable. The charts are Everviz embeds, and `https://app.everviz.com/inject/<chart-id>/`
   returns each chart's config with its CSV inline. Chart ids are in the page HTML as
   `highcharts-<id>`. The series are in §2.1.
2. The 2025 price-cap debt allowance decision, and the 2023–25 float and ASC adjustments.
3. The involuntary-PPM rules, with the debt-trigger amount from the guidance itself.
4. The Fuel Direct deduction rates (DWP guidance V19).
5. The DRS impact assessment's recovery-time and collection-cost figures.
6. Centrica's 2025 bad-debt charge, write-offs and recoveries.
7. Energy UK's payment-method split of the debt stock.
8. A survey of what the code does today (§7).

**2026-10-08 pass:** §10 adds vulnerability as a hidden household state. It covers PSR and
financial-vulnerability prevalence, onset, the arrears overlap measured on one Ofgem instrument,
and how much a supplier knows. It sets the `vuln_*` assumption toggles.

Every figure carries its source. Where nothing establishes a quantity, it is marked **GAP**.
Nothing here is estimated to fill a slot. Anything this file derives is labelled as derived.

---

## 1. What a domestic energy debt is, and its distinct populations

**Definition, before any split.** A domestic energy debt is a sum the supplier has billed (or
should have billed) for energy supplied, plus standing charges, that has not been paid by the
date it fell due. Three things are said about it that are NOT the same quantity:

- **A payment event.** A direct debit returns unpaid, or a pay-on-receipt bill passes its due date.
  It is a flow over presentations or bills.
- **A balance.** An amount owed on an account at a point in time.
- **A loss.** The P&L charge, made of provisions plus write-offs, net of recoveries.

Ofgem's own statistical definitions both use a **91-day** bar (Ofgem, *Debt and arrears
indicators*, methodology):
- **"In arrears"** is a bill unpaid for more than 91 days with no repayment arrangement.
- **"In debt"** is a formal repayment arrangement lasting more than 91 days. It includes every
  PPM customer repaying a debt.

The two are mutually exclusive, and both are end-of-quarter stocks.

**Definition does not end at the bill.** A customer who has not paid is not one population. The
populations below have different triggers, different remedies, different legal clocks, and
different recovery curves. They must be measured separately.

| # | Population | What triggers it | What the supplier can do | Why it is a separate population |
|---|---|---|---|---|
| P1 | **Credit-meter arrears, live account, direct debit** | A DD returns, is re-presented up to twice within 30 days (Bacs rules via bureaux; British Gas: retry after 14 days, then DD cancelled), or the fixed DD is set below consumption so a balance builds up | Re-present the DD; review the DD amount; SLC 27 payment-difficulty steps; repayment plan; PPM (voluntary, or involuntary under SLC 28B) | Lowest loss. Centrica 2025: DD live receivables 2.8% provisioned overall, 7.4% past 90 days |
| P2 | **Credit-meter arrears, live account, standard credit (pay on receipt)** | The bill is not paid by its due date | As P1, without the DD mechanics | The core of the debt stock. Energy UK: SC is about 16% of households (DESNZ) but about **50% of accounts in debt or arrears and about 75% of the £ value**. Centrica 2025: 44.7% provisioned, 50.3% past 90 days |
| P3 | **Repayment plan (credit)** | Agreed under SLC 27.8 on ability to pay | Collect the instalments; re-plan when one breaks | Ofgem "in debt". A plan breaks often: about 40% of large-supplier credit plans had at least one miss in 2015 (Ofgem social obligations 2015, Fig. 13, read off the chart). Take-up of an offered plan: **GAP** |
| P4 | **Prepayment debt** | A PPM fitted for debt (voluntary, or involuntary under warrant or remote switch), or debt carried onto a PPM through DAP | Recover by a weekly deduction from top-ups. 2025 means for new PPM-for-debt installs: £6.01/wk electricity, £4.40/wk gas, agreed over 365 and 342 weeks | Recovery is automatic while the household tops up. The household's remedy is to self-disconnect, not to default. 30–40% of repaying customers use a PPM (58% at the peak, Q4 2023) |
| P5 | **Final-account (closed) debt** | The account closes by switch, home move or death with a balance unpaid | Final bill, then DCA, then sale or write-off. No supply lever remains | Centrica 2025: final bills **84% provisioned**, 87.8% past 90 days. Ofgem's DRS weights provisioning by Closed versus Live |
| P5a | **Change-of-tenancy / unnamed "occupier" accounts** | A new occupier uses supply on a deemed contract and never opens an account | Letters to "the occupier"; a PPM remote switch is proposed (Ofgem home-moves CFI, Dec 2025) | Ofgem (suppliers' evidence): **20–40% of all domestic debt**, stable since before the crisis. Energy UK: **10–15%**, with more than 1m households whose details the supplier does not hold. **The two published ranges do not overlap** (§2.4) |
| P6 | **Deceased customers' debt** | The account holder dies | A claim against the estate. Family members are not liable unless they held a joint account | **GAP on scale.** No published count or £. Practice is from supplier help pages and secondary guides only (bereavement hold, no late charges) |
| P7 | **Disputed bills** | The customer disputes the amount: an estimate, a back-bill, or a meter fault | Complaints process; Energy Ombudsman after 8 weeks or deadlock; the back-billing limit (12 months when the customer is not at fault) | A billing-accuracy failure that presents as debt. **GAP on scale.** No published share of the debt stock is in dispute. This is where canon step 2 meets debt: an unbilled or mis-billed balance is not the same as a refusal to pay |
| P8 | **Debt as a block on switching (SLC 14 objection) and DAP** | A credit customer with debt more than 28 days old (after written notice) tries to switch | The losing supplier may object. A PPM customer under the DAP threshold (£500 as of 2016) may take the debt with them | Not a population of debt. It is a mechanism that keeps population P1–P3 on the book. About 28–30% of indebted switch attempts were blocked in 2013–15. No post-2016 figure (`domestic_debt_objection_rates_gb.md`) |

**The single most important definitional point for this project.** "Write-off" is an ACCOUNTING
event, not forgiveness. Centrica 2025, Note 17 (iv): *"Materially all write-offs relate to trade
receivables where enforcement activity is ongoing"*, and *"Enforcement activity continues in
respect of balances that have been written off unless there are specific known circumstances (such
as bankruptcy)."* Ofgem's Debt Strategy (Dec 2024) says the same from the customer side:
*"While suppliers are 'writing off' a proportion of debt they do not expect to recover this does not
translate to reducing the burden of debt for individual customers."* A model that drops the
customer's balance at write-off gets both the cash and the customer's position wrong.

---

## 2. Scale and dynamics, per population

### 2.1 The Ofgem series, 2016–2025 (NEW: reached as data, not read off narrative text)

Source: Ofgem, *Debt and arrears indicators*. The data was fetched 2026-10-05 from each chart's
Everviz config:
- arrears accounts `gvS7WsWVw`;
- accounts repaying `QG6XVhNPt`;
- average arrears `oJdJwK0mD`;
- average debt on plan `qrr9QdzQD`;
- total £ `0IwJatYrR`;
- PPM share `8mVG4XDzJ`;
- disconnections `GZOZpyFkv`;
- smart-PPM self-disconnection `FIUVSADKN` and `ftCyZiKt2`;
- PPM plan length by supplier `C_44TBGG7` and `sMLuVas8y`;
- weekly rate by supplier `ioDAqyvJr` and `OWxkboWD5`.

Each is fetched with `curl https://app.everviz.com/inject/<id>/`. The counts are **accounts per
fuel**, not households. A dual-fuel household in arrears on both fuels counts twice across the two
columns.

Q4 of each year:

| Q4 of | Elec accounts in arrears (no plan) | Elec accounts repaying (plan) | Avg elec arrears £ | Avg elec debt on plan £ | Gas accounts in arrears | Gas accounts repaying | Total £bn: debt / arrears / combined | % of repaying elec customers using a PPM |
|---|---|---|---|---|---|---|---|---|
| 2016 | 508,349 | 681,195 | 570 | 427 | 388,287 | 577,375 | not in series (starts Q1 2018) | 40 |
| 2017 | 601,795 | 654,923 | 555 | 441 | 459,450 | 541,503 | — | 38 |
| 2018 | 648,429 | 661,339 | 589 | 456 | 505,500 | 543,540 | 0.52 / 0.62 / 1.14 | 36 |
| 2019 | 694,191 | 739,947 | 654 | 458 | 539,605 | 588,221 | 0.56 / 0.73 / 1.29 | 37 |
| 2020 | 701,517 | 725,814 | 774 | 490 | 554,698 | 568,371 | 0.58 / 0.87 / 1.45 | 34 |
| 2021 | 775,721 | 979,224 | 905 | 425 | 602,038 | 731,151 | 0.68 / 1.11 / 1.79 | 30 |
| 2022 | 778,598 | 877,337 | 1,028 | 529 | 686,605 | 698,745 | 0.73 / 1.31 / 2.04 | 44 |
| 2023 | 1,005,350 | 753,887 | 1,303 | 678 | 862,163 | 609,999 | 0.85 / 2.25 / 3.10 | 58 |
| 2024 | 1,045,302 | 810,544 | 1,617 | 715 | 866,843 | 669,167 | 0.97 / 2.88 / 3.85 | 52 |
| 2025 | 1,146,497 | 829,275 | 1,773 | 799 | 929,768 | 685,246 | 1.10 / 3.44 / 4.55 | 41 |
| *Q2 2026* | *1,187,788* | *888,824* | *1,872* | *842* | *954,966* | *726,838* | *1.26 / 3.76 / 5.02* | *40* |

**An internal check that passes (derived).** Count × average reproduces the £ series. For Q2 2026
arrears: 1,187,788 × £1,872 + 954,966 × £1,613 = £3.76bn, against the published £3.76bn. For debt:
888,824 × £842 + 726,838 × £697 = £1.26bn, against £1.26bn. The three series are one
consistent dataset.

**What the series says (derived from the table, not quoted).**
- **The 2022 crisis is mostly a 2023-onward surge in £, not in heads.**
  - Electricity accounts in arrears rose ×2.3 from 2016 to 2025.
  - Average arrears rose ×3.1.
  - Arrears £ rose ×5.5 from 2018 to 2025 (0.62 → 3.44).
  - Debt on plans rose only ×2.1 over the same years.
- Ofgem's State of the Market (Jan 2026) says the same: the customers in debt or arrears rose 5%
  (3.4m → 3.6m) while the average per customer rose 11%. *"Intensity, not incidence."*
- **The mix has flipped.** In Q1 2018 arrears with no plan were about equal in value to debt on a
  plan (0.56 against 0.53). By 2025 they were three times it. The narrative on the Ofgem page
  says so too. Ofgem's Debt Strategy and the NAO: **75% of debt value sits with customers who have
  no plan.**
- **The dip in Q4 2022 and Q1 2023 is policy, not cure.** The arrears count fell from 894,732
  (Q2 2022) to 663,189 (Q1 2023), then jumped to 1,019,640 (Q3 2023). Ofgem attributes the fall to
  the financial support then in force: the Energy Bills Support Scheme and the Energy Price
  Guarantee.
- **The PPM route was shut, then partly reopened, and the stock tells you.**
  - Disconnections for debt have been zero since Q1 2023, and in single digits since 2017.
  - Involuntary PPM installs paused in Feb 2023.
  - The share repaying through a PPM rose from 30% (Q4 2021) to 58% (Q4 2023), then fell to 40%.
  - At the same time, arrears with no plan grew fastest.
- **Self-disconnection is the PPM population's form of default.** Smart-PPM customers
  self-disconnecting at least once in a quarter, electricity: 667,960 (Q2 2022), a peak of 946,400
  (Q3 2023), then 564,191 (Q2 2026).

### 2.2 The broader stock (more than 30 days)

Energy UK puts debt and arrears more than **30 days** old at about **£5.5bn**, against about £4.5bn
at Ofgem's 91 days. The gap has been *"consistently around £1 billion"* (Energy UK, *Energy debt:
everyone pays*, Feb 2026, p. 4 and Fig. 1, from Energy UK's own supplier data collection). Baringa
forecasts +£1.6bn in 2026 without intervention (cited there). The 30–91-day tranche is where
self-curing lateness and future arrears are mixed together. **No published source splits it.**

### 2.3 Who holds it

- **By payment method (Energy UK, Feb 2026, p. 13, supplier data).** SC customers are about 50% of
  accounts in debt or arrears and about 75% of the £ value. The DESNZ household shares are DD 72%
  and SC 16%.
- **By income (Ofgem DRS impact assessment, Nov 2025, §1.3, §3.1).** About 60% of the eligible
  (2022–24) debt is held by households in the bottom three income deciles.
- **By vulnerability.**
  - Energy UK supplier data: about 10% of arrears £ comes from WHD recipients, and about 25% from
    customers with "do not install PPM" characteristics. About 70% of arrears comes from customers
    with no clear indicator of their circumstances (pp. 10–11).
  - Baringa (cited there): of households in debt, about ¼ are extremely financially vulnerable,
    about ½ are financially vulnerable, and about ¼ are at-risk or not vulnerable.
- **Payment method of debt objections, 2013–15.** Credit 46–48%, DD 11–12%, PPM 32–36% (Ofgem
  objections IA §1.27).

### 2.4 Final-account and change-of-tenancy debt

- Ofgem home-moves CFI (Dec 2025, §2.5; executive summary): unnamed accounts may be **20–40%** of
  all debt, "stable since before the energy crisis", which *"suggests that some at least of this
  portion of debt is driven by behavioural factors rather than affordability."*
- Energy UK (Feb 2026, p. 12): **10–15%**, with more than 1m households whose details the
  supplier does not hold.
- **The two ranges do not overlap.** Neither source gives its method. Treat the share as
  **unresolved between 10% and 40%**. It is a practitioner question.
- Centrica's closed-account provisioning (84–86%) is the best published recovery signal for P5.

### 2.5 Cures, roll rates, recovery

- **Roll rates from stage to stage (current → 30 → 60 → 90 → plan, write-off or cure): GAP.**
  Ofgem collects flows through the SOR template: entries to arrangements, failed arrangements, and
  mean weeks to recover (Q3.1–Q3.27). It publishes only stocks. No supplier publishes roll rates.
- **Cure rates.** The only published cohort cure figures are:
  - **"Just over half"** of customers blocked by a debt objection had repaid when reported, about
    70% of those within 3 months (Ofgem objections decision 2016, p. 3; IA §1.38–1.39). This is a
    selected population (indebted switchers), 2013–14.
  - **Recovery rate, Energy UK Fig. 5.** Debt less than 12 months old: 60%, 56%, 38%. Debt more
    than 12 months old: 31%, 15%, 9%. The three years are 2022-23, 2023-24 and 2024-25. The
    definition is not disclosed. Aged arrears rose from 52% to 65% of arrears between 2023 and
    2025.
- **Time to recover.** *"The estimated average time for recovering outstanding Eligible Debt is
  more than 22 months"* (DRS impact assessment, Nov 2025, §3.10, from SOR data). The 2015 mean
  weeks to recover a credit-arrangement debt were 46 (British Gas), 96 (E.ON) and 77 (EDF) (Ofgem
  2015 social obligations data annex).
- **Recovery after write-off.** Centrica Group, Note 17 (iii)/(iv): recoveries of previously
  written-off receivables were £3m (2025) and £10m (2024), against write-offs of £135m and £160m
  (residential plus business). That is about 2–6% of a year's write-offs (derived; years and
  cohorts differ, so this is indicative only). **Debt-sale prices to purchasers, in pence per £:
  GAP.** Nothing found for GB energy.
- **Collection cost.** *"The average cost for collecting debt is 3 pence per £1 of debt and
  arrears"*, from the 2024 average debt administration cost (DRS impact assessment, fn 6).

### 2.5a "Time to cure" names three different quantities: say which (2026-10-21)

These three must not be compared across one another. Each has its own record anchor.

| Quantity | Population | Record | Source |
|---|---|---|---|
| **Cure of a failed bill** | every bill that fails or is paid late | **GAP.** No per-bill cure distribution is published. Ofgem never counts lateness that cures before 91 days. | `gb_domestic_bill_payment_failure_and_arrears_prevalence.md` l. 44, 283 |
| **Stay in the pool** | accounts more than 91 days in arrears, or on an arrangement | **about 2 years** (Little's law, 2018: 1,309,768 / 658,363 = 1.99, derived). It agrees with "more than 22 months" to recover (DRS IA, Nov 2025, §3.10) and with 95 weeks entry-weighted (Ofgem SOR 2018, derived). | same file §(e)3, §(f) |
| **Depth: how far behind** | accounts in the pool | average electricity arrears **£555 (2017) to £1,303 (2023)**. That is about half a typical dual-fuel annual bill per single-fuel account, so most of a year of that fuel's bill (derived). It rises every year. | §2.1; `ofgem_cap_windows.md` |

**What these imply about accumulation (derived).** An account that stays about two years and owes most of a year's bill
is not one missed bill parked. It goes on missing or part-paying bills while it is in the pool. Recovery of debt more
than 12 months old fell from 31% to 9% between 2022-23 and 2024-25 (Energy UK Fig. 5), and the share of aged arrears rose
from 52% to 65%. **The number of bills missed per spell is not published (GAP).** The depth over the bill is the only
published proxy.

**The convention matters.** A per-bill reading (each bill aged on its own) and a rolling balance read oldest-first give
different ages for the same pounds. A household that misses one bill and then pays every later bill is in the pool
indefinitely on the per-bill reading. Read oldest-first, it is one bill behind and never more than 91 days old. Which
convention Ofgem's and Energy UK's age figures use is not published (GAP; `SEAT_FINDING_THE_CRISIS_BAD_DEBT_...`,
"the trace").

**What the world does (2026-10-21, one book, one seed, switch-on, unpublished).**
- A failed bill cures at a median of 61 days.
- The pool stay has a KM median of 28 days and a Little's-law stay of 0.5-0.9 years. A quarter of spells pass a year.
- 81% of spells hold a single bill crossing 91 days, and so do 67% of the year-plus spells.
- The depth is 1.4-2.4 months of bill in every year.

So the world has the persistence and lacks the accumulation. **The design choice this page fixes for the build:** grade
the world on **depth** (months of bill per account in the pool, against Ofgem's average arrears) and on bills per
spell. Do not grade it on the per-bill cure time, which has no record anchor. Do not grade it on stay alone, which
depends on the convention.

### 2.6 Loss: bad-debt charge and the price-cap allowance

**Supplier P&L (Centrica plc, ARA 2025).**
- Retail bad-debt charge: £418m (2024: £369m).
  - UK Home Energy Supply (domestic): **£277m** (£237m).
  - UK Business Energy Supply: £132m (£120m) (Strategic report).
- *"The bad debt charge as a percentage of revenue increased to 2.6% (2024: 2.2%)"* for Retail.
  The closing provision was 38% (36%) of Retail gross receivables (Audit and Risk Committee
  report).
- Residential credit-loss provision: £984m → £1,195m in 2025. The charge was £285m against only
  £74m written off (Note 17). **The provision is growing about four times faster than write-offs
  crystallise.** That is the stock-of-old-arrears problem Energy UK describes.

**The price-cap allowance (what the regulated price assumes debt costs).** Sources: Ofgem,
*Appendix 2: Debt-related costs*, consultation Dec 2024 and **decision May 2025**; the extension
decision of Feb 2025.

| Period | Allowance | Source |
|---|---|---|
| 2019 – Mar 2025 (base) | Debt costs inside opex (DD baseline) plus the payment-method uplift (SC extra) plus EBIT working capital. Built from a **2017** baseline-year RFI, scaled with the cap level. Cap 13a (Oct–Dec 2024), excluding AA: **DD £25 (1.4%), SC £121 (6.5%), PPM £10 (0.6%)** of the cap | App. 2 consultation, Table 2.1, §2.11–2.14 |
| COVID-19 | A temporary debt allowance with float and true-up | App. 2 decision §2.21, §5.69–5.70 (amount not extracted this pass) |
| **Oct 2023 →** | **Additional Support Credit allowance, £9** per customer per year | App. 2 decision §2.14; ASC decision 2023 |
| **Apr 2024 →** | **Debt "float" adjustment allowance, £31** per customer per year (benchmark consumption; **£28 at TDCV**). Covers under-recovery for Apr 2022 – Mar 2024 (cap periods 8–11b) | App. 2 consultation fn 7, §2.15, §2.18 |
| Apr–Sep 2025 | Float extended at £31. Under-recovery about £195m (Apr–Sep 2024). The first float **over-recovered by about £2.50 per customer per year**, about £55m | Extension decision, Feb 2025 |
| Cap 14a (Apr–Jun 2025), including AA | DD £57 (3.3%), SC £161 (8.6%), PPM £19 (1.1%) | App. 2 decision, Table 1.1 |
| **From 1 Jul 2025** | A distinct debt-related cost allowance: **£71 per dual-fuel customer per year on average = 3.6% of bills**. The weighted average uses 2023 and 2024 data. Bad debt and working capital scale with the cap; admin scales with CPIH. Allocation: **DD £57, SC £160, PPM £19**. The float and ASC roll off | Decision overview, May 2025, §2.9, §2.55; App. 2 decision Table 5.1 |

- The *"typical consumer pays around £52 per year"* towards debt costs: this is DD on the SVT,
  from the home-moves CFI, Dec 2025, §2.2.
- Energy UK: about £50 DD and about £140 SC, under the April 2026 cap.

**Do not mix these figures with the "1% DD / 6% SC of bills in bad debt" in
`company_debt_management.md` §5.** Those are cost-recovery ratios in the price, not loss rates on a
book. The ratio was 1.4/6.5 (2024), not 1/6.

### 2.7 What is NOT established (consolidated)

- A DD return rate (first attempt, or net of re-presentation), for energy or economy-wide.
- Bills unpaid at their due date, or at 28 days, by payment method.
- An income-stress segmentation of payment failure. The category does not exist publicly.
- Take-up of an offered plan; a per-instalment keep rate (only a 2012–15 annual "at least one
  miss" share exists).
- Roll rates; any annual entry flow into arrears; decade-cumulative incidence.
- The close-to-write-off clock (supplier policy, said by Ofgem to differ).
- The DCA-versus-write-off order.
- Debt-sale prices.
- The scale of deceased-customer debt; the scale of disputed debt.
- The 10–40% change-of-tenancy share (unresolved).
- An industry age × method × live/final provision table. Ofgem considered one and rejected it. One
  supplier's (Centrica's) table exists.
- Debt-objection rates after 2016.

---

## 3. Rules

| Rule | What it requires | Source |
|---|---|---|
| **SLC 27 (payment difficulty, Ability to Pay)** | Identify payment difficulty. Offer arrangements that take account of ability to pay (27.8). Offer a PPM where safe and reasonably practicable. Give information on support. Do not take disproportionate action. Suppliers must monitor *"credit customers' broken arrangements"* (British Gas SLC 27.8 decision, Apr 2017) | SLC 27; `company_debt_management.md` §6 |
| **Debt standards (proposed, not yet decided)** | Standardise ability-to-pay assessments, using an objective tool such as the Standard Financial Statement. Accept credible third-party repayment offers. A "Debt Guarantee" | Ofgem, *Improving debt standards* consultation, Dec 2024. **No final decision was found this pass** |
| **SLC 28B, involuntary PPM (Code of Practice 18 Apr 2023 → licence from 8 Nov 2023)** | No involuntary PPM unless all of these hold: <br>• the **Debt Trigger** is met — charges outstanding **3 months or more** after the bill, **£200 or more per fuel**, and not on (or moving to) a plan; <br>• **at least 10 attempts** to contact, through several channels; <br>• SLC 27 duties met; <br>• a **Site Welfare Visit**, with body-cam or audio; <br>• safe and practicable under the Precautionary Principle. <br>Banned for 75+ with no support in the house, and for children under 2. No staff incentives tied to installs. Warrant costs capped at £150 per 12 months. Extended to 2027 | Ofgem PPM licence decision Sep 2023 (SLC 28.7–28.9, definitions); PPM guidance (Safe and Reasonably Practicable) §5.2, §5.6 |
| Restart of involuntary installs | Supplier by supplier, from Jan 2024: EDF, Octopus, ScottishPower, then E.ON, Tru, UW. **Number of involuntary installs since: GAP** (not found) | Ofgem press releases, 2024 |
| **Disconnection** | Legally possible after the demand and a 7-day notice. Winter moratorium. Protected groups. In practice **zero since Q1 2023** | Ofgem indicators, `GZOZpyFkv` |
| **SLC 14 debt objection; DAP** | The losing supplier may object to the switch of a customer with debt more than 28 days old (after written notice). PPM customers under the DAP threshold may assign the debt | `domestic_debt_objection_rates_gb.md` |
| **Back-billing limit** | No billing for consumption more than 12 months back where the customer is not at fault | `company_debt_management.md` §1 (SLC 21BA). Text not re-read this pass |
| **Limitation** | 6 years, restarted by a part-payment or an acknowledgement | Limitation Act 1980 ss. 5, 29(5) |
| **Fuel Direct (third-party deductions, UC)** | Arrears deduction = a **flat 5% of the UC standard allowance**. It is not taken at all if the full 5% cannot be. Utilities usage plus arrears is capped at 25%. Overall deductions cap is **15%** (Fair Repayment Rate). Usage deductions do not count toward the 15%. Rates from April 2026 (Energy Action Scotland, *Advisors Toolkit* fact sheet 2f, 2026, secondary): about £17–£33 a month by household type | DWP *Deductions guidance* V19 (deposited paper DEP2025-0769), pp. 2–4 |
| **Debt Relief Scheme, phase 1** | Write off debt accrued **1 Apr 2022 – 31 Mar 2024** for customers on means-tested benefits owing **£100 or more** who are engaged: on a plan, paying toward usage, or re-engaging through a plan, a smart meter, Fuel Direct or advice. Closed accounts are included only if engaging. About £0.5bn, with a further about £0.5bn planned for 2026. Energy UK expects £312–473m. Funded through network charges, Pay When Paid. Suppliers are reimbursed for the **un-provisioned** part only. Bill impact £3.23–£5.13 per household, one year | Ofgem DRS working paper Aug 2025; statutory consultation Nov 2025; impact assessment Nov 2025; home-moves CFI p. 3 |
| **Home moves (proposed)** | A remote switch to PPM mode on move-out, so the new occupier must open an account. Possibly pre-loaded credit and a zero standing charge | Ofgem home-moves CFI, Dec 2025, §2.6, §3.1 |

---

## 4. Collections practice

**The dunning sequence.** `company_debt_management.md` §1 holds the sequence: reminder at
T+7–14 days, demand, 28 days, a 7-day notice. It is a legal minimum, not a practice distribution.
**What actually happens in what order and at what intervals is supplier policy and is not
published.**

The fixed points are:
1. A DD is retried, then cancelled and the customer moved off DD (British Gas).
2. SLC 27 contact and a plan offer come before escalation.
3. 10 contact attempts and a welfare visit come before any involuntary PPM.
4. DCA placement, write-off and sale happen in an order that is supplier-specific (§2.7).
5. Enforcement continues after the accounting write-off (Centrica).

**The levers that are actually live today (2023–26)** are:
- contact and engagement;
- the plan (with its affordability assessment);
- a PPM, voluntary or restricted-involuntary;
- Fuel Direct;
- referral to debt advice;
- hardship funds and discretionary write-off;
- DCA and sale on closed accounts.

Disconnection is not a lever. The **objection** is a passive lever: it keeps a debtor on the book.

**What the regulator says works, and what is evidenced.** This is thin.
- **Lower and affordable instalments break less.** Ofgem 2015: the share of credit plans with at
  least one failed payment rises with the weekly amount, from 23% at under £3/wk to about 41% at
  over £9/wk (large suppliers, read off the chart). It differed about ×2 between supplier tiers.
  This is the best energy-specific evidence that the terms change the outcome.
  - PFRC/StepChange 2025: of 256 debt-advice clients, 16% had agreed a plan they felt was
    unaffordable.
  - StepChange 2016/18: 7–8% "set a repayment rate I couldn't afford".
- **Engagement is the binding constraint, not only affordability.** About 70% of arrears £ has no
  circumstance flag (Energy UK). About 75% of £ is not on a plan. The DRS is built around
  re-engagement, and its cost-neutral scenario assumes **32% engagement and 20% changed payment
  behaviour**. Those figures are taken from **E.ON Next's Winter Support Scheme** and WHD
  experience (DRS impact assessment fn 11). They are a supplier's own scheme, not a trial.
- **Contact-strategy trials: no energy-specific RCT was found.** The closest published RCTs are in
  other sectors:
  - Behavioural Insights Team for DfC Northern Ireland, 2018, **mortgage** early arrears: making
    contact rose from 45.9% to 62.2% with redesigned letters plus SMS.
  - BIT 2012 *Fraud, error and debt*: personalised SMS raised payment of **court fines** by about
    10pp.

  Transferring either to energy is an assumption. **GAP**: an energy-specific contact or terms
  trial. The third side (a practitioner) is the right next step.

---

## 5. What a real supplier SEES (the epistemic wall)

**Sees:**
- its own bills, amounts and dates;
- each DD presentation and its ARUDD return code;
- each payment, its amount and channel;
- PPM top-ups and the debt recovered through them;
- smart-PPM self-disconnection events and durations (it reports them to Ofgem);
- meter reads and estimates;
- each plan agreed, its instalments, and each miss;
- contact attempts and responses;
- PSR and vulnerability flags the customer has disclosed;
- WHD and DWP data-matching results (benefit eligibility, as a flag);
- Fuel Direct enrolment;
- the outcome of its debt objections;
- change-of-tenancy notifications;
- a death notification;
- complaints and disputes;
- credit-reference data at sign-up and in collections (bureau scores, not finances);
- and, where the customer consents, an income-and-expenditure statement (SFS) at the
  ability-to-pay assessment.

**Does not see:**
- the household's true income, savings and other debts, beyond what a bureau score or a
  self-declared I&E reveals;
- whether non-payment is *can't* or *won't*;
- who actually lives at an unnamed-account premises;
- whether a PPM household is rationing or self-disconnecting short of a reportable event (older
  meters);
- whether a leaver will pay a final bill;
- the true consumption behind an estimated bill.

**Consequence for modelling.** The world may draw a household's ability to pay. The company must
only see its consequences: payments, returns, plan behaviour, contact, flags. Any company-side
"income-stress tier" is a wall breach unless it is the output of the company's own scoring on
observables.

---

## 6. Negotiation: what the evidence supports

1. **Set the instalment from an affordability assessment, not from the balance.** This is the law
   (SLC 27.8). The 2015 breakage gradient by weekly amount supports it.
2. **Long horizons are normal.** Agreed PPM-for-debt plans averaged 342–365 weeks in 2025, with a
   range of 137–737 weeks by supplier. Credit-arrangement mean recovery was 46–96 weeks (2015). A
   debt cashflow forecast is therefore a multi-year annuity with a breakage hazard, not a lump sum.
3. **Engagement first.** The value is concentrated in unengaged, un-planned arrears. A contact
   strategy that converts arrears into a plan moves more £ than one that tunes plan terms. The
   evidence for any specific contact design is from other sectors (§4).
4. **Partial forgiveness can pay.** The DRS's premise is that writing off the un-provisioned part
   of old debt plus re-engagement costs about the same or less than continued collection. The
   recovery time is more than 22 months, the collection cost is 3p per £, and working capital
   costs 12.2% a year (DRS impact assessment §3.10). It is a modelled claim, not an observed one.
   The cost-neutral case rests on one supplier's scheme figures.

---

## 7. What our code does

This is a survey of the tree at `a52651e29` (worktree), made 2026-10-05. Line numbers are as found.
**The short version:** the world side is far richer than the knowledge behind it. The company sees
its own ledger and little else. Nothing forecasts a customer's debt cashflow.

**The world (`simulation/`):**

- **`simulation/arrears_engine.py`**: payment outcome, the write-off rule, and DCA/sale.
  - `payment_outcome()` (l. 412) draws each residential bill's fate from
    `_DD_FAILURE_PROB = {"LOW": 0.03, "MODERATE": 0.12, "HIGH": 0.35}` (l. 156) and `_ON_TIME_PROB`
    (l. 157), keyed on an income-stress tier.
  - **Both are unsourced.** The tier is a category no published source uses (§2.7;
    `knowledge_map.md` row 97).
  - A fuel-poverty multiplier of ×1.3 / ×0.9 (ll. 408–409) is a declared choice.
  - **PPM never fails** (ll. 396–405 say so and name what is missing). Self-disconnection,
    standing charge accrued while off supply, emergency-credit debt and debt recovered on the
    meter are all absent. The world therefore produces **no P4 population**, while the published
    stock has 30–58% of repayers on a PPM.
- **Bad debt** is `balance_settlement_from_outcomes` (l. 784).
  - The write-off is the balance at close, or at the 6-year statute bar (sourced). That matches
    §1 on the AMOUNT.
  - The close→write-off date is a declared convention (`WRITE_OFF_DATE_CONVENTION`, l. 643).
  - Live-arrears provisioning (`LIVE_ARREARS_PROVISION_RATES`, l. 654, Centrica 2025) is
    **sourced but OFF by default**. Which row a failed DD falls into depends on the C1 gap
    (first presentation or net of re-presentation; l. 665). So a stayer's arrears cost £0 in
    `bad_debt_gbp` by default. That is a declared gap, not a zero.
  - After write-off the stages run DCA +30d → RECOVERED +180d or SOLD +90d. These carry:
    - `DCA_RECOVERY_RATE` 30/20/20%;
    - `DCA_COMMISSION_RATE` 0.15;
    - `DEBT_SALE_HAIRCUT_PCT` 0.12 (ll. 184–191).

    All are labelled "illustrative, unbenchmarked", and **§2.5 finds no published debt-sale
    price**. The direction is unsupported by the one public signal: Centrica's recoveries after
    write-off are about 2–6% of a year's write-offs.
  - Write-off is modelled as the end of the customer's liability. Centrica says enforcement
    continues after write-off (§1).
- **`simulation/payment_behaviour_source.py:466` `later_settlement_date`**: a failed bill is repaid
  later in 50% of cases, 70% of those within 3 months. These are Ofgem's 2016 figures for
  **debt-blocked switchers**, applied to every failed bill. That is a selected population used as
  the general one. The module names seven gaps (ll. 420–432) that lean toward overstating time in
  debt. `REPRESENTATION_SUCCESS_SHARE = None` (l. 450) is honest.
- **`simulation/plan_offer_response.py`**: take-up, keep rate and instalment are all `None`, with
  reasons (ll. 71–88). It is correct and honest. Every plan offer answers `accepted=None`.
- **`simulation/debt_objection.py`**: an SLC 14 block on churn.
  - *Corrected 2026-10-25 (EP12):* the world no longer draws it. The 0.2833 blocked share and
    `WorldDebtBook` are gone; the company decides from its own ledger
    (`company/market/transfer_objection_register.decide_debt_objection`, with the £500 DAP ceiling
    in code) and the world cancels the switches it objected to.
- **`simulation/final_bill_outcome.py`**: P5a gone-away debt.
  - It is anchored to an Ofgem figure of "25–39%" (press release, 30 Oct 2025).
  - The per-move rate is drawn from a Beta distribution with mean 0.12, a declared calibration
    choice.
  - **This file finds two published ranges, 20–40% (Ofgem CFI) and 10–15% (Energy UK), that do not
    overlap.** The anchor needs revisiting.
- Not modelled anywhere:
  - deceased customers' debt (an enum, `account_closure.py:36`, and nothing more);
  - Fuel Direct (zero hits);
  - the DRS;
  - involuntary PPM conversion as a collections route;
  - the price-cap debt allowance as a comparison figure.

**The seam (`company/interfaces/sim_interface.py`).** Only three methods carry payment or plan
information:
- `get_payment_method` (l. 175);
- `answer_plan_offer` (l. 304);
- `get_plan_instalments` (l. 315).

The company's arrears state is derived from its own ledger (`payment_observation_consumer`), which
is right under the wall in §5. No PPM, self-disconnection, Fuel Direct or bureau-score observable
crosses.

**The company (`company/`, `saas/`). Live:**
- **`company/billing/arrears_engine.py`**:
  - ageing into 30/60/90+;
  - dunning ladders by segment;
  - B2B statutory interest;
  - a write-off event;
  - the Debt Respite hold.
- **`company/billing/collections_journey.py`**: dated per-account stages and plan offers.
  `UNREACHED_EXITS` (ll. 96–102) honestly names three exits it cannot reach: arrangement,
  disconnection-equivalent and write-off.
- **`company/billing/payment_plan.py`**: a plan defaults after 2 misses (`_DEFAULT_THRESHOLD = 2`,
  l. 21). **Uncited.** The SOR definition of a failed instalment (10 working days) is published; a
  default threshold is not.
- **`company/billing/dd_collections_desk.py`**: stops a DD after 2 returns (l. 127, British Gas,
  single-source).
- **`company/pricing/default_belief.py`**: the own-book expected loss by arrears state, shrunk
  toward `PRIOR_LOSS_RATE = 0.020` (l. 74). It feeds the **renewal price**, not the P&L or a
  forecast. It treats "unbilled for 62 days" as closed (l. 83).

**The company. Built but wired to nothing (only tests and `internal_seams.py` reach them):**
- `company/finance/bad_debt_provision.py`: 0.5/5/20/50/90%.
- `company/finance/debt_age_analysis.py`: 2/5/15/40/80%.
- `company/finance/debt_collection.py`: recovery by stage, 0.95→0.

These are three mutually inconsistent and uncited tables. `bad_debt_reconciliation.py` reports
them as `unwired`.

Further unwired modules:
- `company/finance/cash_flow_forecast.py`: portfolio-level and weekly, with no debt dimension and
  no caller.
- The PPM registers `ppm_debt_loading.py`, `prepayment.py` and `ppm_emergency_credit_register.py`.
  Their constants are uncited: a £250 load cap, 5% or 50p/25p recovery per top-up, £5/£10
  emergency credit.
- `ppm_warrant_register.py`, `debt_referral.py` (£200 referral threshold), `winter_moratorium.py`,
  `payment_plan_adequacy.py`.

**One of these contradicts the published rules, and one is uncited where a figure now exists.**
- *(Superseded 2026-11-12: the docstring was corrected 6 Oct, and the module is now archived under C32 EH-2, because
  the company asks by Consent only and has no lawful caller for an involuntary-PPM check.)*
  `ppm_warrant_register.py` said involuntary installs were "banned"/"suspended" after April 2023,
  and that suppliers "may only install voluntarily". **That is wrong.** Installs resumed under
  SLC 28B from 8 Nov 2023, and suppliers were re-permitted one by one from Jan 2024. The register
  also misses the rule's own terms: 3 months outstanding, 10 attempts, a welfare visit with
  recording, and bans by household type. Its £200 minimum matches the guidance's £200, but per
  fuel.
- The PPM recovery per top-up is uncited, while the agreed weekly rates for new installs are now
  published by supplier (£2.57–£17.17/wk, §2.1).

Neither is live. Each should be checked against §3 before it is wired.

**Still live, partly superseded.**
- `saas/payment_behaviour.py`: a 4-segment provision table, 0.5–8% (l. 35), used on bill-level
  annotation.
- `saas/cost_to_serve.py`: `BAD_DEBT_RATE` 2% residential (l. 69). Its own docstring says it
  overstated bad debt about 30×. It is still read by `simulation/bad_debt_incidence.py` and
  `settlement_clocks.py`.

**Billing against debt (canon step 2).**
- `saas/ledger.py:309` `unbilled_revenue_accrual` and `company/finance/revenue_accruals.py`
  account for unbilled revenue only. They do not reach arrears or bad debt.
- `company/billing/back_billing.py` enforces the 12-month cap with no link to debt.
- Billing does not distinguish an unpaid balance from a disputed or mis-billed one (P7) or an
  unnamed-occupier one (P5a). In the published world those are 10–40% of the stock.

**What a per-customer debt cashflow forecast would need, and what is missing:**
1. **A per-account debt state the company observes**: age, method, live or final, plan or no plan,
   PPM. *Exists* in `collections_journey` and the arrears engine, apart from PPM.
2. **Transition hazards from that state**: cure, roll to the next age band, plan take-up, plan
   break, move to PPM, close, write-off. *Missing.* Not published (§2.5). The company must learn
   them from its own book, as `default_belief` does for loss. That requires the world to generate
   a credible variety of trajectories.
3. **An amount and timing model per state**: instalment size, PPM recovery per week, final-bill
   recovery curve. *Partly published*: PPM £/wk and length by supplier; Centrica's
   live/final provision; the 22-month mean recovery; 3p per £ collection cost. None is wired.
4. **Discounting and working capital**: Ofgem uses 12.2% a year (DRS impact assessment). *Not in
   code.*
5. **A held-back test**: forecast in year t, compare with t+1..n. The Ofgem quarterly series (§2.1)
   gives an aggregate target the world's own book can be checked against. *Not used.*
6. **The world must generate the populations**:
   - PPM debt (P4) is absent;
   - plan take-up is `None`;
   - failure incidence is invented;
   - "intensity not incidence" is untested;
   - unnamed-occupier and disputed debt are not distinguished from refusal to pay.

**A forecast built on today's world would forecast the invented 3/12/35% tiers back to us.**

### 7.1 The arrears like-for-like is a tracked tool (2026-10-10)

The 2026-10-09 arrears verdicts were read by two untracked scripts in `/var/tmp`. They are now
`tools/grade_world_debt_against_ofgem.py` (`capture` runs the world, `grade` pools one or more
captures), with its control in `tests/tools/test_grade_world_debt_against_ofgem.py`. What it
counts has not changed: 2019 electricity accounts holding a bill unpaid more than 91 days, over
every account billed in the quarter's last month, pooled over four quarter ends. It is graded
against Ofgem's arrears plus debt (5.1%) on an account-clustered 95% interval. *(Corrected
2026-10-10. It was a Wilson interval on account-quarters, which is too narrow because an account
behind stays behind about 2.3 of 4 quarters. Wilson is still printed beside it.)* The derivation of 5.1% is in
`gb_domestic_bill_payment_failure_and_arrears_prevalence.md`.

Both 10-09 readings reproduce exactly through the tool, on the captures those runs wrote:

| 400-founder capture, default seed | 2019 pooled electricity | Verdict |
|---|---|---|
| flat 0.5 never-repaid share | 98/1153 = 8.5% (7.0-10.3%), 1.67x | NOT MET, HIGH |
| never-repaid share by method (63f429536 + change) | **50/1153 = 4.3% (3.3-5.7%), 0.85x** | **MET** |

**No prepayment account is in either stock (0 of 50, 0 of 98)**, though 87 of the run's 667
accounts are prepayment. So the 0.30-0.88 toggle moves only credit accounts on this book. That
fits PPM debt (P4) being absent above. It is one seed. The two-seed re-take is the next item.

*Re-graded 2026-10-10 on the clustered interval.* The default seed reads 4.3% (2.4-6.7%), MET.
Three dice seeds pooled read 211/3465 = 6.1% (4.6-7.8%), 1.19x, MET. On Wilson that pool was NOT
MET, HIGH (5.3-6.9%). The interval runs 0.9-1.5x Ofgem, so whether the world over-holds debt is
not established either way. No prepayment account is behind on any seed. Detail:
`docs/staging/SEAT_FINDING_THE_DD_FAILURE_CORRECTION_MOVED_MEASURED_FACTS_2026-10-09.md`.

**The crisis shape, on the world's truth (2026-11-30).** `shape` reads each Q4's GBP per behind
account (every unpaid spell bill, of any age) as an index to Q4 2019. It grades that index against
§2.1's arrears-plus-debt mean, weighted by accounts: GBP 553 (2019), 637 (2021), 764 (2022), 1,035
(2023), 1,223 (2024). The heads index is printed beside Ofgem's count index and is not graded,
because no denominator after 2019 is in this layer. It was read on the two existing 20 Oct
captures to 2024-12-31 (default dice and dice seed 2, one cast, 346 electricity accounts). Those
captures predate 84 commits to the payment world, so this is a **reading of the 20 Oct world, not
of HEAD.**

| Q4 | Behind | GBP per behind | GBP index [95%] | Ofgem GBP index | Verdict |
|---|---|---|---|---|---|
| 2019 | 6.6% | 81 | 1.00 | 1.00 | base |
| 2021 | 8.2% | 100 | 1.24 [0.92-1.72] | 1.15 | MET |
| 2022 | 10.2% | 205 | 2.55 [1.22-4.93] | 1.38 | MET |
| 2023 | 10.4% | 366 | **4.54 [1.91-9.25]** | 1.87 | **NOT MET, HIGH** |
| 2024 | 10.4% | 178 | 2.20 [1.28-3.82] | 2.21 | MET |

What it shows, and what it corrects in the 15 Oct finding:
- **The finding's "clears within three quarters" does not reproduce on the world's truth.** That
  reading used the company's ledger at 30 days. On the world's truth the 2023 balance does not
  clear inside the year: it runs GBP 253-488 per behind account through every 2023 quarter on
  both captures.
- **The world's crisis is too sharp and then it retreats.** At 2023 the index is above Ofgem's.
  By 2024 it has halved, while Ofgem's keeps rising. The 2024 MET is a crossing on the way down,
  not a match of the path.
- **The level is about 7x low:** GBP 81 against 553 at 2019. Part of that is the lower bound,
  because a bill paid 1-91 days late is not a spell. Most is that a world debtor owes about one
  bill. This is what explanation 2 in the finding names: debt has no route to accumulate.
- **Heads** rise x1.24-1.58 [intervals from about 0.8 to 2.6] against Ofgem's count x1.15-1.29.
  No contradiction can be read at 11-23 debtors per quarter.

Next: one capture at HEAD to 2024-12-31, read through `shape`, before any change to cure or driver.

**At HEAD (f9fd26c18, read 2026-12-09).** Two captures to 2024-12-31 (default dice and dice seed
2, 361 electricity accounts), pooled, graded by the rule pre-registered on 30 Nov in
`docs/staging/done/WORKER_FINDING_THE_WORLDS_2021_23_ARREARS_STEP_UP_IN_WINTER_POUNDS_NOT_IN_HEADS_AND_CLEAR_WITHIN_THREE_QUARTERS_2026-10-15.md`.
The captures are in `/var/tmp/w238-head-f9fd26c18-out/`.

| Q4 | Behind | GBP per behind | GBP index [95%] | Ofgem GBP index | Verdict | 20 Oct index |
|---|---|---|---|---|---|---|
| 2019 | 10.6% | 152 | 1.00 | 1.00 | base | 1.00 (GBP 81) |
| 2020 | 9.5% | 93 | 0.61 [0.26-1.23] | 1.14 | MET | not read |
| 2021 | 10.9% | 114 | 0.75 [0.32-1.51] | 1.15 | MET | 1.24 |
| 2022 | 10.6% | 146 | 0.96 [0.48-2.21] | 1.38 | MET | 2.55 |
| 2023 | 11.6% | 209 | **1.37 [0.69-3.17]** | 1.87 | **MET** | 4.54, NOT MET |
| 2024 | 10.8% | 166 | 1.09 [0.52-2.49] | 2.21 | MET | 2.20 |

The single captures read 2023 at x1.24 (default dice) and x1.49 (seed 2), against x4.00 for the
20 Oct default-dice capture. These are points only.

Graded against the rule:
1. **Primary: the NOT MET is not shown at HEAD.** The pooled 2023 interval [0.69-3.17] contains
   Ofgem's x1.87. By the rule, no cure or driver change is made on it.
2. **The retreat holds.** The 2024 point (x1.09) is below 2023's (x1.37) and below Ofgem's x2.21.
   The world still falls in 2024 while Ofgem's rises, so the path is still not matched. The
   interval is too wide to call that a failure.
3. **The level moved.** GBP 152 per behind account at 2019, against 81 on 20 Oct. It is now about
   3.6x below GBP 553, not 7x. The behind share rose from 6.6% to 10.6%.
4. The crisis step shrank in pounds as well as in the index. 2023 is GBP 209 per behind account,
   against 366. The index falls from both ends: the base doubled, and the 2023 level fell.

**The prediction was wrong on two of its three parts. Kept beside the result:** "the 2023 point
stays above x3" (it is x1.37); "the lower bound stays above 1.87" (it is 0.69); "2024 retreats"
(right). I cannot say which of the 36 `simulation/` commits between the pin and f9fd26c18 moved
the level or the step. More than one changed, and nothing here separates them. One new feature
is not explained: 2020 falls below 2019 (x0.61), both in pounds and in heads (x0.90). Ofgem's
index rises to x1.14 that year. The interval [0.26-1.23] is too wide to grade that as a miss.

What stands now: the world's level is low (about 3.6x). Its 2021-24 shape is inside Ofgem's on
every year, on intervals that would also hold a flat line. A shape claim, either way, needs more
debtors than 361 accounts give (about 38 behind per Q4).

### 7.2 The desk chases the bill the supplier issued, not true consumption (2026-10-28)

**What the desk's figure is.** The collections desk's "overdue" is the sum of bills the account has
not paid by their due dates. §1 defines the debt as "a sum the supplier has billed". §5 says the
supplier cannot see "the true consumption behind an estimated bill". So every pound the desk
chases is a pound on an issued bill, including its VAT, less what the bill asks of someone else:
- the unnamed occupier's or the owner's share of a change-of-tenancy month (B7);
- the EBSS credit the account received that month, unless the occupier's deemed account held it.

A bill the pre-bill gate held was never sent, so it is owed by no one yet.

**What the code did.** `run_phase2b._post_month_bill` posted the triad (the household's payment and
the desk's ledger) the month's settled revenue: true kWh, before VAT. That is a sum no bill states,
and it is also a wall breach, because ground truth reached the company's ledger. C3, March 2017:
GBP 30.10 chased against a GBP 28.85 bill. On the 1691ec0ecd book this is at least 2,886 of the
10,180 page breaches of `INV_OVERDUE_WITHIN_PAGE_BALANCE`
(`docs/staging/SEAT_FINDING_THE_PAGE_PRINTS_MORE_OVERDUE_THAN_IT_SAYS_IS_OWED_ON_493_OF_752_HOUSEHOLDS_2026-10-28.md`).

**The choice, and why.** The same as the in-loop DD review on 13 Oct
(`a_suppliers_annual_dd_review_is_sized_from_its_own_issued_bills_not_true_consumption_2026-10-13.md`):
the loop asks the supplier's own assembly door for the month's bill
(`run_phase4c_on_phase2b.build_monthly_bills` over the leg's settled rows through the month, then
`issued_bills`). The named payer's ask is then the arrears engine's own rule
(`arrears_engine.payer_ask_gbp`), so the desk, the household's payment and the page ledger price
one bill one way. A leg that left is billed with its closing read, as the published run bills it.
The household pays the bill it received. The world's payment draw therefore weighs the same pounds.

**Cost, and its bound.** A monthly rebuild over every leg's rows is quadratic in the run's months.
The stop-notice board already rebuilt each DD leg's bills monthly. The desk's ask for month m is
the board's ask at m+1, so one memo keyed (leg, cutoff) serves both
(`dd_collection_book.StopNoticeBoard.issued_bills_before`).

**Not established.** Whether a leg's in-loop bill equals the published bill on every month. The
in-loop build sees one leg's rows. The published build sees the whole book, the experiment
policy's switches and the theft screen's tenancy links. The fresh run's re-grade of the overdue
rows measures the residual, and this does not assume it is zero.

### 7.3 A credit bill is a credit on the desk's ledger; one write-off date is a chosen convention (2026-10-29)

**Knowledge:** debt_and_collections

**A credit bill.** A supplier that issues a negative bill owes the customer that sum, and the next
bill is net of it (the page nets it). The run posted `max(0, ask)` to the desk's ledger, so a credit
bill left no trace. It now posts an invoice-less `ADJUSTMENT_CREDIT`, which the allocation applies to
the oldest open items. It is not cash: it never enters the allocations or the cash-conservation
control. The desk and the page now net one account's credit against its next bill. Both fuel legs
share one billing account on the desk, as they do on the row's "owed", so a credit bill on one fuel
nets against the other's debt on both sides.

**The household is asked the net bill (2026-10-29).** The note alone was half of it: the household
still paid the whole next bill, so the credit stayed unused on the desk until it took money off a
later unpaid bill that the page still showed owed (SYN-2016-083: -28.53 in Jul 2017, then 28.53 off
a Jan 2019 failed bill). The page's rule (`arrears_engine.resolved_settlement`, SLC 31H.12) is the
one the triad now follows. A credit bill nets that fuel's oldest unpaid bill if there is one.
Otherwise it waits for that fuel's next bill, and the household is asked, and pays, the rest.
~~Not established: a credit that meets an open bill smaller than itself. The page holds the rest
for the next bill. The triad leaves all of it to the desk's oldest-first allocation.~~
*Answered 2026-11-04, from the traces of PROS-2016-0020g, SYN-2016-291, OCC-81b87bae7becg and
SYN-2016-380 on the 4669d77ddd book.* Both sides already carry the rest forward, and the triad
and the engine agree. The 23.43 credit paid PROS-2016-0020g's 13.43 bill in full and left 10.00
waiting. INV9317 asked 5.06 in the triad, and the engine netted the 10.00 there too. The page kept
the 10.00 for good for a different reason. **A household's later settlement of a bill carries what
that bill asked**: its face less the credit waiting when it was collected. That is the cash the
triad sends across (`live_payment_triad`, the settlement event is the collection event). The engine
priced the settlement at the bill's face, or at what was still left on it. A bill that asked 0 then
became a 13.43 phantom repayment. Because the engine labels the whole waiting credit with its
latest kind, the 10.00 then read as a repayment, which the page does not net off a paid bill.
SYN-2016-380 is the other side of the same rule. Its Sep 2019 bill asked 84.32 after a 46.75 credit.
A 2020 credit then cleared it, and its 2021 settlement carried 84.32 oldest-first onto a later
bill. The desk chased the 16.80 that left, while the page had priced the settlement at face and
netted it all. So **the settlement is priced at what the bill asked**
(`arrears_engine.balance_settlement_from_outcomes`). A settlement that arrives before its bill
opens keeps the face, as before. The cross-fuel question does not arise: once the remainder is
used up, nothing stands on one fuel's page to net against the other's missed bill.
A credit bill partly inside the occupier's window is the deemed account's for the occupier's share,
as a charge is. The engine credits the named payer (1 - share). The page printed the whole credit on
the payer, and the occupier's share stood there as credit nothing drew (OCC-81b87bae7becg, 3.20).
~~*Open, not changed here:*~~ *Changed 2026-11-05.* Counted on the fd91027799 book first:
29 credit-bill months and 5 fully credited bills drew a "failed" collection. 25 settlements carried
£1,497.46 more than was still open on their fuel. 3 of those excesses relabelled a credit remainder
(£299.35). Detail:
`docs/staging/SEAT_FINDING_THE_WORLD_PRESENTS_A_NIL_DIRECT_DEBIT_AND_SETTLES_BILLS_ALREADY_CLEARED_2026-11-05.md`.
- **Nothing due, nothing presented.** GAP: no published source was found (Bacs or supplier practice).
  This is taken as a stated belief from strong logic. A DD is a pull for a stated amount, so an
  amount of £0 submits no item, and there is nothing for a bank to return. A credit bill, or a bill
  a waiting credit paid in full, is settled by the credit on its due date. The triad now draws no
  outcome for it, presents no collection, and queues no settlement (`live_payment_triad.
  record_period`, `nothing_due`).
- **The household repays the balance it is told, never more.** GAP: no published source was found
  on whether a household in arrears clears its whole balance or one bill at a time. The smallest
  change is the one taken here. Each settlement keeps its per-bill draw and date, and carries the
  lesser of what the bill asked and what is still open on that fuel's contract on the day it lands.
  The engine prices it that way, and the triad sends that cash, from one walk
  (`arrears_engine.open_on_contract_gbp`). Plan instalments are not in the triad's walk. The plan
  book is off on every shipped world, so this is named rather than built.
- **Pooled credit keeps each sum's kind.** The engine's waiting credit is now a list of sums, oldest
  first, and each sum keeps its own kind and period. A repayment's excess no longer relabels a credit
  bill's remainder, which the page nets.

**The write-off clock. GAP, and a choice.** Section 2.7 lists the close-to-write-off clock as not
established (supplier policy, said by Ofgem to differ), and Centrica's Note 17 records enforcement
continuing after the accounting write-off. No published date exists. The design choice the seat
takes: the company's own write-off act is the one date, because the write-off is the supplier's
accounting decision. The page's arrears history and the P&L read it, and the desk's journey stops
chasing a balance the company has written off (pursuit by a collection agent after the write-off is
a separate, labelled stage, not the in-house desk). This is a choice, not a finding: a different
clock changes bad-debt timing, and nothing here establishes the value of the clock itself.

**Built (2026-10-29).** The date is the company's sweep date, a year after the final bill
(`company/billing/arrears_engine.closed_account_write_off_date`, labelled convention
`CLOSED_ACCOUNT_WRITE_OFF_AFTER_FINAL_BILL_DAYS`).
- **The desk** writes the closed balance off on that day inside its own walk
  (`CollectionsJourneyDesk._write_off_if_closed`, rule `CLOSED_ACCOUNT_RULE`), and the journey
  ends there. The sweep could not run in the loop because bills post in term order, but the desk
  only walks an account as far as its ledger is complete, so inside the walk the check is sound.
  The month-end sweep after the loop stays as the backstop and now finds nothing the desk took.
- **The page and the P&L** read the same date through
  `company/interfaces/collections_communication.closed_account_write_off_date`
  (`WRITE_OFF_DATE_CONVENTION = "company_closed_account_write_off"`). *Corrected 2026-10-29:*
  this bullet said the P&L reads the date too, and that a leaver's charge would move where the
  account has a record in the new date's year. Measured, no account does, and the P&L does not
  read the date: it books the loss in the exit year whatever the date (s.7.4). The page and the
  desk read it.
- **Recovery.** The world's walk applies no payment to a closed balance in the chase year, so the
  post-write-off recovery stays at the whole expected recovery (1 - the final-bill >90-day coverage),
  booked after the write-off. Reading q3 (~5p, what is left after a year's chase) would assert the
  chase recovers nothing. GAP: the world has no household response to a leaver's dunning.
- **Not covered.** A dual-fuel account where one fuel leaves and the other stays: the page writes
  the leaving fuel's debt off, while the company's account is still billed and so is not closed. A
  balance whose write-off date falls after the run's end is open on the page and the desk, and
  charged on the P&L (on its last record), as every leaver's is: s.7.4.

### 7.4 The P&L books a leaver's loss in its exit year: an expected loss at close, not the write-off date (2026-10-29)

**Knowledge:** debt_and_collections

**What practice says (ESTABLISHED).** Ofgem's bad-debt charge is provisions plus write-offs
(Appendix 2, Dec 2024, s.2.4). Under IFRS 9 the loss on a receivable goes to the P&L when it is
expected: a credit-impaired balance is provided against, and a later write-off only uses up the
provision. It does not hit the P&L a second time. Centrica provides 84% of final-bill receivables,
87.8% past 90 days (s.1, P5; Note 17). Its residential charge was £285m in 2025 against £74m
written off (s.2.6). For a closed account, the P&L moment is the close, not the write-off date.

**What our P&L does (MEASURED, 2026-10-29).** `simulation/arrears_engine._row_for` books any
(customer, year) figure dated after the account's last settlement year on that account's last
record. A leaver has no record after it leaves, so its close write-off books in its exit year.
- Both books were measured: `fresh-run-0b2879ef7d` (final-bill due date) and
  `fresh-run-209c3350ab` (the company's date, a year after the final bill). On each, 143 leavers
  carry a close write-off of £11,866.17.
- Under the company's date, all 143 are dated after the exit year, and all 143 book in it.
- Under the final-bill due date, 131 (£11,410.75) fall in the exit year and 12 (£455.42) after it.
  Those 12 book in the exit year too.
- So `bad_debt_gbp` per customer-year is identical between the two books by construction. Probe:
  `/var/tmp/wo-year-probe/probe.py`.
- The recovery is booked the same way. On the 209c book it is £1,447.60, 12.2% of the write-off,
  which is `1 - prov_coverage_final_bill_over_90d`. It is dated after the write-off, so it books
  in the exit year as well (none unbooked).
- The exit-year net charge is therefore 87.8% of the closing balance. That is a provision at close
  at Centrica's final-bill coverage.

**The basis, stated.** The P&L books a leaver's debt as an **expected loss at close**: the unpaid
balance, net of its expected recovery, in the account's exit year. That is a provision, and it
matches published practice. The write-off date is when the balance is **derecognised**. The page's
arrears history and the desk carry that date (s.7.3), and it moves nothing in the P&L. So the
choice of clock in s.7.3 changes the page and the desk, never the bad-debt charge. A 2025 leaver
whose write-off falls after the run's end is charged in 2025, as practice would charge it.
`BAD_DEBT_BASIS` used to say "write-offs only". It now names the close leg as a loss at close, and
the stayer leg (statute-barred, dated in-life) as a write-off. Stayer provision stays a declared
gap (leg 4b, C1).

**Not established (GAP).** Real suppliers provide in steps: on ageing, at the final bill, then
true-up at sale or write-off. Ours books the whole expected loss at once, at close. Its timing
within the exit year is the last record, not the final bill's date. Whether the recovery share
should be booked when the recovery comes in (cash basis) rather than inside the expected loss is
the accounting choice above. No supplier publishes the split.

---

### 7.5 When a bill counts as missed: the day after its due date, on the page and at the desk (2026-10-29)

**Knowledge:** debt_and_collections

**What the rules and published practice say.**
- **No licence condition defines a "missed payment".** SLC 27 sets what a supplier must do once it
  has reason to believe a customer has difficulty paying (identify it, offer an arrangement that
  takes account of ability to pay). It sets no day on which a bill counts as missed. **GAP**,
  confirmed this pass.
- **Ofgem's own clocks are stocks, not a "missed" event.** "In arrears" is a bill unpaid for more
  than 91 days with no arrangement. "In debt" is an arrangement lasting more than 91 days (s.1;
  *Debt and arrears indicators*). Energy UK's 30-day measure is the one the cap's bad-debt allowance
  uses. Neither is a day on which a bill is first missed.
- **The payment EVENT is dated at the due date** (s.1; `gb_domestic_bill_payment_failure_and_arrears_prevalence.md`,
  items 1 and 2). A DD presentation the bank returns is a failed collection on the day it fails. A
  pay-on-receipt bill is late against its own due date.
- **Published practice reads it the same way.** British Gas, *What happens if I don't pay?*: "If your
  Direct Debit is returned by the bank, we'll try to collect it again – usually around 14 – 30 days
  later", "we'll always write to let you know", and "If your payment fails for a second time, we'll
  have to cancel your Direct Debit and send you a bill instead"
  (britishgas.co.uk/help-and-support/struggling-to-pay/what-happens-if-i-dont-pay, read 2026-10-29).
  The return is acted on when it happens. The 14–30 days is when the money is asked for again, not
  when the payment starts to count as missed.
- The reminder at T+7–14 days in the dunning sequence (s.4) runs from the due date.

**The 30 days.** The Bacs window is the period inside which a returned DD may be re-presented (up to
twice, within 30 days of the first presentation; `how_a_gb_supplier_decides_to_write_off_a_failed_payment.md` (a)).
It is a retry window. INV_PAYMENT_RECORD_RECONCILES_TO_COLLECTIONS_DUE used it as the end of a
"collection window", and extended it to standard credit as a labelled belief.

**The choice the design makes.** A bill is missed **from the day after its due date** if no payment
landed on it by that date. A later payment does not un-miss it, though it cures the journey.
- One function holds this: `company/billing/collections_journey.missed_on` / `bill_missed`.
- The collections desk opens its journey on that day.
- The household summary's "N of D bills paid, R returned, M missed" (`tools/generate_explore_cast.payment_record`)
  counts the bill as missed from the same day.
- A returned DD counts in R on the day it is returned.

Before this, the page waited 30 days past the due date. On the third cold read, SYN-2016-356 printed
"0 missed" at its own "Missed a payment" moment. The invariant row now reads the due date. Its runner
keeps its own reading of the row's text, and does not import the function it grades.

**What it moves (MEASURED, 2026-10-29).** Pre-registration and the result:
`docs/staging/records/SEAT_PREREGISTRATION_ONE_DEFINITION_OF_A_MISSED_PAYMENT_ON_BOTH_BOOKS_2026-10-29.md`.
- On the 209c3350ab pages, 98.1% of DD bills are paid on or before the due date, so DD settlement
  lag does not inflate the count.
- About 1,200 bills, mostly standard credit paid 1 to 30 days late, now print as missed where they
  used to print as paid. An energy reader would call them missed.

**Not established (GAP).**
- How a **part-paid** bill should count: the counter calls it paid if any payment landed on it by
  the due date, while the row counts it missed. Not published.
- Whether a supplier's own customer-facing "missed payments" count includes a DD that was returned
  and then collected on re-presentation within the window. The design counts it missed, because the
  first collection failed. No supplier publishes its counter.
- A practitioner check (K4) on whether any GB supplier allows a grace period before it treats a
  pay-on-receipt bill as missed.

### 7.6 A journey closes when nothing due is still owed, not when a payment lands on the due date (2026-10-29)

**Knowledge:** debt_and_collections

**The case.** SYN-2016-550 on the 209c3350ab book. The household pays each new bill in full on its
due date and never pays down about £258.83 it already owes. The desk ages the account as a rolling
balance, oldest bill first (§2.5a). On each due date the day's payment clears every older bill, so
the £258.83 that is left sits on the bill due that day. That bill is "0 days overdue", so the desk
closed the journey "Debt cleared" (15 Dec 2024 is one of these). The next day the same £258.83 opened
a new journey as a fresh missed payment. The balance never went down.

**What the rules and published record say.**
- **No licence condition or Ofgem decision says when a supplier's collections case closes. GAP**,
  searched this pass. SLC 27 requires the supplier to act on a customer's difficulty paying, and to
  act before arrears build up where it can see them coming. A rule that resets the case every month
  while the balance stays the same means the case never moves up the ladder. That works against the
  duty.
- **A debt stays owed until it is paid, written off or statute-barred.**
  - The bar is 6 years, and a part-payment or an acknowledgement restarts it (Limitation Act 1980
    ss. 5, 29(5); §3).
  - A credit customer whose debt is more than 28 days old can be objected to on a switch (SLC 14;
    §1 P8). Paying the current bill does not settle that debt.
- **Oldest-first appropriation is the domestic default** (`account_hierarchy_payment_allocation.md`
  s1). Read that way, this household is one bill behind (§2.5a), not clear.
- **What a supplier must do with an old balance it still holds.** It must carry the balance, chase
  it under SLC 27 (contact, an affordable plan, and a prepayment meter only by Consent), and end the
  case only on one of these:
  - payment;
  - an agreed arrangement;
  - a write-off under a named rule (§7.3; the statute bar).

  How long a supplier keeps a case open on a balance that rolls forward and does not age:
  **GAP.** No supplier publishes this.

**The choice the design makes.** The desk reads the ledger with the day's cash already landed, so a
bill due today and still unpaid under FIFO will be missed at midnight. The journey therefore cures
only when no bill due on or before that day is still owed under FIFO
(`company/billing/collections_journey._owes_a_bill_due_by`). A bill whose due date is later does not
hold the journey open. A household that pays everything it owes on the due date cures that day.

**What it moves (MEASURED on the 209c3350ab book's journey record, 2026-10-29).**
- Before: 3,413 journeys exited "cured". 2,510 of them did so on the due date of a bill still owed
  (`days_overdue == 0` with a positive balance). That covers 239 of the 394 accounts with any
  journey, and 2,295 of those journeys reopened the next day.
- The other 903 cures are kept: 512 had nothing owed, and 391 owed only on a bill not yet due.
- Prediction for the next fresh run, filed before it runs:
  `docs/staging/records/SEAT_PREDICTION_THE_DESK_CURES_NOTHING_ON_A_DUE_DATE_IT_STILL_HOLDS_2026-10-29.md`.

**The page and the desk allocate cash differently.**
- The household page matches each payment to an invoice number. So SYN-2016-550's page shows £71.31
  (electricity, Nov 2018) and £187.53 (gas, Dec 2023) unpaid for years.
- The desk works FIFO on one balance, so it sees the same pounds as about a month old.

Either way the household owes the money. The Explore debt slot's fourth check refuses a "cleared"
or "repaid" ending while the page's own balance at that moment is still owed. Which allocation the
page should print is a separate question, not settled here (GAP).

**Across fuels, and a repayment larger than the debt (PROS-2020-0191, 85b044be54 book, traced
2026-11-02).**
- **The desk holds a dual-fuel home on one account.** Its overdue view was £126.09: £40.73
  electricity (INV17575, DD returned Oct 2023) plus £85.36 gas.
- **On 16 Jan 2025 the world's later settlement paid the gas bill's issued face.** INV17624 was
  £170.74, already reduced to £85.36 by an £85.38 credit bill. The gas leg received about £191.57
  that day. Its record's `balance_gbp` is −£106.19, which is £85.38 plus about £20.8, the face of
  INV17641. That bill had already been repaid on 6 Aug 2024. A second settlement of it is
  consistent with this but not established.
- **What each record did with the cash.**
  - The desk nets the surplus across fuels on its one balance, so it cured that day. That is
    right by its own rule.
  - The page books only the surplus that met a case. "A repayment's excess was never shown as
    money in" (`generate_billing_ledger.py`), so the page shows the £40.73 still owed.
  - Neither record is wrong by its own rule. **The input is wrong:** a household settling a bill
    pays what is left on it, not its face once a credit or an earlier payment has reduced it.
    That is a world-side defect (`world_payment_truth.repayment_rows` prices a `settlement` at the
    bill's issued amount, and the triad's crossing carries the bill event's amount). It is filed,
    not fixed here.
  - **Fixed 2026-11-04 (8befb331b).** A settlement now names its bill, and the engine prices it at
    what is left on that bill while the bill is open. A settlement that arrives before its bill opens
    keeps the face. Found again on SYN-2016-269: an 85.95 spill onto the next bill, worth 39 desk
    steps on the overdue row.
- **Whether a credit or payment on one fuel may discharge the other fuel's debt: GAP.**
  - SLC 27.16 defines Credit per Domestic Supply Contract. The world nets per fuel on that reading.
  - Many suppliers run a dual-fuel home as one account, which is the desk's reading
    (`account_hierarchy_payment_allocation.md` s1, balance-based).
  - No licence condition or Ofgem decision found here settles cross-fuel appropriation. It is a
    practitioner question once the overpayment is gone, because only then does it change an
    outcome.

### 7.7 Selling a written-off debt or having an agency work it: whose choice, on what (2026-11-19)

Say what it is first. **Working** a debt means the supplier keeps owning it and pays a debt
collection agency (DCA) a commission on what the agency collects. **Selling** it means the
debt is assigned to a debt purchaser for a lump sum per £ of face value. The purchaser then owns
it and keeps whatever it collects. These are two different quantities. One is a recovery share
that depends on the debtor and arrives late. The other is a price fixed on the day of sale.
`q3_debt_sale_price_share_of_face` is the second, and it is not a recovery share.

**What is published (ESTABLISHED).**
- Suppliers do sell written-off energy debt. Centrica ARA 2017 Note 17 records £5m of proceeds,
  but not the face value sold (`assumption_toggles.yaml`, `q3_debt_sale_price_share_of_face`).
- A creditor sells debt "at a lower price for a lump sum", and the purchaser becomes the legal
  owner (StepChange, *Can debts be sold on?*). An agency normally takes no assignment and charges
  a fee or commission on recoveries. A creditor uses one when it cannot reach the debtor, cannot get
  the debtor to cooperate, or wants to outsource collection (HMRC VAT Finance Manual VATFIN3255;
  sale and assignment: VATFIN3215).
- Purchase prices for unsecured consumer debt across all sectors run 5.4p–9.3p per £ (Lowell 2013,
  Arrow Global 2017; the register's low and high). No energy-specific price is published.
- After a closed account's balance is aged, a supplier expects to recover about 12p per £: one minus
  Centrica's final-bill >90-day coverage, 0.878 at 2025 (range 0.755–0.896). The company already
  holds this figure as `company/finance/cash_forecast_provision.PRIOR_POST_CLOSE_RECOVERY`.
- Sellers segment what they sell, and they exclude "accounts not eligible for sale due to sensitive
  circumstances". A broker sells to a panel with "segmentation aligned to seller's core
  requirements, purchaser appetite and portfolio composition" (TDX Group, Equifax, *Debt Sale*
  brochure, read 2026-11-20). So in practice, which debts are sold is a per-debt choice, and
  vulnerability is a reason not to sell. This is practice description from a broker, not a rule.
- UK purchasers have collected about two times what they paid over 84 months, falling below two by
  2014 (L.E.K., *Why the UK Debt Purchase Market is Sustainable*, Executive Insights XVIII/1). At
  5.4p–9.3p that is about 11p–19p per £ collected, which brackets the 12p above. The two
  published routes agree; neither is energy-specific.
- Money Advice Trust (response to Ofgem's affordability and debt call for input, 2024) names debt
  sale and DCA use as practices that still cause concern. No Ofgem licence condition on selling
  domestic energy debt was found this pass.

**What is not published (GAP).**
- Any GB supplier's rule for WHICH debts it sells and which it works. Nothing was found on age,
  balance or contact history. On a vulnerability flag, the only published practice is a broker's
  general one, given above: sensitive circumstances are excluded from sale (corrected 2026-11-20;
  this line said nothing was found). The register already says so: "No company
  DCA-versus-sale decision exists".
- DCA commission on energy debt. The illustrative 15% was removed on 2026-10-08.
- An energy debt-sale price.

**Which observables could decide it.** All of these are on the supplier's side of the wall: the
balance written off and its date; whether the account is closed or statute-barred (the write-off
leg); the supplier's own contact and arrangement history on the account; the supplier's own
expected recovery (its provision coverage, then its book's observed recovery); and a purchaser's
quote. The household's income-stress path is not among them. Before this date the world used it
to choose: `debt_archetype == "AVOIDANT"` was sold. That was access, not inference
(`docs/staging/done/SEAT_FINDING_THE_WORLD_CHOOSES_WHICH_WRITTEN_OFF_DEBT_IS_SOLD_FROM_A_LABEL_THE_SUPPLIER_CANNOT_SEE_2026-11-19.md`).

**The design's choice, and why.**
- The decision is the company's: `company/billing/collections_journey.sells_written_off_debt`,
  which the world reaches through `company/interfaces/collections_communication`. The world keeps
  the price on offer (the register row) and the proceeds.
- The rule: sell when the offered price per £ is above the company's own expected recovery per £
  on a closed, aged balance. Otherwise work the debt. With no offer (`None`, as today), work it.
- No commission is taken off the agency side, because commission is a GAP. That makes working look
  better than it is, so the rule sells less than a supplier who knows its commission would. This
  errs against selling (F11). It is stated, not hidden.
- The rule is the same for every debt. The company has no per-debt recovery estimate yet. One
  built from contact and arrangement history is the next step, and it is named here as owed, not
  done.
- At real inputs (printed 2026-11-19): expected recovery 0.122. Offered price 0.054, 0.070 or
  0.093 (the published range) gives WORK. 0.122 gives WORK (not above). 0.15 gives SELL. So at
  any published purchase price, a supplier using this rule sells nothing. Whether that matches
  practice cannot be told: Centrica's £5m of proceeds comes with no face value.

**Why the per-debt rule is not built yet (measured 2026-11-20).** In the world, a worked debt
recovers `post_write_off_recovery_share()` × face, which is 0.122 for every debt. Its archetype
argument is not read, and no debt observable moves it. A sale is one register price for every debt.
Both options are a constant share of face, so the best choice is the same for every debt. A
per-debt estimate would either learn a flat share or assert a spread nobody published. There is a
second problem. The company's 0.122 and the world's 0.122 are read from the same register row
(`prov_coverage_final_bill_over_90d`), so the company's belief equals the world's truth by
construction, and the world cannot defeat this choice. World first (W7): the world's recovery after
write-off must vary with something a supplier can see, and be drawn apart from the company's prior.
Only then does a per-debt rule have anything to find. Evidence for that variation: Energy UK Fig. 5
(s.2.5) splits recovery by age, at under and over 12 months. It covers arrears, with an undisclosed
definition, and not written-off closed balances. **GAP:** published GB energy recovery after
write-off, split by contact, arrangement history, balance or age. **GAP:** an energy debt-sale price
split between paying and non-paying portfolios. A company-side learned estimator was built by a
parallel draw of the same item, before this measurement reached it. It is gated, but not landed,
at branch `knife3-per-debt-sale` (9fcd4a53fa). It reads a cell off the company's own ledger at
the last bill: months unpaid at close, and whether arrears were carried into the final bill. Each
cell is shrunk to the book-wide figure, so in a flat world it is flat. It also never sells a debt
the company flags as sensitive. It is held for the world-first successor, not landed now: in this
world it could not fail in-run. The sensitive-circumstances exclusion is the one per-debt rule the
evidence supports without a varying world, and it should land with that successor. Finding:
`docs/staging/SEAT_FINDING_A_PER_DEBT_SALE_RULE_HAS_NOTHING_TO_DISCOVER_WHILE_THE_WORLD_RECOVERS_ONE_SHARE_OF_EVERY_DEBT_2026-11-20.md`.

**The world's recovery now varies with the debt's age at close (2026-11-20).** A further pass
looked for recovery after write-off split by something a supplier sees.
- *Age, ESTABLISHED in direction, every source agrees.* Energy UK Fig. 5 (s.2.5): debt over 12
  months old recovers 31%, 15% and 9% against 60%, 56% and 38% under 12 months (2022-23 to
  2024-25), so 0.52, 0.27 and 0.24 of the younger debt. Centrica's closed-account coverage rises
  with days beyond invoice (s.7.7 above; 0.316, 0.576, 0.878), but its last bucket is open at
  90 days, so it does not split written-off debt. Ofgem's bottom-up debt-cost method would use
  "debt levels by debt characteristics (ie age of debt, payment method and live/final)" with
  "historical data on supplier recoverability rates" (Appendix 2, Debt-related costs, Dec 2024).
  So the rates exist and are not published. Economic Insight for Yorkshire Water (PR24
  Appendix 8e): "the older the debt gets, the less likely it is to recover it".
- *Age since charge-off is a different quantity.* The FTC's price regression (*The Structure and
  Practices of the Debt Buying Industry*, Jan 2013, Table 7; US, 3,399 portfolios) puts 3-6 year
  debt about 4.8 cents per dollar below debt under 3 years, against a baseline of 7.9 cents. 6-15 years is 5.7 cents below and
  15+ years 9.2 cents below. But the FTC measures age "since charge-off rather than the time since
  default" (p. 42). Here that is the delay from write-off to placement, which is one company date for
  every debt, so it does not separate debts.
- *Balance: no effect is the evidence.* FTC Table 7 finds no significant price difference by face
  value. The world does not vary recovery by balance. That is not an omission.
- *Contact and arrangement history, and paying versus non-paying sale prices: still GAP.* Nothing
  was found for GB with figures. A consumer site says a non-paying debt "may have been sold for
  very little, just a penny or two in the pound", and one under a payment plan "for more" (Debt
  Camel). That is directional only. The FTC also finds debt already worked by a contingency agency
  sells 1.4 cents lower.

**The design's choice.** A closed account's bill that was more than 12 months overdue when the
account closed recovers `post_write_off_recovery_aged_over_young` (0.52, range 0.24-0.52)
times the register share. A younger one recovers the register share. The age runs from the bill's
own due date to the final bill, which the supplier reads off its own ledger. The 12-month split is
Energy UK's own cut, not a chosen threshold. 0.52 is the least steep published year: the
flattest gradient gives a per-debt rule the least to find (F11). The register share stays anchored on
the younger cell. Centrica's 0.878 covers older balances too, so the true younger share is
higher, and the world's book-wide recovery sits below the company's prior. On book 67d454905c,
64 of 240 close-leg debts (GBP 1,975.50 of 8,794.84) are aged. The world recovers 0.109 per GBP
against the company's 0.122. At 0.24 it is 0.101. So the company's belief is no longer the
world's truth by construction. The world now has a real split for a per-debt rule to find. *(This
line also said the held branch's estimator, keyed on months unpaid at close, would find it. It did
not: see the next paragraph. Corrected 2026-11-20.)* Still owed: drawing the register share itself per world
from its range (0.104-0.245), rather than reading the default. That is a change to the
baseline world, so it goes with the curriculum record, not here.

**The held per-debt rule, replayed on the varying world (2026-11-20): it does not land.** The
branch `knife3-per-debt-sale` (9fcd4a53fa, now on origin) was replayed on book 67d454905c, under
world f696fca4eb. The company's book was rebuilt from the billing ledger: bills, successful
payments, and the agency's remittance posted as cash on its own date. The predictions were written
first (finding below). There are three faults, and each is definitional:
- *Window.* The world writes a close-leg debt off at final bill +365 days, places it at +30 and is
  paid at +180. So the remittance arrives 575 days after the last bill. The company learns
  post-close cash in the 365 days after the last bill. 0 of 215 remittances fall inside that
  window.
- *Denominator.* A cell's figure is customer cash over the whole balance owed at close, and most
  of that balance is paid by the customer before write-off (582 closes, 215 written off). The
  rule applies it to the written-off remainder, which by construction is what the customer did
  NOT pay. Cells read 0.03 to 0.92.
- *Cut.* The world splits by the age of the oldest unpaid bill at close (over 12 months). The
  cells split by consecutive months unpaid, capped at 3. Aged debts sit in cells (0, carried),
  (1, carried), (2, carried) and (3, carried), and in each of them aged and young debts get the
  same figure.
At 0.054, 0.070 and 0.093 the rule sells the same 149 debts (GBP 5,991.86 of 8,186.81), all
in cell (3, carried) at 0.033. 118 of them (GBP 5,005.58) are young, and the world recovers
0.122 on those if they are worked. So the rule would sell at 5.4p debts that are worth 12.2p. With
the window widened to 600 days in the replay only, cell (3, carried) reads 0.084. Nothing then
sells at 0.054 or 0.070, and the same 149 sell at 0.093. The denominator and cut faults remain.
**What lands:** only the sensitive-circumstances exclusion. `sells_written_off_debt(...,
sensitive=True)` never sells, at the rule and at the door. No world caller passes the flag yet. The
company's Priority Services Register is not in reach of the post-run recovery stage, so in-run the
exclusion is reached by tests only. That is stated, not hidden.
**What a successor needs:** an estimate learned on the written-off remainder and the agency's
remittance, over a window that covers placement and outcome, and cut by the oldest unpaid bill's
age at close. That age is what Energy UK publishes. It is read off the company's own ledger
(`fifo_unpaid_bills`).
Finding: `docs/staging/SEAT_FINDING_THE_HELD_PER_DEBT_SALE_RULE_LEARNS_A_WINDOW_THE_AGENCY_NEVER_PAYS_INTO_2026-11-20.md`.

**The successor: one debt per written-off bill, learned over the agency's own lag (2026-11-20).**
Choices the design makes, and why:
- *The unit is the written-off bill.* The company's write-off is a `WRITE_OFF_CREDIT` carrying the
  bill's `invoice_ref`, and the agency's remittance is cash earmarked to it (`remittance`). Its
  recovery is that cash, received after the write-off, over the amount written off. Customer cash
  before write-off is no longer in it.
- *The window is learned, not set.* It is the longest gap between a write-off and cash against it
  that the book has seen (210 days on 67d454905c: placement +30, outcome +180). Placement is not
  read, because write-off to cash spans it. No simulation constant is read. A debt is resolved only
  once that lag has passed. Before the first remittance, nothing is resolved and the published
  prior stands.
- *The cut is the bill's own age at close:* over or under 12 months past due (issue + payment terms)
  at the account's last bill. This is Energy UK Fig. 5's split. **Correction to the line above:**
  "the oldest unpaid bill's age, read off `fifo_unpaid_bills`" was wrong. FIFO credits a customer's
  payments to the oldest bill. The supplier's collections cases, like the world's, are per invoice,
  and the unpaid one is often the old bill while later bills were paid. An account-level FIFO cut
  put 23 aged debts in the young cell. Accounts holding several write-offs mix aged and young bills
  (7 of 73), so a per-account cut cannot separate them either.
- Shrinkage is unchanged in shape. A cell is shrunk to the book-wide figure, which is shrunk to the
  0.122 prior, each with one debt's weight. The provision's own post-close figure
  (`post_close_recovery`, closing balance over 365 days) is untouched. It answers a different
  question, what a closed balance yields in total, and nothing in this change re-measures it.
Replay (book 67d454905c, world f696fca4eb, learned at 2025-07-04): lag 210 days; 198 debts
resolved; young cell 0.1219 (154 debts, observed 0.122), aged cell 0.0645 (44, observed 0.0634).
- At 0.054: SELL 0, WORK 215.
- At 0.070 and 0.093: SELL the 54 aged debts (GBP 1,739.50), WORK the 161 young ones (GBP 6,447.31).
Out of sample (learned at 2022-06-30, applied to the 33 debts written off later), the split is the
same: at 0.070, all 16 aged debts are sold and all 17 young ones worked.
**GAP still open:** in-run, the agency's remittance does not reach the company's book as cash. It is
an informational `recovery_note` in `generate_payment_ledger_data`. Until it crosses as an
earmarked ledger event, the in-run learner resolves nothing and every debt is decided at the prior.
Agency commission is still not deducted.

**In-run, the company's own write-off was the first gap (2026-11-20).** The replay posted each
written-off bill under its ref. The company's own closed-account write-offs did not: the month-end
sweep and the desk each posted one balance-level write-off per account with no ref, which the
learner drops. So even a remittance that crossed would have had no debt to land on. **GAP:** nothing
in the knowledge layer or the regulation commons says how a supplier splits a write-off across
invoices. It is an internal journal choice, and this page has not searched for published practice
on it. What the design chooses, and why:
- *One write-off per invoice still open*, sized by the ledger's own open-item allocation
  (remittance first, else oldest first), which is the same allocation the customer's statement
  uses. Where a credit note or unplaced cash nets the balance below the open items, the excess
  comes off the oldest invoice first, as the FIFO balance takes credit. Where the open items hold
  less than the balance (bills with no ref), the rest is one write-off with no ref. The total and
  the date are unchanged.
- *Read off what was recorded by the write-off day*, like the balance, so a sweep run after the
  run splits as one on the day would have.
`arrears_engine.owed_by_invoice`; tests:
`tests/company/billing/test_a_closed_account_is_written_off_one_invoice_at_a_time.py`. The
remittance crossing is the second step, pre-registered in the finding named above.

**The agency's remittance crosses in-run (2026-11-20), closing the GAP above in code.** The live
triad places each closed-account write-off with the world's agency. The agency's cash (the world's
one cascade: placed at +30, worked to +180, on the bill's own age at close) reaches the company as a
remittance quoting the invoice ref, which is what an agency's remittance statement carries. It posts
as cash earmarked to the written-off bill. Cash dated after the run's end does not cross. The
learner's in-run reading is pre-registered (I1 to I6 in the finding) and is not yet graded on a
book. Agency commission is still not deducted.

**The run publishes the company's debt-recovery record at its end (2026-11-20, `1624411d26`).** The run's
output carries `company_debt_recovery` (`run_phase2b._company_debt_recovery`, reading
`LivePaymentTriad.debt_recovery_record` off the company's own payment-seam ledger after
`company_provision` has posted the write-offs). It holds each write-off with its GBP and invoice ref,
each agency remittance as the row the company received (flagged where no write-off carries its ref),
what the per-debt learner holds at the end, and the sale rule's decision per written-off debt at the
published low, an interior probe and the published high (`debt_sale_price_range`). Nothing from the
world's own record is in it. A failed read is recorded with its reason. This is what lets I1 to I5
be graded on a book; it does not grade them, and this page does not claim they are graded. Tests:
`tests/background/test_the_agencys_remittance_reaches_the_company_book.py`. *(Rewritten 2026-12-07
from an unlanded 20 Nov draft, preserved at `refs/preserved/origin-reconcile-carried-live/
origin-reconcile-4ce2e16f4c`, which named a `company_provision.debt_recovery` key, a
`collections_journey.written_off_debt_record` function and a test that never existed on origin.)*

### 7.8 The 90-day rung waits for an answered plan offer, and is decided again once there is one (2026-12-04)

**What the rules require.** SLC 27.6 and 27.8 order an ability-to-pay arrangement offer before any
recovery step, and 27.8C makes charges not recoverable until 27.5-27.8 are met. §4's fixed point 2
says the same in practice: "SLC 27 contact and a plan offer come before escalation". A prepayment
meter by Consent (SLC 28.22) is an escalation. So the order is offer, answer, then the meter.

**What the code did.** The 90-day rung (`PREPAYMENT_STEP`) took its Consent decision once, the
day the journey reached it. A journey first observed past day 28 reaches the rung with no plan
offered: on origin 32fe27a82f, at the `high` plan-answer row, 5 of the 2017 window's 6 rung
decisions were of that shape (first seen at 61 to 213 days overdue). The gate's 27.8 column rightly
withheld each one. The desk then re-offered the plan at the rung when a further bill was missed,
and the household answered, but the desk never took the rung's decision again. ACC-PROS-2016-0374
declined three re-offers and was never asked about a meter.

**The design choice.** A declined re-offer at the rung is followed by that rung's Consent decision,
taken again through the same gate. It is not taken after an agreed offer, because the journey ends
on the arrangement. It is not taken after an unanswered offer either, because 27.8 would withhold
it again on the same ground. The order check allows a Consent decision after an arrangement offer
only in that place. On the 2017 window this gives two live offers (ACC-SYN-2016-306,
ACC-SYN-2016-003) and a withhold on S&RP unanswered (-0374).

**GAP.** Whether a real supplier re-asks about a Consent meter after every declined arrangement or
waits a set interval is supplier policy and is not published. Re-deciding at each declined re-offer
is the smallest order that SLC 27.8 permits, and the gate's other columns (S&RP, leaver, 27A, own
hold) still apply each time.

---

## 8. Gaps

**Knowledge gaps**, each filed as a gap and not estimated:

| Gap | Where the answer probably is | Route |
|---|---|---|
| Roll rates and cure rates, by stage | Ofgem SOR flows (collected, unpublished); supplier MI | Practitioner (the director); or an Ofgem data request, which is a real-world contact and reserved |
| Plan take-up and keep rate | As above, plus the 2012–14 and 2016 social-obligations reports (not yet read) | Read those reports; ask the practitioner |
| DD return rate (first attempt or net) | Bacs member data; supplier MI | Practitioner |
| Share of the stock that is change-of-tenancy (10–15% or 20–40%) | The two sources disagree and neither gives its method | Practitioner; the responses to Ofgem's CFI when published |
| Debt-sale price and DCA recovery for energy | Debt-purchaser trade press; supplier ARAs (OVO, E.ON UK, Octopus; Octopus's filing is a scan with no OCR here) | A further published-source pass |
| Deceased-customer debt and disputed-debt scale | Not found | Practitioner |
| Bad-debt charge as % of revenue, 2016–2025, by year | Centrica ARAs 2016–2025 (only 2024–25 read here); Ofgem consolidated segmental statements | A further pass. A compilation is feasible |
| Involuntary PPM installs since 2024 | Ofgem PPM monitoring | A further pass |
| Effect of contact strategy and terms in **energy** | No RCT found | Practitioner; the director rules whether the cross-sector evidence transfers |
| The improving-debt-standards decision | Not located | Watch Ofgem |

**Code gaps**, in order of what they block:

1. **Failure incidence is invented.** `_DD_FAILURE_PROB` 3/12/35% on an income-stress tier.
   - It is now checkable against a target: the Ofgem quarterly stock and average-balance series,
     2012–2026, by fuel (§2.1).
   - The world's book should reproduce the shape: arrears share about 2–4% of accounts per fuel,
     the average arrears path, and the post-2023 intensity rise.
   - It should be **graded, not fitted** (baseline/curriculum split: a fidelity reason, blind to
     company results).
2. **No PPM debt** (P4). It is 30–58% of repayers in the published stock. Self-disconnection is
   the observable that stands in for default.
3. **The world's cure draw** (`later_settlement_date`) uses a debt-blocked-switcher cohort as if it
   were every failed bill.
4. **The gone-away anchor** (`final_bill_outcome.py` "25–39%") disagrees with Energy UK's 10–15%.
5. **Post-write-off recovery and sale** constants are illustrative. Write-off ends the customer's
   liability in the world, but not in practice.
6. **Unwired, uncited tables.**
   - Three mutually inconsistent provision and recovery tables in `company/finance/`.
   - `saas/cost_to_serve.BAD_DEBT_RATE` is still read.
   - A PPM warrant register that misstates the post-2023 rules.

   Either delete these, or re-source them before anything wires them. They are the shape
   CLAUDE.md warns about: a plausible number that becomes load-bearing.
7. **The company cannot see or decide** the objection, a PPM conversion, Fuel Direct, or a bureau
   score. A debt *negotiating* tool has almost no levers yet.
8. **No per-customer debt cashflow forecast** exists (§7, items 1–6).

---

## 9. What this says about the order of work

The canon (2026-10-05) puts "debt cashflow forecasting and negotiating tools" first among the
step-5 levers. Its stated reason is that step 2 (billing accuracy) comes first because "debt and
cashflow work rests on knowing what was actually billed". The evidence supports that reason, and
makes it stronger. **Three proposals follow, each with its evidence. Per the canon: raised,
carried on, the director rules.**

**1. Move change-of-tenancy (unnamed "occupier") accounts INTO step 2, not step 5's home-moves
lever.**
- Evidence: a deemed-contract occupier who never opens an account is at once:
  - unbilled or mis-addressed energy (step 2's subject);
  - a single debt population of **10–40% of the whole stock** (Energy UK; Ofgem CFI);
  - the lowest-recovery population (closed and final accounts are 84–88% provisioned at
    Centrica).
- Ofgem says it is *"driven by behavioural factors rather than affordability"* and is fixing it
  in the registration process, not in collections.
- Building "what was actually billed" without the occupier account leaves out the biggest
  billing-shaped share of debt. Building the debt forecast without it forecasts the wrong
  population.
- This is cheaper than it looks: `final_bill_outcome.py` and `company/crm/change_of_tenancy_register.py`
  already exist.

**2. Insert a world-fidelity item before the debt lever: grade the world's debt against the Ofgem
series.**
- The canon's own third test is "whether the world contains what it needs yet". For debt it does
  not:
  - payment-failure incidence is invented (3/12/35%);
  - there is no PPM debt;
  - plan take-up is honestly `None`;
  - the cure draw is borrowed from a selected cohort.
- A forecast built on that world learns the invented tiers back.
- The new evidence makes a check possible that was not possible last week. Ofgem's full quarterly
  series is now reachable as data, 2012–2026:
  - counts, average balances and £ by plan and no plan;
  - PPM share;
  - self-disconnection.
- That is exactly a held-back target in the canon's step-3 sense: forecast from earlier years,
  check against later.
- Proposal: a **debt-world grading** atom sits with step 3. It checks the world's own book
  against the series' shape (incidence against intensity, the 2023 surge, the arrears/debt mix)
  before step 5's debt lever is drawn. This is graded for fidelity, not fitted to company results.

**3. Split the step-5 debt lever: forecasting first; negotiating tools after the knowledge
exists.**
- What drives the outcome is thinly evidenced in energy:
  - plan terms: one 2015 chart;
  - contact strategy: only mortgage and court-fine RCTs;
  - take-up and keep rates: an established absence.
- The company also has almost no levers across the seam today: no objection decision, no PPM
  conversion, no Fuel Direct, no bureau view.
- Forecasting is buildable now:
  - the company's own-ledger state (`collections_journey`, the arrears engine);
  - the hazards learned from its own book, as `default_belief` already does for loss;
  - the published amounts and timings (§2.5, §2.6);
  - the 12.2% working-capital rate.
- Negotiation needs, first:
  - the third side (practitioner answers on take-up, keep, roll and cure);
  - seam work, so the company can actually choose a term, a PPM or a referral.
- Recommend asking the director the practitioner questions in §8 now, in parallel. They are
  cheap and unblock the second half.

**Nuance within step 1:** debt overlaps three other knowledge areas, and should be read with them:
- **home moves**: the occupier account;
- **unbilled energy**: estimates and disputes, P7;
- **communications**: engagement is the binding constraint, and about 70% of arrears £ has no
  circumstance flag.

The highest-value single piece of knowledge still missing across all of them is a
**practitioner's roll-and-cure table** for a standard-credit book.

---

## 10. Vulnerability as a hidden household state (2026-10-08 pass)

**Why this section exists.** The director's order of 2026-10-08 says the world should draw
vulnerability as a hidden household state, not assign it by rule. Today
`company/regulatory/priority_services_register.py` assigns PSR status by rule, so the company knows
exactly who is vulnerable. The company must infer it instead, from payments, contact, declared
needs and PSR registration. It must also treat a vulnerable customer at least as well as anyone in
the same position (fairness ruling, 2026-10-08). The regulatory text (needs codes, SLC 26/27) is in
the commons: `docs/domain_artefact_library/regulatory/psr_eligibility_and_disconnection_protection.md`.
This section holds the quantities. The toggles are in `assumption_toggles.yaml` under the question
"Vulnerability as a hidden state".

All sources were fetched 2026-10-08 unless stated. The web-search budget was exhausted for this
pass, so every source here was reached by fetching a known publication URL and following its links.
Nothing was recalled. Page numbers are PDF page numbers.

### 10.1 Say what it is first: there are at least two vulnerabilities, not one

The published record measures two different things under the one word:

- **(V1) Needs-code vulnerability.** This is what the PSR registers: age, disability, illness,
  medical equipment, young children, communication needs, or a temporary need. It decides
  **services and protections**: the winter ban, the involuntary-PPM bans, and priority
  reconnection.
- **(V2) Financial vulnerability.** This means low resilience, no savings buffer, or a recent
  income shock. It drives **arrears**.

The two overlap, but in Ofgem's own survey they predict arrears very differently (§10.4).
Ofgem says plainly that the PSR captures V1 only: *"with limited/specific needs codes, relevant to
safety and off supply situations, many circumstances or characteristics are not captured by the
PSR"* (CVS 2025, p. 47). A single latent "vulnerable" flag would rebuild the bill-shock failure,
where one percentage was measured across two populations with different triggers. **The world
should draw V1 and V2 as separate states, correlated, not as one.**

### 10.2 Prevalence

| Measure | Value | Year | Source |
|---|---|---|---|
| Customers on a supplier PSR | 3.6m electricity, 3.0m gas (**13%** of customers, both fuels) | 2016 | Ofgem press release, 25 Oct 2016 |
| Customers on a supplier PSR | 6,703,753 electricity (**24%**), 5,646,740 gas (**24%**); +12% elec, +19% gas on 2017 | 2018 | Ofgem, *Vulnerable consumers in the energy market: 2019*, p. 16 |
| PSR by nation, 2018 | England 24% / 24%; Wales 26% elec, 28% gas; Scotland 21% elec, 22% gas | 2018 | same |
| PSR from supplier returns (GB) | 6,650,733 electricity, 5,598,632 gas | 2018 | Ofgem, *Monitoring social obligations: 2018 annual data report*, p. 28 |
| PSR 2017 (**derived**) | about 5.99m electricity, about 4.75m gas (2018 count ÷ 1.12 / 1.19) | 2017 | derived from the 2019 report |
| Respondents who say they or their household are on the PSR | **16%** | Jan–Feb 2024 | Ofgem, *Consumer Impacts of Market Conditions survey*, Wave 5 (CIM W5), p. 31; n = 3,439 |
| Likely eligible but not on the PSR | **39%**, of whom 28% are not aware of the PSR at all | Jan–Feb 2024 | CIM W5, p. 31. *"consistent with December 2022 and July 2023"* |
| Likely PSR-eligible, registered or not (**derived**) | **55%** (16% + 39%) | 2024 | CIM W5 data tables, table 159 bases |
| On the PSR, by group | aged 65+: 29%; disability in household: 36%; expecting or child under 5: 17% | 2024 | CIM W5, p. 31 |
| UK adults with ≥1 FCA characteristic of vulnerability | **52%** (27.3m) in 2022; **49%** (26.4m) in 2024 | May 2022, May 2024 | FCA *Financial Lives 2024*, key findings p. 10 |
| …by driver, 2022 → 2024 | poor health 9% → 9%; negative life event 22% → 20%; low resilience 27% → 26%; low capability 22% → 17% | 2022, 2024 | FCA FLS 2024 key findings p. 10 |
| Adults with drivers in 2 or more of the 4 categories | 37% of the vulnerable (9.8m) | 2024 | FCA FLS 2024 *Vulnerability & financial resilience*, p. 24 |
| Financially vulnerable or highly vulnerable (Ofgem segmentation) | **30%** of consumers. "Highly vulnerable" means not able to save and cannot afford unexpected expenses | 2024 | CIM W5, p. 11 |
| UK adults behind on at least one household bill | about 7m; about 1.4m behind on energy, council tax **and** water | Mar 2025 | Ofgem CVS 2025, p. 40 (citing others) |
| Fuel poverty (LILEE), England | **13.0%** (3.17m) in 2023; 13.1% in 2022 | 2023 | DESNZ annual fuel poverty statistics, as cited in Ofgem CVS refresh consultation, Sep 2024, p. 30 |
| Fuel poverty, England (older definition) | 11.1% | 2016 | Ofgem CVS 2025 (2019), §4.7 |

Notes on the table:

- **The 2016 → 2018 jump** from 13% to 24% coincides with the January 2017 widening of eligibility
  to "any energy customers in vulnerable situations ... including those whose situation is
  temporary" (2016 press release), and with needs-code alignment (electricity Jun 2017, gas
  Jan 2018). Part of the rise is definitional. How much is a **GAP**.
- **The admin figure is 24% (2018); the survey figure is 16% (2024).** These are two instruments,
  not a fall. Admin counts accounts on a register. The survey asks the respondent whether anyone
  in the household is registered, and a household can be registered without knowing it.
- **The 2016 13% still appears in the staging proposal for this work** (`SEAT_PROPOSAL_THE_ORDER_FOR_VOIDS_VULNERABILITY_AND_THEFT_2026-10-08.md`).
  It is nine years stale for the sim's later years.
- **FLS is person-level, cross-sector and UK.** It is not a household energy measure. The FLS
  original-algorithm series (2017/2020) did not extract unambiguously from the chart text, so only
  the 2022/2024 updated-algorithm headline is quoted.
- **GAP: the PSR count for any year after 2018.** Ofgem's annual *Vulnerable consumers* report and
  social-obligations data reports were not found after the 2019 edition (2018 data). The
  `/publications/vulnerable-consumers-energy-market-2020` URL returns 404.
- **GAP: the needs-code mix** (share of registrations by code). The code list is published
  (commons §1a) but no distribution by code was found.

### 10.3 Dynamics: onset, recovery, season

| Quantity | What is published | Source |
|---|---|---|
| Adults with a negative life event in the last 12 months (job loss, unwanted cut in hours, bankruptcy, separation, serious illness of self or close family, bereavement, becoming main carer) | **20%** in 2024 (10.9m); 22% in 2022. Original algorithm: 19% 2017, 21% 2020, 20% 2022, 18% 2024 | FCA FLS 2024 vulnerability report, p. 36 |
| Adults whose ONLY driver is a recent life event | **10.1%** of all UK adults | same, p. 24 |
| Types of event | Each type is individually small. The chart's labels run from 0.1% to 5.2% of adults a year per event type across 2017–2024 (job loss, cut hours, bankruptcy, separation, divorce, serious illness of self or family, deaths, becoming a carer). The per-type mapping did not extract reliably from the chart text, so no per-type figure is quoted | same, p. 38 |
| Temporary PSR need codes | 32 *Temporary – Life changes*, 33 *Temporary – Post hospital recovery*, 34 *Temporary – Young adult householder (<18)* | Ofgem CVS 2025, Appendix 6 |
| The regulator expects the register to move | *"we expect to see the number of customers on each supplier's PSR fluctuate in recognition of the fact that consumer vulnerability is complex and can be transient"* | Ofgem *Vulnerable consumers 2019*, p. 17 |
| Winter months | October–March | commons artefact §2 |
| Debt stock seasonality | see the quarterly Ofgem series in §2.1 | §2.1 |

**What this does and does not establish.**

- The life-event rate is a **12-month incidence among adults**. The 10.1% "life event only" stock
  is the nearest thing to an annual inflow into vulnerability for people who had no other driver.
  Each person can only be counted inside its 12-month window, so the stock approximates the annual
  flow.
- That is the basis for `vuln_annual_onset_rate`. It is an ESTIMATE for **temporary, event-driven
  V2/V1 onset only**. It does not cover the deterministic onsets: reaching pensionable age, which
  the world already knows from age, and a child being born.
- **GAP: recovery/exit rates.** No published GB source found gives how long a vulnerability lasts,
  or the annual share leaving the PSR for a reason other than death or a move. FLS's 12-month
  window is a property of the **instrument**, not a measured duration, so `vuln_annual_recovery_rate`
  is null.
- **GAP: seasonality of vulnerability onset.** Nothing found shows that onset concentrates in
  winter. What concentrates in winter is the **protection** (SLC 27 winter months) and the
  consumption, and so the bill.

### 10.4 Vulnerability and arrears: the overlap, measured on one instrument

The Ofgem CIM Wave 5 data tables (Jan–Feb 2024, n = 3,439, table 159, question F5A) cross the
answer *"falling behind with some energy bills"* or *"have fallen behind with energy bills"* by
PSR status and by Ofgem's financial-vulnerability segment. The outcome is **self-reported behind
on energy bills at the time of the survey**, which is not the Ofgem 91-day arrears indicator.

| Group (share of respondents) | Behind on energy bills | Relative risk vs the rest (**derived**) |
|---|---|---|
| All respondents | 7.6% | — |
| On PSR (16%) | 10.3% | **1.45** vs not on PSR (7.1%); 95% CI about 1.1–1.9 |
| Likely eligible, registered or not (56%) | 8.1% | 1.16 vs not eligible (7.0%) |
| Likely eligible and NOT registered (39%) | 7.2% | — |
| Financially "highly vulnerable" (16%) | 21.9% | **4.6** vs everyone else (4.8%); CI about 3.6–5.8 |
| Financially "vulnerable" or "highly vulnerable" (30%) | 15.2% | **3.6** vs everyone else (4.2%); CI about 2.8–4.6 |
| Financially "doing well" (29%) | 0.9% | — |

- The CIs are derived from the tables' effective sample sizes with a log-RR normal approximation.
- About 950 respondents carry no financial segment. They sit in "everyone else".

**Read together, this is the most decision-relevant finding of the pass.** Needs-code
vulnerability (V1, what the PSR knows) is a **weak** predictor of energy arrears, at RR about 1.2–1.5.
Financial vulnerability (V2, which no register records) is a **strong** one, at RR about 3.6–4.6.
This agrees with Energy UK's supplier data (§2.3): about 70% of arrears £ comes from customers with
**no** clear circumstance indicator. A world that drives arrears off the PSR flag would put the
risk in the wrong households.

### 10.5 What a supplier observes: how much is known to it

| Measure | Value | Source |
|---|---|---|
| Registered share of likely-PSR-eligible households (**derived**, same instrument) | **29%** (16 ÷ 55) | CIM W5 |
| …the same with the 2018 admin numerator (**derived**, mixed instruments) | about 44% (24 ÷ 55) | 2019 report and CIM W5 |
| Why the eligible-aware are not registered | 62% think they are ineligible; 13% see no benefit; 9% need more information; 9% have not got round to it; 8% do not know how | CIM W5, p. 32 |
| Of those with an energy affordability issue in the last 3 months: does the supplier know? | **41%** yes in total: 17.6% told the supplier, 11.7% the supplier contacted them, 11.7% "aware but no contact". 51% no; 8% don't know | CIM W5 data tables, table 150 (E26) |
| …among those with *repeat or recent* affordability issues | **61%** yes (29.0% told, 18.5% supplier contacted, 13.7% aware but no contact) | CIM W5 data tables, table 151 |
| How suppliers learn of circumstances | *"energy companies rely almost exclusively on customer disclosure"* | Ofgem CVS refresh consultation, Sep 2024, p. 38 |
| Data sharing | PSR shared supplier ↔ DNO (needs codes aligned 2017/18). All DNOs had water data-sharing agreements by 2023; *"fully functional ... during 2025"* expected | *Vulnerable consumers 2019* p. 12; CVS refresh consultation p. 24 |
| Self-disconnecting PPM households who tell their supplier | 9% (22% told anyone in authority) | Citizens Advice 2018, as cited in Ofgem CVS 2025 (2019), p. 36, fn 81 |

**The epistemic wall, restated for this state.** The world draws V1 and V2. The company sees:

- a PSR registration, only when the household discloses it or data-sharing brings it;
- declared needs, through contact;
- affordability, only through its consequences: missed and returned payments, plan breaks, PPM
  self-disconnection events (smart), and contact.

Registration is itself a **world draw**: the household chooses to disclose. It is not a company
decision. Once a household has disclosed, the company may hold the needs code. It may not hold the
latent state.

### 10.6 Protections that change outcomes (pointers, not restated)

| Protection | Effect | Where |
|---|---|---|
| Winter disconnection ban (SLC 27, Oct–Mar) | No disconnection of a pensionable-age household living alone or only with other pensioners or under-18s. "All reasonable steps" for disabled or chronically sick. In practice zero debt disconnections since Q1 2023 | commons §2; §3 above |
| Energy UK Vulnerability Commitment ("Safety Net") | Voluntary, all year: never knowingly disconnect a customer who cannot safeguard their welfare. **13 suppliers, about 90% of UK households** | commons §2; CVS refresh consultation p. 24 |
| Involuntary PPM (SLC 28B, Code of Practice 2023) | Banned for 75+ with no support in the house, and for children under 2. Site Welfare Visit and 10 contact attempts | §3 above |
| Ability to pay (SLC 27.8) | Arrangements must take account of ability to pay | §3 above |

**Every one of these protections keys on V1 (age, health, children). None keys on V2.** That
matters for the fairness ruling. A household that is financially vulnerable but not V1 has no
categorical protection, only SLC 27's ability-to-pay duty. To treat it "at least as well as anyone
in the same position", the company must infer V2 from behaviour, and the evidence above says that
is where the arrears are.

### 10.7 GAPs opened or confirmed by this pass

- PSR registered count after 2018 (§10.2).
- The needs-code mix (§10.2).
- How much of the 2016 → 2018 rise is definitional (§10.2).
- How long a vulnerability lasts, and the PSR exit rate (§10.3).
- Seasonal onset (§10.3).
- The correlation between V1 and V2 at household level. CIM gives the marginal overlap only
  through the arrears crosstab. The joint distribution needs the microdata, which was not fetched.
- The share of PSR registrations that come by data-sharing rather than customer disclosure.
- **Practitioner question (the third side):** how often does a supplier's vulnerability team
  learn of a circumstance at the first missed payment, at collections contact, or never?

---

## Sources

All fetched 2026-10-05 unless stated otherwise.

**§10 sources, fetched 2026-10-08 (PDF page numbers):**

- **Ofgem press release, 25 Oct 2016**, *More customers in vulnerable situations to receive help
  under the Priority Services Register*.
  <https://www.ofgem.gov.uk/press-release/more-customers-vulnerable-situations-receive-help-under-priority-services-register>
- **Ofgem, *Vulnerable consumers in the energy market: 2019*** (2018 data).
  <https://www.ofgem.gov.uk/sites/default/files/docs/2019/09/vulnerable_consumers_in_the_energy_market_2019_final.pdf>
  - pp. 8, 12, 16–17.
- **Ofgem, *Monitoring social obligations: 2018 annual data report*.**
  <https://www.ofgem.gov.uk/sites/default/files/docs/2019/09/monitoring_social_obligations_-_2018_annual_data_report.pdf>
  - p. 28.
- **Ofgem, *Consumer Vulnerability Strategy 2025*** (published 2019).
  <https://www.ofgem.gov.uk/sites/default/files/docs/2020/01/consumer_vulnerability_strategy_2025.pdf>
  - §4.7, §5.6, §5.16, fn 81.
- **Ofgem, *Consumer Vulnerability Strategy: Refresh* consultation, Sep 2024.**
  <https://www.ofgem.gov.uk/sites/default/files/2024-09/Consumer_Vulnerability_Strategy_Refresh_Consultation_paper_September_2024.pdf>
  - pp. 24, 30, 38.
- **Ofgem, *Consumer Vulnerability Strategy* (refreshed), Apr 2025.** Linked from
  <https://www.ofgem.gov.uk/policy/consumer-vulnerability-strategy>.
  <https://www.ofgem.gov.uk/sites/default/files/2025-04/Final%20CVS%2015042025-20250414111309.pdf>
  - pp. 40, 47; Appendix 6 (PSR needs codes).
- **Ofgem, *Consumer Impacts of Market Conditions survey*, Wave 5 (Jan–Feb 2024): final report and
  data tables.**
  <https://www.ofgem.gov.uk/sites/default/files/2024-09/CIM_Wave_5_Final_Report.pdf>
  <https://www.ofgem.gov.uk/sites/default/files/2024-09/CIM_Wave_5_Data_Tables.xlsx>
  - Report pp. 11, 30–32.
  - Data tables 150, 151, 159. The relative risks in §10.4 are computed from the weighted counts.
- **FCA, *Financial Lives 2024*: key findings, and *Vulnerability & financial resilience*.**
  <https://www.fca.org.uk/publication/financial-lives/financial-lives-survey-2024-key-findings.pdf>
  <https://www.fca.org.uk/publication/financial-lives/fls-2024-vulnerability-financial-resilience.pdf>
  - Key findings p. 10.
  - Vulnerability report pp. 21, 24, 36, 38.

- **Ofgem, *Debt and arrears indicators*.** <https://www.ofgem.gov.uk/data/debt-and-arrears-indicators>
  - The page text gives the definitions and methodology.
  - The data series come from `https://app.everviz.com/inject/<id>/` for the chart ids in §2.1.
- **Ofgem, *Consultation – Appendix 2: Debt-related costs*, Dec 2024.**
  <https://www.ofgem.gov.uk/sites/default/files/2024-12/Appendix_2_Debt_related_costs.pdf>
  - §2.1–2.23, Table 2.1, fn 7.
- **Ofgem, *Decision – Appendix 2: Debt-related costs*, May 2025.**
  <https://www.ofgem.gov.uk/sites/default/files/2025-05/Appendix-2-Decision-Debt-related-costs.pdf>
  - Table 1.1, §2.14, Table 4.1, §4.32, Table 5.1, §7.23.
- **Ofgem, *Energy price cap operating cost and debt allowances decision: overview*, May 2025.**
  <https://www.ofgem.gov.uk/sites/default/files/2025-05/Energy-price-cap-operating-cost-and-debt-allowances-decision-overview_0.pdf>
  - §2.9, §2.52–2.55.
- **Ofgem, *Additional debt related costs adjustment allowance extension decision*, Feb 2025.**
  <https://www.ofgem.gov.uk/sites/default/files/2025-02/Energy-price-cap-additional-debt-related-costs-extension-decision.pdf>
- **Ofgem, *Debt strategy: a 'reset' and 'reform'*, Dec 2024.**
  <https://www.ofgem.gov.uk/sites/default/files/2024-12/Debt_Strategy_(5).pdf>
- **Ofgem, *Improving debt standards in the domestic retail market*, consultation, Dec 2024.**
  <https://www.ofgem.gov.uk/consultation/improving-debt-standards-domestic-retail-market>
  - Not read in full this pass.
- **Ofgem, *DRS policy update working paper*, Aug 2025.**
  <https://www.ofgem.gov.uk/sites/default/files/2025-08/DRS-working-paper-final.pdf>
  - Summary table, §3.16–3.21, §4.1–4.4.
- **Ofgem, *Debt Relief Scheme impact assessment*, Nov 2025.**
  <https://www.ofgem.gov.uk/sites/default/files/2025-11/Debt_Relief_Scheme_Impact_Assessment.pdf>
  - §1.2–1.3, §3.1, §3.7–3.17, fn 6, fn 7, fn 11, Table 2, §5.7.
- **Ofgem, *Call for input: Tackling energy debt in the supplier home-moves process*, Dec 2025.**
  <https://www.ofgem.gov.uk/sites/default/files/2025-12/Tackling-energy-debt-in-home-moves-process-call-for-input.pdf>
  - Executive summary, §2.1–2.7, §3.1.
- **Ofgem, *State of the Market: Energy Retail Highlights*, Jan 2026.**
  <https://www.ofgem.gov.uk/sites/default/files/2026-01/State-of-the-Market-Energy-Retail-Highlights-January-2026.pdf>
  - "Debt and arrears".
- **Ofgem, *PPM decision — standard licence conditions (electricity)*, Sep 2023.**
  <https://www.ofgem.gov.uk/sites/default/files/2023-09/PPM%20decision%20standard%20licence%20ELEC_1.pdf>
  - SLC 28.7–28.9, definitions.
- **Ofgem, *PPM Guidance (Safe and Reasonably Practicable)*, Sep 2023.**
  <https://www.ofgem.gov.uk/sites/default/files/2023-09/PPM%20Guidance_Safe%20and%20Reasonably%20Practicable.pdf>
  - Lines on "75+", "under 2"; §5.2 (£200 per fuel); §5.6 ("at least 10 attempts").
- **Ofgem, involuntary-PPM press releases and pages.** The Code of Practice of 18 Apr 2023;
  restart permissions in 2024; *Extending protections on prepayment meters installed under warrant
  to 2027*.
  <https://www.ofgem.gov.uk/guidance/involuntary-prepayment-meter-energy-supplier-code-practice>
- **Energy UK, *Energy debt: everyone pays*, Feb 2026.**
  <https://www.energy-uk.org.uk/wp-content/uploads/2026/02/Energy-UK_Energy-Debt-Everyone-Pays_February-2026.pdf>
  - pp. 4–6, Fig. 5, pp. 10–13, p. 19.
- **Centrica plc, *Annual Report and Accounts 2025*.**
  <https://www.centrica.com/media/ckfb0qxj/annual-report-and-accounts-2025-untagged.pdf>
  - Retail bad debt in the Strategic report; Audit and Risk Committee; Note 17.
- **DWP, *Deductions guidance* V19 (House of Commons deposited paper DEP2025-0769).**
  <https://data.parliament.uk/DepositedPapers/Files/DEP2025-0769/057_DeductionsGuidance_V19.pdf>
- **Behavioural Insights Team, *Testing behaviourally-informed messaging to increase rates of
  contact between mortgage lenders and customers facing arrears*, Jun 2018.**
  <https://www.bi.team/wp-content/uploads/2019/02/20180704-BIT-Final-Report-R1.pdf>
  - This is a mortgage study, not energy.
- **BIT, *Applying behavioural insights to reduce fraud, error and debt*, 2012.**
  <https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/60539/BIT_FraudErrorDebt_accessible.pdf>
  - Not re-read this pass. The SMS result is as summarised in search.
- **Re-cited from the consolidated notes, not re-fetched:**
  - Ofgem objections decision and IA 2016;
  - Ofgem social obligations 2015 report and annex;
  - StepChange 2019;
  - PFRC/StepChange 2025;
  - British Gas DD help page;
  - Pay.UK Bacs statistics;
  - NAO's 25%-on-plans restatement.
- **Deceased customers: secondary guides only** (afterlossguide.co.uk, withfarra.co.uk). Treated as
  practice description, not evidence of scale.
- **Debt sale practice (s.7.7, 2026-11-20).**
  - TDX Group / Equifax, *Debt Sale* brochure:
    <https://assets.equifax.com/marketing/united-kingdom/assets/tdx-group_debt_sale_brochure.pdf>.
    A broker's own material: it is practice description.
  - L.E.K. Consulting, *Why the UK Debt Purchase Market is Sustainable*:
    <https://www.lek.com/sites/default/files/insights/pdf-attachments/1801_UK_Debt_Purchase_Market_Debt_Buying_Industry_Consulting_LEK_Executive_Inisghts.pdf>.

## Breathing Space (Debt Respite Scheme): what a supplier must do, volumes, Scotland, and whether our seam matches (2026-10-11)

*Sources:
- SI 2020/1311 as made (https://www.legislation.gov.uk/uksi/2020/1311/made), regs 14-18, 26, 29-33
  read this pass. legislation.gov.uk records **no amending instrument** (11 Oct 2026).
- Insolvency Service, *Debt Respite Scheme (Breathing Space) guidance for creditors* (cited as "G"
  plus section number),
  https://www.gov.uk/government/publications/debt-respite-scheme-breathing-space-guidance/debt-respite-scheme-breathing-space-guidance-for-creditors .
- Insolvency Service, *Individual insolvencies, August 2026* (18 Sep 2026), long-run CSV and commentary.

The commons artefact `docs/domain_artefact_library/regulatory/debt_respite_breathing_space_moratorium.json`
already quotes regs 1, 2, 6, 7, 11, 16, 25, 26 and 32. This section adds what it lacks.*

### What a creditor must do (ESTABLISHED)
- **Search on notice (reg 14, G3.1, G3.3).**
  - Search "as soon as reasonably practicable" for the notified debt **and any other debt** the debtor
    owes. Report extras to the adviser (the service's "add debts that should be included"). Report any
    assignee.
  - Failure makes the creditor liable for losses. Action taken without applying the protections is
    "null and void". A notice with limited information is no excuse not to search.
- **Timing.** Protections run from the notice date. An electronic notice counts from the day sent, a
  postal one from 4 business days after posting (reg 37, G2.9). The start is the day after the register
  entry (reg 26(1)), so electronic notice usually arrives the day before.
- **Interest, fees and charges (G3.1, G4.4).** They may accrue where systems cannot stop them, but "the
  debtor must not be required to pay" them, during or after, and they **cannot be backdated** without a
  court. `company/billing/breathing_space_register.py`'s docstring ("Frozen interest/charges are NOT
  cancelled") reads as if they could be collected later. **They cannot.**
- **Enforcement stops (G3.4, G3.5).** Three limbs are specific to energy:
  - **no PPM install, and no use of an existing PPM, to collect moratorium debt**, unless the PPM was
    consented to before the start. Ongoing consumption through the PPM continues. [DERIVED from reg
    7(7)(h)]
  - **no disconnection**, except for illegally taken supply;
  - **legacy-benefit DWP third-party deductions (Fuel Direct) must be stopped** (email DWP), and no new
    application made. **Existing Universal Credit deductions are excluded and must NOT be stopped.** A
    mistaken stop needs a fresh application.
  - Credit-reference reporting may continue, but with no automatic breathing-space flag.
- **Contact (G3.9)** is allowed only about non-moratorium matters (ongoing liabilities), at the debtor's
  request, in reply to a query or complaint, or with court permission. It should be "minimal" and must
  not read as a demand. **Existing direct debits may still be accepted**: "A breathing space is not a
  payment holiday" (G3.12).
- **Ongoing liabilities.** Energy used during the moratorium is an ongoing liability (reg 2(1)), and the
  debtor must pay it (reg 16(2)(b)).
  - **Non-payment is NOT a ground for a creditor review** (G3.18). The adviser *may* cancel at the
    **midway review, day 25-35** (G3.14-3.16), unless that would be unfair or the debtor lacked the
    means.
  - **In a mental-health crisis breathing space there is no ongoing-liability duty and no midway
    review** (G3.14, G3.17).
- **The creditor has outbound legs.**
  - A review request (reg 17) **within 20 days** of the start or of an added debt, in writing, outside
    the service. The grounds are unfair prejudice, or material irregularity: debtor ineligible, debt not
    qualifying, or the debtor "has sufficient funds". The adviser decides within 35 days (reg 18).
  - A court application within 50 days (G3.21).
- **Eligibility and duration (G2.3-2.4, reg 33).**
  - Standard: not available if the debtor had one in the previous 12 months; runs 60 days.
  - Mental-health crisis: no 12-month bar. It runs crisis treatment plus 30 days, **or ends 30 days after
    the adviser gets no reply** from the nominated contact (asked between day 20 and day 30, then every
    20-30 days).
  - A debt reported after day 45 may be refused by the adviser (reg 15(4)). The creditor may then
    recover it.

### Volumes, England and Wales (ESTABLISHED; long-run CSV, Aug 2026 release)
| Year | Total | Standard | Mental-health crisis |
|---|---|---|---|
| 2021 (from 4 May) | 41,126 | 40,502 | 624 |
| 2022 | 70,787 | 69,571 | 1,216 |
| 2023 | 88,390 | 86,926 | 1,464 |
| 2024 | 89,020 | 87,732 | 1,288 |
| 2025 | 89,130 | 87,813 | 1,317 |
| 2026 (Jan-Aug) | 40,270 | 39,240 | 1,030 |

**Re-read 2026-11-18 from the October 2026 edition's long-run CSV:** 2021-2025 are unrevised; 2026
now runs Jan-Oct, 49,785 standard and 1,321 mental-health crisis. The world reads these (annualised
x12/10), and both series now sit raw in the commons:
`docs/domain_artefact_library/regulatory/insolvency_service_breathing_space_registrations.json`, and
`ofgem_domestic_electricity_indebted_accounts.json` for the §2.1 account counts. The year-keyed rate
census asserts the world's tables equal them.

- **A structural break, not a hardship signal.** August 2026 had 5,012, 32% down year on year. The
  commentary attributes this to StepChange, which made 56% of all registrations, tightening its
  suitability criteria in Nov 2025.
- **The energy share is NOT ESTABLISHED.** Tables 6 and 7c split only by type and by adviser group.
- About 89,000 a year is of the order of 0.3-0.4% of E&W adults or households a year. [DERIVED, order
  of magnitude; denominator not re-read; a registration is per person]

### Scotland
- SI 2020/1311 covers England and Wales only (reg 1(8)-(9)). Scotland has the **moratorium on diligence**
  (Bankruptcy (Scotland) Act 2016 ss. 195-198). It starts on notice to the Accountant in Bankruptcy of
  intent to seek sequestration, a protected trust deed or a DAS programme, and cannot be repeated within
  12 months. It runs **6 months** in the current revised s. 198(1)(b)(i); the amending instrument was not
  traced. **ESTABLISHED.**
- It bars only charges for payment, diligence and petitions founded on the debt (s. 197(3)). **Nothing on
  contact, fees, PPM or disconnection.** [DERIVED]
- The Bankruptcy and Diligence (Scotland) Act 2024 s. 1 *requires* a mental-health moratorium by
  regulations. **None found. NOT ESTABLISHED as in force.**

### Does `interface/contracts/debt_respite_seam.py` match the rules? Mostly. Five mismatches.
It gets right: the start, end and cancellation notices and their regulations; reason text on
cancellation and death endings and none on a 60-day end; reg 36 fields with the address withheld under
reg 38; and deemed receipt. **Mismatches:**
1. **The notice unit is the DEBT.** "If the debt adviser is aware that you are owed more than one
   qualifying debt, you will receive a notification for each debt" (G2.9). The seam's
   `debts: tuple[...]` on one start notice invites the wrong assumption.
2. **There is no ADDED-DEBT notice.** Reg 15 adds debts after the start. A notice is sent, and the
   protections run from it while the start and end stay unchanged (G3.3).
3. **Partial cancellation.** Cancellation can be "for some or all of the debts" (reg 18, G3.19).
   `MoratoriumCancellationNotice` has no debt list.
4. **"UNSOLICITED BY CONSTRUCTION ... no request leg" is too strong.** Reporting additional debts is a
   reg 14 *duty* done in the service. Review requests (reg 17) and court applications are creditor
   legs too.
5. **"NO AMOUNT".** Advisers "will also try to" give "details of any amounts", and creditors may query
   "an incorrect debt balance" in a notification (G2.5, G3.10). A balance can be present. An optional
   amount with a NONE_MEANS entry fits the record better. [DERIVED]

The register also has no route for the PPM limb or the Fuel Direct (legacy stop, UC continue) limb. This
was flagged, not checked in code.

### The entry rate (E9, 2026-11-15): a stated belief, derived, with its range
The world now draws moratoria (`simulation/debt_respite_draw.py`, W2_44), so it needs a rate per
indebted household. No source counts moratoria naming an energy creditor. The rate is built from
three published figures:
- **Registrations** (standard only): the table above.
- **Indebted accounts**: Ofgem's Q4 domestic electricity accounts in arrears plus those repaying
  (the table near the top of this page).
- **Energy share**: *StepChange Statistics Yearbook 2025* (Mar 2026), "% of clients in arrears",
  row "SUM: energy". It is **40% in 2024 and 37% in 2025** of new clients. StepChange registers
  56-59% of all breathing spaces (Insolvency Service commentary, Dec 2024 and Dec 2025).
  - Low end: 44,519 "StepChange clients behind on energy in 2025" (*Plugging the gap*, Apr 2026),
    over the yearbook's 163,916 new clients, is 27%. The two bases may differ (GB clients against
    UK new clients). [DERIVED]

**rate = registrations x share / indebted accounts**, per year [DERIVED]:

| share | 2021 (annualised from 4 May) | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| 0.27 | 0.95% | 1.15% | 1.36% | 1.30% | 1.22% |
| **0.37 (used)** | **1.31%** | **1.58%** | **1.86%** | **1.77%** | **1.67%** |
| 0.40 | 1.41% | 1.71% | 2.01% | 1.92% | 1.80% |
| 1.00 (upper bound) | 3.53% | 4.27% | 5.02% | 4.80% | 4.51% |

**What the derivation assumes, each one a way it is wrong:**
- StepChange's client mix stands for all registrants.
- Every registrant in energy arrears has the energy debt named on the notice. Energy arrears are
  priority debt and qualify (reg 6), but an adviser may leave one out.
- The share holds for 2021-23, where no yearbook was read.
- The registrations are E&W and the accounts are GB. Spread across a GB world, the expected total
  is the E&W total. Scottish households, under a different scheme, are drawn too. The world holds
  no nation, so this is not fixed.
- The world's "in arrears" is a household whose bill this month went unpaid (`PaymentEvent.is_unresolved`).
  A household repaying on a plan that pays its instalment is in Ofgem's denominator but is not
  drawn, so the realised count runs below rate x Ofgem's stock.

**Not drawn, each named in the module:**
- ~~**Mental health crisis moratoria** (1.5-1.7%). Their end is a treatment date nothing sizes, so a
  drawn one would never end.~~ *Drawn since W2_45 (2026-11-15), with an end notice; see the next
  section.*
- **The MHCM's no-reply end** (reg 32(2)(b)-(c)). It is uncounted, and it can only end one earlier.
- **Midway cancellations.** These are uncounted. Leaving them out over-protects, and that can only
  constrain the company.
- **Added-debt notices.**
- **End notices.** The register ends day 60 itself.

### The mental health crisis moratorium's length (W2_45, 2026-11-15): a stated belief, with its range
**The rule (ESTABLISHED, SI 2020/1311 reg 32(2)(a)).** It ends at "the end of the period of 30 days
beginning with the day on which the debtor stops receiving mental health crisis treatment". There is
also an earlier no-reply limb. The register sends the creditor an end notice. Its length is treatment
still to run, plus 30 days.

**When the creditor is told (ESTABLISHED for the rules; the timing is DERIVED).** Source: SI 2020/1311
as made, read 2026-11-15 at legislation.gov.uk. The creditor is told *before* the end it is told of:
- The nominated point of contact tells the debt adviser that treatment has stopped (reg 32(3)).
  - The adviser asks between day 20 and day 30, and then every 20-30 days (reg 33).
- The adviser notifies the Secretary of State "by the end of the following business day" (reg 32(4)).
- The Secretary of State then, by the end of the next business day, makes a register entry and
  sends "a notification to each creditor" (reg 32(6)(b)).
- The world takes the checks at day 25, 50 and so on, and the two business days as two days
  (`mhcm_end_notice_day`). A 25-day check gap plus 2 days is always less than the 30 post-treatment
  days, so the notice always arrives before its end date.
- **The supplier's consequence:** an end notice records a FUTURE end. The register
  (`company/billing/breathing_space_register.py`) holds a completed record in force through its end
  date. Until this was found, completion cut protection the day it was recorded.
- *Corrected the same day:* this section's first version had the notice sent on the end day.

Two further reg 28 facts:
- **Reg 28(2)** counts as crisis treatment: detention under MHA ss. 2, 3 or 4; removal to a place of
  safety (ss. 135-136); and "any other crisis, emergency or acute care or treatment in hospital or in
  the community from a specialist mental health service".
- **Reg 28(3)** names crisis home treatment, liaison and community mental health teams among those
  services.
- So CRHT episodes and inpatient stays are both in scope.
- More recent NHS Benchmarking figures, both reported by the Centre for Mental Health (Dec 2025):
  - adult acute: 42 days on average in 2024/25;
  - older adult: 84 days.

**How long it runs: NOT ESTABLISHED.** No Insolvency Service table, evaluation or commentary found
(15 Nov) gives MHCM durations; the long-run CSV counts entries only. The treatment proxies found:
- A UK crisis resolution home treatment (CRHT) service audit gives a **median episode of 13 days**
  (mean 14.6). It cites the 2017 national survey's typical episode as **about 21 days**.
  ([Titheradge, *Continuity of care in a CRHT team*](https://wileymicrositebuilder.com/progress/wp-content/uploads/sites/28/2019/02/OR-Titheradge-crisis-resolution-002-lsw.pdf))
- RCPsych's CRHTT practice guidelines (2022) say patients are under crisis home treatment for **"an
  average of three to six weeks"**.
  ([RCPsych HTAS guidelines](https://www.rcpsych.ac.uk/docs/default-source/improving-care/ccqi/quality-networks/htas/practice-guidelines-for-crisis-line-response-and-crhtt's-2022.pdf))
- A home-treatment RCT (BJPsych): **11.9 days** mean with the home team, **28.0** without.
  ([BJPsych](https://www.cambridge.org/core/journals/the-british-journal-of-psychiatry/article/home-treatment-for-acute-mental-healthcare-randomised-controlled-trial/5652EC9C0BB44EC9C2D4AB59F93FC9C6))
- NHS Benchmarking (2016, secondary citation): **33.4 days** mean adult acute inpatient stay, the
  case for a detained debtor.

**The belief the world uses** (`simulation/debt_respite_draw.py`, `MHCM_TREATMENT_DAYS_RANGE`):
treatment still to run at the start is uniform on **13-42 days**. The total moratorium is then
**43-72 days** (mid 57). [DERIVED]

**What it assumes, each a way it is wrong:**
- **The start is the start of treatment.** Registration needs an AMHP's evidence, so some treatment
  has already run, and this over-states what is left. That is the safe direction: a longer hold only
  constrains the company.
- **Detained debtors are under-weighted.** The share of MHCMs from detention rather than CRHT is not
  published. Detentions run longer, and a stay past 42 days is cut short here.
- **The no-reply limb is not drawn** (over-protects).

**The rate.** MHCM registrations (the volumes table) x the same energy share / the same indebted
accounts. That is about 1.5% of the standard rate: 1,317 / 87,813 in 2025. One uniform per
household-month decides both types, so the standard draws are unchanged from W2_44. There is no
12-month bar, and neither type is drawn while one is in force.

- **E11 (GAP).** How long MHCMs run. An Insolvency Service duration table or an FOI would replace the
  13-42 belief.

### GAPs
- E9: the energy share of breathing spaces. *Partly closed 2026-11-15 as the stated belief above;
  a count of moratoria naming an energy creditor would replace it.*
- E10: whether notices print balances in practice.
- E11: Scottish mental-health moratorium regulations; the s. 198 amending instrument.
- E12: any Ofgem-specific breathing-space rule (none found; the Oct 2020 decision §1.25 points suppliers
  to Insolvency Service guidance).

### What this means for an automated self-serve response
- **May be automated, and must be fast:**
  - matching each per-debt notice and searching for other debts;
  - an immediate hold on dunning, fees, PPM debt deduction, warrant and disconnection steps;
  - the DWP stop for legacy Fuel Direct, leaving UC running;
  - continuing to bill and collect ongoing use, including existing DDs;
  - resuming at the end date with nothing backdated;
  - diarising the 20-day review window.
- **Must stay human:** a review or court decision; contact about the moratorium debt that the debtor
  initiates; every mental-health crisis case (vulnerability team, not the engine).
- **Forbidden:**
  - any demand, or any self-serve "repayment offer" prompt, about the moratorium debt during the period;
  - PPM recovery without consent given before the start;
  - stopping UC deductions;
  - treating ongoing-use non-payment as a review ground;
  - charging the period's interest or fees afterwards.
- **A statutory breathing space is an external hold that overrides the engine, not a plan state the
  engine chooses.** The engine's own payment pause (SLC 27.8A(d)(iv)) should be named differently.
  [DERIVED]

## What a repayment plan covers, and when a missed ongoing bill breaks it (2026-12-11, K8 for EP4 B2)

*Asked by the EP4 L3 blind collections-head Expert Hour (finding
`SEAT_FINDING_EP4_A_PREPAYMENT_HOUSEHOLD_IS_DUNNED_AGAIN_FOR_ITS_METER_DEBT_2026-12-11.md`, B2): an
ACTIVE plan held the desk off the account whatever else went unpaid, so 21 of 39 kept plans (low
take-up) and 27 of 42 (high) built new arrears under the plan. ACC-SYN-2016-070 agreed GBP 4.09/month
in May 2016 and reappeared in April 2018 at GBP 1,619.42, day 336. The practitioner rule (Expert
Hour) is that a plan covers the arrears AND ongoing use, and that missing the ongoing bill is a
breach. This section asks what is published behind that rule.*

### What the rules and guidance say (ESTABLISHED, quoted)
- **Ability to pay is judged on the whole outgoing, not the debt rate alone.** SLC 27.8 (take ability
  to pay "into account when calculating instalments") and, for a meter, 27.8(b): "the value of all of
  the charges that are to be recovered through that meter" (`company_debt_management.md`, "The parts
  of SLC 27 the earlier passes did not quote").
- **Ofgem names leaving out ongoing use as poor practice.** *Guide for energy suppliers and debt
  advice providers when working together* (Ofgem, publication date 28 Jan 2025, file in the 2026-01
  folder, p. 7, "Areas for improvement" for debt advisers): friction arises when they "Do not allow for
  payment towards ongoing energy costs as well as debt when determining a client's ability to pay."
  p. 6: suppliers' concerns include "challenges with how payments for ongoing energy and arrears are
  recorded". p. 10, good practice for suppliers: share "the value and historic accumulation of debt,
  as well as ongoing consumption". So an affordable plan is sized against arrears plus ongoing use.
- **A failed arrangement has a published definition and a duty attached.** "Full payment has not been
  received by the supplier within 10 working days after the agreed payment date" (Social Obligations
  Reporting, cited at the Oct 2020 self-disconnection decision §4.25). 27.8A(f) requires monitoring
  failed arrangements for credit customers, and 27.8A(g) requires re-engagement "after an initial
  occurrence of a failed repayment arrangement", on every failure (§4.26).
- **The statutory analogue says the same thing outright.** In a standard Breathing Space the debtor
  must pay ongoing liabilities (Debt Respite Scheme regs 2(1), 16(2)(b)), and an adviser may cancel the
  moratorium at the midway review for not paying them (G3.14-3.16; section above). The law's own
  protection from enforcement is conditional on ongoing use being paid.

### What is not published (GAPs)
- **GAP B2-1: no published text says, in terms, that a missed ongoing bill breaks a credit-meter
  repayment plan.** The rule rests on the practitioner (K4: a starting point), on the two quoted Ofgem
  lines (a plan is sized on ongoing use plus debt), and on the Breathing Space analogue. Erring against
  our thesis (F11) points the same way: holding the desk off a household that is building new debt
  flatters the book's bad debt.
- **GAP B2-2: how many misses break a plan.** SOR defines one failed payment (10 working days); no
  source sets a default threshold. `payment_plan._DEFAULT_THRESHOLD = 2` misses of the INSTALMENT stays
  uncited (§7 above).
- **GAP B2-3: whether a supplier bills plan and ongoing use as one payment.** The Ofgem guide's
  "challenges with how payments ... are recorded" shows both forms exist. No share is published.
- **GAP B2-4: the instalment's sizing against consumption.** The world's household names its own
  instalment as the debt over 46-96 weeks (10.6-22 months; Ofgem 2014-15 mean weeks to recover, see
  `domestic_repayment_plan_take_up_and_keep_rates.md`). That is a recovery period, not an affordability
  test on the whole outgoing. The company cannot see the household's budget (the epistemic wall); what
  it can see is whether the ongoing bills are paid, which is exactly the breach this section defines.
  Sizing a plan from a supplier-side read of consumption (27.8A(c), (d)(i)) is not built.

### Choices the build makes, and why
1. **An ACTIVE plan holds the desk off the debt it covers, never off a new one.** A bill that falls
   missed AFTER the plan was agreed is ongoing use the plan assumed paid. Its miss breaks the plan on
   that day (status DEFAULTED, recorded on the desk with the bill's miss date), and the journey reopens
   on the account's overdue the same day. The plan's own debt was already overdue when it was agreed, so
   no bill in it can fall missed after the start: the test is the day, not an allocation. *Why one miss
   and not two:* one missed ongoing bill is new arrears the plan does not cover, and the 27.8A(g)
   re-engagement duty is on the first failure. The two-miss threshold for instalments is unchanged.
2. **"Missed" is the desk's existing test** (`bill_paid_in_its_window`): cash on the ledger in a
   bill's window counts toward it, including a plan instalment already posted, which errs away from
   claiming a miss. A level-DD
   collection returned unpaid counts as missed, as it does everywhere else.
3. **Re-engagement is the ordinary ladder.** A reopened journey climbs from where the view puts it,
   and the plan-offer rung re-offers under 27.6. Whether a broken plan should re-enter at the plan
   offer rather than at its age (27.8A(g) "whether a different plan ... would be more suitable") is not
   built and is named here, not assumed.

### What our code does (after this build)
`company/billing/collections_journey.py`, `_step`: a bill missed after an ACTIVE plan's start breaks
the plan (`plans_broken_by_ongoing_use`) and the journey opening that day carries `plan_broken`. The
control is `tests/company/billing/test_collections_journey.py::test_a_plan_holds_only_the_debt_it_covers`,
one partition over (ongoing paid, ongoing missed, instalments missed).

## Debt moved onto a prepayment meter: where it sits, and the closing bill at the exchange (2026-12-11, K8 for EP4 B1b)

**Why this page exists.** EP4 B1b: after the desk moves a household onto a meter for debt, the
desk's ledger still holds that debt as overdue credit bills. A bill issued after the exchange (part
pre-move use) pushes the overdue above what the meter carries, and the ladder then duns the whole
balance, aged from the oldest bill, meter debt included
(`docs/staging/SEAT_FINDING_EP4_A_PREPAYMENT_HOUSEHOLD_IS_DUNNED_AGAIN_FOR_ITS_METER_DEBT_2026-12-11.md`).
Before the ledger is changed, this is what is known.

### ESTABLISHED
- **The meter is the recovery route for the debt.** SLC 27.8(b): ability to pay is assessed on "the
  value of all of the charges that are to be recovered through that meter" (as quoted in
  `company_debt_management.md`). SLC 28.17: "once a customer using an Involuntary Prepayment Meter has
  repaid all debt owed", it is contacted and offered a reassessment, which presupposes the debt is
  repaid through the meter. Ofgem, *Decision on Involuntary PPM*, Sep 2023,
  https://www.ofgem.gov.uk/sites/default/files/2023-09/Decision%20Involuntary%20PPM_Final%204.pdf.
- **Debt "scheduled on a Prepayment Meter" is a thing with its own repayment rate.** The REC Debt
  Assignment Protocol assigns it as such, and excludes "Complex Debt" where no repayment rate is set on
  the meter (REC Schedule, Section G, 19.2(a), 19.3(a);
  `final_account_debt_recovery_primary_check_2026-11-07.md`, row 4c).
- **Rates.** The 2025 means for new PPM-for-debt installs are GBP 6.01/week for electricity and GBP
  4.40/week for gas (`prepayment_and_self_disconnection_observables_2026-11-19.md` s.7.2). No
  regulatory cap on the share of a top-up was found.
- **Numbering correction.** What this page's §3 calls "SLC 28B" was drafted as 28B.1–28B.6 (the
  warrant powers) and renumbered 28.10–28.16. The involuntary-PPM conditions are 28.7–28.9. Neither
  block says where arrears sit after an install. §3's row is left as it stands, and this note
  corrects it.

### PRACTICE (not regulation)
- Citizens Advice: "you'll pay back a bit of the debt each time you top up" (consumer page,
  *You can't afford to top up your prepayment meter*; read as a search snippet only).

### GAPs
- **B1b-1, the ledger.** No published text says the credit account's arrears are taken off the
  credit balance and held on a separate debt-recovery record at the move. This is the practitioner
  view, and the shape of every billing system that schedules debt on a meter. It is not a published
  rule.
- **B1b-2, the closing bill.** No Ofgem, Citizens Advice, Energy UK or supplier text was found on
  whether the credit meter is closed on an exchange read, or on whether the unpaid closing amount joins
  the meter's debt or is collected separately. Searched: British Gas, EDF, OVO, E.ON and Octopus
  debt and help pages. The nearest text is ScottishPower on a supplier switch, which is a different
  event.
- **B1b-3, dunning after the move.** No text says credit-side dunning of the transferred debt stops,
  and none says it continues. That 28.7(c) and the Debt Trigger treat the meter as the recovery route
  is an inference.
- Not read directly: the 2023 involuntary-PPM Code of Practice, the PPM "safe and reasonably
  practicable" guidance, and the Jan 2025 supplier/adviser guide (cited from this repository only).
  B1b-2 and B1b-3 go to the director as a practitioner question, since this page shows they are not
  published.

### Choices the build makes, and why (1-3 built 2026-12-11 behind the switch; see below)
1. At the move, the desk holds the moved amount on a meter recovery record and leaves the
   credit-ladder view of it. The ladder then sees only arrears billed after the move, aged from their
   own due dates. Why: B1b-1 is a GAP, but recovering one debt by two routes at once is the harm the
   finding names, and the meter is the established route (27.8(b), 28.17).
2. The closing bill's pre-move days stay on the credit ladder, as an ordinary bill of their own (B1b-2
   is open). Erring against our own thesis (F11): this keeps a dunning the fix would otherwise remove,
   rather than assume a transfer no source states.
3. Behind a default-off switch, because it changes what the book counts as overdue and when debt is
   written off.

### What our code does
Switch off (the default): `CollectionsJourneyDesk._held_by_meter` holds a new journey while the
overdue balance is no more than the debt on the meter less what it has recovered. Above that, the
whole balance is dunned, aged from the oldest bill.

Switch on (`collections_journey.METER_DEBT_LEAVES_THE_LADDER`): the desk's ladder view sets the
carried debt aside, oldest bills first (`arrears_engine.set_aside_oldest`, read by `age_balance` and
by the cure test). The ladder sees only what the meter does not carry, aged from the oldest bill it
does not carry. On a GBP 100 move with a GBP 60 bill unpaid after it, the journey opens on GBP 60 at
day 1. With the switch off it opens on GBP 115 at day 153 and goes straight to the top rung. Only the
desk's view changes. The ledger, the provision and the page still count the meter's debt as owed.
Limits: only the balance-based view reads it, not the open-item, level or left-level views. The closing
bill is not separated from post-move use (choice 2), because the desk's ledger cannot tell them apart.

Carried debt is dated to the step: the debt less the deductions valued by that day. Before this
build the hold read every deduction the walk had read through its end, so at a step earlier in the
walk the carried debt read low and the hold let go early.

The run-loop defect that draws post-move bills on credit is world-side (`background/live_payment_triad.py`)
and is recorded in the finding. It is not fixed here.

### When the household leaves, the meter stops recovering its debt (2026-12-11, K8 for EP4 B1d)
**PRACTICE.** Citizens Advice, *Moving home: dealing with your energy supply*
(https://www.citizensadvice.org.uk/consumer/energy-supply/energy-and-your-home/moving-house/moving-home-gas-and-electricity-supplies/,
read as a search summary): on moving in, the supplier should clear any debt left on the meter, so the
new occupier does not pay it. The debt is the departing customer's and goes to their final account.
The REC Debt Assignment Protocol (row 4c above) moves meter debt with the customer on a supplier switch,
not with the premises.
**GAP B1d-1.** No text gives the day the deduction stops. The build stops it on the last day supplied,
which errs toward the household (F11): a deduction after that day is taken from someone else's top-up.
**What our code did, and does.** `simulation.payment_method_dynamics.meter_recoveries` took weekly
deductions until the moved debt was recovered, with no end. A household that left kept paying its debt
through a meter it no longer used, and the desk posted that as cash. This is read from the code; how
many book accounts it touches is not yet measured.
Now `HouseholdPlanBook.record_supply_end` is told by `LivePaymentTriad.close_account`, and the seam's
`get_meter_recoveries` takes no deduction after the last day supplied. What is left goes to the
closed-account write-off a year after the final bill, as any other final-account debt.

### The meter never recovers more than the account owes (2026-12-12, K8 for EP4 B1c)
**What is established.** A debt-recovery rate on a prepayment meter recovers a debt (SLC 27.8(b), 28.17).
Once the debt is paid, there is nothing left for the meter to recover. A deduction taken after that day
takes money the household does not owe.
**PRACTICE (GAP B1c-1).** No published text was found on what a supplier does when debt already on a meter
is paid another way, for example when a pre-move bill is paid late after the exchange. Practitioner
practice is to reduce the debt balance programmed on the meter, so it stops once the account is clear.
**Choice.** At every read, the desk tells the meter the moved debt, capped at what the meter has already
taken plus what the account still owes on its ledger that day. So a deduction never takes the account
into credit. This errs toward the household (F11): late cash that arrives after a deduction can still
leave a small credit. That credit belongs to the household, and the meter does not take it.
**What our code did, and does.** Before: the meter took the whole moved debt whatever else was paid.
On the deduction harness, RESI00012 paid GBP 360 of pre-move bills late after its move, and its meter
went on to take 43 more deductions, ending GBP 253.02 in credit. After the change it takes GBP 83.54
and ends at 0.00. The other 7 moved accounts recover their full debt, as before.
`CollectionsJourneyDesk._post_meter_deductions`; control
`test_the_meter_never_takes_the_account_into_credit` and `test_a_meter_read_twice_still_takes_what_it_is_owed`.
How many book accounts this touches is not yet measured.

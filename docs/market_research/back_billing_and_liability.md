# Back-billing and liability for unbilled energy in GB domestic supply

**Knowledge:** back-billing-and-liability

**Asked by** the director, 2026-10-06: back-billing and liability "deserve proper knowledge work,
not a re-check of a toggle value. Treat them like the step-1 areas: sources, what's established,
what isn't, written up as knowledge. Then set the toggles from what you find." Knowledge work
only. The one file this pass changes besides this one is `assumption_toggles.yaml` (§7). Researched
2026-10-06.

**How figures are marked.** **[H]** = read in the primary document this session, as text (PDF
through `pdftotext`, web pages as raw HTML). **[M]** = from a secondary source, a summary, or an
earlier repo document that did not read the primary. **[D]** = derived here; the arithmetic is
shown. **GAP** = searched for and not found. Nothing here is unmarked.

**What this pass could and could not reach.** The session's web-search budget ran out early, so
the sources are the ones reachable by direct URL. Read in full: Ofgem's April 2017 open letter,
the November 2017 statutory consultation (with the draft SLC 21BA text and Ofgem's annotations),
the March 2018 decision, Ofgem's May 2020 open letter on SLC 21BA, Ofgem's 2019 licence guide on
billing, Ofgem's consumer page on back bills, Energy UK's *Energy UK Explains: Back billing* (Feb
2025), the Energy Ombudsman's *Our backbilling stance*, its annual data for 2025 and H1 2026, and
the Ombudsman Services / Trust Alliance Group annual reports for 2016–2020 and 2022–2025. **Not
reached:** the consolidated SLC 21BA text as finally made (the draft is used; the decision says only
Part B's start date changed), any Citizens Advice report after 2017, the Ombudsman's back-billing
counts for 2017–2023, any supplier's disclosed back-billing write-off, and UNC/BSC text.

*What named suppliers do about held bills and exception queues, what customers meet, and the pain
points with their ranges: `unbilled_energy_what_suppliers_do_and_what_customers_meet_2026-10-30.md`,
from the director's 30 Oct evidence pack.*

---

## 1. What back-billing is

**Definition.** A back bill is a supplier's demand for payment for energy a customer has already
used, and which the supplier has not previously asked them to pay for correctly. Ofgem's licence
wording turns on one act: the **charge recovery action**. That is a bill, or any other way of
seeking to recover charges, "including via a Prepayment Meter". The supplier "must only do so in
respect of units … which could reasonably be considered to have been consumed within the 12 months
preceding the date the charge recovery action was taken", plus standing and other supply charges
accrued in that window. [H] SLC 21BA.1, draft text, statutory consultation 16 Nov 2017, Appendix 2.

Three consequences follow from defining it by the *action*, not by the bill or the read.

1. **The 12 months run back from the date of the demand, not from the read and not from when the
   error was found.** [H] 21BA.1. The voluntary principle before May 2018 ran from "the error being
   detected and a corrected bill being issued". [H] Ofgem open letter, 3 Apr 2017, p.1.
2. **A statement is not a demand.** The Ombudsman's stance: "A direct debit statement is not charge
   recovery action … a supplier sending statements showing an increasing balance, even if these are
   based on accurate meter readings, does not amount to charge recovery action." A demand is a bill
   asking for payment, taking or raising a direct debit, or setting a debt recovery rate on a
   prepayment meter. [H] Energy Ombudsman, *Our backbilling stance* (supplier portal). Ofgem lists
   "accurately setting a customer's Direct Debit payments" as charge recovery action. [H] Ofgem open
   letter on SLC 21BA, 7 May 2020, p.1.
3. **Money taken counts as recovery.** If the payments taken covered the energy, nothing is barred,
   however wrong the bills were. Ombudsman Scenario B: no bills for 17 months, DD of £50 a month, a
   £7.43 credit when billing resumes. "Backbilling isn't applicable … Backbilling is not intended to
   refund customers' payments made for energy that they have used." [H] same stance page.

So **the quantity 21BA bars is not "the under-estimate".** It is the part of the customer's
*unrecovered* charges for energy used more than 12 months before the supplier first sought them.
For a customer who pays each bill on receipt, that comes to the same thing as the under-estimate.
For a direct-debit customer, it is the shortfall of collections against true charges. The
estimate's error matters only through the DD level.

Refunds are never limited: the condition "does not preclude a supplier from reimbursing consumers
for overcharging in the past, regardless of whether this was in the last 12 months". [H]
consultation, Appendix 3.

### The cases, kept apart

| # | Case | What has gone wrong | How it surfaces |
|---|---|---|---|
| B1 | **Estimate corrected by an actual read** | Bills on estimates under-stated use; a read arrives | A catch-up at the next actual read |
| B2 | **Meter never read** | B1 with a long gap: no access, a lost card, a locked cupboard, a landlord holding the key | A read or a meter exchange, often a **smart install** |
| B3 | **Billing-system failure** | The supplier had reads and did not use them, or sent no bills | The supplier finds the fault, or the customer complains |
| B4 | **Crossed meter** | The customer was billed on someone else's meter point | Usually the customer, or a neighbour's dispute |
| B5 | **New occupier never billed** | Supply ran on a deemed contract to someone the supplier never named | A name arrives, a debt trace, or a new account |
| B6 | **Direct debit set too low** | The account was billed, maybe on actual reads, but the DD collected less than the charges and was not raised | An annual DD review, a final bill, a switch |
| B7 | **Erroneous transfer returned** | Supply was wrongly switched away and comes back | The returning supplier bills the gap |
| B8 | **Prepayment debt not applied** | A debt or tariff was not loaded onto the meter | The supplier finds the missing debt |

All six cases the 2017 consultation published are B3, B5 or B8. In five of the six, the supplier
held reads or failed to bill or load a debt. None is a plain B2 no-access case. [H] consultation
¶2.3 and ¶2.9, case studies 1–6. That matters for §7: the complaint data the register has used as
evidence of **persistent non-reading** is at least partly evidence of **billing failure**, a
different mechanism.

---

## 2. Who is liable, case by case

**The rule.** From 1 May 2018 for domestic customers, and 1 November 2018 for microbusinesses, the
12-month limit applies in every case except four. [H] Ombudsman stance, which gives both dates. The
decision gives 56 days for Part A and six months more for Part B. [H] decision pp.13–14.

1. (a) The charge recovery action was taken before the condition took effect.
2. (b) A compliant demand was made and is being chased for non-payment.
3. (c) The supplier "has been unable to take a charge recovery action for the correct amount …
   due to obstructive or manifestly unreasonable behaviour" of the customer.
4. (d) Anything else Ofgem later specifies after consultation. None was found.

[H] 21BA.2. **The burden is the supplier's**, and it must keep evidence. [H] decision p.9; the
Ombudsman: "It is the supplier's responsibility to show the exception. The Energy Ombudsman will not
try to find this."

**What counts as obstruction.**
- **Counts:** theft; not keeping one's own meter in order; preventing physical access. The
  consultation's threshold is preventing "more than one reasonable attempt to gain access". [H]
  consultation ¶2.18–2.19.
- **Does not count:** "We do not consider a consumer to be obstructive or manifestly unreasonable
  when he or she does not supply a meter reading." [H] decision p.10. Nor does failing "to notice or
  report that they are being billed on estimates" (p.9). Nor does taking "all reasonable steps" to
  read under SLC 21B.4, which "is not an exception". [H] Ombudsman, *Reading the meter*.
- **Can count:** the Ombudsman's one worked exception. The supplier sends readers, writes four
  times, emails twice and phones, and warns the customer that "this could potentially result in a
  large balance". The customer still does not engage, so the supplier "could justify that there is
  an exception". [H] Ombudsman, *Exceptions*. **The warning is what moves it.**
- Ofgem expected customers dodging payment by passive non-cooperation "to be an issue in very few
  cases". [H] decision p.10.

| Case | Customer pays | Supplier bears | Industry (via settlement) | Status |
|---|---|---|---|---|
| B1 estimate corrected | Units used in the 12 months before the catch-up demand | Under-charged units older than that: their **revenue**. Their **wholesale cost** too, where settlement reconciles them (below) | Electricity energy settled past RF on an under-stated EAC goes into GSP group correction, shared across suppliers in the group | Rule [H]; settlement split [D]/[M] |
| B2 never read | As B1. All of it only if the supplier can evidence obstruction (21BA.2(c)) | As B1, usually larger. Gas is reconciled up to the line in the sand (AUGE: four years), so the supplier pays for gas it may only bill for 12 months | Gas read after the line in the sand stays in UIG ("no read at line in the sand", 55 GWh in 2024-25 [H] AUG table) | Rule [H]; settlement [M] |
| B3 billing failure | 12 months; nothing at all if payments taken covered the use (Scenario B) | Everything older and unrecovered | As B1 | [H] case studies; Ombudsman |
| B4 crossed meter | 12 months of their own meter's use, after correction | The rest; the customer is not at fault | Settlement was on the right meter points, so nothing to socialise unless reads were also missing | **GAP**: no source addresses crossed meters under 21BA. Liability inferred from the rule and the Ombudsman's erroneous-transfer stance [D] |
| B5 new occupier never billed | 12 months. A Deemed Contract is a "Relevant Contract" (21BA.6) | The rest, unless not telling the supplier is "manifestly unreasonable" | The occupier's use was settled to the supplier, so the supplier carries its wholesale cost | Deemed contract in scope [H]. **Whether silence on moving in is manifestly unreasonable: GAP.** Suppliers asked in 2017–18 (decision p.8, "has not told the landlord they are moving in or out") and Ofgem gave no further guidance (p.10) |
| B6 DD set too low | Shortfall within 12 months of the first demand: a DD increase or a bill | Shortfall older than that, **even with accurate bills** (Ombudsman Scenario A) | None: billing was not the problem | [H] Ombudsman; Ofgem consumer page; Ofgem 2020 letter |
| B7 erroneous transfer | 12 months | The rest. "A consumer's lack of action to rectify an erroneous transfer does not constitute obstructive or unreasonable behaviour" | — | [H] Ombudsman |
| B8 PPM debt not loaded | 12 months | The rest | — | [H] consultation ¶2.13, case study 3 |
| Theft / own meter not kept in order | All of it: the exception applies | Detection and back-assessment cost | Undetected theft: UIG / GSP correction | [H] consultation ¶2.18 |

*Checked 30 Oct 2026 against the primaries, for the director's unbilled-energy evidence pack:*
- *B2, the gas line in the sand.* UNC Modification 0398 was directed by Ofgem on 1 March 2013 ("The
  Authority directs that modification proposal UNC398 be made",
  ofgem.gov.uk/sites/default/files/docs/2013/03/395-398d.pdf). Its implementation is dated 1 April 2014,
  from a search summary of the Joint Office notice, which returned 404 when fetched. That is the rule
  across the 2016-2025 record. **Ofgem approved UNC 0896 on 22 August 2025, shortening the line in the
  sand from 3-4 years to 2-3 years** (ofgem.gov.uk/publications/0896-uniform-network-code-unc-changes).
  The "four years" above holds for the record we run. 0896's own go-live date was not established.
- *B5, a silent occupier.* The GAP narrows but does not close. The 2017 statutory consultation (¶2.16)
  rules out one reading: "we would not consider a consumer to have behaved obstructively or manifestly
  unreasonably if they fail to notice or report that they are being billed on estimates". It puts
  ignored or refused "reasonable requests to access the meter" within the exception, and says suppliers
  assess "on a case-by-case basis". Neither that consultation nor the March 2018 notice addresses an
  occupier who never registered. **That case stays GAP.**

**The direct-debit case, and Energy UK's reading.** Energy UK says back-billing "stops energy
suppliers legitimately billing energy customers for energy costs where after 12 months … The
customer's Direct Debit amount was previously set too low to cover any charges due". [H] *Energy UK
Explains: Back billing*, Feb 2025, p.1. That list matches Ofgem's own consumer page word for word.
[H] Ofgem, *What to do if you get a back bill*. Read alone, it looks wider than the licence text.
The Ombudsman's stance reconciles the two:
- A DD that was set too low and never raised means **no demand was made for the shortfall**.
- Statements showing the growing balance do not count as a demand.
- So once the supplier does raise the DD or bill the balance, shortfall older than 12 months is
  barred.

By 2019 the Ombudsman was already seeing exactly this failure: "Suppliers failing to apply a
backbilling reduction in situations where it'd failed to complete an accurate direct debit review
within a 12-month period." [H] Ombudsman Services, *Energy Sector Report 2019*, p.10. **This is the
link to SLC 27.15:** the DD must be set on "the best and most current information" [H] consultation
¶1.15. A DD review that does not seek the balance it finds lets that balance age past recovery.

**Microbusiness.** Part B from 1 November 2018 [H]. Before that there were voluntary standards of
three years (electricity) and four years (gas), with 12 of 17 signatories already at 12 months by
May 2016. [H] consultation ¶1.20, ¶2.10. Larger non-domestic customers are not protected.

**Before May 2018 (2016 to April 2018 of our window).** Ofgem's 2007 principle applied "if a
supplier is at fault", over the 12 months before the error was found. [H] open letter 2017. It was
written into Energy UK's Billing Code. Its signatories were the six largest suppliers, with 81% of
domestic gas and 83% of domestic electricity customers in Q1 2017. [H] consultation ¶2.43. The
"large majority" of other domestic suppliers also followed at least 12 months [H] decision fn 11,
and the Ombudsman applied the principle to all domestic cases [H] decision p.12. The Billing Code
closed in 2019. [H] Energy UK 2025.

**Where unbilled energy lands in settlement** ([D] from [M] mechanics, set out in
`unbilled_energy_and_revenue_assurance.md` §2 K6; the BSC and UNC text was not read this pass):
- **Electricity.** NHH volumes are reconciled at reads up to RF at 14 months. A settlement day that
  reaches RF without an actual read stays settled on its EAC, and any GSP-level difference is spread
  by GSP group correction. So under-charged energy **12–14 months** old is paid for in settlement but
  cannot be billed: the supplier loses revenue *and* carries the cost. Beyond RF the cost is
  socialised and the supplier loses only the margin.
- **Gas.** Reconciliation runs about four years (AUGE [H]), so the supplier pays for nearly all
  under-charged gas and can bill only 12 months of it. **For the same gap, gas exposure is larger
  than electricity's.**

---

## 3. Scale

| Year | Measure | Value | Source |
|---|---|---|---|
| 2012–2015 | Back-billing cases at Citizens Advice / Ombudsman | Chart only, rising; values not given as numbers | [H] consultation Fig. 1–2 (no table) |
| 2016 | Domestic back-billing cases | **>6,000** Citizens Advice Consumer Service (**>15%** of its cases); **>4,000** Ombudsman (**12%**) | [H] consultation ¶2.1 |
| 2016 | Microbusiness back-billing cases | **375** Citizens Advice, **399** Ombudsman, about 10% of each body's microbusiness cases | [H] consultation ¶2.7 |
| 2016 | Share of Citizens Advice back-billing cases at the six largest suppliers | **>60%** | [H] consultation ¶2.5 |
| 2016/17 | Median domestic back bill (complaints) | **£1,160**; median length **24 months**; extremes **>£10,000** (n = 203 CA cases, Oct 2016–Mar 2017, customer-reported) | [H] consultation ¶2.1 and fn 16 |
| 2016/17 | £ that should have been written off under a 12-month limit, CA consumers only | **£0.8m–2.3m a year**; Ofgem calls it a likely understatement | [H] consultation ¶2.2, ¶2.48 |
| 2015/16 | Households hit by large late bills | "As many as 2.1 million", averaging **£206**, 15% over £250 | [M] CA press release 29 Feb 2016, via `practitioner_questions_as_assumption_toggles.md` (quote read there; survey method not given) |
| H1 2017 | Domestic consumers with no accurate bill for over a year | **just over 7%** (CA data) | [H] consultation ¶1.1 |
| Q1/Q2 2017 | Median supplier (>5,000 accounts) with a read-based bill in the year | **94.80% / 94.40%** | [H] decision p.10 |
| Q2 2017 | Smart: domestic smart bills estimated; smart customers >6 months without an accurate bill | **6%** (range 4–24% by supplier, BEIS); **2.9%** (CA RFI) | [H] consultation ¶2.28 |
| 2012–13 | Microbusiness back bills (RFI) | Majority under 3 years and under £2,000; a minority over £20,000 or over 5 years | [H] consultation ¶2.8 |
| 2017 | Industry cost of the rule | "around £60m", one supplier's estimate (meter readers plus write-offs). **Ofgem did no impact assessment** under s5A Utilities Act | [H] decision p.12; consultation ¶2.41 |
| 2017 | Ombudsman | "Switching replaces back-billing as the hot topic"; no count given | [H] OS *Energy Sector Report 2017* |
| 2018–19 | Ombudsman | Inconsistent application after the licence change; DD-review failures; no count given | [H] OS *Energy Sector Report 2019* p.10 |
| 2020 | Supplier T&Cs | 63 domestic suppliers checked; all said they adhered; **34** had T&Cs that misstated the rule | [H] Ofgem letter 7 May 2020 |
| 2020–2023 | Ombudsman back-billing count | **GAP**. Annual reports name back-billing among the top five categories; counts not given | [H] TAG ARs 2024–25 |
| 2024 | Ombudsman back-billing cases | **3,238** (of 92,938 accepted cases, ≈3.5% [D]) | [H] EO *Annual data 2025* |
| 2025 | Ombudsman back-billing cases | **3,216** (of 80,256 accepted, ≈4.0% [D]); billing overall 56%; 71% of all cases upheld (not back-billing-specific) | [H] same; TAG AR 2025 |
| 2024 | Energy UK | back-billing "only 4–5% of total complaints to the Energy Ombudsman" | [H] Energy UK Feb 2025 |

**What the ratios count.** The 3.5% and 4.0% are back-billing cases over all accepted cases in the
same year: one count over another in the same scheme. The Ombudsman also says "as many as 75% of
consumers who could use Energy Ombudsman do not do so" [H], so escalations are a lower bound on
disputes, and disputes are a lower bound on back bills.

**Around the 2018 change.** Ofgem expected the rule to bring "a significant decrease in cases".
[H] consultation ¶2.37. Ombudsman back-billing cases went from **>4,000 in 2016 to ~3,200 in
2024–25**, while total Ombudsman cases roughly doubled over the crisis. These are two endpoints with
no series between them. They cannot separate the rule from smart meters, the crisis or the Billing
Code's closure: **I cannot attribute the fall.**

**Not established (GAP):**
- how many back bills are issued a year;
- their size distribution across the population (only the complaint median is published);
- how much revenue suppliers write off under 21BA, by supplier or in total;
- what share of back bills carry any write-off;
- the 2017–2023 Ombudsman series.

No supplier disclosure of 21BA write-offs was found. Centrica's 2024 accounts, read in the sister
document, report unread revenue and provisions but not 21BA write-offs.

**Scale against our book.** [D] 3,216 escalated back-billing disputes in 2025, over roughly 28–29m
GB domestic households [M], is about 1 per 9,000 households a year. A 175-account book would expect
about 0.02 escalated disputes a year. **Escalations cannot be observed at our book size.** Any
back-billing figure the company publishes must be in barred energy and money, not complaints.

---

## 4. What a supplier sees, and what it must decide

**Sees (its own books):**
- every bill, its basis (actual, customer or estimated read) and its date;
- every read and its source;
- every payment taken, the DD amount and its review dates;
- every charge recovery action and its date;
- its own record of access attempts and warnings, which is the only evidence that can carry
  21BA.2(c);
- at an actual read, the **register advance over the whole unread run**.

**From the industry:** EAC/AQ for its points; its settled volumes per run and the reconciliation
charges.

**Does not see:** true use in each month between reads. So it must *apportion* the advance to say
which units "could reasonably be considered" to fall inside the 12 months. The licence asks for a
reasonable apportionment, not a day count. The natural one is the supplier's own consumption profile.

**Decisions, and what the rule does to each:**
1. **When to read.** SLC 21B.4 requires all reasonable steps to read at least once a year [H]. The
   rule turns that into a money cliff. Once an account has been unread for more than 12 months,
   each further month bars about one more month of any under-charge. So **the value of a read is
   concentrated on accounts approaching 12 months unread**, and on accounts whose DD sits below
   their use.
2. **When to estimate, and how.** Every unread period. Under-estimates are cheap inside 12 months
   and lost beyond them. A biased-low method costs money only on long gaps.
3. **When to bill the catch-up.** At once. **Each month a found under-charge goes unbilled moves a
   month of it out of the window.** [D] from 21BA.1.
4. **What a DD review must do.** Seek any balance it finds (a DD increase or a bill) inside 12
   months. A review that only resets the DD to forward use leaves the balance unsought.
5. **How far back.** Twelve months from the demand. Further only on evidence of an exception. The
   decisive evidence is documented access attempts **with a warning of the consequence**.
6. **Whether to treat a long gap as obstruction.** Only with that evidence. The Ombudsman decides
   against a supplier that cannot tie its conclusion to one of the four exceptions.

---

## 5. What our code does (discovery)

| Element | Where | Verdict |
|---|---|---|
| The 12-month cap | `company/billing/back_billing.py` (`BackBillingAssessment`, 365 days back from `billing_date`, start 2018-05-01) | **Right** for a domestic pay-on-receipt catch-up. Anchored on the bill date, as 21BA.1 is |
| Microbusiness | Same module, `is_microbusiness` | **Wrong start date**: Part B starts **2018-11-01**, but the module applies 2018-05-01 to both. No caller sets `is_microbusiness` yet (`obligations_register.microbusiness_back_billing_cap`) |
| Before May 2018 | `cap_applies` returns False before 2018-05-01 | **Too harsh to customers.** The voluntary principle applied to 81–83% of the market and was applied by the Ombudsman. New toggle `q2_pre_2018_voluntary_cap_coverage` (§7) |
| Which units are barred | `barred_fraction` apportions the run **by days** | **Approximate.** 21BA asks for units "reasonably considered" consumed in the window. The company already holds a published monthly profile (`company/billing/unread_month_estimate.py`). A winter-heavy gas run split by days misplaces the boundary units |
| The comparator | `monthly_bill_assembly._resolve_catchup` writes off `(true − estimated bills) × barred_fraction`, for **every** payment method | **Wrong for direct debit.** Under the Ombudsman's Scenario B, payments taken are charge recovery. A DD account whose collections covered its use has nothing barred, yet the code writes off. Under Scenario A, a DD account billed on **actual** reads, with a shortfall not sought within 12 months, has the old shortfall barred, yet the code writes off nothing, because there was no estimate to correct |
| *Corrected 2026-10-16* | the two rows above and below | **Fixed the same day this table was written, and traced on the published run.** `_resolve_catchup` now follows the payment method: pay-on-bill bars the old part of true against billed and writes it off at the catch-up; direct debit puts the catch-up on a statement and writes nothing off there, and `simulation/dd_balance_book` bars the old unrecovered charge at the final bill (and at the review when it seeks the balance). On run `2248e3baf` that reproduces £33,769.60 barred over 153 accounts. §13 has the census |
| DD review | `company/billing/dd_review.review` sets the DD from forward annual spend, ±5% band | **Does not seek the balance.** It never makes a charge recovery action for the accumulated shortfall, so under 21BA that shortfall ages out after 12 months. Whether any other path (final bill, `dd_collections_desk`) seeks it was **not traced**. No module applies 21BA to a DD balance (grep: no `21BA` or back-billing reference in `dd_review*`, `dd_balance_book`, `dd_collections_desk`) |
| Compliance gate | `company/compliance/domain_invariants.check_back_billing_cap_respected` | Re-derives the same days-based, estimate-based test. **It inherits the comparator defect.** It is green on a DD account where 21BA bars nothing, and silent on Scenario A |
| The read process | `simulation/meter_reads.py` (two classes, easy rate solved to `q2_no_read_12m_share`, no forced read) | **Right shape**, and it now lets the cap bind. The hard class stands for *no access*. **Billing failure (B3), the main source of the published complaint cases, is not a read process** and is absent. Our own company never fails to bill |
| Energy measure | `company/billing/billing_accuracy.py` (K3 barred kWh, D48) | Measures barred energy on the estimate comparator. Decade run: 1.05% (electricity) and 1.25% (gas) of undercharge kWh barred, 17 and 6 barred true-ups (`unbilled_energy_and_revenue_assurance.md` §5). **No published comparator exists** (§3 GAP) |
| Deemed / unnamed occupier | `sim/customer_state_layer.py` `unnamed_kwh_expected` (W2_36 slice 3); billed from the move date (B7 slice 3), the window booked as occupier debt (B7 slice 4) | Billed, not collected. 21BA applies to the deemed leg (21BA.6). The default unnamed spell (`q1_unnamed_months_per_cot` = 3, high 6) sits inside 12 months, so it bites only in the tail |
| Settlement side | `EP5_settlement_true_ups` 0/3 | Barred energy is a revenue loss only. The 12–14-month electricity band and the gas reconciliation window, where the supplier pays for energy it may not bill, do not reach cost |
| Theft | `company/billing/revenue_protection_register.py` (3-year back-bill) | Consistent with the theft exception. The world generates no theft (sister doc K4) |

---

## 6. Gaps

**Knowledge not established (searched, or not reachable this pass):**
1. Population counts and sizes of back bills, and £ written off under 21BA, 2016–2025 (§3).
2. Ombudsman back-billing counts for 2017–2023.
3. **Whether a bill addressed to "The Occupier" is a charge recovery action** against an occupier
   named later. It decides how much of B5 the rule bars. **Practitioner question.**
4. **Whether a normal annual DD review seeks the balance** (raises the DD to recover arrears) or only
   resets to forward use. It decides how much of B6 arises in a well-run supplier. **Practitioner
   question.**
5. How often suppliers successfully invoke 21BA.2(c) (obstruction) in practice. Ofgem says "very
   few"; no count exists.
6. Crossed meters under 21BA: no published treatment; liability here is inferred.
7. ~~The final made text of SLC 21BA~~ **Closed 2026-10-08.** The consolidated electricity SLCs
   (to 1 August 2025, p.169-170) carry 21BA.1-21BA.9 as drafted, with 21BA.9(b) putting Part B in
   force "on and from 01 November 2018" [H]. The draft used in §1-2 stands.
8. Share of smart meters in the 2017 base behind the 7% (needed to restate it for traditional meters
   only; §7).
9. BSC/UNC text on reconciliation cut-offs (RF/DF; the gas line in the sand). Used here as [M].

**Commons gap:** ~~`docs/domain_artefact_library/regulatory/` still has no SLC 21BA artefact.~~
**Closed 2026-10-16:** `docs/domain_artefact_library/regulatory/slc_21b_21ba_reads_and_back_billing.md`
holds 21B and 21BA, copied from the [H] quotations on this page and its sister page.

**Code gaps, in the order other work rests on them:**
1. ~~The barred amount uses the wrong comparator for DD customers, and DD balances carry no 21BA at
   all (§5).~~ **Closed 2026-10-06; traced on the published run 2026-10-16 (§13).**
2. The DD review never seeks a balance, so it cannot make the charge recovery action the rule
   expects.
3. Units are apportioned by days, not by the company's own profile.
4. The microbusiness start date is wrong, and the voluntary regime before 2018 is missing.
5. The deemed-occupier leg (B7 slice 3), when built, must carry 21BA.
6. Barred energy does not reach settlement cost (EP5).

---

## 7. Toggles set

| Toggle | Old | New | Basis |
|---|---|---|---|
| `q2_no_read_12m_share` | 0.07 (0.054–0.07) | **0.07 (0.054–0.08)** | Default and low unchanged ([H] consultation ¶1.1; decision p.10). **High raised.** The world applies the share to read-exposed traditional meters, but Ofgem's 7% is over all domestic consumers, and smart customers were read far better (only 2.9% went more than 6 months without an accurate bill, [H] ¶2.28). For a smart share s of the base, the traditional-only share is about 0.07/(1−s); for s ≤ 0.15 that is ≤ 0.082 [D]. s is [M], unverified (gap 8) |
| `q2_persistent_unread_share` | 0.01 (0–0.03) | **0.01 (0–0.03), basis restated** | Values kept; the evidence for the default is weaker than the register said. The complaint median of 24 months is real [H]. But every published case study behind it is a billing failure, an ignored read, or a debt not loaded, not a no-access meter (§1). So the 24-month evidence argues for a **billing-failure mechanism** at least as much as for persistent non-reads. The no-access class is still evidenced qualitatively: locked cupboards, landlords holding keys (decision p.8) |
| `q2_mean_under_estimate_on_a_catch_up` | 0.10 (0.05–0.20) | **0.10 (0.05–0.20), meaning narrowed** | Values kept. Since D48 slices 3–4 the company makes the estimate, so this is a **check on the company's estimator**, not a world input; no code reads it (grep). And it sets barred revenue **only for customers who pay on receipt**. For DD customers the barred quantity is the collection shortfall older than 12 months (Ombudsman Scenarios A/B) |
| **new** `q2_pre_2018_voluntary_cap_coverage` | — | **0.83 (0.0–1.0)** | Share of domestic catch-ups billed before 1 May 2018 to which a 12-month limit applied. Default: signatory share of domestic electricity, Q1 2017 [H] ¶2.43. Low: the code's current behaviour, treating estimate under-reads as not the supplier's fault. High: the Ombudsman applied the principle to all domestic cases [H] decision p.12, and most non-signatories followed it [H] fn 11 |
| **new** `q2_obstruction_exception_share` | — | **0.0 (0.0–1.0)** | Share of the persistent-unread class whose gap would qualify under 21BA.2(c) **if the company has documented repeated access attempts and a warning**. Default: Ofgem's "very few cases" [H] decision p.10; not supplying reads is not obstruction [H]. High is a bound only. It is conditional on a company action the code does not yet take (logging attempts and warnings) |

**A toggle not added: "the share of back-bills written off under the limit".** That share is an
**output** of the world's read process and the company's billing and DD behaviour, not an input.
No published value exists to calibrate it against (§3 GAP 1). It belongs on the D48 page as a
measured figure with its interval, not in the register as a dial.

---

## 8. What this says about the order of work

1. **Fix the comparator before any further measurement of barred revenue.** This is company-side,
   needs no world change and no new number, and decides what every back-billing figure means.
   - Give each account a **date of last charge recovery action**: a bill demand, a DD taken or
     raised, a PPM recovery rate.
   - Bar the part of the **unrecovered** balance that relates to units used more than 12 months
     before the next action.
   - For pay-on-receipt accounts this reproduces today's figure. For DD accounts, which are most of
     the credit book [M], it removes write-offs that are not owed (Scenario B) and adds the ones the
     code misses (Scenario A).
   - `check_back_billing_cap_respected` must move with it, or it will red on the correction.
2. **Then make the DD review seek the balance it finds**, inside 12 months. That is the
   SLC 27.15 / 21BA link the Ombudsman saw suppliers fail in 2019. It shares one definition of
   "charges due" with the debt work (`debt_and_collections.md`). **Ask the director gap 4 first**:
   whether a normal review raises the DD to recover arrears is practitioner knowledge, and it
   decides the design.
3. **Cheap corrections, in passing:**
   - apportion barred units by the company's own profile;
   - Part B from 2018-11-01;
   - read `q2_pre_2018_voluntary_cap_coverage` for 2016 to April 2018.

   Each one moves the measured barred share. Measure each against the current figure **one variable
   at a time**, and write the predicted direction down first.
4. **B5 waits for B7 slice 3**, and for the director's answer on gap 3.
5. **EP5 carries 21BA's cost side.** The 12–14-month electricity band, and gas up to the line in the
   sand, are where the supplier pays for energy it cannot bill.
6. **Billing failure (B3) is not a world mechanism.** It is the company's own. Our company bills
   perfectly by construction. If the evidence of large, long back bills is mostly B3, then the
   world's persistent-unread class is not the right place to reproduce it. That is a reason to keep
   π small, not to raise it.

Nothing found argues for the read rate (`q2_no_read_12m_share`) as the next lever. Calibration of
reads is done to the published moment. The open error is in **what the company counts as barred**.

---

## 9. Empty properties: who pays during a void, and how it meets the 12-month limit

*Added 2026-10-08 at the director's request ("who carries the cost when a property is empty
between tenants (landlord as owner/occupier, void periods), and how that interacts with deemed
contracts and the 12-month limit"). Texts fetched 2026-10-08 and read as text. The session had no
web-search budget left, so sources are those reachable by direct URL; case law was **not searched**.*

### 9.1 Three periods, three different customers

A move-out followed later by a move-in splits into three periods. They are different legal
relationships and must not be merged (the CoT register currently merges the second and third,
`home_moves.md` G5).

| Period | Who is the customer in law | Source |
|---|---|---|
| **(a) Outgoing tenant's tail.** Move-out day until their contract ends | The outgoing tenant. The contract ends on the move-out date if they gave **two working days'** notice; otherwise at the earlier of two working days after they tell the supplier, or the day "any other person begins to own or occupy the premises and takes a supply". They are "liable for the supply … until the date on which that contract ends" | [H] SLC 24.1, 24.2(a), consolidated electricity SLCs to 1 Aug 2025, p.216. A Deemed Contract must carry the same term (SLC 7.5(b)) |
| **(b) The void.** From that end until someone moves in | **Electricity:** a deemed contract "with the occupier (**or the owner if the premises are unoccupied**)", from the time supply began on that footing. **Gas:** the deemed contract is "with the consumer"; the gas text has no "owner if unoccupied" words, though 8(2) names "the owner or occupier" who "takes a supply" | [H] Electricity Act 1989 Sch 6 para 3(1); Gas Act 1986 Sch 2B para 8(1)-(2), legislation.gov.uk, revised text |
| **(c) Incoming occupier.** From move-in | The new occupier, on a deemed contract "as from the time … when he began so to supply" them. Nothing before move-in: "You don't have to pay for energy that was used before you moved in" | [H] Sch 6 para 3(1); Citizens Advice, *Check if you're responsible for paying an energy bill* |

Citizens Advice's consumer guidance states the same split from the tenant's side: "You usually need
to pay for energy until 2 days after you told the supplier you were moving", and "If the other
person didn't move in straight away, you might still have to pay for some of the energy before they
moved in" [H].

**What follows [D, from the three rows]:**
- **A tenant who leaves without telling anyone stays liable through the void** until they do tell
  the supplier, or someone moves in. The landlord's liability starts only when the tenant's
  contract ends. So "the landlord pays for voids" is true only for voids the supplier was told about.
- **Void energy cannot be charged to the incoming tenant.** It belongs to the outgoing tenant (a)
  or the owner (b). A supplier that bills the whole run from the last read to "The Occupier", and
  later names the incoming tenant, must split it at the move-in date.
- **What the void costs is mostly standing charge.** An empty home's use is small (frost
  protection, a fridge left on), but the standing charge accrues every day. **GAP:** no published
  source gives ~~domestic void length or~~ void consumption *(corrected 2026-10-08: void
  length is published for social and private re-lets, §11)* (`home_moves.md` §2.4, re-confirmed: the
  Ofgem CfI of Dec 2025 and its June 2026 summary of responses give neither).

### 9.2 Does the 12-month limit protect a landlord?

- **The deemed leg is in scope.** "Relevant Contract means any Domestic Supply Contract and Deemed
  Contract" [H] SLC 21BA.6.
- **The test is the premises, not the person.** 21BA Part A protects a "Domestic Customer": "a
  Customer supplied or requiring to be supplied with electricity at Domestic Premises" [H] SLC
  definitions. SLC 6.1: "a Domestic Premises is a premises at which a supply of electricity is taken
  wholly or mainly for a domestic purpose except where that premises is a Non-Domestic Premises" [H].
  An owner deemed to contract for an empty flat is a Customer supplied at those premises. **[D]
  reading: the owner of an ordinary domestic let is protected as a Domestic Customer for the void.**
  No Ofgem text read applies 21BA to a landlord or a void in terms. Whether premises with nobody
  living in them are still supplied "for a domestic purpose" is **not addressed (GAP)**.
- **Two landlord cases are expressly non-domestic, so Part A does not protect them [H]:**
  - **Bills-included lets.** SLC 6.2(a): premises are Non-Domestic where the person who contracts
    with the supplier provides "a residential or any other accommodation service at the premises" on
    terms that "are commercial in nature and include a charge for the supply of electricity". That
    covers the typical HMO or all-inclusive let where the landlord holds the account.
  - **Portfolio contracts.** SLC 6.5-6.6: a Domestic Premises supplied under a Multi-Site Contract
    with the owner's non-domestic premises "will be treated as a Non-Domestic Premises … until that
    contract ends".
- **A landlord in either case** is protected only if it is a Micro Business Consumer, and only from
  **1 November 2018** (21BA.7, 21BA.9(b)) [H]. A larger letting business has no back-billing limit.
- **The landlord was named in the 2018 consultation, and Ofgem did not answer.** Suppliers asked
  whether a customer is at fault when "the consumer has not told the landlord they are moving in or
  out of the property", when "the meter is behind a locked cupboard and the landlord holds the key",
  or when "the supplier bills the building company instead of the property". Ofgem's reply was
  case-by-case assessment [H] decision 5 Mar 2018 p.8, p.10. **A landlord's silence about a void is
  therefore not established as "manifestly unreasonable" (GAP)**; on the general rule, not
  telling the supplier is not obstruction (§2).

**So, case by case [D, from §9.1 and 21BA]:**

| Who | Supplier can charge | Limited to 12 months before the demand? |
|---|---|---|
| Outgoing tenant, for (a) | The tail, including a void they did not report | Yes. Domestic Supply Contract |
| Landlord / owner, for (b), electricity | Void use and standing charges, once identified | Yes on the reading above for an ordinary domestic let (Deemed Contract, domestic premises). **No** for a bills-included or multi-site landlord (SLC 6.2(a), 6.6) unless it is a microbusiness, and then only from Nov 2018 |
| Owner, for (b), gas | As electricity **if** the owner is the gas "consumer" in a void | **GAP**: the statute's words differ; no guidance found |
| Incoming tenant, for (c) | From move-in only | Yes (Deemed Contract, 21BA.6). The "Occupier"-bill question is gap 3 |
| Anyone, for the void, when nobody is identified | Nothing | The supplier carries it: it is settled to the supplier and billable to nobody |

### 9.3 Change-of-tenancy practice, as published

- **Suppliers bill "the occupier".** "Under these circumstances energy suppliers create a 'deemed
  contract' in the name of 'the occupier' for the new occupier (this is why they are often referred
  to as 'unnamed accounts')". This cohort "may be responsible for between 20% to 40% of the overall
  debt figure", a share "stable since before the energy crisis" [H] Ofgem, *Tackling Energy Debt in
  the Supplier Home-Moves Process*, call for input, 9 Dec 2025, ¶2.5 and summary.
- **GB is unusual in keeping supply on.** "Internationally, the GB energy system is unusual in
  assuming supply will continue when the occupier changes"; France, Italy, Spain, Portugal, Brazil
  and the USA disconnect [H] same, ¶1.6 and fn 1.
- **Ofgem's proposed change is after our window.** Suppliers would be allowed to switch a SMETS2
  meter to prepayment mode when told of a move-out, with a deemed contract in the name of "the
  occupier" [H] same, ¶1.7, ¶2.6, ¶3.11. In the June 2026 summary, suppliers asked for "better
  advance notification from landlords or agents", and "how to engage landlords in the process" was
  a key concern [H] Ofgem, *Home Moves CfI: Summary of Responses*, June 2026, ¶3.15, ¶4.3.
- **The Ombudsman's expectation.** "There is a general expectation that a customer will contact
  their energy supplier to confirm they have moved"; and where "a supplier has failed to process a
  change of tenancy", it considers whether it is reasonable to charge the deemed rates [H] Energy
  Ombudsman, *Deemed contracts and rates* (supplier portal), read 2026-10-08.
- **Landlords and agents as a channel.** Not a licence duty on anyone. A landlord who includes
  energy in the rent is the customer: "If you pay your landlord for energy … They should send the
  bill to your landlord instead" [H] Citizens Advice, same page.

### 9.4 Not established

1. Domestic void length and void consumption (GAP, as `home_moves.md` §2.4). **Partly closed
   2026-10-08:** void length is now published for social and private re-lets. The owner-occupier
   void and void consumption are still GAPs (§11).
2. Whether the owner of an empty gas-connected property is the gas "consumer" under Sch 2B
   para 8(1) (GAP).
3. Whether 21BA protects a landlord for a void: the reading in §9.2 is derived, not stated by Ofgem
   (GAP).
4. Case law on landlord liability for void energy (**not searched** this pass).
5. How often a supplier learns of a void at all, rather than finding it later from a final read
   (GAP; the CfI says only that notifications "are often late", toggle `q1_move_out_notice_share`).

### 9.5 What this means for the world and the company

- **The world must hold three legs, not two.** `company/crm/change_of_tenancy_register.py` calls the
  void leg `VOID_OCCUPIER`, "Ofgem's 'occupier' account". In law (b) belongs to the **owner** and (c)
  to the **incoming occupier**. They are different debtors, with different collection routes.
- **The world's void start is honest.** `sim/customer_state_layer.VOID_GAP_UNKNOWN_REASON` does not
  draw a void length, because none is published. That should stay until the director answers the
  practitioner question: *"For a domestic let, how long are voids typically, and do you bill the
  landlord for them in practice, or write the standing charges off?"* New toggle
  `q1_void_months_per_move_out` holds the answer as `null` until then (added to
  `assumption_toggles.yaml` 2026-10-08; the §7 table records the 2026-10-06 pass and is unchanged).
  `q1_unnamed_months_per_cot` stands: it bounds leg (c), not the void.
- **The company can only bill a landlord it knows.** A landlord record is an observable (a letting
  agent's notice, `self_rationing_detector.AccountRecordType.VOID_NOTIFICATION`). Without one, the
  void's cost stays with the supplier, which is the realistic default.

---

## 10. The four practitioner points against the build

*Added 2026-10-08. One table for the director's item 2 of 2026-10-07: each lever the four points bear
on, what it is today on origin, and whether the evidence agrees. Point (a) is §9 here; (b) and (c)
are `read_access_and_theft_duties.md` §8 and §9; (d) is `bad_debt_provisioning.md` §9. Contradictions
are filed in `docs/staging/SEAT_FINDING_THE_FOUR_PRACTITIONER_POINTS_CONTRADICT_FOUR_LEVERS_2026-10-08.md`.
Figures under "today" were read from the code, and the recovery figures were printed from it.*

| Point | Lever | Today | Verdict |
|---|---|---|---|
| (a) | `docs/design/curriculum/home_moves_activation.json` `activated` (the director's open row `home-moves-can-now-be-switched-on`) | `false` | **Agrees with the proposal to switch on.** Nothing in §9 argues against it. One stale sentence: the row still says "the incoming account pays for the whole change-of-tenancy window". Since B7 slice 4 (`dfa787a37`), that window is booked as occupier debt, so the bias the row names is gone. Switching on also makes the second row for point (c) live. |
| (a) | B7 slice 4: `simulation/run_phase2b` books `occupier_debt_gbp` on incoming-leg rows before `unnamed_until` (`q1_unnamed_months_per_cot`, default 3), and books no recovery | The window from the move date is the incoming occupier's debt, never collected | **Agrees** on the amount and on recovery. Recovery of CoT debt is a GAP, and (d) puts recovery after write-off near 5p, so zero is close. The world draws no void (`VOID_GAP_UNKNOWN_REASON`, `q1_void_months_per_move_out` null), so it never meets the owner's leg. That is consistent with the GAP, not contradicted by it. |
| (a) | `company/crm/change_of_tenancy_register.DeemedLeg.VOID_OCCUPIER` | The void leg is labelled as "Ofgem's 'occupier' account" | **Contradicts.** For an unoccupied premises the deemed contract is with the owner (Electricity Act 1989 Sch 6 para 3(1)). That is a different debtor with a different collection route. Today only `deemed_legs()` counts it, and no collection reads it. |
| (b) | World settlement equals true consumption, with no reconciliation runs and no GSP smear (`unbilled_energy_and_revenue_assurance.md` §5) | — | **Agrees for 2016-2025.** MHHS migration starts Oct 2025 and the 4-month timetable starts 2 Jul 2027, so neither is inside the record. Nothing to change. This becomes a gap only if the world runs past 2025. |
| (b) | `company/billing/unread_month_estimate.py` (D48) | Estimates the unread month from season | **Agrees.** MHHS does not change estimated billing for a traditional meter (§8.3 of the read-access page). |
| (c) | `simulation/meter_reads.is_hard_to_read(customer_id)`, `q2_persistent_unread_share` 0.01 | Keyed to the customer, uniform | **Contradicts the key; the share stands.** Every published cause of no-access is a trait of the premises and outlives the tenant (Ofgem 2018 p.8). This does nothing while moves are off, because each premises has one customer for life. Once moves are on, an incoming occupier redraws the class. The premises keying is already W2_36's (read-access §5, §9.3). The relative risk by tenure is a GAP (`q2_persistent_unread_relative_risk_private_rented` null), so uniform is the honest default. |
| (c) | `simulation/premise_population.smart_read_share(year)`: one national curve, 10.6% (2016) to 68.9% (2024) | Not tilted by tenure | **Contradicts a measured tilt.** EHS 2022-23: 57.0% of private renters have no electricity smart meter, against 43.9% of owner occupiers (ratio 1.30; gas 1.24). This changes who is exposed to manual reads, not the national share. |
| (d) | `q3_post_write_off_recovery_share` 0.05 (0.02-0.086) | Read by no code | **Agrees with the evidence, but no code reads it.** The world types its own rates (next row). |
| (d) | `simulation/arrears_engine`: `DCA_RECOVERY_RATE` {OVERWHELMED 0.30, NEUTRAL 0.20} less `DCA_COMMISSION_RATE` 0.15, and `DEBT_SALE_HAIRCUT_PCT` 0.12 for AVOIDANT. Reached in the run through `compute_debt_recovery` (phase 4c). | Net 25.5p, 17.0p and 12.0p per GBP written off at the final bill's due date | **Partly contradicts.** For a write-off that early, the comparable figure is the 10-25p implied by Centrica's final-bill coverage, and 17-25.5p sits at or above its top. The 12p sale is above both published purchase prices (5.4p, 9.3p), on debt only about 120 days past due. All three are marked "illustrative", and none reads the register. |
| (d) | `company/finance/debt_collection._RECOVERY_PROBABILITY`, docstring "60-75p/GBP" | 0.65 at DCA | **Contradicts** (already in §5.1 of the provisioning page). No source supports 60-75p, and the purchase market pays 5-9p. |

---

## 11. How long a void lasts, by tenure, and what an empty home uses

*Added 2026-10-08 for the director's order "Voids first". The world will draw a void after each
move-out, and its move hazard is by tenure (`simulation/arrival_route.home_move_rate_per_household_year`:
owner, private rent, social rent). So the void is established here by tenure. Pages were read in
full on 2026-10-08. The web-search budget was spent, so sources are those reachable by direct URL
and the GOV.UK search API.*

**What is being measured.** It is the time from the outgoing occupier's tenancy ending to the next
occupier's tenancy starting, for the home that was **vacated**. That is period (b) in §9.1, the
owner's leg, plus any of period (a) the supplier was not told about. It is not the incoming
occupier's unnamed months (`q1_unnamed_months_per_cot`). The tenure that matters is the vacated
home's. The EHS split the world draws is by tenure **moved into**. A renter who buys leaves a
private-rented void behind, so the two splits differ.

| Tenure (home vacated) | Void length | Statistic | Source | Date |
|---|---|---|---|---|
| Social, England, general needs | **35 days** (34 in 2023/24) | median, per re-let | [H] MHCLG, *Social housing lettings in England, tenancies, April 2024 to March 2025*, §4.2 (CORE) | 2024/25 |
| Social, England, all (general needs + supported) | **30 days**: 21 a year 2015/16–2019/20, 28 in Covid, then 30 / 29 / 30 for 2022/23–2024/25 | median, per re-let | [H] same; and the April 2023 to March 2024 edition | 2015/16–2024/25 |
| Social, England, general needs by region | 23 (South West) to **50 (London)**; London was 56 in 2023/24 | median | [H] same, Table 5 | 2024/25 |
| Social, Scotland, all | **61 days** (LAs 78, RSLs 40); 57 in 2023/24, 56 in 2022/23, **32 in 2019/20** | mean ("average days to re-let") | [H] Scottish Housing Regulator, *National Report on the Scottish Social Housing Charter* 2024-25 and 2023-24 headline findings | 2019/20–2024/25 |
| Private rent, England, agent re-lets | **20–21 days** typical; monthly range **9** (Jul 2023, record low) to **24** (Jan 2021, Jan 2025); 19 in Feb 2020 | monthly average "between tenancies" | [M] Goodlord Rental Index, blog.goodlord.co (Feb 2020, Jan 2021, Jan 2024, Dec 2024, Jan 2025, Feb 2025, Jun 2025 and Sep 2026 editions) | 2020–2026 |
| Private rent, official | **GAP** | — | EPLS 2018, 2021 and 2024 were read, and none measures void length. In 2024, 39% of landlords who cut rent did it "to avoid a lengthy void period" | — |
| Owner-occupied | **GAP** | — | Nothing found that gives the time from seller out to buyer in, or the share of homes vacant at sale | — |

**Notes on the evidence.**
- **The social figures are official and cover our window.** The England figure is a **median**.
  The toggle wants an expected value, and the mean of a right-skewed duration is higher. England
  does not publish the mean (GAP). Scotland's figure is a mean, and it is about double England's
  median in the same year. Some of that gap is Scotland itself: Scottish RSLs (40) sit near
  England's general-needs median. Some is median against mean. **I cannot yet say how much is
  which.**
- **Social voids grew across the window.** They roughly doubled in Scotland (32 to 61 days) and
  rose by about half in England (21 to 30 days). One constant for 2016–2025 is a simplification. If
  the toggle ever matters, the world could key the void to the year.
- **The private figure is an industry index, not an official statistic.** It covers re-lets
  managed by agents on one platform, and Goodlord does not publish its method. It leaves out homes
  that were sold or withdrawn instead of re-let: 19% of landlords said they would not re-let next
  time (EPLS 2024, Annex Table 6.1). Before 2020, only February 2020 was found. Goodlord itself
  sells "utility switching and void management" to letting agents. That suggests agents handle
  void utilities in practice, but it does not measure how often.
- **The owner-occupier void.** This is a practitioner reading, not a source. In a chain sale the
  buyer takes the keys and the ownership on completion day, so the void is about zero. Probate sales
  and homes empty at sale can stand empty for months, and nobody publishes their share. **This is
  the question for the director.**
- **Context only, not a bound.** On 10 Sep 2025, the Council Taxbase recorded **542,000** English
  dwellings as empty and not exempt, up 8.0% on a year. Of these, 153,000 paid the Empty Homes
  Premium (empty for more than a year, from April 2024). Another **212,000** were exempt and
  unoccupied [H] MHCLG, *Council Taxbase 2025 in England*. Dividing that stock by the flow of moves
  would give a mean void. But the stock includes homes that are empty for reasons other than a move
  (demolition, repairs, long-term empty), and the flow would have to count deaths. So the ratio
  measures nothing, and it is not used.

**Energy used in a void: GAP.** No published kWh/day for an empty home was found. None of the
sources in §9 quantifies it (the Ofgem CfI and its summary, Citizens Advice, the Energy
Ombudsman), and none of the housing statistics above touches energy. What an empty home draws
depends on what is left on: a fridge, heating set to frost protection, standby loads. It also
depends on **void works**, meaning contractors' power and drying, which social voids especially
carry. None of these is published as a void figure. So a void costs its debtor **standing charges
plus an unknown small use**. The world should carry that use as a named gap, not a typed number.

**Who takes supply in practice: not published.** Nobody publishes whether landlords put voids on
their own contract or leave the meter on a deemed contract to "the occupier". In Ofgem's June 2026
summary, suppliers ask for "better advance notification from landlords or agents" (§9.3). That
suggests the deemed contract is common, but it does not count it. This is a practitioner question.

**Toggles set** (`assumption_toggles.yaml`, 2026-10-08):

| Toggle | Default | Low | High | Basis |
|---|---|---|---|---|
| **new** `q1_void_months_social` | **1.15** months (35 d) | 0.7 (21 d) | 2.0 (61 d) | Default: England GN median 2024/25. Low: England pre-Covid median. High: Scotland mean 2024/25 |
| **new** `q1_void_months_private_rent` | **0.7** (21 d) | 0.3 (9 d) | 0.8 (24 d) | Default: Goodlord typical. Low: record low, Jul 2023. High: the highest months, Jan 2021 and Jan 2025 |
| **new** `q1_void_months_owner` | null | null | null | **GAP** (above) |
| `q1_void_months_per_move_out` | null, kept | — | — | The tenure rows supersede it. A blend would need the owner figure, which is a GAP, and a split by vacated tenure, so it is not computed |

Months are days / 30.44. No code reads these toggles yet (`sim/customer_state_layer.VOID_GAP_UNKNOWN_REASON`).

---

## 12. A withheld estimate and the catch-up that follows it

*Added 2026-10-15 (K8) before the change to `company/billing/monthly_bill_assembly.py`, for the
BLOCKING finding `WORKER_FINDING_NINE_CUSTOMER_YEARS_BILL_LESS_THAN_THEIR_GROSS_MARGIN_AT_ORIGIN_2026-10-14.md`.
Licence text read this session from the consolidated electricity SLCs (to 1 Aug 2025), extracted with
`pdftotext` [H].*

**What the licence requires.**

- **A read goes on the next bill.** "If a Customer provides a meter reading … or if the Electricity
  Meter is read by the licensee, the licensee must take all reasonable steps to reflect the meter
  reading in the next Bill or statement of account sent to the Customer." [H] SLC 21B.1.
- **A bill at least twice a year.** "The licensee must make available a Bill or statement of account
  to each of its Customers at least twice yearly and at least quarterly to any Customer who requests
  it or who has Online Account Management." Smart and prepayment are excluded. [H] SLC 21B.5.
- **A read at least once a year.** All reasonable steps to obtain one. [H] SLC 21B.4.
- **What is billed is limited by when it is demanded, not by when it was used or estimated.** A bill
  is a charge recovery action, and it may only recover units "which could reasonably be considered
  to have been consumed within the 12 months preceding the date the charge recovery action was
  taken". [H] SLC 21BA.1. A bill the supplier generated and **did not send** is not a charge recovery
  action, because nothing was sought. §1 above has the rest of the definition.
- **Fairness.** Communications must be "complete, accurate and not misleading". [H] SLC 0 (Standards
  of Conduct).

**What follows for a held estimate.** None of these says "hold" in so many words. A supplier's
pre-bill
validation that withholds a bill is its own control. What the licence then fixes is the arithmetic of
the next bill:

1. **The customer has been charged nothing for a held period.** The held bill was never a demand, so
   the period is *unbilled*, not *estimated*. This is case **B3** in §1, a billing-system failure,
   rather than B1.
2. **At the next actual read, the reconciliation runs against what was BILLED.** Billed is zero for
   a held period. The catch-up is therefore true charges minus the estimates that were *sent*. A
   catch-up formed against an estimate that was never sent credits the customer for a charge they
   never received. That cannot be a correct bill under SLC 0. The ledger shows it: PROS-2017-0336 was
   credited £271.29 for 2018-03..04, a period with no invoice at all.
3. **The 12-month limit still applies to the unbilled part.** The catch-up is the first demand for
   that energy, so units older than 12 months before it are barred (21BA.1). None of 21BA.2's
   exceptions covers a supplier's own hold. The cap and its comparator already exist
   (`_resolve_catchup`, §5).
4. **Refunds are never capped** (§1), so an over-estimate that *was* sent is still credited in full.

**Published practice.** Ofgem's 2026 review of backbilling found suppliers wrote off more than £172m
for almost one million households under the rule, and warned that weak record keeping led to its
protections being applied inconsistently. [M] Energy Live News, 28 Jul 2026 (headline and search
summary; the article body was not readable). That bears on "make the hold visible in the record".
It says nothing about how a held bill is reconciled.

**GAP.**

- **How long a real supplier's exception queue holds a bill before it is worked or reissued.** No
  published figure was found. The model does not reissue a held bill (`pre_bill_validation`'s
  docstring names that as follow-up). The catch-up at the next actual read is therefore the first
  demand, which is the conservative reading of 21BA: it bars more.
- **Whether a supplier recomputes a held estimate's charge at release, or bills the whole held run at
  the read.** Not published. Both give the same total under SLC 21B.1 when the read arrives first.

**The design choice.** The assembly asks the same question `validate_bills` will ask, for each
estimate, when the estimate is made. A held estimate joins the pending run with **billed = £0 and
billed kWh = 0**, so the catch-up reconciles against what was sent. Validation is unchanged and still
holds the same bills. The choice is kept in one function, `pre_bill_validation.validate_bill`, so
the hold cannot be decided in two places.

---

## 13. Long unread runs on the published run: is anything billed past the bar?

*Added 2026-10-16 for the direction item on C7, the electricity account unread for 50 months. The
licence text is now in the commons (`regulatory/slc_21b_21ba_reads_and_back_billing.md`). Census over
run `2248e3baf`'s committed bills, with the direct-debit balance book rebuilt from those bills. The
rebuild reproduces the published bar exactly: £33,769.60 over 153 accounts. The full table is in
`docs/staging/WORKER_FINDING_C7_AND_286_OTHER_RUNS_OVER_TWELVE_MONTHS_NONE_BILLED_PAST_THE_BAR_AND_NOTHING_ASKS_FOR_A_READ_2026-10-16.md`.*

**What the census found.**

- There are 287 runs of more than 12 consecutive estimated bills, on 245 accounts: 262 last 13-23
  months, 21 last 24-35, and 4 last 36 or more. So C7 is the far end of a class, not a one-off.
- **No catch-up is billed past the bar.**
  - All 21 pay-on-bill undercharge catch-ups read after 1 May 2018 had the old part written off.
    The 27 runs read before the rule began were not barred, as designed.
  - The 91 direct-debit undercharge catch-ups went onto statements, which are not demands.
  - Of those 91, the 40 accounts that closed were barred at their final bill. The other 51 are open
    at the run's end, so they have met no demand. Their figure is exposure, not loss.
- **C7** pays by direct debit. Its £5,984.42 catch-up for 50 months was put on a statement on
  2020-03-31. At its final bill the balance book barred £4,581.30 (77%) as the supplier's cost.
- **Nothing asks for a read.** No company code reads `consecutive_estimated_count` or acts on a run
  of estimates. Whether a read arrives is entirely the world's draw (`simulation/meter_reads.py`). For
  long unread runs, then, the company meets 21BA and has no mechanism for 21B.4. That is consistent
  with `read_access_and_theft_duties.md`, "What this says about the order of work", item 3: the world has no read-access response yet, so a
  supplier action would have nothing to act on.

**GAP (practitioner).** When in a run of estimates a supplier first asks for a read, and what it
does next: a letter, a call, a visit or a smart offer. No published source gives the timing.
21B.4 only says once a year.

---

## 14. An estimate is priced at the customer's own tariff, including over a void the supplier cannot see

*Added 2026-10-16 (K8) before the change to `company/billing/monthly_bill_assembly.py`, for the two
OCC rows left on the BLOCKING finding
`WORKER_FINDING_NINE_CUSTOMER_YEARS_BILL_LESS_THAN_THEIR_GROSS_MARGIN_AT_ORIGIN_2026-10-14.md`.*

**What the rules require.** An estimated bill is a bill under SLC 21B, and it charges the customer's
tariff. The tariff is what the contract or the deemed contract sets (SLC 7 governs deemed
terms). From 2019 a default tariff's unit rate may not exceed the cap (SLC 28AD). Nothing in the
licence prices an estimate differently from an actual. Only the quantity is estimated. SLC 0 asks
that the bill be accurate and not misleading. A bill that shows an estimated quantity and charges
0p for it fails that test, because the charge and the quantity disagree.

**What the build did.** The estimate's price came from scaling the period's TRUE settled rows by
estimate ÷ true kWh. When true kWh was 0, the code fell back to the true bill. That happens in every
B7 void stub (`as_void_row` zeroes the energy). So the company printed its own registry-EAC estimate
and charged 0p for it. On the 2248e3baf ledger that is 60 OCC invoices and 11,447 kWh. Whether a
customer was charged for the estimate depended on whether the home was empty, which is a fact only
the world holds.

**The design choice.** The rate is the one on the settled rows, `unit_rate_gbp_per_mwh`. That is the
tariff the company sold or deemed, so it is a rate the company names itself. `as_void_row` zeroes
volumes and their costs but not the rate. The estimate is spread evenly across the period's rows and
priced at each row's rate. The standing charge is unchanged. This is closer to the contract than the
cap or a default tariff: an OCC account is on its deemed rate, which is already the capped rate from
2019. Before 2019 it is the company's own deemed price, with no cap to read.

**GAP, carried in the code.** On a **pass-through** term the row's rate is not the all-in rate.
Electricity pass-through adds actual policy and network costs to revenue, so the row rate leaves
them out. Gas pass-through bills spot plus a fee, not the row rate. A void row zeroes those costs, and
the company keeps no tariff-type field it can read at billing. So an estimate on a pass-through void
is priced below the all-in rate. The catch-up corrects the total either way, because a void's true
kWh is 0. A row with no rate at all (`None`) keeps the old fallback, and the code says why.

**What it moves.** A void stub's estimate is now charged and then credited back in full at the next
actual read. Run totals outside held runs therefore move only by the timing of that credit. The
stub's own year goes up, so both OCC inversions should clear without touching the test's netting.

---

## Sources

- Ofgem, *Open letter – notifying of our intention to launch a project to protect consumers from
  back billing*, 3 Apr 2017, with annex of supplier smart back-billing limits:
  <https://www.ofgem.gov.uk/system/files/docs/2017/04/open_letter_backbilling_new_project.pdf> [H]
- Ofgem, *Protecting consumers who receive backbills – Statutory Consultation*, 16 Nov 2017
  (incl. draft SLC 21BA and annotated policy intent):
  <https://www.ofgem.gov.uk/system/files/docs/2017/11/protecting_consumers_who_receive_backbills_-_statutory_consultation.pdf> [H]
- Ofgem, *Modification of the electricity and gas supply licences to introduce rules on backbilling*
  (decision), 5 Mar 2018:
  <https://www.ofgem.gov.uk/sites/default/files/docs/2018/03/backbilling_final_decision_policy_document_-_march_5_-_website.pdf> [H]
- Ofgem, *Expectations for energy suppliers and insolvency practitioners … when undertaking charge
  recovery action* (SLC 21BA open letter), 7 May 2020:
  <https://www.ofgem.gov.uk/sites/default/files/docs/2020/05/open_letter_slc_21ba.pdf> [H]
- Ofgem, *Supply licence guide: Metering, billing and payments*, Feb 2019:
  <https://www.ofgem.gov.uk/sites/default/files/docs/2019/02/licence_guide_metering_billing_and_payments_1.pdf> [H]
- Ofgem, *What to do if you get a back bill*:
  <https://www.ofgem.gov.uk/information-consumers/energy-advice-households/what-do-if-you-get-back-bill> [H]
- Energy UK, *Energy UK Explains – Back billing*, Feb 2025:
  <https://www.energy-uk.org.uk/wp-content/uploads/2025/02/Energy-UK-explains-back-billing-February-2025.pdf> [H]
- Energy Ombudsman, *Our backbilling stance* (supplier portal):
  <https://portal.energyombudsman.org/resources/our-backbilling-stance> [H]
- Energy Ombudsman, *Annual data 2025* (20 Mar 2026) and *H1 data 2026*:
  <https://www.energyombudsman.org/news/energy-ombudsman-annual-data-2025> [H]
- Ombudsman Services, *Energy Sector Reports* 2017, 2018, 2019; Trust Alliance Group *Annual
  Reports* 2024, 2025, via <https://www.energyombudsman.org/reports-and-data/annual-reports> [H]
- **Added 2026-10-08 (§9), all fetched that day and read as text [H]:**
  - Electricity Act 1989 Sch 6 para 3 (deemed contracts):
    <https://www.legislation.gov.uk/ukpga/1989/29/schedule/6>
  - Gas Act 1986 Sch 2B para 8 (deemed contracts):
    <https://www.legislation.gov.uk/ukpga/1986/44/schedule/2B>
  - Ofgem, *Electricity Supply Standard Licence Conditions*, consolidated to 1 August 2025: SLC 6
    (classification of premises, p.82), SLC 7 (deemed contracts, pp.85-87), SLC 21BA.6-21BA.9
    (pp.169-170), SLC 24.1-24.2 (p.216):
    <https://www.ofgem.gov.uk/sites/default/files/2023-03/Electricity%20Supply%20Standard%20Consolidated%20Licence%20Conditions%20-%20Current.pdf>
  - Ofgem, *Tackling Energy Debt in the Supplier Home-Moves Process*, call for input, 9 Dec 2025:
    <https://www.ofgem.gov.uk/sites/default/files/2025-12/Tackling-energy-debt-in-home-moves-process-call-for-input.pdf>
  - Ofgem, *Tackling energy debt when moving home – Call for Input: Summary of Responses*, June 2026:
    <https://www.ofgem.gov.uk/sites/default/files/2026-06/Home-Moves-CFI-Summary-of-Responses.pdf>
  - Energy Ombudsman, *Deemed contracts and rates* (supplier portal, undated):
    <https://portal.energyombudsman.org/resources/deemed-contracts-and-rates>
  - Citizens Advice, *Check if you're responsible for paying an energy bill* (undated):
    <https://www.citizensadvice.org.uk/consumer/energy/energy-supply/problems-with-your-energy-bill/check-if-youre-responsible-for-paying-an-energy-bill/>
- Citizens Advice press release, 29 Feb 2016 (2.1m households, £206) [M], via
  `practitioner_questions_as_assumption_toggles.md`.
- Repo documents relied on: `unbilled_energy_and_revenue_assurance.md` (settlement, UIG, Centrica),
  `practitioner_questions_as_assumption_toggles.md` (Q2 derivations), `debt_and_collections.md`,
  `elexon_settlement_run_timetable_verified.md`.

**§11 (voids by tenure), read 2026-10-08:**
- MHCLG, *Social housing lettings in England, tenancies: April 2024 to March 2025*, published 13
  Nov 2025, §4.2–4.4 and Table 5:
  <https://www.gov.uk/government/statistics/social-housing-lettings-in-england-april-2024-to-march-2025/social-housing-lettings-in-england-tenancies-april-2024-to-march-2025> [H]
- MHCLG, *Social housing lettings in England, tenancies: April 2023 to March 2024*:
  <https://www.gov.uk/government/statistics/social-housing-lettings-in-england-april-2023-to-march-2024/social-housing-lettings-in-england-tenancies-april-2023-to-march-2024> [H]
- Scottish Housing Regulator, *National Report on the Scottish Social Housing Charter 2024-2025*:
  <https://www.housingregulator.gov.scot/landlord-performance/national-reports/national-reports-on-the-scottish-social-housing-charter/national-report-on-the-scottish-social-housing-charter-2024-2025/> [H]
- Scottish Housing Regulator, *National Report on the Scottish Social Housing Charter: headline
  findings 2023-2024*:
  <https://www.housingregulator.gov.scot/landlord-performance/national-reports/national-reports-on-the-scottish-social-housing-charter/national-report-on-the-scottish-social-housing-charter-headline-findings-2023-2024/> [H]
- Goodlord Rental Index, monthly editions: <https://blog.goodlord.co/rental-index-september-2026>,
  and the `rental-index-june-2025`, `-february-2025`, `-january-2025`, `-december-2024`,
  `-january-2024` and `-december-2023` pages at the same host;
  <https://blog.goodlord.co/void-periods-inch-downwards-but-rents-reflect-season> (Feb 2020);
  <https://blog.goodlord.co/voids-up-but-rents-hold-steady-during-january-goodlord-rental-index> (Jan 2021) [M]
- MHCLG, *English Private Landlord Survey 2024: main report*. The 2021 and 2018 reports were also
  read. None measures void length:
  <https://www.gov.uk/government/statistics/english-private-landlord-survey-2024-main-report> [H]
- MHCLG, *Council Taxbase 2025 in England*:
  <https://www.gov.uk/government/statistics/council-taxbase-2025-in-england/local-authority-council-taxbase-in-england-2025> [H]

## 13. What an actual bill after an estimated run prints (2026-10-28)

**Rule / practice [H, practitioner-shaped].** GB suppliers' bills after estimates show the previous
(estimated) reading as the opening, the new actual reading as the closing, and the usage between them;
the estimated charges already billed appear as a credit and the whole usage is re-priced. Either way
the customer sees the *meter's* actual read, never a read the meter did not show. Which form a given
supplier uses (reverse-and-rebill versus one catch-up line) is not published: **GAP (practitioner).**

**Design.** The company bills the month's kWh plus one catch-up line (true minus estimated, 21BA-capped),
so the bill carries `register_closing_kwh` = the company's own register (`register_reads`, advanced
only by actual reads) and `register_opening_kwh` = that less the month charged. closing - opening
therefore equals the usage billed (INV_PERIOD_MATCHES_READS); the run's difference is the catch-up
line's. The ledger prints these on actual bills and advances later estimates from them. It no longer
prints the previous printed register plus the month (OCC-01e79fcf2d4fg Nov 2021: 1,618.9 printed,
6,514.85 on the meter). ~~**Limit:** the opening is the register less the month, a read the supplier
never saw; single-register and ToU index handling is unchanged.~~

**Corrected 2026-10-28 (E3).** The Limit above printed a read nobody took on 6,436 actual bills of the
37abacdf42 book. The opening is now the previous bill's closing, the estimated reading the customer
was last shown, as the practice above says. The bill prints `catchup_kwh` beside the usage, the
meter's use over the estimated run less the estimates printed for it, so closing − opening = usage +
catch-up as printed. Usage is still the month the bill charges at its rate, and the money is still
one catch-up line. Every reader of the reads takes the catch-up off: the pre-issue reads check, the
curtained validator, and the invariant runner's per-period use. An over-estimated run's actual read
sits below the last estimate (a negative catch-up). That is the estimate's error, not the meter
running back. `INV_OPENING_IS_THE_PREVIOUS_CLOSING` grades the chain: 6,405 breaches on the old ledger,
13 on the rebuilt one. **Limits:** (1) the 13 are accounts coming back from a time-of-use tariff. A
ToU bill exports its band indices but not the total register, so the total's last exported closing
is stale (E4's class). (2) A bill across a price change prints its rate lines from the register less
the month, so the first line still opens on that read. (3) Band registers carry no catch-up.
**GAP (practitioner):** whether a supplier prints a negative advance or reverses and rebills an
over-estimated run.

## 15. The VAT on a catch-up (2026-10-29)

**What the rules require.** Fuel and power for domestic use is charged at the reduced rate, and a
business supply is too when it is at or under its fuel's de minimis. Otherwise it is charged at the
standard rate. **[H]** `docs/domain_artefact_library/regulatory/uk_vat_rates.json` and
`vat_fuel_and_power_de_minimis.json`, from GOV.UK and VAT Notice 701/19. A catch-up charges or
credits more for energy supplied in the estimated months. It is a change in the price of those
supplies, so it bears VAT at the rate that applied to them. A credit reduces the VAT already
charged. **[M]** This is the general rule for continuous supplies and for price adjustments (VAT
Notice 700, the sections on continuous supplies and on changes in consideration). It was not read in
the primary this session. **GAP:** read Notice 700's continuous-supply and credit-note sections, and
check whether a utility catch-up has its own tax point.

**What our code did (discovery).** `_resolve_catchup` took the correction as the difference of two
VAT-inclusive totals, so it already carried its VAT. It was added to the bill's total as one line.
The VAT line (`vat_gbp`) never got that VAT. So 3,705 bills on the 9553d403b7 book printed too little
VAT, and their before-VAT amount (total minus VAT) counted the correction's VAT as the supplier's own
charge. That VAT was about £5,568 domestic and £132 SME. The 2026-09-02 reading in
`company/billing/statement_export.py` ("it is not one") stopped a double-count of VAT. Its
conclusion was wrong, and it has been corrected beside the claim.

**The design choice.**
- The catch-up line is the correction **before VAT**: `catchup_adjustment_gbp`.
- Its VAT is `catchup_vat_gbp`. It is the sum over the run of each month's VAT difference (true
  minus billed), so each month keeps its own rate. Where a back-billing bar wrote part of the
  correction off, the VAT is scaled by the same share.
- `catchup_vat_gbp` is added to `vat_gbp`. The bill's total does not change.
- A reader that needs what the correction moved the total by adds the two fields together. These
  are the direct-debit balance book, the payment-review spend, the ledger's restatement memo, the
  unit-rate netting and the Explore cast.
- The pre-bill VAT check grades **the month's own VAT on the month's own lines**: the VAT line
  less `catchup_vat_gbp`, over commodity, non-commodity and standing charge. *Corrected
  2026-10-30, beside the claim:* this line first said the check measures the rate over a base that
  includes the catch-up line. That is wrong, because the catch-up's VAT is not one rate. Each month keeps its own rate,
  and an SME run whose estimates crossed the de minimis line returns 20% VAT on supplies that were
  really 5%. Pennies of rounding on a small run also move it. Graded that way, the gate held 38
  legitimate catch-up bills on a two-year test run (3 before). A held final credit bill is a
  credit never given or refunded (SYN-2016-145g's £3.44 and SYN-2016-557g's £6.01). The catch-up's
  own VAT is held by its construction and by `test_a_catch_ups_vat_is_on_the_vat_line.py`.

**Not changed.** The raw delta and the back-billing write-off stay VAT-inclusive. They are amounts
restated or barred, not lines on the bill. **GAP (practitioner):** whether suppliers print a
catch-up as one line before VAT or as a reverse-and-rebill of each month (§13 above).

*Corrected 2026-11-03, beside the claim:* two book-wide checks still graded the catch-up at the
rate of the bill that carries it, and called C5/110 and C5/113 (SME, 2016) VAT errors. Both are
right by the rule above. C5/113 reverses August's 20% (estimated at 40.8 kWh/day, over the 33
kWh/day de minimis) and charges 5% on the 28.5 kWh/day that was read: -25.88 VAT on -45.02. A
reader holding only the bills can grade the run, not each month: the corrected months' billed lines
plus the catch-up are the true supply, and their VAT lies between the reduced and standard rates
(exact at the reduced rate for a domestic run). That check is
`tools/independent_bill_validator.catchup_vat_breach`.

*Added 2026-11-25.* The hourly comparison (`tools/bill_validation_comparison.compare_bill`) was the
one reader still charging the catch-up at the carrying month's rate. It filed C5/110 (+£28.05) and
C5/113 (−£23.63) as biller defects for 21 days. It now grades the month's VAT on the month's own
lines, and grades the catch-up's VAT with `catchup_vat_breach`.

*Added 2026-11-13.* The same bill was reported again from the page
(`SEAT_FINDING_AN_SME_CATCH_UP_BILLS_VAT_FITS_NO_RATE_2026-11-13`, now closed): Explore printed
one VAT figure, -£20.02, and no rate fits it. The ledger was right, as above. The page now prints
the VAT line's two parts when a bill carries `catchup_vat_gbp`: "£5.86 on this month + -£25.88 on
the catch-up = -£20.02". Each part can then be checked against its own base. The control is
`site/explore/test_a_catch_up_bills_vat_is_the_vat_of_the_lines_above_it.py`. The page files
published on 11 Nov came out before the exporter carried `catchup_vat_gbp` (7d43952ff7), so the
split appears from the next publish. ~~**GAP:** whether a business VAT invoice must show its VAT
analysed by rate.~~ Closed the same day, below.

**What a business VAT invoice must show (2026-11-13, read in the primary).** **[H]** VAT Notice 700
(gov.uk/guidance/vat-guide-notice-700, updated 25 June 2026):
- §16.3.1: a VAT invoice shows, "for each description, the quantity of the goods or the extent of
  the services," "the rate of VAT, and the amount payable excluding VAT". It shows one total, "the
  total amount of VAT chargeable — this must be expressed in sterling". **A full invoice needs a rate
  on every line. It does not need a VAT total per rate.** Totals per rate are required only on
  simplified invoices (£250 or less, §16.6.1) and retailers' invoices (§16.6.2). Zero-rated and
  exempt items need a separate total (§16.5).
- §18.2.3 and §18.2.4: a credit note or debit note shows "the rate and amount of VAT credited" (or
  debited), "the total amount credited, excluding VAT", and "the number and date of the original
  VAT invoice or invoices relating to the supply".
- §18.2.5: "The rate of VAT to be used for a credit or debit note is the one which was in force" "at
  the time of the tax point of the original supply." This replaces the [M] reading above with [H]:
  a catch-up keeps each month's own rate.
- §14.3 and §15.6: gas and electricity are continuous supplies, with "a tax point each time you,
  issue a VAT invoice or receive a payment, whichever happens first". Notice 701/19 §1.2 says power
  is a supply of goods. **No tax point specific to a utility catch-up was found**, so the credit or
  debit note rules govern it.
- Notice 701/19 §4.2 and §5.2: the de minimis "applies whether the bill is based on a meter reading
  … or on an estimate". So an estimate over the line really was billed at 20%. The correction
  reverses that 20% and charges the true rate. It does not adjust a 5% supply.

**So:** a catch-up whose months all sit at one rate meets the rule as one line, provided the line
shows that rate. A catch-up that crosses the de minimis is a credit at one rate and a debit at the
other. It needs **a line per rate**, each with its own net, rate and VAT. The c158fe03c split, this
month's VAT plus the catch-up's, is a split by period. It lets a reader check the footing, but it
does not meet §16.3.1 for C5-INV113. A domestic bill does not have to be a full VAT invoice, because
the duty is to VAT-registered customers (§16.2, not re-read this session, **[M]**). So the rule
binds SME bills only.

**Measured on the committed ledger (e816040ce8 twin):** 6,589 domestic and 4 SME catch-up bills. One
SME bill, C5-INV113, has catch-up VAT at no single rate. The build (`catchup_lines_by_rate`, one
printed row per rate, plus the original invoice references) was filed as a staging finding and is
built below; the finding is retired.
**GAP (practitioner):** whether a supplier prints a re-rated month as reverse-and-rebill or as a
net line per rate. Both meet §16.3.1. The design takes the net line per rate as the smaller change.

**Built (2026-11-13).** `monthly_bill_assembly._catchup_lines_by_rate` sums each corrected month's
billed side at its billed rate and true side at its true rate, scales by the share the bar left
chargeable, and puts a rounding penny on the largest line, so the lines sum to
`catchup_adjustment_gbp` and `catchup_vat_gbp` exactly. C5-INV113 reads two lines: net -£157.51 at
20% (VAT -£31.50) and net +£112.49 at 5% (VAT +£5.62). The ledger also names the invoices the
catch-up corrects (`catchup_corrects_invoice_numbers`, §18.2.3). Explore prints one row per rate when
there are two or more. A one-rate catch-up keeps its one row, with its rate and the invoices named.
The published page shows this from the first book built after the change.

*Outside the simulated window, noted only:* Notice 701/19 (updated 28 Oct 2026) states a temporary
0% rate for qualifying electricity in Great Britain from 1 October 2026 to 30 June 2027. It does not
apply to gas. It is after 2025, so nothing in the world or the company reads it.

## 16. How an account pays on the day of the catch-up (2026-11-03)

**Why it matters.** The comparator in section 5 follows the payment method: for a direct-debit
account the debit is the demand and the bar is taken at a charge recovery action (Scenario B); for an
account that pays each bill on receipt, the bill is the demand and 21BA.1 bars energy more than 12
months before it. So the question is not "how did the account first pay us" but **how it pays the
catch-up bill itself**. A direct debit can end mid-tenure: the household cancels it at its bank
(ADDACS 1), or the supplier stops it after failed collections. From the next bill the account pays on
receipt, and every estimated bill since is a demand.

**What the supplier knows (its own records) [H, practice].** A supplier holds its mandate register:
the AUDDIS lodgement and its confirmation, every ADDACS advice (1 = instruction cancelled by the payer),
every ARUDD return, and its own decision to stop collecting. It also holds every payment received and
the channel it arrived by. So for any bill date it can say whether a live mandate was being collected
against that bill. This is the Bacs scheme's own record, kept by every DD originator (the AUDDIS/ADDACS/ARUDD
services; `docs/market_research/payments_and_direct_debit_2026-10-25.md`, section 4 for a cancel). Nothing
outside the supplier is needed.

**What our code did (discovery).** The billing organ asked one undated question per account
(`payment_channel_feed`, answered world-side by `simulated_payment_channel`): the method the account
was set up on. The ledger, by contrast, takes each payment's method from the dated spells off DD
(`dd_collection_book.supplier_dd_spells`, read by `arrears_engine.paying_method`). On the 0a6391d186
book the two disagreed on 11 catch-ups that recover a window starting more than 12 months before the
bill. Each was billed under the deferred direct-debit basis (`BASIS_DD_AT_RECOVERY_ACTION`), with
nothing written off, though the supplier's own record had the DD stopped months or years before
(PROS-2018-0016: stopped after the Feb 2018 bill; catch-up of 31 May 2024 over 27 estimated months,
£25.40 charged, paid by standard credit on 27 Jun 2024). Book-wide, 379 catch-ups on 63 accounts took a
direct-debit basis on a bill the ledger records as paid on receipt.

**The design choice.**
- Billing takes a second, dated feed, `payment_channel_at_feed(customer_data, period_end)`, and the
  catch-up's basis asks it at the catch-up's own bill. The world answers it from the same spells the
  ledger reads, so a bill and the payment against it cannot disagree about how it was paid.
- The spells are decided on the bills, so the published run bills once, reads the spells, and
  re-bills only the accounts whose catch-up fell on a bill paid on receipt
  (`run_phase4c_on_phase2b.rebill_catchups_off_direct_debit`). A spell opens on bills presented by DD,
  which the second pass does not move.
- A catch-up whose window was partly on DD and whose bill is paid on receipt is graded as a demand
  for the whole window. That over-bars where the old DD collections had already covered part of the
  use. It is the safe direction (F11), and it is named here, not hidden.

**GAP.**
- Whether the Ombudsman treats a window that was part-DD, part-on-receipt as Scenario B for the DD
  months. No published case was found. The build bars the whole window.
- ~~The direct-debit balance book still decides DD membership by the undated method.~~ Fixed
  2026-11-04: `simulation/dd_balance_book.py` admits a bill only when the ledger's dated key
  (`arrears_engine.paying_method` over `supplier_dd_spells`) says it was paid by DD. A stopped account
  leaves the book at its last DD bill; a re-signed mandate comes back with one month's collection, not
  one per month of the spell. On 0a6391d186, £2,475.43 of the £20,448.73 barred at reviews (35 of 395
  review bars) and £83.14 of the £2,974.26 at final bills (2 of 56) sat in spells off DD; 68 of 934
  accounts in the book have a spell, none re-signed. Rebuilt with the spells: reviews £17,982.63, final
  bills £3,161.05, accounts barred 272 -> 253.
- **GAP: when the balance at a stop is sought.** A level DD's balance at the stop is asked for by the
  next bill, paid on receipt, which is a charge recovery action. The book does not take that action.
  An account that later closes is barred as at its last DD bill, booked under final bills (three
  accounts move on 0a6391d186, +£186.79 net); an account still open is counted in
  `barred_if_sought_at_run_end_gbp`, an exposure. Practice for the stop's own statement is not
  established here.
- The published customer page does not carry `catchup_back_billing_basis`, so a reader cannot see which
  comparator a catch-up took.

## 17. Which day the 12 months count back from (2026-11-07)

**What the rule says.** 21BA.1 counts back 12 months from "the date the charge recovery action was
taken" (section 1). For an account that pays each bill on receipt, the action is the bill, so the day is
the day the bill is issued. That is a few days after the period it charges ends, once the billing run
has made it. [H] 21BA.1; section 1, point 1.

**What our code did (discovery).** Billing tested the catch-up's window against the bill's period end
(`monthly_bill_assembly`, `_resolve_catchup(..., bill["period_end"])`). The ledger issues the bill
`bill_generation_delay_days` later (`simulation/arrears_engine.bill_due_date` less the payment terms;
mean 3 days, tail to about two weeks). So a window opening 365 days before the period end, and up to
14 days more than 365 before the issue, was not capped. On the b3ce2a4e73 book there were 5 such
pay-on-receipt catch-ups, and on fd91027799 there were 5 (£45.26 charged; 366-379 days from issue).
One b3ce2a4e73 bill (SYN-2016-207, April 2018) had a period end before the rule's 1 May 2018 start and
an issue date after it, so the rule was skipped entirely.

**The design choice.** Billing takes the date the supplier will issue each bill
(`bill_issue_date_feed(customer_id, period_end)`). The world answers it with the ledger's own date
(`run_phase4c_on_phase2b.simulated_bill_issue_date`), so the cap and the printed bill use the same day.
The supplier knows its own issue date. It is passed in only because the run's delay draw lives
world-side. The bill carries the day as `catchup_billing_date`, and the pre-bill gate
(`domain_invariants.check_back_billing_cap_respected`) re-derives the write-off there. Re-derived at the
period end, a capped write-off differs in size by the delay, so the gate held the bill. The barred share is apportioned by days, as before, so a window a week over the line bars
about a week's charges.

**GAP.** The payment method is still asked at the period end, not the issue date. The ledger keys how
a bill was paid on its period end too (`arrears_engine.paying_method`), so both sides agree. A mandate
that ends between the two dates is not modelled.

## 18. VAT when a period has no volume or a forward date (2026-11-20)

K8 page for `vat-one-reading-without-volume-and-forward-dates`. The 20 Nov billing property tests
found that the biller, the checker and the invoice fallback each read one period differently
(`docs/staging/SEAT_FINDING_BILLING_PROPERTY_TESTS_FIND_A_POUND_A_MONTH_DD_OVERCHARGE_AND_THREE_VAT_READINGS_THAT_DISAGREE_2026-11-20.md`).

**What the rules require.** These are read from the primary sources. Notice 701/19 was fetched on
20 Nov 2026 (page updated 28 Oct 2026), and Revenue and Customs Brief 10 (2026) was fetched the
same day.
- **The default for business supply is the standard rate.** s1.2 says "supplies of fuel and power
  are subject to the standard rate of VAT unless they are eligible for the reduced rate under
  schedule 7A". **[H]**
- **The de minimis is a quantity test.** s3.2.2 says de minimis supplies "are always treated as
  being made for domestic use, even when the supply is to a business customer", and no certificate
  is needed. ss5.2 and 4.2 set the limit as "an average rate of" 33 kWh/day for electricity and
  145 kWh/day for gas, "whether the bill is based on a meter reading ... or on an estimate". **[H]**
- **Undercharging is the supplier's liability.** s3.1 says that if the reduced rate is applied
  incorrectly and the supplier "cannot satisfy us that you have taken reasonable steps ... you may
  have to pay any VAT that you have undercharged". **[H]**
- **The temporary zero rate covers every supply that qualified for the reduced rate.** Brief 10
  says "Supplies of electricity in Great Britain that would previously have qualified for the
  reduced rate of VAT will be charged at 0% from 1 October 2026 to 31 March 2027". It says
  qualifying supplies "include electricity supplied for domestic use or for a charity's
  non-business use", and that suppliers "should continue to use ... Notice 701/19 to determine
  whether or not supplies qualify". Gas is not affected. **[H]** for the scope as quoted. **[M]**
  that a de minimis business supply is inside it: Brief 10 does not name the de minimis, but
  s3.2.2 treats such a supply as domestic use, so it "would previously have qualified".
- **A period that spans 1 October 2026 may be split by when the energy was used.** Brief 10 says
  "suppliers may determine the VAT liability of supplies based on the date the energy is
  consumed", and HMRC recommends meter readings for the split. **[H]**
- **The end date has moved.** Notice 701/19 as updated on 28 Oct 2026 says "The temporary zero
  rate applies from 1 October 2026 to 30 June 2027", after the Budget 2026 extension. Brief 10
  still says 31 March 2027. **[H]** that HMRC's guidance now says 30 June. The commons
  (`uk_vat_rates.json`) carries 30 June from 20 Nov 2026, and the cap tool reads its window from
  there rather than keeping its own copy. **GAP:** the amending order was not read.

**What the rules leave open.** The notice says nothing about which rate applies when the quantity or
the period length is unknown, and nothing about a standing charge with no consumption (s5.4 and
s10.10 only say a standing charge takes the rate of the supply it belongs to).

**The design's reading, and why.**
1. **A business period with no length is standard-rated.** The relief is shown on "an average
   rate of" supply. With no days, there is no average to show it on, and s1.2 makes standard the
   default. Undercharging is the supplier's liability under s3.1. The old fallback was 5%, on the
   argument that "over-charging a customer is the error that takes their money". That has the cost
   right but ignores who carries the undercharge. It also made the checker
   (`domain_invariants.check_vat`, segment default 20%) refuse what the biller charged. This now
   matches `vat_rate_for_segment("SME")`, which is the recommendation the finding made.
2. **Each period carries its first day, and a leg in the reduced band takes the dated exception in
   force on that day.** `dual_fuel_bill.vat_rate_for_supply(..., on=)` takes the date as a required
   keyword. `None` is still allowed, but the caller has to write it out, and it means the undated
   band. That band is right for every day of 2016-2025. The exception applies to SME legs under the
   de minimis as well as to households (the Brief 10 scope above).
3. **The first day decides the whole period.** This is exact for a calendar billing month,
   because both edges of the window are month edges. **GAP:** a non-calendar period that spans an
   edge would need the Brief 10 split by consumption date. The bill generator bills months, so no
   period on the run spans an edge. This is stated, not modelled.
4. **The invoice fallback reads through the biller's function** on the bill's own kWh, days and
   start, rather than through the segment default.

**What our code did (discovery), before this change.**
`vat_rate_for_supply("SME", fuel, kwh, days<=0)` returned 0.05. The checker said 0.20.
`invoice._vat_rate` charged an SME bill 20% at any volume. The biller took no date, so a forward
domestic electricity month was billed at 5%, not 0%. `generate_bill` always has a positive day
count, so on the 2016-2025 run the no-volume path was reachable only through
`monthly_bill_assembly._vat_rate_of`. The dated path had no effect on 2016-2025.

**Other readers of the window that this change did not touch, and what became of them**
(`vat-zero-rate-extended-to-june-2027`, 20 Nov 2026):
- `tools/ofgem_cap_unit_rate_composition.VAT_MULTIPLIER_WINDOWS` was a fifth copy of the window,
  hard-coded and ending 2027-04-01. It now reads the commons, so there is one end date.
- `tools/independent_bill_validator._vat_on` reads the commons for the cap ceilings, which are a
  domestic instrument, so domestic-only is right there. The validator's own VAT grade,
  `statutory_vat_rate`, took no date at all; it now takes the period's first day, and a supply
  that reaches the reduced band (domestic, or business under the de minimis) takes the dated
  exception, as the biller does.
- The commons' end date is 30 June 2027, citing Notice 701/19.

**Sources.**
- HMRC, VAT Notice 701/19 *Fuel and power*, https://www.gov.uk/guidance/vat-on-fuel-and-power-notice-70119,
  ss1.2, 3.1, 3.2.2, 3.5, 4.2, 5.2, 5.4, and the introductory box on the zero rate. Updated 28 Oct
  2026, fetched 20 Nov 2026.
- HMRC, Revenue and Customs Brief 10 (2026), https://www.gov.uk/government/publications/revenue-and-customs-brief-10-2026-temporary-zero-rate-of-vat-for-domestic-electricity-in-great-britain/temporary-zero-rate-of-vat-for-domestic-electricity-in-great-britain.
  Published 8 Sep 2026, fetched 20 Nov 2026.

## 19. Who holds a smart meter, by tenure (2026-11-25)

*Closes the open (c) row of §10 on smart-meter exposure. Read from the primary table on 2026-11-25:
English Housing Survey 2022-23 energy report (MHCLG, 18 Jul 2024), Chapter 3 annex tables, AT3.7
(electricity) and AT3.9 (gas), full household sample, England,
<https://assets.publishing.service.gov.uk/media/66914cf849b9c0597fdafc19/Energy_Chapter_3_Annex_Tables.ods>.* **[H]**

**What is measured.** Whether the resident *says* the home has a smart meter. That is self-report, and
it says nothing about smart mode. It is not DESNZ's meter count, which is what the world's national
curve (`premise_population.smart_meter_penetration`, DESNZ Table 5a) is.

| Tenure | Households (000) | Electricity smart, yes (000) | Electricity % | Gas % |
|---|---:|---:|---:|---:|
| Owner occupied | 15,805 | 8,869 | 56.1 | 45.5 |
| Private rented | 4,595 | 1,975 | 43.0 | 32.2 |
| Local authority | 1,531 | 862 | 56.3 | 46.5 |
| Housing association | 2,475 | 1,249 | 50.5 | 38.7 |
| **Social rented, combined** | 4,006 | 2,111 | **52.7** (derived from the counts) | 41.7 (derived) |
| All households | 24,406 | 12,955 | 53.1 | 42.4 |

**Established.** In 2022-23, a private renter is about 0.81 times as likely as the average household to
have an electricity smart meter. An owner occupier is about 1.06 times as likely, and a social renter
0.99 times.

**Design choice (`simulation/population_draw._draw_smart_meter`, switch
`SMART_METER_TILTED_BY_TENURE`).** Each tenure's share is the national curve times that tenure's EHS
ratio. The ratios are normalised so that, over the world's own tenure mix
(`household_segments.TENURE_POPULATION_SHARE`), the mean still equals the published national curve.
This moves *who* is read by hand, not *how many*. The table is electricity. The world draws one smart
flag per supply point, so electricity is the ratio used. Gas tilts the same way and more steeply
(private renters are 0.76 times as likely, against 0.81).

**On by default since 2 Dec 2026 (S6 of the switch order).** It was flipped on this section's EHS evidence,
after the S5 book, and never on that book's answer. Tenure is the home's: a gas leg reads its
household's tenure (`household.household_of`), so one home is never drawn as an owner on electricity
and a renter on gas. On the S5 baseline book (`9942fd3f73`, seed 20260724), the draw moves 15 of 830
drawn accounts' meter at acquisition. Electricity private renters go from 29.3% to 25.3% smart. The
grade is in `docs/staging/records/SEAT_PREREG_THE_SMART_METER_TENURE_TILT_ON_THE_BOOK_AFTER_S5_2026-12-02.md`.

**GAP: the ratio across the rollout.** Only 2022-23 is read. Holding the ratio constant from 2016 to
2025 is a stated belief, not a measurement. The tilt could be steeper early in the rollout or could
converge late, and the EHS for other years would settle it (not read here). A ratio, not an additive
gap, is used so no share leaves [0, 1] at the 2016 end (10.6%).

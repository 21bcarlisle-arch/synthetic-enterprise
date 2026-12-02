# A randomised retention holdout and customers in payment difficulty

**Knowledge:** vulnerability-and-the-psr

*Delivery seat, 2026-12-01 (K8, before the build). Asked by
`docs/staging/SEAT_FINDING_B8_THE_BLIND_COIN_HOLDS_BACK_A_CUT_FROM_HOUSEHOLDS_ALREADY_BELOW_THE_FLOOR_2026-12-01.md`.
Should B8's blind coin be allowed to withhold a retention approach (a price cut on the re-fix) from
a household the supplier can see is in payment difficulty?*

## 1. What the rules require

Read from the regulation commons first. Nothing below was fetched new except §2.

- **SLC 0.3, Standards of Conduct** (`docs/domain_artefact_library/regulatory/pricing_differentiation_permissions.md`
  C3, quoted verbatim from the consolidated licence): the licensee must act in a "Fair, honest,
  transparent, appropriate and professional manner". In relation to customers in Vulnerable
  Situations it must "seek to identify each Domestic Customer in a Vulnerable Situation", and it must
  apply the other limbs "in a manner which takes into account any Vulnerable Situation". This is a
  duty on *everything the licensee does*, so it covers how a retention offer is allocated as well.
- **SLC 27.8, ability to pay** (same page, C1): the supplier must ascertain ability to pay and take it
  into account. That condition is about instalments, not retention offers.
- **Consumer Standards decision, Ofgem, 18 Oct 2023, in force 14 Dec 2023** ([decision page](https://ofgem.gov.uk/publications/consumer-standards-decision)).
  Suppliers must contact a customer after two consecutive missed monthly payments, or one missed
  quarterly payment. They must use every contact to learn about ability to pay once they have reason
  to believe the customer is, or will be, in payment difficulty. So "the supplier has reason to
  believe" is a regulated state from Dec 2023, and the run's 2016–2023 years predate it.
- **SLC 22B retention derogation** (`slc_22b_fixed_retention_tariff_derogation.md`): Fixed Retention
  Tariffs may be offered to existing customers only. **Who must be offered one is an open point at
  Ofgem, not a rule** (Nov 2025 decision ¶3.7). No condition requires a supplier to offer a
  retention tariff to anyone.
- **D1 in the permissions page:** no prohibition was found on withholding a low-margin fixed tariff
  from a poor credit risk, but SLC 0.3 constrains it in practice.

**What follows.** No condition names this case. Withholding a retention cut at random is not
forbidden. But a supplier that withholds a benefit *at random* from a customer it has already
identified as in difficulty is not taking that situation "into account". The withholding is chosen
for the supplier's own information, which is SLC 0.3's "material imbalance … in favour of the
licensee". That is a reading of SLC 0.3, not a published Ofgem statement. **GAP:** no Ofgem decision
or enforcement case on randomised pricing or retention experiments was found.

## 2. Published practice on vulnerable customers in randomised tests

- **FCA (a different regulator, read as practice and not as a rule).** The FCA's review of consumer
  understanding counts testing with vulnerable cohorts, A/B testing included, as *good* practice.
  Its fair-value work expects firms to consider differential outcomes for vulnerable customers
  ([consumer understanding](https://www.fca.org.uk/publications/good-and-poor-practice/consumer-understanding-good-practice-areas-improvement);
  [fair value in consumer finance](https://www.fca.org.uk/publications/good-and-poor-practice/fair-value-consumer-finance)).
  That is testing of *communications*, where both arms receive a service. It is not a test that
  withholds a price benefit.
- **Read together:** the published pattern is to keep vulnerable customers *observed*, not dropped,
  and never to make them worse off for a reading. Exempting them from the held arm and still giving
  them the approach meets both: they get the benefit, and their outcomes stay in the book.
- **GAP:** no published energy-sector practice on excluding vulnerable or indebted customers from a
  randomised *pricing* or *retention* holdout was found. The design below is a choice, made in the
  direction F11 calls safe: against our own thesis, at the cost of the estimate's reach.

## 3. What the company can observe, and what it cannot

| Signal | Observable? | Where it is read |
|---|---|---|
| Arrears on its own receivable (`worsening` or `in_arrears_steady`) | yes | `LivePaymentTriad.arrears_state`, the same read the churn belief takes at the renewal |
| A Breathing Space moratorium | yes | `LivePaymentTriad.receivable(...)["moratorium_active"]` |
| PSR disclosure | yes, when the household disclosed | the company's PSR register, fed through `interface/contracts/psr_registration_seam.py` |
| A payment plan | **GAP** | no plan state reaches the renewal read. A plan pays down overdue debt, so while it runs the balance stays on the receivable and reads as arrears. Not verified per plan. |
| Going without essentials (V2, the world's floor record) | **no** | world truth, never crosses |

The last row is the reason this exemption cannot be complete. The household in the finding, PROS-2016-0092,
was visible through its arrears: its own collections journey had it £598 overdue on 2020-03-16 and
rising. A household that pays its bill by going without food leaves no trace on the receivable.
The exemption does not protect that household, and nothing a supplier can see would.

## 4. The design choice

1. Before the blind coin is flipped, ask the company's own books in this order: PSR registered,
   then Breathing Space, then arrears worsening, then arrears steady. If any is true, the renewal is
   **exempt**. The coin is not flipped, and the desk treats the renewal as if no experiment ran.
   `unknown` arrears (never billed) does not exempt, because nothing was observed.
2. An exempt renewal is in neither arm. It is logged in `retention_blind_holdout_exempt_log`.
3. The book's `retention_holdout_by_desk_year.blind_approach` publishes `drawn`, `exempt`, the
   per-year count of exempt renewals by reason, and a sentence naming the population the estimate is
   read on.

**The cost, stated.** The estimate is no longer the effect on every considered renewal. It is the
effect on renewals with no observed difficulty. On book 3e91a1c323, a proxy count of the company's
own collections journeys (a balance overdue at a journey stage within 120 days before the renewal)
puts about **20 of 148** blind-coin renewals in arrears: 15 treated and 5 held, 2 of the 5 being
held renewals that would have been approached. That book ran without the PSR hidden state. With it
on, the world's disclosure draw puts 21 of the 148 on the register, 6 of them `would_approach`,
before overlap. Those figures are a proxy read off one book, not a re-run. The next book carries
the real count. Read the published effect as "among households not observed in difficulty".

## 5. What is not established

- GAP: an Ofgem statement on randomised retention or pricing experiments.
- GAP: whether a payment plan always leaves a receivable balance that reads as arrears at the renewal.
- GAP: whether the effect of a retention cut differs for households in difficulty. The exemption
  makes this unmeasurable by our own holdout, and that is the price of the floor.

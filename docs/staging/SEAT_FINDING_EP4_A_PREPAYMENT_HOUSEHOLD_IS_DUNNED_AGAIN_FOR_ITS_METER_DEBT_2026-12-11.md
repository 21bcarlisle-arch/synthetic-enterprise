**Severity:** BLOCKING · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`

# A prepayment household is dunned again for its meter debt, and an active plan hides new arrears

Found by the 11 Dec blind collections-head Expert Hour on the low/high take-up pair
(`/var/tmp/ep4-l3-pair/{low,high}`, code `94462e3c5d`), and verified by the seat against the code and the low book.
EP4 is held at L2. The full verdict is in `docs/design/simplifications/EP4_collections_journey.yaml`.

**B1 (a defect, so it can be built now).** `company/billing/collections_journey.py:910` holds a new journey
for an account with an ACTIVE plan (`held_by_plan`), but not for an account in `self._meters`. The
`prepayment` exit leaves the debt overdue on the credit ledger. ACC-SYN-2016-012 (low) had its meter
fitted on 2017-04-16 at GBP 384.11. A new journey opened on 2017-04-18 at 384.11, day 215, and went
straight to the top rung. A plan was then agreed on 2017-05-24 for 402.54, while the meter was
deducting. 14 of 14 prepayment exits at low and 12 of 13 at high reopen within 1–4 days.
Done means: debt moved onto a meter is recovered on the meter and leaves the credit ladder. One
control covers the whole partition (meter, plan, neither), and a book shows 0 reopenings.

**B2 (a design, so K8 comes first).** An active plan blinds the desk: `_read_instalments` reads the
instalments and never the ongoing bills. As a result a "kept" plan does not cure: 21 of 39 kept plans
at low, and 27 of 42 at high, built new arrears under the plan. One example is ACC-SYN-2016-070
(high): it agreed 4.09/month on 2016-05-17 and reappears on 2018-04-17 at 1,619.42, day 336. The
practitioner rule is that a plan covers the arrears plus ongoing use, and that missing the ongoing
bill is a breach. Before any build, a knowledge page has to establish this from SLC 27.8 and Ofgem's
debt guidance. The instalment's sizing (debt over 10.6 or 22 months, with no view of consumption)
belongs on the same page.

**Why BLOCKING:** the published book's bad debt and net may be wrong, because a meter account is recovered twice (plan instalments and meter deductions on one debt).

**What is not wrong:** no meter without Consent; no agency on a supplied account; no escalation on a
PSR hold or after a final bill; every offer answered at both ends.

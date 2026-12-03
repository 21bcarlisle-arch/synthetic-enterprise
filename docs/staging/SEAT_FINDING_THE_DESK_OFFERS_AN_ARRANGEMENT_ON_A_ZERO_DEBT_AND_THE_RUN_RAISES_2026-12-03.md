**Severity:** LATENT · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`

# The desk offers an affordable arrangement on a £0.00 debt, and on the `low` plan-answer row the run raises (3 Dec 2026)

## What was seen

Probing windows for the answered live Consent run (the BLOCKING red in
`SEAT_FINDING_ORIGIN_IS_RED_ON_THE_ANSWERED_LIVE_CONSENT_RUN_AND_IT_REFUSES_BILLING_LANDINGS_2026-12-03.md`),
`simulation.run_phase2b.main(report_end="2017-12-31")` with `plan_offer_response.BASIS` at the
register's `low` row raised out of the payment triad:

    collections_journey._offer_arrangement -> PaymentPlanBook.accept_offer
    ValueError: plan 25: an agreed instalment must be positive, got 0.0

A wrapper on `accept_offer` printed the plan: `ACC-SYN-2016-556`, `original_debt_gbp` **0.0**,
offered 2017-10-17. Logs: `/tmp/consent-bisect/lowdbg.log`, `/tmp/consent-bisect/low_debug.py`
(origin at `ca45564141` era; machine-local, not durable).

## What it means

Two things, and I cannot yet say which is the defect:

1. The company opened, or kept open, a plan offer on a debt it records as nil. SLC 27.8 orders an
   arrangement for a debt the customer *owes*; an offer on £0.00 should not exist.
2. Given such an offer, the world answered "accepted at £0.00" and the company's own refusal in
   `accept_offer` (correct: an instalment must be positive) raised through the run, rather than
   the desk declining to offer at all. 567288c031's penny floor covers a debt of a few pence, not
   exactly zero.

The shipped curriculum row answers no plan offer, so the shipped run cannot reach this. It is
LATENT: any curriculum that switches plan answers on at the `low` row crashes in 2017.

## Done means

A run at the `low` row through 2017-12-31 completes, no arrangement is offered on a nil debt,
and a test names that defect (offer on a nil debt) and goes red if the guard is removed.

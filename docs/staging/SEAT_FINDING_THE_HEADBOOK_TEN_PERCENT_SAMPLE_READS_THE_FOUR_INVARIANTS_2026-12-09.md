**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used`

# The 10% sample of the 9e6de12398 HEAD book, read through the publish gate's four billing invariants

*Delivery seat, 9 Dec 2026. Drawn item `headbook-ten-percent-sample-reads-the-invariants`, applying the
director's standing 10%-first rule (steer of 8 Dec) to the queued full book at `/var/tmp/se-headbook-9e6de12398`,
which this work does not touch.*

## Premise re-measured

The four cited commits are on origin, but the reading they ask for was never taken. The queued full book has not
started: there is no `wt/`, `run.log` or `inv.json` under its directory, and its unit log reads QUEUED behind P1's pair.
So the premise is live.

## What the sample is, and what it is not

- **Commit and seed**: a detached worktree at 9e6de1239889f57c917c450b4d9d196d7ce90446, at the run's default seed and
  over the full 2016–2025 window. Scratch directory: `/var/tmp/se-headbook10-9e6de12398`.
- **10%**: 40 founders (FOUNDER_BOOK.yaml says 400) and a settlement budget of 500 customer-years (the code says
  5,000). These are the census probe's f40 overrides. That point committed 495.1 of 500 customer-years against
  the f400 point's 4,999.6, so it is a 9.9% book. It peaked at 1,986 MB and ran in 711 s.
- **It is NOT a subset of the 400-founder book.** `live_population._drawn_founder_pairs` sets its Poisson lambda from `wanted`, so a
  40-founder draw walks a different stream. The accounts named in the 7 Dec finding and in the ESTIMATED_RUN
  exception (PROS-2017-0396g, PROS-2016-0374g, PROS-2017-0297g, OCC-984394008a4bg, PROS-2024-0325g) will mostly be
  absent. So "cleared on the sample" means *this code, on a fresh tenth of households, raises no breach of this
  class*. It does not mean the full book's named breaches have gone.
- **Grade**: the same two reads as the queued driver. The first is the raw ledger
  (`domain_invariant_runner --ledger`). The second is the publisher path (`--printed site/data/customers`), using
  the exceptions file at that commit, which 9e6de12398 re-based to allow 9 ESTIMATED_RUN breaches.

## Pre-registration (written before launch; the answer was not known)

| Invariant (refused a2e997fff2) | Prediction on the sample | Why |
|---|---|---|
| INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT | **0 breaches** (cleared) | 9d5c556d2b and 151e44f943: one dated traditional → smart change passes |
| INV_SMART_METER_BILLED_ON_ITS_OWN_READS | **0 fuel-years out of band** (cleared) | 9d5c556d2b counts per-bill type |
| INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER | **breaches in [0, 4], not refusing** (cleared at the gate) | The gas summer-run cause is a world property, so a fresh tenth carries some of it. At about a tenth of the full book's 9, expect 0–2, and none will exceed 9 |
| INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL | **0 breaches**, with low confidence that this means anything | It needs a resi gas account held and then caught up (P2 of 7 Dec). The full book had one such account-year in ~850 accounts, so a 10% book most likely has none. A 0 here does not clear the class |
| (also) INV_E7_METER_BILLED_ON_TWO_REGISTERS | **0** | 35f24e2010 |

**Overall: the sample's publish-path grade does not refuse** (verdict `refuse` false). If it does refuse, the row
that refuses is the finding.

## Result

*(filled after the run; the prediction above is not edited)*

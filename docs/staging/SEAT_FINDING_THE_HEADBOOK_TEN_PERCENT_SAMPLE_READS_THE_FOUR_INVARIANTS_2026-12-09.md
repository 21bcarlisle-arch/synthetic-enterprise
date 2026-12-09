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

The sample ran to completion at 07:03Z (`runner_rc 0`, `printed_rc 0`, peak 1,779 MB). Everything is in
`/var/tmp/se-headbook10-9e6de12398/`.

### First: the driver's publisher-path grade read the wrong book (a defect the queued full book shares)

The driver's `--printed` grade passed `--ledger docs/state/billing_ledger.json`. In a clean worktree no plain file
exists there, so `ledger_store.resolve_ledger` falls back to the **committed gz**. That is the 1 Dec book (commit
c8a455f9d1, `git=372beda92f`, 1,028 accounts). `generate_invoice_data` reads the same `LEDGER_PATH`. So
`inv_printed.json` graded old-book invoices on the sample's 118 customer pages ("Domain invariants over 1028
accounts"; its verdict was 38 unexcepted across 3 invariants). **That file is not a reading of 9e6de12398 and must not be
cited.** The queued full book's `driver.py` (`/var/tmp/se-headbook-9e6de12398/driver.py`) has the identical line. Its
raw grade (`inv.json`) is sound. Its `inv_printed.json` will grade the 1 Dec book, unless the committed gz has
changed by then, in which case it grades whatever that gz holds. I left it untouched, as this item requires. The fix is to
re-grade after the fact, which takes about 2 minutes and no re-run: `regrade_printed.py` in the sample directory patches
`generate_invoice_data.LEDGER_PATH` to the run's own `ledger.json` and passes the same path to the runner.

### The sample's publisher path on its OWN ledger (`inv_printed_own_ledger.json`, 118 accounts)

| Invariant | Predicted | Result on the sample | Verdict |
|---|---|---|---|
| INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT | 0 | **6 of 118 supply points BREACHED** (the runner prints 5 examples: PROS-2020-0299 and SYN-2016-031 on both fuels, SYN-2021-001 electricity). The page header says `Smart` while the latest bill holds `traditional` | **STILL FIRING. Prediction refuted** |
| INV_SMART_METER_BILLED_ON_ITS_OWN_READS | 0 | **11 of 20 fuel-years BREACHED**, plus 14 flagged runs. Electricity is just over its 0.15 band (2017 12/77, 2020 12/69, 2021 13/80). Gas is far over 0.25 (2016 14/28 = 0.50, 2017 23/41 = 0.56) | **STILL FIRING. Prediction refuted** |
| INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER | breaches in [0, 4], not refusing | **0 breached, 3 flagged of 248 runs** | **CLEARED** (inside the prediction) |
| INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL | 0, low confidence | **0 of 104 account-years** | CLEAN on the sample. As pre-registered, this does not clear the class (the trigger is rare) |
| INV_E7_METER_BILLED_ON_TWO_REGISTERS | 0 | **0 of 1,857 periods** (raw and printed agree) | **CLEARED** |

**Overall: the publish is REFUSED**: 17 unexcepted breaches across 2 invariants (SMART 11, METER_TYPE 6). Two
exceptions hold (EPG 30, PPM 12). The overall prediction ("does not refuse") is refuted. INV_BILLED_EX_VAT, which
fired 17 times on the stale-ledger grade, is CLEAN (0 of 118) on the sample's own ledger. Its stale-ledger breaches were
the old invoices failing to reconcile with the new pages' revenue, so they are an artefact of the mix.

On the raw ledger (`inv.json`), all five rows are NOT_IN_EXPORT or UNREACHED except E7. Only the publisher path can
read them, which is why the publisher grade is the one that counts.

### What this says, and what it does not

- 35f24e201 and 9e6de1239 cleared E7 and kept ESTIMATED_RUN inside its exception on a fresh tenth. They did **not**
  clear the two read_duty invariants. Those will refuse the full book's publish too, unless the full book's draw
  happens to miss the cause, which is unlikely at 10× the households.
- The sample is a different draw from the 400-founder book (a different Poisson stream), so the counts do not scale
  account by account. What carries over is that **the class is live in this code**.
- The METER_TYPE breach is a disagreement between the page header (`Smart`, set by `generate_customer_data`) and the
  meter type on the ledger's bill. I have not yet established which of the two is wrong. That is the next question,
  and it is handed on.

### Disposition (re-draw, 2026-12-09)

This item was drawn again after this finding landed (18f86fe285, on origin). The premise is spent: done-means
(each invariant named cleared or firing, with count and denominator) is met above. The remainder, which is why the
two read_duty invariants still fire, is carried by `two-read-duty-invariants-still-refuse-the-head-publish`. No second
sample was launched.

### Disposition (third draw, 2026-12-09)

Drawn a third time because the continuation `headbook-ten-percent-sample-reads-the-invariants` was still LIVE in the
seat_continuation store: the re-draw above released the claim but never dropped it. It is now dropped
(`seat_continuation --drop`). No sample was run. The `DIRECTION.yaml` focus row of the same id still exists, so the
next orientation should retire it rather than re-issue it.

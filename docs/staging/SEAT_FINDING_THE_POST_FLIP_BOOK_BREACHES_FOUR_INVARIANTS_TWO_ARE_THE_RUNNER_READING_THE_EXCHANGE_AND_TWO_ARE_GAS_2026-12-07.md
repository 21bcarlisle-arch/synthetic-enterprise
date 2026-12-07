**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used`

# The post-flip book breaches four invariants. Two are the runner misreading the meter exchange (fixed here); two are gas, and they predate any exchange

*Delivery seat, 7 Dec 2026. Drawn item `the-book-breaches-four-billing-invariants-and-the-publisher-refuses`.
Publish refused rc 82 on the book of run_complete_20261207T010504Z (a2e997fff2): 218 breaches no exception covers.*

## How it was measured

Only one post-flip book has been graded by the gate. Between 1 Dec and 7 Dec, every run from 749c76d497 on
carries the flip, and none was graded before a2e997fff2 (the sim-runner log has no `Domain invariants:` line
between 1 Dec 01:49 and 7 Dec 04:29). The last graded book, 372beda92f (pre-flip, c8a455f9d1), read:
CARBON clean (6,213 checked), SMART_BILLED flagged with 0 breaches, ESTIMATED_RUN 3 breaches (within the
exception's 6), METER_TYPE clean. So **the first breaching commit is bounded, not pinned**. It is in
372beda92f..a2e997fff2 (176 commits). Each cause below names the commit the rows point to.

The book read is the 49c49f49f1 run's ledger (06:55 today), copied out of the shared tree. It breaches
with the same counts as a2e997fff2 (195 / 14 / 7, plus CARBON 2 with `explore_carbon.json` beside it).

## The four, each with its cause and owner

| Invariant | Breaches | Cause | Owner | Disposition |
|---|---|---|---|---|
| INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT | 195 | 41edb5fcd (exchange on by default). Exactly the 195 supply points whose bills go traditional → smart | **the invariant's reading**: leg 2 assumed "the record carries no exchange date", which stopped being true at the flip. The first bill read from the new meter is the dated observable that §4e of `unbilled_energy_and_revenue_assurance.md` names | Fixed: one traditional → smart change passes; a reversal or a second change still breaches |
| INV_SMART_METER_BILLED_ON_ITS_OWN_READS | 14 fuel-years | 41edb5fcd. An exchanged point's header is Smart, so its traditional-meter estimates counted as Smart bills (elec 2016: 258 of 545 = 0.473) | **the invariant's reading**: the row's statement is about bills a smart meter sends, and the export carries each bill's own type | Fixed: per-bill type; every fuel-year is in band (elec ≤ 0.085 against 0.15, gas ≤ 0.205 against 0.25) |
| INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER | 7 (exception allows 6) | **Not the flip.** 2 are the excepted electricity cause (a) (PROS-2016-0203, SYN-2016-565). PROS-2017-0396g (7.14) was already a breach pre-flip. The 4 new ones are gas summer runs: OCC-984394008a4bg 2023 (0.312), PROS-2016-0374g 2023 (3.146), and PROS-2017-0297g 2018 and 2021 (0.255, 0.331). All 4 lie wholly before any exchange, and the flip leaves pre-exchange reads byte-identical | the world's gas, predicted | Not fixed; exception NOT widened |
| INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL | 2 (one account-year) | PROS-2024-0325g gas 2025. Jan was 1,847 kWh pre-flip and is now 9,736 kWh (314 kWh/day). The company correctly held Jan and Feb (`slc_6_7_billing_accuracy`: implausible for a resi gas account) and caught them up on Mar's bill (+20,164 kWh). The carbon panel sums invoices and the usage panel sums the run's bills, so the held months sit on one panel only | the world's gas level, predicted. The panels' different sources are a latent second defect that only a held bill exposes | Not fixed |

## Prediction, filed before any one-variable run

**P1.** The 4 new gas ESTIMATED_RUN breaches and the PROS-2024-0325g level come from **c68e5d6f01**: a
gas-heated fabric home now settles at its dwelling's level, dividing it by the EPC multiplier on the trace's
first day. Expected outcome: on a book at c68e5d6f01^ with everything else at a2e997fff2, the account's Jan
2025 gas is within 2x of 1,847 kWh, and at most one of the 4 gas runs breaches. If PROS-2024-0325g stays
above 5,000 kWh in Jan at c68e5d6f01^, P1 is refuted and the next suspect is 81cc88dd5a (S6, the renter
smart draw, which changes which gas legs are traditional).

**P2.** Fixing the world level alone does not close the carbon class. A resi account whose bills are held
and then caught up will still print different kWh on the two panels, because one counts invoices and the
other counts run bills. That needs its own fix: the carbon panel counts the catch-up line in the months it
covers.

## The exchange is modelled as a type change only (GAP, filed, not built)

A real exchange gives the supply point a new meter serial, a removal read on the old meter and an install
read on the new one. The world's exchange changes only `meter_type` in force. The serial and the register
carry straight through, so the new smart meter opens at the old meter's reading. A prototype that minted a
new serial at the exchange cleared METER_TYPE, but it newly breached
INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS (2). That evaluator treats a new serial as a new supply, while a
supplier estimates from the supply point's history (the EAC/AQ is per MPAN/MPRN, not per meter). Doing it
properly is a world-plus-company build behind a K8 amendment to §4e. It is not a reading fix.

## Billing-accuracy figures inside the breach window

`site/data/billing_accuracy.json` on origin/main is sourced from `run_output_372beda92f_20261130T131841Z.json`
(published c8a455f9d1, 1 Dec). 372beda92f does not contain 41edb5fcd. **No published billing-accuracy
figure came from a book in the breach window.** The shared tree's dirty copy is from 49c49f49f1 (post-flip)
and has never been published. Its K2 split reads each period's own read-log meter type
(`billing_accuracy.meter_kind_from_read_log`), so the header-reading defect fixed here never reached it.

## After this commit

On the 49c49f49f1 book the gate reads **9 unexcepted breaches across 2 invariants** (was 216 across 3 with
the carbon panel unread, 218 across 4 on the a2e997fff2 grade): CARBON 2 and ESTIMATED_RUN 7 > 6. The next
publish is refused on those two, named above, until P1's run is graded.

## Controls (mutation-proven, in `tests/tools/test_the_domain_invariant_runner_reads_only_the_raw_export_and_every_evaluator_can_fire.py`)

- Drop the per-bill type test in `ev_smart_billed_on_reads`: `test_a_smart_share_counts_only_bills_read_from_the_smart_meter` reds.
- Permit every traditional → smart change, or every first change: `test_every_leg_of_the_meter_type_row_is_reachable` reds.

## Progress, 7 Dec (worker): the exchange date is now on the record, and leg 2 checks it

- **The concurrent attribution agrees.** The worker took the same draw in parallel. It re-ledgered
  D48's own flip pair (`16a17bbf3e`, one variable). Fuel legs whose bill type changes: 0 off, 187 on.
  Electricity 2016 smart-bill estimates: 0.545 by header and 0.110 by each bill's own meter in the
  on arm, against 0.110 off. That matches the cause in the table above for both rows.
- **One step past the reading fix.** The row permits Traditional → Smart "with a date". Dating the
  move by the first smart bill infers the date from the change it permits, so any single relabel
  passes. The supplier fitted the meter, so the date is its own (§4e, corrected beside its claim).
  Each bill from the exchange now carries `meter_exchanged_on`: the world feed, then the bill, the
  ledger and the raw export. Switched off, no key is added.
  - **Where a book carries the field,** leg 2 requires that date inside the bill's window.
  - **Books without it,** including the 49c49f49f1 book graded above, keep the first-smart-bill rule.
    So this commit does not move that grade (still 9 across the two gas rows).
- **Controls:** a dropped stamp reds the bill test, and a dropped window test reds the runner test.
  Both were run and reverted.
- **Still a GAP:** the new serial and the removal read, as above.

## P2, 7 Dec (delivery seat): the two panels now read one series, and a catch-up sits in the months it covers

- **The usage panel was wrong too, not only the carbon panel.** P2 assumed the usage panel held the
  measured energy, but it did not. It summed the run's bills, so it printed the two held estimates
  (9,736 + 7,664 kWh) that were never sent. March's read then measured 20,164 kWh. A carbon-only fix
  would still have breached by about 2,800 kWh. *(Corrected beside P2's claim.)*
- **The fix.** `tools/generate_customer_consumption.monthly_energy_used` builds a monthly series from
  the page's own invoices. Each usage line goes in its own period, and each catch-up line goes in the
  period it covers. The usage panel and `generate_explore_carbon._billed_by_year` both read it. Within
  a run, the catch-up scales the billed months, which keeps the estimates' shape; where a month billed
  nothing (held), it is spread by days. K8: `household_carbon_and_the_measures_that_save_it.md` §6b.
- **What moves.** Every estimated run that was corrected at a read now shows read-corrected months on
  both panels. 1,921 of 4,096 account-years move by more than 1% on the shared tree's pages. No month
  goes negative (0 of 1,021 legs). Spreading everything by days gave negative summer months, so it was
  rejected.
- **Controls:** `tests/tools/test_a_held_then_caught_up_run_is_the_same_kwh_on_both_panels.py`. Three
  mutations were run and reverted: drop the catch-up (4 red), the carbon panel back on usage lines
  (1 red), everything by days (2 red).
- **Not yet graded on a book.** The next publish cycle regenerates both panels. Prediction: CARBON
  reads 0 breaches on the next graded book. If it does not, the remaining breach is a panel built from
  a different page copy than the other.

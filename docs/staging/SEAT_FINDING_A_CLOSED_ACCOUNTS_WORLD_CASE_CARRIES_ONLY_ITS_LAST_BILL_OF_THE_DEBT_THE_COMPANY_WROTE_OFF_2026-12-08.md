**Severity:** LATENT · **Lane:** H_harness · **Epoch:** 3 · **Atom:** `KNIFE3_wall_crossing_paydown`
**Knowledge:** debt-and-collections (`docs/market_research/final_account_debt_recovery_primary_check_2026-11-07.md`)

# A closed account's world case carries only its last bill of the debt the company wrote off (2026-12-08)

Found by the EP4 Expert Hour of 2026-12-08 (`docs/design/simplifications/EP4_collections_journey.yaml`, EH-M3),
then traced one step by the seat.

OCC-00909e50a521 (`site/data/customers/OCC-00909e50a521.json`, the 856758c1e9 book, which already
carries 4ea473bf18's per-invoice write-off): final bill INV249 on 2022-01-04, 518.02 GBP owed. On
2023-01-04 the page shows two write-offs:

- 83.36 GBP against INV249: the world's arrears case, stage `WRITTEN_OFF`, then the DCA placement and a
  10.17 GBP recovery ("12.2% of the balance written off");
- 434.66 GBP against "invoice 0": the company's own closing write-off beyond what the case wrote off
  (`desk_write_offs`, drawn by `tools/generate_payment_ledger_data.py`, which hard-codes
  `invoice_number: 0` for it).

So the world's case knows 83.36 of a 518.02 debt. The agency recovery, and any learning the company
does from it, is on 16% of what was written off. The "invoice 0" is a drawing choice, not the cause.

**What is not yet established.** Whether the case's `arrears_gbp` is the last bill by construction (the
world's cascade opening on the final bill only) or only for accounts whose earlier bills were
missed during supply; and whether the company's placement decision (KNIFE3, now the supplier's own)
places 518.02 or 83.36. Predict before tracing: the case is opened on the final bill alone, so every
closed account with arrears from before its final bill is under-placed. Count those accounts on the
book before changing anything.

**Disposition:** open.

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

## Traced and counted (2026-12-08, seat, same day, before any change)

**The prediction, graded: right in effect, wrong in mechanism.** The 434.66 is not earlier bills the
household missed. OCC-00909e50a521 paid a level direct debit of 33.53 GBP a month while its bills ran
37.82 to 232.60 (INV243-INV248, each marked PAID by the world), so the account's debit balance grew to
434.66 before the final bill. No bill failed, so no world case ever opened on it; the only case is the
final bill's returned DD (83.36) -- this account is shape (a) below. The company's closing walk writes off the whole 518.02 balance and
draws the part no case holds as `invoice_number: 0`.

**Why, in the code -- first reading corrected beside it.** *Written first, and wrong:* "the cause is
home_moves.md s.8.8b choice 3, the last collection that would take the shortfall is not built." That
collection IS built and on: s.8.8f choice 26, `background/live_payment_triad.py`
`FINAL_BILL_ASKS_THE_LEVEL_DEBIT = True` since 17 Nov. In the 856758c1e9 run output this leg's 2021-12
final month reads `{"result": "failed", "method": "direct_debit", "debit_asked_gbp": 400.19}`: the world
asked the face plus the schedule's debit, and the household's DD was returned. **What stops short is the
case:** the world's arrears case for that failed final bill opens on the bill's face (83.36,
`arrears_engine.arrears_stages(arrears_gbp=...)` fed from the bill), not on what was asked and not paid
(83.36 + 400.19). The debit is left "owed from the final bill's due date" (home_moves.md, choice 26's page
note) with no case, so the desk writes it off alone and nothing places or works it. The other 34.47 of
the 434.66 is not yet traced (barred under SLC 21BA, or bills issued after the ask's read).
147 legs carry a `debit_asked_gbp` on this book, 14,329.53 GBP asked in all.

**The count, on the 856758c1e9 book as drawn in `site/data/customers/` (973 accounts):** 72 accounts
carry a write-off; 48 of them carry a desk write-off no world case holds, 2,823.91 GBP in all, beside
1,388.63 GBP of cased write-off on the same accounts. 37 of the 48 have no world case at all, so
nothing of theirs is placed, worked or recovered. On the 48, the world's post-close recovery runs on
33% of what was written off.

**Split by how each leg's final month ended (same book, the 48 desk write-offs):**

| Final month | Legs | Desk GBP beyond any case | What it means |
|---|---|---|---|
| failed, a debit was asked | 12 | 1,130.87 | (a) the ask was returned; the case opens on the bill's face (or on nothing, when a credit covered the face: SYN-2016-607g, 158.94 asked, no case), so the debit has no case |
| **success, a debit was asked** | **30** | **1,460.43** | (b) the household paid everything the world asked, yet the page still holds a balance the desk writes off: PROS-2019-0318g asked 1,959.78, paid 1,964.09, and 479.61 is written off; SYN-2016-542g asked 85.89, paid, and 132.96 is written off. The world and the page disagree on the closing balance |
| success, no debit asked | 6 | 232.61 | (c) not traced |

So the opening sentence's single cause was too narrow (corrected here). **(b) is the larger and the
worse:** a household that paid its whole final ask has a debt written off against it that the world
never asked for. That is choice 29's territory (what `_leg_balance_on` reads at the final bill's issue)
or a bill the page counts after the ask was read (PROS-2019-0318g's INV13620, 151.91, issued 2023-05-31
after the May ask). **Trace (b) first**, on PROS-2019-0318g, before any change to the case in (a).

**The fix for (a), named and not taken here.** When a final collection that asked a debit fails or
part-pays, the world's case opens on the unpaid ask (face + debit asked - part paid), so placement and
recovery run on the whole debt. A world change (`simulation/arrears_engine.py`, H_harness/KNIFE3 lane, a
K8 note under home_moves.md s.8.8f choice 26), graded on a book after the publish wedge's HEAD book.
Prediction for (a) alone, filed now: the 12 legs' desk GBP beyond the case falls from 1,130.87 to under
150; (b) and (c) do not move.

**Disposition:** open -- three shapes counted; (a) traced to the case, (b) is a world/page balance disagreement to trace next on PROS-2019-0318g.

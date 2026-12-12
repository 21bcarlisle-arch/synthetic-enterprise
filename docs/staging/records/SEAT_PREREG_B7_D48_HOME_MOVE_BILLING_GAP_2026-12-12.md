# Pre-registration: the B7 <-> D48 gap on home-move bills (2026-12-12)

**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 3 · **Atom:** `B7_customer_state_layer_moves_and_shocks`

Filed BEFORE any error on a move bill was computed. What I had looked at: the book's bill counts only
(`docs/reports/run_output_latest.json`, producing commit 1f50f65dec): 591 final bills, 306 of them estimated;
209 home move-outs (account-fuel legs), 199 occupier successions.

## What is measured

- **Move bills.** Move-out: the `final_bill` of an account in `home_move_outs`, ending the day before the
  move. Move-in: the first bill of each successor account in `occupier_successions` (the new occupier).
- **Belief** = the kWh the company billed for those days (`total_consumption_kwh`). On a read bill that
  is the read; on an estimated bill it is the company's seasonal estimate.
- **Truth** = the world's metered use over the same days (`meter_read_log[].true_consumption_kwh`).
- **No-skill** = the company's flat estimate where there is no read: the meter's registry annual
  quantity (`registry_annual_kwh`, an EAC the company holds) times days/365, no season, nothing about
  the move. Where a read exists the baseline uses it too, so read bills add 0 to both sides.
- gap = sum|billed - true| / sum|flat - true| over move bills.

## Predictions

1. **Signed error on move bills** (billed minus used, kWh): small against its MAE, sign NEGATIVE
   (under-billed). Low confidence; no mechanism I can name decides it.
2. **gap < 1** on move bills (the shaped estimate beats a flat EAC pro-rata), in **0.6 to 0.95**.
3. **Moves bill worse than the rest of the book**: mean |billed - true| per estimated bill-day is
   higher on move bills than on non-move estimated bills, and the move gap is HIGHER than the rest
   of the book's gap measured the same way. Reason: a move bill is a part-period, and a move-in has no
   trailing reads of its own occupier.
4. Move-in first bills err more per day than move-out final bills.

Any of these refuted stays here beside the result.

## Result (same day, after the predictions above; `tools/couple_b7_d48_home_moves.py`, book 1f50f65dec)

387 move bills graded (192 move-out finals, 195 move-in firsts; 209 of them estimated). Left out:
7 move-outs with no final bill ending the day before the move, 4 successors with no bill from the opening day.
Account-clustered bootstrap 95% intervals.

| population | gap | 95% | est. bills | est. mean signed kWh | est. mean abs kWh/day |
|---|---|---|---|---|---|
| **moves (the ledger row)** | **0.642** | 0.51-0.80 | 209 | +95.1 (+65, +133) | 7.96 |
| move-out finals | 0.325 | 0.23-0.48 | 90 | +4.8 (-16, +23) | 3.46 |
| move-in firsts | 0.799 | 0.63-1.00 | 119 | +163.4 (+116, +225) | 11.37 |
| moves, electricity | 1.000 | 0.93-1.09 | | | |
| moves, gas | 0.546 | 0.39-0.74 | | | |
| rest of the book | 0.397 | 0.38-0.42 | 18,089 | +16.4 (+12, +21) | 3.72 |

Against the predictions:
1. **Refuted.** The signed error is POSITIVE (+95 kWh per estimated move bill, over-billed), not
   negative, and it is not small against the MAE. It is almost all move-ins: +163 kWh on 16-day bills.
2. **Held.** gap 0.642, inside 0.6-0.95.
3. **Held for moves pooled, but not for the reason I gave.** Moves bill worse than the rest (0.64 vs
   0.40; 7.96 vs 3.72 kWh/day). Move-OUT finals bill no worse than the rest (0.33, 3.46 kWh/day): a part
   period on its own costs nothing. The whole excess is the move-in first bill.
4. **Held.** Move-in firsts err about 3.3x move-out finals per day.

Also: on electricity move bills the shaped estimate is no better than the flat EAC pro-rata (1.00).

**What I cannot yet say:** why move-ins over-bill. The opening estimate is the registration EAC/AQ times
the published shape (`company/billing/unread_month_estimate.opening_estimate_kwh`). The flat baseline
starts from the same registry figure and does worse, so this is a LEVEL error and not a shape error. The
candidate is that the annual figure the meter carries is the outgoing household's, billed to an incoming
one who uses less. A supplier does exactly that in practice, so the over-bill may be faithful rather
than a defect. The one-variable test is to grade the move-in estimate against the successor's own first
actual read, split by whether the predecessor's EAC was used. It is not run here.
An earlier run of this tool split fuel on an id suffix and printed 1.11 for electricity; the `commodity`
field gives 1.00, and that is the figure above.

Row: `docs/observability/coupled_gap_ledger.json` `B7_customer_state_layer_moves_and_shocks`. After
the write, `background.delivery_seat.atom_hold_reasons()` classifies B7 as DRAWABLE, so it is off the
coupled-triad wall list.

# Pre-registration: why move-in first bills over-bill (2026-12-12)

**Severity:** LATENT · **Lane:** D_billing_metering · **Atom:** `B7_customer_state_layer_moves_and_shocks` (with D48)

Follows `SEAT_PREREG_B7_D48_HOME_MOVE_BILLING_GAP_2026-12-12.md` (the seat-executor's record of the
B7<->D48 row, being landed by that lane as this is written): on book 1f50f65dec the 119 estimated
move-in first bills over-bill by +163 kWh (95% +116..+225) on ~16-day bills; move-out finals +4.8.

Filed BEFORE any per-account error was computed. What I had read: code only
(`company/billing/unread_month_estimate.py` `opening_estimate_kwh`/`_registration_annual_kwh`,
`company/billing/monthly_bill_assembly.py` ~1145-1275, `simulation/run_phase2b.py`
`_admit_incoming_occupant`).

## What the code says before any number

- `registry_annual_kwh` is stamped on a bill only when registration carried an EAC/AQ; otherwise the
  opening estimate stands in Ofgem's TDCV MEDIUM. The coupling tool reads `b["registry_annual_kwh"]`
  on every estimated bill with a world read and did not raise, so every graded estimated move-in had a
  registry figure.
- `_admit_incoming_occupant`: the occupier's record copies the premise's registry EAC, AND "its
  demand keeps the premise's level" (half-hourly series, fabric, weather all copied from the premise).
  So in this world the incoming household's level is not drawn smaller than the outgoing one's.
- B7 slice 6: the vacated home stands empty for a tenure void; the occupier's account opens on the
  move date but the occupant's supply starts when the void ends (`void_days` on `home_move_ins`).

## Candidates and predictions

- **C1 TDCV stand-in.** Predict: the TDCV split is EMPTY on the graded set (0 estimated move-in firsts
  without `registry_annual_kwh`), so C1 cannot be the cause on this book.
- **C2 the outgoing household's EAC billed to a smaller incoming one** (faithful if so). Predict: NOT
  the cause. Because the world gives the occupier the premise's level, the successor's own first
  ACTUAL read rate (kWh/day) divided by registry EAC/365 sits near 1 (median 0.8-1.2) on accounts
  whose first bill had no void.
- **C3 the void.** Predict: the over-bill sits on first bills that overlap a void: the opening estimate
  bills full EAC x shape over days the world metered little or nothing. Signed error on void-overlap
  first bills >= +100 kWh; on no-void first bills it falls to the rest-of-book level (+16, i.e.
  inside -20..+50). Confidence: moderate.
- If C3 holds, whether it is faithful turns on what a real supplier bills an empty home between
  move-out and the new occupier's registration: an estimate at the premise EAC until a read is the
  published practice I expect to find (deemed/void supply), so the over-bill against truth is
  plausibly faithful and the defect, if any, is the bill being addressed to the occupier for void days.

## Test (read-only, no run)

Book `docs/reports/run_output_1f50f65dec_20261212T120941Z.json`. Per estimated move-in first bill:
registry figure present?; void days overlapping the bill; signed billed-true; and the successor's
first actual read rate over registry EAC/365. Results go below, beside these predictions.

## Result (same day, after the predictions above)

Probe read-only over the book, importing `move_bills` from the coupling tool. 119 estimated move-in
first bills with a world read; same population as the +163.4 row (sum +19,446 kWh).

| first bills | n | signed kWh, sum | mean | median |
|---|---|---|---|---|
| world metered exactly 0 over the bill | 45 | +11,081 | +246 | +144 |
| metered > 0 but under half the registry rate | 24 | +6,646 | +277 | +197 |
| metered at >= half the registry rate | 50 | +1,719 | **+34** | **+4** |

Estimated bills outside the `OCC-` successor accounts with true use exactly 0: **0 of 15,190**.
Billed rate over registry EAC/365 (median): electricity 0.96, gas 0.84. True rate over it: 0.27 and 0.24.
Successor's first ACTUAL read rate over registry EAC/365: median **0.993** (IQR 0.76-1.13, n=108).

Against the predictions:
- **C1 TDCV stand-in: held (refuted as cause).** 0 of 119 lack `registry_annual_kwh`; the TDCV split is empty.
- **C2 the outgoing household's EAC billed to a smaller household: held (refuted as cause).** Once the
  occupier is metering, it uses the registry level (0.99); the world copies the premise's level by
  design (`_admit_incoming_occupant`), so C2 cannot arise on this book. Whether it SHOULD (an incoming
  household drawn at its own level) is a world-fidelity question for W2_19, not a billing defect.
- **C3 the void: held in shape, with the measurement correction below.** 91% of the over-bill
  (17,727 / 19,446 kWh) sits on first bills where the home metered nothing or under half its level;
  the other 50 bills err +34 mean, near the rest of the book's +16.4. I predicted no-void bills in
  -20..+50: +34 is inside.
- **Correction to my own test:** I planned to split on `void_days` from `home_move_ins`. The book does
  not publish `home_move_ins` (no key with move_in/void/occupant in it), so the split is on the
  metered signature (true == 0, or under half the level), not on the world's void record. That a
  zero-use estimated bill occurs only on successor accounts makes the void the likely reading, but
  it is inferred, not joined. I cannot yet say how many of the 24 partial bills straddle a void end and
  how many are a low-use occupier.

## What this leaves

1. **The opening estimate is not the defect.** It bills the registry level, which is the level the
   occupier then uses. The over-bill is the estimate running over days nobody lived there.
2. **Who the void days are billed to is the open question.** `_admit_incoming_occupant` says the void
   rows "are the owner's (`as_void_row`)" and the occupant's supply starts at the void's end, yet the
   first bill on the `OCC-` account starts on `account_opened` (the move date) and estimates through the
   void. If those days are billed to the incoming occupier, that is a defect: a real supplier bills a
   void to the owner/landlord until the new occupier's tenancy starts. Next step: join a few
   true-zero first bills to the run's void record (not in run_output; needs the run-side
   `home_move_ins`, or publishing it) and read whose name the bill is in. Not done here.
3. **Faithfulness of the estimate itself:** with no read and no signal of vacancy, a supplier estimates
   at the EAC, so the kWh over-bill against truth is what a real supplier would also send. A real
   supplier usually takes an opening read at a change of tenancy. Whether the company gets one here
   is the other thread (none of these 119 were read).
4. The 50 occupied bills (+34 mean, +4 median) are the move-in billing error proper, and they are
   about the size of the rest of the book's.

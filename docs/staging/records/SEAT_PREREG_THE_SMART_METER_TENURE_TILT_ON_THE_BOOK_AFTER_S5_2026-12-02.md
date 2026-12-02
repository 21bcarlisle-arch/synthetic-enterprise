**Severity:** RECORDED · **Lane:** W_world · **Epoch:** 3 · **Atom:** `unminted` · **Claim:** `flip-smart-meter-tilted-by-tenure-in-the-switch-order`

# Pre-registration: the smart-meter tenure tilt (S6), before it flips

*Delivery seat, 2 Dec 2026, against `origin/main` at `1d553e452f`. Written before the flip and before
any book carrying it. The switch is `SMART_METER_TILTED_BY_TENURE` (`simulation/population_draw.py`,
built at 19c87f66a7, EHS 2022-23 AT3.7, `back_billing_and_liability.md` s.19).*

## 0. Why it does not flip today

S5 (the meter exchange, 41edb5fcd5, 1 Dec 17:41) and the company's losses pricing (c08d6d5a57,
2 Dec 05:12) are both on origin. No book has been read since either change: the last standing book is
`3e91a1c323` (1 Dec 07:52), which carries neither. The default book at `9942fd3f73`, which carries
both, is being built into `/var/tmp/se-weights-book/run_output.json`. **That book is the tilt's
baseline.** Flipping before it exists would put the tilt and S5 in one book, which is the straddle
S5's own clause refuses. So the flip is handed on, embargoed on that file.

## 1. What the tilt can move: computed from the draw, not measured

`_draw_smart_meter` uses one roll per customer and moves only the threshold. So the accounts whose
acquisition meter changes can be listed exactly from the draw function, before any book runs. Over
the drawn (PROS/SYN) accounts on the last book (`3e91a1c323`, seed 20260724, tenure by
`tenure_for_customer(household_of(id))`):

| fuel | tenure | accounts | smart at acquisition off → on | moved |
|---|---|---|---|---|
| elec | owner | 292 | 0.281 → 0.301 | 6 trad→smart |
| elec | private renter | 94 | 0.234 → 0.213 | 2 smart→trad |
| elec | social renter | 75 | 0.240 → 0.240 | 0 |
| gas | owner | 236 | 0.292 → 0.305 | 3 trad→smart |
| gas | private renter | 74 | 0.203 → 0.176 | 2 smart→trad |
| gas | social renter | 61 | 0.246 → 0.246 | 0 |

**The tilt is small on this book, by construction.** Most accounts were acquired from 2016 to 2020,
when national penetration was 10–30%. At those years 0.81× the curve moves only one renter in about
twenty. The EHS gap of 13 points is a 2022-23 stock figure, and the book does not hold it at
acquisition. That is correct: the ratio is held across the rollout as a stated belief (GAP in s.19).

The same script must be re-run over the baseline book's accounts before grading. That gives the
book's own moved list, and the predictions below scale with it.

On the old book, estimated kWh share of billed kWh, split by the meter at acquisition (electricity):
owners 0.104 smart against 0.678 traditional; private renters 0.255 against 0.654. The gap between
smart and traditional is 0.4–0.6, and that gap is what each moved account carries.

## 2. Predictions (the tilt book against the 9942fd3f73 baseline, same seed)

- **P1. Hand-read share among private renters.** On electricity, the share of private-renter accounts
  traditional at acquisition rises by the moved count over the renter count: +2.1 pp on the old book
  (0.766 → 0.787), in a range of +1 to +4 pp. Owners fall by −1 to −3 pp, and social renters move 0.
  The national mean holds: the book's overall acquisition-smart share moves by no more than ±1.5 pp.
- **P2. Estimated-bill leg by tenure.** Private-renter electricity `estimated_kwh / billed_kwh` rises by
  0 to +2.0 pp. Owners fall by 0 to −1.5 pp. Gas behaves the same way, with renters at 0 to +3 pp.
  The book's `K2_estimated_share_of_billed_kwh` moves by no more than ±0.7 pp on either fuel. S5's
  exchange takes traditional meters off at the national hazard, so a moved renter's extra estimates
  are cut short. That is why the lower bound is 0.
- **P3. Catch-up legs by tenure.** Private-renter true-ups rise by 0 to +15. Accounts with a barred
  true-up (R8) change by 0 or +1 among private renters, and by no more than ±3 book-wide. Barred
  £ moves by less than ±£500.
- **P4. The win leg does not see it.** The set of won drawn ids differs from the baseline by at most
  2. If more differ, the meter flag reaches acquisition (a smart-gated product, or the company's
  view), and that is traced before anything else is read.

**I cannot yet say** whether P2's sign survives S5 at all. The exchange might take most of the moved
renters' meters off before their estimates accumulate. A null P2 with P1 held is a pass: the switch
is a fidelity change, decided on EHS and blind to company results (R13). It does not need the book to
move.

**Refuted means:** P1 outside its range, the national mean moving more than 1.5 pp, or P4 failing.
Any of these means the switch does something other than what its docstring says. It is turned off
again and traced. P2 or P3 outside range is recorded as a refuted range and is not re-fitted, as
D48's refutations were.

## 3. Known gaps, not fixed here

- **The exchange hazard is national.** `life_events` exchanges a traditional meter at the DESNZ
  conditional hazard whatever the tenure. Published practice says a private renter needs the bill
  payer's request, and the landlord's consent is often cited. So renters are probably exchanged more
  slowly. This is GAP, with no published per-tenure installation rate found. If such a rate is found,
  it is a separate switch.
- **The read-cadence series is separate and untilted.** `premise_population` draws its own smart
  status for read cadence (`smart_meter_penetration(year) * _SMART_COMMUNICATING_RATE`).
  `SEAT_FINDING_TWO_SMART_METER_SERIES_AND_A_DISPUTED_R2_DATE_2026-10-25.md` already names the two
  series. The tilt reaches `meter_reads` through the drawn `smart_meter` flag only.

## 4. Done means

The flip commit sets `SMART_METER_TILTED_BY_TENURE = True` and re-keys the off-by-default leg of
`tests/simulation/test_drawn_smart_meter.py` to the property: an explicit off leaves no tenure gap.
It lands only after the baseline book file exists. The grade is written into this file against the
first book whose producing commit carries the flip, and against no other world change.

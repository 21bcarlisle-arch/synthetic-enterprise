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

## 5. The baseline book's moved list, written before the flip (2 Dec)

The baseline is `/var/tmp/se-weights-book/run_output.json`, producing commit `9942fd3f73`, seed
20260724. The draw function runs over its `billing_accuracy.accounts` (830 drawn PROS/SYN accounts),
with the switch off and on. The script calls `_draw_smart_meter` itself. After the flip the function
keys tenure on `household_of(id)`, so the same script is the grade's re-run:

```python
import json, sys, collections
import simulation.population_draw as pd
from simulation.household import household_of
from simulation.household_segments import tenure_for_customer
d = json.load(open(sys.argv[1])); seed = d.get("population_seed") or 20260724
life, rows = d["per_customer_lifetime"], collections.defaultdict(list)
for a in d["billing_accuracy"]["accounts"]:
    aid = a["account_id"]
    if not aid.startswith(("PROS", "SYN")):
        continue
    yr, seg = int(life[aid]["acquisition_date"][:4]), life[aid]["segment"]
    arms = []
    for on in (False, True):
        pd.SMART_METER_TILTED_BY_TENURE = on
        arms.append(pd._draw_smart_meter(aid, seed, yr, seg))
    rows[(a["fuel"], tenure_for_customer(household_of(aid)).value)].append((aid, *arms))
```

| fuel | tenure | accounts | smart at acquisition off → on | moved |
|---|---|---|---|---|
| elec | owner | 283 | 0.279 → 0.297 | 5 trad→smart |
| elec | private renter | 99 | 0.293 → 0.253 | 4 smart→trad |
| elec | social renter | 79 | 0.291 → 0.291 | 0 |
| gas | owner | 221 | 0.299 → 0.312 | 3 trad→smart |
| gas | private renter | 81 | 0.235 → 0.198 | 3 smart→trad |
| gas | social renter | 67 | 0.343 → 0.343 | 0 |

There are 15 moved accounts: PROS-2016-0370g, PROS-2017-0153, PROS-2020-0240, PROS-2021-0031g,
PROS-2021-0254, PROS-2022-0332, PROS-2023-0166, PROS-2023-0185, PROS-2023-0185g, PROS-2024-0022g,
PROS-2024-0297, PROS-2024-0315g, PROS-2025-0013, PROS-2025-0075g and SYN-2016-175_3.

**P1 on this book, from the draw.** Electricity private renters go from 0.707 to 0.747 traditional at
acquisition, +4.0 pp. That is the top edge of P1's +1 to +4 pp range, and P1 is not re-fitted. The
book's acquisitions are later than the old book's (2021–2025 accounts move here), so each renter
moves further off the national curve. If the flip book holds the same account set (P4), the realised
P1 is this number by construction. A different number means the account set moved.

**Correction to §1, beside it.** §1 states tenure "by `tenure_for_customer(household_of(id))`", but
the code at the time keyed the tilt on the raw supply-point id. That gives a gas leg (`…g`) a tenure
drawn independently of its own home's. The flip commit keys the tilt on `household_of`, which §1
already assumed, and a mutation-proven test holds it. Keyed the old way, this book's table reads
99/79/283 on electricity, unchanged, and 244/55/70 on gas, with 14 moved. **Still open (GAP):** other
`tenure_for_customer(<supply point>)` callers (`final_bill_outcome`, `coin_drawn_decision_set`,
`run_phase2b`'s switching multiplier) read a gas leg's own tenure. They are outside this switch and
are not changed here.

**STEP 0: the baseline is no longer adjacent. This corrects §0.** After `9942fd3f73` and before
the flip, four commits touching the world landed on origin:
- `c99ccf8927`: settlement on clock-change days.
- `9a2df00f95`: the local half-hour in the TOU periods and the consumption feed.
- `030f1838c1`: the Fix-0 2021 departure anchor.
- `df3d329c46`: B8's coin is never flipped where the company sees payment difficulty.

None is a default-off switch from the order, and none touches `population_draw.py`, so the moved list
above holds at the flip's parent. But a flip book graded against the `9942fd3f73` book would straddle
all four. **The grade's baseline is therefore a book at the flip commit's parent, with the same seed and
the switch at its default there (off).** It is not the `9942fd3f73` book. Only P1's draw identity
above can be read from the `9942fd3f73` book. P2–P4 wait for the pair.

## 6. The "S5 baseline" ran with S5 off, a correction found after the flip (2 Dec, 23:10)

The baseline book `/var/tmp/se-weights-book/run_output.json` stamps
`execution_mode.smart_meter_exchange: "off"` and `sim_smart_meter_exchange: "0"`, and its log opens
`[WORLD] smart_meter_exchange=off`. So its launcher set `SE_SMART_METER_EXCHANGE=0`. Its launch record
does not keep the command, so this cannot say why. **It is not an S5 book.** §0 and the switch order
call it "the default book at `9942fd3f73`, which carries S5". Both are wrong on the exchange. No S5-on
standing book has been read yet. This was missed at the flip: the moved list (§5) is computed from the
draw alone, which does not read the exchange switch, so nothing in it could show the gap.

**What this changes.** The order's reason for waiting was that the tilt and S5 must not land in one
book. That holds as a matter of grading. It is met by the pair in §5, which is one variable: S5
pinned on in both arms, the tilt off at the parent and on at the flip. The flip `81cc88dd5a` stands.
Flipping before the S5 book existed was a timing breach of the order, not an attribution breach,
because no reading straddles the two. **Readers of the `9942fd3f73` book should know that S5 was off
in it.** That covers the losses P1 finding and the B8 pair's awaits, and it matters only where a
reading depends on meter exchange.

**The pair, launched 2 Dec ~23:10.** It runs as longjob `s6-tilt-pair` (`/var/tmp/s6pair/run_pair.sh`),
strictly serial. The off arm runs at `cadb561743` and the on arm at `81cc88dd5a`. Both run
`tools.run_annual_report --smart-meter-exchange 1` with the environment variable unset. The artefact
is `/var/tmp/s6pair/pair_done.json`, and the books are `run_output_{off,on}.json`. The grade reads
P1–P4 from that pair, plus the §5 script run over the off arm: the off arm's moved list must equal §5's
if its account set is the same. Before grading, check that both books stamp
`smart_meter_exchange: "on"`.

## 7. The grade, on the one-variable pair (3 Dec)

**The pair is valid.** `/var/tmp/s6pair/run_output_off.json` stamps `producing_commit` `cadb561743`
and `run_output_on.json` stamps `81cc88dd5a`. Both stamp `execution_mode.smart_meter_exchange: "on"`
and run seed 20260724. The §5 script, run at `origin/main` over the off arm's 830 drawn accounts,
gives §5's table row for row and the **same 15 moved accounts**. The on arm gives the same 15.

**Refutation test: not refuted. The switch stays on.** The ranges below are as registered and are
not re-fitted.

| | registered | realised | verdict |
|---|---|---|---|
| P1 elec private renters traditional at acquisition | +1 to +4 pp | 0.707 → 0.747, +4.0 pp (same account set, so §5 by construction) | holds, at the top edge |
| P1 elec owners | −1 to −3 pp | 0.721 → 0.703, −1.8 pp | holds |
| P1 social renters | 0 | 0 on both fuels | holds |
| P1 national acquisition-smart share | within ±1.5 pp | elec 0.2842 → 0.2863 (+0.2 pp), gas 0.2927 → 0.2927 | holds |
| P2 elec private renters est/billed kWh | 0 to +2.0 pp | 0.4775 → 0.4881, +1.06 pp | holds |
| P2 elec owners | 0 to −1.5 pp | 0.5162 → 0.5064, −0.97 pp | holds |
| P2 gas private renters | 0 to +3 pp | 0.5672 → 0.5724, +0.52 pp | holds |
| P2 gas owners ("the same way" as elec) | 0 to −1.5 pp | 0.5168 → 0.4937, −2.31 pp | **refuted range** |
| P2 book K2, elec | within ±0.7 pp | 0.4943 → 0.4909, −0.34 pp | holds |
| P2 book K2, gas | within ±0.7 pp | 0.5301 → 0.5202, −0.98 pp | **refuted range** |
| P3 private-renter true-ups | 0 to +15 | elec 337 → 346 (+9), gas 304 → 305 (+1) | holds |
| P3 private-renter accounts with a barred true-up | 0 or +1 | 0 → 0 on both fuels | holds |
| P3 book-wide barred true-ups | within ±3 | elec 9 → 7, gas 4 → 3 (−3 in all) | holds, at the edge |
| P3 barred £ | within ±£500 | barred kWh elec 101.9 → 89.8, gas 1,756.5 → 1,718.8: a few pounds | holds |
| P4 set of won drawn ids | differs by ≤ 2 | 830 and 830, symmetric difference **0**; total wins 384 and 384 | holds |

**Why P2 missed on gas: the tilt reaches accounts it does not move.** 23 of the 1,021 billed accounts
differ between the arms. Only 7 of them are on the moved list. The other 16 are listed here, and the
estimated-kWh change is split by where it lands:

- **The gas legs of moved electricity homes (5 legs):** `PROS-2017-0153g`, `PROS-2020-0240g`,
  `PROS-2023-0166g`, `PROS-2024-0297g` and `PROS-2025-0013g`. Their own draw did not move, but they
  follow their electricity leg. A dual home's gas read rides on the electricity read's occasion
  (`meter_reads`, q6 `dual_fuel_read_together_share`; K7 "a dual home's two legs share one hub").
  This is designed coupling, and the prereg failed to foresee it. It carries most of the gas move.
  For example, `PROS-2020-0240g` goes from 84,304 to 4,915 estimated kWh when its owner home's
  electricity leg moves traditional → smart.
- **Untraced (11 accounts):** `SYN-2016-233`/`233g`, `SYN-2016-326`, `SYN-2016-475`/`475g` and
  `SYN-2016-483`/`483g`, plus the OCC successors of 326 and 475 (`OCC-86ff01fa0246`,
  `OCC-288aa561d534` and `OCC-6d64d30c0993`/`g`). None of them is moved by the draw at its
  acquisition year: 233, 326 and 483 are owners whose draw is identical in every year from 2015 to
  2025, and 475 moves only at 2017, after its 2016 acquisition. Yet their reads change a lot, for
  example `SYN-2016-483g` falls from 88 estimated bills to 2. **I cannot yet say by what path.**
  The candidates are a shared read or visit resource allocated across the book (a moved account
  takes or frees a visit), or a world stream keyed other than per account. Either would break the
  isolation that `_draw_smart_meter`'s docstring and the exchange's "moves no other draw" claim.
  The wins are untouched (P4), so this cannot reach the company through acquisition.

**What this changes.** The pre-registered refutation conditions (P1, the national mean, P4) all held,
so the switch stays on. Turning it off on an unregistered criterion after reading the answer would be
the post-hoc move this file exists to prevent. The untraced reach is a real defect candidate in the
isolation of the read stream, not of the tilt, and it is handed on as its own trace: re-run one moved
account's flag in isolation and diff the read draws of `SYN-2016-483`. The P2 gas ranges are recorded
as refuted and not re-fitted. The leg coupling means the next prediction on a meter switch must scale
gas from the home, not the leg.

The pair's build worktrees `/var/tmp/s6pair/wt-{off,on}` were already gone at grading. The grading
worktree `wt-grade` (at `origin/main`) is removed with this commit.

**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# B8's blind holdout log cannot name the renewals that would have been approached, and P5's floor leg has no record to read

*Delivery seat, 2026-11-30. Found while grading the first book that carries the holdout,
`run_output_372beda92f_20261130T131841Z.json`
(`records/SEAT_RESULT_B8_P1_TO_P5_GRADED_ON_THE_FIRST_BOOK_CARRYING_THE_HOLDOUT_2026-11-30.md`).*

## 1. `would_offer` is the value test, not "would have been approached"

In `simulation/run_phase2b.py` (around L4848), `retention_blind_holdout_log[-1]["would_offer"]` records
`_would_offer`: whether the value protected exceeds the offer's cost. That is read on both arms, before
the coin matters. It is right that it is pre-coin. But the treated arm is approached only further
down an `elif` chain. A renewal is dropped first at `not _market_beats_the_fix` and then at
`not _offer_can_buy` ("the_discount_cannot_win_the_fix"). On this book, 12 of the 35 treated
`would_offer` rows went to the second exit and were never approached. Treated rows that hit it are
recorded in `retention_gate_value_test_log`. Held rows take the `_blind_held` branch first, so for them
neither gate is ever recorded. Both gates' inputs are computed before the coin on both arms.

**What it costs.** P2c's stratum is still randomised, but diluted: about a third of its treated arm got
no approach. P3's "held renewals the guard would have offered on", and so the offer cost not spent and
the household transfer, can only be bounded, at 17.7 to 27, not counted.

**The fix (one leg).** On the blind log, record
`would_approach = _would_offer and _market_beats_the_fix and _offer_can_buy`. It is pre-coin and
logged on both arms. The control is that on every treated row, `would_approach` equals "is in
`retention_log`". That leg can fail: delete either conjunct and treated rows that hit the gate
disagree with it.

## 2. P5.2, the floor off-rule, has nothing to read

The prereg turns the switch off if "any held household appears in the book's comfort or health floor
records ... within its next term, where the treated twin did not". The book has no such record. No
key in the 105 MB payload matches disconnect, PSR, priority service, self-rationing, comfort or cold
home. The world models self-rationing (`simulation/self_rationing.py`), but nothing per household
reaches the book. So the leg can never fire. It is a control that cannot fail, and leaving it unread
would let the off-rule pass every book unchecked.

**Why the switch stays on anyway** (the grade record, P5.2). What a held household loses is a
discount of about £42. Its re-fix, notice and reactive save are unchanged. A rule that switches the
instrument off whenever a record is missing would keep it off permanently. The gap is named here
rather than passed.

**What closes it.** Publish a per-household, per-year floor record from the world: whether it
self-rationed, and against what threshold. Then grade P5.2 as held-against-treated on it. Before
building that, check whether `self_rationing`'s output already exists per household inside the run
and is only dropped at publication, as `retention_blind_holdout_log` was before 23 Nov.

## What was done (delivery seat, 2026-11-30, later the same day)

**Leg 1, built.** `retention_blind_holdout_log` rows now carry
`would_approach = _would_offer and _market_beats_the_fix and _offer_can_buy`, written on both arms
before the coin is read. The control sits in the switch-on run test
(`test_a_run_with_the_switch_on_holds_households_out_and_they_keep_the_re_fix`). On every treated row,
`would_approach` must equal membership of `retention_log`. The test first asserts that neither other
coin runs, because the equality is exact only when the blind coin is the only thing between the guard
and the offer. It also asserts that at least one treated row was approached.

**Leg 2: the self-rationing state does not exist in the run, but a floor record did, and it was being
dropped.** `simulation/self_rationing.py` is called only by the offline coupler
(`tools/couple_w2_8_c10.py`), never by `run_phase2b`. Wiring it in would not close P5.2 anyway. Its
onset reads the household's drawn budget and never its bill, so a held household and its treated
twin would get the same state by construction. That would be another control that cannot fail.

The world's budget (`household_budget.BudgetPaymentBook.settle_month`, called each month by
`LivePaymentTriad`) already works out how much of the core basket a household short of money goes
without in order to meet its energy bill. That is the core basket excluding energy and housing (JRF's
essentials basket). Until now it threw the figure away. It is now kept per household per year as
`essentials_gone_without_by_household_year` (pounds gone without, and leg-months short). The run
publishes it with the blind switch on, and `extract_report_data` forwards it to the book. It reads the
bill: at 2022 prices a 10% dearer monthly bill (£120 → £132) adds £85–115 a year gone without for a
household under water. For a household just short, it moves it from none to £287–477
(`tests/simulation/test_the_floor_record_reads_the_bill.py`, both named mutations fire).
Payments are byte-for-byte unchanged: the money each branch hands to energy is computed by the same
expression as before.

**What it is not.** This is the health floor read as going without essentials. It is not
under-heating. P5.2 can now be graded held-against-treated on the next book that carries it: a held
household that appears in a renewal year's record (or goes deeper) where its treated twin did not.
The heating floor stays a GAP. Closing it would need self-rationing onset to read the household's
bill against its margin (as the budget book does), wired into the run per leg-month. That is a
baseline fidelity change to W2_8 and needs its own two-seed grade.

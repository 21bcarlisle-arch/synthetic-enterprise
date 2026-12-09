**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used`

# The two read-duty invariants still refusing the 10% sample: one is a stale panel, the other a book too small to read

*Delivery seat, 9 Dec 2026, under `two-read-duty-invariants-still-refuse-the-head-publish` (claimed ahead of
`headbook-relaunch-after-the-two-invariants`, which waits on it). Follows
`SEAT_FINDING_THE_HEADBOOK_TEN_PERCENT_SAMPLE_READS_THE_FOUR_INVARIANTS_2026-12-09.md`. No new book was run for this
finding. Everything is re-graded from the sample's existing `run_output.json` and `ledger.json`
(`/var/tmp/se-headbook10-9e6de12398`), in a detached worktree at 9e6de12398. Scratch: `/var/tmp/se-twoinv-out/`.*

## INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT: the publisher harness, not the world or the company

The breaches all fall on leg 1, where every panel must print one value. Leg 2 (the header against the latest bill's
own `meter_type`) found nothing. The disagreeing panel is `sample`, which `load_printed` reads from
`site/data/customer_sample.json`. Neither the sample's driver nor its first re-grade (`regrade_printed.py`)
regenerated that file. They rebuilt the customer pages and invoices, but `customer_sample.json` was left as the
committed file from the 1 Dec book (`meta` and 1,028 customers). Customer ids such as PROS-2020-0299 and SYN-2016-031
are reused across books for different households. In that committed file, all five named ids carry
`smart_meter: false`. The sample's own pages print `Smart` for them.

**Evidence.** The same ledger and pages were re-graded with `customer_sample.json`, `explore_carbon.json` and
`explore_cast.json` also rebuilt from the sample's run (`grade_tail.py`):

| Invariant | First own-ledger grade (stale sample/cast/carbon) | All panels fresh |
|---|---|---|
| INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT | 6 of 118 BREACHED | **0 of 118, CLEAN** |
| INV_SMART_METER_BILLED_ON_ITS_OWN_READS | 11 of 20 | 11 of 20 (unchanged, as expected: it reads no side panel) |
| INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL | 0 of 104 | 0 of 102 (the 104 included stale carbon rows) |
| INV_E7_METER_BILLED_ON_TWO_REGISTERS | 0 of 1,857 | 0 of 1,857 |
| INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER | 0 breached, 3 flagged | 0 breached, 3 flagged of 248 |

**Owner and fix.** The fix is in the delivery seat's book driver, and it is in place: the new full book's driver
(`/var/tmp/se-headbook-f371a8c924/grade_tail.py`) passes its own ledger and rebuilds every file that `load_printed`
reads. On the real publish path (`process_run_complete`) all of these files are regenerated together, so this
defect is in the hand-rolled drivers only. **Correction to the 9 Dec finding:** its METER_TYPE row ("STILL FIRING")
and its CARBON row's denominator (104) were both read on stale side panels. METER_TYPE is cleared on the sample.

## INV_SMART_METER_BILLED_ON_ITS_OWN_READS: the grader's unit, at a 10% book's size

Per account, over the breached fuel-years (Smart bills read from a smart meter, first bill excluded; estimated of total):

| Fuel-year | Book share | What carries it |
|---|---|---|
| gas 2016 (14/28) | 0.50 | C2g 7/8 and OCC-6387bf64272ag 7/8. The other 3 accounts have 0 |
| gas 2017 (23/41) | 0.56 | C2g 12/12 and OCC-6387bf64272ag 11/12. The other 3 accounts have 0 |
| electricity 2017 (12/77) | 0.156 | C2 12/12. The other 7 accounts have 0 |
| electricity 2020 (12/69) | 0.174 | PROS-2019-0308 10/12, plus one estimate on each of two others |
| electricity 2021 (13/80) | 0.163 | PROS-2019-0308 10/12, plus one estimate on each of three others |

Each breach comes from one or two meters that sit in traditional mode for a whole year. Each fuel-year has only
5 to 9 Smart accounts. The row's own severity note says "a single meter may lawfully sit in traditional mode for a year".
DESNZ puts the share of smart meters not in smart mode at 6.8% for electricity and 14.2% for gas, so with 5 gas
accounts, one such meter is an expected draw. Estimates cluster by account (a meter loses communications for months),
but the book leg pools bills as if they were independent and applies no sampling bound. The lower band says it was
"set far below the 6% so a small book cannot breach by sampling". The upper band has no such allowance.

**What this does not establish.** It does not show the world's traditional-mode incidence is right, and it does not
show the company's read use is right. Two accounts out of 5 is 40% against a 14.2% stock. On 5 accounts that cannot be told
apart from the stock (a 95% interval on 2/5 covers about 5% to 85%). The 9d5c556d2b per-bill typing was predicted to
clear the a2e997fff2 full book's 14 breaches (all on exchanged points). That prediction has never been graded on a
full book.

**Owner and next step.** D_billing_metering grader. Only the full book can read this row, so I re-launched the full
book rather than change the band on a 10% reading (see below). If the full book still breaches, the choice is
between (a) grading the book leg per account-year with a bound on the number of Smart accounts, the way
`ev_dual_fuel_reads_together` widens by `_binomial_upper`, and (b) the world's traditional-mode incidence being too high.
Separate them by reading the full book's per-account estimate shares against the 6.8% and 14.2% stocks. I did **not**
widen the band. Widening it on a sample where one account decides the row would loosen a control because it is
inconvenient, before the reading that could show it is wrong. *Printed for the record:* `_binomial_upper(n, 0.25)` is
0.85 at n=5, 0.55 at n=20 and 0.40 at n=80. A bound on the account count would make the row nearly blind below about
20 accounts per fuel-year.

## The relaunch

- **Not relaunched at 9e6de12398.** A full book at **f371a8c924** (origin/main, 9 Dec) is queued as
  `longjob-headbook-f371a8c924` (queue unit `longjob-headbook-f371a8c924-queued`, live, follow deadline 72h, past
  P1's end). Artefact: `/var/tmp/se-headbook-f371a8c924/book_done.txt`. It carries every fix the 9e6de12398 book
  would have carried, plus 112 later commits. It waits for memory behind the P1 pair, the ep4 leaver book and the elec-meter pair.
- Its driver grades the publisher path on **its own ledger with every panel fresh** (`grade_tail.py`, which was
  smoke-tested on the sample above). The 9e6de12398 drivers' stale `--ledger docs/state/billing_ledger.json` line is
  gone, so `inv_printed.json` is a reading of this book.
- **Prediction (filed before launch):** METER_TYPE 0. E7 0. ESTIMATED_RUN at most 9 breached (inside the exception).
  CARBON 0. SMART: **I cannot yet say.** With about 10 times the Smart accounts, a fuel-year breaches only if the
  traditional-mode incidence is really above about twice the DESNZ stock. My weak expectation is that gas 2016–2017
  still breach (few smart gas meters existed then, so n stays small) and electricity is clean.

## Graded on the f371a8c924 full book (9 Dec, draw `grade-the-f371a8c924-head-book-through-the-publisher`)

The book finished at 19:58Z (`/var/tmp/se-headbook-f371a8c924`, runner rc 0, peak 5.7 GB). The grade below is
`inv_printed.json`, the publisher path on the book's own ledger. A second grade at the same commit kept every breach
example, not the first five (`/var/tmp/se-headbook-f371-regrade/`), and every row reads the same in both.

| Prediction (filed before launch) | Read | Grade |
|---|---|---|
| METER_TYPE 0 | 0 of 995 | **held** |
| E7 0 | 0 of 20,737 | **held** |
| CARBON 0 | 0 of 975 | **held** |
| ESTIMATED_RUN at most 9, inside the exception | 8 of 2,458, excepted (`max_breached` 9) | **held**. The run-by-run claim is graded in the 0396g finding |
| SMART: "I cannot yet say"; weak expectation gas 2016-17 breach, electricity clean | **0 breached** of 20 fuel-years, 26 flagged | the weak expectation is **refuted** on gas |

**SMART_BILLED.** No fuel-year breaches on the full book, so the choice the 10% reading raised does not arise. That
choice was a clustered bound or the world's incidence. The upper band stands unwidened, and the per-account read
against DESNZ's 6.8%/14.2% is not owed. The 26 flags are single runs of 7 estimates on a Smart meter (C2/C2g from
2017-01, OCC-4b4506a1fdd4 twice, ...). Each sits one over the row's bound of 6. The 10% sample's breaches were one or
two traditional-mode meters among 5 to 9 accounts. They do not survive ten times the accounts, which is what the
sampling argument above predicted, and against my own weak expectation.

## The gate does not admit this book, on two rows the predictions never named

`gate(inv_printed, DOMAIN_INVARIANT_EXCEPTIONS.yaml)`: enforce true, **refuse true**. Excepted: EPG_HOUSEHOLD 268,
PPM_NOT_CREDIT 12, ESTIMATED_RUN 8, ELEC_MONTHLY_YOY 2. Unexcepted:

1. **INV_GAS_MONTHLY_USE_DOES_NOT_REPEAT_LAST_YEAR 6, against the exception's 4.** The five legs are OCC-9c6440bde541g,
   OCC-af9151297d8bg, OCC-eb48fd868be7g, SYN-2016-133g and SYN-2016-540g, plus the book-share leg (4.33%). **All five
   are on premises the weather store refused in this run.** The book's `weather_refusal_by_customer` names 29 accounts
   on 15 premises, SYN-2016-133g and -540g among them. The three OCC legs share an MPRN with SYN-2016-535g, -524g and
   -133g. Those premises are refused and read the 1991-2020 normal, which repeats by construction. This is the 19-premise
   regression from W2_30 (`857de9a4e7`, in this book). Its fix, `dda0636a73` (47 cells), landed at 13:22Z, **40
   minutes after f371a8c924**, so this book was drawn on a store that could not hold it. The refusal is spent at HEAD,
   and no exception is widened for it.
2. **INV_HOUSEHOLD_PAGE_MISSED_BILL_WAS_NOT_SETTLED 1** (PROS-2019-0318 at 2022-12-31, printed 76 against 75
   unsettled). **The driver made this, not the publisher.** The cast printed "0 of 76 bills paid, 76 missed" for a
   level-DD household whose every collection succeeded, and SYN-2016-211 "0 of 12 paid", where the live 1 Dec cast
   reads "11 of 11". The pages carried no `ledger` block. `grade_tail.py` skipped `generate_payment_ledger_data`, the
   step `process_run_complete` runs after the invoices, so the cast saw no payments. It is the same class as the stale
   side panels above: a hand-rolled driver that runs part of the publisher. A re-grade with that step added is below.

Also read: the row's evaluator counts a bill met only on cash from issue to due date (`_unsettled_by`). A level DD
collects before the bill is issued, so it reads PROS-2019-0318 as 75 unsettled of 76 when it is 0. Once the page
prints the true tally, that is a FLAG ("fewer missed than unsettled"), not a breach. The evaluator's frame is wrong
for level-DD accounts, and that is filed below as a finding of its own.

**Re-graded with the payment-ledger step** (`/var/tmp/se-headbook-f371-regrade/with_pay_ledger.py`: the full.py pages
plus `generate_payment_ledger_data` on the book's ledger and `generate_customer_consumption`, then sample, carbon and
cast rebuilt). The outcome was expected but **not written down before the run**, so it is not graded as a prediction.
MISSED_BILL goes from **1 breached to 0 breached, 6 flagged** (all "fewer missed than unsettled", the evaluator's
level-DD frame). PROS-2019-0318 prints "73 of 76 bills paid, 2 returned, 3 missed" and SYN-2016-211 "11 of 11", as
live. Four rows the partial driver left NOT_IN_EXPORT are now graded: PAYMENT_RECORD_RECONCILES_TO_COLLECTIONS_DUE
CLEAN, REFUND_WITHIN_THE_PAGE_CREDIT CLEAN, and two UNREACHED. **The gate then refuses on gas-repeat alone (6 > 4)**,
and that refusal is the store gap fixed at HEAD.

## Disposition

- This book is **not published**. The gate refuses it, and the world it ran on had 15 premises on the national
  shape. Widening the gas-repeat ceiling to 6 would except a known world defect that is already fixed.
- One plain book at **1e547960dc** (origin/main, carries `dda0636a73`) is queued as `headbook-1e547960dc`, with the
  driver's tail corrected to run every page step the publisher runs (`/var/tmp/se-headbook-1e547960dc/grade_tail.py`).
  The predictions are filed before launch, in the next section.
- The same-period switch stays off.

## Predictions for the 1e547960dc book (filed before launch)

1. **GAS_REPEAT at most 4, inside the exception.** The five store-refused legs leave, because their premises now read
   their own cell. `weather_refusal_by_customer` reads **0** for domestic gas premises. A refused premise on the new
   book refutes this, whatever the count.
2. **MISSED_BILL 0 breached.** The flags stay ("fewer missed than unsettled" on level-DD households) until the
   evaluator's frame is fixed.
3. METER_TYPE 0, E7 0, CARBON 0, SMART 0 breached.
4. ESTIMATED_RUN at most 9, excepted. **I cannot yet say** which runs. The book redraws (W2_30 and the boiler change
   move which homes are on gas), so a run on an account not named in the exception is expected, not a surprise. It is
   still graded against the cause list.
5. **The gate admits the book**, unless a row these predictions do not name breaches. Any such row is a refutation of
   "billing accuracy is ready to publish", not noise.

## Grades on the 1e547960dc book (book_done 22:14Z 9 Dec; graded 22:50Z)

`/var/tmp/se-headbook-1e547960dc/`: runner rc 0, printed rc 0, peak RSS 4,968 MB. The gate is origin's
`domain_invariant_runner.gate` run on `inv_printed.json` against origin's `DOMAIN_INVARIANT_EXCEPTIONS.yaml`.

| # | Prediction | Read | Grade |
|---|---|---|---|
| 1 | GAS_REPEAT at most 4; `weather_refusal_by_customer` 0 for domestic gas | GAS_REPEAT **0** breached, 1 flagged of 140. `weather_refusal_by_customer` is `{}`, against 29 premises on f371a8c924 | **held** |
| 2 | MISSED_BILL 0 breached | 0 breached, 13 flagged of 28 (the level-DD frame, filed apart) | **held** |
| 3 | METER_TYPE, E7, CARBON, SMART 0 | 0 of 995; 0 of 20,646; 0 of 2,936; 0 of 20 (26 flagged) | **held** |
| 4 | ESTIMATED_RUN at most 9, excepted, each run graded against (a)(b)(c) | 8 of 2,458, excepted. The five runs the export names are the same five as f371a8c924, to the ratio: PROS-2016-0203 (a), PROS-2016-0374g (b), PROS-2017-0396g ×2 (c), OCC-9853808e3c0cg (b, traced in the 0396g finding). **The other three are not named by the export and are not graded here.** The book's printed pages were in its worktree, which is gone | **held on count; graded on 5 of 8** |
| 5 | The gate admits | `refuse: false`, 0 unexcepted. Excepted: EPG_HOUSEHOLD 261, PPM_NOT_CREDIT 12, ESTIMATED_RUN 8, ELEC_MONTHLY_YOY 1, CLOSING_REFUND 8. All five are under their own exceptions. The last two are rows these predictions did not name, and both read inside their ceilings | **held** |

The book was promoted at 22:49Z (`python3 -m background.sim_runner --promote
docs/reports/run_output_1e547960dc_20261209T203153Z.json` → `run_complete_20261209T224942Z.md`). The background
worker's sweep offers it to the publisher. The same-period switch stays off.

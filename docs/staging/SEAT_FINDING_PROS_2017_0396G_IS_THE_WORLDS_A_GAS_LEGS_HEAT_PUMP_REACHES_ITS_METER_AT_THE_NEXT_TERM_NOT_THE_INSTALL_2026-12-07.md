**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** metering-and-reads (`docs/market_research/a_gas_meter_points_aq_is_made_from_its_own_reads.md`, read for this, not amended: the company already does what it says)

# PROS-2017-0396g's ESTIMATED_RUN breach is the world's: a gas leg's heat pump reaches its meter at the next term, not the install (2026-12-07)

Step 3 of `the-book-breaches-four-billing-invariants-and-the-publisher-refuses`. The question was whether the
company's estimator re-derives the AQ from its own reads the way the knowledge page says a supplier does,
and whether that is why 0396g was "still estimated on its pre-pump AQ 8 bills after an actual read".

## The company does re-derive it. No company change is made

`company/billing/monthly_bill_assembly.py` (the unread-month branch) bills an unread month from the account's own reads. It uses
`estimate_unread_kwh` over the last three actual-read periods, or, once its reads span `MIN_ADVANCE_DAYS`,
`annualised_advance_kwh` (`company/billing/unread_month_estimate.py`): the read pair nearest a year apart within
182..731 days, divided by the profile weight of the days it covers. That is the page's s1 rule (Xoserve's
AQ is "based on the consumption between two meter readings"), applied to the supplier's own reads. The
registry AQ is held only until the reads span long enough.

## What the reads told it (the page `site/data/customers/PROS-2017-0396g.json`, the 49c49f49f1 book)

| actual read closes | register kWh | advance since the previous actual |
|---|---|---|
| 2018-03-31 | 12,014.2 | 12,014 over Dec 28 - Mar 31 (winter) |
| 2018-09-30 | 16,947.4 | 4,933 over Apr - Sep |
| 2019-01-31 | 24,646.2 | **7,699 over Oct - Jan**, a full heating winter |
| 2019-10-31 | 26,254.6 | 1,608 over Feb - Oct (catch-up -8,601.6) |

At the Feb 2019 bill, the nearest-year read pair (Mar 2018 to Jan 2019) holds 12,632 kWh, almost all
pre-pump heating. Any supplier that estimates from its own reads, or a rolling Xoserve AQ (9-36 months), bills
about 20,000 kWh a year from that pair. **The estimator read its reads correctly. The reads were pre-pump.**

## Why the reads were pre-pump: the world moves gas use at the term boundary

The page's timeline says **"Heat pump installed 2018-04-07"**. The meter's true monthly use (`consumption.monthly`)
keeps a full heating season through Dec 2018 (1,537 / 2,638 / 3,280 kWh in Oct / Nov / Dec). It then drops to
244 kWh in Jan 2019 and stays at 67-392 kWh. **The drop falls exactly on 2019-01-01, the day the
`Fixed (Gas)` term that began 2017-12-28 rolled to `Standard Variable (Gas)`.**

The route, read in code: `simulation/run_phase2b.py` (the gas branch of the term loop, `_gas_mult = ...gas_eac_multiplier_for_date(cid, term_start_str)`) sets the term's world `aq_kwh`
from the multiplier at **term start**. A heat pump fitted mid-term (0.12 from `GAS_HEAT_PUMP_RESIDUAL_FRACTION`) reaches the
meter only at the next term. On 0396g that is 269 days late. This is the lag that the 27 Nov heat-pump finding's P3 wrote down
without naming it as a defect ("gain the 0.12 cut from their first term after the install",
`docs/staging/done/SEAT_FINDING_A_HEAT_PUMP_HOMES_GAS_SETTLES_FLAT_FOREVER_AND_ITS_HEAT_REACHES_NO_METER_2026-11-27.md`).
Physics has no tariff clock: a boiler stops burning on the day it is replaced. Any mid-term change in the gas
multiplier is late in the same way, including EPC-band moves. The census of how many homes it touches has not been run.

## Fixing the world would move the breach, not remove it (prediction, filed before any build)

If the world moved gas use at the install date, the step would land between the Mar 2018 and Sep 2018 reads.
The Apr-Aug 2018 bills are on the registry route, because their reads span less than 182 days, and they
bill the pre-pump AQ: 4,868 kWh against a post-pump level of about 561 kWh for the same months (2019's
true use). That is **r ≈ 8.7**, a breach on an earlier run of the same home. Oct-Dec 2018 would also be
estimated high, from the Dec 2017 to Sep 2018 pair, which is mostly a pre-pump winter.
**Prediction: with the lag fixed, PROS-2017-0396g still breaches ESTIMATED_RUN, on a 2018 run, with r in [5, 12].**
The count at the gate does not fall for this home.

That is not a company defect. A supplier cannot observe a heat pump being fitted (nothing in the change of
supply or settlement flows carries it), so its estimate is wrong from the install until an actual read
pair spans the change. A real supplier carries exactly this. **The breach is the invariant meeting a real
step change between reads.** The exception's reason should name that cause ("use stepped between actual
reads, from an event the supplier cannot observe"). The ceiling should not be raised.

## What this changes

- No company build, and no K8 amendment: the page's rule is already what the code does.
- The world defect (gas multiplier read at term start) is handed on as its own item, knowledge-page first (K8 for
  the world side: when a heat pump displaces gas, and what a dual-fuel home's meters show across the install).
- For the step-2 pair's grader: 0396g is predicted to stay in both arms at r 7.144. The same-period switch
  finds no earlier Feb-Sep advance for it.

## Census and build (2026-12-07, the hand-off `w2-gas-multiplier-moves-at-the-event-not-the-term`)

**Census, on the 49c49f49f1 pages (447 gas legs).** 26 events that can move the gas multiplier fall inside a gas leg's supply: 19 `Insulation upgraded`, 6 `Boiler replaced` and 1 `Heat pump installed` (0396g). That is 5.8% of gas legs. An insulation event moves the multiplier only where the band is above its cap, so 26 is an upper bound on the legs that moved. The **lag per event cannot be read from the pages**, because the term starts are not published there. I tried a proxy, a change in the invoice unit rate. It put 0396g's lag at 24 days against the known 269, because the rate also moves inside a term, so it was dropped. The build makes the lag zero for every event, so no per-event figure is needed to judge it.

**Build.** `run_gas_term` takes `aq_on(day)` and `heating_fraction_on(aq)`. The run loop passes the drawn level × `gas_eac_multiplier_for_date(cid, day)`, and re-reads the heating share from that day's AQ. Knowledge note: `docs/market_research/heat_pumps_and_fabric_measures_2026-10-25.md`, "When a measure reaches the meter". Control: `tests/simulation/test_a_gas_meter_moves_on_the_install_day_not_the_next_term.py`, which goes red on the per-term read at either the settlement or the run-loop wiring.

**The prediction above stands untested.** It needs a book on this code: 0396g still breaches ESTIMATED_RUN, on a 2018 run, with r in [5, 12]. The other 25 events also move, and in the direction their sign says (a −45% insulation step lands earlier, so that home's carbon saving appears from the install). Nothing about the book's totals is predicted here.

## The grading book (2026-12-08, `w2-gas-step-on-the-install-day-graded-on-a-book`)

No book existed on or after ae4fe0cd92. Both running books are older: the d48 same-period pair is at 856758c1e9 and P1's pair is at fefd760fc7. Neither can grade this, because each one bills 0396g on the per-term multiplier. One plain book is queued at ae4fe0cd92 with the policy as committed (job `w2-gas-step-book-ae4fe0cd92`, worktree `/var/tmp/se-w2gas-book/wt`, git-locked). It writes `run_output.json`, `ledger.json` and `inv.json` there, and `book_done.txt` when all three exist. It waits for memory behind the d48 pair.

The grade is fixed now, before the run:
1. **Breach.** `inv.json`'s INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER examples name PROS-2017-0396g on a run that starts in 2018, with r in [5, 12]. Any other outcome refutes the prediction. That covers no breach, a 2019 run, or r outside the range.
2. **Step month.** In the ledger, 0396g's true (metered) gas kWh per month drops from the heating level to the residual between Apr and May 2018, not in Jan 2019.
3. **The 25 other events.** For each mid-supply `Insulation upgraded` / `Boiler replaced`, the month-on-month ratio of true gas kWh to the same month a year earlier should step in the event's month. An insulation event whose band was already at its cap is expected not to step. Count those apart and do not score them as misses.

**2026-12-08, redraw:** w2-gas-multiplier-moves-at-the-event-not-the-term was drawn again after ae4fe0cd92 was already on origin/main. The K8 note, census, build and control all landed in that commit, and the control passes at 3d9fa87e92. Recorded as premise-spent. Grading the prediction is the job of `w2-gas-step-on-the-install-day-graded-on-a-book`; its grading book was queued by 62efd90d0b.

## Prediction before the grade (2026-12-08 03:28 GMT, written before `inv.json` was opened)

The ae4fe0cd92 book finished at 03:26 (`/var/tmp/se-w2gas-book/book_done.txt`). This is written before any of its outputs were read, under step 2 of `the-book-breaches-four-billing-invariants-and-the-publisher-refuses`.

- **INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER: 7, range [5, 9].** 856758c1e9 read 7 with the same-period switch off, and ae4fe0cd92 leaves the switch off. 0396g is predicted to stay in (above). Moving the 26 gas events to their install day can add or remove a run either way, so I predict no net direction.
- **INV_E7_METER_BILLED_ON_TWO_REGISTERS: still 1, OCC-574d893fd92d's 2025-02-11 void stub.** This book predates the E7 zero-use fix (surgical_land pid 1027339 was still in flight when this was written). The void stub comes from occupancy, which the gas change does not touch. If it reads 0, the stub has moved and the fix is untested by this book.

## Graded on the ae4fe0cd92 book (2026-12-08, the publish-wedge draw)

The book finished at 03:26 (`/var/tmp/se-w2gas-book`). Its `inv.json` reads ESTIMATED_RUN as NOT_IN_EXPORT: the row is graded on printed invoices and the driver graded the ledger alone. So rule 1 was graded on pages built from this book's own run and ledger. The worktree was `/var/tmp/se-w2gas-pages/wt` at ae4fe0cd92, running `generate_customer_data` and then `generate_invoice_data`, and the grade is in `inv_printed.json`. Only those two page generators ran. That book's METER_TYPE 176 and MISSED_BILL 2 come from the partial page set and are not read as findings.

1. **Breach: REFUTED.** 0396g breaches on **three** runs: 2018-04 to 2018-08 at r 3.79, 2018-10 to 2018-12 at r 12.024, and 2019-02 to 2019-09 at r 4.171. The prediction was one 2018 run with r in [5, 12]. Neither 2018 run falls inside that range (12.024 misses the top by 0.024), and the 2019 run did not leave. The written prediction was wrong on its form, not just its number: it treated the breach as moving, and it multiplied.
2. **Step month: CONFIRMED by the meter.** Between actual reads the register advanced 1,514 kWh from 2018-03-31 to 2018-09-30 and 862 kWh from 2018-09-30 to 2019-01-31. Before the build it was 7,455 kWh across Oct to Dec 2018 alone. The pump reaches the meter in spring 2018.
3. **The 25 other events: not graded** in this draw.

**ESTIMATED_RUN on the book: 9, against 7 at 856758c1e9.** The two books were graded the same way, on printed pages. The other six runs are identical on both books (OCC-984394008a4bg gas 0.312, PROS-2016-0203 3.126, PROS-2016-0374g 3.146, PROS-2019-0302 3.103, PROS-2019-0302g 0.322, SYN-2016-565 3.06). The whole +2 is 0396g. **The publish wedge consequence:** HEAD carries ae4fe0cd92 and 35f24e2010 (E7). Prediction, filed before any HEAD book: E7 reads 0 and ESTIMATED_RUN reads 9 against the exception's 6, so a HEAD book is still refused, on this row alone.

**Why the 2019 run still breaches.** The company has an actual read on 2019-01-31. `annualised_advance_kwh` then opens the advance on the earlier read whose span is **nearest a year**. That is the Dec 2017 read (about 400 days), not the Mar 2018 read (306 days), so the pre-pump winter of Jan to Mar 2018 is inside the AQ. Whether this is the company's defect or a real supplier's lag turns on one unread rule, UNC TPD Section G's choice of read pair for the rolling AQ: nearest 12 months, or the latest pair of 9 months or more. That is the AQ page's GAP 3. Under nearest-a-year it is a lawful lag. Under the latest qualifying pair it is the company's defect, and switching the pair would predict that the 2019 run leaves (Mar 2018 to Jan 2019 implies about 2,400 kWh over 10 months). The exception is **not** widened while that rule is unread. Reading Section G is the next step, ahead of any re-base.

**The 03:28 pre-registration above, graded on the same printed pages:** ESTIMATED_RUN reads 9. That is inside [5, 9] at its top edge, 2 above the point 7. "No net direction" is refuted: the whole +2 is 0396g, and the other 25 gas events neither add nor remove a run. E7 reads 1, as predicted (the book predates 35f24e2010).

**Correction (same day), beside the claim above.** "The Dec 2017 read" is the **change-of-supply opening read** (27 Dec 2017, register 0). `monthly_bill_assembly` seeds `register_reads` with it, and there is no actual read in Dec 2017. se-seat-executor-07 caught this: from the three actuals alone, the annualised route gives an AQ of 3,199, against the 6,846 kWh billed for Feb-Sep. With the CoS read included, the advance is 14,391 kWh over 400 days, which matches the bill. **UNC TPD G 2.3.7(b)(ii) is now read** (AQ page s7): a Class 3/4 AQ opens on the valid read nearest 365 days back, inside 9-36 months. That is the company's rule, so the 2019 run is a real AQ's lag, cause (c).

**The exception is re-based 6 -> 9** on the ae4fe0cd92 book, with every run read. The two runs new since bd0437e564 are PROS-2019-0302, cause (a): an electrically heated home on PC1 whose gas is cooking only. The other is 0302g, cause (b): a flat gas load under-billed in summer on EUC01B. Graded with the re-based file on this book's printed pages, ESTIMATED_RUN reads excepted. **Prediction for the first book at HEAD, filed before it runs:** ESTIMATED_RUN 9, the same nine runs, and E7 0 (35f24e2010). The domain-invariant gate passes on those two rows. A tenth run, or any of the nine with a changed r that crosses back inside, refutes the count. A breach on a new account refutes the cause claim.

**2026-12-08, the HEAD book is queued (draw `e7-and-gas-step-plain-book-to-the-publisher`).** Both fixes are ancestors of origin/main: 35f24e2010 (E7 zero-use) and ae4fe0cd92 (gas step). The raw-ledger result and the step-2 grade above were already appended by the previous draw, so that part of the ask was spent. One plain book is queued at **9e6de12398**, the first origin commit that also carries the 6 -> 9 re-base. It runs as long job `e7-gas-head-book-9e6de12398` under `/var/tmp/se-headbook-9e6de12398/`, and the same-period switch is off as committed. The driver grades the raw ledger (`inv.json`) and then the **publisher path**: `generate_customer_data` + `generate_invoice_data` from the book's own run, graded with `--printed` (`inv_printed.json`). This time ESTIMATED_RUN is scored in the driver, not afterwards. The prediction is the one filed above, unchanged: ESTIMATED_RUN 9, the same nine runs, excepted; E7 0. The job is waiting for room behind the P1 book pair and EP1's whole-book job. Its artefact is `/var/tmp/se-headbook-9e6de12398/book_done.txt`.

## Rule 3 pre-registered (2026-12-08, draw `w2-gas-step-graded-on-the-ae4fe0cd92-book`, written before any of the 25 events' gas was read)

An earlier tick holding this item wrote a successor, `w2-boiler-replacement-reaches-the-gas-meter`, that cites `SEAT_FINDING_A_REPLACED_BOILER_NEVER_REACHES_THE_GAS_METER_2026-12-08.md`. That file was never landed and exists nowhere on this machine, so its claim is re-derived here from the code. `HouseholdDemandRegister.gas_eac_multiplier_for_date` (`simulation/household_demand.py:179`) returns the heat-pump residual, 1.0, or `epc_consumption_multiplier()`. The last of these reads `epc_rating` and `insulation` only. No branch reads `boiler_age`. The world code under these paths is unchanged between ae4fe0cd92 and this draw's HEAD, so households rebuilt here (`live_drawn_households`) are the book's.

**Measure.** For each mid-supply event on a gas leg, take the ratio of gas kWh after the event to gas kWh in the same calendar days a year earlier, using monthly bills that are actual reads (`read_type` A) on both sides. Do the same for the pre-event months. The step is the ratio of those two (after/before). If the event did nothing, weather alone puts this at about 1.0 ± 0.15.

**Prediction:**
- `boiler_replaced`: **no step** (within 1.0 ± 0.15) for every event. The code omits the effect, so this is a K2 omission and not a world response.
- `insulation_upgraded` where the band is above its cap at the event (E/F/G to PARTIAL, D or worse to FULL): a step to **cap/base ± 0.15**, in the event's month.
- `insulation_upgraded` already at or below its cap: no step. These are counted apart and not scored as misses.
- An event that cannot be graded (no actual-read months on one side, or the leg is not on supply for a full year either side) is counted as **ungradeable** and not forced in either direction.

## Rule 3 graded on the ae4fe0cd92 book (same draw; script `/var/tmp/se-rule3/grade.py`, placebo `/var/tmp/se-rule3/placebo.py`)

**Census on this book: 20 events, not 26.** These are mid-supply `insulation_upgraded` / `boiler_replaced` / `heat_pump_installed` events on a leg with gas bills: 12 insulation, 7 boiler and 1 heat pump (0396g). The 26 came from the 49c49f49f1 pages, a different book, so the two counts do not contradict each other.

**What the world's multiplier does at the install day** (household rebuilt at HEAD; world code unchanged since ae4fe0cd92):
- Boiler: **7 of 7 flat** (m before = m after). The omission is confirmed in the world, not on the meter.
- Insulation, above its cap: **6 move** (023g, 506g, 0191g, 483g D→FULL 1.25→1.0; 031g, 306g E→PARTIAL 1.55→1.25).
- Insulation, already at its cap: **6 flat** (0359g, 433g, 0357g, 0287g at C; 0283g, 0218g D POOR→PARTIAL, which caps at 1.25). Counted apart, as pre-registered.

**The pre-registered meter measure: CANNOT TELL. The prediction's noise model is refuted.** I assumed weather alone gives 1.0 ± 0.15. A placebo of the same statistic on gas legs with no event (958 windows) reads p10 0.745, p50 1.008, p90 1.311, and **40.5% fall outside ± 0.15**. Every predicted step (0.80 for D→FULL, 0.81 for E→PARTIAL) is inside the placebo's p10–p90 band, so this measure cannot resolve one event. Only 8 of the 20 had actual-read months on both sides. Point values, for the record:
- Moving insulation: 483g **0.813** (predicted 0.80); 031g **0.928** (predicted 0.81).
- Capped insulation: 433g 0.805; 0287g 1.039.
- Boiler: 0.71, 0.913, 1.015, 1.169.

433g reads 0.805 with no multiplier change, and that is the placebo's spread showing. Year-on-year gas on one leg moves by about ±25% without any event. That is the scale the ESTIMATED_RUN invariant's r has to clear, and it is worth knowing before any future rule is written against a single leg's year-on-year ratio.

**Disposition.** The step-on-the-install-day wiring is held by `tests/simulation/test_a_gas_meter_moves_on_the_install_day_not_the_next_term.py`, not by this book. The meter cannot grade single events at this noise. A population grade would need about 25+ moving events per arm. The boiler omission is carried by `w2-boiler-replacement-reaches-the-gas-meter` (K8 first, then the build). Its cited finding was never landed by the tick that wrote it, so it is recreated as `SEAT_FINDING_A_REPLACED_BOILER_NEVER_REACHES_THE_GAS_METER_2026-12-08.md`. The cooking-only residual at the population 0.85 HDD share remains open and is not graded here.

## The HEAD-book prediction graded, on the f371a8c924 book (9 Dec, draw `grade-the-f371a8c924-head-book-through-the-publisher`)

The 9e6de12398 book never ran. f371a8c924 carries the same fixes, and its publisher-path grade (own ledger, every panel
fresh) is the grade here. Prediction: "ESTIMATED_RUN 9, the same nine runs, excepted; E7 0."

- **E7 0: held** (0 of 20,737).
- **Count: refuted, inside the exception.** It reads **8**, excepted (`max_breached` 9). Seven of the nine stay:
  PROS-2016-0203 (3.237), PROS-2016-0374g (3.143), 0396g three times (2018-04..08 at 3.596, 2018-10..12 at 11.564,
  2019-02..09 at 3.925), PROS-2019-0302 (3.026) and 0302g (0.322). Two leave. OCC-984394008a4bg is not in this book at
  all, and SYN-2016-565 is in it but reads its own meter through mid-2024.
- **Cause claim: refuted as written** ("a breach on a new account refutes the cause claim"). The new run is
  **OCC-9853808e3c0cg gas, Jul-Aug 2024, r 0.296 below**, an occupier at SYN-2016-294g's MPRN. By shape it is cause
  (b): summer actuals of about 128 kWh a month (Jun and Sep 2024) against summer estimates of 33, a flat
  cooking and hot-water floor under-billed on EUC01B. The account is new and the cause is old. The exception's
  `max_breached` admits it, and its scope line names accounts rather than the cause. A redraw that swaps households
  will refute account-named scopes every time. Keying the row to a cause class (as the closing-refund exception is)
  is the durable form, and that is owed to the row's owner, not done here.
- 0396g's three runs move in r (12.024 → 11.564, 3.79 → 3.596, 4.171 → 3.925), all still outside. None crosses back.

**Severity:** LATENT · **Lane:** E_finance_treasury · **Epoch:** 4 · **Atom:** `E6_a_forward_cash_forecast_per_customer_charges_expected_loss_as_arrears_build`
**Knowledge:** bad-debt-provisioning (`docs/market_research/bad_debt_provisioning.md`, the 2026-11-13 section)

# E6: the 2022 IFRS 9 step graded on the live rows only (2026-12-12)

Follows `SEAT_FINDING_THE_LEDGER_KEEPS_THE_2022_DEBT_ON_LIVE_ACCOUNTS_AND_THE_2018_STOCK_IS_A_CLOSURE_WAVE_2026-12-12.md`.
Read only, one artefact: `/home/rich/synthetic-enterprise/docs/reports/run_output_6fe7827ab2_20261111T140730Z.json`.
No new run. Duplicate check: the live claim `e6-ledger-2022-stock-against-world-truth` is the
previous piece (landed bbf99fb9cb, the finding above); this item is the next piece it named, so it is
different work.

## Pre-registration (written before any live-row charge was computed)

**What is measured.** The live-row charge for year Y = the movement in year-end provision on
`live_pay_on_receipt` + `live_direct_debit` (`company_provision.by_date`, 31 Dec Y less 31 Dec Y-1;
2016 opens from zero, as the validator does), plus write-offs on those rows in Y. Divided by the
year's revenue (`management_accounts[Y].income_statement.revenue_gbp`), the same denominator the
validator uses, so the rate is "live-row charge per pound billed", not a share of live-row revenue.

**Live-row write-offs are zero by construction, not by measurement.** The company posts write-offs
by two routes only: `arrears_engine.closed_balance_write_offs` (an account whose final bill is old,
which is the final-bill row) and the desk's statute-barred write-off (six years; no 2016+ debt can
reach it before 2022). So the measured quantity is the live-row stock movement alone.

**Known bias, stated before the answer.** A live account that closes moves its debt to the final-bill
row, and the live-row movement reads that migration as a release. The 2016-19 base is the closure
wave, so the base is depressed by migration more than 2022 is. This reading is biased TOWARDS the
2022 step passing (against our thesis that the provision sees 2022). The bracket is therefore
[live-row reading, full validator charge]: the true live-origin charge lies between them.

**Tests.**
- T1 (primary): live-row charge rate 2022 > pooled 2016-19 live-row rate. The same shape as
  `test_live_run_output_ifrs9_charge_steps_up_in_2022_itself`, on the live rows.
- T2 (stops the opening fill counting as credit): 2022 > pooled 2017-19 live-row rate.
- T3 (the year itself): 2022 > every single 2017-19 year's live-row rate.

**Predictions.** T1 PASS, ratio 2022/base above 2 (the live POR provision moves 876 -> 2,621 over
2022, +GBP 1,745; DD carries 0%). T2 PASS. T3 PASS, less sure (one 2017-19 year could carry a
live-stock fill of similar size). If T1 fails, the earlier finding's point 3 ("the live rows'
response ... would pass") was wrong and is corrected there.

*(The section above was hashed before the measurement: sha256 of the file at that point,
`7d0874af1fd3fb0e86878b9a66c994a09321cbe4d7d21af4cde3d89feb2d9bc8`.)*

## Result

| Year | Revenue GBP | Live-row stock, 31 Dec | Live-row charge | % of revenue | Full validator charge % | Final-bill stock | Written off in year |
|---|---|---|---|---|---|---|---|
| 2016 | 157,766 | 492 | 492 | 0.312 | 0.338 | 41 | 0 |
| 2017 | 319,201 | 1,558 | 1,066 | 0.334 | 1.125 | 2,520 | 46 |
| 2018 | 316,525 | 2,461 | 903 | 0.285 | 2.855 | 7,321 | 3,332 |
| 2019 | 282,479 | 3,225 | 763 | 0.270 | 2.052 | 3,792 | 8,563 |
| 2020 | 235,869 | 1,215 | -2,009 | -0.852 | 1.360 | 2,689 | 6,320 |
| 2021 | 240,189 | 876 | -340 | -0.141 | 0.179 | 382 | 3,076 |
| **2022** | 430,644 | 2,621 | **1,746** | **0.405** | 0.489 | 305 | 436 |
| 2023 | 616,042 | 3,660 | 1,039 | 0.169 | 0.830 | 3,665 | 713 |
| 2024 | 384,472 | 3,139 | -521 | -0.135 | 0.205 | 788 | 4,187 |

- **T1 PASS:** 2022 0.405% against a pooled 2016-19 live-row base of 0.300%, x1.35.
- **T2 PASS:** against 2017-19, 0.298%, x1.36. The opening fill does not carry the base: the live
  rows filled at about the same rate every year from 2016 to 2019.
- **T3 PASS:** 2022 is above each of 2017 (0.334), 2018 (0.285) and 2019 (0.270).
- **Prediction on size wrong.** I predicted above x2. It is x1.35. The GBP movement (+1,746) is about
  twice the 2017-19 annual fill, as expected, but 2022 revenue is 1.8x 2021's, and I left the
  denominator out of the prediction. Kept here beside the result.
- The full validator charge, for comparison, is 0.489% against 1.762%: x0.28, the strict xfail.

## What it means, and what it does not

1. **On the live rows the provision steps up in 2022 itself.** The step the strict xfail looks for
   is present where the 2022 debt is. The xfail fails because its base is the 2017-20 closure wave
   on the final-bill row, which this book's live accounts never reproduce in 2022.
2. **This reading is biased towards passing, as pre-registered.** A closing account's live provision
   moves to the final-bill row and reads here as a release. 2017-19 had 34-43 move-outs a year, so
   its base is depressed more than 2022's. The true live-origin step lies between this reading
   (x1.35) and the full charge (x0.28). The migration is not in `by_date` (no row-to-row flow), so
   the bracket cannot be narrowed from this artefact. GAP.
3. **The level is still about a fifth of the record.** The real 2022 charge was 2.1% of UK supply
   revenue and 1.2% in 2019 (x1.75); the live rows read 0.41% and x1.35. Both legs (level and size of
   step) sit below the record. This does not retire the W2_38 dependency.
4. **The strict xfail stays as it is.** It compares the full 2022 charge with a 2016-19 base that is
   75% final-bill debt at end-2018. That is a legitimate control on the whole book (Centrica's own
   charge covers both live and final), and moving it to the live rows would turn it green on a reading
   known to be biased towards green. Its comment now names the base it compares with.

**Disposition:** closed for this piece. E6's 2022 leg is "present on the live rows, x1.35, upward
biased; absent on the whole book against a closure-wave base". The next measurable question is the
migration flow (live -> final-bill provision at closure), which needs a row-flow read from the ledger
and is not in this book's output.

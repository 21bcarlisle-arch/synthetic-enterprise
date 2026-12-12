**Severity:** LATENT · **Lane:** E_finance_treasury · **Epoch:** 4 · **Atom:** `E6_a_forward_cash_forecast_per_customer_charges_expected_loss_as_arrears_build`
**Knowledge:** bad-debt-provisioning (`docs/market_research/bad_debt_provisioning.md`, the 2026-11-13 section, corrected beside the claim)

# The ledger keeps the 2022 debt on live accounts; the 2018 stock is a closure wave (2026-12-12)

E6's first question (5478f2f6cc): on the 6fe7827ab2 book, the end-2022 provision stock is GBP 2,926
against GBP 9,783 at end-2018, while world truth shows the 2022 balance per behind account rising
x2.55. Where does the debt leave between the world and the provision? Options named: write-off
timing, closure, final-bill carry, or the provision's own matrix.

**Answer: it does not leave.** The ledger holds the 2022 debt. The provision reads it at lower rates
because the debt is on live accounts that never close. The 2018 stock was high because a closure wave
carried debt into the final-bill row.

No pre-registration was filed. This is a read of one existing artefact
(`/home/rich/synthetic-enterprise/docs/reports/run_output_6fe7827ab2_20261111T140730Z.json`:
`company_provision.by_date` and `collections_journeys`). No new run.

## The stock, row by row (year ends, GBP)

| 31 Dec | Receivable | Stock | Final-bill accts / recv / prov | POR accts / recv / prov | DD accts / recv (prov 0) | Written off in year |
|---|---|---|---|---|---|---|
| 2018 | 23,737 | 9,783 | 45 / 8,387 / **7,321** | 61 / 9,225 / 2,461 | 69 / 5,557 | 3,332 |
| 2021 | 8,798 | 1,258 | 7 / 436 / 382 | 37 / 5,369 / 876 | 24 / 2,397 | 3,076 |
| **2022** | **27,926** | 2,926 | 4 / 347 / **305** | 80 / 15,738 / 2,621 | 69 / 10,806 | 436 |
| 2023 | 26,345 | 7,325 | 8 / 4,187 / 3,665 | 58 / 17,862 / 3,660 | 22 / 2,943 | 713 |

The rates do not move. Pay on receipt is 4.5% under 30 days, 15.1% at 30-90 days and 50.3% beyond 90
days, at every date. Final bill is 88% beyond 90 days. So the matrix is not where the debt goes: the
stock is receivable composition times fixed rates.

- **The end-2022 receivable is the highest year end in the run.** It is 3.2x end-2021. The live
  pay-on-receipt provision trebles from end-2021 (876 to 2,621). The provision does see the 2022 build.
- **2018's stock is 75% final-bill debt** (7,321 of 9,783, on 45 closed accounts). 2017 to 2020 wrote
  off GBP 18,261, and 2022 wrote off 436. The 2016-19 base the E6 test compares 2022 with is therefore
  a closure-and-write-off wave, not a live-arrears level.
- **The 2022 debt is young at year end.** 53% of pay-on-receipt receivable is 30-90 days (15.1%). Live
  DD holds GBP 10,806 of scheme debit at 0%.

## The journeys: 2018 debt closed and was written off; 2022 debt stays live

| Journeys opened in | n | Cured (GBP peak overdue) | Written off | Never exit by book end |
|---|---|---|---|---|
| 2018 | 158 | 105 (10,581) | **48 (7,322)**, median 337 days to write-off | 5 (3,239) |
| 2022 | 82 | 68 (11,909) | **6 (1,119)** | **8 (8,806)** |

The 48 written-off 2018 journeys peak at GBP 7,322. That matches the end-2018 final-bill provision.

**One account traced: ACC-SYN-2016-380** (residential, pay on receipt). Its journey opens on
2022-05-19 at GBP 110. It reaches GBP 428 by September, and a prepayment meter is offered by consent
(SLC 28.22) and not taken. It reaches GBP 1,686 on 2022-10-15 and GBP 970 in January 2023, at 110 days
overdue. It then runs a repayment plan re-offer every month or two until 2025-04-19, at GBP 900 to
2,280 and up to 248 days overdue. It never closes and is never written off, so it is never in the
final-bill row. Its oldest unpaid bill is about 95 days old at end-2022, so most of its balance sits in
the live rows at 4.5-15.1%, and the rest at 50.3%. It is never read at the final-bill row's 88%. Its
per-invoice ageing was not read from the ledger here.

## What this changes for E6

1. **The 13 Nov page sentence "the world's book carries less 2022 debt than its 2018 debt" was
   wrong.** It is corrected beside the claim on `bad_debt_provisioning.md`.
2. **The 2022 leg's failure is partly the base, not 2022.** The strict-xfail
   `test_live_run_output_ifrs9_charge_steps_up_in_2022_itself` grades 2022's charge against a 2016-19
   base made of a closure wave. That wave was 34-43 move-outs a year, against 20 in 2022. Any provision
   compared with that base has to beat a closure wave with live debt. No published source says a
   supplier's 2022 charge share should exceed its own pre-crisis closure write-offs. The record says it
   rose against the market's pre-crisis level. Whether this cast's closure wave is the world's (W2) or
   the cast's is not established (GAP).
3. **The live rows' response is measurable and would pass.** Live pay-on-receipt provision is x3.0
   from end-2021 to end-2022. A charge restricted to live rows needs no new run to grade. It is the
   honest next reading, and it must be pre-registered first.
4. **The question of scale is not closed.** The book and the 20 Oct captures are different casts, so
   no single account can be followed from world truth into this ledger. The x2.55 world index and the
   ledger's per-account figure (POR receivable per POR account: 145 at end-2021, 197 at end-2022) are
   not a like-for-like ratio. They are printed side by side, not divided.

**Disposition:** open. The premise ("the ledger loses the 2022 debt") is refuted. E6's next piece is
to pre-register and grade the 2022 step on the live rows, and to say on the page which base the test
compares with.

**Re-draw, 2026-12-12 (later):** `e6-ledger-2022-stock-against-world-truth` was drawn again with
this finding's own question. It is spent. This file answers it (bbf99fb9cb), and the next piece named
above was graded in 24e4e0e631 (`SEAT_FINDING_E6_THE_2022_STEP_GRADED_ON_THE_LIVE_ROWS_2026-12-12.md`).
The world-to-ledger trace for a single account is still not possible: point 4 holds, because the book
and the 20 Oct captures are different casts. Nothing was run.

**Third draw, 2026-12-12:** drawn again, because the two re-draws above recorded it as spent but
never dropped the continuation, so it stayed LIVE. It has now been dropped with
`seat_continuation --drop e6-ledger-2022-stock-against-world-truth`. It is retired under the
09:20 orientation. An orienting seat should not name it again: E6's open remainder is under W2_38.

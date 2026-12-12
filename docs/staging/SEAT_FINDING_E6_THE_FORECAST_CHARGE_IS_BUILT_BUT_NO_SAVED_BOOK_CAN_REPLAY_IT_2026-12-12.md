**Severity:** LATENT · **Lane:** E_finance_treasury · **Epoch:** 4 · **Atom:** `E6_a_forward_cash_forecast_per_customer_charges_expected_loss_as_arrears_build`
**Knowledge:** bad-debt-provisioning (`docs/market_research/bad_debt_provisioning.md`, "Booking the forecast as the charge, behind a switch", 2026-12-12)

# E6: the forecast can now be the booked charge (switch off), but no saved book can replay it (2026-12-12)

Claim `e6-forecast-provision-books-the-charge-behind-a-switch`. Premise re-measured at draw: the three
cited commits (5478f2f6c, bbf99fb9c, 24e4e0e63) are on origin, and none of them made the forecast the
booked charge -- the four named files were unchanged and held no such switch. Not spent.

## What landed

- `bad_debt_provision.FORECAST_PROVISION_CHARGE` (False) and `with_forecast_provision`: with the switch
  on, `PaymentObservationConsumer.provision_stock` books the forecast's per-account expected loss
  (`cash_forecast_provision.book_provision`, early warning off) as `provision_gbp`, the aged band kept
  beside it. The run's charge (movement + write-offs - recoveries) follows. Off: byte-identical.
- Controls in `tests/company/finance/test_the_provision_charges_expected_loss_as_arrears_build.py`:
  off is today's stock byte for byte and on moves it (one partition test); with it on, the build
  quarter books more than the aged band in that quarter at three step positions (stepped book, stop 27:
  GBP 1,154.68 against 374.28); a book the forecast cannot read yet books None, not 0.00.
- Mutations run by hand: the reader ignoring the switch reds the partition and the build-quarter legs;
  `with_forecast_provision` returning the aged stock reds both; dropping the None rule reds the third
  (it read GBP 0.00 with GBP 1,320 owing, which is what the probe first printed).

## What could not be done this turn, and why

**No saved book can replay the forecast at quarter ends.** The only pickled company ledger,
`/var/tmp/writeoff/r4/out/book_61109.pkl` (seed 61109, run at 751184c75), holds the `LedgerBook` alone.
The forecast learns `P(pay / miss / close | method, missed state)` and must ask the company's method
register for every account at every month it learns from; the run answers that live through
`LiveSimInterface().get_payment_method` (`run_phase2b._book_method_of`), and nothing saves it. Run
outputs hold provision stocks, not ledgers. Approximating the register (e.g. reading DD off payment
timing) was refused: the item says do not approximate, and the method is exactly what the forecast
conditions on.

**Queued instead:** one run, r4's recipe, at the landing that carries this switch, read by
`/var/tmp/e6fc/member_e6.py` (both stocks at every quarter end after the run's write-off sweep, plus the
ledger pickle AND every method-register answer the reads asked for, so the book replays from then on).
Graded by `/var/tmp/e6fc/grade.py` against the pre-registration filed first:
`docs/staging/records/SEAT_PREREG_E6_THE_FORECAST_CHARGE_AGAINST_THE_AGED_BAND_QUARTERLY_2021_23_2026-12-12.md`.
The grade is a continuation that waits on `/var/tmp/e6fc/out/quarterly_61109.json`.

## GAP named on the knowledge page

`crisis_bad_debt_validator` reads a None stock as 0.0 (`charged`). With the switch on, a year-end the
forecast cannot read would publish a charge built on a zero. Harmless while the switch is off; must be
fixed before it is flipped for any run.

## E6's level

Stays L1, with that reason on the map row: the switch is built and tested, but the quarterly grade is
the L2 evidence and it waits on the queued run.

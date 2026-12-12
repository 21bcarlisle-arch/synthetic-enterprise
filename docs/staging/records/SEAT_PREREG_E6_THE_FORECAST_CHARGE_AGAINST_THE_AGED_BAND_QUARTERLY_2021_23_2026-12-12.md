**Severity:** RECORDED · **Lane:** E_finance_treasury · **Atom:** `E6_a_forward_cash_forecast_per_customer_charges_expected_loss_as_arrears_build`
**Knowledge:** bad-debt-provisioning (`docs/market_research/bad_debt_provisioning.md`, "Booking the forecast as the charge", 2026-12-12)

# Pre-registration: in which quarter of 2021-23 does each charge first rise, and by how much (2026-12-12)

Filed before either charge has been computed on any run's book. Claim
`e6-forecast-provision-books-the-charge-behind-a-switch`.

## What is measured

**The charge** for quarter q, per method: the movement in the booked stock `provision_gbp` from the
previous quarter end, plus write-offs to date less recoveries to date over the same quarter (the
`ifrs9_charge` basis of `crisis_bad_debt_validator`, read quarterly). Aged band = the run's stock with
`FORECAST_PROVISION_CHARGE` off (`default_belief.provision_stock`, today's). Forecast = the same read
with it on (`bad_debt_provision.with_forecast_provision`: `cash_forecast_provision.book_provision`,
early warning off). None where the stock is None: "cannot tell", never 0.

**The rate** = charge / GBP billed in the quarter (BILL_DEBIT valued in it). Per pound billed, because
the book grows and 2022 bills are larger; a GBP comparison would read growth as a rise.

**The base** = the pooled 2016-19 rate (sum of charges / sum billed) over the quarters where BOTH
methods are rated, so the two bases cover the same money.

**First rise** = the first quarter of 2021Q1-2023Q4 whose rate is above 1.5x its own base. **Peak** =
the quarter of 2021-23 with the largest ratio. Also read: the arrears build quarter (largest rise in
receivable unpaid > 30 days, 2021-23), and the 2021-23 quarters each method cannot rate.

## The book

No saved book can replay the forecast: `/var/tmp/writeoff/r4/out/book_61109.pkl` (seed 61109, run at
751184c75) holds the ledger only, and the forecast needs the company's method register at every date
it learns from (`_book_method_of` asks the world's interface live, in-process). No run output holds a
ledger. So one run is queued: seed 61109, all_wins, 12 founders (r4's recipe, so the aged band reads
beside `RUN_61109` in the test file), at the landing that carries the switch, switch OFF for the run;
both stocks read post-run at every quarter end after the run's own write-off sweep. Harness and
grader (sha256 prefix):

```
272995b77b855f58  /var/tmp/e6fc/member_e6.py
b36d1642e610ec11  /var/tmp/e6fc/grade.py
```

## Predictions

| | first rise (> 1.5x base) | ratio there | peak quarter | peak ratio |
|---|---|---|---|---|
| aged band | 2021Q2 | ~2x (1.5-3) | 2022Q4 | ~4x (2.5-8) |
| forecast | 2021Q2 (no later than the aged band) | ~2x | 2022Q4 | above the aged band's peak ratio |

Reasoning. The first crossing is likely noise on a small book (r4's published stock rose GBP 51 in
2021Q2 against a 2017-19 average near GBP 12 a quarter), so I expect both methods to cross together,
and early. The real test is the peak: in r4 the arrears build is 2022Q4 (GBP 769 -> 1,668), and the
forecast prices a missed month the month it is missed on the bigger bill, where the aged band charges
1-5% until the money ages past 90 days. So the forecast's peak ratio should exceed the aged band's
(confidence ~55%).

**Rivals, named before the answer.** (a) The forecast cures as fast as it charges (on the stepped test
book it released GBP 422 and 1,390 in the two quarters after the step), so its 2022Q4 jump may be
offset inside the same quarter by accounts that resumed paying, and its peak ratio may be lower than
the band's. (b) The forecast base is already higher (about 1.7x the band's per pound billed on the
stepped book), which shrinks its ratio even when its GBP rise is larger. (c) In the crisis quarters a
missed state the book has never resolved makes the forecast None: then the peak is "cannot tell", not
a fail, and the finding says which quarters.

**What would change what we do.** Forecast peak ratio > aged band's, in the arrears build quarter: E6
can go to L2 on this book and the switch is a candidate to flip (a separate decision, the director's
DecisionPolicy). Lower: the forecast does not see 2022 sooner on this book, and the switch stays off
with that reason on the map row.

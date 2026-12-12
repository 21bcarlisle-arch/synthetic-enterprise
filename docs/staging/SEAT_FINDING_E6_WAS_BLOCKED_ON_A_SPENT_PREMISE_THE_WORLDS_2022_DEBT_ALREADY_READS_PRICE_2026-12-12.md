**Severity:** LATENT · **Lane:** E_finance_treasury · **Epoch:** 4 · **Atom:** `E6_a_forward_cash_forecast_per_customer_charges_expected_loss_as_arrears_build`
**Knowledge:** debt-and-collections (`docs/market_research/debt_and_collections.md`, "The crisis shape, on the world's truth (2026-11-30)")

# E6 was blocked on a spent premise: the world's 2022 debt already reads price (2026-12-12)

E6's block_reason (from f3d88c1fe5, 13 Nov) said "the world's payment draw has no price input". That
has been false since 768f41ed14 (20 Oct): `BUDGET_DECIDES_PAYMENT` and `ENERGY_SHARES_THE_SHORTFALL`
default True, so each bill's amount, which carries the price, is weighed against the household's
budget before it is paid.

## The reading

No new run. `python3 -m tools.grade_world_debt_against_ofgem shape` on the two 20 Oct captures to
2024-12-31 that ran with exactly the switches 768f41ed14 made default
(`/var/tmp/budgetpay/world5_on_shared_shortfall.json`, default dice;
`/var/tmp/budgetpay/seed2_shared.json`, dice seed 2; one cast, 346 electricity accounts). The
switches-off arm (`seed2_off.json`) is shown beside it as the one-variable contrast.

| Q4 | Budget on: behind | GBP per behind | GBP index [95%] | Ofgem GBP index | Verdict | Budget off: GBP per behind, index |
|---|---|---|---|---|---|---|
| 2019 | 6.6% | 81 | 1.00 | 1.00 (GBP 553) | base | 74, 1.00 |
| 2021 | 8.2% | 100 | 1.24 [0.92-1.72] | 1.15 | MET | 100, 1.35 |
| 2022 | 10.2% | 205 | 2.55 [1.22-4.93] | 1.38 (GBP 764) | **MET** | 94, 1.27 |
| 2023 | 10.4% | 366 | 4.54 [1.91-9.25] | 1.87 (GBP 1,035) | NOT MET, HIGH | 179, 2.42 |
| 2024 | 10.4% | 178 | 2.20 [1.28-3.82] | 2.21 | MET | 119, 1.61 |

With the switches on, the 2022 balance per behind account is GBP 205, and with them off it is GBP 94. So
price does reach the world's 2022 debt, and the 2022 index sits inside Ofgem's band. E6 is unblocked.

## What remains, and where it belongs

- **Level.** The world's balance is about 7x below Ofgem's: GBP 81 against 553 at 2019, and 205
  against 764 at 2022. It is a lower bound (spell bills only), and it is W2_38's gap, not E6's.
- **2023 runs high** on the index (x4.54 against 1.87). That is also W2_38's.
- **The captures are the 20 Oct world.** They predate later commits to the payment world. The HEAD
  capture that 84d1ffc73c handed on is still owed to W2_38, and it may move these numbers.
- The 6fe7827ab2 book's end-2022 matrix stock (GBP 2,926 against GBP 9,783 at end-2018, f3d88c1fe5)
  is the company ledger, not world truth. This reading does not explain it. It is E6's own first
  question now: does the provision see the world's 2022 build, or does the ledger lose it?

Reverse: restore E6's `blocked_on` and `block_reason` from git history.

**Re-drawn and spent (2026-12-12, later).** `e6-block-restated-on-a-live-reading` was drawn again after
5478f2f6cc landed. I re-checked it on origin/main 069fc85c79. E6 has no `blocked_on` or `block_reason`,
and its `depends_on` note carries the measured number. The successor `e6-ledger-2022-stock-against-world-truth`
went on to answer the first question (bbf99fb9cb, 24e4e0e631). Nothing was re-run. The claim is released.

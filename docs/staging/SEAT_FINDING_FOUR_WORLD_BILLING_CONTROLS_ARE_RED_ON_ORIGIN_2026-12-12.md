**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** unassigned · **Atom:** `unminted`

# Four world/billing controls are red on origin `a3474d71aa`, and none of them is filed

The EP4 A worker tick found these in a wide run (every test file that names `collections_journey`,
`meter_recover` or `LivePaymentTriad`). It reran them on a clean detached worktree at `a3474d71aa`, the parent of
`ea5c54bce`, and the four red identically on the parent and on `ea5c54bce`, so the EP4 A change did not cause
them. Each run took about 24 minutes. The fifth red in the same run has its own finding:
`SEAT_FINDING_NO_JOURNEY_OPENS_ON_A_CLOSING_STATEMENT_IN_THE_2016_RUN_2026-12-12.md`.

| Test | What it read |
|---|---|
| `tests/simulation/test_the_company_ledger_bills_the_months_revenue.py::test_the_ledger_is_billed_the_runs_own_revenue_to_the_pound` | ledger 169,371.12 against the run's revenue 153,628.56 (±1); the ledger bills GBP 15,742.56, 10.2%, more |
| `...::test_a_customer_is_billed_once_a_month_even_when_a_renewal_splits_it` | 3,783 bills against 3,769 customer-months: 14 extra |
| `tests/simulation/test_a_vacated_home_stands_void_for_its_tenure.py::test_a_void_day_carries_the_standing_charge_and_no_energy` | OCC-b82957c68a7f, 2016-10-30 SP50: 0.19446 against 0.2025625 |
| `tests/simulation/test_a_dual_fuel_household_is_one_account_across_both_fuels.py::test_every_route_this_file_asserts_on_is_taken` | `offset_fuels` is `{'gas'}`, and the control needs electricity too, so the electricity offset route is no longer taken |

**One cause or several: I cannot yet say.** The first two together say the ledger bills more than the run earned,
in more bills than there are customer-months. That fits a duplicated bill at a renewal split, which is what the
second test is named for. The 10.2% gap is far too large for 14 bills at about GBP 40 each, so that cause cannot
be the whole of it. Before choosing, read which commit turned them red: the last commit to each test's subject
since it was last green.

Done: each red is attributed to a commit, and each is either fixed or re-keyed to the property, never to today's
number.

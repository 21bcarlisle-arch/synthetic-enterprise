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

## Attribution, 2026-12-12 (worked at origin `833a16b452`, each run in a detached worktree)

Each run took 4 to 9 minutes, not 24. They are four separate causes, and none of them is a ledger
that bills more than the run earned.

**1. The ledger is 10.2% over revenue: ec079776de (28 Oct).** The test passes at its parent
`043e39f4ad` and fails at origin. ec079776de deliberately changed what the desk is posted: from the
month's settled revenue (true kWh, before VAT) to the bill the supplier issued, as the engine asks
the payer for it (`payer_ask_gbp`). This control still summed the posted amounts against revenue,
so it compared two different quantities. An instrumented run at origin (report end 2017-02-28):

- per leg-month, posted/revenue has a median of 1.050 (that is VAT), with p10 0.90 and p90 1.33 (the
  billed reads against the true ones);
- no month is posted without revenue, and no month with revenue goes unposted;
- the occupier's EBSS credit term is GBP 0.00 in this window.

So the GBP 15,742.56 is the gap between what the bills state and what the run settled. It is not
over-billing. **Re-keyed to the property:** the ledger equals the asks on the issued bills,
`_asked_on_the_published_bills` (shared with the vacated-home file), to the pound, and every bill
with something to ask is on it. The defect it names, the first half-hour posted as the month, still
misses that total by almost all of it. (An uncommitted hunk in the shared tree had added
`occupier_scheme_credit_gbp` to the revenue side. It was zero here and could not have closed the
gap; the re-key supersedes it.)

**2. 14 more bills than customer-months: not duplicates, and they explain none of the GBP 15.7k.**
Keyed by the month billed there are 3,783 bills for 3,783 customer-months and no repeats. The test
keyed bills by the month they fall DUE. Since 9ad5af9a75 (28 Oct; due dates from `bill_due_date`),
14 legs have a monthly bill and their closing bill falling due in the same calendar month. For
example, SYN-2016-028's December bill is due 2017-02-03 and its January closing bill is due
2017-02-09. The test was already red at `043e39f4ad`, the first commit after 9ad5af9a75 that I ran.
**Re-keyed:** posts are keyed on `bill_month`, and every settled customer-month must be billed exactly
once. The sibling file had already made the same change ("two bills of one leg can fall due in one
month").

**3. The void day reads 0.19446 against 0.2025625: c99ccf8927 (2 Dec).** The ratio is exactly 50/48.
That commit settles each clock-change day on its own 46 or 50 periods and prorates the void day's
standing charge over the day's periods (`/ periods_on(day)`). The 2016-10-30 row folds all 50
periods and correctly carries one day's charge. The test still multiplied by `folded / 48`, so the
code is right and the test was stale. **Fixed in the test:** it now uses `/ periods_on(day)`.

**4. The dual-fuel route control (`offset_fuels == {'gas'}`): two breaks, not one. Still open.**
The control passes at `a189c2824f`, `5fef4cef8c`, `81010590b5` and `66911e6380` (27 Nov 03:01). It
fails at `24ea45b355`, `802a18f42e` and `825c24de74`, but there `offset_fuels` IS
`{'electricity', 'gas'}`, and every leg the assertion message prints is non-empty. So the leg that
failed then is the one it does not print, `_gas_ended_at_a_move_to_no_gas`, and it went empty between
`66911e6380` and `24ea45b355`. The electricity offset was lost later, before origin `833a16b452`.

All 11 tests in the ledger file and the vacated-home file pass on origin with the re-keys.

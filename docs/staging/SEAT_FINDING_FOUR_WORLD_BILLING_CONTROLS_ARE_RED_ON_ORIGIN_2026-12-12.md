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

**4. The dual-fuel route control (`offset_fuels == {'gas'}`): 311939bb7e (27 Nov), a smaller book.
Not a billing defect.** The control passes at `a189c2824f`, `5fef4cef8c`, `81010590b5` and
`66911e6380`, and fails at `24ea45b355`, `802a18f42e`, `825c24de74` and origin. A probe of every leg
of the control at each side of the break:

| | dual households | electricity credit on a dual leg | gas credit on a dual leg | gas ended at a move to no gas |
|---|---:|---:|---:|---:|
| `dbab535367` (parent) | 323 | 2 | 63 | 2 |
| `311939bb7e` | 200 | 1 | 28 | **0** |
| origin `833a16b452` | 205 | **0** | 45 | 1 |

311939bb7e put production back to 400 supply points (SETTLEMENT_CUSTOMER_YEAR_BUDGET 5,000) under
the director's 20 Oct stop rule. Two of the routes the control demands were 1-in-160 events on the
larger book. At that commit the move-to-no-gas leg went empty; it is the one leg the assertion
message does not print, which is why the first reading said "offset_fuels" when it did not. Later
draw churn brought that leg back and emptied the electricity credit. I did not bisect that churn:
it is a 0-or-1 count on a 1-in-200 draw.

**Re-keyed:** the whole-run control now asks for the credit route on at least one fuel.
Each fuel's own route is built in `tests/simulation/test_a_dual_households_credit_waits_on_its_own_fuel.py`
(one household, a credit on one fuel, its next bill on each). Mutation-proven: sending a credit
bill's amount to the other fuel's pool reds both fuels. **Left as a risk, not fixed:** the
move-to-no-gas leg is still a 1-in-200 draw (one household at origin), so this control can go red
again on draw churn alone. The same constructed treatment is the remedy if it does.

*Mutation re-run, 2026-12-12 (later tick, detached worktrees at origin `276c693cb6`).* Two mutations
fail both fuels: posting a credit bill into the other fuel's pool (`arrears_engine.py` ~l.1525), and
drawing a paid bill's credit from the other fuel's pool (~l.1540). A third does NOT fail the test:
drawing from the other fuel's pool in `_net`. That one is a missing test, not an equivalence. `_net`
is the route where a credit arrives while a bill on that fuel is still outstanding, and this
constructed walk has no debt. It is outside what this control claims, and it is left unguarded here.

All 11 tests in the ledger file and the vacated-home file pass on origin with the re-keys.

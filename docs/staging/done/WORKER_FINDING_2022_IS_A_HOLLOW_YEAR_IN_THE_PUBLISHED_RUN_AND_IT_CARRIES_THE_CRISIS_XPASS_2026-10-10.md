**Severity:** LATENT · **Lane:** H_harness · **Epoch:** 4 · **Atom:** `C_supply_start_consumer_routing`

# 2022 is a hollow year in the published run, and that hollow is what turns the crisis xfail into a pass

**Fate (2026-10-15):** ATOM -- folds into `C_supply_start_consumer_routing` (re-pointed 2026-10-15; an ATOM fate names its atom).
**Fate (2026-10-12, clear-the-decks):** ATOM -- find where years[y].bad_debt_gbp mis-keys the year (2022 write-offs booked to 2021), which makes the crisis-step-up xfail spuriously XPASS (P2)

Found while working the head-red register (2026-10-10). Re-run at `origin/main` 6a7a35721 in a
clean worktree, 6 of the register's 48 rows are still red. Two of them point at the same year.

## The two reds

1. `tests/company/compliance/test_crisis_bad_debt_validator.py::test_live_run_output_shows_crisis_step_up_headline`
   is `xfail(strict=True)` with the reason "no real 2021-22 crisis step-up until the affordability
   cluster is built". It now **XPASSES**: step-up x10.49 (crisis 4.997% against pre-crisis 0.477%).
2. `tests/saas/reporting/test_a_churned_account_has_a_departure_record.py::test_every_year_the_published_run_reports_appears_in_its_lifecycle_record`:
   "the run reports 10 years and its lifecycle record covers 9: ['2022']".

Both read the committed `docs/reports/run_output_latest.json` (a88fb2436, run git=998814330,
2026-10-05).

## What the year looks like

| year | active accounts | bills | revenue GBP | bad debt GBP | renewed | churned |
|---|---:|---:|---:|---:|---:|---:|
| 2020 | | | 39,921 | 501.2 | 20 | 2 |
| 2021 | 82 | 885 | 47,248 | **6,601.8 (13.97%)** | 13 | 3 |
| 2022 | 73 | 874 | 84,860 | **-6.4e-14** | **0** | **0** |
| 2023 | 75 | 893 | 117,559 | 189.4 | 6 | 0 |

The step-up "passes" because the 2021-22 rate is (6,601.8 + 0) / (47,248 + 84,860). That rests on
one year at 14%, and 2021's write-offs land before the cap rise of April 2022 that drove real
domestic debt. 2022 shows no bad debt and no lifecycle event at all, across 73 accounts and 874
bills. The bad debt is a float residue, not a zero: something was written off in 2022 and exactly
reversed.

**This XPASS must not be read as the affordability cluster's result**, and the strict marker should
not be removed on its strength. Its reason text names exactly this shape ("do NOT satisfy this by
tuning a bad-debt parameter").

## End-to-end check: explanations the evidence allows, ranked

1. **The run lost 2022's lifecycle and arrears flow.** One defect would explain both reds: the
   empty event list, and a write-off netted exactly to zero. Evidence for: two independent
   artefacts show the same hollow year. Evidence against: none yet.
2. **The world is right and 2022 really had no decisions.** Real switching collapsed in 2022 and
   fixed deals were withdrawn, so a book of SVT rollers could show no "renewed" event. That cannot
   explain zero bad debt in the year domestic arrears rose most, so it can account for the
   lifecycle red only.
3. **2021's 14% is itself a timing artefact.** A write-off dated at the arrears case's open, not at
   its close, would pull 2022's debt into 2021. Testable by dating the 2021 write-off cases.

**I cannot yet say** which holds. The one-variable test is to read the 2021 write-off cases'
`opened_date` and `WRITTEN_OFF` dates and the 2022 renewal or SVT-roll records in the run's own
logs. Prediction, written before looking: (3) explains most of the 2021 spike, and (1) explains
the 2022 zero.

## Result, same day: the prediction is refuted, and the reading is sharper

The `WRITTEN_OFF` stages in `docs/state/billing_ledger.json`, which was built from the same run
(998814330), dated by their own stage date:

| year | write-off cases | GBP | run's `years[y].bad_debt_gbp` |
|---|---:|---:|---:|
| 2020 | 14 | 671.8 | 501.2 |
| 2021 | 11 | 646.5 | **6,601.8** |
| 2022 | 16 | **6,906.2** | **-6.4e-14** |
| 2023 | 4 | 228.2 | 189.4 |

The ledger puts the crisis debt in **2022**, and the run's yearly series puts nearly the same sum
in **2021** and nothing in 2022. Explanation (3) as written is wrong: 2021's write-offs are not
dated at case open, since the ledger's own 2021 cases are small and dated in 2021. What fits is
**a year misattribution between the ledger and the yearly P&L**: about GBP 6.6-6.9k of 2022
write-offs booked to 2021, leaving 2022 netted to a float zero. The two figures need not match
exactly, because a provision and a write-off are different bases. A whole year's shift between
them is not a basis difference.

So the strict XPASS is produced by a clock defect, not by affordability physics. Re-read
on the ledger's write-off dates, crisis 2021-22 is about 5.7% against 0.54% pre-crisis, so the step-up survives
the move. **I cannot yet say** whether the marker should go. That depends on whether the step-up
is emergent, which is the affordability cluster's question, not this one. The next step is to find
where `years[y].bad_debt_gbp` takes its year: a write-off keyed to the year a debt started, or to
the year before the run's 2022 reset, would produce this. The 2022 lifecycle red may be the same
defect, with events keyed off the same wrong year. That is untested.

## Re-read 2026-11-26 at HEAD b1399c1083: the hollow is gone, the year shift is not, and it is located

**Both original reds are cleared.** On the current `docs/reports/run_output_latest.json`, the
lifecycle test passes. The crisis test is an honest XFAIL, and since c0e3839087 its reason is the
real record's write-offs, not this hollow. 2022 now books GBP 338.95 of bad debt, and 2021 books
67.89.

**The shift the "Result" section found is still in every year.** Below, the ledger's `WRITTEN_OFF`
stages (`docs/state/billing_ledger.json`, built from run_output_76f894811d_20261126T155009Z) are
set against the run's `years[y].bad_debt_gbp`:

| year y | run bad_debt y | ledger write-offs y+1 | ledger write-offs y |
|---|---:|---:|---:|
| 2017 | 1,324.32 | 1,505.92 | 42.46 |
| 2018 | 1,374.86 | 1,417.41 | 1,505.92 |
| 2019 | 3,233.46 | 3,499.21 | 1,417.41 |
| 2020 | 151.11 | 175.75 | 3,499.21 |
| 2021 | 67.89 | 77.33 | 175.75 |
| 2022 | 338.95 | 367.95 | 77.33 |
| 2023 | 198.97 | 131.90 | 367.95 |
| 2024 | 289.24 | 313.53 | 131.90 |
| 2025 | 383.43 | 412.19 | 313.53 |

The run's year y tracks the ledger's year y+1, at about 92% of the amount (the provision and
write-off bases differ). The exception is 2023, where the run is above the ledger's 2024 (199 against 132).
I cannot yet say why: a stayer provision on the C1 bucket is one candidate. It does not track the ledger's year y.

**Mechanism.** `simulation/arrears_engine.py::_row_for` (line 1808). `compute_emergent_bad_debt`
keys each write-off by (customer, write-off year), and its docstring says the apply step books a
key dated after the account's last year "in that year". `_row_for` instead returns the account's
**last settlement record**, which is in an earlier year. A leaver's write-off at close falls after
its final settlement year, so it books into the P&L of the year before. `compute_debt_recovery`
goes through the same `_row_for`, so its recoveries shift the same way. This is a clock defect in
a published yearly series, not a basis difference.

**What the fix needs (a design change, not a one-line fix).** The P&L needs a row, or a
period-only line, in the write-off year for a customer who has no settlement row in that year, with
the treasury carry following it. Booking on the last record was chosen to stop the figure being
dropped silently (the 2026-09-27 balance-at-close record), so whatever replaces it must still not
drop the figure. Prediction, filed before building: once the fix is in, the run's year y matches
the ledger's year y within the basis gap (about 8%), and the 2019/2020 pair swaps to roughly
1.4k/3.3k.

## Correction, same day (worker tick, 18:55): the "located mechanism" above is the declared basis, not a defect

The section above reads `_row_for` booking a leaver's loss in its exit year as a clock defect. It is
not one. It is the P&L basis stated in `docs/market_research/debt_and_collections.md` s.7.4
(2026-10-29) and in `simulation/arrears_engine.BAD_DEBT_BASIS`. Under IFRS 9, a leaver's unpaid
balance, net of its expected recovery, is charged at close: an **expected loss at close**. The
write-off date, which `WRITE_OFF_DATE_CONVENTION` puts a year after the final bill, only
derecognises it. So the run's year y lines up with the ledger's write-off year y+1 by design. The
"about 92%" is the net-of-recovery charge: s.7.4 measured 87.8%. **The fix prescribed above
("a row in the write-off year") would undo a sourced basis, and must not be built.** I withdraw
the prediction filed with it. The 10 Oct "Result" section's "a whole year's shift is not a basis
difference" was wrong for the same reason. It predates s.7.4.

**The test, at real inputs.** The ledger's `WRITTEN_OFF` minus `RECOVERED`/`SOLD`, grouped by
each account's EXIT year (the year of its last bill's `period_end`), was set against the run's
`years[y].bad_debt_gbp`. Both were read from the same files the section above read. Ledger less
run, in GBP:

| 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.0 | -2.1 | -109.4 | -79.1 | -33.0 | 0.0 | -13.5 | -83.1 | -5.7 | 0.0 |

On the stated basis the series reconciles exactly in three years and within GBP 6 in two more.

**What is still open: a one-signed residue of about GBP 326 across 2018-2023.** In those years the
run charges more than the ledger can account for, and nowhere does it charge less. It is not the
desk's unposted write-offs: `desk_write_off_unposted` is empty. Candidates, unranked: the
statute-barred leg (4a) dated in-life and booked on a different record; I&C dispute write-offs
missing from the resi ledger walk; a placeholder `bad_debt_gbp` that `apply_emergent_bad_debt`
does not fully release. **I cannot yet say** which. The one-variable test is to split the run's
per-customer `bad_debt_gbp` for 2018 and 2023 by arrears line (`book_arrears_lines`) and diff it
per customer against the ledger. Prediction, filed before looking: the residue sits on a handful of
customers, and the statute-barred leg carries most of it. This item stays open for that residue.
Its title question, the hollow 2022 and the spurious XPASS, is answered: both reds are cleared.

## The residue's test cannot run on published bytes (worker tick, 2026-11-26 19:20)

The one-variable test above needs each customer's `bad_debt_gbp` for 2018 and 2023, split by arrears
line. No published artefact of run 76f894811d_20261126T155009Z carries that split.
`years[y].per_customer` and `per_customer_monthly` have no bad-debt field. `per_customer_lifetime`
has none either. `world_walk_truth_*` holds settlements, not lines. And
`book_arrears_lines` (`simulation/arrears_engine.py`) folds `lines[name][(cid, year)]` into one
lifetime row per customer, which only lives on `phase2b_result` in memory
(`run_phase4c_on_phase2b.py:819`). So the year is lost even inside the run.

**What unblocks it:** a run that keeps the lines keyed by (customer, year), either beside the
lifetime fold or as a probe that re-books one run's `all_records`. The prediction filed above
stands unchanged and unlooked-at: the residue sits on a handful of customers, and the
statute-barred leg carries most of it.

## Re-read 2026-12-09 on the 856758c1e9 book (7 Dec, the refused one on disk): the residue is £98.73, statute-bar carries none of it, and the split now has its input

**Like for like.** This compares the run's `years[y].bad_debt_gbp` with `docs/state/billing_ledger.json`,
the publisher's ledger built from the same run (`meta.source_json`). It is the same test as on 26 Nov:
the ledger's `WRITTEN_OFF` less `RECOVERED`/`SOLD`, grouped by each account's exit year.

| | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ledger less run | 0.0 | -1.99 | -9.69 | -14.44 | -15.67 | -29.07 | 0.0 | -27.87 | 0.0 | 0.0 |

The residue is down to **£98.73** (from £326) and is still one-signed: the run charges more than
the ledger accounts for. The run totals £3,413.72 and the ledger £3,314.99.

**The 26 Nov prediction is refuted.** It said "the statute-barred leg carries most of it", but that
leg is empty on this book. `emergent_bad_debt_lines` returns `statute_bar` = 0 over 0 accounts, and
the ledger has no `WRITTEN_OFF` without its `RECOVERED` (105 of each). The candidates left are a
placeholder that `apply_emergent_bad_debt` does not fully release, and the level-paid class: the
engine writes off a bill's face that the page's level schedule reads as not short. That class is
held open by `DISAGREEING_ACCOUNTS_CEILING` = 44 in
`tests/tools/test_the_ledger_and_the_pnl_write_off_agree_on_the_real_book.py`, and it has the same sign.

**Why the split still could not be done, and what this commit changes.** `book_arrears_lines`
computes every customer's lines in the run (`run_phase4c_on_phase2b.py:821`). The report writer
(`saas/reporting/annual_report.py`) dropped them, so no book carries them. It forwards
`arrears_lines_by_customer` now. Recomputing from a published book is **not** a substitute. The
walk at HEAD, run on this book's own bills with the run's own arguments, writes off £7,219.65
(net £6,404.63), not the run's £3,413.72. That is because HEAD is not the run's code: 01b2010a9b
(EH-M3, 8 Dec, after this run) writes off a level leaver's no-bill shortfall at close. A
fresh `generate()` of the ledger at HEAD agrees with that walk (£7,110 written off over 79
accounts, against 38 accounts in the publisher's ledger). **Any recompute at a later commit
measures the later code, not the run.**

**Prediction for the next book, filed before it exists.** EH-M3's census on the published book
counted +£1,038.92 over 11 accounts. On this book, HEAD's walk adds £3,406 of write-offs over 41
more accounts, so I expect the next book's `total_bad_debt_gbp` to be roughly £6.0k-6.6k
rather than about £3.4k. I cannot yet say that all of the move is EH-M3's. Of the walk-file
commits between the run and HEAD, the only other one is 35f24e2010 (two-register 0 kWh bills),
which should not move debt. 2023 and 2022 move most: 2022 goes from £43.56 to about £720 by
exit year. That bears on the crisis step-up test this finding began with, so re-read its marker
on that book.

**The one-variable test, unchanged and now possible.** On the first book that carries
`arrears_lines_by_customer`, set each customer's `write_off_at_close_gbp + write_off_statute_barred_gbp
- dca_recovery_gbp` (less `unbooked_*`) against the ledger's per-customer net, and name the
customers carrying the residue. The lines are each customer's lifetime fold, without the year (the
19:20 section above), so they name WHO carries the residue, not which year. That is enough to tell
the level-paid class from a placeholder that was not released.

**Seen in passing.** On the local 856758c1e9 book, the strict xfail
`test_the_real_book_carries_the_bills_that_made_the_two_disagree` XPASSes, because the book
carries 2 held bills. The test's own reason says to take the mark off then. That book is refused
and unpublished, so the mark stays until a published book carries a held bill. 01b2010a9b's
message records the same thing.

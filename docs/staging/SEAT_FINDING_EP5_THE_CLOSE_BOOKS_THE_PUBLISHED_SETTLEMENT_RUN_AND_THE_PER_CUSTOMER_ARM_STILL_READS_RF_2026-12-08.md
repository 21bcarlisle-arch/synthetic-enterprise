**Severity:** LATENT · **Lane:** E_finance_treasury · **Epoch:** 2 · **Atom:** `EP5_settlement_true_ups`
**Knowledge:** settlement-timetable (`docs/market_research/elexon_settlement_run_timetable_verified.md`, "What the initial run's volume is")

# EP5 step 2: the close books the published settlement run, and the per-customer arm still reads RF (2026-12-08)

**What landed.** The world now publishes its settlement runs. `simulation/run_phase4c_on_phase2b.py`
calls `settlement_run_series.build_settlement_revision_log` over the electricity records and the
meter-read log. The company reads the result only through `sim_interface.SettlementRunFeed`, which
answers for runs published by the date asked and refuses an unpublished run by name
(`UnpublishedSettlementRun`). `get_settlement_data` is no longer a zero stub. It returns the book's
runs as at `as_of`, or `available: False` with a reason. `close_the_books(settlement_runs=...)` posts
`settlement_reconciliation.settlement_true_ups`: the initial run's difference from the records'
cost, then each run's movement, each on its publication day. A month's booked electricity cost is
therefore the latest run published by the close. Gas is untouched (UNC, GAP).

**Measured at real inputs (856758c1e9 book, electricity reads).** The billed-estimate-to-true ratio
per book-month runs from 0.927 to 1.110 over 114 months, mean 1.010.

## Pre-registration, written before the next book is read

For the first book produced at or after this commit, closing 2025-06-08:
- `ledger_meta.settlement_position.booked_cost_gbp` exceeds the electricity records' cost over
  the unsettled months by **about +0.7%** (from the kWh-weighted residuals on the 856758c1e9
  reads). The sign will be **positive**, between +0.2% and +1.5%. Most of it is from Mar–Jun 2025,
  which are still on R1 or the initial run, with ratios of 1.016 to 1.045.
- Every month on RF books exactly its records' cost (final-value neutrality).
- `ledger_pnl.wholesale_cost_gbp` rises by the same GBP as the booked-minus-records gap, and by
  nothing else.

What would refute it: a negative gap, a gap above 2%, or any RF month that moves.
That book uses a different commit from 856758c1e9, so its reads differ. The prediction is about
direction and size, not an exact figure.

## What is still open

1. **The per-customer arm still reads RF.** `per_cid_pnl`, CLV and the term-margin logs are built
   from settled records at true cost, so the margins the per-customer arm is graded on still have
   the final cost at the close. The close's P&L no longer does. A book-level true-up has no
   customer split. The simplest correct allocation is pro rata to each account's records' cost
   in the month, which would be stated as a simplification. Not built here.
2. **Initial run = the supplier's billed estimate, not the EAC** (GAP, named on the knowledge
   page). **RF = true cost** (group correction is not modelled).
3. **Mid-run decisions.** The close is a single end-of-run read. A monthly management account in
   the loop would read the feed at each month end, and `SettlementRunFeed.published` supports that
   as is.

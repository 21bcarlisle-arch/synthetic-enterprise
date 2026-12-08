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

1. **The per-customer arm still reads RF.** *Built in EP5 step 3 (2026-12-08).*
   `settlement_reconciliation.records_at_booked_cost` spreads each month's true-up pro rata to
   each record's electricity cost in that month, which is a stated simplification on the
   knowledge page ("How a book-level true-up reaches each account"). `build_customer_value_view(settlement_runs=)`
   builds cost to serve, churn, enterprise value and EP1's CLV from those records. The run hands
   over `settlement_true_up_by_customer`, and `annual_report.apply_settlement_true_ups` takes each
   account's share off `per_cid_pnl` and `per_cid_comm_pnl` (electricity). The close still posts the
   unchanged records, and the copies are separate objects, so nothing is booked twice. **Still
   reading RF:** the in-loop term-margin logs and renewal decisions in `run_phase2b`, which are
   taken mid-run (item 3).

   **Pre-registration for the per-customer arm, written before any book carries it.** On the first
   book at or after the step-3 landing: (a) `sum(settlement_true_up_by_customer)` equals
   `settlement_position.booked_cost_gbp` minus the electricity records' cost, to within £1
   (rounding). That is an identity, so a miss is a defect, not a refutation. (b) Its sign and size
   follow the +0.7% close-level prediction above. (c) `cost_to_serve.portfolio.margin_gbp` falls by
   the same GBP. (d) EP1's book value moves by less than 1%, in the same direction as (b), because
   only the last 15 months' margins move and the valuation reads per-year rates over the whole tenure.
   What would refute (d): a move of 1% or more, or a move against (b)'s sign.
2. **Initial run = the supplier's billed estimate, not the EAC** (GAP, named on the knowledge
   page). **RF = true cost** (group correction is not modelled).
3. **Mid-run decisions.** The close is a single end-of-run read. A monthly management account in
   the loop would read the feed at each month end, and `SettlementRunFeed.published` supports that
   as is.

## Step 3 controls, and what step 3 did not finish (2026-12-08, second turn)

A later draw found bbd08da3f had landed the arm without the two controls the direction named.
They are now in `tests/company/finance/test_the_per_customer_arm_reads_the_booked_run.py`:
- `test_a_per_customer_read_past_its_close_is_refused`: a feed that raises on any request dated
  after the close. A read made at the close is answered. With no `as_at` the read reaches past
  the close and is refused, so the refusal can fire.
- `test_an_accounts_month_moves_on_the_publication_day_of_a_later_run`: account A's March 2023
  is 61.8 on the day before RF is published and 60.0 on the day itself.
Both fail on the mutant that drops `as_at` from `records_at_booked_cost` (checked, 2 failed / 4 passed).
EP5 is recorded at level 2 (self-certified, gate_authorizations.jsonl). Level 3 waits on
`EP5_step3_grade_the_booked_run_predictions` grading the pre-registrations above.

**Still owed: the one-account 2022 table at real inputs (RF cost against booked-run cost).** It
needs a book's records and meter-read log, which exist only inside a run, so it goes to the grading
continuation, which reads that book anyway.

**New, LATENT: before a month's first run is published, the arm carries the records' cost, which
is the true (RF) figure.** `published()` is empty, so there is no true-up, and the month stays at
truth for the ~16 working days until SF. A real supplier would accrue on its own estimate in that
window. The effect is small: at the close it covers only the last month. The same applies at book
level (`settlement_position` books `wholesale_cost_gbp` when nothing is published). Fix shape:
accrue an unrun month at the supplier's billed estimate. This is the same GAP as item 2, and it
needs the estimate to cross the seam, which it does not yet do.

## Item 3 census and the build's blocker (2026-12-08, lane 0 `ep5-in-loop-prior-term-margin-reads-the-booked-run`)

The knowledge page now has the census, the size of the gap and the design:
`docs/market_research/elexon_settlement_run_timetable_verified.md`, "What a supplier holds at a renewal". In short:
- **The value arm's own decision reads no cost.** RF reaches the renewal chain by four shared routes: the margin
  surcharge (`prev_term_margin`, which applies only above a 5% loss), the portfolio premium, writer 3, and the hangover
  trigger. Member minus control therefore moves only through interactions. Prediction for the after leg, filed before any build:
  |member minus control after - before| < GBP 1 per household-year.
- **Expected size:** about 45% of a term's initial-run error is still open at renewal. That is about +0.4% of the term's cost on average, and
  GBP 10 to 15 at most on one account-term.
- **Not built this turn, because there is no in-loop feed.** The initial-run ratio comes from the bills `run_phase4c` assembles after
  the loop. The chosen design is an in-loop world-side feed built month by month from the read events plus the same estimator
  the bills call, so the bill estimate has one implementation. It is on the page. The after leg cannot be queued until
  that feed exists.

# Elexon BSC settlement run timetable — VERIFIED against a primary Elexon document

Research date: 2026-08-29
Scope: closes the verification `settlement_rebilling_best_practice.md` (2026-07-12) asked for and
could not do, and settles the constants in `company/regulatory/settlement_reconciliation.py` and
`simulation/settlement_timetable.py`.

## Access note

`www.elexon.co.uk` is **still bot-walled** — `/bsc/glossary/1st-reconciliation/` returned HTTP 403
this session, the same wall the July note recorded. `bscdocs.elexon.co.uk` resolves but serves only
the document shell (BSCP 01 V30.0, effective 27/11/2025) without body text.

**The route round it: Elexon's own slide deck, hosted on ofgem.gov.uk.** *"Settlement Timetable —
Electricity settlement expert group"*, Jonathan Priestley, Elexon, 16 June 2014 —
`https://www.ofgem.gov.uk/sites/default/files/docs/2014/06/slides_elexon_0.pdf`. Slide 2 is a
labelled diagram of the whole timetable. **This is an Elexon-authored primary document read
directly, not recall.** Everything in the table below is [H].

## The timetable

| Run | | When, after the Settlement Date | NHH energy on actual data | HH |
|---|---|---|---|---|
| **II** | Information run | **1 week** | — | — |
| **SF** | First run | **1 month** | — | 99% |
| **R1** | Interim run | **2 months** | 30% | 99% |
| **R2** | Interim run | **4 months** | 60% | 99% |
| **R3** | Interim run | **7 months** | 80% | 99% |
| **RF** | **Last run** | **14 months** | **97%** | 99% |
| **DF** | *'Extra' runs* — disputes only | **28 months** | — | — |

Slide 2's own labels: II "Information run", SF "First run", R1–R3 "Interim runs", RF "**Last run**",
DF "**'Extra' runs**". Slide 7 confirms DF's nature: *"90 Disputes were closed in 2013. 58 were
upheld, and 56 used the DF run for rectification."* **DF is a dispute rectification run, not a
scheduled stage every settlement day passes through.**

## The correction this forces

`company/regulatory/settlement_reconciliation.py` and its duplicate in
`simulation/settlement_timetable.py` carry **`_RF_MONTHS = 28`, commented `# Final Reconciliation`.**
28 months is **DF**, the dispute run. RF — the last scheduled run, the one that closes the normal
correction window — is **14 months**. The module docstring's opening claim, *"suppliers receive
reconciliation adjustments up to 28 months after each settlement day via the R1/R2/R3/RF run
sequence"*, names the DF lag and attributes it to a sequence that does not include DF.

All four scheduled timings are also wrong, and all four in the same direction (too early):

| | code | Elexon |
|---|---|---|
| R1 | 1 | **2** |
| R2 | 3 | **4** |
| R3 | 5 | **7** |
| RF | 28 | **14** |

**And the shares.** Code apportions the reconciliation volume `0.60 / 0.25 / 0.12 / 0.03`, commented
*"80% of errors found in R1/R2; long tail into RF is small but persistent"*. Elexon's NHH curve is
cumulative 30 / 60 / 80 / 97, i.e. increments of 30 / 30 / 20 / 17, which normalise to
**0.31 / 0.31 / 0.21 / 0.17**. The code front-loads far harder than the real curve and puts **3% at
RF where Elexon's own figure implies about 17%** — so the modelled exposure resolves too early and
too completely, in both timing and amount.

## Vintage, which matters and is bounded

The deck is 2014 and argues *the case for reform*, so the obvious question is whether it still
described 2016–2025. It did, and Elexon says so in its MHHS material: **"the current Settlement
process takes 14 months to complete"**, reducing to **four months** only under Market-wide
Half-Hourly Settlement. MHHS central systems (Milestone 10) went live **24 September 2025**, with
meter migration running ~19 months to a programme deadline of **May 2027** (extended 6.5 months by
Ofgem, 29 November 2024).

**`run_phase2b.REPORT_END` is 2025-06-07 — before MHHS go-live.** So RF = 14 months applies to the
entire modelled window with no time-variation to model. The four-month timetable becomes relevant
only if the window is ever extended past late 2025, and then only progressively as meters migrate.

## What it settles for the publish interval

`SETTLEMENT_CUSTOMER_YEAR_BUDGET`'s time leg has no non-circular basis
(`docs/design/SETTLEMENT_CEILING_ALLOCATION_2026-08-29.md` §7), and the external anchor proposed for
it was *"how often the inputs this site reports actually change"*.

**They cannot change any more.** 2025-06-07 + 14 months = **2026-08-07**. The reported window
reached Final Reconciliation **three weeks ago**. No new Elexon data can revise a figure inside it,
so there is no data-freshness requirement on the publish interval at all — it is purely a choice
about how quickly our own changes become visible, which makes it the director's to name rather than
something to be measured.

Worth noting how narrow that is: the same question asked in July would have had the opposite
answer, and asking it again is only safe while `REPORT_END` stays put.

## What a close can say about a month short of RF (added 2026-12-08, EP5)

**What the rules and practice establish.** Every ordinary settlement day passes SF, R1, R2, R3 and
RF on the timetable above, so at any close the last 14 months of electricity deliveries have NOT
reached their last scheduled run. Practice ([M], `settlement_rebilling_best_practice.md`,
benchmark): a supplier accrues wholesale cost on the interim figure, and each later run's revision
lands in its own books as a true-up in the period the run arrives (a credit or a charge). It does
not rebill customers.

**What the design chooses, and why.** The live close (`company/finance/accounting_close.py`)
stamps each delivery month's electricity cost with the run its LAST day had reached at the close
(`settlement_reconciliation.settlement_position`). A month part-way through a run counts as the
earlier run, so the stamp never overstates finality. The close is taken on the day after the last
settlement date. DF is not a stage: a month past RF is final. Reading the timetable needs no
foresight, because a real supplier reads the same published schedule.

At the 856758c1e9 book (close 2025-06-08) this gives 15 provisional months: GBP 158,544 of the
decade's GBP 1,110,085 wholesale cost, or 14.3%. That figure is measured on all fuels, before gas
was split out.

**GAP: gas.** Gas reconciles under the UNC (Xoserve), not on Elexon's runs. Its cost is counted
apart and named as a gap. It is never stamped with an electricity run.
**GAP: the amount.** *(Superseded by the next section, EP5 step 2.)* The stamp said which cost is
provisional, not by how much it will move, because the world sent no run-by-run revision.

## What the initial run's volume is, and what the world uses for it (added 2026-12-08, EP5 step 2)

**What the rules establish.** A non-half-hourly meter is settled on the data aggregator's figure,
not on the supplier's bill. Until reads bracket a settlement day, that figure is the meter point's
EAC (estimated annual consumption, kept by the data collector from successive reads) times the
profile coefficient for the day. Once two reads bracket it, the annualised advance replaces it, run
by run, which is why Elexon's NHH curve climbs 30/60/80/97% on actual data from R1 to RF.
A wrong EAC "shifts energy between Suppliers" [P], `a_new_accounts_first_months_2026-10-30.md` §5,
with BSCP504 s.4.2(5) for the EAC x profile coefficient expected advance. A day that reaches RF with
no read stays settled on its EAC, and the GSP-level difference is spread by group correction
(`back_billing_and_liability.md`, [D]/[M]). So a supplier keeps three ledgers on three clocks:
settled on the EAC, billed on its own estimate, collected on a level debit.

**How far the EAC is from the supplier's billed estimate: GAP.** Both are built from the same
meter point's read history, but by different parties and methods. The EAC is annualised and
profiled; the bill estimate follows the supplier's own rule. No published source found sizes the
gap between them, for a book or a meter.

**What the design chooses (stated simplification).** The world has no data collector and no EAC.
`simulation/settlement_run_series.build_settlement_revision_log` takes the initial run's figure for
a book-month as the true settled cost scaled by that month's billed-estimate-to-true consumption
ratio, so the initial-to-RF gap comes from the meter-read model and is not invented. Two further
simplifications, both named:
- **RF equals the true cost.** In the record, an unread day stays on its EAC at RF and is corrected
  at group level, so the RF figure for one supplier is not exactly its true consumption.
- **The initial figure is known on the month's last day.** The real SF arrives a month later, and II
  a week later. For a close taken at month end, the supplier would book its own accrual on the
  same basis, so the date is not moved.

The revisions then follow the verified timetable: R1, R2, R3 and RF at 2, 4, 7 and 14 months, each
resolving 30.9/30.9/20.6/17.5% of the gap (the NHH increments above, normalised).

**Printed at real inputs before the build (856758c1e9 book, electricity reads only).** The
billed-estimate-to-true ratio per book-month runs from **0.927 to 1.110** across 114 months (mean
1.010). Over the whole decade it is **1.0085**, so the initial run over-states cost by about 0.9%.
In the 15 months a 2025-06-08 close holds short of RF, it runs from **0.971 (Aug 2024) to 1.045
(Mar 2025)**. Individual months sit outside the non-HH ±4% band, which is flagged and not refused.

**What crosses the seam.** A real supplier receives its settled volumes and costs per run from
Elexon, per supplier BM unit and GSP group, not per MPAN ([M]: the settlement report flows were not
read this pass). So the world hands the company a
book-level feed per delivery month, and `sim_interface` returns only the runs published by the
as-of date. A read of a run not yet published is refused by name.

## How a book-level true-up reaches each account (added 2026-12-08, EP5 step 3)

**What the rules and the record say.** Elexon settles a supplier per BM unit and GSP group, so a
run's figure, and each true-up between runs, is a book-level amount. Nothing in the BSC splits it
by customer. How a supplier spreads it over accounts in its own management accounts is its own
choice. **GAP:** no published source describes how GB suppliers do this. A supplier with each
meter point's own settled volumes per run (the D0030/D0314 aggregation flows, not read this pass)
could re-price each MPAN. A supplier without them would spread the amount.

**What the design chooses (stated simplification).** A month's true-up is allocated across accounts
**pro rata to each account's electricity records' cost in that month**. That is the same as scaling
every electricity record in the month by (booked run's cost / records' cost). The per-customer arm
(per-customer P&L, cost to serve, CLV) reads those booked-cost records, and so it holds the run the
close holds, not RF. Two consequences, both named:
- **An account's share of a revision is not its own meter's revision.** The world's initial-run
  error is book-level (the book-month's billed-estimate ratio), so pro rata is faithful to how the
  world built it. It would not be faithful to a per-MPAN EAC error, which the world does not model.
- **RF months are untouched.** At RF the booked cost is the records' cost, so the factor is 1.
  A month whose records cost nothing has nothing to scale. Its runs scale the same true cost, so
  they are zero too.

In-loop decisions (renewal pricing, the term-margin logs) are taken inside the run against the
records as they settle. Moving them onto the run published at the decision date is a separate step.
It needs the feed read at each decision, which `SettlementRunFeed.published(month, as_of)` already
supports. Not done here.

## What a supplier holds at a renewal, and where the run reads RF in-loop (added 2026-12-08, EP5 item 3)

**What a supplier holds.** A renewal is decided at or shortly before the end of a 12-month term.
None of the term's months has reached RF, which comes about 14 months after a month. On the timetable above, a
month is at SF (or the initial figure) for its first 2 months, at R1 from 2 to 4 months, at R2 from 4 to 7 months and at R3 from 7 to 14 months.
So the last two months of the ended term carry the whole initial-run error, the
oldest five carry 17.5% of it, and none is final. Unweighted over the twelve months, the share of the
initial-to-RF gap still open at renewal is (2 x 1 + 2 x 0.691 + 3 x 0.382 + 5 x 0.175) / 12 = **0.45**.

**How big the gap is, computed from the ratios printed above, not yet measured on an account.** The booked
prior-term cost minus the RF cost is about 0.45 x sum over months of cost x (ratio - 1). At the decade-mean ratio
of 1.0085, that is +0.38% of the term's electricity cost. On an account with about GBP 800 of
electricity cost, that is about GBP 3 off a term margin. The month-level range of 0.927 to 1.110 falls with full
weight on the last two months, so a single account-term can move by about GBP 10 to 15 either way. **Owed:**
the one-account 2022 table at real inputs (RF against the booked run). The in-loop feed below has to exist first, because the
book-month ratio exists only after a run's bills are assembled.

**Census of the in-loop reads of RF cost, at eb1e07bd37.** The value arm's own decision does not read cost:
`company/pricing/value_based_renewal.observed_account_state` reads `revenue_gbp` and
`consumption_kwh` only. Cost reaches the renewal chain by four routes, and every one of them is shared by the value arm and the
flat-rules arm:
1. `simulation/run_phase2b.py:6555` `prev_term_margin[cid] = actual_net`, which is passed as `prior_term_margin` (line 4067) to
   `company/pricing/margin_feedback.compute_margin_surcharge`. The surcharge applies only above
   `FEEDBACK_LOSS_THRESHOLD`, so a shift under 1% of cost changes the decision only near that threshold.
2. `_portfolio_margins.term_ended(net_margin=actual_net)` (line ~6566), which is passed as `portfolio_margin_rates` to the
   portfolio premium.
3. Writer 3, `company/crm/customer_profitability.compute_profitability_uplift` via
   `estimate_prior_term_net_margin`, which sums the records' `net_margin_gbp` from `settled_records=all_records`.
4. The crisis-hangover trigger (`actual_net / term_revenue`, line ~6560). The comment says it is read off the company's own P&L, but
   it drives world churn.
**Consequence for the EP5 pair:** because every route is shared by both arms, moving them onto the booked run changes
member minus control only through interactions. The after leg's prediction should be a small move,
not a sign change.

**Why the in-loop build is not a one-line read: GAP in the world, not in the record.** In this world the initial
run's figure for a book-month is the true cost times that month's billed-estimate-to-true ratio (above). Those
billed estimates are made after the loop, in `simulation/run_phase4c_on_phase2b.py`'s bill assembly, from the read
events. `run_phase2b` has no meter-read log while the loop runs, so it has no `SettlementRunFeed` to read. There are
three ways to build one, and two of them are refused:
- *Re-estimate unread months inside the loop with a copy of the billing rule.* Refused: it is a second implementation of
  the bill estimate, and it would disagree with the close whenever a billing policy arm differs.
- *Two passes: build the feed from a first run, then re-run with it.* Refused: the feed would carry the first pass's
  book, not this run's.
- **Chosen design (built 2026-12-09, see below):** a world-side in-loop feed, built month by month as the
  loop closes each month (`_months_closed_this_term`), from the book's records so far and the per-month read events
  that `SimulatedReadFeed.read_for` already decides in-loop (`_company_held_register_reads`). The estimate for an unread month is
  taken from the same company estimator the post-run bills call, called once per month and kept, so the
  close and the in-loop read share one implementation. Then `records_at_booked_cost(all_records, feed, as_at=decision_date)`
  reprices the four routes above. It is book-level and pro rata, as in the step above, so
  `all_records` is already the denominator it needs.

**Two facts the chosen design has to meet, from reading the code at e4f6548105 (added 2026-12-09).**
- *The bill estimate is a stateful walk, not a function to call once a month.*
  `company/billing/monthly_bill_assembly.build_monthly_bills` (line 701) walks each customer's months in order. It carries
  `register_reads`, `trailing_actual_periods` and the register periods from one bill to the next, and picks among the
  registry figure, the BSC blend, the annualised advance and the home's own same-period history (lines ~1160-1225), under
  policy flags the post-run caller sets (`annualised_advance_estimate`, `bsc_blend_spar`, `same_period_estimate`, ...). So
  "the same estimator, called once per month" needs that walk split into a per-customer step object that both the loop and
  the post-run bills drive. Its state is the reads the customer has delivered so far, so it is the same thing, held
  once. That split is the first build step, and it lands as a refactor. **Done means:** the post-run bills are
  bit-identical through it, before the loop calls it.
- *The loop is ordered by term start, not by calendar month.* `run_phase2b` pops terms from a heap keyed on
  `term_start` (line ~3738) and settles each term whole. When a term ends, `all_records` already holds later months
  from terms that started earlier, and it does not yet hold months from terms that started later. So "the book so
  far" is a sample of each month's customers, not the month's whole book. For the pro-rata repricing this is
  self-consistent: the factor is the month's run figure over its records' cost, and it depends only on the
  estimate-to-true ratio of the customers present. But a month's ratio read at one renewal can differ from the same
  month's ratio read at a later renewal, after more customers' terms have settled it. Keep the first reading
  ("kept"), as the design says. Report the drift against the post-run feed as a measured gap, not as an error.
- *A post-run step the loop cannot copy.* `rebill_catchups_off_direct_debit` (`run_phase4c_on_phase2b.py:297`) re-bills
  after the run, and the SLC 21B final-read override applies only at billing. So the in-loop feed and the post-run
  feed can differ on those months. Measure that gap at the one-account table rather than assume it is zero (GAP).

**What was built (2026-12-09), and where it departs from the design above.**
- *No step object was needed.* The feed needs one number per book-month, the estimate-to-true consumption
  ratio, because the initial run is `true x ratio` and R1/R2/R3 move linearly to RF. Every run's figure
  over RF therefore depends on the ratio alone. The estimates are read off the supplier's own bills over
  the account's rows so far, through the door the DD stop board already uses in-loop
  (`StopNoticeBoard.bills_before`). That door calls the same assembly the post-run bills call, and the
  read feed seeds on (customer, period end), so a prefix of the walk is the walk
  (`simulation/dd_review_in_loop.py` relies on the same fact). There is one estimator and it is called
  over a prefix. The refactor in the bullet above is withdrawn as unnecessary.
- `simulation/settlement_run_series.InLoopSettlementRuns` observes each electricity term at its end. A
  month's ratio is pooled over the accounts settled by then and kept from its first read.
- **Route 1 only.** `prev_term_margin` is handed to the renewal as the term's net margin, with each
  month's electricity cost at the run published by the renewal's term start. Routes 2 to 4 above
  (the portfolio premium, writer 3 and the crisis hangover) still read RF. GAP, named here, not built.
- **The decision date is the next term's start**, the date the run decides on. A real renewal is
  decided some weeks earlier, so this is the generous end: it gives the last month its initial run,
  where an earlier decision would hold no figure for it at all.
- **Before any run is published, the initial.** The supplier holds its own billed volume, which is
  what the initial run settles on. RF is never the fallback.
- **Default on since 2026-12-11** (`run_phase2b.PRIOR_TERM_MARGIN_AT_PUBLISHED_RUNS`). It was off for the
  before/after pair, which differed in this read alone. Graded in
  `docs/staging/records/SEAT_GRADE_THE_EP5_AFTER_LEG_2026-12-11.md`. With the switch on, none of the 41,135
  logged renewals read RF. The median |booked − RF| is £0.51, and the mean is −£0.46 (booked carries more cost).
  The surcharge differs on 3.4% of renewals. Member − control moved by −£0.006 per household-year.
  Off would hand every renewal a figure no supplier holds, so off is the epistemic-wall breach, and
  the only cost of on is about 3% of runtime. Off remains as the RF read for a pair.
- At real inputs, with a decision on 1 Jan 2023 after a 2022 term, the open share is 0.45, as
  computed above. At a ratio of 1.0085 and GBP 66.7 of cost a month, the booked margin is GBP 3.06 below
  RF. At 1.110 it is GBP 39.63 below, and at 0.927 it is GBP 26.30 above.

## Sources

- Elexon, *Settlement Timetable — Electricity settlement expert group*, Jonathan Priestley,
  16 June 2014 (slides 2 and 7). Hosted at
  <https://www.ofgem.gov.uk/sites/default/files/docs/2014/06/slides_elexon_0.pdf> — **[H], read
  directly.**
- Elexon, *Suppliers start moving meters to half-hourly settlement…*, 22 October 2025:
  <https://www.elexon.co.uk/2025/10/22/suppliers-start-moving-meters-to-half-hourly-settlement-hitting-a-major-milestone-for-clean-power-2030/>
  — 14 months current, four months under MHHS, M10 live 24 September 2025. **[M], via search
  summary; the elexon.co.uk page itself is behind the same bot wall.**
- Ofgem, MHHS Change Request CR055 decision (programme deadline May 2027). **[M], same caveat.**

**Still unverified and named as such:** the HH ±0.5% / non-HH ±4% reconciliation variance bands in
`settlement_reconciliation.py`, whose stated source is a general attribution (*"Elexon Settlement
Performance Reports; Ofgem supplier review data"*) rather than a citation. The 2014 deck gives
percentages of energy settled on actual data, which is a different quantity, so it does not settle
them. They are the next thing to verify in this file.

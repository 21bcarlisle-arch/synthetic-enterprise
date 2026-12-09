**Severity:** LATENT · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`
**Knowledge:** debt-and-collections (`docs/market_research/company_debt_management.md`, "A leaver's debt leaves the on-supply ladder")

# A closed account climbed the on-supply ladder after its last day supplied (2026-12-08, EH-M5)

**What was measured (the published book, `site/data/customers/*.json`, read 2026-12-08).** For
each page with a `moved_out` or `churned` timeline row, I counted its `collections_*` reaction-chain
rows dated after the earliest such row. Pages are per commodity account, so the journey count is
639, not the Expert Hour's 557.

| stage after supply ended | rows | accounts |
|---|---|---|
| prepayment_or_debt_agency | 38 | 38 |
| prepayment_withheld | 38 | 38 |
| final_notice | 37 | 37 |
| write_off | 37 | 37 |

So every closed account whose journey reached the 90-day rung after it left was issued the rung, and
the Consent gate then withheld the meter (38 = 38). Example: OCC-86ff01fa0246 moved out on
2018-11-03, got a final notice on 2019-01-16 and the prepayment-or-agency rung on 2019-02-19.

**Cause.** `note_supply_ended` was read only by the Consent gate (a premise action). The rungs
themselves are labels the ladder entered from the bill's age, whether or not the account was still
supplied.

**Fix.** A new hold ground, `HELD_SUPPLY_ENDED`, in `_escalation_grounds`. Control:
`tests/company/billing/test_a_closed_account_leaves_the_on_supply_ladder.py`. One partition: a
supplied account reaches every rung, and a closed one is held, offered a plan, and written off.
Mutation-proven both ways: dropping the ground reds it, and so does `>=` for `>` (a rung on the last
day supplied stands).

**Prediction, written before the next book is run:** on the first book built from a tree containing
this change, the count above reads 0 for `final_notice` and `prepayment_or_debt_agency` dated after
the move-out. `prepayment_withheld` after the move-out also reads 0, because the rung that made the
offer is no longer entered. The run result's `collections_escalations_held` carries rows with ground
`supply_ended`, about 75 in number (one per withheld rung per journey: 37 + 38). Any non-zero
remainder must name its reason. The likely one is a journey that already stood on the 90-day rung
when it left, where a later missed bill re-runs the rung's Consent decision and records
`prepayment_withheld`.

**Disposition:** fix landed with this finding. The book reading is handed on.

## The book reading, launched 2026-12-08 (not yet graded)

No published book carries 24a3e1f222 yet: the newest, `c8a455f9d1`, was built at 372beda92f (1 Dec),
and the PSR-hold probe still in the queue (`psr-hold-book-2017h1`) is pinned to b4435cb97c, also from
before the fix. So I launched a plain full book at origin 4ab3d82071, which carries both 24a3e1f222 and
the PSR wiring 1adcbe0590: long job `ep4-leaver-hold-book-4ab3d82071`, 200 min expected, 12.5 GB
declared peak. It is queued behind three book jobs. The job builds customer pages from its own run in
its own worktree and writes `/var/tmp/se-leaverbook-4ab3d82071/count.json`, then the artefact
`book_done.txt`.

**Counter checked against the reading above before launch.** `/var/tmp/se-leaverbook-4ab3d82071/count.py`
takes the earliest `moved_out`/`churned` row in `timeline` and counts `collections_*` rows in `reaction_chain`
dated after it. On the committed pages at 4ab3d82071 it reads final_notice 37, prepayment_or_debt_agency
38, prepayment_withheld 38 and write_off 37, the table above exactly (326 pages carry a leave).
On the SHARED tree's working copy of `site/data/customers` it reads 31, 33, 33 and 35 over 312 pages.
Some lane has regenerated those pages in place and not committed them. That copy is not the published
book, and it is not graded here.

The prediction above stands as filed. It is also the PSR reading's prediction for this book: the held
rows on ground `priority_services_register` are read off the same run (the 2017-H1 probe pre-registered 2;
no full-book figure was filed, so the full-book count is a reading, not a grade).

**Redrawn 2026-12-08 ~19:30 and not re-run.** The continuation `ep4-read-the-leaver-hold-on-a-book` was
drawn again while the job above is still queued (no `book_done.txt` yet). The grading it asks for is the
successor `ep4-grade-the-leaver-hold-book`, held on that artefact; a second book over the same seeds
would add nothing. This id is released and retired in favour of the successor.

## Graded 2026-12-09 on the 4ab3d82071 book: the zeros hold, the held count is 118, not about 75

**The page-side counter could not fire on this book, so it is not the reading.** The job's driver built
pages with `generate_customer_data` only and never ran `generate_customer_reaction_chain`. None of the
973 pages it wrote carries a `reaction_chain`, so `count.json`'s empty `after_leave_rows` is a zero
nothing could have broken, not a grade. Its 136 "pages with a leave" is also not comparable with the
filed 326. A page-side count on a future book must run the reaction-chain step first.

**The reading instead: the run's own journeys** (`run_output.json` `collections_journeys`, each stage
dated). For each account, the leave date is the earliest of `home_move_outs.move_date`, a `churned`
`customer_events` row and a `churned` `svt_departures` row, with a gas id folded onto its billing
account. That gives 353 accounts with a leave, carrying 275 journeys. The script that does this is
`/tmp/ep4_leaver_count_from_run.py` (not committed, a one-off reading).

| stage | after the leave (predicted) | after the leave (read) | on or before the leave |
|---|---|---|---|
| final_notice | 0 | **0** | 16 |
| prepayment_or_debt_agency | 0 | **0** | 9 |
| prepayment_withheld | 0 | **0** | 9 |
| write_off | (not predicted) | 63 | 0 |

The three zeros **hold**, and they could have failed: the same accounts reach every rung while still
supplied (the right-hand column). The 63 post-leave write-offs are the closed-account route working
(`closed_account_unpaid_a_year_after_its_final_bill`). The arrangement and plan offers after the leave
(58 and 52) are the route the fix sends a leaver down.

**The held count misses the prediction: 118 rows on `supply_ended`, against about 75.** They are 58
final_notice and 60 prepayment_or_debt_agency rows over 61 journeys on 61 accounts. 57 journeys hold
both rungs. The other four are named:
- **ACC-SYN-2016-037, -276, -579** hold only the agency rung. Each received its final notice while still
  supplied (2020-02-06, 2017-06-13, 2020-03-12), then left, and the agency rung was held. This is the
  remainder the prediction guessed at, but it shows up as a held row, not as `prepayment_withheld`.
- **ACC-SYN-2016-040** holds only the final notice (2018-10-15). The journey cured nine days later,
  before the agency rung fell due.

So the hold fires once per rung a leaver would have reached, which was the prediction's mechanism. The
size was wrong because I took "about 75" from the 1 Dec book's 37 + 38. **That is my error, and I am
correcting it here.** That book is not this book: this book has 353 accounts with a leave on the run's
own record, and its pages were drawn from another population. I cannot yet say how much of 118 against
75 is the population and how much is anything else. Nothing here asks for the number. The mechanism
reading (one held row per rung reached, zero rungs issued) is the claim, and it holds.

**Priority Services Register hold, from the same book (a reading, not a grade):** 24 held rows on ground
`priority_services_register`: 14 final_notice and 10 prepayment_or_debt_agency, over 14 journeys on
10 accounts. The 2017-H1 probe pre-registered 2. That was a half-year window, so it does not scale to
this figure.

**Disposition:** graded. EH-M5's fix is confirmed on a book. The item `ep4-grade-the-leaver-hold-book`
is closed by this section.

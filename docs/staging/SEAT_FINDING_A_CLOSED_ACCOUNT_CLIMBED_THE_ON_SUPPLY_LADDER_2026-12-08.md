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

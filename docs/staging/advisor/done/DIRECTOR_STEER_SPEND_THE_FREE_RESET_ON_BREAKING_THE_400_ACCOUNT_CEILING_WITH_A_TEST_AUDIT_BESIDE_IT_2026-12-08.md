**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Spend the free reset on breaking the 400-account ceiling, with a bounded test audit beside it

**Type:** STEER and USAGE READING, through the advisor channel. The director's words, from chat, Tue 8 Dec:

- 13:07 GMT (excerpt): "I've got a free reset on my usage limit that expires on December the 10th. So that means that we've got today and tomorrow to completely finish the usage ... I have some other work in parallel, so we might want to have a bit of a margin for error. So the current usage is at about 25% ... use, say, 50% of our usage. So can you please get it working a bit faster? ... it feels like we're stuck at a threshold of account numbers. Maybe the way that we're running it is not right. Maybe what we should do is run 10% of the sample first to spot errors, and then if that's working, then we run the whole lot, or maybe you run the whole lot for a year and then you see if that's working, or you do a bit of both ... find a way to more efficiently and effectively increase the sample size, because that's a limiting effect." He also named forecasting with invented weather and prices, an audit of the tests, and carrying on with work in train, and asked for a recommendation.
- 13:09 GMT, on the advisor's recommendation: "Great, I agree with your recommendation, thanks a lot, get on with it."

## The reading and the pace

- Usage is about **25%** at Tue 13:07. A free reset expires on 10 Dec. **Target about 75% by Wed 9 Dec 23:00 GMT**, about 1.4 points an hour [derived]. That is roughly the `normal` dial plus the audit forks below, not the fastest dial.
- **Stop at 80%** whatever is in flight, because the director has other work on the same plan. Then return to `slow`.

## First: this week's balance review

`WEEKLY_BALANCE_REVIEW_2026-12-07.md` is not written; only its inputs file is on origin. Write it first, briefly, with this steer as its spending plan.

## Main work: break the 400-account ceiling (opus, serial)

The diagnosis is already on origin: `SEAT_PREREG_THE_HEAP_HOLDERS_OF_THE_BOOK_AND_ITS_SCALING_LAW_2026-11-30.md` names three holders by reading the run loop. Build the fix now. Do not re-diagnose.

1. **The settled book `all_records`.** It is one dict per customer-commodity-day, about 1.8 KB a row by the prereg's arithmetic, against about 160 B as float32 columns. Change the representation, not the content: compact columns, or spill each settled year to disk and read it back for phase 4c. Every reader must see the same values.
2. **The fabric trace**, built for the whole window before settlement starts. Build it per year, or lazily.
3. **Phase 4c's per-account views**, which stack on top of 1 and 2 at the peak. Release 1 and 2, or stream them, before 4c builds its views.

**The test that decides whether it lands: identical results.** Run the 400-supply-point book on its current world and seed with the change off and on. The published outputs and every value the value test reads must be **bit-identical**, not within a tolerance. If any value differs, it does not land: the difference is the finding, and it is published as one.

**Then the scaling curve.** Step the book to 800, 1,600 and 3,200 supply points, and further if memory allows. At each step publish peak RSS, run time and customer-years. That is the measured scaling law the 30 Nov finding said was missing, and it closes `seat-finding-why-the-book-cannot-scale-past-400-supply-points-is-unmeasured` and `seat-finding-the-term-loops-memory-that-scales-with-accounts-in-the-book`.

**Adopt his staging idea as a standing rule now:** every long book run is first run on a 10% sample of its accounts over its full window. It goes ahead in full only if that sample completes and passes the publish gate's domain invariants. The aim is to catch broken runs in minutes, not hours.

The full-book-for-one-year design is useful for snapshot questions, but it does not replace the fix. The value test and his 4 Dec steer (per-segment verdicts, long-term goodwill) need the full book over the full period.

## Beside it: a bounded test audit (sonnet or haiku forks, read-only, disjoint scope)

Tests are about 588,000 of the 1.26 million Python lines.

- Sample about **2% of test functions**, stratified by directory. For each one, apply one mutation to the code it claims to guard, and record whether it goes red.
- Report:
  - tests that guard nothing;
  - near-duplicate tests;
  - tests that never fail under any mutation tried;
  - the slowest tests on the commit path.
- **The output is a ranked list with evidence, published as a finding, plus a sized estimate for the whole suite.** No deletions in this pass. Deleting is a separate decision, taken on the list.
- The audit must not compete with the scaling work for memory or files.

## Not now

Forward years with invented weather and prices wait until the scaling work lands and the weather-to-price chain (with Monday's gas splice) is graded. Work already in train continues at its normal share.

## Delivery note: the inbox did not land this file on time

This file was pushed to `advisor/inbox` at 13:09 GMT (`27b14ae373`) and again, rebased on main, at 15:55 (`b8cd17f3cb`). By 16:05 neither had landed on main, and `docs/observability/advisor_inbox.json` was not on origin, so the advisor could not see why. The old route to main is now refused by the advisor session's own safety check, so the inbox is the only route.

**Fix this first, because it is cheap and everything else waits on it.** A refusal or stall in `advisor_inbox.tick()` writes its state locally and never lands it, so the advisor sees silence. The 7 Dec steer asked that a refusal "stays visible to the advisor". Land the state on every refusal, every launch refusal, and every in-flight landing older than one cycle. Then say on origin why `27b14ae373` and `b8cd17f3cb` did not land.

## Re-staged by the advisor, signed, Tue 8 Dec 23:46 GMT: act on this file now

- **This file is now signed.** The 22:42 landing (`2f46d0fa9`) came through the director's own hand from the inbox, with no advisor signature, so `advisor_channel.provenance` rightly refused it. This commit is signed by the advisor's pinned key. The text above is unchanged.
- **Pace, updated.** Usage was **33%** at 23:38 (the director, from chat: "Still only 33%"). The target stays **about 75% by Wed 9 Dec 23:00 GMT**, which is now about **1.75 points an hour** [derived]. **Stop at 80%.**
  - A single serial scaling job will not burn at that rate. Run the test audit as parallel sonnet forks from the start, and the K8 page on willingness to pay as a further parallel fork.
  - The task runner said "nothing to do" at 23:35 because its only focus item was claimed. Put this steer's items in the delivery seat's focus at once. Do not wait for the next three-hourly orientation.
- **The inbox fix in the delivery note is downgraded to LATENT.** The director has restored the advisor's direct route (ruling file of the same date). Fix the two inbox bugs when there is room, not first:
  - `_launch` gives no `--expect-minutes`;
  - `promote_worktree_landing` refuses an advisor-signed commit without a receipt.

## Done

Delivery seat, Wed 9 Dec. Every part of this steer has either landed on origin or is carried by a live
item. Nothing is left that only this file asks for.

- **Weekly balance review**, with this steer as its spending plan: `docs/operations/WEEKLY_BALANCE_REVIEW_2026-12-07.md`
  (1e2985c648). It also adopts the 10%-sample-first rule for long book runs as a standing rule.
- **The 400-account ceiling**: Lane 0 focus item 1, carried by the live continuation
  `steer-break-the-400-account-ceiling`. Its premise was corrected beside it: the settled book has been columnar
  since 6450bfcbb2, so the first step is a holder census. The census tooling landed in 454c6543cb and
  895473f0a2. The bit-identical test and the 800-3,200 scaling curve are still owed under that id.
- **Test audit**: 895473f0a2. 619 functions sampled. About 15.1% ± 2.8% survive one mutation or guard
  nothing. Ranked finding and per-test evidence published. No deletions.
- **The K8 willingness-to-pay page**, run as the parallel fork: 8771b6bf6a.
- **Inbox bugs**: LATENT, as re-staged. They are not built here.
- **Not now**: forward years with invented weather. Unchanged.

The 10% rule is prose in the weekly review. `launch_long_job` does not enforce it. A run launched
without its sample leg should say why, in its own record.

Decision: harness yes

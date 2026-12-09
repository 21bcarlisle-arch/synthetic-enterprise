# Weekly balance review for the week from Mon 7 Dec 2026

*Delivery seat, written Tue 8 Dec ~23:59 GMT, a day late. The director's steer of 8 Dec 13:09
(re-staged signed 23:46) asked for it first, briefly, with that steer as its spending plan. Inputs:
`WEEKLY_BALANCE_REVIEW_2026-12-07_INPUTS.md`.*

## 1. The spending plan: the free reset (his steer)

- **Usage reading:** 33% at 23:38 Tue (his words, "Still only 33%"). A free reset expires 10 Dec.
  **Target about 75% by Wed 9 Dec 23:00 GMT, stop at 80% whatever is in flight**, then back to `slow`.
- **Main work, serial (opus): make the book's memory roughly flat in book size.** Focus item 1,
  `steer-break-the-400-account-ceiling`. Its premise is corrected beside it: the settled book has been
  columnar since 6450bfcbb2 (8 Oct), so the 30 Nov prereg's holder 1 arithmetic (1.8 KB a dict row) is
  stale. The two named holders explain about 1.3 GB of a ~7 GB peak at 400 supply points, so step 1 is
  a type census, not a fix to a holder already fixed.
- **Beside it, parallel (sonnet): the bounded test audit.** Focus item 2. 619 sampled test functions
  in four isolated-worktree forks, launched 23:55. Output is a ranked finding with a whole-suite estimate.
  No deletions.
- **Standing rule, adopted now:** every long book run goes first on a 10% sample of its accounts over its
  full window, and goes in full only if that sample completes and passes the publish gate's domain
  invariants.
- **Not now:** forward years with invented weather and prices, until the scaling work lands and the
  weather-to-price chain is graded.

## 2. The records share

`tools.product_machinery_split --records 2026-11-30T00:00Z 2026-12-07T00:00Z`: **145 of 294 non-merge
commits, 49.3%**. Under the 50% cap by less than one commit in a hundred, and 15 points over the 34%
target. The 23-30 Nov week was 54.7%. It moved the right way, not far enough. Close-outs still go in the
commit that does the work.

## 3. Shares

**Unchanged** (`weekly_split` in `priority_order.yaml`): correctness 42, supplier_feature 18,
world_feature 15, harness 15, knowledge 10, floor 5. The steer's two items are Lane 0 focus, drawn ahead
of the shares, so moving shares would double-count them. If the scaling work is still open at the 14 Dec
review, harness's share is the first thing to read.

## 4. The learning-loop entry

**A diagnosis was accepted without checking it against the code it described.** The 30 Nov prereg sized
`all_records` as dict rows seven weeks after it became columnar, and the steer built its main work on
that holder. A holder named by reading the loop must be checked against `git log -S` on the holder
before it becomes the plan.

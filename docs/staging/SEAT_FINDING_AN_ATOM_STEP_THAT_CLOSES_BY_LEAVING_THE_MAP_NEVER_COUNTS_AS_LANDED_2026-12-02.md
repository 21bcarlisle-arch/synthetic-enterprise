**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# An atom step that closes by leaving the map never counts as landed, so the share pick cannot leave the supplier row

*Delivery seat executor, 2026-12-02, found while grading the first day after the map cut-over
(`docs/staging/records/SEAT_PREREG_ONE_DAYS_DRAWS_AFTER_THE_MAP_CUT_OVER_AGAINST_THE_SHARES_2026-12-01.md`).*

## What is wrong

`work_items._refresh_derived` marks a written atom step (or knowledge gap) `done` when the map no
longer shows its level gap. It sets `done_evidence` but leaves `closed_at: null`. `next_item()` step 3
counts a landing only when `closed_at >= week_start`. So a map-level move, the thing an atom step
exists to produce, never counts toward its share row.

Live example: `atom-b12-writer-one-reads-its-margin-on-the-unit-rate-so-a-renewal-floor-is-its-true-unit-cost`
is stored `parked` and reads `done` (map shows no gap) with no close time.

## What it does

Almost all `supplier_feature` and `world_feature` work is atom steps. Those rows can only show a
landing through a hand-written `--done`, which nobody writes for a map move. On 2 Dec the pick read
"row supplier_feature furthest below its share (18%, 0 of 25 landed this week)" on every one of 601
draws in the day. The deficit is winner-take-all, so `world_feature` (15%, also 0 landed) and
`knowledge` (10%) were never picked. Each supplier landing would let the next row in; while map moves
go uncounted, the supplier row never gets one.

## The fix, proposed (not built in this turn)

Give a derived close a time. The honest observable is the first read that saw the item leave its
source. `shadow_record()` runs on every draw in the shared tree and could persist the transition with
`closed_at = now` through `transition()`. The error is at most one draw interval, about 2.5 minutes.
Until that lands, `work_items --window` counts these closes apart and prints them ("done with NO
close time"); it does not place them in a window by guessing.

Done means: a map level move shows up in the next draw's "N of M landed this week" for its row, with
a test that fails if `closed_at` is left null on a derived close.

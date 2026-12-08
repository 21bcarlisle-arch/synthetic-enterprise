**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# The first full cut-over week fails because a level move is not a landing, and the 2 Dec fix would not have caught it

*Delivery seat executor, 2026-12-08, from the first full window of the cut-over done test
(`docs/staging/records/SEAT_PREREG_ONE_DAYS_DRAWS_AFTER_THE_MAP_CUT_OVER_AGAINST_THE_SHARES_2026-12-01.md`,
section "The first full window").*

## What was measured

`work_items --window 2026-12-08T11:59:00Z --from 2026-12-01T11:59:00Z` on the shared tree: 18
distinct picked, 13 landed, verdict **fail**. Correctness landed 9 of 13 (Wilson 42%-87%, share
42%, outside) on 2 of 18 picks. Supplier_feature landed 0 of 13 on 15 of 18 picks, for the second
reading running. Harness and knowledge were never picked.

## What is wrong

1. **A level move never counts as landed.** An atom step item is the gap from `level_current` to
   `level_target`. `_refresh_derived` closes it only when the atom leaves the map, and writes no
   `closed_at` even then (the 2 Dec finding,
   `SEAT_FINDING_AN_ATOM_STEP_THAT_CLOSES_BY_LEAVING_THE_MAP_NEVER_COUNTS_AS_LANDED_2026-12-02.md`).
   This week EP5 moved to level 2 on origin (`81dca03e97`) and its step still reads `parked` with a
   target of 3. So the 2 Dec proposed fix (stamp `closed_at` on a derived close) is necessary and
   not sufficient: it would count b12 leaving the map and would still miss EP5.
2. **The 2 Dec finding was closed by moving, not by work.** Its document sits in the shared tree's
   `docs/staging/done/`, untracked, mtime 2 Dec 13:19:58Z, inside an uncommitted bulk staging
   sweep. No work item was written for it and `background/work_items.py` has no commit since
   `f1b536462f`. On origin it is still at the staging root.
3. **Correctness lands outside the draw.** Its 9 landings are findings closed by the lanes that
   filed them; the draw picked only 2 correctness items, both in the week's first hours. The share
   test grades landings, the share pick steers picks, and correctness is the row where the two
   come apart.

## The cause, ranked

Most likely: (1). Step 3 picks the row furthest below its share on landings, supplier can never
land, so every draw goes to supplier and parks rotate the pick within it. (3) follows from it:
the draw never reaches correctness after its first landing, so correctness's landings are all
off-draw. Also possible, not yet separable: atom steps are multi-week units while a finding is
often an hour's work, so equal counts per row are not equal work. That is a definition question
for the done test, not a counting bug, and it is not fixed by (1).

## The fix, proposed

Count a recorded level move as a landing of that atom's row: when the map's `level_current` for a
live atom rises, write a done item for the step that moved (closed_at = the commit time of the map
row), and open the next step. Stamp `closed_at` on a derived close as 2 Dec proposed. Done means:
a re-run of the 1-8 Dec window counts EP5's move under supplier_feature, and a test reds when a
level move leaves the landing count unchanged.

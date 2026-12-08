# Premise spent: a level move counts as a landing in the share draw

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`
**Item:** `a-level-move-counts-as-a-landing-in-the-share-draw`
**Spent by:** 8c8f669f4

Re-measured at draw (2026-12-08) in an isolated worktree on c790fe459:

- 8c8f669f4 builds exactly the asked fix in `background/work_items.py`: `level_move_events()` and
  `items_from_level_moves()` make a rise below target a dated landed step (closed_at = map commit
  time), and a close off the map with a gap takes its last landed step's date (the 2 Dec fix).
- Its commit body carries the 1-8 Dec re-read (correctness 9, supplier 5, harness 4, world 2,
  knowledge 0 of 20; verdict cannot tell yet) and says the prediction was filed first.
- The later dial-draw deletion (f4dc86d86, merged 6005a3a1a) kept both functions; the three
  level/leave tests pass on HEAD.
- `director_concerns --overdue` no longer lists `your-cut-over-done-test-one-day`, so the
  `delivery_lane --landed` rebinding it asked for is not needed.

The remainder is under `grade-the-second-cut-over-window-on-15-dec` (the 15 Dec reading).

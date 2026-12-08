# Premise spent: grade-the-first-full-cut-over-window-on-8-dec

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

Re-drawn 2026-12-08 after the work had landed. Re-measured against origin/main (6005a3a1a8):

- 35393af0f appends the 1-8 Dec window (table, n, verdict **fail**, raw-draw footnote) to
  `docs/staging/records/SEAT_PREREG_ONE_DAYS_DRAWS_AFTER_THE_MAP_CUT_OVER_AGAINST_THE_SHARES_2026-12-01.md`
  and files the cause in `SEAT_FINDING_THE_FIRST_FULL_CUT_OVER_WEEK_FAILS_BECAUSE_A_LEVEL_MOVE_IS_NOT_A_LANDING_2026-12-08.md`.
- 8c8f669f4 (the successor `a-level-move-counts-as-a-landing-in-the-share-draw`) is the fix: a level
  move is now a dated landing. The same record's re-read, with its prediction written first, reads
  **cannot tell yet**, with every row's target inside its interval (supplier 0 -> 5 landed).
- Both landed-signal files exist (`/var/tmp/se-landed-grade-the-first-full-cut-over-window-on-8-dec.sha`,
  `/var/tmp/se-landed-a-level-move-counts-as-a-landing-in-the-share-draw.sha`).
- The `your-cut-over-done-test-one-day` row no longer appears in `for_the_director` on origin/main.
- The next reading (8-15 Dec, the first window the draw itself sees level moves) is carried by the
  continuation `grade-the-second-cut-over-window-on-15-dec`.

Nothing left to build. Released without re-running anything.

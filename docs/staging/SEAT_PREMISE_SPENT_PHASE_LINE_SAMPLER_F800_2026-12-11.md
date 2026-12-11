# The phase-line sampler was drawn after it had landed: disposition, not work (2026-12-11)

**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

*Seat executor, 2026-12-11. Drawn as `phase-line-sampler-f800`.*

The three build legs and the pre-registration are already on origin/main, in 1e02724e5b (checked at draw: it is origin/main's tip;
`/var/tmp/se-landed-phase-line-sampler.sha` names it):

- **(1) In-child line sampler.** `tools/settlement_ceiling_probe.py` `--marks` runs a 0.5 s thread that writes RSS and the innermost
  frame's file:line to `point_*.lines.jsonl` while under 2b's post-loop tail, close_the_books or extraction. No heap walk.
- **(2) Append-only spill.** Phases and folds go out one row per line (`.phases.jsonl`, `.folds.jsonl`), not a whole-list rewrite per mark.
- **(3) No 4c marks inside 2b.** A 4c step called while 2b is running is not marked.
- **Pre-registration.** P29a-e in `docs/staging/records/SEAT_PREREG_THE_HEAP_HOLDERS_OF_THE_BOOK_AND_ITS_SCALING_LAW_2026-11-30.md`, written before the run.
- **Tests.** `tests/tools/test_the_ceiling_probe_names_the_line_each_phase_climbs_on.py`: each defect has a test that goes red under its own mutation.

The successor this item's tick wrote, `phase-line-sampler-f800-run`, carries what is left: launching the 800-founder point
(budget 10,000, marks only) on that sha. Its gate file already exists, so it can be drawn. Nothing was re-run or rebuilt here, and the
800 point was NOT launched from this turn, so there is no second copy over the same seeds. 3,200 is still refused (P27).

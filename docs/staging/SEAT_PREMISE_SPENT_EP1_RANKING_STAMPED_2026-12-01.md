# Premise spent: ep1-ranking-is-stamped-by-every-seed-family-member

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

Re-drawn 2026-12-01 after the work had landed. Re-measured against origin/main (7f1c516a7):

- e8aed6d01 adds `ep1_ranking` to `tools/seed_family.py` member (line ~799) and pools it in readout
  as `ep1_within_segment` via `pool_b11`; control and three mutations in `tests/tools/test_seed_family.py`.
- 7f1c516a7 fixes the prereg's two open definitions (appended below Result) and arms
  `longjob-ep1-m7-held-back-e8aed6d01` (seeds 61113-61118), behind
  `/var/tmp/se-d48-flip/run_output_on.json`, 36 h deadline. Its queued unit is `active (running)` now.
- The grade is carried by successor `ep1-held-back-ranking-graded-on-the-six-m7-seeds`, held behind
  `/var/tmp/se-ep1m7/readout.json`.

Nothing left to build. Released without re-running anything.

**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# test-audit-20pct-batch-b1 is done; its remainder is carried by test-audit-20pct-b1-guards-nothing

**Occasion:** the item was drawn again at about 10:55Z on 9 Dec, after its work had landed.

**What landed under it:**
- `7ccf6e5095` graded all 627 tests in batch b1: 552 killed, 47 survived, 22 guard nothing, 6 error.
  It repaired 24 of the 26 missing-assertion survivors, and proved each repair by re-running its own
  mutation and seeing it go red.
- `5baf06a5f9` made the first three repairs.

The rows are in `docs/observability/test_audit_20pct_b1_2026-12-09.json`. The finding is
`docs/staging/SEAT_FINDING_TEST_AUDIT_20PCT_BATCH_B1_REPAIRS_24_OF_26_MISSING_ASSERTIONS_2026-12-09.md`.
The landed signal `/var/tmp/se-landed-test-audit-20pct-batch-b1.sha` reads `e29b045be1`, which is on
origin/main.

**What is left, and where it lives.** The live continuation `test-audit-20pct-b1-guards-nothing` names
everything that is left:
- the 22 tests that guard nothing, each to be deleted or repaired;
- the two unrepaired missing-assertion survivors (303 and 498).

Its done-means is the item's own remaining done-means. **So this item is released, not re-worked.**

**The second continuation is separate work, and it is already in another lane's hands.**
`wire-the-need-weights-into-the-value-run` waits on `simulation/household_need_weights.py` reaching
origin. That module's landing was attempted in unit `longjob-land-se-seat-executor-1796812062`, which
was refused at 10:52Z. The gate went red on three tests:
- 9 bare world constants in the module, in
  `test_a_world_constant_cites_its_anchor_or_is_a_labelled_range`;
- `test_a_control_reads_python_as_code::test_the_floor_holds_and_no_row_is_stale`;
- the B7 coupled-pair plain name, in `test_harness_page_figures`.

At 10:53Z another session started re-landing it from `/var/tmp/hnw-land` (pid 2961509). That session
also edited the K8 page. This turn did not touch the module, so the landing is not run twice.

**A caveat for whoever draws the wiring.** The signal file that `wire-the-need-weights-into-the-value-run`
waits on ALREADY EXISTS. It was written by b1's own landing, not by the need-weights landing. So the
draw will release that continuation before the module is on origin. Its WHAT already says to confirm
that the module is on origin/main first. Do that.

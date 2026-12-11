# The door's unchanged-vs-landed fix was drawn after it had landed: disposition, not work (2026-12-11)

**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

*Seat executor, 2026-12-11. Drawn as `the-door-says-unchanged-not-already-landed`.*

Both changes, and a control for each, are already on origin/main in 3756c27721 (checked as an ancestor of
origin/main at draw time):

- **(1) An unbound path equal to origin is tagged `unchanged from origin`.** `delivery_lane._origin_tag` /
  `direction_path_check.grade_item`. Control: `tests/background/test_equal_to_origin_is_spent_only_when_bound.py`.
- **(2) A commit that touches none of the item's subject is a `prerequisite`.** `delivery_lane.landing_event`.
  Control: `tests/background/test_a_commit_that_misses_the_subject_is_a_prerequisite.py`.

The commit reports that all 10 mutations fire. Re-run at draw time, both controls pass on HEAD (5 passed).
The remaining step, marking the two wrong rows corrected, belongs to the successor this item's tick wrote,
`mark-the-two-door-rows-corrected`. Its gate file `/var/tmp/se-landed-the-door-says-unchanged-not-already-landed.sha`
exists and holds 3756c27721, so that successor can now be drawn. Nothing was rebuilt.

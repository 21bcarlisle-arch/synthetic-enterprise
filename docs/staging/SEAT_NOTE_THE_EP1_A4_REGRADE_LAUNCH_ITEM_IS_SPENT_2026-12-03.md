**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# The EP1 A4 re-grade launch item was drawn again after its work was done; the reader item now carries the rest

`the-ep1-a4-regrade-launches-after-the-rankq-regrade` was drawn again at about 03:30Z on 3 Dec. Each of its four
steps was found already done (re-read on this draw, not taken on trust):

1. **The worktree.** `/var/tmp/se-ep1a4-refit-wt` is at `030f1838c1` (the sha in
   `/var/tmp/se-fix0-anchor-refit-landed.sha`), detached and `git worktree lock`ed.
2. **The pin.** §7 of `SEAT_PREREG_THE_A4_EP1_REGRADE_ON_THE_FIXED_DICE_AND_THE_REFIT_WORLD_2026-11-27.md` is on
   origin/main in `a184c0cb0e`. It shows the re-ported patch is the empty diff.
3. **The run.** `longjob-ep1-a4-regrade-refit-fix0-queued` has been active since 00:08:53Z, queued behind the rankq
   re-grade. Its output root is `/var/tmp/se-ep1a4-refit-out`.
4. **The reader.** It is the continuation `the-ep1-a4-regrade-is-read-on-the-refit-world`, held until
   `/var/tmp/se-ep1a4-refit-driver/grade_ep1.out` exists.

Nothing is relaunched, because relaunching would put a second copy over the same seeds. The claim is released, and the
reader item carries everything that is left.

## Reverse

Delete this note. It changes nothing else.

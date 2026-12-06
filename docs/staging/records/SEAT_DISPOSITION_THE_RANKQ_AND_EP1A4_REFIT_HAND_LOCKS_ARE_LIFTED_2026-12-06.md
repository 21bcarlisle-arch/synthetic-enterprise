# The rankq and ep1-a4 refit worktrees' hand locks are lifted

**Severity:** low (disposition, no new work)
**Item:** unlock-the-rankq-and-ep1a4-refit-hand-locks

Drawn 2026-12-06. The two commits the item cites (030f1838c1, 6296a34bb2) were already on origin, but the
locks were still in place, so the work had not been done. Checked first:

- `/var/tmp/se-ep1a4-refit-out/ep1/member_13131_14141.json` exists (09:04 today). `grade_ep1.out` ends `rc=0`,
  with the verdict STRADDLE (+0.000 [+0.000, +0.000]).
- `longjob-ep1-a4-regrade-refit-fix0.service` no longer exists. `longjob-rankq-regrade-refit-fix0-repin.service`
  failed with oom-kill on 4 Dec, and the serial rerun wrote `/var/tmp/se-rankq-refit-out/rankq/` on 5 Dec.
  That rerun is graded in `SEAT_RESULT_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-12-05.md`. No process
  holds either tree.
- **Both trees can be rebuilt exactly, so reaping them loses nothing.** In se-rankq-refit-wt, the diff of
  `company/` and `simulation/` is byte-identical to `/var/tmp/se-rankq-refit-driver/refit_rankq.patch`
  (sha256 486c8b6f…, the `tree_patch.diff_sha256` the result record cites). se-ep1a4-refit-wt has an empty code
  diff from 030f1838c1, matching `ep1.patch.sha256`. Both trees' remaining dirt is in `docs/observability/` and
  was written by the runs themselves.

`git worktree unlock` was run on `/var/tmp/se-rankq-refit-wt` and `/var/tmp/se-ep1a4-refit-wt`. To reverse it:
`git worktree lock --reason '...' <path>`. se-ep1held-wt was left locked, because its lock belongs to
ep1-held-out-replication-can-be-admitted-by-the-box and is released once its readout is graded.

The ep1-a4 STRADDLE readout has no result record yet. That grade belongs to the A4 EP1 re-grade prereg
(`SEAT_PREREG_THE_A4_EP1_REGRADE_ON_THE_FIXED_DICE_AND_THE_REFIT_WORLD_2026-11-27.md`), not to this item.

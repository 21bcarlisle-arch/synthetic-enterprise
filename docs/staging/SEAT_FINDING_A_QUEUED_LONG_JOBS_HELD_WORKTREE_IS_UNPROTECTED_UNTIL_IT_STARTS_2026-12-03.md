**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# A queued long job's held worktree is unprotected until it starts, so salvage can move a pinned run off its base

*Delivery seat, claim `the-ep1-a4-regrade-launches-after-the-rankq-regrade`, 3 Dec 2026.*

## What happened

Two re-grades were queued with `launch_long_job --holds <worktree>`: rankq (`/var/tmp/se-rankq-refit-wt`) and EP1 A4
(`/var/tmp/se-ep1a4-refit-wt`). Both were queued detached at `030f1838c1`. At 01:19:46Z on 3 Dec, `fork_salvage`
committed `SALVAGE(auto)` in both, at `4183896be8` and `07714242a0`. Each commit carried observability files only.
Neither run had started, so no output was affected. The code diff from the base was still empty, so the drivers' pin
checks would have passed. But each run would have reported a `producing_commit` that is not its pre-registered base.
That fails check §6.1 of the EP1 prereg. At about 03:15Z the seat moved both trees back to `030f1838c1` and ran
`git worktree lock` on them. No process was running in either tree.

> **Correction (3 Dec, delivery seat).** "The code diff from the base was still empty, so the drivers' pin checks
> would have passed" is wrong for rankq. The rankq tree carried a pinned patch (`refit_rankq.patch`, the s.12g rank
> gate ported onto `030f1838c1`; pin `486c8b6f…`) as an uncommitted diff. The hand reset to `030f1838c1` discarded
> it, and the run died on its pin check at 03:33Z (diff `e3b0c442…`, the empty hash; exit 5, nothing run). The
> EP1 A4 tree does pin the empty diff, so it was unharmed. Repair: the patch was re-applied in the locked tree, the
> pin re-measured at `486c8b6f…` by the driver's own `tree_patch()`, and the job relaunched as
> `rankq-regrade-refit-fix0-repin` with the same driver, `--holds` and artefact. It is queued on memory (log
> `/var/tmp/longjob-rankq-regrade-refit-fix0-repin-queued.log`). EP1 A4 stays queued on that artefact, and it was not
> relaunched. The lesson for the fix below: a reset is not a neutral repair for a held tree. Its pin lives in the
> working tree, not in HEAD.

## Why `--holds` did not protect them

`seat_executor.worktree_is_live` leg 3 (`_held_by_a_live_long_job`) honours `holds` only through a `live` record in
`launch_liveness`. A job that is waiting in the queue is deliberately left unrecorded (`launch_long_job`, the
"A JOB THAT IS ONLY WAITING IS NOT STARTED, SO IT DECLARES NOTHING" block, 24 Nov). This is correct for memory
admission, but it also means a queued job writes no `holds`. At 03:1xZ `launch_liveness.load()` had no row for
either refit unit. The `--holds` help text says the hold lasts "while the unit is active". The queue unit is
active, so the help text does not match what the code does.

## Fix (not built here)

Make leg 3 also honour holds declared by an active `-queued` unit. One way is to write `holds` to a queue-side
record that carries no peak. The other is to make `launch_long_job` run `git worktree lock` on each `--holds`
tree, because salvage already skips locked trees (`fork_salvage.salvage_all`, the 20 Nov cut012 note). The lock
is the smaller of the two. It needs a matching unlock when the unit exits.

**Reverse:** `git worktree unlock <tree>` for each of the two trees once its run has ended.

## Fixed (3 Dec, delivery seat, claim `a-queued-long-jobs-held-worktree-is-locked-while-it-waits`)

The smaller fix is built. When `launch_long_job` hands a launch to its queue unit, it now runs
`git worktree lock` on each `--holds` tree, with the reason `held by queued long job <unit> ...`.
Both units carry an `ExecStopPost` that unlocks only a lock with that exact reason, so a hand lock
stays as it was found. The queue unit's release does nothing while the job unit is live, because the
queue unit exits the moment the job starts and the job unit then holds the lock until it exits,
whatever its result. The `--holds` help text now says this.

Control: `tests/background/test_a_queued_long_jobs_held_tree_is_locked_while_it_waits.py`. It
queues a job holding a scratch worktree with an uncommitted diff and runs `fork_salvage.salvage_all`,
with the liveness leg forced to not-live so that only the lock protects the tree. It asserts that
HEAD and the diff are unchanged. A partition leg shows that salvage does move the same tree when
nothing is queued. **Mutation:** with the `lock_held_trees` call in `main` replaced by `[]`, two
tests go red. A real `systemd-run` unit carrying the release line unlocked its scratch tree on exit.

Not touched: the live trees `se-rankq-refit-wt`, `se-ep1a4-refit-wt`, `se-ep1held-wt` and
`b8pounds-wt`. Units already queued were launched by the old code and carry no release line, so
their hand locks still need the hand unlock named above.

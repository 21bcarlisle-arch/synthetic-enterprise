**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# A pre-registered decider slipped with nothing to draw it (2026-12-03)

Found by the delivery seat on 3 Dec, acting on the director's steer
`docs/staging/advisor/DIRECTOR_STEER_RUN_THE_OVERDUE_CLAUDE_MD_GOLDEN_SET_NOW_2026-12-03.md`.

## What slipped

Trial E-e's decider is the ten-task golden set, run twice per arm (amendment of 17 Nov to
`docs/staging/records/SEAT_PREREG_TRIAL_E_E_MINIMAL_CLAUDE_MD_AGAINST_THE_FULL_ONE_2026-11-16.md`).
The backlog row said "golden runs before then", meaning before 21 Nov. On 3 Dec no row had run:
`docs/operations/efficiency_e_e_golden_runs.jsonl` did not exist. The only trace was one g06
transcript from 17 Nov, a setup run that produced no row. The live arm ran 21–28 Nov as planned,
so the secondary check happened and the decider did not.

## Why nothing flagged it

The dated step lived only in prose, in the status cell of `docs/operations/EFFICIENCY_BACKLOG.md`
row E-e. Nothing that draws work reads that cell. There was no work item in `docs/work/items/`, no
`seat_continuation`, and no waiter on the runs. Every route by which this tree notices owed work
starts from one of those three. A date written in a backlog's prose is a promise with no carrier.

## The class

This is any pre-registered trial whose decider has a date and no drawable carrier. The likely
population is the `EFFICIENCY_BACKLOG.md` rows whose status cell names a future step ("opens",
"before", "after"), and pre-registrations whose decider is a run nobody has queued.
`docs/staging/records/` holds 751 `*PREREG*` files, and most are WORKER_PREREGs whose run was
queued in the same turn. Nobody has yet counted how many lack a carrier.

## Proposed fix (one leg, not a register)

When a pre-registration or backlog row names a dated decider, the same commit writes its carrier:
a `seat_continuation --hand-off` with `DO NOT DRAW BEFORE <date>`, or a work item. The one control
is a check that every `EFFICIENCY_BACKLOG.md` status cell whose date has passed is either resolved
(it carries a result) or names a live continuation or item id. First prove the check can red by
running it on today's tree, where row E-e would have redded from 22 Nov.

## This instance

All 40 runs were launched 3 Dec 11:05Z as paired user units (`golden-e-e-full`,
`golden-e-e-minimal`), in the same task order so load and time of day fall on both arms alike. The
base is still `18f201c5bf`, as pre-registered: CLAUDE.md has moved 15 lines since and the draft 5,
and both arms share the base. The `6ed962b6ca` promotion defect does not reach the golden runner,
which hides CLAUDE.md with skip-worktree on both arms. The grade is the continuation
`e-e-golden-set-grade-and-per-line-verdict`, held on `/var/tmp/golden_e_e/both.done`.

Correction, beside it: a first launch at 11:03Z started the units without the executor's credential file
(`EnvironmentFile=~/.config/synthetic-enterprise/.env.claude`). All 20 runs it reached ended in
`authentication_failed` with 0 tool calls, inside 90 seconds. Those rows were set aside, not graded
(`/var/tmp/golden_e_e/auth_failed_rows_2026-12-03T1103Z.jsonl`). Each worker now stops on any run
with 0 tool calls.

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# Launch: rankq re-grade a third time, with a serial trace build, after a second OOM (4 Dec 2026)

*Delivery seat, claim `rankq-reruns-alone-at-its-measured-peak`. Same world (030f1838c1), book 61118, pair
13131/14141, driver (`/var/tmp/se-rankq-refit-driver/driver.py`), pin and artefact path as
`SEAT_LAUNCH_THE_RANKQ_REGRADE_ALONE_AT_ITS_MEASURED_PEAK_2026-12-04.md`. One thing changes: `SE_FORK_WORKERS=1`.
The predictions stay where they were filed.*

## The brief's premise was spent, and the measured peak did not save the run

The brief was drawn against the state before 10:32Z: relaunch at `--peak-mb 21500` and take EP1-A4 off its old
declaration. The earlier record did that, and the run went in alone at 10:32:08Z. **It died again**, the same way:

```
Dec 04 16:12:26 ... longjob-rankq-regrade-refit-fix0-repin.service: The kernel OOM killer killed some processes in this unit.
Dec 04 16:12:27 ... Failed with result 'oom-kill'.
Dec 04 16:12:27 ... Consumed 7h 53min CPU over 5h 40min wall clock, 21.4G memory peak, 1.7G memory swap peak.
```

The first death (04:11:10Z: 20.8G peak, 1.6G swap) came 5 h 43 m into the rankq child. This one came 5 h 40 m in.
The death falls at the same point in the run, so it belongs to the job, not to a neighbour. Running alone at its
measured peak did not help, because the peak is larger than the box (24,034 MB guest, 8 GB swap, both full at the kill).

## Why: twelve forked trace workers, priced at 620 MB, each cost about 6 GB

The kernel's task dump at 16:12:26 shows the parent (pid 32697: 6,979 MB RSS plus 1,036 MB swapped, about 8.0 GB)
and **twelve** python3 children, pids 18177–18188, each with about 6,090 MB anon RSS. That is
`simulation/fork_map.py`'s pool. `workers_for` sizes it from free memory at `WORKER_PSS_MB = 620`, which was measured
on 10 Oct on an 80-founder run. Running alone gave it about 17 GB free, so it chose `min(cpu 12, 17000/620)` = 12.
Its own docstring gives the reason that figure does not hold here: reference-count writes un-share every object a
worker touches. Against an ~7 GB parent, each worker un-shares gigabytes, not 620 MB. The 20.8–21.4G "peak" was the
fork width, not the subject's size.

`SE_FORK_WORKERS=1` is the serial path. `fork_map`'s module notes record that the serial and forked builds settle an
identical book: 39,178 settled records, events, treasury path and verdicts, with matching digests (8 Oct). So the
change costs time, not the run's subject. The pin is unaffected, because it is an environment variable and not tree
code. **Prediction, filed before the run:** peak under 10 GB, and wall time longer than the 5 h 40 m forked
attempts. The record is wrong if the unit's memory peak exceeds 12 GB.

## What changed (all reversible)

| | |
|---|---|
| rankq | Queued as job `rankq-regrade-refit-fix0-serial` with `--setenv SE_FORK_WORKERS=1`, `--peak-mb 20500` and `--wait-for-pid` on the running etarms2 s3 arm. The 20,500 is an upper bound and is kept there on purpose. Admission at 21,500 could never start this run: the daemons' ~2.1 GB plus 21,500 exceeds the 23,010 MB budget. At 20,500 the job is admitted once the arm ends, and it leaves under 0.5 GB of admission room, so nothing sizeable starts beside it. Artefact unchanged: `/var/tmp/se-rankq-refit-out/rankq/member_13131_14141.json`. The twin is kept on disk (3 Dec 22:28Z), so only the rankq child runs. |
| etarms2 | The thaw waiter fired at 16:14Z when rankq died, and the s3 `flat` arm ran and finished at 17:25Z. `longjob-etarms2-s3-all-on-ending-term` started at 17:25:58Z and **is left running**. `longjob-etarms2-driver` is **frozen** again, so drive.sh cannot start the next arm. A new waiter, `se-thaw-etarms2-after-rankq-serial`, thaws it when the serial rankq unit (and its queue) is no longer active. The 12 h follower-deadline cost from the earlier record applies again: a thawed follower past its deadline makes drive.sh write a named `grade.rc`, and a re-run resumes from the missing arm. |
| EP1-A4 | It runs the same arms' code on the same book, so it would die the same way at 21,500. Its queue was stopped before it had run anything. It was re-queued with an identical argv plus `--setenv SE_FORK_WORKERS=1`, `--peak-mb 20500` (at 21,500 admission could never start it, for the reason given in the rankq row), and this record as the one asserting it live. It still awaits the rankq artefact, and its `run.sh` still waits while any `longjob-rankq*` unit is active. |

**Reverse:** `systemctl --user stop longjob-rankq-regrade-refit-fix0-serial longjob-rankq-regrade-refit-fix0-serial-queued
se-thaw-etarms2-after-rankq-serial; systemctl --user thaw longjob-etarms2-driver`.

**For the class:** `WORKER_PSS_MB` is a per-worker constant for a cost that grows with the parent. A finding is owed
to size workers from the parent's own RSS. It is not fixed here: a bounded run turn changing `fork_map` would also
move the pin of every run on the base.

## State at landing (17:58Z)

`longjob-rankq-regrade-refit-fix0-serial` is active as a `tools.wait_for` on pid 4042655, the s3 arm. Its environment
carries `SE_FORK_WORKERS=1`. `longjob-etarms2-driver` is `FreezerState=frozen`, `se-thaw-etarms2-after-rankq-serial`
is active, and `longjob-ep1-a4-regrade-refit-fix0-queued` is active at `--peak-mb 20500` with `SE_FORK_WORKERS=1`,
awaiting the rankq artefact. The artefact directory is still empty.

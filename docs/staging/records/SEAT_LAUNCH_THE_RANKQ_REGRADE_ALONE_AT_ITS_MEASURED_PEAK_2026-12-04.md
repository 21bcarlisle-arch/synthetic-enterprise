**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# Launch: the rankq re-grade again, alone, at its measured peak (4 Dec 2026)

*Delivery seat, claim `rankq-reruns-alone-at-its-measured-peak`. Same world, book, pair, driver and pin as
`SEAT_LAUNCH_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-12-02.md`. Only the declared peak and the ordering
change. The predictions stay where they were filed and are not touched here.*

## Why it died

Its subject did not kill it. The size it declared did. The repin unit (`longjob-rankq-regrade-refit-fix0-repin`, started
2026-12-03T14:34:03Z) declared `--peak-mb 11800`. From the journal:

```
Dec 04 04:11:10 ... The kernel OOM killer killed some processes in this unit.
Dec 04 04:11:11 ... Failed with result 'oom-kill'.
Dec 04 04:11:11 ... Consumed 18h 12min CPU over 13h 36min wall clock, 20.8G memory peak, 1.6G memory swap peak.
```

`MemoryPeak=22409527296` B (20.9 GiB). The twin arm finished at 22:28Z and its member and control files are on disk,
so the driver keeps it. The rankq child had run 5 h 43 m when it was killed. The declaration was about 9 GB short. *Correction, 4 Dec 17:58Z: wrong diagnosis. The relaunch at 21,500 died the same way 5 h 40 m in (21.4G, 1.7G swap, 16:12:26Z). The peak was `fork_map`'s twelve trace workers, not the job: see `SEAT_LAUNCH_RANKQ_RERUNS_SERIAL_AFTER_A_SECOND_FORK_OOM_2026-12-04.md`.*
Admission had counted the job at 11.8 GB, so it let other work in beside it. The etarms2 driver had been held behind
rankq, and its s2 arms started one minute after the death (04:12:19Z).

## What changed (all reversible)

| | |
|---|---|
| rankq | Relaunched as job `rankq-regrade-refit-fix0-repin` with `--peak-mb 21500`. That is the measured 20.8G plus about 0.7 GB, and it fits the 23,010 MB budget only with the box otherwise near-empty, so admission cannot start anything sizeable beside it. Same ExecStart (`python3 /var/tmp/se-rankq-refit-driver/driver.py`), workdir `/var/tmp/se-rankq-refit-wt` and PYTHONPATH. The pin was re-read before launch: `git diff --binary 030f1838c1 -- <CODE>` = `486c8b6f…`, which equals `refit_rankq.patch.sha256`. Artefact path unchanged: `/var/tmp/se-rankq-refit-out/rankq/member_13131_14141.json`, so every held continuation still reads it. Only the rankq child runs, because twin is kept. |
| EP1-A4 | The queue unit `longjob-ep1-a4-regrade-refit-fix0-queued` (pid 71319) declared **11800, not 1** as the brief said. Its argv, read from `/proc/71319/cmdline`, says `--peak-mb 11800`. Its `--asserted-live-by` named `SEAT_LAUNCH_THE_EP1_A4_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-12-03.md`, which exists neither on origin nor in the shared tree. The number 11800 is the same one rankq died at, and EP1-A4 runs the same arms' code on book 61118, A then ep1. The queue was only waiting on rankq's artefact, so it was stopped, nothing run, and re-queued with an identical argv except `--peak-mb 21500` and this record as the one asserting it live. |
| etarms2 | `drive.sh` cannot be held between seeds: its ordering wait (`after_regrades.py`) runs once, before the loop. It had already handed s3 `flat` to `longjob-etarms2-s3-flat-queued`, which was waiting on the head-green census (11,981 MB). Once the census ended, s3 `flat` and rankq would have raced for the box. **No arm was running.** Both `longjob-etarms2-driver` and `longjob-etarms2-s3-flat-queued` are **frozen** (`systemctl --user freeze`). A waiter unit, `se-thaw-etarms2-after-rankq`, thaws both when the rankq unit is no longer active. |

## A cost, stated before it is known

The s3 queue and drive.sh's follower each carry a 12 h deadline on monotonic time. A freeze does not stop that clock.
If rankq ends after about 18:39Z on 4 Dec, the thawed follower returns 2 and drive.sh moves on to s3
`all_on_ending_term`. The thawed s3 `flat` queue launches at once if the box has room, and otherwise gives up. In the
worst case s3 `flat` has no rc file when drive.sh ends. The final check then writes `grade.rc=8`, naming that arm, and
re-running `drive.sh` runs only the missing arm, because completed arms are skipped by their rc files. That is
deliberate. The alternative is rankq waiting behind about 10 etarms2 arms (about 12.5 h), and EP1-A4 behind that.

Once rankq ends, EP1-A4 (21,500) and the etarms2 arms (7,500) cannot share the box. Admission alone decides the order
between them, and the arms chain within seconds of each other. EP1-A4's queue has 96 h of patience.

**Reverse:** `systemctl --user thaw longjob-etarms2-driver longjob-etarms2-s3-flat-queued`;
`systemctl --user stop se-thaw-etarms2-after-rankq longjob-rankq-regrade-refit-fix0-repin
longjob-rankq-regrade-refit-fix0-repin-queued`. Nothing on origin depends on this run.

## State at landing

`longjob-rankq-regrade-refit-fix0-repin-queued` is queued at 21,500 MB behind the head-green census (11,981 MB
reserved). `longjob-ep1-a4-regrade-refit-fix0-queued` is queued at 21,500 MB and awaits the rankq artefact. Both
etarms2 units are frozen, and `se-thaw-etarms2-after-rankq` is active (log `/var/tmp/se-thaw-etarms2-after-rankq.log`).
DIRECTION.yaml's "1 MB" is corrected beside the claim.

## The advisor file drawn with this item

`DIRECTOR_STEER_A_CONFORMED_EVENT_MODEL_THE_BUS_MATRIX_…_2026-12-03.md` was read as signed in 45fd32ae2. 088e56404 adds
only the seat's own "Progress, 3 Dec" section and changes none of his words. It is **not** moved to `done/` here. Its
outcomes 2 to 4 are still owed. The archive-question gate refuses `done/` until questions bc91c6327ca3 and 4de58c38c076
are disposed. Focus row `bus-matrix-steps-1-2-and-the-dead-edge-reporter-reach-origin` owns that landing and that move.

## Confirmed running (4 Dec, 11:17Z, re-drawn turn)

The queue admitted rankq once the census ended. `longjob-rankq-regrade-refit-fix0-repin` has been active since
**10:32:08Z**, and `.launch_records.json` row 895 records it at `peak_mb 21500.0`, asserted live by this record. At
11:17Z the unit held 4.3 GB (peak so far 7.1 GB), and the box had 17.5 GB available. `longjob-etarms2-driver` and
`longjob-etarms2-s3-flat-queued` are still `FreezerState=frozen`. `se-thaw-etarms2-after-rankq` is active.
`longjob-ep1-a4-regrade-refit-fix0-queued` runs `--peak-mb 21500`, read from its live ExecStart. Its artefact directory
`/var/tmp/se-rankq-refit-out/rankq/` exists and is still empty, which is the file the held continuations wait on. Nothing
else was changed on this pass.

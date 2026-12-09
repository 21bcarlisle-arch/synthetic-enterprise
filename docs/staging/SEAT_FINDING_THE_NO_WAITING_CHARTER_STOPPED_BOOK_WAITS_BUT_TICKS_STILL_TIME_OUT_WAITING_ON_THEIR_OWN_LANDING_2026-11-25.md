**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted` (direction item `grade-the-no-waiting-in-a-tick-charter-prediction`)

# The no-waiting charter stopped ticks waiting on books, but 30 ticks still timed out waiting, mostly on their own landing (2026-11-25)

*Delivery seat, 25 Nov 2026 ~09:10Z, claim `grade-the-no-waiting-in-a-tick-charter-prediction`.
This grades the pre-registration in
`docs/staging/SEAT_FINDING_THE_D5_ROW_TOOK_FOUR_TICKS_BECAUSE_TWO_OF_THEM_ONLY_WAITED_2026-11-18.md`,
written for the charter paragraph landed in 2f5881869 (18 Nov 03:49Z).*

## Window and sources

- `docs/observability/seat-executor-log.md` from line 8427 (18 Nov 01:46Z, the last entry before
  2f5881869) to 25 Nov 09:04Z. That covers 208 RUNNING ticks.
- The 30 transcripts under `~/.claude/projects/-var-tmp-se-seat-executor/` for the ticks the log
  marks `did not finish inside 5400s`. Each was matched to its log entry by a start time within 4 min.
- **The measure** is the one the 18 Nov finding used. A wait is a foreground Bash call that runs
  `wait_for`, `sleep`, `until` or a polling `while`, or a `Monitor`/`TaskOutput` call. Its duration
  runs from tool_use to tool_result. Each wait was then classified by the text of its command:
  - *own-landing*: `surgical_land`, `promote`, `land*.log`, `longjob-land`, `landed`, `commit`
  - *tests/probe*: `pytest`, `probe`, `gates.out`, bisect logs
  - *book/run*: `book`, `run_complete`, `vt?-` output dirs, `member_`, `control_`, `readout`, `sim-runner`, `publish`
  - *other*: anything else
- The probe scripts were throwaway, in `/tmp/grade_probe/` on this machine, and are not in the repo.

## Grade

**Half 1, "a job-waiting tick hands off with a path embargo and releases": CONFIRMED.** The log has
14 `HANDOFF HELD` entries in the window. In each one, a tick released its claim on a handoff that
named an artefact which did not exist yet, so the draw held it. Many of those artefacts were books
or runs: `/var/tmp/vta-out-flag1/control_55555_66666.json`, `run_complete_20261118T070221Z.md`,
`/var/tmp/vts-out-skip{0,1}/control_11111_22222.json`, `/var/tmp/vtn-driver/grade_new_book.out`
and `/var/tmp/b11m7/readout.json`.

**Half 2, "no tick hits 5400 s with over 80% of its span in wait loops": REFUTED.**
- 30 of the 208 ticks timed out at 5400 s. 25 of those ended `LANDED NOTHING`.
- 22 of the 30 had at least 72% of their span in measured wait calls, and 14 were over 80% (two more sat at exactly 80%). The
  peaks were 95% (`b6bed80f`, 22 Nov 08:56) and 93% (`ad2e5b7b`, 25 Nov 06:59).
- 4 of the remaining 8 look like 0–13% on this measure, but that is because they waited another
  way. Each ran its `surgical_land` in the background and then sat idle for 55–71 min on a
  `queue-operation` gap, waiting for that task's notification.
- **So the refutation holds on its letter.**

**But the subject of the waiting is not the one the 18 Nov finding named.** Here are the wait-minutes
in the 30 timed-out ticks, by subject:

| waiting on | minutes |
|---|---|
| the tick's own landing (`surgical_land` gate / promotion) | **1,301** |
| tests and probes | 345 |
| other | 141 |
| **books and runs** | **0** |

The charter fixed the class it was written for: no timed-out tick waited on a book. The waiting
moved to the tick's own landing. A gated `surgical_land` takes 10–40 min, and a tick that is refused
re-gates and waits again. Three to six such waits fill a 90-minute budget. Ticks did this because
until today there was no legal way to hand a step on when it waited on the tick's *own* landing.
The embargo needs a file. Nothing wrote one when a landing reached origin, and a tick may not write
the file itself.

## What this means for the build the 18 Nov finding named

Its fallback was an executor-side hold: keep a timed-out handoff until the `wait_for --pid` it was
killed under has exited. **That is not the next build.** It targets book waits, and there were none.

The own-landing class already has both of its pieces on origin:

1. **8bd0092e80** (22 Nov 23:23Z). A landing started in a bounded turn runs in its own
   `longjob-land-*` unit, and the executor stands down while that unit holds the worktree. The log
   shows `STOOD DOWN ... a live longjob-land-* unit holds it` from 23 Nov 17:27Z.
2. **55db7de6fd** (25 Nov 09:01Z). The landing unit writes the turn's `SE_LANDED_SIGNAL` file once
   promotion returns 0. The charter now tells a tick to hand on with
   `DO NOT DRAW BEFORE <that path> EXISTS` instead of waiting.

Every one of the 30 graded timeouts came before piece 2. Eight of them came after piece 1 and
still waited on their own landings, because piece 1 kept the landing alive but gave the tick no way
to stop waiting for it. So the class has not been tested against its remedy yet. That needs the
pre-registration below.

The tests/probe minutes (345) are the next-largest share. The charter's ten-minute rule already
covers them, and `launch_long_job` plus a file embargo is the door. No mechanism is proposed for
them until the grade below says whether they persist.

## Pre-registration (written 25 Nov ~09:15Z, before any tick has run on 55db7de6fd)

- **Prediction.** Between 2026-11-25T09:05Z and 2026-12-02T09:00Z:
  - At least one tick lands with `SE_LANDED_SIGNAL` set and hands on with an embargo on that file.
    That shows as a `HANDOFF HELD` naming the signal path, followed by the continuation being drawn
    once the file exists.
  - No tick that times out at 5400 s spends more than 50% of its span waiting on its own landing.
    The measure and classifier are the ones above, and idle background-notification gaps behind a
    backgrounded `surgical_land` count as own-landing waiting.
- **Refuted if** either half fails. If the second half fails, the next build is an executor-side
  rule: once a turn's bound `longjob-land-*` unit is running, the executor ends that turn and holds
  its continuation on the signal file. The turn's own choice would no longer decide it.
- Also report (not graded): the share of timed-out minutes spent on tests/probes.

## Grade of the pre-registration (2 Dec 2026, claim `grade-the-landed-signal-handoff-prediction`)

**Window and sources.** `docs/observability/seat-executor-log.md` from 2026-11-25T09:05Z to
2026-12-02T09:00Z holds 124 RUNNING ticks, 10 of them `did not finish inside 5400s`. The transcripts
are the tick transcripts under `~/.claude/projects/-var-tmp-se-seat-executor/`, matched to their
RUNNING entries by a first timestamp within 4 min. All 10 matched. The measure and classifier are the
ones above, with one addition that is reported separately. A wait that polls a backgrounded task's
`tasks/<id>.output` file is classified by that task's command ("resolved"), not by the poll's own
text. Without that, a tick that backgrounds its `surgical_land` and then polls the output file reads
as "other". The probes are throwaway, in `/tmp/grade_probe2/` (`sig.py`, `measure.py`).

**Half 1, "a tick lands with `SE_LANDED_SIGNAL` and hands on with an embargo on that file": REFUTED.**
Seven ticks in the window ran `surgical_land` with `SE_LANDED_SIGNAL` set. Every one of the seven
files was written with a landed sha, so piece 2 (55db7de6fd) works:

| signal file | written (UTC) | sha | a continuation embargoed on it |
|---|---|---|---|
| `/var/tmp/rev30/landed.sha` | 25 Nov 10:40 | a7778473f7 | none |
| `/var/tmp/se-fix0-window-landed.sha` | 26 Nov 13:39 | daf6029e9c | none (one later row mentions it) |
| `/var/tmp/se-landed-put-the-registry-gas-aq-on-the-meters-own-cell.sha` | 26 Nov 23:16 | 601887d76a | none |
| `/var/tmp/se-capture-one-decision-landed.sha` | 27 Nov 03:56 | aa620cb773 | none |
| `/var/tmp/se-svt-supplied-days-landed.sha` | 27 Nov 07:53 | a64e05ed3c | none |
| `/var/tmp/se-anchor8-base-landed.sha` | 30 Nov 09:27 | c4117de700 | none (the anchor8 grade names it in prose, embargoed on the capture) |
| `/var/tmp/se_landed_b8_would_approach_floor_record.sha` | 30 Nov 19:47 | 6403750a49 | none |

None of the seven ticks handed on with `DO NOT DRAW BEFORE <its signal file>`. The window's 8
`HANDOFF HELD` entries name no file from this list. Four of them name
`/var/tmp/se-fix0-anchor-refit-landed.sha`, the signal of a landing that no tick had started, and
that file still does not exist. That is a different use: chaining on someone else's future landing
rather than ceasing to wait on your own.

**Half 2, "no tick that times out spends more than 50% of its span waiting on its own landing": REFUTED.**

| tick | item | own | tests | books | other | own % of 90 min | all waits % | signal set |
|---|---|---|---|---|---|---|---|---|
| 94550d0c | fix0-2021-anchor-refit-on-the-one-decision-capture | 66 | 0 | 0 | 18 | **74** | 94 | yes |
| a3a71a6a | s3-the-world-settles-electricity-losses-against-s1 | 41 | 10 | 0 | 33 | 45 | 92 | |
| 8ecb85ed | fix0-2021-anchor-lands-with-its-anchor7-capture | 69 | 0 | 0 | 1 | **77** | 78 | yes |
| 3453c9f2 | fix0-anchor-grade-c9ec968c3-reaches-origin | 54 | 24 | 0 | 0 | **60** (49 unresolved) | 87 | yes |
| bc196f9b | b8-flip-the-blind-holdout-on-after-the-five-grades | 40 | 0 | 0 | 10 | 44 | 55 | |
| 2e8b5151 | b8-flip-the-blind-holdout-on-after-the-five-grades | 77 | 2 | 0 | 0 | **86** | 89 | |
| cc1b8c11 | paired-comparisons-share-state-and-disturbance-as-a-class | 13 | 31 | 0 | 18 | 14 | 68 | |
| e5003464 | b8-log-would-approach-on-the-blind-holdout-and-a-floor-rec… | 62 | 0 | 0 | 7 | **69** | 77 | yes |
| 42edab34 | why-the-book-cannot-scale-past-400-supply-points | 13 | 0 | 0 | 68 | 15 | 90 | |
| be6933cf | the-work-system-cut-over-by-friday-4-dec | 68 | 0 | 0 | 7 | **75** | 83 | |
| **total** | | **503** | **67** | **0** | **162** | | | |

Minutes, resolved classifier. Six of the 10 timeouts are over 50% on own-landing waits, and five
are over 50% without resolving the polls, so the refutation does not depend on the addition. Four of
the six had set `SE_LANDED_SIGNAL`, then waited on that very landing until the executor killed them:
the signal was written and the waiting happened anyway. 8ecb85ed's landing reached origin and wrote
its file at 09:27, more than four hours after the tick timed out at 05:05. Only the unit outlived the
turn.

**Also reported (not graded).**

- Tests and probes took 67 of 900 timed-out minutes (7%), down from 345 in the previous window.
- Books took 0 minutes by the classifier, but that zero is the classifier's, not the world's.
  42edab34's 68 "other" minutes are eight ten-minute polls on `longjob-heap-holders-200-e2017*`, a
  memory-scaling run. That is a run wait under a name the book regex does not know, and the
  classifier misses that class.
- The timeout rate fell from 30 in 208 (14%) to 10 in 124 (8%). Both piece 1 and the charter text
  changed inside that span, so I cannot attribute the fall to either.

## What follows

The pre-registration named the consequence: **the next build is the executor-side rule**. Once a
turn's bound `longjob-land-*` unit is running, the executor ends that turn and holds its
continuation on the signal file, so the turn's own choice no longer decides it. The evidence above is
why. Ticks that knew the door (four set the signal) still waited, so more charter text will not move
this. The rule is handed on as `the-executor-ends-a-turn-whose-landing-unit-is-running`.

## The rule, built (2 Dec, claim `the-executor-ends-a-turn-whose-landing-unit-is-running`)

- `bounded_landing.hand_off` no longer follows a running unit. Once the unit is verified running, it
  writes `<unit>.inflight.json` and returns `DETACHED_RC` (75) with the line `LANDING DETACHED to
  <unit> ... END THE TURN`. It still follows a unit that has already exited. A turn that set no
  `SE_LANDED_SIGNAL` gets `default_signal(work_id)` (`/var/tmp/se-landed-<id>.sha`).
- `seat_executor.run_once`: a turn that bound nothing but has a live unit it detached for its own
  claim logs `LANDING IN FLIGHT`, keeps its claim and records itself. `settle_landing_in_flight`
  runs at the top of every later run. Once the unit has exited, it hands the claim back and gives
  the turn the ordinary verdict (`FINISHED` or `LANDED NOTHING`).
- Not built: an executor-side kill of a turn that keeps working after a detach. The tool no longer
  waits, so a turn can only wait now by polling the unit itself. The grade below measures whether
  that happens.

**Pre-registered, graded on the executor log for the week to 9 Dec:** (a) at least one turn logs
`LANDING IN FLIGHT` and is later settled with `landing settled after`, so the branch is taken live;
(b) no timed-out turn spends more than 50% of its span waiting on its own landing (the same
classifier as above). If (b) fails while (a) holds, the next build is the executor-side kill.

## Grade of the rule's pre-registration (9 Dec 2026, claim `grade-the-executor-ends-a-turn-whose-landing-unit-is-running`)

**Window and sources.** `docs/observability/seat-executor-log.md` from 2 Dec 09:06Z to 9 Dec 09:00Z
(log lines 10420-11712 on the shared tree) and the 186 transcripts under
`~/.claude/projects/-var-tmp-se-seat-executor/` that start in that window. The measure and classifier
are the 2 Dec ones, task-output polls resolved to the backgrounded command. The probes are throwaway,
in `/tmp/grade_probe3/` (`measure.py`, `show.py`, `rel.py`).

**(a) "at least one turn logs `LANDING IN FLIGHT` and is later settled": CONFIRMED.** 128 entries read
`LANDING IN FLIGHT` and 126 read `landing settled after`. The first was 2 Dec 10:06
(ep1-held-out-r1-replication-has-a-reader), 22 minutes after the rule landed. Of the 126 settled,
68 are `FINISHED` and 58 are `LANDED NOTHING`. 147 of the 186 transcripts contain a `LANDING DETACHED`
line.

**(b) "no timed-out turn spends more than 50% of its span waiting on its own landing": CONFIRMED.**
Only **1 of 186** turns timed out, against 10 of 124 the week before. That was ab40f344
(b7-grade-the-level-the-built-moves-have-earned, 9 Dec 00:07-01:37), and it spent **0 minutes** on
its own landing. Its 68 waited minutes were all on its own pytest logs (`/var/tmp/b7_tests*.log`).
The classifier files those under "other" because the polled command does not say `pytest`. That is
a test wait, and it is still not an own-landing wait. Across all 186 turns, own-landing waits total
122 minutes, against 503 in the 10 timeouts alone the week before. Under the pre-registration's
rule, the executor-side kill is **not** the next build.

**Also reported (not graded): turns do still poll the unit themselves after a detach, but it costs
little.** Four turns followed their own unit after `LANDING DETACHED`, by `wait_for --pid`, an
`until [ -e <signal> ]` loop or a grep on the unit log: 8ddca7a9 (the rule's own build turn, 23
min), 3c7c2d56 (23), 4f708160 (20) and 71c6190c (2). That is 68 minutes across 147 detached turns,
and none of the four timed out.

**A defect the grade found, fixed in this commit.** Of the 58 settled `LANDED NOTHING`, 45 were real
refusals: 32 `GATE RED`, 10 `MESSAGE GATE RED` and 3 merge conflicts. Their work rightly returns to
the pool. **7 had reached origin and written their signal.** Each unit's binding said `bound NOTHING
to <id>: it is NOT CLAIMED`, because the turn had run `--release` after detaching, as the charter's
hand-off step tells it to. `subject_moved` reads only the binding, so a landing on origin was logged
as an empty turn. One of the seven, ep1-held-out-r1-replication-has-a-reader (f4d7d0a8f), was
`STOPPED` at 10:56 on 2 Dec after "3 empty turns in a row". The other six were re-offered after they
had landed: worker-finding-the-world-wins-a-prospect… 627a6d189, rankq-is-admitted… ceda27cb3,
rankq-reruns-alone… 103d824ca, ep4-the-psr-register… 1adcbe059, steer-break-the-400… 9d2cb3075 and
steer-fix-the-58-tests… 88104e78f. 6 further `LANDED NOTHING` units have no `REFUSED` line and no
signal, and they are not explained here.

The fix: `seat_executor._signal_moved`. When the settle finds no binding, it reads the unit's own
landed signal. The signal counts only if it was written after the turn started and the commit it
names has paths that moved on the shared tree (the same three-dot check as `subject_moved`).
Control: `tests/background/test_a_turn_whose_landing_is_in_flight_is_not_landed_nothing.py::
test_a_released_turn_whose_unit_landed_is_read_from_the_units_signal`. Two mutations were run and
both fired: removing the call in `settle_landing_in_flight`, and removing the mtime term.

**Not done:** unSTOPping ep1-held-out-r1-replication-has-a-reader. Its premise may have been spent by
f4d7d0a8f anyway, and the next draw over it is the place to ask that.

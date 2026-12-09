# Premise spent: the EP5 value pair is pre-registered and queued; the wall-respecting leg is ep5-in-loop-feed-build's

**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** none — Lane 0 delivery
**Item:** `ep5-value-pair-on-honest-code`
**Spent by:** 717d9b6f49 (pre-registration) and the live unit `longjob-ep5-value-pair-f429381e26-queued`

Re-measured at draw (2026-12-09 02:2x UTC) in an isolated worktree on 882b398ac4:

- **Pre-registration on origin.** 717d9b6f49 landed
  `docs/staging/records/SEAT_PREREG_THE_EP5_VALUE_PAIR_AT_F429381E26_2026-12-08.md`: P-V1 (member minus
  control, positive, +£2 to +£10 per household-year), P-V2, P-V3, and the step 2/3 claims S2-a…S3-d restated.
- **A queued unit is live and names the done-file.** `longjob-ep5-value-pair-f429381e26-queued` is active,
  `--artefact /var/tmp/se-valuepair-EP5/pair_done.txt`, pinned at f429381e26. 24a3e1f22 is an ancestor of
  f429381e26, and f429381e26 is an ancestor of origin/main. Its `--awaits` signal
  `/var/tmp/se-landed-ep5-value-pair-on-honest-code.sha` exists (02:16). Its log reads QUEUED on memory
  (behind P1 pid 303004, the 9e6de12398 book, the leaver-hold book and g15) and on pending landings. It
  displaces none of them.
- **The grade waits on that file.** `EP5_step3_grade_the_booked_run_predictions` opens
  `DO NOT DRAW BEFORE /var/tmp/se-valuepair-EP5/pair_done.txt EXISTS`.

**What this pair does NOT answer, and who carries it.** The prereg's §1(b) records that this code still
reads RF in decisions: `prev_term_margin` at `simulation/run_phase2b.py:6555` reaches the renewal price at
line 4067. So the queued pair is the *before* leg, not the thesis test on code that reads no RF. Building
the feed that removes that read, and queuing the *after* leg with the same driver, book 61118 and dice
13131/14141, is the continuation `ep5-in-loop-feed-build`. That continuation records that
`run_phase2b.py` was held by this claim. The claim is released with this note so the build can take the
file.

Nothing was re-launched: a second launch would run the same seeds twice.

**Drawn again, 9 Dec ~02:40.** Releasing the claim did not retire the continuation. The retirement check
took `/var/tmp/se-valuepair-EP5/pair_done.txt` in its WHAT as its own done-file, so it stayed offered
until the pair finishes. Its done-means already held: the pre-registration on origin, the `-queued` unit
live, and `EP5_step3_grade_the_booked_run_predictions` holding on that file. So it was removed with
`seat_continuation --drop ep5-value-pair-on-honest-code`. The step-3 grade (on pair_done.txt) and
`ep5-in-loop-feed-build` (the after leg) carry the rest. To reverse: hand off the same id again. Nothing
was launched.

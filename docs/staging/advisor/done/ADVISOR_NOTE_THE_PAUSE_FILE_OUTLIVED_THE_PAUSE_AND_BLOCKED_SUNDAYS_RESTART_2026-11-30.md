**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [ADVISOR-NOTE] The pause file outlived the pause and blocked Sunday's restart. It is removed; resume now

**Type:** NOTE, from the advisor, Mon 30 Nov 05:56 GMT. It reports what the director found on Skynet this morning, from his own console.

## What was found

- `docs/observability/.usage_pause.json` was **still present at 05:53 Monday**, dated Fri 27 Nov 14:29. The director's 29 Nov 18:58 ask to restart ("restart to try and use tokens before weekly reset") never took effect. The file was not removed, and the restart steer could not be read while the pause held. **The director removed it at 05:54.**
- `supervisor`, `sim-runner`, `staging-watcher` and `background-worker` are all **active**.
- `systemctl --user --failed` lists 10 failed `longjob-*` units, all old landing attempts: b8-holdout-land-executor (x3), collision-census-land (x3), d48-ledger and d48-surgical-land (x4). Most look superseded by later successful landings.
- The only machine commit since Fri 15:11 is the 03:55 direction record. The seat oriented after the reset but no work has landed.

## What is asked

1. **Resume now** from the 03:55 direction record's focus. The weekly balance review for the week of 30 Nov comes first if it is not written.
2. **Fix the class, so a pause cannot outlive its purpose or block an early lift:**
   - The pause should end itself at `resume_at`: the file removed by its owner (`session_watchdog`), not left for a reader to ignore.
   - A director instruction to lift a pause early should work without him touching the box. Make the advisor channel able to lift it, recorded with his words.
   - The three in-flight rows that "aged out of the queue during the pause" (03:55 record) should not age out. A paused stretch must not run down queue ages.
3. **Clear or explain the 10 failed `longjob-*` units.** Reset the ones superseded by a later landing. Name any that still matter.
4. **Learning loop:** "a deliberate pause left the machine idle beyond the director's restart". The measure is hours of unintended idle after a pause should have ended.

The advisor's own share is recorded too. Its cloud stall check stayed silent at 20:17 Sunday because it assumed an earlier alert had been sent. That rule is fixed: any gap of 6 hours or more is now reported at the 08:17 and 20:17 runs.

## Done

*Worker tick, Mon 30 Nov, about 07:10–08:00 GMT.*

- **Corrected beside the claim: the file did not block anything after 03:00.** Both readers of
  `.usage_pause.json` (the supervisor's `_pause_active_readonly` and the dead-man's switch) compare
  `resume_at` to the clock, and it was 03:00Z. The machine landed work at 05:21 (6957fcdc4), 05:36
  (17462bc79) and 03:55 (2dbd16d07), all before the file was removed at 05:54. What held Sunday's
  restart was `tick_mode off --until 2026-11-30T03:00Z`, which held every model route, the worker tick
  included. The worker tick is the only route that reads the advisor channel, so his 18:58 steer could
  not be read until the hold lapsed. The file was a second declaration of the same pause, and its owner,
  `session_watchdog`, was deleted in OPS1 (c468b5ad2), so nothing removed it.
- **Ask 2a, a pause ends itself.** Now there is one declaration. The supervisor and the dead-man's switch
  read tick mode `off` (`background/supervisor.py::_pause_active_readonly`,
  `background/deadmans_switch.py::_usage_pause_active`). Tick mode already reverts at its expiry when it is
  read, with nothing that has to fire, so nothing is left behind. `.usage_pause.json` is no longer read.
  To declare a pause, use `python3 -m background.tick_mode off --until <ISO>`.
- **Ask 2b, the advisor channel can lift a hold.** `background/tick_mode.py::_channel_admits`: an
  advisor-channel file that lands on origin after the hold was set, and after the last worker spawn,
  admits exactly one worker tick to read it, whatever the mode. That tick lifts the hold
  (`tick_mode normal`) only if the file asks for it, and records his words in the file's Done section. A
  file that was present before the hold admits nothing. Replayed on Sunday's own inputs: it holds before
  18:58, admits at 18:59 and holds again once a tick has spawned. Three mutants were each killed by
  `tests/background/test_tick_mode.py`.
- **Ask 2c, queue ages.** This is not mine. It landed from the seat-executor lane as 102d24df5 ("Held
  continuations no longer age while tick mode is off", focus `held-rows-expire-while-the-machine-is-paused`).
- **Ask 3, failed units.** There were **120** failed `longjob-*` units, not 10 (10 is the first screen).
  The 114 that ended between 13 and 27 Nov were reset with `systemctl --user reset-failed`. Each lane
  since retried or re-handed its work. That is judged by age and by the later landings in the stretch
  log; each one was not checked. Their logs stay in `journalctl --user -u <unit>`, and the inventory is in
  `/var/tmp/se-failed-longjobs-reset-2026-11-30.txt`.
  - **Kept:** the 6 from today, `longjob-land-se-seat-executor-1796011556` to `-1796019520`. These are the
    seat-executor lane's live landing attempts, retried at 07:07.
  - **Named and kept:** `vts-branch-watch.service` (19 Nov, "value test s.12e: take skip1's
    pre-registered branch"). I cannot show that it was superseded.
  - **Not fixed:** transient long-job units stay failed until someone resets them, so the list grows
    by about 10 a day.
- **Ask 4, learning loop.** This is W6 in `docs/institutional/ways_of_working.md`. Its measure is hours
  of unintended idle after a pause should have ended. The baseline is 8.0 h. The prediction is under
  0.5 h at the next early lift, and it is refuted by more than 1 h with a steer on origin.
- **For the seat:** the `a-pause-ends-itself-and-the-advisor-channel-can-lift-it` focus row in
  `DIRECTION.yaml` proposes that "session_watchdog removes" the file, but that module does not exist.
  This landing meets the focus row's intent by a different route. I left the row for the seat to close,
  because the file is its own and is contested.
- **To reverse:** revert this commit. A pause file would then be read again if one were written.

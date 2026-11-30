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

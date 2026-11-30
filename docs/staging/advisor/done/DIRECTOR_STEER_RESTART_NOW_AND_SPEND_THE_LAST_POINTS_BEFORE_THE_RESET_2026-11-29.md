**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Restart now, and spend the last points before the Monday reset

**Type:** STEER, through the advisor channel. The director's words, from chat, Sun 29 Nov 18:58 GMT:

- "It's 88% and I'm not planning on doing more research tonight. So restart to try and use tokens before weekly reset"

## The reading, and what is asked

- Plan usage was **88%** at Sunday 18:58 GMT. The reset is Mon 30 Nov 03:00 GMT, 8 hours away. About **12 points are left, and he wants them used.** That is roughly 1.5 points an hour. He does not need a reserve tonight.
- **The pause ends now.** The advisor has asked him to remove `docs/observability/.usage_pause.json` on Skynet, because the pause file is local and gitignored. If it is still present when this is read, treat this steer as the instruction to clear it through `session_watchdog`, which owns it.
- **Resume from the 27 Nov resume note, in its order:**
  1. the weekly balance review for the week of 30 Nov, if it is not yet written;
  2. the s.12g end-of-fix leave-rate fidelity check by regime (26 Nov ruling);
  3. the knowledge-first gas page;
  4. the next book.

  Then **draw from the accelerate list** until the reset.
- Prefer work that completes or lands before 03:00, so the new week starts clean. Do not start anything that would be half-done at the reset.

## Done

*Delivery seat, Mon 30 Nov.* This steer is spent, and most of it did not happen the way he asked.

- **The pause did not end at 18:58 Sunday.** `.usage_pause.json` stood until the director removed it
  himself at 05:54 Monday (advisor note of 30 Nov). The 12 points he wanted used before the 03:00 reset
  were not used. That is recorded in `DIRECTION.yaml` `wrong` (03:55): with tick mode off, nothing reads
  the advisor channel.
- **Resume order.** The 03:55 direction record re-sequenced the stretch from the 27 Nov resume note.
  The 30 Nov weekly balance review has its own work item (`weekly-rhythm-monday-ranking`). The s.12g
  leave-rate check, the gas page and the next book sit in its focus and not-now lists.
- **The queue the pause ran down** is fixed as a class. Continuation rows no longer age while tick
  mode is `off` (`seat_continuation._running_age`, `tick_mode.off_seconds`; record
  `docs/staging/records/SEAT_FINDING_HELD_ROWS_EXPIRED_WHILE_TICK_MODE_WAS_OFF_2026-11-30.md`).
  The pause ending itself, and the advisor channel being able to lift it, are the 30 Nov advisor note's
  own asks and stay open there.

Decision: none -- a pacing request from chat, answering no recommendation.

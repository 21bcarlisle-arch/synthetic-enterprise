**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted` · **Claim:** `held-rows-expire-while-the-machine-is-paused`

# Held continuations expired while tick mode was off; the offer window now counts running time

*Delivery seat, 30 Nov 2026.*

## What happened

Tick mode was `off` from Fri 27 Nov 15:08Z until Mon 30 Nov 03:40Z (60.5 h, `tick_mode_history.jsonl`).
`seat_continuation.live()` compared each row's window start to a wall-clock cutoff
(`STALE_AFTER_SECONDS`, 6 h). Two file-held rows had their files land about 2 h into the pause
(`/var/tmp/se-s2-gasq/out-rerun/run_output_off_rerun.json`, `/var/tmp/se-anchor7-capture/departure_factors_anchor7.json`),
so their six hours ran out while nothing could draw them. A third, S3's losses-arm grade, had no file
hold and simply aged out. The pause the director asked for cancelled the work it paused.

## The fix

`tick_mode.off_seconds(start, end)` reads the mode history. Each record holds from its `set_at` until
the earlier of its `until` and the next record's `set_at`. `seat_continuation._running_age` subtracts
that from a row's age in `live()`, `expired()` and the 72 h file-hold limit. An unreadable history
counts as no pause, which is the old behaviour. Control:
`tests/background/test_a_held_row_does_not_age_while_tick_mode_is_off.py`, two mutations, both fired.

Measured on the live store after the fix: `s2-gasq-read-the-off-rerun-determinism` reads 3.1 h of
running age (61.6 h wall-clock) and is offered again.

## The three rows

- **S3** `s3-grade-the-losses-arm-against-s1s-book`: re-handed off by another lane, graded and retired
  (831ef765f). Nothing to re-hand-off.
- **S2** `s2-gasq-read-the-off-rerun-determinism`: its work was done by hand in 17462bc79 (IDENTICAL
  on every compared field, appended to the S2 grade record). The fix revives the row, so it is
  retired here as done rather than re-handed off. Otherwise the next draw would redo it.
- **fix0** `fix0-2021-anchor-land-with-its-own-capture`: superseded by
  `fix0-2021-anchor-grade-the-anchor8-capture`, which is live. Nothing to do.

## `expiry_reason(row)` raising `TypeError (dict - int)`

That was a wrong call, not a bug. `expiry_reason(row)` works on store rows. The `dict - int` comes
from `expired(row)` or `live(row)`, which take `now` as their first positional argument. Both now
refuse a row passed as `now` with a TypeError that names `expiry_reason(row)`.

## GAP

`.usage_pause.json` (the other pause, the one that outlived Sunday's restart) keeps no history, so
time under it alone does not pause the clock. On 27–30 Nov it sat inside the tick-mode `off`
window. The advisor note of 30 Nov asks for its class fix separately.

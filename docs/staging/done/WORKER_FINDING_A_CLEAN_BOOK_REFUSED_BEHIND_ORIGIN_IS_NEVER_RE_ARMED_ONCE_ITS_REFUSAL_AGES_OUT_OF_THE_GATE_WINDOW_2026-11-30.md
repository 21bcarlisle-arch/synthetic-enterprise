**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# A clean book refused behind origin is never re-armed once its refusal ages out of the gate window

Filed by the worker tick, 30 Nov 2026 23:15Z, while clearing the publish wedge.

## The state

The 372beda92f book (`run_complete_20261130T131841Z`, run_output_latest) carries the weather store
and passed its domain invariants at 21:33Z. Its landing was refused at 21:50Z because the primary
checkout was 2 behind origin. The publisher had fast-forwarded it at 21:33Z, but origin moved during
the 17-minute cycle. Since 7dce9f48f the 03:47 book that kept displacing it is retired (23:07Z). So
the 13:18 book is the only one owed, and nothing will offer it.

## The defect, two legs

1. `refused_marker_to_rearm` reads the refusal from `.publish_gate_state.json` `failures`, which
   `process_run_complete` trims to `PUBLISH_GATE_WINDOW_SECONDS` (1 h,
   `background/publish_gate_blocking_read.py:104`) on every write. An hour after the refusal the
   re-arm answers "no recorded refusal names 372beda92f" (read at 23:10Z), however clean the book is.
2. The marker's own stamp cannot stand in: the 21:50Z refusal is stamped
   `publish-outcome: did-not-land reason=commit_refused`. The gate state recorded `cause:
   behind_origin`, but the landing-time behind-origin refusal (`surgical_land` refusing on a primary
   checkout behind origin) is stamped as a generic commit refusal. The 17:27Z refusal, caught by the
   up-front check, was stamped `reason=behind_origin`.

## Proposed fix

Stamp the landing-time behind-origin refusal `reason=behind_origin` on the marker. When the gate
state no longer names the run, have `refused_marker_to_rearm` fall back to the marker's newest
did-not-land stamp. Keep the once-per-refusal rule as it is, so the livelock stays closed. The
control should cover the aged-out leg and the stamp.

## Why not re-driven by hand this tick

Free memory was 10.9 GB, a publish cycle declares 7 GB, and longjob-anchor15-arms still had ~2.6 GB
of growth to come. An OOM there costs a 7-hour value-arms run. Re-drive
`docs/staging/done/run_complete_20261130T131841Z.md` with `background/process_run_complete.py` once
the anchor15 job has exited, unless a newer run has published first.

## Progress, 30 Nov 23:40Z

- **Leg 2 was already fixed** by c924b610e (22:56Z): `_land_publish_commit`'s `behind` branch
  returns `BEHIND_ORIGIN`, so a landing-time refusal is now stamped `reason=behind_origin`. The
  21:50Z stamp predates it.
- **Leg 1 is fixed in this commit.** When the gate state no longer names the run,
  `refused_marker_to_rearm` reads the marker's newest did-not-land stamp (`_marker_refusal`).
  Only `behind_origin` can pass on it, because a stamp carries no citation. Control: the
  `aged_out` test in `test_a_refused_publish_is_re_attempted_once_its_red_is_dead.py`. Both of
  its mutations go red.
- **Still owed: one hand re-drive.** The 13:18 book's newest stamp is the pre-fix
  `commit_refused`, so the live re-arm still refuses it. Read at 23:35Z: "citation reads
  'not_established' … not 'dead'". Re-drive `docs/staging/done/run_complete_20261130T131841Z.md`
  with `background/process_run_complete.py` once longjob-anchor15-arms and
  longjob-heap-holders-200-e2017 have exited. At 23:35Z both were active with 8.9 GB free.

## Closed, 1 Dec 02:40Z

- **The re-drive ran.** The two long jobs were still up, but `resource_headroom.admit("publish_gate")` admitted
  the gate at 1.5 GB, 15.2 GB committed of a 23 GB budget, 11.9 GB free. The "7 GB" above was not the gate's
  declared weight.
- **First attempt refused (01:31Z)** by one site test that named `OCC-a097d0031a9f.json`, an account not in
  this book (ENOENT; 1 failed, 1911 passed). Fixed in d13c2d87b: the test now takes its bill from the book.
- **Second attempt landed** as c8a455f9d (02:11Z). Deploy job: "serving the deployed bytes" on poesys.net.
  A hand run of `process_run_complete.py` does not feed the wedge detector, so its rc=0 was routed through
  `record_publish_gate_outcome`. The episode closed by `publish_landed` and `failures_since_landed_publish` is 0.
- **Post-publish reader red** `test_JOIN_the_VAT_charged_is_the_rate_the_LAW_publishes`: the join left the
  catch-up's VAT out of its base. Fixed in 8e01a08eb.

## Done, 1 Dec 10:20Z (delivery seat)

- **Both legs are on origin.** Leg 2 is c924b610e (`_land_publish_commit`'s behind branch returns
  `BEHIND_ORIGIN`). Leg 1 is `_marker_refusal` in `background/background_worker.py`, the fallback
  `refused_marker_to_rearm` takes when the gate state no longer names the run. Its control is
  `test_a_refusal_aged_out_of_the_gate_window_is_read_from_the_markers_own_stamp`. Re-run here:
  12 passed. The store item has been `done` at 723bbb4cf7 since 02:29Z.
- **The 3e91a1c323 book (`run_output_3e91a1c323_20261201T075225Z.json`, finished 09:10Z) is not
  this defect.** Its marker (`done/run_complete_20261201T075225Z.md`) reads `publish-held` at
  09:10:45Z. This week's figures reached origin at 02:11Z (c8a455f9d), so the weekly content window
  is closed until Mon 7 Dec 04:00 GMT. If it is still the newest run then, `held_marker_to_offer`
  offers it once. The JSON being uncommitted is by design: `.gitignore:56` ignores
  `docs/reports/run_output_*.json`. It was never refused, so there is nothing to re-arm.
- **Not answered here:** whether any grade queued before 7 Dec needs this book PUBLISHED rather than
  read from `run_output_latest`. If one does, that is a cadence question for the director, not a
  publisher defect.

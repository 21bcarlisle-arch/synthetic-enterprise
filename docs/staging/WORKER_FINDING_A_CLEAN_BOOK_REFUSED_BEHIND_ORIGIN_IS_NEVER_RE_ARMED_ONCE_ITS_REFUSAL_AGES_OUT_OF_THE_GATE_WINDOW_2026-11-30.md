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

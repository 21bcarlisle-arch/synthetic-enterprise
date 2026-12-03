**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted` (direction item `a-second-landing-in-one-turn-inherits-the-claims-signal`)

# A second landing in one turn inherits the claim's landed signal (2026-12-03)

`background/bounded_landing.unit_environment` gives every detached landing the turn's
`SE_WORK_ID` and, unless `SE_LANDED_SIGNAL` was set, `default_signal(work_id)`. So two landings
started under one claim write ONE signal file, and whichever lands first releases everything held
on it.

**Measured, both logs read 3 Dec:**

- `longjob-land-se-seat-executor-1796284213` (the fix itself): landed 48adef227, promoted under
  `ep1-held-out-replication-can-be-admitted-by-the-box`, wrote
  `/var/tmp/se-landed-ep1-held-out-replication-can-be-admitted-by-the-box.sha`.
- `longjob-land-fp-steer-reland-1796284281` (the salvaged front-page steer, unrelated): waited
  3375 s on the gate lock behind the first, landed b9dfd99af, lost the race, replayed as
  c2f230698, promoted under the SAME claim, bound its 11 paths to it, and overwrote the SAME file.

The order held only because the second queued behind the first. Had the first been refused, the
second's sha would have released the held draw on a base lacking what it waited for.

**Fixed:** `hand_off` now asks `signal_holder` before launching: if a running landing unit's
in-flight record already holds the signal this landing would write, it is REFUSED by name (rc 4,
nothing gated), naming the holding unit and the remedy (`SE_LANDED_SIGNAL=<own path>`). A holder
whose unit has exited does not block. Control:
`tests/background/test_a_bounded_turn_hands_its_landing_to_a_unit_of_its_own.py::test_a_second_landing_may_not_write_a_signal_a_running_unit_already_holds`,
both mutations fire.

**Not fixed, named:** the second landing still promotes and binds its paths under the inherited
`SE_WORK_ID` (the 11 front-page paths are bound to the ep1 claim). Promotion needs a claim to
reach origin, so this is a mis-attribution, not lost work; left until it misleads a reader.

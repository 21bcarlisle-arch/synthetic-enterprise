# Disposition: focus-waits-through-only-a-focus-draw — premise spent

**Date:** 2026-12-10 · **Disposed by:** autonomous worker (lane 0 draw)

The drawn direction asked `background/delivery_lane.py::_focus_waited_through` to break its
continuation run only on a focus draw (`source: focus` or the live record's id), to count from the
last focus draw rather than `record.oriented_at`, with two ledger fixtures and mutation proofs.

All of it is already on `origin/main` in **569c58596** (06:30Z, 10 Dec): the run breaks only on a
focus row, the window reaches back to the last focus draw, the 10 Dec ledger shape and the
straddled-orientation fixture are both controls, and restoring either old break reds its control.
`SELF_HANDOFF_CHAIN_LIMIT` and the continuation-first order are unchanged. The draw-time path check
graded `background/delivery_lane.py` identical to origin — nothing to land.

Taken: `delivery_lane --premise-spent focus-waits-through-only-a-focus-draw 569c585964`, then
`--release`. The acceptance reading (the next orientation's brief showing a previous-focus id drawn)
is still the next seat's to read.

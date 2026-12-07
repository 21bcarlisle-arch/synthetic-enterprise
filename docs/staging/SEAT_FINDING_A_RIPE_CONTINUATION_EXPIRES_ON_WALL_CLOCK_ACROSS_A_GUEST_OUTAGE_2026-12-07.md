**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# A ripe continuation expires on wall-clock time across a guest outage, so the work it was holding for is dropped with every input on disk

*Delivery seat, claim `re-hand-the-two-grades-the-outage-expired`, 7 Dec 2026. Filed, not built: the direction
asks for the defect on the page, and the fix touches the shared queue's expiry, which other lanes draw from.*

## What happened

The guest was down from 13:31Z to 21:56Z on 7 Dec. Three continuations left `seat_continuation.live()` in that
window without being drawn:

- `renewal-belief-p2-probe-pair-grade`. Its held file, `/var/tmp/p2probe/pair_done.txt`, was written at 12:43Z.
- `s8-win-leg-pair-grade`. Its held file, `/var/tmp/s8pair/pair_done.json`, was written at 13:26Z.
- `forward-chain-wind-fleet-on-the-net-flow-case`, which had no hold.

Both held files were on disk before the outage began. Both grades were done this turn from those files, untouched.
Nothing in the brief listed the three rows, and "retired this stretch" did not list them either
(`SEAT_STRETCH_LOG.md`, 7 Dec). The work was recovered only because the seat read the store by hand.

## Why

`_age()` measures a row's freshness with `_running_age()` (`background/seat_continuation.py`). That function
subtracts time spent in tick mode `off` (`tick_mode.off_seconds`), the fix from 30 Nov for a director's pause.
It subtracts nothing for time the machine was not running. A guest outage is not a tick-mode change, so the
outage hours count as if the tree had been moving under the judgement. The docstring says why that is wrong:
"Freshness is a measure of how far the tree has moved under a judgement, and a paused tree does not move." A
powered-off tree does not move either.

## The property, and the smallest fix that can fail

**Property.** A row's age counts only time in which something could have drawn it. Time with the guest down
does not count, just as time in tick mode `off` does not.

**Smallest mechanism.** Subtract the outage spans from `_running_age`, the same way the off spans are
subtracted. The spans come from a record the machine already writes, if one exists: the dead-man's heartbeat,
`journalctl --list-boots`, or `last -x` reboot and shutdown lines. That needs checking before anything is built.
Do not mint a new heartbeat. **GAP:** which existing record gives guest-down spans reliably under WSL2, where
`wsl --shutdown` may leave no shutdown line. One control covers it: a row that ripened 1 h before a 9 h outage
is still live 1 h after the guest returns, and the same row expires with no outage. The second leg proves the
expiry can still fire.

**Also owed.** An expired row whose held file exists, and which was never drawn, should be named in the brief's
"retired this stretch" line. Its silence is what hid this.

## Not done here

Nothing was built. The two expired grades were done this turn. The third row,
`forward-chain-wind-fleet-on-the-net-flow-case`, was **not** re-handed even though the direction asked for that:
its work landed as `9c51a104a9` (fleet from the FES case, the control, the 2030 table reprinted beside
`856758c1e`), so its done-means is met and re-handing it would draw the same work twice.

# Premise spent: the 400-account ceiling steer was drawn again; its two successors carry all that remains

**Severity:** RECORDED · **Lane:** 0 delivery · **Epoch:** 2 · **Atom:** none (director steer 8 Dec)
**Item:** `steer-break-the-400-account-ceiling`
**Spent by:** 84f6a318d7 (census returned, fix built), fbd21ec972 (the red that holds the fix), and the
live units `longjob-spill-pair-f40-off-queued` / `longjob-spill-pair-f40-on-queued`

Re-measured at draw (2026-12-09 ~03:45 UTC) in an isolated worktree on fbd21ec972 (= origin/main):

- **Step 1 is done.** 84f6a318d7 landed the census at 40/80/400 founders. The largest holder is the
  whole-window fabric traces, 1,430 MB at 400 founders.
- **Step 2 is built, not landed.** `SPILL_BY_DEFAULT` does not appear on origin/main in
  `simulation/fabric_demand_path.py` or `tools/settlement_ceiling_probe.py`. The built copies are in
  `/var/tmp/seat-spill-probe` (commit 05fd1cd984). They are refused because the weather-cell control has
  been red on origin since 857de9a4e7 (fbd21ec972's finding). `/var/tmp/se-landed-steer-break-the-400-account-ceiling.sha`
  holds fbd21ec972, which is the finding's landing, not the spill's.
- **The off/on pair is queued.** Both `spill-pair-f40-*` units are active. They will write
  `/var/tmp/se-spill-pair/f40_{off,on}.json`, and the directory is still empty.

**Who carries what.**
- `weather-store-follows-w2-30-then-land-the-trace-spill`: makes the weather control green, then lands
  the spill (default OFF) with its byte-identity control.
- `steer-break-the-400-account-ceiling-spill-grade`: waits for `f40_on.json` before it can be drawn.
  It grades P14–P17, flips `SPILL_BY_DEFAULT`, names the 5.49 GB transient, and queues 800/1,600/3,200.
  Its done-means closes the two scaling findings this steer named.

Nothing was rebuilt or re-launched, because a second pair would run the same seeds twice. The claim is
released with this note.

**Drawn a third time, re-measured (same day, after d7c1f6f462).** Nothing has changed: `SPILL_BY_DEFAULT`
is still absent on origin, both `longjob-spill-pair-f40-*-queued` units are still running, and
`/var/tmp/se-spill-pair/` is still empty. Why it came back: `delivery_lane --release` frees the claim but
does not retire the continuation that the item's own store holds. Running `--release` again this time
printed `retired the continuation steer-break-the-400-account-ceiling: it will not be offered again`.
`--premise-spent` recorded nothing, because the item already holds a landing after its draw. Nothing was
rebuilt or relaunched.

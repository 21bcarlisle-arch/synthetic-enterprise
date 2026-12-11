# The two door rows were drawn after they had been marked corrected: disposition, not work (2026-12-11)

**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

*Seat executor, 2026-12-11. Drawn as `mark-the-two-door-rows-corrected`.*

41af3d0a83 ("DIRECTION: mark the two door rows corrected by 3756c27721") is already an ancestor of
origin/main (checked at draw time). Both `for_the_director` rows in `docs/direction/DIRECTION.yaml` carry
"11 Dec -- CORRECTED: 3756c27721" with what the code now does, and row (b) says the historical 0694921c7
ledger rows are not rewritten. 3756c27721 itself is an ancestor of origin/main.

Note on the gate file: `/var/tmp/se-landed-the-door-says-unchanged-not-already-landed.sha` now holds
51e6c49f7c (the disposition commit landed after 3756c27721), not the fix sha; the landing that wrote it
overwrote the earlier value. The row cites 3756c27721, which is the commit that carries the fixes.

The live continuation `score-20261212a-need-weights-p5-p15` is separate work (a three-arm book score) and
is not touched. Nothing was rebuilt.

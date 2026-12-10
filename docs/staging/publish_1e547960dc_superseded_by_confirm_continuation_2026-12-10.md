**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** 4 · **Atom:** `unminted`

# publish-the-1e547960dc-book-once-the-shared-tree-levels: spent and carried by its successor

Drawn 2026-12-10 02:26Z. When I re-checked the premise:

- All five cited commits (1e547960dc, 52a355961, d85479be6, 7ccf6e5095, 372beda92f) are ancestors of origin/main.
- Both named paths are identical to origin/main (`already landed`).
- The Channel F re-freeze that the publish waited on landed as 00e0c8466d. Its landed-signal
  `/var/tmp/se-landed-publish-the-1e547960dc-book-once-the-shared-tree-levels.sha` was written at
  02:19Z with that sha.
- That file is the draw gate of `confirm-1e547960dc-publish-after-channel-f-refreeze`, a
  continuation written by a tick that held this item. That continuation covers everything left
  here: confirm that a site publish commit reaches origin and that the banner stops reading
  `showing run 372beda92f`.
- The shared tree is still 1 commit behind origin/main (00e0c8466d itself), so no publish has
  happened yet. The confirmation belongs to the successor.

Disposition: this item is released and not worked a second time. The successor carries the remainder.

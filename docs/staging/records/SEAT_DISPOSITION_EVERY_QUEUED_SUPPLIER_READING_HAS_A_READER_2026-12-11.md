# Every queued supplier reading has a reader: census at 2026-12-11 17:50Z

Item `every-queued-supplier-reading-has-a-reader`. Each unit's artefact was read from its own
`systemctl --user show` ExecStart, not from the item's prose, then matched to a live continuation.

| Unit | Artefact | Reader |
|---|---|---|
| ep1-persistence-61107-at-76b895026 (queued) | `/var/tmp/ep1-persist/books/member_61107.json` | **filed now:** `ep1-persistence-61107-grade`; prediction V, P1-P3 in the G1/G2 finding before the artefact exists |
| b8-regime-window-pair (running) | `/var/tmp/b8regime/pair_done.txt` | `b8-regime-window-pair-grade` |
| b8-q4-own-method-pair (queued) | `/var/tmp/b8q4/pair_done.txt` | `b8-q4-own-method-pair-read` |
| ep5-pair-book-61101 (running) / 61102 (queued) | `/var/tmp/se-ep5-books/b6110{1,2}/pair_done.txt` | `ep5-grade-the-two-new-book-pair` (held on both) |
| ep4-b1-low-at-f8c18db1c3 (queued) | `/var/tmp/ep4-b1-low/payment_behaviour_counts.json` | `ep4-b1-low-book-at-f8c18db1c3-read` |
| ep4-l3-pair-default-at-94462e3c5 | `/var/tmp/ep4-l3-pair/default/payment_behaviour_counts.json` | **spent:** finished 16:40, read by 5c640ae641 (`ep4-default-book-at-94462e3c5d-read`, retired) |

All seven now have a reader, or have already been read. Nothing was relaunched.

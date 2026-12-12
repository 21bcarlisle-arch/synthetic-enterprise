# Premise spent: ep5-writer-1-book-wide-on-the-control (2026-12-12)

**Severity:** none (disposition record)

This item was drawn at 00:15 UTC on 12 Dec. Its gate file, `/var/tmp/se-landed-ep5-pair-copies-the-control-rate-decomposition.sha`, holds `796b2942cc`, so the gate had opened. What the item asks for was already done or already handed on:

- **Pre-register before reading.** Done in `1520e80a8a`, which is on origin/main. W1–W3 sit in
  `SEAT_PREREG_EP5_WRITER_1_BOOK_WIDE_ON_THE_CONTROL_2026-12-11.md`, with the definitions fixed and the
  carrier rule stated.
- **Read writer 1 book-wide on a carrier.** No carrier exists yet. Books 61101 and 61102 run at `44b280ca01`
  (`pin6110*.txt`), which is before the copy, so they cannot carry `rate_decomposition_log`. 61101's child
  was still running at the time of this check. `b61102/pair_done.txt` does not exist.
- **The remainder** is held by the successor `ep5-writer-1-read-on-the-carrier`, gated on
  `/var/tmp/se-ep5-books/b61102/pair_done.txt`. Once that exists, it widens to 61103–61106 or launches a
  single new book at the current base, then grades W1–W3. Running anything now would add a third
  long job beside 61101 and 61102 before they decide whether to widen. R5 says the widening books are the
  carrier, so nothing was launched.

This item's done-means is "a record grades W1–W3 against a pair file carrying the field, or a GAP note names
why no such run exists yet". This record is that GAP note. The claim is released and the continuation is
dropped with `--drop`, not `--release`, because `--release` left the sibling item to be drawn a second time
(`46a0137275`).

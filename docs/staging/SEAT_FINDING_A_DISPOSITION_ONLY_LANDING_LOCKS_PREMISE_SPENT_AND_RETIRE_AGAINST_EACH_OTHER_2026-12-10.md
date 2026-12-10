**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# A disposition-only landing locks premise-spent and retire against each other

**Found 10 Dec by the delivery seat**, on the second draw of `ep1-held-back-ranking-on-the-whole-book`.

The work was done by `a201a2f100`, which graded P5 on the whole book. A first draw then landed only a
disposition record (`d50a89fc7d`, under `--work-id`), and the item was drawn **again**. On this draw:

- `delivery_lane --premise-spent <id> a201a2f100 ...` refused because the id "already holds a landing at or after its
  last draw -- it DELIVERED, and premise-spent is the weaker fact". `background/delivery_lane.py:3148`
  reads `last_landing_at`, and the disposition commit set that field.
- `delivery_lane --release <id>` would not retire the continuation or tombstone the focus row because "the only
  commit that binds it ... carries only a disposition record ... its DONE is not shown met. ... record
  --premise-spent".

So each check sends you to the other. The ledger counts the disposition record as a delivery, and
the retirement check says it is not one. A finished item can therefore only leave the pool through
the third door the message names, a successor declaring `--supersedes`. A tick that does not find
that door re-draws the item every sweep, which is what happened here.

**Unblocked this instance:** `ep1-expert-hour-on-the-published-table` was re-issued with its text
unchanged plus `--supersedes ep1-held-back-ranking-on-the-whole-book`. That retired the continuation.
The claim was then released from `.seat_work_in_hand.json`.

**Fix shape (not built):** the DELIVERED guard should use the same reading as the retirement check.
If the only binding commit after the last draw is a disposition record, treat it as no landing, so
premise-spent can be recorded. Alternatively, `--premise-spent` should also retire the continuation
itself. One control covers both: a drawn id whose only binding is a disposition must be able to
reach a terminal state through `--premise-spent` + `--release`.

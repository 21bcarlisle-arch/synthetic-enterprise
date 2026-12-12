# Premise spent: ep5-is-the-arm-gain-a-dropped-premium (2026-12-11)

**Severity:** none (disposition record)

This was drawn again after the work had already landed on origin/main:

- `b4407df606` filed the split of the +4.69/hh-yr EP5 after-leg gap as section 6 of
  `SEAT_PREREG_THE_EP5_VALUE_PAIR_ON_TWO_NEW_BOOKS_BECAUSE_DICE_CANNOT_SETTLE_IT_2026-12-11.md`.
  The renewals where the control carried writers 1 and 2 account for +1.06/hh-yr
  (95% +0.16 to +2.34), and on 18 of the 24 the arm priced above the control. So the gain is
  not a dropped premium, and the part that might be is not material. No finding was needed.
  The same section holds predictions D1-D5, filed before either book read out.
  `/var/tmp/se-ep5-books/b61101/pair_done.txt` did not exist when this was checked.
- `796b2942cc` made `tools/ep5_value_pair.py` keep `rate_decomposition_log`. That closes
  the section 6 field GAP.

The rest is grading D1-D5 once the books finish. That work belongs to the successor
`ep5-grade-the-dropped-premium-split-d1-d5`. This item is released and nothing was redone.

**Second draw, same day.** The item was drawn again after this record landed (ebb1f75910).
Why: `--release` refuses to retire a continuation whose `DO NOT DRAW BEFORE` file
(`b61101/pair_done.txt`) does not exist yet, so the continuation stayed offered. This time
`seat_continuation --drop` removed it. The successor still carries the remainder.

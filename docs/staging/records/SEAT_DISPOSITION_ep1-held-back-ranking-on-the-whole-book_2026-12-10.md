**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon`

# ep1-held-back-ranking-on-the-whole-book: premise spent, already done by a201a2f100

Drawn 2026-12-10. What the re-check found:

- a201a2f100 is on origin/main. It grades
  `SEAT_PREREG_EP1_WHOLE_BOOK_RANKING_AFTER_THE_FIRST_YEAR_FIX_2026-12-08` with that prereg's own
  grade.py. P5 is closed: no account is left unvalued. On the whole graded book, I1's
  within-segment term is +0.138 [+0.109, +0.167] at 2020 (n=671) and +0.179 [+0.155, +0.202] at 2023
  (n=984), and flat at 2022. The commit carries `Graded: ep1_clv_three_horizon held=5 missed=1`.
  Its finding is `docs/staging/SEAT_FINDING_EP1_RANKS_THE_WHOLE_BOOK_2026-12-10.md`.
- The EP1 row on origin records step (2) as done and names step (3), the HARDEN Expert Hour, as
  next. Both of this item's done-conditions are met.
- The successor `ep1-expert-hour-on-the-published-table` carries the remainder. Its draw-gate file,
  `/var/tmp/se-landed-ep1-held-back-ranking-on-the-whole-book.sha`, exists.
- No book was launched, and none is needed.

Disposition: released, not worked a second time.

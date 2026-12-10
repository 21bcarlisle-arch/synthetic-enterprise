**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` (L3 step 2)

# EP1 orders the whole graded book at 2020 and 2023, not only the accounts it used to value (2026-12-10)

**What was measured.** The held-back ranking of forward customer value (I1, the within-segment
Harrell's C − 0.5 against realised held-back margin), re-graded on every account the backtest grades.
Books: six members of the 61113–61118 family, re-run at `e630e6ae7f` (first-year accounts valued) on
2026-12-08. Pre-registration: `records/SEAT_PREREG_EP1_WHOLE_BOOK_RANKING_AFTER_THE_FIRST_YEAR_FIX_2026-12-08.md`,
filed before the books existed. Its Result section holds the full table.

**Result** (denominator is accounts graded across six books, none left unvalued):

- 2020: **+0.138 [+0.109, +0.167]**, 671 accounts.
- 2022: −0.001 [−0.031, +0.027], 742 accounts. Cannot be told from flat.
- 2023: **+0.179 [+0.155, +0.202]**, 984 accounts.

This closes P5 of `records/SEAT_PREREG_EP1_A_CRISIS_ROBUST_RATE_2026-12-01.md` ("the term orders the
valued accounts, not the book"). No account is left unvalued now, so the term is about the book.
The caveat stays in code behind the count and comes back if any account drops out again.

**What it does not establish.** One world and six casts. The c43e7d34dc published book was not used:
it is a single run and carries no `ep1_ranking` stamp, so the six pinned books are the instrument the
prereg named. 2022 is still not ranked. Adding first-year accounts lifts it from −0.054 to flat
(+0.053 within one run, not predicted). R1 (the outside-shock rate) remains the candidate for 2022, and
its switch stays off.

**Next.** L3 step 3: HARDEN, an Expert Hour on the published table.

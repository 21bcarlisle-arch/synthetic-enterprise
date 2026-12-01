**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` · **Claim:** `ep1-2022-cut-reversal-prereg` (Lane 0 delivery)

# Pre-registration: why does EP1's within-segment ranking reverse at the 2022 cut?

Filed 2026-12-01 at origin `d0fae18bf9`, **before any value in
`/var/tmp/se-ep1m7/books/member_6111[3-8].json` → `ep1_ranking.*.accounts` or in
`homes_6111[3-8].csv` was read.** Read so far: the keys of `ep1_ranking.<cut>`, the first row's
account id and segment, the homes header, and the id prefixes of one homes file (to confirm the
account id joins `home_id`). The pooled cells below are the ones the graded record
(`SEAT_PREREG_EP1_HELD_BACK_RANKING_ON_THE_SIX_M7_BOOKS_2026-12-01.md`, landed `2b219d410`) already
published; nothing per-account has been seen.

## What the numbers are (said before differencing them)

- **I1 at cut Y** is `settled_year_margins` on records settled by Y-12-31: the account's *cumulative
  lifetime* margin divided by its settled months / 12. At the 2022 cut it is the whole history
  through the crisis year, not the crisis year alone.
- **The outcome at cut Y** is `realised_margin_gbp`: the account's **total** margin over every
  held-back month from Y+1 to the book's end. It is a total, so it carries remaining tenure as well
  as margin rate.
- **The term** is EP1's within-segment Harrell's C minus 0.5 (the flat twin ties every
  within-segment pair). Pooled: 2020 +0.136, **2022 −0.041 [−0.071, −0.010]**, 2023 +0.188.

## Hypotheses, tests and blind predictions

Each test uses the per-account rows (account, segment, L, I1, flat, realised), joined across cuts by
account id within a book and to `homes_*.csv` by `home_id`. Concordance is within segment, pooled
across books by pairs; intervals are a 2,000-draw account bootstrap within book (seeded 0). A
contrast is **supported** when its predicted sign holds and its 95% interval excludes 0, **refuted**
when the opposite sign excludes 0, otherwise **cannot tell**.

- **(c) Noise or a short window.** A priori weak: the 2023 window is shorter still and gives
  +0.188, and 2022's pooled interval already excludes 0. **Test T0:** count books whose 2022 point is
  below 0. **Prediction:** at least 4 of 6 negative (≈65%), so (c) is refuted as the explanation.
- **(a) The crisis year contaminates the rate.** **Test T1:** on accounts scored at BOTH 2020 and
  2022, score the 2022 outcome with I1_2020 instead of I1_2022 (same accounts, same pairs).
  (a) predicts C(I1_2020) − 0.5 > 0 while C(I1_2022) − 0.5 < 0, and the contrast
  C(I1_2020) − C(I1_2022) > 0 with an interval excluding 0. **Credence ≈45%.**
- **(b) The scored subset changes.** **Test T2:** split the 2022-scored accounts into veterans
  (also scored at 2020) and newcomers (not). Term within segment within each group. (b) predicts the
  reversal lives in the newcomers: newcomers < 0, veterans ≥ 0. **Credence ≈35%.**
- **(d) Added before reading: the outcome is a total, so it ranks remaining tenure.** **Test T3:**
  from homes, last billed = `first_settled` + `tenure_days`; remaining days after 2022-12-31.
  (d) predicts I1_2022 ranks realised-margin-per-remaining-day ≥ 0.5 while ranking remaining days
  < 0.5 (high-margin-through-the-crisis accounts left sooner). **Credence ≈30%.**

These are not exclusive; more than one may hold. If none is supported, the result is "the cause is
not one of these", stated as such.

## F11 caveat: do the 2020-unvalued accounts differ?

The rows keep only scored accounts, so an unvalued account's held-back-from-2020 margin is **not in
the files** (the instrument discards it: `tools/seed_family.py::ep1_ranking`, `kept`). Two proxies,
each named for what it is:

- **U1:** accounts unvalued at 2020 but scored at 2022 (identified in homes as present at the 2020
  cut, not in the 2020 rows, in the 2022 rows). Within segment, AUC of their 2022-cut realised margin
  against the veterans'. **Prediction:** they differ by less than 0.10 in AUC from 0.5 (≈55%).
- **U2:** from homes, the 2020 graded population is approximated as accounts first settled by
  2020-12-31 and last billed after it. Count checked against `graded + ep1_unvalued` per book; a
  mismatch is reported, not hidden. Unvalued vs scored: median acquisition date, and whole-life
  `net_value_gbp` per supplied year. **Prediction:** unvalued accounts were acquired later
  (≈80%: `tenure_expected` is None for an account without renewal history).

## Result

*Appended below after the read. No line above is to be edited.*

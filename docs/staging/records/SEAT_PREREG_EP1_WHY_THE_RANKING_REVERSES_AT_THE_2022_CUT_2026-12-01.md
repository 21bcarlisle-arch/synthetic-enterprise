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

## Result, read 2026-12-01 after the prereg reached origin (`918389e0b`): (a) SUPPORTED. The rate EP1 learns through the crisis year inverts, and the same accounts' pre-crisis rate still ranks them well. (c) and (d) refuted, (b) not supported as stated.

The script is `/var/tmp/ep1_2022/read.py`, with an unregistered follow-up in `explore.py`. It
reproduces the stamped pooled terms to four places: 2020 +0.1359, 2022 −0.0407 [−0.0710, −0.0095],
2023 +0.1885, on 352 / 651 / 688 accounts. Intervals are 95%, from an account bootstrap.

| test | what it measures | result | grade |
|---|---|---|---|
| T0 (c) | books with a 2022 point below 0 | 4 of 6 (61114, 61115, 61117, 61118; 61117 excludes 0 alone) | **(c) refuted as the cause.** Held at exactly the threshold. |
| T1 (a) | 277 veterans, 2022 outcome: C(I1_2022) − 0.5 | −0.043 [−0.093, +0.006] | |
| | same accounts, same pairs: C(I1_2020) − 0.5 | **+0.245 [+0.206, +0.283]** | |
| | contrast 2020 − 2022 | **+0.287 [+0.233, +0.344]** | **(a) supported** |
| T2 (b) | newcomers at 2022 (374) | −0.120 [−0.160, −0.078] | |
| | veterans (277) | −0.043 [−0.093, +0.006] | **(b) not supported as stated.** Veterans are not ≥ 0. |
| T3 (d) | C(I1_2022 vs remaining days) | −0.002 [−0.052, +0.051] | |
| | C(I1_2022 vs margin per remaining day) | −0.049 [−0.079, −0.018] | **(d) refuted.** The opposite sign excludes 0. |

**What the read says.** The reversal does not come from tenure, noise or the size of the subset. It
is in the **rate itself**. I1 at the 2022 cut is the lifetime margin per settled year *including
2021–22*, and within a segment it orders accounts slightly against what they went on to earn. On
the same 277 accounts, the rate EP1 held two years earlier orders the same 2023+ outcome at +0.245.
That is better than any cut's stamped term. The newcomers carry the larger reversal (−0.120)
because their whole settled history is 2021–22. That is (a)'s mechanism at full strength, not a
separate subset effect. (d) fails because the inversion survives dividing out remaining tenure.

**Unregistered follow-ups, not graded; each is a lead, not a finding.**
- E3: on the 571 accounts scored at both 2022 and 2023, the 2023 outcome (2024+) is ranked
  **−0.059 [−0.093, −0.025] by I1_2022** and **+0.209 [+0.178, +0.239] by I1_2023**. Adding one
  post-crisis year to the history restores the ranking. The fault belongs to a cut whose history
  *ends inside* the shock. It does not belong to the 2022 outcome window. This is also why the
  pooled 2023 cut looked healthy.
- E1: at the 2023 cut, I1_2023 (+0.266) is not worse than I1_2020 (+0.233) on the same 251
  accounts. So "an older rate is better" is **not** the general lesson.
- E2: within a segment, I1_2020 ranks I1_2022 at only +0.106. Two years of the crisis largely
  reshuffle the order.
- E4: lifetime kWh ranks the held-back outcome steadily (+0.26 / +0.26 / +0.20), but ranks I1 at
  +0.20, then +0.09, then +0.11. That fits crisis-year margins decoupling from volume (losses under
  the cap scaling with use). kWh here is a whole-life *total*, so it is confounded with tenure. This
  is a mechanism to test, not one shown.

**F11 caveat (the 43% unvalued at 2020).**
- U1, **held**: the 179 accounts that EP1 left unvalued at 2020 and scored at 2022 do not differ from
  the veterans in 2022-cut held-back margin. Within-segment AUC − 0.5 = −0.013 [−0.043, +0.017].
- U2, **held** on acquisition. The unvalued accounts were acquired later (median 2020-07-03 against
  2019-02-26), and their whole-life net per supplied year is lower (median £47.72 against £87.87).
  The homes proxy finds 596 accounts present at the 2020 cut. The stamped `graded + ep1_unvalued` is
  621, so the proxy misses 25 (2 to 6 per book), and those 25 are uncounted here.
- So the measurable part of the caveat is clean: the unvalued accounts are not a different margin
  population after 2022. **Their held-back-from-2020 margin is still not in the files**, because the
  instrument keeps only scored rows. The 2020 term on them stays ungraded, and the +0.136 keeps its
  upper-side reading.

**What this does to "inference beats flat".** As built, it does **not** hold as a general claim.
EP1's lifetime rate, formed at a cut whose history ends in the wholesale shock, ranks worse than a
flat rule within segment. A supplier that ordered its book by EP1 in December 2022 would have
ordered it slightly backwards. The pre-crisis rate, which a real supplier also held at that date,
would have ranked it well. The fix that suggests is a rate that a supplier in December 2022 could
form without hindsight. One option weights or sets aside settled months under the shock, which was
public knowledge by then. **That is a design choice, so it needs its own pre-registration, with the
2022 cut as the test and 2020/2023 as controls that must not degrade.** It is handed on, not built here.

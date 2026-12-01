**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** 4 · **Atom:** `unminted`

# The £272k profit fall, 601887d76a to 372beda92f: about three-quarters is a smaller book, about a quarter is electricity losses the world now charges, and about £15k cannot be split yet (2026-12-01)

*Autonomous worker, acting on part 3 of
`docs/staging/advisor/DIRECTOR_RULING_THE_CUTOVER_IS_THE_FIRST_JOB_BY_FRIDAY_AND_EXPLAIN_THE_PROFIT_DROP_2026-12-01.md`.
This is a desk attribution: no run was launched. It reads the books already on disk. Parts 1 (the
cut-over) and 2 (the bookkeeping cap) are not done here, so the ruling stays in the advisor folder.*

## For the advisor to relay

Published net fell from **£702,471** to **£430,254**, a fall of **£272,217**.

1. **The company got smaller. This accounts for £182k–£204k.**
   - On 27 Nov the director's own 20 Oct stop rule fired, because production memory was over its
     allowance. Production went back from 400 *households* to 400 *supply points* (311939bb7e).
   - A dual-fuel home is two supply points, so the founding book fell from 683 accounts to 391.
     Over the whole run, accounts fell from 1,382 to 1,028 and bills from 54,111 to 37,934 (−30%).
   - This is not a profit or loss on any customer. It is the same business run at about 70% of the
     size.
2. **Electricity losses. This accounts for £53k–£74k, and it is a correction.**
   - Since 27 Nov the world charges the supplier for transmission and distribution losses on
     domestic electricity (S3, 802a18f42e). Ofgem's cap includes these losses, and the energy line
     had been 9–11% light.
   - It was measured as a one-variable pair on 30 Nov
     (`SEAT_GRADE_S3_THE_LOSSES_ARM_AGAINST_S1S_BOOK.md`): −£78,079 on a £733k book, or 10.6%.
   - The figure is truer. It is also a live gap in the company: **the company does not yet price
     losses into its tariffs**, as a real supplier does. Pricing them is the owed follow-on in
     `SEAT_FINDING_THE_WORLD_SETTLES_METERED_KWH_AND_NO_LOSSES_SO_THE_ENERGY_LINE_IS_9_TO_12_PCT_LIGHT_2026-10-25.md`,
     so part of this fall is margin the company can win back.
   - The two ranges in 1 and 2 are the same £256.6k split two ways: scale first then losses, or
     losses first then scale. Nothing on disk measures the interaction between them.
3. **Four other corrections, landed in the same step, net to about −£4k together.** They cannot be
   split from each other.
   - quoted first terms bill at their quote (637c051d24, 825c24de74);
   - a failed level final nets the world's credit (24ea45b355);
   - SVT drift rolled over the days supplied (054102c236).
   - Each makes the figure truer. Their combined residual rests on one assumption, stated below.
4. **We cannot tell yet: about £11k in two small steps.** No book isolates any single change in
   either step.
   - −£4,139, households book (601887d76a → d640bd67e4): one home, one life across its two fuels
     (66911e6380), and 64 more ERA5 weather cells (81010590b5).
   - −£7,288, supply-point book (4456eac706 → 372beda92f): 75 new ERA5 cells for the smaller book
     (2dcf6b7097), B8's blind retention holdout switched on (61c00eeb50), and the 2021 anchor
     re-fit (c4117de700).
5. **Not in this window**, of the causes the ruling named:
   - the Market Stabilisation Charge, billing every won account, closures and refunds were all in
     the £702k book already;
   - the electric-prior-bill fix (89b48166d1) lands after 372beda92f, so it is in neither book.

Per bill, net fell in every year: by 6–12% in eight of them, by 26% in 2021 (£6.19 to £4.60), and
in 2022 from −£11.07 to −£16.28. That is the
signature of losses: electricity wholesale cost rose from 36.8% to 41.3% of electricity revenue,
while gas stayed at about 53–54%. Gas net per pound of revenue fell by under one point.

## The chain, book by book

All are full-window, non-fast books in `docs/reports/`, on the same world digest `cdba75ebb9197b33`.

| book | net £ | bills | accounts | step £ |
|---|---|---|---|---|
| 601887d76a_20261126T232042Z (published 27 Nov) | 702,471 | 54,111 | 1,382 | |
| d640bd67e4_20261127T042830Z | 698,332 | 54,109 | 1,382 | −4,139 |
| 825c24de74_20261127T163404Z | 437,542 | 38,287 | 1,030 | −260,790 |
| 4456eac706_20261130T034743Z | 437,542 | 38,287 | 1,030 | 0 |
| 372beda92f_20261130T131841Z (published 1 Dec) | 430,254 | 37,934 | 1,028 | −7,288 |

The steps sum to −£272,217, to the pound.

**The −£260,790 step, split.**
- S3 is applied as its measured relative effect (10.65%).
- Scale is applied pro rata to bills (×0.7076).
- Order A: S3 first gives −£74,348, then scale −£182,459.
- Order B: scale first gives −£204,199, then S3 −£52,608.
- Either order leaves a residual of **−£3,983** for the four other corrections.
- **The assumption:** net per bill is the same in a 400-supply-point book as in a 400-household
  book. That is unmeasured. A supply-point book has a different fuel mix, so the residual is only
  as good as that assumption.

## What would settle the rest

- A losses-off arm on the 400-supply-point book would replace the two-order range with one number.
  It needs one full run (about 2.5 hours).
- The four corrections in the big step could each be isolated by four more runs.
- Recommendation: **do not spend those runs** unless the director asks. The causes are known,
  three-quarters is book size, and the largest priced cause has already been measured one variable
  at a time. Per R5, no stated question needs the extra precision.

Probes: `/tmp/w_profit_cmp*.py` and `/tmp/w_profit_yr.py`, scratch, read-only over the books named
above.

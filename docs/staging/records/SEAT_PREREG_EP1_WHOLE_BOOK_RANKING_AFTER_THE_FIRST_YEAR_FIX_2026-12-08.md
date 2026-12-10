**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` · **Claim:** `atom-ep1-clv-three-horizon` (L3 step 2)

# Pre-registration: does EP1 still order the book once it values the first-year accounts it used to leave out?

Filed 2026-12-08 at origin `e630e6ae7f`, before any book carrying that commit exists. This is step (2)
of the row's L3 steps: re-grade the held-back ranking on the whole graded book and close P5 of
`SEAT_PREREG_EP1_A_CRISIS_ROBUST_RATE_2026-12-01.md`.

## What is already known, and so is not a prediction

Measured this turn on the c1cee268d books (`/var/tmp/se-ep1r1/books`). **Every graded account EP1 left
unvalued was first settled in the cut year, and no scored account was.** At 2020 that is 269 of 269
unvalued against 0 of 352 scored. At 2022 it is 124 of 124 against 0 of 651. At 2023 it is 381 of 381
against 0 of 688. P5's "unvalued" population is therefore exactly the first-year accounts. e630e6ae7f
removed the gate that blanked them: `_clv_observables` took a margin only from the enterprise value's
`by_customer`, which drops accounts with no renewal point. So the fix should reach the whole graded book.

The grade script (`/var/tmp/se-ep1whole/grade.py`, sha256 `4f1dc3129686675f…` as filed) reproduces the published
scored-only I1 terms to four places on those books: 2020 +0.1359 [+0.0920, +0.1810], 2022 −0.0414
[−0.0713, −0.0103], 2023 +0.1878 [+0.1600, +0.2173].

## What the things are

- **The term** is the within-segment Harrell's C − 0.5 of I1 against `realised_margin_gbp`, with
  pairs pooled across the six books and a 2,000-draw account bootstrap within each book, seed 0. It
  is `r3.py`'s measure, copied unchanged. The stamped LEX-minus-flat `within` is printed per book
  beside it, but it is not graded.
- **W** is the term over every account the re-run scores.
- **O** is the term in the same re-run, restricted to accounts not first settled in the cut year:
  the population the old gate scored. Membership comes from `homes_*.csv` `first_settled`, the
  test the census above used.
- **O0** is the scored-only term on the c1cee268d books.
- **O − O0** is world drift. Many commits separate c1cee268d and e630e6ae7f, so it is not attributed.
  **W − O** is inside one run, so it is the effect of adding the first-year accounts, and only that.

## Predictions (filed blind)

- **P1 (instrument).** At every cut, still-unvalued accounts are at most 2% of graded (≈75%).
  Anything left is a first-year account with no settled-year margin. The result names them.
- **P2 (the question, 2020).** W > 0 with the interval excluding 0 (≈70%).
- **P3 (2023).** W > 0 with the interval excluding 0 (≈80%).
- **P4 (2022).** W's interval includes 0 or lies below it (≈70%). R0's crisis-year reversal is not
  repaired by adding accounts.
- **P5 (dilution).** W − O < 0 at both 2020 and 2023 (≈55%), with the 2023 interval excluding 0
  (≈40%). Reasoning: a first-year I1 is a part-year margin per settled year, so it is noisier. That
  noise should cost more than the cross pairs gain from first-year accounts realising less
  (AUC −0.07 at 2020, about −0.2 at 2022/23).
- **P6 (drift).** |O − O0| ≤ 0.03 at each cut (≈60%).

**Rule.** If P1 holds and W's interval excludes 0 at 2020 and 2023, the row's caveat
`EP1_RANKING_SCOPE` ("graded on the accounts EP1 scored … not the book") is replaced with the
whole-book statement. Otherwise the caveat stays and carries W.

## The run

Six members of the c1cee268d family (seeds 61113–61118, F=40, `all_wins`, `value_arm`), run in two
waves of three. Driver `/var/tmp/se-ep1whole/drive.sh` pins `e630e6ae7f` in its own worktree and
refuses a tree without the fix. Job `ep1-whole-book-first-year-fix`, artefact
`/var/tmp/se-ep1whole/readout.json`. The last run took 75 min at a 10.5 GB peak.

## Result

*Appended below after the read. No line above is to be edited.*

Graded 2026-12-10 by the seat on the six books the driver wrote on 2026-12-08 (`/var/tmp/se-ep1whole/books`,
pinned tree `e630e6ae7f`, all six members rc=0, readout rc=0). `grade.py` was run unchanged
(sha256 prefix `4f1dc3129686675f` matches the filed one). Within-segment C − 0.5 of I1 against
realised held-back margin, pairs pooled over six books, 2,000-draw account bootstrap, 95%:

| cut | graded (first-year) | unvalued | W, whole book | O, old subset | O0, c1cee268d | W − O, same run |
|---|---|---|---|---|---|---|
| 2020 | 671 (294) | 0 | +0.138 [+0.109, +0.167] | +0.160 [+0.121, +0.200] | +0.136 [+0.092, +0.181] | −0.022 [−0.050, +0.006] |
| 2022 | 742 (116) | 0 | −0.001 [−0.031, +0.027] | −0.054 [−0.085, −0.024] | −0.041 [−0.071, −0.010] | +0.053 [+0.036, +0.072] |
| 2023 | 984 (315) | 0 | +0.179 [+0.155, +0.202] | +0.197 [+0.166, +0.226] | +0.188 [+0.160, +0.217] | −0.017 [−0.037, +0.003] |

- **P1 held.** 0 of 671, 742 and 984 graded accounts left unvalued.
- **P2 held.** 2020 W +0.138, interval excludes 0.
- **P3 held.** 2023 W +0.179, interval excludes 0.
- **P4 held.** 2022 W's interval includes 0.
- **P5 split.** The point leg held: W − O < 0 at 2020 (−0.022) and 2023 (−0.017). The interval leg
  missed: 2023's interval [−0.037, +0.003] includes 0. Dilution is the sign the data lean to, but it
  cannot be told from none.
- **P6 held.** |O − O0| = 0.025, 0.013 and 0.009.

**Not predicted:** at 2022 the first-year accounts *repair* the crisis-year reversal, by +0.053
[+0.036, +0.072] within one run. The old subset stays reversed (−0.054). The whole book goes to flat,
not to positive, so P4 still held. A first-year account at 2022 has only shock-year margin, so I1 and
realised margin share a regime. That is a hypothesis, not tested here.

**Rule fired.** P1 held and W excludes 0 at 2020 and 2023, so the caveat is replaced. It is keyed to
the count (`tools/seed_family.py::ep1_ranking_scope`), not retired: a cell that leaves any account
unvalued still prints the P5 caveat.

**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` · **Claim:** `ep1-crisis-robust-rate-prereg` (Lane 0 delivery)

# Pre-registration: a rate EP1 could form at a cut without hindsight that survives a history ending inside the shock

Filed 2026-12-01 at origin `cc52808a2`, before any of the measurements below is run. What is already
known, and so is **not** a prediction here: the pooled stamped terms (2020 +0.136, 2022 −0.041,
2023 +0.188), and from `SEAT_PREREG_EP1_WHY_THE_RANKING_REVERSES_AT_THE_2022_CUT_2026-12-01.md`
(`2e727d711`): on the 277 veterans, I1_2020 ranks the 2022 outcome at +0.245 and I1_2022 at −0.043;
on the 374 newcomers I1_2022 ranks at −0.120; E1 (2023 cut, 251 accounts) I1_2020 +0.233 against
I1_2023 +0.266. The cross-group pairs (a veteran against a newcomer in one segment) have not been read.

## What the things are (said before differencing them)

- **The shock window** is settlement months 2021-09 to 2023-03. Start: the first month of the
  supplier-failure wave (Hub Energy Jul–Aug 2021, then five failures in Sep 2021, Oxera for Ofgem,
  May 2022, Table 3.1; `docs/market_research/gb_supplier_failures_and_solr_transfers_2021_22.md`),
  public at the time. End: the window the repo already uses for the same regime
  (`tools/couple_w2_11_d5.py::_GAS_CRISIS_END`, Ofgem's cap trajectory through the EPG period). The
  end is not needed at the 2022 cut, which falls inside the window, and it is history by Dec 2023,
  so neither cut reads hindsight. No other boundary was tried and none will be.
- **R0** is I1 as built: lifetime `settled_year_margins` on records settled by the cut.
- **R1 (set aside)** is the same function on the records settled by the cut whose month is **outside**
  the window. An account with no such month falls back to R0, and the count that fell back is
  reported per cut. Down-weighting by a fraction is not tested: the fraction would be a number picked
  to fill a slot.
- **R3 (carry forward)** is, at a cut inside the window, I1 at the last cut before it (2020) for an
  account EP1 valued then, else R0. At a cut outside the window R3 is R0. A supplier holds both
  numbers in Dec 2022.
- **The term** is within-segment Harrell's C minus 0.5 against `realised_margin_gbp`, on I1 alone
  (the measure `read.py` used, which reproduced the stamped (L, I1) terms to four places). Pairs
  pool across books; intervals are a 2,000-draw account bootstrap within book, seed 0.
- **A contrast** Rk − R0 is on the same accounts and the same pairs. **Supported** when its
  predicted sign holds and its 95% interval excludes 0; **refuted** when the opposite sign excludes
  0; otherwise **cannot tell**. **A control degrades** when Rk − R0 at that cut is negative with an
  interval excluding 0.

## Tests and blind predictions

**Measurable now, on the six e8aed6d01 books' stamped rows:**

- **P1, R3 at the 2022 cut (the test).** 651 accounts. Prediction: R3 − R0 > 0, interval excludes 0
  (≈85%). R3's own term > 0 with interval excluding 0 (≈55%): the newcomers still carry R0's −0.120
  and the cross pairs compare two rates formed over different years, which may order badly.
- **R3 controls.** 2020 and 2023 are R0 by R3's rule. They cannot degrade, so they are not tests;
  this is stated so the reader does not count them as evidence.

**Needs the instrument extended (this turn) and the six books re-run (handed on):**

- **P2, R1 at the 2022 cut (the test).** Prediction: R1 − R0 > 0, interval excludes 0 (≈75%); R1's
  own term > 0 excluding 0 (≈50%). Fallback share at 2022 predicted above 30% of accounts (≈60%),
  because a newcomer acquired after Aug 2021 has no month outside the window.
- **P3, R1 at the 2023 cut (control).** Prediction: does not degrade (≈65%). At 2023 R1 keeps the
  pre-Sep-2021 months and Apr–Dec 2023 and drops the window.
- **P4, R1 at the 2020 cut (sanity).** No 2020 month is in the window, so R1 = R0 for every account
  and the term is identical to six places. A difference is an instrument defect, not a finding.
- **P5, the F11 caveat (U3).** The re-run also stamps each graded-but-unvalued account's segment and
  realised held-back margin. Within segment at 2020, AUC of unvalued against scored on that margin:
  prediction |AUC − 0.5| < 0.10 (≈55%). If it is not, the +0.136 2020 term is stated as graded on a
  population that differs from the book.

## What done means

R3 graded and appended below; the instrument stamps R1 and the unvalued rows with a control that a
record settled after the cut moves neither; the re-run handed on with its own output path. EP1's
production rate is **not** changed on this evidence: a rate that wins on six books of one world is a
candidate for a G9-visible design note, not a build.

## Result

*Appended below after the read. No line above is to be edited.*

## Result for P1, read 2026-12-01 after the prereg was committed (`023766150`, 19:20Z): R3 lifts the 2022 ranking, but by itself it is not shown above flat

Script: `/var/tmp/ep1_2022/r3.py`. It reproduces R0 at 2022 as −0.0407 [−0.0710, −0.0095] on 651
accounts (277 veterans).

| measure, 2022 cut, 651 accounts | result | prediction | grade |
|---|---|---|---|
| R3 − R0 (same accounts, same pairs) | **+0.071 [+0.052, +0.092]** | > 0, excludes 0 (≈85%) | **supported** |
| R3's own term | +0.030 [−0.004, +0.066] | > 0, excludes 0 (≈55%) | **cannot tell**, so this prediction missed |
| books where R3 > R0 | 6 of 6 | (not registered) | |
| books where R3 < 0 | 2 of 6 (61114 −0.016, 61117 −0.060) | (not registered) | |

**What it says.** Carrying the pre-shock rate forward removes the reversal: every book moves up,
and the pooled term goes from below flat to not distinguishable from flat. It does **not** restore
"inference beats flat" at the 2022 cut. The newcomers still carry R0's crisis rate, and 374 of the
651 accounts are newcomers. The unregistered cross pairs (one veteran and one newcomer in the same
segment) move from +0.009 to +0.042, so mixing two rates formed over different years does not by
itself order the cross pairs badly. R3 has no answer for an account acquired inside the shock.
That is the gap R1 is meant to test. R1 keeps a newcomer's months before September 2021, and only
for a newcomer that has some.

R3's controls are R0 by its rule (see above), so this result says nothing about 2020 or 2023.
P2 to P5 wait for the re-run.

## Result for P2 to P5, read 2026-12-02 on the six re-run books (longjob `ep1-r1-six-books`, pinned `c1cee268d`): R1 reverses the 2022 reversal and beats flat, but the 2020 term is graded on a population that differs from the book

Script: `/var/tmp/ep1_2022/r1.py`. It imports `term` and `boot` from `r3.py` unchanged: within-segment
C − 0.5, pooled across books, 2,000-draw account bootstrap within book, seed 0. Books:
`/var/tmp/se-ep1r1/books/member_6111[3-8].json`.

| test | result | prediction | grade |
|---|---|---|---|
| **P4**, R1 at 2020 (sanity) | R1 = R0 on all 352 accounts to six places; term +0.135902 both; 0 fallbacks | identical | **holds**, the instrument is sound |
| **P2**, R1 − R0 at 2022 (651 accounts) | **+0.152 [+0.126, +0.177]** | > 0, excludes 0 (≈75%) | **supported** |
| P2, R1's own term at 2022 | **+0.110 [+0.081, +0.139]** | > 0, excludes 0 (≈50%) | **supported** |
| P2, fallback share at 2022 | 84 of 651 (12.9%) | above 30% (≈60%) | **missed** |
| **P3**, R1 − R0 at 2023 (688 accounts) | +0.015 [−0.010, +0.038]; R1 +0.203 against R0 +0.188 | does not degrade (≈65%) | **holds** (cannot tell whether it helps) |
| **P5**, unvalued against scored, within segment, 2020 | AUC − 0.5 = **−0.068 [−0.118, −0.016]**, 269 unvalued against 352 scored | \|AUC − 0.5\| < 0.10 (≈55%) | point holds, **but the interval excludes 0** (below) |

Per book at 2022, R1 is above R0 in 6 of 6 and above 0 in 6 of 6 (lowest 61117 +0.033, 61114
+0.043). R3 (P1) left two books below 0.

**What it says.** Setting the shock window aside reaches the newcomers that carrying the 2020 rate
forward could not. Only 12.9% of the 2022 accounts have no month outside the window, not the third
predicted, so most newcomers acquired around the shock still have pre-September-2021 months to rate
on. At the 2022 cut R1 ranks the outcome as well as the built rate does in a calm year (+0.110
against 2020's +0.136), and it costs nothing at 2023. On six books of one world, "inference beats
flat" survives the stress year with this rate. As registered, this makes R1 a candidate for a
G9-visible design note, not a change to EP1's production rate.

**P5 is the caveat.** The registered threshold is met (|−0.068| < 0.10), but the interval excludes 0:
within segment, the accounts EP1 left unvalued at 2020 realise lower held-back margin than the ones
it scored. The 2020 +0.136 is therefore stated as graded on the scored accounts, a population that
is better than the book. It is worse at the later cuts (unregistered: 2022 −0.200 [−0.252, −0.148]
on 124 unvalued; 2023 −0.214 [−0.249, −0.180] on 381). The unvalued are not a random omission:
the book's weakest accounts are the ones the term never sees. The terms say how well EP1 orders the
accounts it values. They do not say how well it orders the book.

**R0 drifted between the two runs (a finding, not attributed).** Each cut has the same accounts in
both runs, but I1 moved by more than 1e-4 on 89/192/217 accounts at 2020/2022/2023, and realised
margin moved on 127/203/200. The pooled terms barely move (2020 +0.1359 both; 2022 −0.0407 →
−0.0414; 2023 +0.188 both to three places), and per-book stamps differ by up to 0.0034 (61114 at
2022). Sixty-three commits separate `e8aed6d01` and `c1cee268d`. Five of them touch `simulation/` or
`company/`: `89b48166d`, `115e591a5`, `a98c92b46`, `4734b6fb2`, `41edb5fcd`, and D48's smart-meter
exchange defaulting on is the likeliest. More than one thing changed, so I cannot yet say which. The
R1 contrasts above are all inside the one re-run, so the drift does not touch them. P1's R3 numbers
come from the older books and are not re-read here.

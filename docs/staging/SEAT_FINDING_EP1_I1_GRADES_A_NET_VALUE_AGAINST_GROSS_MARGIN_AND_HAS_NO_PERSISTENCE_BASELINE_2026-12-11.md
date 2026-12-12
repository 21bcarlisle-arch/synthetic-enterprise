**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` (L3 step 3, HARDEN)

# EP1's I1 grade scores a net-of-all-costs value against gross held-back margin, and has no persistence baseline (2026-12-11)

**Where it came from.** The cold-eyes re-walk of the full render at 99a01b437c
(`/var/tmp/ep1-rewalk-out/ANNUAL_REPORT.md`, not published). Its scoring is in
`SEAT_FINDING_EP1_EXPERT_HOUR_THE_PUBLISHED_TABLE_DOES_NOT_CARRY_THE_RANKING_2026-12-10.md`, in the section
"Re-walk result". The three pre-registered checks passed. These two gaps came from the blind reader,
and both survived adjudication against the code. They are what keeps EP1 at L2.

## G1: the grade's target is not the quantity EP1 estimates (MAJOR)

EP1's forward value is built on `net_of_all_costs_margin_gbp` (`saas/clv_model.py:66` →
`company/analytics/customer_value_view.py::settled_year_margins`): cost-to-serve and bad debt are
already in it. `forward_clv.ep1_held_back_ranking` ranks it against the backtest's `realised_margin_gbp`,
which its own limitation line calls "settlement-record net before cost-to-serve and bad debt"
(`company/analytics/forward_clv.py:1345`). So I1 measures whether a net value orders accounts by gross
margin. The cut where bad debt peaks, 2022, is the one that cannot tell. That is consistent with the
mismatch, but nothing shows the mismatch causes it. **I cannot yet say.**

**Before dividing, what each side counts.** Left: EP1 `tenure_expected`, £ PV of future net-of-all-costs
margin. Right: £ settlement-record margin realised from the cut to book end, before CTS and bad debt.
A C-statistic needs only an order, but the two orders differ wherever CTS or bad debt differ across
accounts.

**Prediction, filed before any measurement.** Re-grade I1 with a realised margin on EP1's own basis
(net of all costs, from the same cost-to-serve over the held-back months only). I predict 2020 and 2023 stay
positive, within ±0.03 of the gross grade. I predict 2022 moves by more than either of them, because
bad debt is concentrated there. I do not predict which way it moves.

## G2: no persistence baseline, so I1 cannot separate inference from persistence (MAJOR)

The only comparator is the flat rule, which scores 0.5 by construction. EP1's H2 is the account's own
settled margin times a book-level survival sum, so within a segment its order is close to the order of
trailing margin. I1 > 0 may therefore be "past margin persists" rather than anything EP1's time model
adds. The honest comparator is a trailing-margin ranker on the same pairs: each account's settled margin
per year to the cut, with no hazard. Report EP1's C minus the persistence C, paired, with a 95% interval.

**Prediction.** EP1 − persistence straddles zero at every cut on one book. If so, I1 is evidence that
the company's own margin observation ranks customers, and that is the claim the page should make. It
is not evidence of EP1's time model.

## Carried from the 12-10 walk (minor, open)

- F6: first-year accounts are mostly valued negative on part-year margin, and nothing explains it.
- F7: ceased accounts print `no_margin_observed` instead of their population reason.
- F9: the portfolio-cohort column is a single figure, with no aggregate and no explanation.
- Wording: "Portfolio mean value per account" collides with the legacy "Portfolio CLV Evolution", so
  rename it "EP1 mean value per account". `move_term_clause`'s zero-straddling branch says "held",
  but it should say "cannot tell whether it held".

## What both need

The settled records of a run (`phase2b.all_records`). The reduced output does not keep them. One
long job can answer G1 and G2 together: run `ep1_held_back_ranking` with (a) a net-basis realised
margin and (b) a persistence ranker, on the six-book family or at least on one full run. Its
output should go into the report's held-back section beside the existing I1 row, so the re-walk after it reads both.

## Both comparators in code (76b8950262, 2026-12-11)

`forward_clv.ep1_held_back_ranking` now grades, per cut and on EP1's own graded accounts:
`persistence` (EP1 minus persistence against the gross held-back margin), `net_basis` (EP1 minus
flat against held-back margin net of all costs, with cost-to-serve rebuilt on the held-back records
only: `held_back_net_of_all_costs`), and `net_basis_persistence` (EP1 minus persistence on that net
target). All three use the I1 jackknife. The report prints them under the I1 table.

**What persistence is here, and what that does to the reading.** The persistence ranker is I1 alone:
`settled_year_margins` to the cut, with no hazard and no legs key. EP1's graded score is
LEX(L, I1), and it has no hazard in it either. It ranks identically to `tenure_expected` within a
cut, because the survival sum is book-level. So EP1 minus persistence measures exactly what the
legs key adds to "past margin persists". No term can isolate the time model on ordering, because
the time model does not change the order within a cut. G2's question about it is answered by this
construction, not by the run. The run measures the legs key.

Control: `tests/company/analytics/test_ep1_persistence_is_graded_on_ep1s_pairs.py` withholds one
account from EP1. It fails if persistence is graded on other pairs: grading persistence over every
backtest forecast turns 2 of its 3 legs red.

**Run:** one seed-family member, seed 61107 (founders 40, value_arm, the six-book shape), at
76b8950262. Long job `ep1-persistence-61107-at-76b895026`, artefact
`/var/tmp/ep1-persist/books/member_61107.json`, queued 15:22 for memory headroom. The six-book stamp
of this seed at def2b9fd read I1 2020 +0.191 [+0.081, +0.301], 2022 −0.086 [−0.172, −0.000],
2023 +0.176 [+0.095, +0.257]. Results go under each prediction above when the job ends.

## Pre-registration for the 61107 run, filed before its artefact (2026-12-11, ~17:50Z)

Filed while `/var/tmp/ep1-persist/books/member_61107.json` does not exist (checked just before
writing). The unit `longjob-ep1-persistence-61107-at-76b895026-queued` is still queued on memory.
These predictions restate G1 and G2 in the terms the report actually prints, now that the construction
is known. EP1 is LEX(L, I1) and persistence is I1 alone. The difference is only whether a dual-fuel
account is put ahead of a single-fuel one whatever their rates. Grading: continuation
`ep1-persistence-61107-grade`.

- **V (void check, first).** EP1's own gross I1 must be printed at all three cuts, on the same pair count as
  `persistence`. If the counts differ, or a term is missing, the run is void for this grade. Not a void
  condition: the def2b9fd stamp differs from 76b8950262, so it need not reproduce exactly. I predict
  only its sign, 2020 and 2023 > 0 and 2022 ≤ 0.
- **P1 (G2, gross target).** EP1 minus persistence: the jackknife 95% interval contains zero at every
  cut, and every point estimate is within ±0.03. Refuted if any interval excludes zero.
- **P2 (G2, net target).** `net_basis_persistence`: as P1, an interval containing zero at every cut.
- **P3 (G1, net target).** `net_basis` (EP1 minus flat, net of all costs): 2020 and 2023 within ±0.03
  of their gross EP1 minus flat; 2022 moves by more than either of them, in either direction.

**What each outcome would change.** If P1 and P2 hold, the page's I1 claim becomes "the company's own
observed margin ranks customers", which is persistence, not inference. EP1 stays at L2 on ranking, and
the legs key is carried as adding nothing measurable on one book. If P1 is refuted with EP1 above
persistence, the legs key earns its place, and the six-book family is the next run before that is
published. If it is refuted with EP1 below, the legs key harms the order: that becomes a finding against
`ep1_scores`. If P3 fails at 2020 or 2023, the gross/net mismatch matters outside the bad-debt year, and
G1's fix is not optional.

**Relaunched after the 09:31Z restart (2026-12-12, delivery lane).** `ep1-persistence-61107-at-76b895026`: it was still queued on memory and never started; its first launch died in the 09:31:46Z guest restart on 2026-12-12 before writing its artefact, so nothing was read from it. It was relaunched between 12:51Z and 12:58Z through `background.launch_long_job` (delivery lane, `relaunch-the-supplier-readings-the-0931-restart-killed`) at the same sha, command and artefact. **The relaunch is the first reading, not a second look at an answer**; the predictions above stand unedited. Its worktree `/var/tmp/ep1-persist-wt` was recreated at 76b8950262.

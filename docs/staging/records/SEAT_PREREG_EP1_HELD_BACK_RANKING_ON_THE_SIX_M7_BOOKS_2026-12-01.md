**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` · **Claim:** `ep1-ranks-held-back-value-on-the-six-m7-books` (Lane 0 delivery)

# Pre-registration: does EP1's "legs, then rate" value ranking beat the flat twin on the six M7 books?

Filed 2026-12-01, at origin `091b2397d5`, **before any of `/var/tmp/b11m7/m7/member_6111[3-8].json` or
`homes_6111[3-8].csv` was opened**. No EP1 prereg or result on seeds 61113–61118 exists in
`docs/staging/` or `docs/staging/records/` (grep for `6111` across EP1 records found only B11's M7 prereg).

## The question

At the 2020 cut (belief formed from records truncated at 2020-12-31), does EP1's ranking order
customers by **realised held-back margin** (the margin each account actually earned after the cut,
to the book's end) better than the flat twin's ranking?

- **EP1's ranking:** `LEX(L, I1)`, which ranks by fuel-leg count L first, then by EP1's own
  three-horizon value I1. This is the rule from `SEAT_FINDING_EP1_LEGS_THEN_RATE_..._2026-10-01.md`.
  I1 comes from `company.analytics.customer_value_view.build_three_horizon_clv_snapshots` on the
  member's own settlement records and roster.
- **The flat twin:** `forward_clv`'s flat rule (`flat_margin_gbp`): the segment-level margin and
  hazard, fitted through the cut.
- **The statistic:** the same as `95cec7822b`'s. A concordance (AUC-form) of each ranking against
  the realised outcome, taken over **same-segment pairs only**, paired as EP1 minus flat on the same
  accounts. It is pooled over the six books with inverse-variance weights and given a 95% interval
  and the 98.3% Bonferroni bound (z = 2.394). Each book is also reported on its own.

## Predictions (filed blind)

- **P1 (pooled, 2020):** the point is in [0.00, +0.15]. The 95% interval excludes 0: about 45%. It
  includes 0: about 55%. Basis: legs-then-rate's +0.13 to +0.17 over I1 on the default book. Within
  segment, though, a segment largely *is* the leg split (resi elec / resi gas / dual), so L carries
  little information inside a segment. Most of the discovery effect could vanish under the
  within-segment restriction.
- **P2 (per book):** at least 4 of 6 books cannot tell at 95%. The book size is about 125–140 graded
  accounts (M7's own count).
- **Rule:** the pooled interval clears 0 at 98.3% means "EP1 ranks better". It clears below 0 means
  "flat ranks better". Anything else means "straddle — cannot tell".

## The exit, stated before looking

EP1 needs per-account **settlement records** (with dates, fuel and margin) and the **customer roster**
(segment, acquisition date, contract type). The realised outcome needs per-account post-cut margin.
If the M7 member files carry neither raw records nor per-account monthly margin (`years[*].per_customer_monthly`
/ `per_customer_lifetime`), the read cannot be made without a new run. **That would be recorded as
"field missing", with the exact fields named, and no book is launched** (the drawing item's own
instruction). That counts as done.

## Result

*Appended below after the read. No line above is to be edited.*

## Result, read 2026-12-01: field missing, so not graded. The six M7 books cannot carry EP1's ranking.

Only the structure was read: the keys of `member_61113.json` and the header of `homes_61113.csv`.
No value was read, so P1 and P2 stay blind and can be carried, unrevised, to the first run that can
grade them.

**What each file holds.**
- `member_*.json` holds book-level scalars only (`seed`, `homes`, `wins_settled`, `commit`, peak
  memory, and so on) plus `b11_ranking`, which is the *finished* switch-key-minus-flat departure term
  per cut (`graded`, `departed`, `whole`, `within`, `within_pairs`, `pairs_excluded`). It has no
  per-account rows.
- `homes_*.csv` holds one row per home: `home_id, seed, segment, route, acquired, first_settled,
  tenure_days, still_supplied, net_value_gbp, bad_debt_gbp, provisioned_bad_debt_gbp,
  max_days_behind, behind_91, household_saving_gbp, kwh_elec, kwh_gas, has_gas_leg,
  company_vulnerability_flag`.

**What is missing, exactly.**
1. **The settlement records** (dated, per account, per fuel leg) that
   `build_three_horizon_clv_snapshots(settlement_records, customers, ...)` truncates at 2020-12-31.
   Without them, **I1 (EP1's own value at the 2020 cut) cannot be formed**, so LEX(L, I1) cannot be
   formed either. L itself is present (`has_gas_leg`).
2. **The realised held-back margin.** That is per-account margin after the cut:
   `years[*].per_customer_monthly`, which `forward_clv.book_from_run_output` reads. `net_value_gbp`
   is a whole-life total. Splitting it at 2020-12-01 needs the monthly series, and the series is not
   kept.
3. **The flat twin's margin** (`flat_margin_gbp`), which is per account. It is computed inside the
   member's `b11_book` and discarded. Only the departure-ranking difference is stamped.

**Why.** `tools/seed_family.py:508`: "The member does not keep its run output, so this is the only
place the term can be read." The run is pickled only on a table-shape error (`:644`). The member was
built to stamp B11's term, not EP1's.

**Verdict:** no grade (neither above, straddle nor below). EP1's held-back ranking is not
established on these books. No book was launched.

**What would make it gradable.** A cheap fix for the next seed-family run: have `member` stamp an
`ep1_ranking` term beside `b11_ranking`, computed from the same in-memory `run_output`. That term is
the within-segment, paired LEX(L, I1) minus flat concordance against held-back margin at the cuts.
`readout` would then pool it the way `pool_b11` does. This costs no extra box time on a run that
happens anyway. Re-running these six seeds only for this is one book's worth of box (about 6 × 60–75
min), and this record does not ask for it. The term should go onto the next run that uses these
seeds or fresh ones.

## Instrument and re-run, armed 2026-12-01 (before any re-run value exists; nothing above is revised)

**The term** is `tools/seed_family.py::ep1_ranking` (landed `e8aed6d01`). Every member now stamps it.
Two definitions the text above leaves open are fixed here, before the answer exists:

- **I1 is EP1's rate, not its value.** I1 is `settled_year_margins` on records truncated at
  `{cut}-12-31`. That is the `annual_margin_gbp` EP1's tenure-expected value multiplies, and it ranks
  the same as the m_b = B / L_b the legs-then-rate finding graded (within-cutoff Spearman 1.000).
  "EP1's own three-horizon value" above names the series. It does not name the horizon's GBP figure.
  An account is scored only if EP1's own snapshot at the cut valued it (`tenure_expected` not None).
  Any graded account EP1 left blank is counted in `ep1_unvalued`.
- **The concordance** is paired Harrell's C against realised held-back margin, over same-segment pairs
  of the B11 backtest's own graded accounts (segment = segment plus fuel). Its variance is a
  leave-one-account-out jackknife per segment, pair-weighted across segments. The flat twin's margin
  is one figure per segment, so it scores 0.5 within a segment. The term is therefore EP1's C minus
  0.5. Because segment includes fuel, L is constant inside a segment. That is P1's stated mechanism,
  and it is now true by construction.

**The re-run** is unit `longjob-ep1-m7-held-back-e8aed6d01`, driver `/var/tmp/se-ep1m7/drive.sh`. It
pins a worktree to `e8aed6d01`, then runs seeds 61113–61118 at 40 founders, `all_wins`,
`value_arm`, in two waves of three, as M7 did, and writes `/var/tmp/se-ep1m7/readout.json`. Its
`ep1_within_segment` is graded under P1, P2 and the rule above. It starts only after
`/var/tmp/se-d48-flip/run_output_on.json` exists, so it waits behind D48, and gives up after 36 h.
These are new books at a newer commit, not the M7 bytes. The B11 term they also stamp is not
re-graded by this record.

## Result, read 2026-12-01 from the armed re-run: EP1 ranks better at 98.3%. P1 HELD, on its 45% side. P2 REFUTED (3 of 6 books, not at least 4, cannot tell).

**The run is whole.** Unit `longjob-ep1-m7-held-back-e8aed6d01` ran both waves (`order.log`: 17:23Z to
18:44Z). All six members exited with rc=0, `readout rc=0`, `refused_members: []`, `readout.err` is empty,
and every `member_6111[3-8].json` carries `commit e8aed6d01f`. No partial family is graded here.

**Pooled, 2020 cut** (`readout.json` → `ep1_within_segment.2020`, 6 books, 6,108 same-segment pairs,
equal to the sum of the per-book `within_pairs`):

| | point | 95% | 98.3% (half-width × 2.394/1.960) |
|---|---|---|---|
| EP1 C − flat C | **+0.1359** | [+0.0919, +0.1799] | **[+0.0822, +0.1896]** |

The rule fixed above, "clears 0 at 98.3%", is met: **EP1 ranks better.** I re-pooled the per-book cells
by hand, with inverse variance and SE taken from the rounded 95% half-widths. That gives +0.1347
[+0.0811, +0.1883] at 98.3%. It is the same verdict, and the gap comes from the rounding.

**Per book, 2020** (`ep1_ranking.2020.within`, 95%):

| seed | scored | EP1 unvalued | pairs | EP1 − flat [95%] | at 95% |
|---|---|---|---|---|---|
| 61113 | 64 | 40 | 1313 | +0.189 [+0.092, +0.286] | EP1 better |
| 61114 | 54 | 43 | 819 | +0.085 [−0.030, +0.199] | cannot tell |
| 61115 | 61 | 45 | 1230 | +0.141 [+0.046, +0.237] | EP1 better |
| 61116 | 67 | 49 | 1119 | +0.145 [+0.040, +0.251] | EP1 better |
| 61117 | 59 | 46 | 874 | +0.106 [−0.006, +0.219] | cannot tell |
| 61118 | 47 | 46 | 753 | +0.110 [−0.022, +0.241] | cannot tell |

**Grades.**
- **P1, held.** The point, +0.136, is inside [0.00, +0.15], near its top. The interval excludes 0,
  which is the side I gave about 45%. The mechanism P1 named, that most of the discovery effect would
  vanish once L is held constant within a segment, did not show. EP1's rate alone keeps a within-segment
  effect about the size of the +0.13 to +0.17 that legs-then-rate showed on the whole book.
- **P2, refuted.** Three of six books cannot tell at 95%. I predicted at least four. Part of the miss
  is the book-size basis: I assumed about 125–140 graded accounts per book. The books actually scored
  47–67, because EP1 left 40–49 of each book's B11-graded accounts unvalued.

**What this does and does not establish. Read it before quoting the number.**
1. **The flat twin scores exactly 0.5 within a segment, by construction** (one margin per segment).
   So the term is EP1's rate ranking against chance inside a segment. It is evidence that EP1's
   inference carries per-customer information about realised held-back margin, which a flat rule
   cannot. It is not evidence that EP1 beats a stronger per-account baseline. No such baseline was
   tested.
2. **The test only covers accounts EP1 valued.** Across the six books, 269 B11-graded accounts were
   left unvalued (`tenure_expected` None) and 352 were scored, so about 43% were left out. If the
   unvalued accounts are the ones hardest to rank (short history at the cut), the effect is measured on
   the easier subset. This is untested. The direction is against the thesis, so per F11 the +0.136
   should be read as an upper-side figure for the whole graded book.
3. **Other cuts, not pre-registered and so not graded:** 2022 gives −0.041 [−0.071, −0.010], where
   flat ranks better at 95%. 2023 gives +0.188 [+0.160, +0.217]. The 2022 reversal is the one shape
   that matters here. 2022 was the year the wholesale shock repriced every account, and a rate learned
   through 2022-12-31 may rank the crisis year's margins rather than the margins after it. That is a
   hypothesis, not a finding. Grading it needs its own pre-registration before the 2022 per-account
   rows (already in these member files) are read for cause.
4. These are new books at `e8aed6d01`, not the M7 bytes. The B11 term in the same readout is not
   re-graded here, as stated above.

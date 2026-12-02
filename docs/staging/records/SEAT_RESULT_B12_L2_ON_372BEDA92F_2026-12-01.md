**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 4 · **Atom:** `B12_writer_one_reads_its_margin_on_the_unit_rate_so_a_renewal_floor_is_its_true_unit_cost`
**Knowledge:** `acquisition-and-retention-economics` -- save-offer page section 8e is the leg's page; nothing in it changes here

# B12 L2 on 372beda92f: leg 1 cannot be graded from the book, and the floor symptom is gone (2026-12-01)

*Delivery seat, LANE 0 draw `b12-l2-desk-grade-on-372beda92f`. Desk grade, no run launched.*

**Premise, re-measured.** `git merge-base --is-ancestor a6de6f977c 372beda92f` holds, so the
30 Nov book carries the put-back leg. The pre-leg book `run_output_6a588a832f_20261120T134224Z.json`
is on disk. Both are untracked files in the shared tree's `docs/reports/`. The premise was not
spent: no grade of a6de6f977c's prediction was on origin.

## Leg 1: a6de6f977c's prediction cannot be graded from either run output

The prediction, as filed: post-April-2023 fixed electricity terms' writer-1 unit-rate margin reads
GBP 34-42/MWh higher than the same terms on 6a588a832f (at 3.1 MWh; it scales as 1/volume).
Pre-2023 terms read GBP 5-6/MWh higher.

**The missing field.** The grade needs one record per ended term that carries
`(billing_account, commodity, term_start)` with either writer 1's margin rate or the inputs
`term_ended` takes (`net_margin`, `revenue`, `standing_charge_revenue`, `standing_charge_cost`,
`volume_mwh`). Neither book has one. I looked in:
- `dynamic_pricing_log`. It is keyed by the *renewing* customer and holds `recent_margin_rates`,
  the portfolio lookback window. Those rates carry no account or term key, so I cannot match a
  rate to its term.
- `per_cid_comm_pnl` and `per_cid_pnl`. These hold lifetime totals per customer, not per term,
  and have no standing-charge split.
- `bills`. These have `standing_charge_gbp` per bill but no `network_fixed_gbp`, no margin and
  no term key.
- `account_state_log`, `rate_decomposition_log`, `margin_feedback_log`, `basis_risk_terms` and
  `hedge_var_log`. All are keyed by term, but none carries the margin or the network fixed cost.

The book-to-book difference also could not be attributed if the field were there:
`git rev-list --count 6a588a832f..372beda92f` = 639 commits. A term-matched difference reads the
leg only where nothing else moved that term's margin, and gas, which the leg does not touch, moved
a lot (table below).

**What can be read, which is not a grade.** This is the median of writer 1's lookback mean at each
renewal, as a fraction of unit revenue, by the renewing term's start. It is printed so the next
reader does not have to re-derive it:

| book | fuel | period | writer-1 entries n | median lookback margin rate | median target |
|---|---|---|---|---|---|
| 6a588a832f | electricity | pre-2023-04 | 431 | -0.0620 | 0.0165 |
| 372beda92f | electricity | pre-2023-04 | 278 | -0.0206 | 0.0159 |
| 6a588a832f | electricity | post-2023-04 | 108 | -0.1400 | 0.0090 |
| 372beda92f | electricity | post-2023-04 | 71 | -0.0878 | 0.0095 |
| 6a588a832f | gas | pre-2023-04 | 282 | 0.0673 | 0.0685 |
| 372beda92f | gas | pre-2023-04 | 169 | 0.0720 | 0.0696 |
| 6a588a832f | gas | post-2023-04 | 71 | 0.0772 | 0.0308 |
| 372beda92f | gas | post-2023-04 | 53 | -0.0957 | 0.0326 |

The predicted put-back is about 17-21 points on a 2024 term (GBP 34-42 over a unit rate near
GBP 199). Post-2023 electricity moved +5.2 points. Pre-2023 electricity moved +4.1 points, and the
prediction for those terms is about 4 points. Post-2023 gas, which the leg cannot move, fell
17.3 points. So other changes are this size or larger, and I do not read the electricity rows as
support for the prediction or against it. **I cannot yet say.**

One thing the table does show on both books: writer 1's lookback reads **below** its target on
electricity in both periods. The L1 defect, where the standing charge was counted as margin, read
18-20% against 8%. That sign has flipped. Most electricity writer-1 entries are now surcharges, not
discounts (102 discounts of 349 on 372beda92f). Whether the post-2023 negative is the fixed
terms' real hedged loss or a remaining definitional gap is not established here. It needs the
per-term record.

## Leg 2: the L1 symptom, re-counted on 372beda92f

The L1 symptom was "21/21 held electricity renewals sat at a floor" (four seeds at d55598dd6,
`docs/staging/done/SEAT_FINDING_RENEWALS_SIT_AT_THEIR_COST_FLOOR_..._2026-10-14.md`). For "held",
this book has `retention_log` rows with `outcome == "retained"` (15 of 23 offers). Each was joined to
its `dynamic_pricing_log` renewal for the same customer, starting 0-120 days after the event.

- **Held electricity renewals at the floor: 0 of 13** (Wilson 95% interval 0.000-0.228). 12 were
  writer-1 surcharges, which have no floor to meet by construction (`renewal_rate_chain.py:474`).
  One was a discount that stopped above its floor (SYN-2016-579, 2020-12-11: contracted 152.93
  against a floor of 151.88). The 2 held gas renewals are not on the floor either.
- Over every writer-1 **discount** on this book, not only held ones:

| fuel | period | discounts n | floored n | Wilson 95% |
|---|---|---|---|---|
| electricity | pre-2023-04 | 77 | 40 | 0.410-0.627 |
| electricity | post-2023-04 | 25 | 17 | 0.484-0.828 |
| gas | pre-2023-04 | 86 | 0 | 0.000-0.043 |
| gas | post-2023-04 | 22 | 16 | 0.518-0.868 |

The symptom as defined does not recur: the held population no longer sits at its floor. That does
not mean writer 1's discounts never reach the floor, since about half of them still do. But
discounts are now under a third of electricity entries, not nearly all of them.

**Population caveat.** 372beda92f is one seed and its retention population is 13 held electricity
renewals, against 21 on four seeds at L1. The leg-2 result holds on this denominator and no more.

## Verdict

Leg 2 holds. Leg 1 cannot be graded because the field it needs is missing, so **L2 is not recorded**.
The map row is re-parked on the named missing field. The next piece is a build, not a book: emit
one record per ended term from `term_ended` with the five inputs and the account/fuel/start key.
After that, a single book grades the prediction's magnitude as `standing_charge_cost / volume_mwh`
by period, scaled to 3.1 MWh, and needs no cross-book difference, so 639 commits of drift do not
confound it.

Reader: `/var/tmp/b12_l2_read.py` and `/var/tmp/b12_l2_table.py`, run from the repo root against
the two run outputs named above.

## Addendum, same day: the missing field is built

The run now returns `term_margin_log`, one row per ended term with `term_ended`'s inputs
(`net_margin`, `revenue`, `standing_charge_revenue`, `standing_charge_cost`, `volume_mwh`), the key
(`billing_account`, `commodity`, `term_start`), `tariff_type` and whether writer 1 `admitted` it.
`extract_report_data` carries it into the saved payload, absent (never empty) on an older run.
Control: `tests/simulation/test_the_run_logs_writer_ones_inputs_per_ended_term.py`. No settled
figure moves. The map row's unpark condition is now met in code. The grade still needs a book
produced on a commit that carries the log; no book on disk does yet, so leg 1 stays **ungraded**.

## Addendum, 1 Dec 14:20Z: the grading book is queued

No `run_output_*.json` yet descends from a98c92b46f. The newest default book, 3e91a1c323 (07:52Z),
predates it. The book the drawn item named, `run_output_6a588a832f_20261120T134224Z.json`, cannot
grade this either. 6a588a832f does not descend from a98c92b46f, and the file holds no
`term_margin_log` (grep count 0). The sim-runner has deferred every cycle since 13:12Z on the memory
budget. The D48 pair is running, and two queued jobs come behind it.

So one default book is queued at b28fff8358, behind those jobs. The unit is
`longjob-b12-default-book-b28fff8358`, from the worktree `/var/tmp/se-b12book/wt`. It awaits
`/var/tmp/se-elecprebound/readout.json` and writes
`/var/tmp/se-b12book/run_output_b28fff8358_b12.json`. If the sim-runner publishes a descendant book
first, the grade takes whichever book arrives first.

The grade is fixed now, before the book exists. Take the fixed electricity rows of
`term_margin_log` with `admitted` true. Compute `standing_charge_cost / volume_mwh` per term, scaled
to 3.1 MWh, and split the terms at 1 Apr 2023 by `term_start`. Print n, the median and the IQR per
period before any prose. The prediction (a6de6f977c) passes only if the post-April-2023 median falls
in GBP 34-42/MWh and the pre-2023 median falls in GBP 5-6/MWh. Any other outcome is graded refuted,
with the measured figure.

## Addendum, 2 Dec: leg 1 graded on b28fff8358 — passes

Book: `/var/tmp/se-b12book/run_output_b28fff8358_b12.json`, `producing_commit` b28fff8358 (a
descendant of a98c92b46f). `term_margin_log` holds 11,174 rows, and 553 of them are fixed
electricity terms with `admitted` true. The rule is the one fixed above. "Scaled to 3.1 MWh" means
what the prediction means: a year of the term's fixed network cost spread over 3.1 MWh, which is
`standing_charge_cost / days * 365 / 3.1`. A term's days run to the next term start on the same
account and fuel. Terms with no next term (churned, or open at the run's end) have no observed
length. They are left out of the main reading and come back in the sensitivity row.

| period (term_start) | n | median GBP/MWh at 3.1 MWh | IQR | band | verdict |
|---|---|---|---|---|---|
| before 1 Apr 2023 | 331 | 5.57 | 5.33-6.07 | 5-6 | in band |
| from 1 Apr 2023 | 40 | 38.99 | 37.25-40.85 | 34-42 | in band |

Supporting rows (same book):
- **Per day.** The median is GBP 0.0473 pre and GBP 0.3312 post. The prediction said 0.045-0.048 and
  about 0.354. Every term with an observed length is 365 days (the IQR is 365-365).
- **Sensitivity: all 553 terms taken as 365 days**, so truncated terms are included. Pre: n 425,
  median 5.55, IQR 5.28-6.00. Post: n 128, median 35.53, IQR 18.47-38.24. Both medians are still in
  band. The low post quartile comes from terms cut short, which carry fewer days of cost.
- **Raw `standing_charge_cost / volume_mwh`, unscaled.** Pre median 6.52 (IQR 4.24-9.67), post
  median 41.60 (IQR 26.40-58.46). This number spreads with each household's volume. The prediction
  said it would ("scales as 1/volume"), so the rule grades the scaled figure.

**What this grades and what it does not.** The prediction came from the same cap nil-network
allowance that the build puts back. So a pass shows that the cost reaches writer 1 term by term, at
the size the cap table implies, and is not dropped, doubled or misdated across the TCR cut. It does
not show on its own that pricing got better. Leg 2 is the behavioural leg: held renewals no longer
sit at the floor (0/13 on 372beda92f). Leg 2's denominator caveat above still stands.

Leg 1 passes and leg 2 holds, so **L2 is recorded** (the ledger row for B12 at level 2, 2 Dec).
Open GAP, unchanged from the K8 page section 8e: gas has no fixed network share in the world, so
writer 1's gas standing charge still comes out whole.

Reader: `/var/tmp/b12grade/grade.py <run_output>`, run from the repo root.

Graded: b12 held=2 missed=0

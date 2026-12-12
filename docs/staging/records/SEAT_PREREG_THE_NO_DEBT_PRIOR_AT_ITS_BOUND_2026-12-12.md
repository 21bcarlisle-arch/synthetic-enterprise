# Prereg: the retention guard nets bad debt with the `no_debt` prior at its 1.33% bound

**Written 2026-12-12, before either arm exists.** Work item `atom-c29-decisions-stop-being-lookup-tables`.
Knowledge page (K8): `docs/market_research/should_the_retention_guard_spare_legs_its_bad_debt_belief_has_not_resolved_2026-12-10.md`,
§4 (Q1–Q4, fixed 10 Dec) and §5 (the bound, 12 Dec). Graded pair it follows:
`/var/tmp/retnet1114/{off,net}.json` at `e24a5725d2` (off: total_net £386,177.62, 20 offers; net:
£385,358.21, 8 offers).

## What changed, and the one field the pair differs in

`DecisionPolicy.bad_debt_prior_by_arrears_state` (default off). When on, a `no_debt` cell of the
company's bad-debt belief shrinks towards `PRIOR_LOSS_RATE_NO_DEBT_UPPER_BOUND` = 1.33% instead of the
whole-book 2%. Every other state keeps 2%. The arm `netbound` of `tools/_c29_retention_engagement_arm.py`
is `net` with that field on.

**The pair is `net` and `netbound`, both at this commit's origin head**, not `netbound` against the
10 Dec `net`: the head has moved since `e24a5725d2`, so a cross-head comparison would carry two
variables.

**Stated before the run: the field moves two readers, not one.** The belief is one belief. The
renewal price (`renewal_default_belief = own_book`, the standing policy) reads it as well as the
guard. So `no_debt` renewal strikes fall slightly too: by at most 0.67% of a year's energy bill
on an empty cell, and by 0.67%/(1+n) on a cell with n resolved account-years. That is a second
channel inside the one field. It is not a second variable. It does mean that a difference in
departures cannot be attributed to the guard alone.

## Predictions

- **D (drift, the new `net` against the 10 Dec `net`).** The 32 netting withdrawals of the 10 Dec
  table reproduce, ±2, matched on `(billing_account, event_date)`. If more than 2 differ, the head's
  drift is itself a finding, and Q1–Q3 are read only on the legs that reproduce.
- **Q1.** Of the 11 prior-only `no_debt` withdrawals, **6 ± 1** stay withdrawn in `netbound`: those
  with *r\** < 1.33% (0.0004–0.0094). The five with *r\** 0.0155–0.0189 are re-offered.
- **Q2.** SYN-2016-529 (2017-11-21, `worsening`, at the prior) stays withdrawn. Its prior is still 2%.
- **Q3.** None of the 7 resolved `no_debt` withdrawals is re-offered, beyond path divergence (±1).
- **Q4.** `total_net(netbound) − total_net(net)` lies inside the P5 bar's half-range of ±£7,038
  (the churn_roll gate, read into the 14 Nov prereg on 10 Dec). The sign is **not predicted.**
  Five re-offered saves at the 10 Dec `net` arm's mean of £118 an offer (£945.10 over 8) cost
  about £590, against whatever departures they prevent. The lower strikes are a transfer to payers that the
  run counts as lost margin. No default is decided on this pair; Q4 is read against P5 only.
- *Refutation.* If Q3 fails, `PRIOR_ACCOUNT_YEARS` carries the resolved cells: explanation (a) of the
  10 Dec result, and that weight is the next item ahead of the prior's level. If Q1 lands outside
  4–7, the path divergence is larger than the 10 Dec table assumed, and the counts are read as
  direction only.

## Launch

`/var/tmp/retnet1212/driver.sh <origin sha>`: a locked worktree at origin, `net` then `netbound`,
serial, through `background.launch_long_job --asserted-live-by` this file. Peak 7,000 MB and about
70 min an arm (the 10 Dec arms took 70 min each). The driver files the grade continuation
`grade-the-no-debt-prior-at-its-bound-pair`.

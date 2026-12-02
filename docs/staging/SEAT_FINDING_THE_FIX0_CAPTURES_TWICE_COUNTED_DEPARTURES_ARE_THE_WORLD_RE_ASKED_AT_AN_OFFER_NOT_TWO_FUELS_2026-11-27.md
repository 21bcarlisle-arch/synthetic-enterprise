**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# The fix-0 capture's twice-counted departures are the world re-asked at an offer, not a home's two fuels

*Lane 0 item `one-home-one-departure-decision-across-two-fuels`. Inputs: `/var/tmp/se-fix0-capture/departure_factors_fix0.json`
(282 rows, capture r2 at `f0012484a2`), its `capture.log` roster, `tools/capture_departure_factors.py`,
`simulation/run_phase2b.py` and `simulation/retention_offer.py` at `1c14ccff96`.*

## For the director, in plain English

The refit was blocked because 22 accounts appeared to leave twice. The item said these were dual-fuel homes
deciding once per fuel. **They are not.** The world already makes one leave-or-stay decision per home: the
electricity leg rolls, and the gas leg follows it (`departure_decision_leg`, in place since 16 Sep). What
doubled the count is the measuring tool. When the company makes a retention offer or a save offer, the world is
asked again, on the same dice, what the household would do at the lower price. The capture tool recorded each
of those "what if" answers as a separate decision. The world was right. The tool's count was wrong.

## The evidence (read from the capture, before any change)

- In **19 of the 35** duplicate (account, date) pairs, the account has **no gas leg** in the run's roster
  (`SYN-2016-045`, `SYN-2016-163`, …; no `…g` in `Gas customers:`). A home that buys one fuel cannot make two
  fuel decisions.
- In **35 of 35** pairs, the second row has a lower `new_rate_gbp_per_mwh` than the first, by about 3–5%. Two fuels
  would carry two unrelated rates. A discount produces exactly this pattern.
- `retention_modifier` is `None` on every row, because `ask_world_at_offer` passes a discounted **rate**, not a
  modifier. The capture's wrapper sits on `run_phase2b.roll_lifecycle_event`, and both re-asks
  (`ask_world_at_offer` at `run_phase2b.py:5070`, the save re-ask at `:5177`) resolve that name at call time. So
  the wrapper records every call.
- The "1 split" pair (churned, then renewed) is **an offer that worked**: the household leaves at the full rate and
  stays at the offer. The 1 triple is an offer followed by a save.

So the 1 split is not world behaviour, and the world needs no repair. The repair belongs in the capture.

## The repair

`tools/capture_departure_factors.py` writes **one row per decision**. The first call for a (supply point, term start)
is the decision at the price the household was quoted. Its factors and its `realized_churn_probability` are the
pre-offer ground truth, the same pre-offer quantity `answer_retention_offer` already keeps. Later calls on the same
key are nested under that row as `reasked_at` (kind `retention_offer` or `save_on_loss_notice`, the rate, the
world's P(stay) and its answer). No information is dropped, and no reader counts a hypothetical answer as a decision.

## Pre-registration (written BEFORE the probe and the re-capture)

- **P1.** A re-capture at the repair has **0** duplicate (customer_id, event_date) pairs in the renewal table.
- **P2.** The number of rows carrying a non-empty `reasked_at` is 25–45 (r2 had 35 pairs). Fewer than 15 would mean
  offers stopped being made, and the world has moved under the capture.
- **P3.** `account_denominator_refusal` stops refusing on "depart more than once", or names **≤ 2** accounts
  (re-acquisitions). If it still names more than 2, this diagnosis is wrong, and the dual-fuel hypothesis returns.
- **P4.** No prediction on the value of the 2021 anchor. The fitter may refuse on a different, named ground. That
  refusal gets recorded. It is not worked around.
- **Probe before the re-capture.** Removing every row after the first per (account, date) from r2 gives 246 rows.
  The probe tests P3 on the existing capture. It is not the re-capture, and its anchor is not landed.

## The probe on r2, graded (2026-11-27, after the pre-registration)

I kept the first row per (account, date) and ran `python3 -m tools.fit_year_level_anchor /tmp/seat-dedup-probe.json`
with r2's SVT sibling. Renewal rows went from 282 to 246, departures to 112 + 251.
- **P3 on the probe: HELD.** "Depart more than once" fell from **22** accounts to **1**, `SYN-2016-582`.
- **That 1 is the same class, one step further.** On 2017-12-10 it left at the quoted rate (P(stay) 0.17, roll
  0.3841) and was kept by the offer at £128.96 (P(stay) 0.668). The run's own log prints `p_retain=0.6681` and
  keeps it on supply until it really leaves on 2024-12-08. Keeping the first call is not enough: the quoted-rate
  answer is not what happened. So **the decision row now carries the outcome the run KEPT** (`event_type`,
  joined from `result["customer_events"]` after the run, with the offer, save and debt objection applied). The
  quoted-rate answer stays beside it as `event_type_at_quoted_rate`. Factors and `realized_churn_probability`
  stay the quoted-rate (pre-offer) ones.
- **The probe still emits no anchor, on a different named ground.** `emission_refusal`: the renewal route carries
  only 31% of departures, so the renewal-only table cannot be the world's level. That refusal belongs to the
  renewal-only fallback. The whole-book fit runs only once the account refusal clears, and only the re-capture
  can show that. The probe's per-year diagnostic for 2021 (18 rows, anchor 2.6764) is not the world's level and
  is not landed.
- **A second probe that approximates the kept outcome** (a decision counts as stayed if any re-ask renewed) clears
  `SYN-2016-582`. It is then refused on `SYN-2016-206`, which decides after it departed: it rolled `churned` on
  2018-04-27 (P(stay) 0.341, roll 0.973), but the log has no `[CHURN]` line, both legs `[DECLINED-FIX]` onto the
  default tariff, and it stays on the SVT route. A re-ask cannot produce that. A debt objection can:
  `simulation/debt_objection.apply_objection` turns `churned` into `renewed`, and the kept event lands in
  `customer_events`. So the real join is needed, and the approximation is not enough. This is a third route of
  the same class: the world's answer at the quoted rate is not what the run kept.

## Correction to the 26 Nov page

`SEAT_FINDING_THE_WORLDS_2021_END_OF_FIX_RISE_…_2026-11-26.md` says the 35 pairs are "one dual-fuel home's two
supply legs". **That is wrong**, for the reasons above. The world rolls once per home (`departure_decision_leg`).
No world change is made, and the baseline does not move.

## What is next

The re-capture at the repair, held on its artefact. Then `tools/fit_year_level_anchor` on it, and the 2021 refit
lands with `SE_LANDED_SIGNAL=/var/tmp/se-fix0-anchor-refit-landed.sha`. The rankq re-grade stays held on that file.

## Disposition of the item (re-drawn 2026-11-27, after aa620cb77)

The item `one-home-one-departure-decision-across-two-fuels` was re-drawn asking for a world change keying one
renewal decision per home. **That part is spent:** the world already does it (`departure_decision_leg`,
`simulation/customer_events.py:458`, called at `simulation/run_phase2b.py:3672`), so no world change is made and
the K8 dual-fuel-switching section the draw asked for is not needed to justify a build that will not happen.
The remainder (re-capture, P1-P3 grade, 2021 refit with the signal file) is carried by the successor
`fix0-2021-anchor-refit-on-the-one-decision-capture`. The re-capture `longjob-one-decision-recapture` was
already in flight at re-draw (launched 03:57Z, artefact
`/var/tmp/se-reask-capture/departure_factors_one_decision.json`); it was not launched a second time. The claim is
released.

## The re-capture at aa620cb77, graded (2026-11-27, `departure_factors_one_decision.json`)

- **P1: HELD.** 0 duplicate (customer_id, event_date) pairs in 246 renewal rows.
- **P2: HELD.** 35 rows carry a non-empty `reasked_at`.
- **P3: HELD.** `account_denominator_refusal` returns `None`: no account departs more than once. The
  re-ask diagnosis stands, and the dual-fuel hypothesis stays dead.
- **P4: the fitter refuses, on a new named ground, and no anchor is landed.**
  `YEAR_LEVEL_ANCHOR[2021]` is unchanged, and `/var/tmp/se-fix0-anchor-refit-landed.sha` is not written.
  Clearing the account refusal let the whole-book fit reach `svt_composition_refusal` for the first time
  on this book. It refused: *"112 of 9131 SVT rows are reproduced by NEITHER composition (e.g.
  SYN-2016-266 on 2016-06-08: recorded 0.010783)"*. The renewal-only fallback then refused on its own
  ground, as the probe had: the renewal route carries 30% of departures.

**What the 112 are.** The world is self-consistent. On every row, `realized_churn_probability` equals
`sim_svt_inertia × sim_action_propensity`. It is the fitter's recomputed hazard that differs. All 112 are an
account's **last** SVT segment (112 accounts, 109 stayed and 3 churned). In each, the recorded
`sim_svt_inertia` inverts to the full cap period (92 days in most cases), while `sim_segment_days` records
fewer days. Example: `SYN-2016-422` is billed 2016-10-01→2016-12-11 (71 days, the log's term 1), but its
hazard was rolled over the period to 2017-01-01.

**The cause is a world defect, not a fitter defect.** `run_phase2b` clips `term_end_str` for a move-out, a
riding leg's departure or an erroneous gain returned. It then called `inertia_hazard_for_term(term, …)`,
which read the unclipped `term["term_end"]`. So the world rolled SVT drift over days it no longer supplied
the account. That overstates SVT departures. The overstatement is small, but it falls on exactly the accounts
that were leaving anyway. The fix is decided on fidelity grounds, blind to company results: exposure is days
supplied. `inertia_hazard_for_term` takes `supplied_until`, and the run loop passes `term_end_str`. Test:
`test_a_segment_cut_short_carries_the_hazard_of_the_days_supplied_not_the_cap_period`. I mutated it by
ignoring `supplied_until`, and it fired.

## Pre-registration for the re-capture at the supplied-days fix (written BEFORE it runs)

- **P5.** `svt_composition_refusal` returns `None`: 0 rows are reproduced by neither composition.
- **P6.** SVT-segment departures fall by 0–3 from 251. Only the 3 churned last segments can move, and only
  when their roll exceeds the shorter hazard. A rise would mean the fix touched something other than
  clipped segments.
- **P7.** P1–P3 still hold: 0 duplicates, 25–45 rows re-asked, and no account departing twice.
- **P8.** No prediction on the anchor's value, and no prediction on whether the whole-book fit then emits.
  If it refuses again, that refusal gets recorded. It is not worked around.

The capture worktree `/var/tmp/se-reask-capture-wt` had already been removed when this grade ran: not a worktree and not on disk.

**Disposition, 2026-11-27 08:16 GMT (draw of `fix0-2021-anchor-refit-on-the-one-decision-capture`).** The
supplied-days re-capture is still running and has not written
`/var/tmp/se-supplied-capture/departure_factors_supplied_days.json`. Its log is mid-2019 at about 15.9M
settlement periods. The live process is pid 3329877 under `run.sh` pid 3329847. The pid 2534655 that the
item names is gone, so read pids from `pgrep -af supplied`, not from the item. No grade or refit was run, and
no second capture was started. The successor `fix0-2021-anchor-refit-on-the-supplied-days-capture` is
gated on that artefact and now carries P5–P8, the fitter run and the 2021 refit landing. This item was
released in its favour.

## The re-capture at the supplied-days fix, graded (2026-11-27, `departure_factors_supplied_days.json`)

The capture ran at `a64e05ed3c`, which contains the supplied-days fix, with `YEAR_LEVEL_ANCHOR[2021]` at 7.73378.

- **P5: HELD.** `svt_composition_refusal` returns `None`.
- **P6: HELD.** SVT-segment departures went from 251 to 250. The (customer_id, event_date) keys are identical
  across 9,131 rows. Exactly 112 rows changed their recorded probability, the 112 clipped last segments.
  One changed its fate: `SYN-2016-161` on 2023-04-01, whose probability went from 0.006114 to 0.001820
  against a roll of 0.004114. Nothing outside the clipped segments moved.
- **P7: HELD.** 0 duplicate pairs in 246 renewal rows. 35 rows are re-asked.
  `account_denominator_refusal` returns `None`.
- **P8: the whole-book fit EMITS.** It returns 2017 7.584393, 2018 8.764136, 2019 17.199964,
  2020 18.195573, 2021 **22.102960** and 2024 52.100342. 2016, 2022, 2023 and 2025 are not fitted
  (edge years and years with no renewals). On this capture 2021's SVT floor is 10.02% against a record of
  15.57%, carried by 18 renewal decisions.

**The anchor is NOT landed this turn, and a control is the reason.** With 2021 set to 22.102960,
`test_switching_rate_commons::test_the_capture_the_band_verdict_is_read_from_was_produced_by_the_live_anchor`
reds. The committed capture (`docs/reports/qep_g_second_qep_pass_anchor_departure_factors.json`) ran 2021 at
7.73378. The control's own instruction is to re-capture rather than edit the expectation, so the anchor
lands together with a capture taken under it. That capture is launched as unit `longjob-anchor7-capture`.
It runs in worktree `/var/tmp/se-anchor7-capture-wt`, which is origin/main plus this one-line anchor change,
and writes `/var/tmp/se-anchor7-capture/departure_factors_anchor7.json`.
`/var/tmp/se-fix0-anchor-refit-landed.sha` is still unwritten. `/var/tmp/se-supplied-capture-wt` was
already gone when this grade ran.

**One pass, not a fixed point.** The same fit disagrees with the committed 2017-2020 and 2024 values by up to
2.5x. This pass moves 2021 only, as the item directed. The other years are a separate decision.

## Pre-registration for the capture under 2021 = 22.102960 (written BEFORE it runs)

- **P9.** On the new capture, `fit_whole_book`'s 2021 achieved level at 22.102960 is within **0.3pp** of
  15.57%, the acceptance used by the QEP passes. If it is outside, the anchor does not land on this capture.
  2021 is re-fitted on it and captured once more.
- **P10.** The 2017-2020 whole-book levels move by less than 0.3pp from this capture's. The 2021 anchor acts
  only on 2021 decisions. Book composition changes only from 2022 onward.
- **P11.** P1, P3 and P5 still hold: 0 duplicates, no account departing twice, and no composition refusal.
- **P12.** No prediction on 2022-2025 levels, and no prediction on whether
  `test_the_committed_rung_1_verdict_still_reproduces_and_names_every_year_it_fails` still holds when this
  capture replaces the committed one. If it reds, the record it holds has changed. That gets recorded,
  not edited to fit.

## The capture under 2021 = 22.102960, graded (2026-11-30, `departure_factors_anchor7.json`)

**The capture's base is not the one this page names.** The capture ran at `f23a540ae1`, which is a SALVAGE commit on a fork branch and not on origin. Above this page says `802a18f42e`. `f23a540ae1` is the one-line anchor patch on `802a18f42e`, and that does descend from `311939bb7e`: production went back to **400 supply points** under the director's 20 Oct stop rule. So **two things changed between the supplied-days capture and this one:** the 2021 anchor, and the book. The book is much smaller: 2017 has 266 accounts and 67 renewal decisions here, against 431 and 91 before, and there are 182 renewal rows against 246. Every grade below is read with that confound named. The levels are achieved levels: SVT expected departures plus renewal expected departures at the anchors in force, over accounts on the book. They come from `/var/tmp/se-seat-executor-p9.py`, which calls `fit_year_level_anchor`'s own `_sum_probability` and `union_by_year`.

| year | accounts | renewals | SVT floor % | level % at anchors in force | supplied-days level % | record % |
|---|---|---|---|---|---|---|
| 2017 | 266 | 67 | 8.90 | 17.14 | 16.86 | 18.20 |
| 2018 | 241 | 30 | 11.99 | 15.81 | 16.24 | 19.07 |
| 2019 | 223 | 17 | 13.30 | 16.64 | 18.11 | 20.82 |
| 2020 | 206 | 25 | 11.81 | 16.94 | 16.72 | 20.21 |
| 2021 | 200 | 18 | 9.73 | **17.04** (at 22.102960) | 12.75 (at 7.733780) | 15.57 |
| 2024 | 226 | 12 | 4.97 | 7.67 | 7.27 | 9.03 |

- **P9: MISSED.** The 2021 achieved level at 22.102960 is **17.04%**, which is 1.47pp above 15.57%. The acceptance band is 0.3pp. **The anchor does not land.** `fit_whole_book` re-fits 2021 on this capture at **15.249529**. *Correction to my prediction, stated beside it:* I expected the one-year pass to be close to a fixed point. It overshot. On the smaller book the SVT floor is 9.73% (it was 10.02%), and the 18 renewal decisions carry the residual at a lower anchor.
- **P10: MISSED, and it cannot be attributed.** 2017 moves +0.28pp, 2018 −0.44pp, 2019 **−1.47pp** and 2020 +0.22pp. The prediction assumed the book was unchanged before 2022. It was not, because the 400-supply-point revert reaches back to 2016. I cannot yet say how much of the miss is the anchor; the composition is the more likely carrier. The 2021 anchor acts only on 2021 decisions, and 2016's accounts already differ (80 against 151).
- **P11: HELD.** There are 0 duplicate (customer_id, event_date) pairs in 182 rows, and 43 rows are re-asked. `account_denominator_refusal` returns `None`, and so does `svt_composition_refusal`.
- **P12: not reached.** No landing, so the committed capture was not replaced and the rung-1 verdict test was not run against it.
- **The other years on this book.** A whole-book re-fit gives 2017 7.130322, 2018 9.301793, 2019 **43.308182**, 2020 16.318225, 2021 15.249529 and 2024 **37.953020**. The live values are 6.20 / 4.30 / 8.08 / 8.40 / 7.73 / 20.82. 2019 and 2024 sit on 17 and 12 renewal decisions. An anchor that has to reach 43 to make 17 decisions carry a residual is fitting a sample, not a level. The blocker is that one-year passes on a 400-supply-point book do not converge. That is a sample-size result, and it sits on the same critical path as the director's 29 Nov "find out why we cannot scale" ruling (`memory-roughly-flat-in-book-size`).

**What is queued.** The pre-registration says: if P9 misses, re-fit 2021 on this capture and capture once more. Unit `longjob-anchor8-capture` captures at origin, after this page and the 30 Nov advisor commit land, with 2021 = 15.249529. Its artefact is `/var/tmp/se-anchor8-capture/departure_factors_anchor8.json`. `/var/tmp/se-fix0-anchor-refit-landed.sha` stays unwritten, and the rankq and EP1 A4 re-grades stay held on it.

## Pre-registration for the capture under 2021 = 15.249529 (written BEFORE it runs)

The next capture also carries `dd4b_complaint_share_at_shock` = 0.02 (director, 29 Nov), plus the two first-term quote commits (`637c051d24`, `825c24de74`). Those are three changes beside the anchor, so a level shift before 2021 is **not** attributed to the anchor.

- **P13.** The 2021 achieved level at 15.249529 is within 0.3pp of 15.57%. If it misses by more than 0.3pp, the miss is evidence that the 2021 level on this book is set by sample (18 decisions), not by the anchor. In that case the next step is the book size, not a fourth pass.
- **P14.** The book is the same size as `anchor7` to within 2% of accounts per year. Same production setting, so the 400-supply-point revert is not a second time confounded with the anchor.
- **P15.** P1, P3 and P5 still hold.
- **P16.** No prediction on 2017-2020 or 2024.

*Added 30 Nov, before the capture runs:* the base sha also carries a fourth change beside the anchor. An incoming occupant who leaves on an SVT segment now gets its registration-loss notice. On origin `102d24df5f` it got none (`OCC-537536facbde`, 2017-01-01), which was red on `test_every_departure_reaches_the_company_as_exactly_one_notice_per_supply_point`. The departure itself is unchanged. What changes is that the company now hears of it, and whatever the company does on hearing it. It is named here so that P14 and P15 are not read as the anchor alone.

## The capture under 2021 = 15.249529, graded (2026-11-30, `departure_factors_anchor8.json`)

The capture ran at `c4117de700` (origin) plus the one-line anchor patch. The script is `/var/tmp/se-seat-exec-p13.py`, and it computes the same achieved levels as P9's script. As a cross-check, I also read the level from the world's own recorded `realized_churn_probability`, not recomputed. Both readings agree to 0.001pp.

| year | accounts (anchor8 / anchor7) | renewals | SVT floor % | level % at anchors in force | anchor7 level % | record % |
|---|---|---|---|---|---|---|
| 2017 | 266 / 266 | 67 | 8.90 | 17.14 | 17.14 | 18.20 |
| 2018 | 241 / 241 | 30 | 11.99 | 15.80 | 15.81 | 19.07 |
| 2019 | 223 / 223 | 17 | 13.30 | 16.63 | 16.64 | 20.82 |
| 2020 | 206 / 206 | 25 | 11.81 | 16.94 | 16.94 | 20.22 |
| 2021 | 200 / 200 | 18 | 9.73 | **15.573** (at 15.249529) | 17.04 (at 22.102960) | 15.571 |
| 2022 | 200 / 195 | 0 | 2.12 | — | — | 3.06 |
| 2023 | 215 / 209 | 0 | 4.38 | 4.38 | 4.41 | 6.33 |
| 2024 | 229 / 226 | 12 | 4.99 | 7.66 | 7.67 | 9.03 |
| 2025 | 198 / 196 | 10 | 2.92 | — | — | 10.40 |

- **P13: HELD.** The 2021 achieved level is **15.573%**, against 15.571%, a miss of 0.002pp. The band was 0.3pp. `fit_whole_book` re-fits 2021 on this capture at **15.240426**, which is 0.06% from the anchor in force. This is the fixed point, so no further pass is needed. *Correction beside P9's reading:* on anchor7 I wrote that the 2021 level on this book might be "set by sample". It is not, at least for 2021. The book through 2021 is identical between the two captures, so the anchor alone moved the level, and it landed where the fit said it would.
- **P14: MISSED as written, and the purpose it guarded holds.** 2016-2021 are identical, at 0.000% in every year. 2022 is **+2.56%** (200 against 195) and 2023 is **+2.87%**. Both are over the 2% band. 2024 is +1.33% and 2025 is +1.02%. P14 existed to rule out a second change to production settings, and identical books up to the anchor year rule that out. The post-2021 growth is what a lower 2021 anchor should do: about 2.9 fewer expected 2021 departures carry accounts into 2022. The fourth change named above (the incoming occupant's registration-loss notice) is also on this base. **I cannot attribute the +5 between those two causes.** The prediction should have been written for 2016-2021 only, and it was not.
- **P15: HELD.** There are 0 duplicate (customer_id, event_date) pairs in 182 rows, and 43 rows are re-asked, the same as anchor7. `account_denominator_refusal` returns `None`, and so does `svt_composition_refusal`.
- **P16: no prediction made.** For the record, 2017-2020 and 2024 sit within 0.01pp of anchor7. That is expected, because their books are identical and their anchors are unchanged.

**What follows.** 2021 = 15.249529 is cleared to land, with this capture replacing `docs/reports/qep_g_second_qep_pass_anchor_departure_factors{,_svt_segment_decisions}.json`. The anchor moves `world_level_identity`, so the value-arms controls need arms re-taken in this world (as at `b9ede156f1`). That re-take is a long job, and the anchor lands with it, not before it. `/var/tmp/se-fix0-anchor-refit-landed.sha` is written by that landing, and the rankq and EP1 A4 re-grades stay held on it until then.

## The landing, 2026-12-01: the world moved under both runs (pre-registration written BEFORE the re-score)

The arms job finished (`value_cycle_ab_s1_{three_arm,noise_floor}_20261130a.json`, both rc=0, world digest `9212f50d38a106b0`, which equals origin+anchor's live digest). But five world commits landed on origin **after** both the anchor8 capture (`c4117de700`) and the arms base (`566af83888`): W-A `a30305710b` (the SVT drift carries the payment-channel factor), `d04d7b2949` (moderate income stress ends on a date), `89b48166d1`, `bab2a1e6f3` and `16a17bbf3e`. The digest is blind to all of them. P12, run on the copied anchor8 capture at origin: the rung-1 test reds (every year still LOW, each by a different margin). `fit_year_level_anchor --emergent-verdict` **refuses** the capture: "5 of 6395 SVT rows reproduce under a MARKET-BLIND hazard ... stale". The capture predates W-A.

- **P17 (before it runs).** Re-scoring the anchor8 capture's SVT rows with origin's hazard (W-A's channel factor in, everything else as recorded) moves 2021's achieved level by **less than 0.3pp**. If it holds, the anchor is still inside its acceptance band on the current SVT mechanism, though the knock-on through book composition and through `d04d7b2949` is not measured. If it misses, 15.249529 is not a fixed point on origin, and the anchor does not land until a capture at origin re-fits it.

**P17: HELD.** Script `/var/tmp/se-seat-exec-p17.py` takes each anchor8 SVT row's recorded probability, multiplies it by origin's payment-channel factor and caps it. 2021's achieved level goes from 15.573% to **15.580%** (+0.007pp, inside the 0.3pp band). The 2017-2024 floors move by at most 0.075pp. On the SVT mechanism W-A changed, 15.249529 is still the fixed point. Not measured here: the knock-on through book composition, and `d04d7b2949` (income stress acts on propensity, not on the hazard). Those wait for a capture at origin.

**P12, recorded.** On the anchor8 capture, the rung-1 test reds. Every year is still LOW, by these margins: 2017 −7.82pp (was −8.50), 2018 −6.11 (−4.89), 2019 −7.04 (−6.08), 2020 −7.69 (−8.16), 2021 −5.33 (−6.90), 2024 −3.88 (−4.63). The verdict cannot be regenerated: `--emergent-verdict` refuses the capture as stale. **Origin's own committed capture is refused the same way** (30 of 1628 SVT rows), so this did not start with this landing. W-A made every committed capture stale at 06:39Z. The refusal says MARKET-BLIND, and I first wrote that this was the elif order catching channel-blind rows. *That was wrong, and checking it refuted it* (`/tmp/se-p17-five.py`). All five rows are 2017 rows with the market multiplier at 2.0149, not the base 2.2721, and an engagement factor of 1.153, not 1. Their recorded probabilities are 0.0005-0.0015, and the absolute `_COMPOSITION_TOLERANCE` matches the market-blind composition by coincidence at that size. For example, SYN-2016-004 records 0.001033 against a market-blind 0.001026 and a live 0.001108. The capture IS stale against W-A, though: **1,420 of 6,395 SVT rows reproduce only with the channel factor divided out** (`/tmp/se-p17-cats.py`), and origin's committed capture has the same shape. The detector returns its market-blind message before its channel-blind one, so five coincidences decide which cause the reader is told. The verdict is right and the cause it names is wrong.

**What this means for the landing.** (b) cannot land honestly. A committed capture that the regenerator refuses leaves the rung-1 record impossible to regenerate, and editing the verdict by hand around the refusal is not allowed. A capture at origin, which carries W-A, is the precondition. It also re-tests P17 with book composition included, and `d04d7b2949` with it.

## Pre-registration for the capture at origin `950ba8dbd3` + 2021 = 15.249529 (`anchor9`, written BEFORE it runs)

Beside the anchor, this base carries W-A, `d04d7b2949`, `89b48166d1`, `bab2a1e6f3` and `16a17bbf3e` (off by default). A move in 2016-2020 is therefore NOT attributed to the anchor.

- **P18.** The 2021 achieved level at 15.249529 is within 0.3pp of 15.57%. P17 put W-A's direct effect at +0.007pp. The unknown is `d04d7b2949`: income stress ends on a date, so fewer households carry the stressed propensity, which moves both the propensity and the book. If P18 misses, the anchor is re-fitted on anchor9 and does not land at 15.249529.
- **P19.** `svt_composition_refusal` returns `None` on anchor9, so `--emergent-verdict` regenerates the rung-1 record. If it refuses, the refusal names a composition the detector does not know, and that is the next item, not the anchor.
- No prediction on the 2016-2020 levels, on the book size, or on the rung-1 margins.

**What lands when anchor9 holds.** The anchor, anchor9 as the committed capture, the rung-1 verdict regenerated, and the `20261130a` arms with their path move. The arms were taken at `566af83888` + anchor, in world digest `9212f50d38a106b0`, which equals origin+anchor's live digest. The five later world commits are named on the page in `CURRENT_WORLD_CHANGED_SINCE_THE_LAST_READING`, and are not re-taken. A 16-hour re-take on every world commit would never land. The reading is published with its base named.

## The thesis read on the `20261130a` arms (e), 2026-12-01

The three-arm's level arm is the flat twin: one flat margin at the value arm's own realised median, £46.0/MWh. Per household-year, from the regenerated feed's `current_world.per_household_year` (602 households, 4,093 household-years):

- **Per-customer arm over the flat twin ("choosing"): +£4.86 per household-year** (£19,877.82). Household-clustered SE £2.55 (1.9 SE from zero), approximate 95% interval **−£0.14 to +£9.86**.
- **Noise floor** (3-seed redraw-all, the same quantity re-drawn): £2.90 / £3.70 / £4.30 per household-year (£11,877.90 / £15,152.07 mean / £17,580.37). All three are positive, 8.9 SEMs from zero against 4.3 needed.
- **Verdict: ABOVE the noise floor.** The seed redraws do not cross zero, and the point sits above all three. **The household interval STRADDLES zero.** The redraw floor holds the book fixed and moves only the price-sensitivity draw. It bounds the instrument, not which households happen to be in the sample. The whole advantage over the flat book is +£6.50 per household-year (redraws £5.78-£7.64, 2.37 SE). The previous reading (`20261008r`, 272 accounts) had selection at £11,344.76. Book, level and seven weeks of code all moved since then, so the change is not attributed.
- This is not the s.12g/rankq instrument. 78962a574 and 5cf54da43 graded the cut against a flat-rules twin out of sample with `grade_new_book`. This is the three-arm's in-sample level-matched twin. They DO disagree in sign: s.12g read STRADDLE and rankq read BELOW, where this reads ABOVE the floor and STRADDLE by households. They answer different questions, in-sample selection against a level-matched twin versus an out-of-sample retention cut, so this reading does not overturn rankq. Which instrument the thesis stands on is a question for the director, not something this landing decides.

## P18 and P19 graded on `anchor9`, 2026-12-01

Capture: `/var/tmp/se-anchor9-capture/departure_factors_anchor9.json` (origin `950ba8dbd3` + 2021 = 15.249529; 184 renewal rows, 6,314 SVT decisions, 163 departed). Script `/var/tmp/se-seat-exec-p18.py` (P13's script pointed at anchor9, with anchor8 as the comparison).

- **P18: MISSED.** 2021's achieved level is **16.389%** against 15.571%. That is +0.818pp, and the band was 0.3pp. The 2021 SVT floor is 10.03% of 199 accounts, from 19 renewal decisions. P17 put W-A's direct effect at +0.007pp, so almost all of the +0.82pp comes from something else on this base. The candidates are `d04d7b2949`, the composition knock-on of W-A, and `89b48166d1`/`bab2a1e6f3`. **I cannot attribute it between them**, because this is one capture with five world changes beside the anchor. `fit_whole_book` re-fits 2021 on anchor9 at **12.570731**. **Nothing lands at 15.249529**, as P18 said.
- **P19: HELD.** `svt_composition_refusal` returns `None`, and so does `account_denominator_refusal`. There are 0 duplicate (customer_id, event_date) pairs in 184 rows, and 25 rows are re-asked (anchor8 had 43). The anchor8 capture is now refused as market-blind by origin's detector, which is the staleness already recorded under P12.
- **Not predicted, recorded.** 2017-2020 all sit 0.8-3.6pp under target on anchor9 (17.39/18.20, 16.12/19.07, 17.27/20.82, 17.55/20.22). They sat at similar margins on anchor8. Their own re-fits on anchor9 are far from the anchors in force (2019: 22.88 against 8.08). Fix-0 is the 2021 anchor alone, so this is left as it stands. It belongs to the rung-1 verdict, which is LOW in every year.
- **The `20261130a` arms do not land either.** They were taken in a world carrying 2021 = 15.249529. That anchor is not the one that will land, so their digest cannot equal origin + anchor.

## Pre-registration for the capture at origin `ccbf092701` + 2021 = 12.570731 (`anchor10`, written BEFORE it runs)

Beside the anchor, this base also carries `115e591a59`, which draws the cohort's four Census traits from the observed Census 2021 conditionals. That commit changes who is in the book. It landed after anchor9's base.

- **P20.** The 2021 achieved level at 12.570731 is within 0.3pp of 15.57%. The re-fit is the fixed point on anchor9's book. `115e591a59` is the one new thing, and it moves the book's composition. If P20 misses, re-fit on anchor10. If two consecutive passes each miss by more than 0.3pp because the world moved under them, the 2021 anchor cannot reach a fixed point while world commits land faster than a capture runs (about 70 minutes). In that case the next item is pinning the anchor against a named world digest, not a fifth pass.
- **P21.** `svt_composition_refusal` returns `None` on anchor10.
- No prediction on 2016-2020, on the book size, or on the rung-1 margins.

**What lands when anchor10 holds.** The anchor at 12.570731, anchor10 as the committed capture, and the rung-1 verdict regenerated. The `CURRENT_WORLD_*` arms pointer stays on what origin has until arms are taken at the landed anchor.

## P20 and P21 graded on `anchor10`, 2026-12-01

Capture: `/var/tmp/se-anchor10-capture/departure_factors_anchor10.json` (origin `ccbf092701` + 2021 = 12.570731; 184 renewal rows, 6,321 SVT decisions, 164 departed). The script is `/var/tmp/se-seat-exec-p20.py`: P18's script with B pointed at anchor10 under 12.570731 and A at anchor9 under 15.249529.

- **P20: HELD.** 2021's achieved level is **15.571%** against 15.571%, a miss of 0.000pp inside a 0.3pp band. `fit_whole_book` on anchor10 returns 12.570731 for 2021, so it is a fixed point. The 2016-2021 account counts are identical to anchor9's (2021: 199 accounts, 19 renewal decisions, floor 10.03%). The one world commit after the base, `a98c92b46f`, is supplier-side logging that moves no settled figure.
- **P21: HELD.** `svt_composition_refusal` and `account_denominator_refusal` both return `None`. There are 0 duplicate pairs, and 25 rows are re-asked.
- **Not predicted, recorded.** 2017-2020 and 2024 are unchanged from anchor9, at 0.8 to 3.6pp under target. 2022 and 2023 each gain one account. The rung-1 verdict is regenerated: LOW in 6 of 6 years, with the worst gap -7.67pp (was -8.50pp).
- **Not landed yet, and the pre-registration above was wrong about why it could.** It said the `CURRENT_WORLD_*` arms pointer could stay on origin's `20261008r` while the anchor landed. It cannot. The anchor moves `world_level_digest` from `cdba75ebb9197b33` to `3f5d1f61f355e9a3`. Five controls in `tests/tools/test_generate_value_arms_data.py` require a current-world block, and they are green on origin but red with the anchor alone. `20261008r` ran in `cdba75…`, and `20261130a` was taken at 15.249529, so neither block fits the new digest. The anchor, capture and arms land together, as P13 first planned.
  - The anchor, the anchor10 capture and its six regenerated readings are held as one patch, `/var/tmp/se-fix0-anchor10-land/anchor_capture_and_readings.patch`. The readings are `--emergent-verdict`, `--route-attribution`, `--svt-shortfall`, `--composition`, `--internal-return` and `published_route_split --write`.
  - The arms are queued as `longjob-anchor10-arms` (`/var/tmp/se-anchor10-arms/run.sh`). It is origin `38a06c0efd` + 12.570731, with the same two legs as `20261130a` (about 18h). It writes `value_cycle_ab_s1_{three_arm,noise_floor}_20261201a.json`.
  - **2026-12-02: leg 2 was OOM-killed, and the kill was the box's, not the leg's.** Leg 1 finished at 19:32Z (`value_cycle_ab_s1_three_arm_20261201a.json`, kept in `/var/tmp/se-anchor10-arms/`). Leg 2 finished seed 11111 (3h56m) and was killed at 02:06Z, inside seed 22222. The kernel record reads `constraint=CONSTRAINT_NONE ... global_oom`. At the kill the leg's process held 6.3 GB anon RSS (`anon-rss:6601952kB`) plus about 1.6 GB of swap. Six other forked `python3` processes held about 6.8 GB RSS each. The unit's 16.7 GB `MemoryPeak` covers its whole life, leg 1 and page cache included, so it is not seed 2's size. I first misread the OOM dump's `total_vm` column as RSS; corrected here.
  - **Where the leg's memory goes.** `noise_floor` runs the seeds one after another in one process (`for seed in seeds: result = run()`). It keeps only a summary row and the book identity per seed. The previous seed's `result` is still referenced while the next seed runs, so the process holds at most one seed's working set plus one finished result. It never holds three at once. The last completed floor leg (two seeds, `runB`, 2026-09-29) peaked at about 11 GB in its cgroup.
  - **Can the seeds run one per invocation and be merged? No, not without a code change.** `noise_floor` refuses fewer than two seeds, and `--fold` refuses fewer than two members. Folding two overlapping pairs would work (11111,22222 then 22222,33333, and the shared seed is the reproduction check). It costs a fourth seed (about 4h) and still holds two seeds per process, so it buys nothing against a kill caused by contention. `run.sh` keeps three seeds in one process.
  - **The memory plan: run the leg alone.** The worktree `/var/tmp/se-anchor10-arms-wt` was reaped after the kill. `run.sh` now restores leg 1's artefact from `/var/tmp/se-anchor10-arms/` into the fresh worktree, which is at the same base with the same anchor patch, so only leg 2 re-runs. The old copy is `run.sh.20261201`, and the killed run's log is `run.log.20261201-oomkilled`. The relaunch is queued through `background.launch_long_job` under the same job name, `anchor10-arms`, so the continuation keeps its `waits_for`. It waits on the gaslevel-book-pair wrapper (pid 221039). The declared peak is 16,700 MB, the unit's measured cgroup peak, so the launcher refuses to start the leg beside anything it cannot fit. At queue time it also named `head-green-census` (12 GB) as resident. ep1-r1-six-books had already finished at 03:35Z. The queue unit is `longjob-anchor10-arms-queued` (log `/var/tmp/longjob-anchor10-arms-queued.log`). Expected run time is about 13h after start (3 x 3h56m plus setup).
  - **Prediction, filed before it runs:** run alone, leg 2 completes. If it is killed again with `CONSTRAINT_NONE`, the queue's fit check failed to keep the box clear. If it is killed with a memcg constraint, or its own RSS passes 16.7 GB, the in-process growth across seeds is real, and the next move is a per-seed subprocess (the `--book-seeds` shape), not a bigger box.
  - When both exist, one landing carries: the patch; the two arms files; and the pointer move plus the `CURRENT_WORLD_CHANGED_SINCE_THE_LAST_READING` sentence in `tools/generate_value_arms_data.py`. Reuse the sentence shape in `/var/tmp/se-fix0-land/anchor_and_arms_pointer.patch`, but not its words.
  - Re-check the patch against origin before applying it. A capture newer than this one supersedes it.
  - `test_this_world_has_filed_evidence_and_it_is_the_entry_measured_in_it` is red on origin `38a06c0efd` already, because the homes digest moved with `115e591a59`. It is not this landing's.

## The anchor10 arms finished, and the landing, 2026-12-02

- **The memory prediction HELD.** Run alone, leg 2 completed: `leg2 rc=0` at 20:13:27Z, after three seeds in one process (11111, 22222, 33333; seed 3 took 13,741 s, and the leg took 40,933 s in total). No second kill, so no per-seed subprocess is needed. Selection is GBP 18,754 mean over 3 seeds (sd 3,031, range 16,374 to 22,166), and the floor reads it as distinguishable from zero. Both files carry world digest `3f5d1f61f355e9a3`, the anchor's level digest.
- **The first landing failed on the network, not on its content.** A turn at 20:28Z detached it as `longjob-land-se-seat-executor-1796243320`. At 21:05Z the site lane refused it: 1,910 passed, and the 2 errors were `site/test_the_published_bound_reaches_the_live_reader.py` failing on `Temporary failure in name resolution` for poesys.net. At 21:07Z the name resolved again. Those tests fail closed on an unreachable host, by design (R15), so a DNS blip inside a commit's gate window refuses an unrelated landing. Nothing kept the gated tree, and the executor reset the worktree before the next turn. That turn rebuilt the landing at `749c76d497` from the held patch (it applied cleanly), the two arms files from `/var/tmp/se-anchor10-arms/`, and the pointer move.
- **What lands:** the 2021 anchor at 12.570731, the anchor10 capture over the `qep_g` files, the six regenerated readings, the `20261201a` pair, and `CURRENT_WORLD_*` moved onto it. The changed-since sentence names the world commits after the arms base `38a06c0efd` that the digest cannot see: `c68e5d6f01`, `ebaa42529a`, `41edb5fcd5`, `c99ccf8927` and `9a2df00f95`. `20261130a` is not carried.

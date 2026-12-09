**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# The renewal belief measures a fix against the cap, and applies B8's centred slope through zero: three builds, each with its prediction already filed

*Delivery seat, 6 Dec 2026. The successor of seat continuation `b8-belief-level-k8-page`, which landed
its K8 page as 251095cd7 and was released. The design, its evidence and its GAPs are in
`docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md`.
This file is the build that page licenses (K8: the page first, then the build).*

## What is wrong

- From 2019, `churn_model.estimate_churn_probability` measures the offer against the cap. The cheapest
  fix sat 17–33% below the cap, so the belief is 0 for every offer more than about 12% below the
  default, and it has no gradient across the competitive range (page §2, table).
- `enriched_churn_estimate` applies B8's centred slope as `result += delta * move`, through zero. That
  shifts the level by `delta × x̄`, which is the cause record's C1 gap of +0.07 to +0.35 (page §3).
- `competitive_pressure`'s observed-over-expected level pools every closed year, so the 2019 regime opens
  on a multiplier learned from 2016–18 (page §3b).

## The builds, in order, one probe each, each behind a default-off switch

1. The reference becomes `default × (1 − published_best_deal_gap_share)`. Graded against **P1**.
2. The slope is applied centred at its window's mean exposure. Graded against **P2**.
3. The level window restarts at the published regime breaks. Graded against **P3**.

The predictions and the R13 direction are in the page's §4. They were filed before any build. Grade each
one beside its prediction, and keep any refutation.

## The end-to-end check

- *Is the world wrong?* Possibly, and the design does not depend on it. Its level is not calibrated to
  the world (page §1, F11).
- *Is it not that simple?* A two-stage belief, P(look) × P(leave | look), would follow the record more
  closely, but it waits on a GAP (page §5).

## P1: built (7 Dec 2026, delivery seat, claim `renewal-belief-p1-cheapest-fix-reference`)

**The switch.** `DecisionPolicy.renewal_belief_against_cheapest_fix`, default False and on no named
policy. The rate chain resolves it beside the arm and hands `save_offer.published_best_deal_gap_share`
(term start's quarter, domestic electricity and gas only) through `renewal_margin_uplift` →
`decide_margin` → `enriched_churn_estimate` → `estimate_churn_probability(best_deal_gap_share=)`, which
scales the reference to `default × (1 − gap)`. B8's exposure still reads the default, so P1 changes the
rate term's reference and nothing else. The churn desk's own belief is not switched: P1 is graded on the
belief the arms price on.

**Printed at real inputs before the tests** (one-year tenure, size 1, P(leave) cap-ref / cheapest-ref;
offers at the cheapest fix, +5%, default − 10%, the default): 2019-Q2 0.00/0.09, 0.00/0.13, 0.01/0.32,
0.09/0.43; 2020-Q2 0.00/0.09, 0.00/0.13, 0.01/0.36, 0.09/0.48; 2022-Q2 identical in every cell (gap 0);
2025-Q2 0.00/0.09, 0.01/0.13, 0.01/0.13, 0.09/0.22. The page's table, quarterly rather than year-mean.

**Controls.** `tests/company/crm/test_the_renewal_belief_reads_a_fix_against_the_cheapest_fix_behind_p1s_switch.py`
asserts a non-zero gradient between the cheapest fix and +5% in every cap-era quarter with a gap over
5%. Mutated to the cap reference it goes red naming 13 quarters (2019-Q1 to 2021-Q3, 2025-Q2, 2025-Q4);
restored, green. `test_policy_field_consumption.py` witnesses the switch end to end through the rate
chain on a domestic 2021 renewal: believed P(stay) at the arm's own offer moves (and red under the same
mutation). Printed beside it, value arm off/on, domestic struck 140: 2020 0.578 at 192.50 / 0.267 at
160.75; 2021 0.538 / 0.407; **2022 0.749 / 0.749 at the same offer**; 2024 0.820 / 0.715.

## P1: the probe pair, protocol (written before either run)

`python3 -m tools.decision_probe --out /var/tmp/p1probe/probe_{off,on}.json`, the `on` run adding
`--renewal-belief-against-cheapest-fix` and nothing else; default world, book and roll seed, pounds keying,
both from the landed sha. The flag sets the field on every probed arm and not on the reference run, so
the book, the path and every flat offer must be identical across the pair; that is checked first, and
if they differ the pair is void.

Read, from the page's s.4 in its own words: (i) the 2019-20 fix-end renewals' believed P(leave) at the
value arm's offers (`1 − believed_p_retain`, electricity, non-riding rows), off against on, with n
(**P1: rises from 0.08–0.11 to 0.15–0.30; wrong if it stays below 0.12**); (ii) the belief's derivative
over the competitive range per year, from `believed_at_level` across the level grid between the
cheapest fix and the default (**non-zero in every year with a gap reading**); (iii) the 2022 shift in
believed P(leave), mean |on − off| (**wrong if more than 0.02**). The R13 note stands: the headline
advantage in 2019–21 should fall, not rise. No book run is launched.

## P1: graded (7 Dec 2026, delivery seat, claim `renewal-belief-p1-probe-pair-grade`)

The pair is from 53e8811dbc, wall 1:56 each, no failures. Grading script: `/var/tmp/p1grade/grade.py`.

**Void check: passed.** Both runs have the same 238 rows (63 riding) and the same keys, book seed and
pounds keying. Flat offers, flat world P(stay), flat stayer's bill, level-grid offers and level-grid world P
are identical on every row. Only the five value-family arms' offers moved (value 72 rows, learned 17).
None moved in 2016–18, where there is no cap and no gap reading.

**(i) Predicted: from 0.08–0.11 to 0.15–0.30; wrong if it stays below 0.12.** Read on 2019–20 electricity
non-riding rows, n = 38 (15 + 23), each run at its own value offer. Off: mean **0.359**, median 0.355.
On: mean **0.605**, median 0.577, range 0.48–0.85. 2019: 0.368 → 0.638. 2020: 0.354 → 0.583.
*Graded: not refuted under its stated condition. Its numbers missed at both ends.* The page's
0.08–0.11 is the bare reference term at one-year tenure, but the arm prices on the enriched belief, and
that was already 0.36. The +0.25 rise lands above the page's own band. The band was set on the wrong
quantity. The correction sits beside it in the page's §4.

**(ii) Predicted: the derivative is non-zero in every year with a gap reading.** Over the level grid
between `default × (1 − gap)` and the default (ex VAT), the mean dP(leave)/d(£/MWh) and the rows with
non-zero slope were:

| Year | Off | On |
|---|---|---|
| 2019 | 0.00001 (2/18) | 0.0256 (18/18) |
| 2020 | 0.0003 (8/29) | 0.0177 (29/29) |
| 2021 | 0.0005 (3/9) | 0.0086 (9/9) |
| 2024 | 0.0003 (1/6) | 0.0066 (6/6) |
| 2025 | 0.0003 (3/9) | 0.0046 (8/9) |

*Graded: confirmed* in every year with a gap reading. One 2025 row is still flat. The off column is the
defect as the page described it.

**(iii) Predicted: the 2022 shift is at most 0.02.** *Graded: cannot tell from this pair.* The probe has
no renewal starting in 2022 or 2023. The 2022 equality rests on the unit witness alone (0.749 / 0.749 at
the same offer, above). As a placebo, all 136 rows from 2016–18 shift by exactly 0.0000, both at the
value offer and across the grid.

**R13 tripped: the headline rose, which the page did not predict. Not a win.** Value against flat,
margin only, went from £2,080.78 (snr 2.73) to £2,531.64 (snr 3.32), and value against level from
−£3,665 to −£2,843. The page says to treat that as a defect in the build or in the grade.

The evidence points at the grade's premise. In 2019–20, with the switch off, the arm believed 0.36
while the world left at **0.78–0.84** at the arm's own offer. With the switch on, the belief sits
within −0.05 to +0.10 of the world (2019: 0.638 against 0.585; 2020: 0.583 against 0.684). The value
margin fell from £76.8 to £47.0 per MWh in 2019 and from £96.2 to £62.8 in 2020, so the arm kept more
households. R13 assumed caution costs margin, and that only holds for a belief at or above the world.

The build is not exonerated by argument. It is constrained by the void check: flat, grid and world P
are untouched, and pre-cap rows are bit-identical. Nothing is credited and no level moves.
`capped_vs_value` fell from £1,403 to £674, and `learned_vs_value` from −£378 to −£954.

**What P1 does not reach.** In 2024–25 the arm still believes 0.33 and 0.37 where the world leaves at
0.93 and 0.92, because the gap there is only 9–14%. That under-belief has some other cause. P2 and P3
stay as filed.

## P2: built (7 Dec 2026, delivery seat, claim `renewal-belief-p2-centred-slope-build`)

**The switch.** `DecisionPolicy.renewal_belief_slope_centred`, default False and on no named policy.
`discovered_price_sensitivity.applied_correction` is now the one definition of what the learned slope
adds: `delta × x` off, `delta × (x − x̄)` on, with x̄ the window's own mean exposure (`SlopeReading.
mean_exposure`, `sx / n` of the same closed sums, so in the same pounds keying). The pricing belief
(`enriched_churn_estimate`) adds it and the churn desk subtracts the same call before booking, so the
learner still trains on the uncorrected belief under either arm. It moves nothing unless
`learn_price_response` is on, so only the learned and capped-learned arms can move.

**Printed at inputs before the tests** (window of 20, x̄ = 0.15, delta 1.67, default 260, 2,700 kWh):
offers 200 / 234 / 260 / 300 / 330 read P(leave) 0 / 0 / 0.150 / 0.675 / 1.0 through zero and
0 / 0 / 0 / 0.425 / 0.788 centred, a shift of −delta × x̄ = −0.25 wherever neither bound binds.

**Controls.** `tests/company/crm/test_the_learned_slope_is_applied_about_its_window_mean_behind_p2s_switch.py`
asserts the centred correction is 0 at x̄ and that the two applications differ by exactly delta × x̄
at every x; the churn desk's booked belief is identical under either arm. Mutated to through zero,
it goes red, and so does `test_policy_field_consumption.py[renewal_belief_slope_centred]`; restored, green.

## P2: the probe pair, pre-registered (written before either run)

**Protocol.** `python3 -m tools.decision_probe --out /var/tmp/p2probe/probe_{off,on}.json`, the `on`
run adding `--renewal-belief-slope-centred` and nothing else. P1's switch is **off in both halves**:
P1 is not credited (R13 trip), so P2 is graded against the landed default, one variable at a time.
Default world, book and roll seed, pounds keying, both from the landed sha. One seed only: each run
is about two hours at 5.6 GB, so a pair is what the machine holds. "Band-seeds" below is therefore
bands at one seed, and it is said so in the grade.

**Void check first.** Flat, value, value-blind and capped offers, every level-grid offer, world P(stay)
and the book's keys must be identical across the pair: P2 moves only arms that apply a learned slope.
If anything else differs, the pair is void. Rows with no learned slope (2016–17, `learned_delta` 0)
must be bit-identical in every arm.

**Baseline, already measured** (P1's `off` run, 53e8811dbc, electricity non-riding rows; residual =
world P(leave) − believed, learned arm minus value arm): low n=37 **+0.064**, medium n=64 **+0.084**,
high n=53 **+0.168**, above-cap n=12 +0.330 (under n=30, not graded).

**(i) P2, unchanged from the page.** In each band with n ≥ 30, the learned − value residual gap falls
to within ±0.05. *Wrong if* it stays above 0.05 in a majority of those bands (2 of 3).

**(ii) The mechanism's sign, stated so it can fail.** The page's mechanism needs x̄ > 0 where delta < 0,
so that centring *raises* the learned arm's believed leaving (on − off = −delta × x̄ > 0). Read per row
from `learned_mean_exposure` and `learned_delta`. *Wrong if* the mean of −delta × x̄ over rows with a
learned slope is ≤ 0: then the through-zero shift was not the C1 gap's cause, whatever (i) shows.

**(iii) R13, re-stated after P1's trip.** P1 showed caution costs margin only where the belief is at or
above the world. Here the learned arm under-believes in every band (residual +0.07 to +0.27), so P2
should make it **more cautious and score better**: `learned_vs_value` rises from −£378 (towards or
past 0), and value vs flat is unchanged to the penny (it does not apply the slope). *A defect, not a
win,* if `learned_vs_value` rises while the learned arm's residual turns negative by more than 0.05
in a band with n ≥ 30 (it would then be winning by over-believing leaving), or if value vs flat moves.

**Re-draw, 7 Dec 2026 (delivery seat, claim `renewal-belief-p2-centred-slope-build`).** This item came back
after its own work had landed. The build is 4572416a1c on origin, the pre-registration with R13 re-stated is
above, and the probe pair is running as `longjob-renewal-belief-p2-probe-pair` from that sha. The grade is
carried by continuation `renewal-belief-p2-probe-pair-grade`, held until `/var/tmp/p2probe/pair_done.txt`
exists. Nothing was rebuilt and no second probe was launched. The claim is released.

## P2: graded (7 Dec 2026, delivery seat, claim `re-hand-the-two-grades-the-outage-expired`)

*The pair ran from `768aad9728` (`/var/tmp/p2probe/pair_done.txt`) at one seed, so "band" below means a band at
that one seed. It finished at 12:43Z. Its grade continuation expired during the guest outage (13:31–21:56Z) and was
re-handed by direction. Grader: `/var/tmp/p2grade/grade.py`, unchanged. Graded as registered, not re-fitted.*

**Void check: the pair is not void, but the grader's last leg fired, and the probe is why.** Rows, keys, offers in
every non-learned arm, the level grid, world P(stay) and stayer's bills are identical across the pair. All 96
rows from 2016–17 are identical. The leg "a row with no learned slope is identical in every arm" flagged 8
rows. All 8 are riding gas legs from 2018–25 with `learned_delta` 0.0, and in each of them only
`believed_p_retain_learned` and `…_capped_learned` moved. That is the learned arms only, which is what the
pre-registration says P2 moves. The cause is in the probe, not the build. The pricing belief is channel-blind
(`value_based_renewal.py:991`, `channel_blind=True` → `EVERY_CHANNEL`), so it applies the slope pooled over
channels. The probe's `learned_delta` / `learned_mean_exposure` columns read the household's own
`payment_method` (`decision_probe.py:200-204`), and those 8 households pay by a channel with no gas slope of
its own. **So the probe's slope columns do not show the slope the arm applied.** That also qualifies (ii) below.

**(i) The band gap. Not refuted.** Learned − value residual gap, on (off):

| Band | n | off | on | within ±0.05? |
|---|---|---|---|---|
| low | 37 | +0.064 | **+0.015** | yes |
| medium | 64 | +0.084 | **+0.035** | yes |
| high | 53 | +0.168 | **+0.120** | **no** |
| above cap | 12 | +0.330 | +0.312 | ungraded (n < 30) |

The off column reproduces the filed baseline exactly. The gap stays above 0.05 in 1 of 3 graded bands, and
"wrong if" needed 2 of 3. The page's P2 line said every band would fall to within ±0.05. That is not what
happened: the high band closes by 0.048 and stays at +0.120. Centring removes about 0.05 in every band
(0.049 / 0.049 / 0.048), which is a level shift, not a fix in proportion to each band's gap. The high band's
remaining +0.12 has a cause that P2 does not reach.

**(ii) The mechanism's sign holds, read on the probe's columns.** The mean of −delta × x̄ is **+0.0731** over
133 rows with a slope. It is positive in every year: delta −0.28 to −0.53 and x̄ +0.06 to +0.34 in each of
2018–21 and 2024–25. The caveat from the void check applies. The columns are the household's own channel,
while the arm applied the pooled one. The arms agree on direction: the learned belief of staying fell in 126 of the 132 rows where it moved
and rose in 6 (3 riding gas legs and 3 electricity rows, which is what a centred slope does to a renewal whose
own move sits below the window mean). But the size here (+0.073) is not the shift the arm actually applied.

**(iii) R13 does not fire.** `learned_vs_value` goes from −£377.94 to **−£355.45**, +£22.49 against a bootstrap SD
of £393 (SNR 0.90). That is a move in the predicted direction and well inside noise. **No money is credited.**
Value vs flat is identical to the penny in all three bases (£2,080.78 / £2,098.91 / £2,026.19). In the on run,
no band with n ≥ 30 has a learned residual below −0.05: low +0.221, medium +0.105, high +0.114. The learned arm
still under-believes leaving everywhere, so whatever it gains is not won by over-believing.

**What this decides.** P2 is graded **not refuted on (i), with (ii)'s sign holding**. The centred slope is the
right base for P3, and P3 is built on it. It is **not** a flip on its own evidence. Centring closes the gap in
low and medium, but not in high, and it buys no measurable money. The high band's +0.12 and the whole-book
under-belief (learned residual +0.11 to +0.22) are the next question. **Correction to the K8 page's s.4 P2
line**, beside the claim: the prediction "the gap falls to within ±0.05 in each band" held in 2 of 3 bands.
High stayed at +0.120.

**Owed, not built here.** The probe should report the slope the arm applied, i.e. the reading at the channel
the pricing belief used. Until it does, a void check keyed on `learned_delta` flags every riding leg whose
household's own channel has no slope. It should take the reading under `EVERY_CHANNEL`. This is the probe's
column, not the company's belief. It is handed on as `decision-probe-reports-the-pooled-slope-the-arm-applied`.

## P1 at book scale: graded (9 Dec 2026, delivery seat, claim `renewal-belief-p1-book-pair-grade`)

*This grades the pair pre-registered in the K8 page §4a. Four configurations ran at `fefd760fc7`, book 61118, churn
seeds 13131/14141, `/var/tmp/p1book-out/{cut,twin}_{off,on}/`, and `pair_done.txt` was written 9 Dec 15:55Z. The grader
`/var/tmp/p1book-grade/grade.py` (sha256 `f59966b8…`) ran unchanged. Its full output is kept at
`/var/tmp/p1book-grade/grade_output_20261209.txt`. Graded as registered, not re-fitted. Money is £/household-year, the
mean of the two seeds with its 95% interval.*

**Not void.** G0: all eight members ran at commit `fefd760fc758` on world `3f5d1f61f355e9a3`, and their switches are
the registered ones. **C0 held**: the control arm moved £0.000 with 0 moved units in both `cut` and `twin`.
**G4b held**: every pre-2019 value-arm row is bit-identical across halves (212/212, 216/216, 212/212, 215/215).

| Row | Predicted | Read | Grade |
|---|---|---|---|
| G1 `cut` | +£2.0 (+0.5 to +5.0) | **−£0.009** [−1.32, +1.40] | **REFUTED.** The point is at or below 0 |
| G1 `twin` | +£2.0 (+0.5 to +5.0) | +£0.255 [−1.06, +1.73] | Missed the band. The "lower bound below 0 in both" leg also fires |
| G2 `cut` | +£0.35 (−0.15 to +1.0) | +£1.121 [−1.44, +3.96] | Above the band, under the +£2.0 defect line. Not refuted |
| G2 `twin` | +£0.35 (−0.15 to +1.0) | +£0.919 [−1.54, +3.71] | Held, in the band. Does not clear zero, as predicted |
| G3 off | −£0.15 (−0.60 to +0.30) | −£0.141 [−0.694, +0.213] | Held. Cannot tell. Reproduces the refit grade's −0.148 |
| G3 on | −£0.10 (−0.60 to +0.40) | +£0.062 [−0.061, +0.238] | Held. **Cannot tell** |
| G3 shift | within ±£0.50 | +£0.202 | Held |
| G4 2019–20, OFF believed | 0.30–0.45, world ≥ 0.70 | 0.347 / 0.333; world 0.683 / 0.673 | Belief held. World a hair under 0.70 (n 17 / 11) |
| G4 2019–20, ON believed | 0.50–0.70 | 0.505 / 0.490 | 2019 held, 2020 just under. Above the 0.45 kill |
| G4 2019–20, gap shrink | ≥ 0.15 | 0.336 → 0.039 and 0.340 → 0.028 (−0.30, −0.31) | Held, with the caveat below |
| G4 2021, ON − OFF | +0.05 to +0.20, and less than 2019–20's rise | **+0.232** (twin +0.228), against 2019–20's +0.157 | **REFUTED** on both legs. It rose more than 2019–20 did |
| G4 2022–23, ON − OFF | within ±0.03, kill ±0.05 | 2022: **no rows**. 2023: +0.034 (twin +0.031) | Outside the band, inside the kill. 2022 is ungraded because there are no renewals that year |
| G4 2024–25, ON − OFF | +0.02 to +0.12; gap stays > 0.35 | +0.072 / +0.087; gap 0.465 / 0.673 | Held (world n = 9 / 6) |

**The G4 gap shrinks from both ends, not only from the belief side.** In 2019–20 the belief rose by 0.16, and the
world's stated P(leave) at the offered rate fell from 0.68 to 0.54 (2019) and from 0.67 to 0.52 (2020). P1's higher
belief lowers the offer, and a lower offer is one the world is less likely to leave. So about half of the
"shrinkage" is the offer moving the world toward the belief. The pre-registration did not separate those two parts,
so it overstates how much P1 corrects the belief. The world column is also thin, because only rows joined to a world
reading count: n 17–27 in 2019–20, and 3 (off) against 11 (on) in 2021.

**R13 (a)–(c).** (a) holds. (b) holds in 2019–21, with the both-ends caveat. (c) **does not establish**: G1 is
£0 ± £1.4 in `cut`, and its point is 1p negative. Nothing is credited. G3-on cannot tell in any case, so there is no
headline rise to credit.

**What this decides.** By §4a's own rules:
- P1 is **not** a candidate for the standing value policy. G3-on's interval spans zero.
- In `cut` the points have the transfer shape: G2 +£1.12 and G1 −£0.01. Neither is distinguishable from 0, so this
  is not the registered transfer finding (which needs G1 negative), but it is not a household gain either.
  Erring against the thesis (F11), P1 stays default-off.
- The open row "the per-customer arm does not beat the flat twin" **stays open, at cannot tell, with P1 on or
  off**.
- No 2024–25 reading is credited as fidelity (the world after 2024 is unrefit).

**Correction to the §4 and §4a premise, kept beside the claim.** "Lower gap-year margins mean stayers pay less"
predicted a household gain of about £2. At book scale it is about £0. I cannot yet say why. The
candidates, none of them run:
- the extra households kept at a lower margin are ones whose saving against the default tariff is small;
- the lower offer reaches too few household-years to register (124 moved units over about 4,200 household-years);
- the saving measure does not see the margin cut.

The 2021 over-rise is also unexplained. The 2021 believed level under P1 (0.58) sits above 2019–20's (0.50), while
the page predicted a smaller move because 2021's gap is 0.167.

**Seen, not registered, not credited.**
- G3's household row, `cut` − `twin` saving with P1 off, reads **+£0.438 [+0.010, +1.145]**. Its lower bound is just
  above zero. It was not a registered verdict row, it is one of four rows read, and it rests on two seeds. A
  pre-registered question could be made of it. It is not a result.
- G3-on's interval (width 0.30) is a third of G3-off's (0.91). P1 brings the two value arms' offers closer
  together (226 moved units against 240). I cannot yet say why.

The worktree `/var/tmp/p1book-wt` was unlocked after grading.

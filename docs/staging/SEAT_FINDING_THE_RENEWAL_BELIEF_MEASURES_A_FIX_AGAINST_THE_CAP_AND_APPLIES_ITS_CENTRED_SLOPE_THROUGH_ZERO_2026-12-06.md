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

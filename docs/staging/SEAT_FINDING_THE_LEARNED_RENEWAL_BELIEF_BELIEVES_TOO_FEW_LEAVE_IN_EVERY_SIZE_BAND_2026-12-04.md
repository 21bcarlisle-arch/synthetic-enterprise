**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout` · **Claim:** `flip-b8-learned-arm-to-pounds` (Lane 0 delivery)

# The learned renewal belief believes too few households leave, by +0.1 to +0.4, in every size band on every seed. This level error is larger than the slope error B8's pound keying fixed

**Found by** the delivery seat on 3 Dec 2026, grading the B8 pound-keying pair
(`docs/staging/records/SEAT_RESULT_B8_CORRECTION_IN_POUNDS_GRADED_2026-12-03.md`). Filed on 4 Dec
2026 in the same commit that flips the learned arms to pounds. **Not fixed here.**

## What it is

The residual is the world's P(leave) at the learned arm's offer minus the company's believed
P(leave), averaged over each size band's closed renewals (`tools/decision_probe.py::learned_residual_by_size_band`).
It is an expectation, not a realised coin. Percent-keyed arm, by roll seed (n per band ≈ 37 / 65 / 50 / 13):

| seed | low band | high band |
|---|---|---|
| default | +0.343 | +0.032 |
| 61001 | +0.403 | +0.139 |
| 61002 | +0.325 | −0.006 |
| 61003 | +0.393 | +0.154 |

Every band except one high-band reading sits above zero. The pound keying narrows the spread
between bands (P2 held on 3 of 4 seeds), but it does not remove the common offset. The band-mean
residual *rises* under pounds on 3 of 4 seeds.

## Why it matters

- It is the larger of the belief's two errors. The slope error the flip fixes is a high−low gap of
  about 0.29. The level error is up to 0.4 in the band where most of the book sits.
- It is the leading explanation (a) the graded record gives for the learned arm's margin falling
  under pounds on all four seeds (−£1,160 in total). A slope corrected over a wrong level moves
  offers in a second-best direction. The record's prediction for the flip's first book is that the
  learned-vs-value margin stays lower than under percent. If (a) is right, fixing this level
  closes that gap.

## Cross-reference

`the-live-renewal-belief-ranks-leavers-backwards` (`docs/direction/wrong_triage.yaml`) is the
same belief failing on a different axis. That entry is about *ranking* across ending types: it
scores default states above fix endings, so its AUC is 0.349 against 0.797 conditioned. This
entry is about *level*: it believes too few leave in every size band. They may share one cause.
The learned arm's rows are fix-ending renewals, and the live belief gives those the same
default-weighted base rate. That is a hypothesis, not established. The test is whether the
offset survives with `renewal_belief_by_ending_term` on, in one probe run that changes only that
switch.

## What is not known

- Whether the offset comes from the base rate (`company/crm/churn_model.py`), from the B8 prior
  (`PRIOR_DELTA_SD`), or from the ending-term conditioning above.
- Whether the probe's own residual, priced at the world's P(leave) at the learned offer, is an
  unbiased reading of what the belief gets wrong on the realised path. It is not a Brier score on
  coins.

## The end-to-end check

- *Is the world wrong?* The reference arms are identical across the pair (value − flat matches to
  the penny on all four seeds), so the world answered the same question in both keyings. This
  does not rule out the world's P(leave) being too high in level. That is a fidelity question
  against the published switching rates, and it should be asked before the belief is moved
  towards it (F11: err against the thesis).
- *Is the maths wrong?* The sign convention is true − believed. A positive value means the belief
  under-predicts leaving. That matches the probe's own unit test (`_row` with true stay 0.85 and
  believed 0.90 gives +0.05).
- *Is it not that simple?* Four roll seeds on one book and one world. The offset could belong to
  this book's composition. The next ordinary probe run on another book seed would show that,
  subject to EP17's book-seed record.

## The cause: pre-registration (6 Dec 2026, delivery seat, claim `b8-learned-belief-under-belief-cause`)

Written in this file before any of the numbers below were computed. It was not landed before
they were computed, because a landing takes longer than the computation. The rows are the eight
probe outputs of the graded pair, `/var/tmp/b8pounds/probe_{percent,pounds}_{default,61001,61002,61003}.json`.
No run is launched.

**Known by reading the code, so not predicted.** On the third question, B8's correction learns no
intercept. `slope_reading` takes `cov(left − believed, x) / var(x)`. That centres the residual, so
the mean residual is computed and thrown away, and the correction is applied as `delta × x`
through x = 0. The level is carried only by the base belief and its own observed-over-expected
channels (`competitive_pressure.reading`, `ending_term_multiplier`).

**Predictions:**

- **C1, where the offset lives.** The plain value arm's residual, world P(leave) at its own offer
  minus its belief there, is within ±0.05 of the learned arm's residual in each size band with
  n ≥ 30, on every seed. If so, the offset is in the base belief that both arms share, and B8's
  correction neither causes it nor repairs it. *Wrong if* the value arm's band residual sits more
  than 0.05 below the learned arm's in a majority of band-seeds.
- **C2, level and not slope.** On the level grid, which holds the offer fixed across arms, the
  residual is positive at every grid level, and its spread across levels is smaller than its mean.
  *Wrong if* the residual changes sign across the grid.
- **C3, the fit window (the second question).** By renewal year, the residual is positive in every
  year with n ≥ 15. It is larger in 2021–2023, when switching collapsed and then the fix market
  returned, than in 2017–2019. *Wrong if* it is negative in any such year, or if 2017–2019 is larger.
  I hold this one at the lowest confidence.
- **C4, censoring (the first question).** The probe's residual is an expectation at the offer. It
  does not count realised coins, so a censored label cannot appear in it directly. Censoring in the
  ledger would show as the ledger's observed-over-expected sitting near 1 while the probe's
  residual sits well above 0. The ledger is not in the probe output, so this is answered by reading
  the code, not by these rows.

## The cause: result (6 Dec 2026)

Scripts: `/var/tmp/b8cause/{measure,byyear,gridyear}.py`, run with `-I` over the eight rows files above.
Residual = world P(leave) − believed P(leave). Electricity, non-riding rows, as in `learned_residual_by_size_band`.

### The predictions, graded

| | Read | Grade |
|---|---|---|
| **C1** value arm within ±0.05 of the learned arm, per band | Learned − value residual by band (low/medium/high/above-cap), percent: default +0.16/+0.12/+0.06/+0.11, 61003 +0.16/+0.20/+0.15/+0.25. Pounds: default +0.07/+0.09/+0.17/+0.35, 61003 +0.08/+0.14/+0.19/+0.33 | **missed.** The gap exceeds 0.05 in nearly every band-seed. B8's correction makes the level worse by itself |
| **C2** grid residual positive at every level | Pooled over years: default and 61002 go negative from level 120–125 (61002 is also negative at 25–40) | **missed**, and pooling is the wrong frame (below) |
| **C3** positive every year with n ≥ 15; 2021–23 > 2017–19 | 2017 (n 62) is **−0.30 to −0.32** on every seed. 2021 (+0.27 to +0.40) is *smaller* than 2019–20 (+0.45 to +0.68). There are no 2022–23 rows | **missed** on both halves |
| **C4** censoring | Not measured. The probe's residual is an expectation at the offer, so a censored label cannot produce it. Reading the code, the ledger attributes a departure to its renewal by the company's own account id (`observe_competitive_loss`). I found no censoring defect | **answered by reading only** |

### What the rows show

**1. The base belief flips sign at 2019. It is not a common offset.** The fixed-offer grid (pounds default; 61003 agrees within 0.03 except 2018), true/believed P(leave):

| year | at base + £5/MWh | at + £40 | at + £100 |
|---|---|---|---|
| 2017 | 0.32 / 0.46 | 0.46 / 0.81 | 0.69 / 0.93 |
| 2018 | 0.31 / 0.52 | 0.48 / 0.80 | 0.67 / 0.94 |
| 2019 | 0.44 / **0.11** | 0.55 / 0.19 | 0.86 / 0.60 |
| 2020 | 0.44 / **0.08** | 0.57 / 0.10 | 0.85 / 0.44 |
| 2024 | 0.51 / **0.04** | 0.72 / 0.05 | 0.97 / 0.33 |
| 2025 | 0.67 / **0.08** | 0.80 / 0.16 | 0.95 / 0.32 |

Before 2019 the belief believes **too many** leave. From 2019 it believes far too few. The cause is in
`churn_model.estimate_churn_probability`. From 2019 the rate term is
`0.8 × size × (offer − cap)/cap`, measured against the published default
(`reference_rate_gbp_per_mwh`). Before 2019 it is the household's own move net of the market. The cap is a
ceiling that every competitive fix sits well below, so from 2019 the term is strongly negative for
almost every renewal offer, and the belief saturates near its floor. The world's households leave at
0.4–0.7 even at a near-cost offer, because they are comparing against something other than the cap.
**A fix priced below the default is not, to a household, a fix with no cheaper alternative.** The
belief treats it as one.

**2. Both learning channels learn the wrong sign, because the closed window is the pre-flip regime.**
B8's learned slope is **−0.28 to −0.90** in every year from 2018 (mean per year, `learned_delta`). It was
learned mostly from 2017's 62 closed renewals, where the base belief over-believed leaving (true 0.39
against believed 0.69). It has **no intercept**: `slope_reading` centres the residual, discards its mean,
and the correction is applied as `delta × exposure` through zero. At the learned arm's offers, which sit
above the value arm's (margin over base 2019–25: learned 109–195, value 81–129, flat 3–11 £/MWh), a negative
delta times a positive exposure lowers believed leaving further. That is where C1's extra +0.07 to +0.35
comes from. The observed-over-expected pressure multiplier (`competitive_pressure.reading`) pools every
closed year without forgetting, so it starts the 2019 regime having learned from 2016–18 that the belief
over-predicts. It also acts in survival space, `1 − (1 − p)^m`. Near p ≈ 0.05 that is about m × p, so even a
large m cannot lift a saturated 0.04 to the world's 0.5. **That reading of the multiplier is by code, not
measured: the probe rows do not carry m.**

**3. The value arm prices into near-certain loss after 2019.** Its own offers in 2024–25 face a true
P(leave) of 0.93–0.95 while it believes 0.25–0.31. The learned arm is worse: 0.94–0.97 against 0.15–0.25.
This, not the size gradient, is what the per-customer desk is pricing on.

### Against the cross-checks

- **rankq** (refit record s.1: median gate 0.453, offers to 0.107 of asked against the twin's 0.232). This fits a
  belief compressed towards zero from 2019: the rate term still orders households (AUC 0.695), but few
  beliefs reach a gate set on the belief's own scale. **Consistent, not tested**: the rankq rows were not
  split by regime here.
- **The B8 pounds pair (3e6b1e414)**: the size gradient is real (pounds narrows high − low), and it sits on top of
  a regime-dependent level that pounds keying cannot reach. Pounds makes the learned residual's level
  worse in high and above-cap bands (C1 table). The graded record's explanation (a), "a slope corrected over a
  wrong level", holds. What it called a common level offset is a sign flip at 2019, and the learner
  adds to it.

### The cause, in one line

The belief's rate term is measured against the price cap from 2019, which tells it that almost nobody
leaves a below-cap fix. The two learners that could repair the level train on a closed window from the
pre-2019 regime, where the belief erred the other way. The B8 learner fits no intercept and is applied
through zero, so it pushes the level further in the wrong direction. **This is not a label or censoring defect.**

### Can a real supplier recover the level? Yes, from what it observes

Its own observed-over-expected losses for 2019, closed at the start of 2020, would show a ratio of
roughly 4–5 (true ≈ 0.44–0.55 against believed ≈ 0.1–0.2). Its renewal record alone is enough. Two
company-side changes would use that, and they need a K8 page before a build (K8, G9: they change the
churn belief every arm prices on):
1. **Learn the intercept**, and weight the closed window towards recent years, so that a regime change is
   learned within a year rather than averaged against the years before it.
2. **Reconsider the cap as the rate term's reference.** A real supplier can see published competitor fixes
   (comparison sites) and Ofgem's cheapest-tariff series, and those are what a shopping household compares
   against. This is a knowledge question first (K8): what reference the published GB switching
   evidence supports.

**No fix is built in this turn.** The item's licence was a label or censoring defect behind a switch,
and this is neither. Both remedies change the shared churn belief, so they go knowledge page first.

### Not established

- **F11: is the world too high?** A true P(leave) of 0.67 at a near-cost fix in 2025, and 0.95 at +£100,
  should be checked against published fix-end switching. The rankq refit record already says the
  after-2024 anchor was never refit ("the after-2024 leave rate is still too high"), so the 2024–25 truth
  is inflated by a known defect. 2019–21 is not covered by that defect, and there the flip is still
  0.44 against 0.08–0.11.
- The pressure multiplier's value per year on this run. One probe run that prints `reading(year)` would
  settle point 2's code reading.
- One book (default), four roll seeds. 2016 has n = 3.

## Redrawn 6 Dec 2026: spent

The item `b8-learned-belief-under-belief-cause` was drawn again after this page's cause landed in
50906744c. Its three questions, its rankq check and its B8 pair check are all answered above. The
verdict was not a label or censoring defect, so the default-off switch the item allowed has nothing
to switch. The successor work is the K8 page 251095cd7 and the three builds filed in 2d3559197
(`SEAT_FINDING_THE_RENEWAL_BELIEF_MEASURES_A_FIX_AGAINST_THE_CAP_AND_APPLIES_ITS_CENTRED_SLOPE_THROUGH_ZERO_2026-12-06.md`).
Nothing was redone. The claim is released.

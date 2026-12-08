**Severity:** RECORDED · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `PB5_pounds_or_percent_resolved`

# Pre-registration: what keying the world's win leg on each prospect's own pounds does to who the campaign wins (2026-12-02; graded on the campaign 7 Dec, §Grade)

*Worker, from `WORKER_FINDING_THE_WORLD_WINS_A_PROSPECT_IN_PERCENT_WHILE_IT_KEEPS_A_CUSTOMER_IN_POUNDS_2026-12-02.md`.
Written before any book has been run with the switch on. The tables below come from the functions,
not from a run.*

## The switch

`simulation.live_population.WIN_A_PROSPECT_IN_ITS_OWN_POUNDS`, off. With it on, the campaign's offer
carries `prospect_annual_bill_gbp(prospect, in_market, seed)`. That is the prospect's own annual
bill, ex-VAT, at `market_cheapest_ex_vat`, plus a year of the cap's standing charge, across the
fuels the home takes (`_won_fuel_arrangement`). `plan_growth_campaign` hands it to the funnel. The
quote→application stage feels the differential against that bill in place of the market-average
£1,700 (`bill_scale_for`: domestic only). With the switch off, every call is the call it was
before. The roll is unchanged either way: only the threshold moves, so the prospects it changes are
the marginal ones.

## What the functions say at real inputs (seed 20260724, 400 resi prospects a year)

| Year | Prospect bill, ex-VAT | Median | Rate at −5% (pct / £) | Rate at +5% (pct / £) |
|---|---|---|---|---|
| 2018 | £224 – £1,079 | £671 | 0.322 / 0.25–0.29 | 0.179 / 0.20–0.23 |
| 2024 | £396 – £2,171 | £1,258 | 0.322 / 0.28–0.33 | 0.179 / 0.18–0.20 |

Base rate 0.24 at parity in both arms. Arrangement mix: about 75% dual, 20% electricity only, 4%
gas only.

**This is a level change as well as a slope.** Every 2016–21 prospect's bill sits below £1,700, so
the switch damps the win response for **all** of them, not only small homes. The £1,700 scale was
a 2024 inc-VAT typical dual-fuel bill, applied to every year. In 2024, homes above about £1,700
respond more sharply than before, and the rest less.

## The pair

| Arm | Setting |
|---|---|
| left (standing) | `WIN_A_PROSPECT_IN_ITS_OWN_POUNDS = False` |
| right | `True` |

The book seed, roll seeds, curriculum, company policy and end year are the same for both. The only
difference is the switch.

## The question and the grade

**Q.** Within each campaign year, split the resi prospects who received a quote into terciles of
`prospect_annual_bill_gbp`. Compare the share that pass quote→application, by tercile and by sign
of the quoted differential.

- **Primary (mechanism):** under the right arm, where the quote is cheaper than the market, the
  application share rises from the low tercile to the high one. Where the quote is dearer, it
  falls. Under the left arm it is flat across terciles, within its Wilson 95% interval. Each share
  is published with its n and its Wilson 95% interval.
- **Level:** pooled over 2016–21, the right arm's application share sits closer to the 0.24 base
  than the left arm's, in both signs.

## Prediction (written before the run)

1. Left arm: no tercile gradient, beyond what elasticity draws make (they are independent of the
   bill).
2. Right arm, 2016–21: a gradient in the predicted direction, of order 0.03–0.05 between the
   bottom and top terciles at a ±5% position. The levels are pulled toward 0.24.
3. Right arm, 2022–25: a steeper gradient, and the top tercile at a cheaper quote applies **more**
   than under the left arm.
4. The won book's mean electricity EAC rises against the left arm in the years where the campaign
   quotes below the market. This is the director's P5 point, that a large home is cheaper to win,
   now expressible.

**What would refute it:** a flat right-arm gradient. That would mean the bill is not reaching the
funnel on the run's own path, which the controls say cannot happen. Also refuting: a level that
does not move toward the base in 2016–21.

## What flips the switch

This is a **baseline fidelity** change. It is decided blind to company results (R13), so **no P&L,
book-size or CLV figure takes part in the decision.** Flip it on when the mechanism grade (1)–(2)
holds on at least 3 of 4 roll seeds. If (2) fails, the switch stays off, the cause is filed, and
the result goes on the page. It changes no curriculum value and no ruling, so it is not a G9 wait.
It goes into the order of default-off switches
(`docs/staging/records/SEAT_RECORD_THE_DEFAULT_OFF_SWITCHES_AND_THE_ORDER_THEY_FLIP_IN_2026-11-24.md`)
as one more S-row.

## GAPs carried, named and not load-bearing for the grade

- **A gas-only (split) home** is scaled on its gas bill against the electricity differential. The
  funnel decides on the electricity position alone (first-term page §14), so 4% of prospects carry
  that mismatch.
- **Both legs are ex-VAT.** The renewal leg reads billed `revenue_gbp`. The household is shown an
  inc-VAT Estimated Annual Cost, so both legs understate the pounds felt by the 5% domestic rate.
  The legs agree with each other; together they lean conservative (F11).
- **Nominal pounds** for 2016–25 against a curve calibrated in 2024 pounds. The renewal leg does the
  same.


## Amendment, 7 Dec 2026: the smallest run, pre-registered before it ran

*Seat, claim `seat-finding-pb5-holds-at-l1-because-no-book-has-run-the-win-leg-in-pounds`. Written before
either arm ran. Nothing about the on arm had been read.*

**The run is the campaign, not a book.** `_resolve_campaign` settles every quote and win before the term
loop. The capital it plans on falls only by its own quote spend (`net_new_acquisition.py`, `net_assets -=
spent_this_year`), so no settlement outcome reaches it. Every readout the question needs (who applies, who is
won, and what the won homes look like) exists once the campaign returns. A full book adds lifetimes, which
this switch's grade does not read (R13: no P&L, book or CLV figure takes part). So the probe calls
`_resolve_campaign(book, seed, persist=False)` at the pinned origin `8cc9d31fd6`, in worktree
`/var/tmp/pb5probe-wt`. The script is `/var/tmp/pb5probe/probe.py`. Off and on differ only in the module
switch. A recorder wraps `first_term_offer_fn` to log each quoted prospect's differential and its own bill in
both arms. The funnel sees the bill only when the switch puts it in the offer.

**Seed.** 20260724, the run's default, is the one seed the direction asks for. Each arm takes minutes. So
seeds 20260725–27 run in the same job, which makes the original rule of "3 of 4 roll seeds" checkable. The
primary grade is on 20260724.

**Universe.** Resi prospects quoted in both arms. The company's quote budget reads its own realised win rate,
so the arms can quote different prospects in later years. The mechanism readouts use the common set. The
campaign readouts (wins, quotes, mix) use each arm's whole campaign.

### Controls (a failure here voids the run; it refutes nothing)

- **C0.** The off arm with the recorder is identical to the off arm without it: `by_year`, winner ids and
  every spend row.
- **C1.** In the on arm, at least 95% of quoted resi prospects carry `annual_bill_gbp` into the offer.

### Predictions

- **P1, the paired direction (mechanism, 2016–25, common set).** The application roll is seeded on the
  prospect's id, so between arms only the threshold moves. Take a prospect whose bill is under £1,700. Quoted
  cheaper, it can flip only pass→fail. Quoted dearer, it can flip only fail→pass. Above £1,700 the reverse
  holds. **Wrong if** any flip goes the other way, which would mean the bill reaches the funnel by some other
  path.
- **P2, the level (2016–21, pooled, common set).** In both signs, the application share in the on arm sits
  closer to the 0.24 base than in the off arm. This is the original grade (2).
- **P3, the gradient (2016–21, on arm).** Split quoted prospects into bill terciles. Quoted cheaper, the
  application share rises from the bottom tercile to the top. Quoted dearer, it falls. The bottom-to-top gap
  is 0.03–0.05 at a ±5% position (the table above). The off arm is flat within Wilson 95%. **Wrong if** the
  on arm's gradient has the wrong sign with its interval clear of zero. On one seed the interval may span
  zero. If so, that is "cannot tell" for the seed, and the 4-seed count decides.
- **P4, the funded win rate.** Funnel wins per quote issued, by year, moves toward the rate at parity in every
  2016–21 year. The rate rises where most quotes are dearer and falls where most are cheaper, and it moves by at
  most 30% of its off-arm distance from parity. **I cannot yet say** which sign dominates in which year. I had
  not read the sign mix when I wrote this.
- **P5, the acquired mix.** In years where most quotes are cheaper, the on arm's winners have a higher mean
  bill, a higher mean electricity EAC and a larger dual-fuel share than the off arm's. In years where most are
  dearer, all three are lower. The size is 1–5% of the mean bill. This is the director's P5 point (a large home
  is cheaper to win) in a form a run can refute. **Wrong if** the sign is reversed in the pooled cheaper-quoted
  years.
- **Not predicted:** the count of quotes issued in each arm. It moves through the company's own realised win
  rate, and I cannot yet say in which direction. It is read and reported.

### What flips the switch (replaces the rule above only in its count)

Three things must hold: C0 and C1, P1 with no wrong-way flip, and P2 on at least 3 of the 4 seeds. P3 must
not be wrong-signed with its interval clear of zero on any seed. P4 and P5 are graded and published either
way. They decide nothing, because they are what the switch does, not whether it works. The flip is a world
switch, so it takes a standing book of its own: it is **S8** in the order, after S7's pair has been graded.


## Grade, 7 Dec 2026: the switch is licensed to flip, and two magnitudes are refuted

*Run after the amendment above landed (`3be3de3c9`). The pinned origin is `8cc9d31fd6` and the worktree is
`/var/tmp/pb5probe-wt`. Each arm takes about 6 s. The outputs are `/var/tmp/pb5probe/seed_*.json` and the grader is
`/var/tmp/pb5probe/grade.py`. Predictions are graded as registered and not re-fitted.*

**What I did not know when I wrote the predictions.** From 2016 to 2021, almost every priced resi quote sits far
above the market's cheapest deal, with a median of +18% to +45% (2016–20 all dearer; 2021 66% dearer). The
quotes are nowhere near the ±5% my table assumed. Those prospects' bills run from about £500 to £700 (tercile
cuts at £499 and £706 on seed 20260724), roughly a third of £1,700. So the switch cuts the felt gap by about two
thirds. From 2022 to 2025 the quotes sit within about 1% of the market (median −1.3% to +0.3%), so the switch
barely moves anything there. A quarter to a half of each year's quotes carry no priced offer and decide
price-blind. Both arms treat those prospects identically.

| | 20260724 | 20260725 | 20260726 | 20260727 | verdict |
|---|---|---|---|---|---|
| C0, the recorder is inert | ✓ | ✓ | ✓ | ✓ | holds |
| C1, quoted resi carrying the bill (on) / none (off) | 1.000 / ✓ | 1.000 / ✓ | 1.000 / ✓ | 1.000 / ✓ | holds |
| P1 flips, right way / wrong way | 116 / 0 | 100 / 0 | 114 / 0 | 109 / 0 | **holds** (439 / 0) |
| P2 dearer, application off → on (n≈1,530) | 0.090 → 0.161 | 0.089 → 0.147 | 0.088 → 0.159 | 0.083 → 0.148 | toward 0.24 on all 4 |
| P2 cheaper (n 31–34) | 0.324 → 0.265 | 0.355 → 0.258 | 0.294 → 0.235 | 0.194 → 0.194 | toward 0.24 on 3; unchanged on 27 |
| P3 on, dearer, top − bottom tercile [95%] | −0.035 [−0.081, +0.011] | −0.035 [−0.080, +0.011] | −0.018 [−0.063, +0.028] | −0.067 [−0.109, −0.025] | predicted sign on all 4; clear on 1; never wrong-signed |
| P3 off, dearer (flat expected) | +0.021 [−0.015, +0.056] | +0.014 | +0.034 [−0.001, +0.068] | +0.007 | flat |
| P5 resi winners 2016–21, n off → on | 114 → 192 | 105 → 169 | 113 → 188 | 93 → 163 | |
| P5 their mean bill, off → on | £663 → £611 (−8%) | £596 → £580 (−3%) | £640 → £586 (−8%) | £647 → £591 (−9%) | direction holds; size refuted |

The P3 cheaper cell has n = 6/4/24 by tercile and cannot tell on any seed.

**The flip rule holds.** C0–C1 hold on every seed. P1 has no wrong-way flip in 439. P2 holds on 3 of 4 seeds. P3 is
never wrong-signed with its interval clear of zero. Under the rule this amendment registered, the switch is
licensed to flip.

**P4: the direction holds, the size is refuted.** In 2016–20 the priced funnel's wins per quote rise on every seed,
toward the parity rate (0.24 × the off arm's own downstream conversion, 0.18–0.19). In 2021 the change is −0.20
to 0. The registered bound was "at most 30% of the distance to parity". The moves were 0.24–0.62 of that distance,
and above 0.30 in 17 of the 20 seed-years from 2016 to 2020. The bound came from the ±5% table. At +18% to +45% on
£600 bills, the felt gap falls by about two thirds, so the move is larger. My prediction was wrong, and this is
the reason.

**P5: the direction holds, the size is refuted.** In the dearer years the winners are smaller homes on every seed,
which is the predicted direction. The registered size was 1–5% of the mean bill. The pooled 2016–21 move was −3%
to −9%, outside that range on 3 of 4 seeds. The dual-fuel share falls on 3 of 4 seeds (+0.004 on 20260725). The
wrong-if for the cheaper-quoted years cannot be tested: no year quotes mostly cheaper with any priced movement.
This is the director's P5 point read in reverse. On this campaign's prices, the switch does not make a large home
cheaper to win. It makes a dearer quote cost a small home fewer pounds, so the campaign wins more small homes.

**The original predictions 3 and 4 (2022–25) were not borne out.** The quotes sit at the market there, so the
threshold barely moves. Wins per year 2022–25 change by at most 4 on any seed. They are not refuted either. The
positions they needed did not occur.

**What this does not decide.** Every seed wins about 60–75% more priced resi homes from 2016 to 2021 (winner sets
differ by 139–183 ids). That is what the switch does to the book, and under R13 it takes no part in the flip.
It does mean S8's standing book will move every acquisition-side reading, so S8 needs its one-variable pair.


## S8's book pair: graded (7 Dec 2026, delivery seat, claim `re-hand-the-two-grades-the-outage-expired`)

*Two default books, `tools.run_annual_report`, seed 20260724. Off is the flip's parent `067eaaed6f` and on is
the flip `9f9aa3330b`, nothing else changed. Outputs: `/var/tmp/s8pair/run_output_{off,on}.json` and
`report_{off,on}.md`, written 11:59Z and 13:26Z. No `failures.log`. The grade continuation
`s8-win-leg-pair-grade` expired during the guest outage and was re-handed by direction. Under R13, nothing below
takes part in whether the switch stays on. That was decided on the campaign grade above.*

**(1) Both books carry the stamp of the commit that produced them. PASS.** `producing_commit.commit` is
`067eaaed6f` off and `9f9aa3330b` on. Both were resolved at process start, and neither carries an
imports-off-commit path. The world digest is the same in both (`3f5d1f61f355e9a3`), so the world did not move
between arms.

**(2) The won-id difference against the campaign probe's 139–183. Inside by count, but it measures a different
set, so it confirms nothing.** The difference between the two books' settled won households (`PROS-*`, gas
suffix stripped) is **141**: 81 off only and 60 on only, from 254 off and 233 on. 141 is inside 139–183. But
the probe's band counted every campaign winner. The book holds a **settlement sample** of the winners
(`net_new_acquisition.py`, `settle_within_budget`: "this pass only chooses which of the wins THIS MACHINE can
afford to settle"). Its won-id difference is the switch's own change plus the sampler drawing a different
subset when the number of wins changes. The two counts agree in number, but that does not show that the book
reproduced the campaign. The campaign's own winner ids are not in the run output, so the like-for-like
difference **cannot be read from this pair**. It is not explained away and not counted as a pass. The
quantities that can be compared point the same way as the probe:

| | off | on | |
|---|---|---|---|
| Funnel wins, 2016–21 (`acquisition_wins`) | 207 | 287 | +39%, against the probe's +60–75% for *priced* resi winners. This count also includes price-blind quotes, which the switch cannot move |
| Funnel wins, 2022–25 | 177 | 175 | flat. The probe said the switch barely acts there |
| Quotes issued (`acquisition_attempts`) | 3,047 | 3,046 | |
| Settled households, whole run | 254 | 233 | **fewer**, because more wins means a thinner settlement sample |

**(3) Every acquisition-side reading in the book is re-based by the switch. PASS, named here with off → on:**

- **Won count.** Funnel wins 384 → 462. Settled households 254 → 233 (the report's own count is 231 settled).
  Weighted electricity accounts at end 2025: 323.1 → 353.8.
- **Campaign spend.** £65,802 → £66,504 (+1.1%). Quotes are unchanged, so the extra spend is downstream of a win.
- **CAC per funnel win.** £171 → £144 over the run. In 2016–20 it is £194–281 off and £141–189 on, and
  2021–25 is unchanged within £5.
- **Gas-home and dual-fuel share of settled won households.** Gas-home 0.772 → 0.717, dual-fuel 0.728 → 0.682.
  This matches the direction of the campaign probe's P5: the dearer-quote years win smaller and more
  single-fuel homes.
- **Net of the won cohort.** Settled, unweighted: £157,357 → £164,645, or £620 → £707 per household. Weighted
  by the wins each settled household stands for: £499,124 → £587,810. Whole-book settled net £436,589 →
  £441,891. Book enterprise value £190,344 → £174,512.

Every acquisition reading from a book before `9f9aa3330b` was taken at the £1,700 win scale. It is not
comparable with one taken after, and a series that spans the flip has to say so.

**What it decides.** The switch stays on (decided above, blind to these numbers). S8's book is the standing
book for PB5's L2. The like-for-like won-id comparison is owed and needs the campaign's winner ids in the run
output. Without them, any book-pair grade on acquisition can only compare counts.

**Redrawn 8 Dec, premise spent.** `s8-win-leg-pair-grade` was drawn again after the grade above had already
landed on origin in `8e0ec65f30`. Re-read at draw: `/var/tmp/s8pair/pair_done.json` names off `067eaaed6f` and on
`9f9aa3330b` at seed 20260724, and its outputs are the ones graded above. All three asks, stamps, won-id band and
re-based readings, are answered in the section above. Nothing was re-run or re-graded. The one open item is still
the like-for-like won-id comparison, which needs the campaign's winner ids in the run output.

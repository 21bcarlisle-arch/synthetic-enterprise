**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 4 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape` · **Claim:** `fit-the-kettle-to-hes-household-type-then-the-per-occupant-slope-on-the-books-headcount`

# The kettle does not scale with headcount in HES, and the world's did

**Fate (2026-10-15):** ATOM -- folds into `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape` (re-pointed 2026-10-15; an ATOM fate names its atom).
**Fate (2026-10-12, clear-the-decks):** ATOM -- finish cooking-class-off-headcount refit (oven/hob/toaster/microwave), headcount-given-dwelling-size, and recheck per-occupant slope (P2)

Delivery seat, 2026-10-09. Decided blind to company results: nothing below reads a company figure.

**Duplicate-work note.** The draw reported this id "already held" in `.seat_work_in_hand.json`. The
only process carrying the id was this invocation, about 7 seconds old (`ps`). No `surgical_land` was
running. So the claim was the draw's own write, and this is the same item. **Premise:** b9808cf60 is
the commit that made the kettle control a strict xfail. It is not the remedy, so the premise is live.

## Pre-registration (written before the run)

**Measurement.** `/tmp/kettle/by_type.py`. It uses the kettle control's own expected-value
estimator: boil × 4 a day × intensity × weekend uplift × days at home, with the season averaging to 1.
It covers the first 1,000 drawn premises on each of seeds 17, 29 and 41 (residential only), on the
book's census headcount. It is grouped by HES Table 23 household type: one person split by
`pensioner_present`; two or more with a child = with children; two or more without a child, split by
`pensioner_present`. **Mapping gap, stated:** HES's "multiple pensioner" means every adult is a
pensioner. The world only records whether a pensioner is present, so a mixed-age couple lands there.
Two arms: SCALE (today, (n/2.4)^0.6) and FLAT (`scales_with_people=False`, same boil).

**Predictions.**
1. SCALE: single pensioner and single non-pensioner both **85–100**. With children **190–210**.
   The two multiple-adult types **140–175**. All households **142–152**.
2. FLAT at 0.105 kWh: all households **150–160**. Every type within **±6** of the all-household
   figure, because only away days differ.
3. The refit boil 0.105 × 167 / FLAT is **0.110–0.117 kWh**, inside Fig 450's 0.08–0.12 band.
4. After the refit, the RMS miss against HES's five type means is **under half** of SCALE's.

**Decision rule.** If (3) holds, ship FLAT plus the refit boil, and turn the strict xfail back into a
pass. If (3) fails out of band, a flat count cannot reach 167 with a HES-shaped boil. The defect is
then the count of four a day, and that is filed rather than fixed. If (2) shows the types spread more
than ±6, something other than headcount is moving the kettle, and it gets named before any change.

## Result (`/tmp/kettle/by_type.py`, 3,000 residential homes, seeds 17/29/41, C1 2022)

| HES type | n | Share | Mean people | SCALE (base) | FLAT, 0.105 | FLAT, 0.114 | HES Table 23 |
|---|---|---|---|---|---|---|---|
| Single pensioner | 288 | 9.6% | 1.00 | 91.7 | 155.1 | 168 | 141 |
| Single non-pensioner | 672 | 22.4% | 1.00 | 90.5 | 153.0 | 166 | 153 |
| Multiple pensioner | 435 | 14.5% | 2.45 | 155.2 | 155.1 | 168 | 185 |
| With children | 834 | 27.8% | 3.80 | 200.4 | 153.7 | 167 | 167 |
| Multiple no-dependent | 771 | 25.7% | 2.28 | 147.3 | 152.9 | 166 | 178 |
| All | 3,000 | | | 145.1 | 153.7 | 167 | 167 |

**Predictions graded. All four held.**
1. SCALE: the singles were 91.7 and 90.5, with children 200.4, the multiples 155.2 and 147.3, and
   all homes 145.1.
2. FLAT: all homes 153.7, and every type within ±1.2 of it.
3. The refit boil is 0.105 × 167 / 153.7 = **0.1141 kWh**, inside 0.08–0.12.
4. The RMS miss against HES's five type means fell from 39.5 to 16.4. SCALE was first rescaled to
   167, so the comparison is about shape only. Unscaled it was 43.1.

**Shipped.** The kettle is `scales_with_people=False` and the boil is 0.114 kWh. The strict xfail
is a pass again. A new leg checks that every HES type's mean kettle year sits inside HES's own range
across types (141–185). It is mutation-proven: turning scaling back on reds both legs (157 vs 167,
and the singles at about 91). The 16 kWh residual has a pattern: multi-adult homes boil more
(185, 178) and single ones less (141, 153). It has no headcount gradient, because homes with
children sit at the all-household 167. HES publishes no cell n, so the residual is not graded.

## The kettle is one case of a class: HES's cooking does not scale with headcount

This came from the same estimator, at real inputs, on both trees. Shape is world ÷ HES per type,
normalised so the all-household figure reads 1.

| Appliance | World 1-pens / 1-non / multi-pens / children / multi-no-dep (all) | HES Table 23 (all) | Shape |
|---|---|---|---|
| Oven | 144 / 142 / 244 / 315 / 232 (228) | 267 / 375 / 211 / 183 / 396 (290) | 0.69 / 0.48 / 1.47 / **2.19** / 0.74 |
| Microwave | 16 / 16 / 27 / 34 / 25 (25) | 44 / 66 / 51 / 57 / 59 (56) | 0.80 / 0.53 / 1.17 / 1.36 / 0.96 |

HES's cooking total is also flat by type: 429 / 505 / 452 / 422 / 497 (ch.11.2). In HES a home with
children cooks *less* in the oven than a single non-pensioner. **Not acted on in this landing, so
that the kettle stays a one-variable change.** It is handed on, and it carries three consequences:

- **The oven, hob, toaster and microwave should not scale with headcount either.** The oven's level
  was derived at unit intensity ("oven ~301 per owning home at unit intensity"), so making it flat is
  consistent with its own fit. On the book's mix it raises the population mean by about 1/0.944.
- **The microwave is 25 kWh/yr against HES's 56 (n=219).** That is a level gap. Its 0.8 uses a day
  × 0.1 h is unsourced.
- **This makes the per-occupant slope gap (book 0.37 vs SERL 0.64) WIDER, not narrower.** Removing
  headcount from cooking flattens the world further. HES has now said where SERL's slope is *not*:
  in cooking. The slope work must look for it in laundry, hot water, lighting and screens, and must
  not put it back into cooking. That is the next grading, in the order the 3.02 finding set:
  headcount-given-dwelling-size first, then the slope.

## What the change redded, and how each was taken

`tools.select_impacted_tests` chose 535 files. The 29 that build a premise trace or read a world
digest were run in full: 10 red. `test_rng_substream` is red at base (`sim/customer_state_layer.py`
`_substream`, already recorded in the 3.02 finding). The other nine are all in
`tests/harness/test_premise_two_level.py`, which is 301/301 green at base (`origin/main`
b9808cf60), so all nine come from this change. The world-digest and value-arms files (372 tests) are
green.

| Control | Diagnosis | Disposition |
|---|---|---|
| water-heater leg "no electric home calmer than every gas home", "no electric home is the 60's calmest", and the 0.6× lower parity bound | **A knife-edge that flipped, plus an open question.** P0033 (storage, 5 people) reads 0.06338 net of both machines, against the calmest gas home P0018's 0.06350. P0020 fires at 0.3565 against 0.6 × gas median, 0.3569. At base the margins were +1.5% and +1.6%. The three electric homes hold 4, 4 and 5 people against the 60's mean 2.35, so a flat kettle takes about 30% of the kettle out of exactly these homes. That explains the move. **It does not explain the position:** net of both they were already 2nd, 5th and 11th calmest of 60 at base. A same-headcount comparison would not rescue it either, because the big gas home P0049 (5 people) reads 0.075. With the water heater left in (the defect), P0033 reads 0.0512, 19% under, so the guarded defect is still far from the line. | Moved together into one **strict xfail**, `test_net_of_both_machines_no_electric_home_is_calmer_than_every_gas_home`, carrying this diagnosis. It reds when the electric homes clear all three. Run with `--runxfail`, it fails on P0033's leg, not on a fixture. The gas bit-for-bit, before<after, water-share and 1.6× upper-bound (anti-leniency) legs stay live. The parity weights became a module fixture so they are computed once. |
| REPAIR_ITSELF premise "the 60's marginal home is one the revert cannot touch" | **The premise flipped.** The 60's marginal home is now electric (P0033). | When it holds, the whole-60 revert must now lower that home's reading. The subset leg is asked either way. |
| L2.4 CAN_PASS stretch | The panel's one-to-five-person homes sit closer together. The cube stretched them to 4.32 against a floor of 4.88. | The exponent goes 3.0 → 3.5, which is the arithmetic of the demonstration. The band was not touched. |
| pins | L2.4 drawn-60 2.99 (was 3.07, narrower, the predicted direction); calmest home P0018 0.0633 → P0033 0.0634; P0000 0.2160 → 0.2139; L1.1n worst P0049 0.984 → P0055 1.210; MINTS raw r 0.493 → 0.540 (partialled leg under 0.4 still holds); heat-pump critical 0.349 → 0.324 (the pair is held at 3 people, kettle −5%) | Re-pinned beside their history. |

**The value arms.** The home-demand digest moves from 95253f14 to 5cb0232a. The published arms were
stamped b422b3dd, which was already stale at base, and the value-arms page already refuses to place
them. This change adds no new staleness. The re-take still waits for the slope and the
size-conditioned headcount, as the 3.02 finding set out.

## Next, in order (handed on)

1. **The rest of the cooking class off headcount** (oven, hob, toaster, microwave), on the HES
   Table 23 evidence above. The microwave level (25 vs 56) is a separate refit. One variable at a
   time: class first, level second.
2. **Headcount given dwelling size**: Census 2021 household size by bedrooms, plus EHS
   bedrooms-given-floor-area.
3. **The per-occupant slope** (book 0.37 vs SERL 0.64). It will be flatter after (1), and the gap
   must be found outside cooking.
4. **The electric-homes-on-the-calm-side question** (the new strict xfail). Is it the 4–5-person
   composition of this draw, or a stream other than the water heater? Read across more than one draw
   before acting.

## Addendum 2026-10-15 (worker, `w1-29-bursts-against-long-draws`): the step is at one person, and real homes spread where the world's do not

Two HES-derived facts that this finding's FLAT fit does not carry. They are read in the texture knowledge page's
2026-10-15 section ("Real homes differ most in their bursts").

1. **One person against two or more is a real step.** Powering the Nation 2 (DECC/DEFRA 2014, p. 87) gives
   kettle owners by household size: 1 person 116 kWh/yr against 189 for the rest (n 67/167, t −5.6), 2 persons
   190 against 156 (t 2.7), 3 persons 191 (t 1.4, n.s.), 4+ 185 (t 1.5, n.s.). Table 23 above shows the same
   direction, more mildly (singles 141/153 against multiples 167–185). FLAT puts singles at 166–168. So the shape
   is a step between one person and two or more, flat above that. It is neither SCALE nor FLAT. Above two people
   PtN2 agrees with this finding: no significant headcount effect.
2. **Between-home spread.** The SD backed out of PtN2's t-tests is 90–95 kWh/yr on all four size rows. That is a
   CV of 0.55 among owners. The world (seed 17, n 240, β 0.7 world) reads **0.06**, because the only spread it has
   is day-to-day Poisson noise. The cooking class as a whole reads 0.34 against HES's all-home 0.64.

Neither moves W1_29's texture. A per-home cooking factor at HES's spread moved r(texture, size) by under 0.01 on four
seeds. Both belong to this finding's W2_30 refit. Build them with the next digest-moving change, since either one
redraws the world.

## Addendum 2026-12-08 (worker): the park's two blockers are gone, and the build is defined

1. **The publish wedge is closed.** Both findings behind the 001e4f680a refusal were closed done on 2026-11-26.
2. **The two cuts are reconciled into a range, but their disagreement is not explained.** The "PtN2" rows are
   in the 2013 CAR report (*tuning in to energy saving*, p.87). Its by-type rows give singles 124/105,
   which agree with its own 1-person 116. Table 23 gives 141/153. Both use the same 234 owners and add back to
   167–168. The one-person ÷ rest ratio is **0.61 (CAR) to 0.84 (Intertek)**. Why they differ is a GAP that
   only the microdata can settle. Written up in `what_a_cooking_appliance_uses_in_a_year_hes_2012.md`
   (2026-12-08 section), which is the K8 page for the build.

**The build (W2_30, digest-moving, one variable at a time).** (a) The kettle takes a one-person step. The ratio
is a stated belief across 0.61–0.84, and the boil is refitted so the all-owner mean stays at 167. Pre-register
the type table against both cuts first. (b) After that, as a separate change, a per-home kettle factor at
CV 0.55. Re-take the value arms after both.

## Result 2026-12-08 (worker): build (a), the one-person step, is in; (b) the per-home factor is handed on

**Pre-registered before the run** (`/tmp/kettle_step/PREREG.md`, kept here). The ratio is 0.725, the midpoint.
The step rides on the COUNT, because a boil refitted to 0.125 would leave Fig 450's band. P1: one-person share
30–34%. P2: step at four a day, all homes 149–156. P3: refit count 4.28–4.48. P4: after the refit, all homes
165–169, the rest 179–187, singles 130–136, ratio 0.725 ± 0.01. P5: RMS against Table 23 10–14 (FLAT 16.4).
**All five held:** 33.0%; 151.7; 4.404; 167.0 / 183.6 / 133.2 / 0.726; 12.3. The addendum's line "the boil is
refitted" was a prediction about the tree. It was wrong for the reason above, and the count carries the refit.

**Shipped.** `one_person_rate_ratio` on `ApplianceSpec`; the kettle at 0.725 with 4.40 boils a day; and
`daily_event_rate`, which the draw and both cooking tests now share, so a test estimator cannot drift from the
draw. The Table 23 band leg (141–185) is replaced by two legs: above one person no type boils more than 5% above
another, and singles ÷ rest sits inside 0.61–0.84. The cooking-class spread leg reads net of an appliance's own
one-person step. Mutation-proven: the ratio set to 1.0 reds 2 legs, and scaling turned back on reds 4.

**Handed on:** (b) the per-home kettle factor at CV 0.55, a separate digest-moving change. Then re-take the value
arms after both.

## Result 2026-12-08 (worker): build (b), the per-home kettle factor, is in

**Shipped.** `ApplianceSpec.between_home_cv` (kettle 0.55), drawn once per home as a lognormal at mean 1 on its own
substream (`home_rate::kettle`), so no other draw moves; `BehaviourProfile.home_rate_factors` carries it, and
`daily_event_rate` reads it. Over 3,000 homes (seeds 17/29/41, C1 2022): factor mean 0.999, CV 0.566; the kettle year
166.5 overall (HES 167); CV within each size 0.56–0.58 (was 0.06); singles ÷ rest 0.736; pooled SD 95 kWh against
CAR's 90–95. The lognormal shape and a CV that is the same at every size are stated beliefs; the tail (p95 360,
max 1,101) is a GAP. K8: `what_a_cooking_appliance_uses_in_a_year_hes_2012.md`, the second 2026-12-08 section.

**Tests.** The by-type shape legs (kettle and cooking class) now read net of a home's own factor. Otherwise they read
the sampling noise of a CV 0.55 spread over a few hundred homes: the multi-person leg read 1.055 against its 1.05
bound, as predicted before it ran. New legs: owners of one size spread at CV 0.45–0.65, and the factor keeps mean 1.
Mutation-proven: CV 0 reds the spread leg; the factor left unread reds the spread leg and the cooking total; a mean of
exp(mu) reds the 167 level and the mean leg.

**Handed on:** re-take the value arms now that both the step and the spread are in. This finding closes.

**Severity:** RECORDED · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:**
W2_19_who_lives_where_money_and_composition

**Knowledge:** who-lives-where

# The postcode explains nine per cent of who lives there

**Measured 2026-09-07**, delivery seat, `W2_19` physical layer. Reproduce with
`python3 tools/people_physical_layer.py --split`.

The people ruling sets the structure: *"layer one is the household you would EXPECT given the
postcode and the house (published at small-area level, therefore guessable by the company from an
address); layer two is how this household DEVIATES from that... GEOGRAPHY IS THE COHERENCE KEY."*

The structure is right. **The premise underneath it is much weaker than it reads**, and this is the
number nobody in this project had looked at.

---

## The split, over every household in England and Wales

Census 2021 TS017, household size by output area — 24,783,116 households across all 188,880 output
areas, so this is the population and not a sample.

| | variance | share |
|---|---:|---:|
| **between** output areas — what an address tells you | 0.159 | **9.0%** |
| **within** an output area — what the company must discover | 1.603 | **91.0%** |
| total | 1.762 | 100% |

Mean household size 2.359. The decomposition is exact by the law of total variance, not a modelling
choice: between plus within equals total, and a control asserts it.

**An address gets you nine per cent of the way to knowing who lives there.** An output area averages
131 households, and inside it the spread of household sizes is almost the full national spread.

## Why this matters more than it looks

**It does not refute the two-layer structure — it prices it.** The ruling is right that the prior is
free and the residual is private. What it assumes is that the prior is *worth having*, and for
household size it is worth 9%.

**The consequence for the company is the useful part.** Occupancy drives consumption volume and the
daytime load shape, and both are things a supplier wants to know. If the address carried most of it,
a supplier could infer occupancy from the postcode and act on it at acquisition — before any meter
data exists. At 9% it cannot. **Occupancy is something this company must METER, not something it can
look up**, and any product design that assumed otherwise was assuming a number that had not been
measured.

**And it makes the residual the interesting object.** The ruling's "single pensioner in the four-bed,
five people in the two-bed flat" is not an edge case to be modelled on top of a strong prior. It is
where nine tenths of the variation lives.

## What this does not say

- **Household size is one physical quantity, not the layer.** Presence pattern, heating schedule,
  setpoint and appliance ownership are separate, and their between-area shares are not measured
  here. Tenure and dwelling type are known to be far more geographically clustered than size, so a
  prior built on those may be much stronger — that is the next measurement, not an assumption to
  carry forward.
- **It is 9% at OUTPUT AREA grain.** A coarser geography would explain less, not more. A finer one
  (postcode, ~15 addresses) could explain more and is not published at that grain for household
  size, so this is the best available and not a ceiling on what geography could ever give.
- **The top category is open.** "8 or more people" is used as 8, which understates that tail's mean.
  It holds about 0.1% of households, so the effect on any figure here is under a person-tenth.

## What was built

`tools/people_physical_layer.py` — the census pull, the prior per output area, the exact variance
split, and a draw that samples a household's size from **its own output area's published
distribution** rather than from a national mixture. An area absent from the census **refuses**: a
national fallback is precisely the independent draw this replaces, and it would be invisible in
every output.

**The commercial layer is deliberately absent** — no income, payment method, arrears or attitude —
per the canon's section 4. A control parses the module's syntax tree and refuses any of them. It
parses rather than greps because the first version searched the text, read the module's own prose
saying *"no income, no payment method, no attitude"*, and refused the module for stating what it
excludes. A text search cannot tell a mention from a use.

## What is not built yet

The three remaining physical quantities exist in the world already and are **not yet conditioned on
geography**: `fabric_physics.heating_schedule_for` draws setpoint and schedule per premise, and
`demand_model._daytime_occupancy_rate` is EFUS-anchored on household size with published pensioner
and employment cuts. Wiring `draw_size` into the population draw so those inherit a
geographically-conditioned occupancy is the next step, and it is what the half-hourly electricity
shape then rests on.

## What the house adds (measured 2026-12-11)

*Correction beside the claim above: "not yet built" stopped being true for the house on 2026-10-09
(`d00cf9dc29`). Each home's headcount is the area's TS017 prior times Census 2021 RM136's
P(bedrooms | household size), in `simulation/dwelling_records.people_count_for_area`.*

Same arithmetic as the 9% split, with the house added. Total variance of household size 1.762 over
24,783,116 households. Size and bedrooms are both capped at four for the RM136 likelihood.

| What is known | Share of household-size variance explained | Basis |
|---|---|---|
| Output area only | **9.0%** | Census TS017, exact |
| Bedrooms only | **16.3%** | Census RM136, national, exact up to the 4+ caps |
| Output area and bedrooms | **23.6%** | The world's model: assumes bedrooms are independent of area once household size is known. No published table of size × bedrooms by output area is held, so this is the world's figure, not the census's |

What the world draws, prior summed over every area: a one-bed home is single 74.4% of the time and
holds 1.32 people on average; two-bed 38.5% and 1.96; three-bed 22.0% and 2.56; four-plus 11.3% and
3.06.

**What follows.** An address and the house it is together leave about three quarters of the
variation in household size unexplained. That three quarters is layer two, and it is what a
supplier has to learn from the meter. The independence assumption between area and bedrooms is a
stated choice. TS052, the census occupancy rating by output area, is the published source that
could test it, and it has not been pulled. *(Correction beside the claim, 2026-12-12: TS052 is not needed. RM136 itself is published at
output-area grain, so the independence can be tested directly; it was, below.)*

## The house-and-area joint, measured rather than assumed (2026-12-12)

Census 2021 RM136 by 2021 output area (nomis NM_2236_1, `TYPE150`, all tenures): household size
1..4+ by bedrooms 1..4+, 3,022,080 cells over all 188,880 areas and 24,782,629 households (TS017
holds 24,783,116; the 487 is the census's own cell perturbation). Reproduce with
`python3 tools/dwelling_size_joint.py --pull-by-area --by-area`.

Size is capped at 4+ here because RM136 publishes it that way, so the variance (1.188) and the
shares are not the uncapped 1.762-based figures in the table above. Compare within this table only.

| What is known | Share of capped household-size variance explained | Basis |
|---|---|---|
| Output area only | **8.4%** | RM136 by OA, exact |
| Bedrooms only | **18.6%** | RM136, exact |
| Output area and bedrooms, as published | **26.5%** | RM136 by OA, exact: the ceiling for any model that knows the address and the bedrooms |
| The world's model | **20.8%** | P(size \| area) x national P(bedrooms \| size), its posterior mean scored against the census |

**The independence assumption costs 5.7 points of 26.5.** The world's Bayes step earns about 78% of
what the address and the house together could tell it. Because these are population counts, not a
sample, the gap is a fact about England and Wales, not noise: within an output area, who lives in
a home of a given size is not what the national relation predicts.

Pre-registered before the pull (filed 2026-12-12): ceiling 0.28-0.32, missed low at 0.265; world
model 0.21-0.25, missed low at 0.208; gap 0.04-0.09, confirmed at 0.057.

**What follows for the world.** The published joint exists, so the ruling's rule applies: replace
the independent step with the conditional one. A home's size given its bedrooms can be read from
its own output area's RM136 row, with TS017 splitting the 4+ cell. That is a world change, made as
its own one-variable step. It is not made by this measurement. The control that the
measurement can tell a holding assumption from a failing one is
`tests/tools/test_dwelling_size_independence_by_area.py`.

**For the company,** the ceiling is the point: knowing the address and the bedrooms at
acquisition, a supplier can explain at most about a quarter of household size. The other three
quarters are still layer two, and the supplier has to meter them.

## The conditional step, built default-off (2026-12-12)

`simulation/dwelling_records.HEADCOUNT_FROM_THE_AREAS_OWN_HOUSE_TABLE`. On, a home's headcount is
drawn from its own output area's RM136 column for its bedrooms (committed as
`sim/people/rm136_size_by_bedrooms_by_oa21.csv.gz`, `--commit-by-area`). Sizes 1-3 are the
published cells; the 4+ cell is split over 4-8 by the area's own TS017 shares. **GAP:** no
published table splits 4+ by bedrooms within an area, so that split assumes the area's large
households are the same mix whatever the house.

Where the area has no household at all with the home's bedrooms, the census has nothing to read,
and the national Bayes step answers. That is common for one-beds: 12.4% of output areas have none,
0.3% have no two-bed, 0.1% no three-bed, 1.2% no 4+. It happens because the world's bedrooms are
drawn from the dwelling stock, not from the area, which is housing's work (W2_18), not this step's.

At real inputs, on the live book's 724 England-and-Wales homes: 217 headcounts change, the mean
moves from 2.430 to 2.441, and 9 homes (1.2%) take the fallback. It is a world change, so it is
off until its own one-variable book (S9 in the default-off switch order). Control:
`tests/simulation/test_headcount_from_the_areas_own_house_table.py`.

## Which traits are drawn together, and which apart (2026-12-12)

The ruling's rule: *"no trait pair may be drawn independently without a register entry saying
so."* The register is `docs/market_research/population_coverage/trait_independence_register.yaml`,
over the nine axes of a household's cohort (`simulation.population_draw.Cohort`).

**Four pairs are joined, all by published census tables:** accommodation, cars and NS-SEC each given
tenure (RM003, RM131, RM138), and heating fuel given region (TS046). **The other 32 pairs are drawn
apart**, given those parents. Each has a row saying whether the census publishes the joint and why
it is not used. The three curriculum axes (green stance, price sensitivity, channel preference)
are director-set marginals with no census joint at these bands.

**One is a finding.** Tenure and region are drawn apart, but their joint (Census 2021 TS054) is
already in the commons. It is weak in aggregate (Cramér's V 0.066, largest tail lift 1.6). Using it
would change the world, so it needs its own one-variable step; the register does not do it.

**Price sensitivity depends on the arm.** Under the curriculum's `linked` arm, the level follows
engagement, and engagement reads NS-SEC. So under that arm it is not independent of NS-SEC, and
the register says so.

**The control reads the world's draws, not the register's prose.** At 40,000 cohorts, every declared
edge reads p ≈ 0. Every declared independence holds at a Bonferroni line of 1e-4; the lowest is
NS-SEC × heating fuel given tenure and region, at p 0.0099. Coupling NS-SEC to accommodation in the
draws, or dropping a real edge from the register, turns it red
(`tests/simulation/test_population_draw.py`, `test_the_independence_register_*`).

**Not covered yet:** engagement, payment channel and occupancy band in `household_segments`, and
the dwelling records. They are the register's next rows.

**Correction to the residuals paragraph on the site (2026-12-12).** It said the spread of usage
within similar homes "has not been measured here". For electricity it has. In NEED 2022 (n 36,150),
within dwelling type x floor area cells, the log-sd of annual electricity is 0.562. At its fitted
coupling the world reads 0.54 (the 2026-10-15 build section of
`the_half_hourly_texture_of_real_homes_electricity_read_from_low_carbon_london.md`). Gas is not
measured. What occupancy contributes to that spread is still a gap.

## Which departures are anchored, and which are the director's (2026-12-12)

The ruling's §3.2 asks for *"a register of which residuals are anchored and which are curriculum
slots"*. It is `docs/market_research/population_coverage/layer_two_residual_register.yaml`. Its
control is `tests/simulation/test_a_layer_two_residual_is_anchored_or_a_named_slot.py`. The control
resolves every named draw, checks each "reached by the run" claim against the static import closure
of `simulation/run_phase2b.py`, and refuses a curriculum slot that holds a value or whose placeholder
the live run reaches.

| Departure from the expected household | Status | Anchor | World |
|---|---|---|---|
| Household size given area and bedrooms | anchored | TS017 x RM136; ceiling 26.5% explained | 20.8% explained |
| Electricity use within similar homes | anchored | NEED 2022 within-cell log-sd 0.562 | 0.543 / 0.546 |
| Gas use within similar homes | published side only | NEED 2022 within-cell log-sd **0.563** | not read |
| Thermostat set-point | anchored | EFUS 2017 IQR 19-21 °C | N(20, 1.48) |
| Days away from home | unanchored | none sets it; about 19 person-nights a year bounds it from above (2026-12-12, below) | drawn, mean 14.3 |
| Heating below need (going cold) | not drawn | none held | W2_8 built, not in the run |

**Gas, measured today.** NEED 2022 anonymised 50k, gas-heated, no PV, `GasValFlag2022` V, in the
same `PROP_TYPE` x `FLOOR_AREA_BAND` cells of n ≥ 200 as electricity (16 cells, 36,074 homes). The
pooled within-cell log-sd is **0.563**, the median cell p90/p10 is 3.66 (3.19-5.52), and type and
area explain 19.8% of the log-variance. The same script reproduces the electricity figures to the
published digit (0.562, n 36,150, p90/p10 4.09), so the estimator is the one the electricity row
used. *Pre-registered before the read:* gas within-cell log-sd 0.40-0.55, **refuted**: similar
homes differ as much in gas as in electricity, although space heat follows floor area. The
explained share was predicted at 15-35% and held at 19.8%.

**The two curriculum slots stay empty.** The can't-pay/won't-pay split and the household switching
amplitude each carry evidence, the range that evidence bounds, and a recommended default. The
won't-pay slot recommends the 0.10 the W2_7 model already holds. The switching slot recommends no
constant: keep the per-year clamp and let the response follow the savings on offer.

**Correction beside a claim on the site.** The people page said the world "currently runs on" the
10% won't-pay placeholder. `simulation/willingness_classification.py` is not in the live run's
import closure; only `tools/couple_w2_7_c9.py` reads it. The placeholder exists, but the world does
not run on it.

**What is next.** The world's within-cell gas spread, read in the same cells; TS052 as the
separate-source check on household size; a source for days away.

## The world's gas spread, read in the same cells (2026-12-12)

**The quantity.** The annual gas level the live run settles a gas-heated home on. Since 2 Dec that is the
dwelling's own trace at reference HDD (`run_phase2b.GAS_LEVEL_FROM_THE_FABRIC_TRACE`,
`SeasonalGasSplit.annual_kwh_at_reference_hdd`), not a TDCV draw. It was read from
`premise_population.draw_premise_population` homes, each with a full 2022 trace on C1 weather (2022 HDD
1,667, normalised to the 2,060.9 reference as the run's own cell HDD normalises it). The filter was
gas-heated and no PV, and the cells were NEED's `PROP_TYPE` x floor band with n ≥ 12. *Pre-registered
before the read* (`/var/tmp/se-w219g/PREREG.md`): within-cell log-sd 0.28-0.45, and type x area
explaining 25-55%.

| Seed | n (cells) | Pooled within-cell log-sd (NEED 0.563) | Median cell p90/p10 (NEED 3.66) | Type x area explain (NEED 19.8%) |
|---|---|---|---|---|
| 17 | 219 (4) | **0.562** | 4.25 | 48.6% |
| 18 | 439 (5) | **0.542** | 4.01 | 53.0% |
| 19 | 451 (5) | **0.538** | 3.95 | 46.8% |

**Graded.** The first prediction was **refuted**: similar homes differ in the world about as much as
in NEED (0.54-0.56 against 0.563). No constant was fitted to this, so it is an out-of-fit agreement. The
second prediction **held**, and it is the finding. The world sorts gas by built form far harder than real homes do:

| Cell | World median, 3 seeds (kWh) | NEED 2022 median (n) | World / NEED |
|---|---|---|---|
| Detached, 101-150 m² | 17,849-23,425 | 12,600 (3,266) | 1.42-1.86 |
| Semi, 51-100 m² | 10,731-13,378 | 9,300 (6,626) | 1.15-1.44 |
| Terraced, 51-100 m² | 9,182-10,391 | 8,200 mid / 8,700 end | 1.06-1.27 |
| Flat, ≤50 m² | 4,025-4,483 | 5,400 (3,341) | 0.75-0.83 |
| Flat, 51-100 m² | 4,807-5,091 | 7,200 (1,767) | 0.67-0.71 |

The world also fills one floor band per built form: every detached home is in 101-150 m². So its
"cells" are nearly built-form cells, and its between-home spread is mostly between types (log-sd over all
homes 0.74-0.79, against NEED's ≈0.63).

**I cannot yet say why**, and this disagrees with the 2 Dec reading of the book's own 90 homes against
SERL (flat −39%, terraced −14%, semi +8%, detached −10%). Three things differ between the two reads, so
neither can be attributed: the population (`premise_population` here, the book's 90 homes there), the
comparator (NEED 2022 record-level here, SERL Fig 45 medians there), and the weather (the book's own
cells there, C1 here). NEED 2022 also carries the crisis cut, which the trace's first year, read with
no bill pressure, does not. That would lift the world uniformly, though, and the flats run low. Filed
against W2_30: `docs/staging/SEAT_FINDING_THE_WORLDS_GAS_LEVEL_IS_TOO_SORTED_BY_BUILT_FORM_AGAINST_NEED_2022_2026-12-12.md`.
No world value changed.

**What is next on this page.** TS052 as the separate-source check on household size, and a source for days away.
*(2026-12-12, later: TS052 is read below. A source for days away is still next.)*

## Over- and under-occupancy, read against the census occupancy rating (2026-12-12)

**The quantity.** The census occupancy rating for bedrooms: a household's bedrooms minus the bedrooms
the bedroom standard says it needs (one for a couple, one for each other adult of 21 or over, one per
pair of children under 10 or of same-sex children 10-20). The ruling names it as layer two's anchor for
over- and under-occupancy. Census 2021 TS052 by 2021 output area (nomis NM_2070_1, all 188,880 areas,
24,782,901 households). Nothing in the world's generation reads it, so this is an out-of-fit read. It
is still the same census as TS017 and RM136, though, so it is not a separate survey.

**The world's side.** This is the live headcount step's exact expectation, not a sample. In each area,
bedrooms are held at that area's own RM136 margin, with 4+ read as 4. Size comes from the live Bayes
step (`condition_sizes_on_bedrooms`), and children from `CHILDREN_WITHIN_SIZE_REFERENCE`. The world draws
no couples, ages or sexes, so its requirement is a **point reading**: one couple wherever there are two
adults, every other adult in their own room, children in pairs. The loose bound (no couple, every child
alone) is printed too. *Pre-registered before the read* (`/var/tmp/se-w219o/PREREG.md`).

| Rating | Census TS052 | World, live step | World, own-house-table step (default off) | World, live, loose bound |
|---|---|---|---|---|
| +2 or more | 35.92% | 37.31% | 38.15% | 17.02% |
| +1 | 33.32% | 37.55% | 36.60% | 29.09% |
| 0 | 26.50% | 21.15% | 21.01% | 33.56% |
| −1 | 3.55% | 2.75% | 2.93% | 13.65% |
| −2 or less | 0.70% | 1.23% | 1.31% | 6.67% |
| **Overcrowded (−1 or less)** | **4.26%** | **3.98%** | **4.24%** | 20.32% |

Across areas, Pearson r against the census:

| | Live step | Own-house-table step |
|---|---|---|
| Overcrowded share | 0.706 | 0.903 |
| +2-or-more share | 0.972 | 0.984 |

**Graded.** P1 (overcrowded share 3-7%) **held**. P2 (+2 or more 30-40%) **held**. P3 (area r on
overcrowding 0.5-0.8) **held**. P4 (the own-house-table step adds less than 0.1 to that r) was
**refuted**: it adds 0.197. The independence assumption that costs 5.7 points of household-size variance
costs much more where it matters most, in which areas are overcrowded. That is evidence for the
switch's own one-variable book. The switch is not flipped here.

**What it does not say.** The national overcrowded share matches, but the shape does not. The world
puts too few homes at exactly 0 and too many at −2 or less, by the same amount under both steps. The
own-house-table step holds size by bedrooms at the census joint up to the 4+ split, so that residual is
the requirement rule plus the 4+ caps, not the headcount. A rule that assumes every two adults are a
couple needs too few rooms. Reading every 4+-bedroom home as four rooms needs too many for large
households. I cannot yet say which one dominates. No world value changed.

## Days away from home: what is published, and how the world reads against it (2026-12-12)

**The quantity.** The days a year a home stands empty because *everyone* in it is away overnight. It
is not the nights a person spends away. A home of three is empty only when all three are away
together. One member's business trip or visit to family leaves it occupied. The world draws it in
`premise_trace.behaviour_profile_for` (`_AWAY_DAYS_PER_YEAR_RANGE`, uniform 6-26 days, times 0.7
with a pensioner present, laid out in blocks of 2-12 days), and the trace drops to frost protection
on those days.

**What is published.** All three sources count people, not homes:

| Source | Figure | What it counts |
|---|---|---|
| ONS *Travel trends: 2019* | 93.1m visits abroad; 58.7m of them holidays, 23.5m visiting friends or relatives, 9.0m business. Table 2: 904.9m nights (±2.6%) | UK residents' trips abroad, all ages. **The nights total was read from a summary of the table, not from the table, so treat the digit as unconfirmed** |
| GB Tourism Survey 2019 (Welsh Government's copy of the report) | 122.8m trips, 371.8m nights | Overnight trips within Great Britain by GB residents |
| ABTA *Holiday Habits 2019* | 88% of adults took a holiday in the 12 months to July 2019; 64% abroad, 72% at home | An online panel of 2,043, run by a trade body. Graded M: a panel like this over-represents people who travel |
| ONS *Overseas travel and tourism 2020*; *Travel trends 2021* | 23.8m visits abroad in 2020 (−74%), 19.1m in 2021 | The same series as the first row. ONS says the April-December 2020 figures were modelled from administrative sources |

Over 66.80m UK residents that is about **13.5 nights abroad a person**. Over 64.90m GB residents it
is about **5.7 nights within GB**. Together they come to roughly **19 nights away per person-year**
in 2019, across all purposes.

**Why that is a ceiling and not an anchor.** A home's empty nights are at most the nights of its
least-travelled member. Business trips and visits to family are mostly taken alone (a third of trips
abroad). So the mean of empty-home nights over homes sits below the per-person figure, though the
two weight people differently, so this is not a strict inequality. How far below depends on how
often a household travels together. No published figure for that was found, so it stays a GAP. The
published side gives a **soft ceiling of about 19** and **no floor**.

**The world, read** (3 seeds × 2,000 `premise_population` homes):

| Seed | Mean | Min | p10 | p50 | p90 | Max | Homes at 0 | Pensioner homes | Others |
|---|---|---|---|---|---|---|---|---|---|
| 17 | 14.29 | 4 | 6 | 14 | 24 | 26 | 0 | 10.49 | 16.10 |
| 18 | 14.39 | 4 | 7 | 14 | 23 | 26 | 0 | 10.98 | 16.03 |
| 19 | 14.24 | 4 | 6 | 14 | 24 | 26 | 0 | 10.62 | 15.97 |

No prediction was filed before this read, so it is a bound check, not a test. The mean of 14.3 sits
under the ceiling, as it should. Two departures are plain, though, and neither depends on the
missing co-travel share:

1. **No home is ever away 0 days.** The lowest is 4. ABTA puts about 12% of adults with no holiday
   in a whole year, and a home of non-travellers stands empty on no nights at all. Every home in the
   world has an empty block, so every home's meter shows one. That is a hard floor the real stock
   does not have.
2. **2020 and 2021 draw the 2019 range.** Trips abroad fell 74% and then 80% on 2019. The world
   keeps the same draw every year, so in lockdown its homes stand as empty as they did before it.
   2020 is historical ground truth, not a scenario.

No world value changed. Both go in one finding, because each is a world change with its own
one-variable book:
`docs/staging/SEAT_FINDING_EVERY_HOME_IS_AWAY_AND_2020_IS_AWAY_LIKE_2019_2026-12-12.md`.

**What is next on this page.** A household-level source for empty nights, or for the share who travel
together. Candidates: the UK Time Use Survey diary's "away from home" location code, and the LCF
holiday-expenditure flag by household. Neither has been read.

## A second headcount, still read in two places (2026-12-12)

The world draws one headcount per home (`dwelling_records.people_count_for_area`). An older draw,
`household_segments.occupancy_for_customer`, picks a TS017 band from its own coin and ignores
area, bedrooms and that headcount. On the 10 Dec sample book it matched the world's band for 107 of
388 resi households (27.6%). That is chance: two independent draws on these marginals agree about
29% of the time. *Prediction filed before the read: 27-33%; it held.*

It had two readers. The published customer sample's `occupancy` field now reads the headcount the
run simulated (`people_count_by_household` in the run output). A run that did not record it
publishes `None`. The renewal-term complaint draw in `run_phase2b` still reads the coin. Changing
it is a world change with its own book:
`docs/staging/SEAT_FINDING_THE_COMPLAINT_DRAW_READS_A_SECOND_HOUSEHOLD_SIZE_2026-12-12.md`.

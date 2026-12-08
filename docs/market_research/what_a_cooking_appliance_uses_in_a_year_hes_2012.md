# What a cooking appliance uses in a year: HES 2012 per-appliance figures

**Knowledge:** none -- this is the per-appliance cooking energy read the seasonal-swing finding names as its next step. It anchors a SIM fidelity build, and no knowledge page covers household appliance energy yet.

## Sources

- Household Electricity Survey (Intertek Report R66141, Final Report Issue 4), DEFRA/DECC/EST,
  dated May 2012. https://assets.publishing.service.gov.uk/media/5a7c2fd940f0b67d0b11f6df/10043_R66141HouseholdElectricitySurveyFinalReportissue4.pdf
  (cached `/tmp/hes.pdf`, title-page confirms "Intertek Report R66141"; read via `pdftotext -layout`).
  Date read: 2026-10-08.
- EFUS 2011 Report 9: "Domestic appliances, cooking & cooling equipment", BRE for DECC, Dec 2013,
  BRE report 288143 (cached `/tmp/efus9.txt`). Date read: 2026-10-08.
- Checked and found no cooking content in: EFUS 2017 "Heating patterns and occupancy" (BEIS 2021,
  `/tmp/efus17.pdf`) and English Housing Survey Energy Report 2017-18 (`/tmp/ehs1718.txt`).

## 1. Per-appliance annual kWh per owning household (HES, Table 14 p.244 = Table 23 "All households" row, p.326-327)

| Appliance | Mean kWh/year | n monitored (Table 15, p.245) |
|---|---|---|
| Oven | 290 | 53 |
| Cooker (electric cook top) | 317 | 158 |
| Electric hob | 226 | 11 per Table 15; chapter 11.7 text (p.317) says "only ten hobs" — unreconciled |
| Microwave oven | 56 | 219 |
| Electric kettle | 167 | 243 |
| Toaster | 21.9 | 68 per Table 15; Appendix VI toaster page (p.482) says 65 — unreconciled |

No median is published for any cooking appliance; charts and tables give only the mean ("Average").

**Cooking total per household** (oven+cooker+hob+microwave+kettle+fryer+toaster summed, ch.11.1
p.300): all-household average **460 kWh/year**, range **429-505 kWh/year** across five household
types (ch.11.2 p.301): single pensioner 429, single non-pensioner 505, multiple pensioner 452,
household with children 422, multiple person/no dependent children 497 (Figs 414-418, pp.301-303).

**Table 23 (p.326-327), kWh/year by household type:**

| Household type | Oven | Cooker | Hob | Microwave | Kettle |
|---|---|---|---|---|---|
| Single pensioner (65+) | 267 | 300 | 177 | 44 | 141 |
| Single non-pensioner | 375 | 344 | n/a | 66 | 153 |
| Multiple pensioner | 211 | 326 | 148 | 51 | 185 |
| Household with children | 183 | 313 | 259 | 57 | 167 |
| Multiple person, no dependent children | 396 | 309 | 243 | 59 | 178 |
| All households | 290 | 317 | 226 | 56 | 167 |

The report warns (p.326) some household-type x appliance cells have very few households; it gives
no cell-level n, only the appliance-level n in Table 15.

**No gas-vs-electric cooking split is published for these kWh figures.** Chapter 11.6 (p.313) says
cookers "known to have a gas cook top are not analysed in this chapter" — the oven/cooker/hob
figures are for the electric-cooking subsample, but no parallel figure or count is given for the
excluded gas-cooking households.

**Other cooking appliances (Table 24 p.327 / Appendix VI pp.470-483), mean kWh/year (n):**
Fryer 52.0 (4), food steamer 52.7 (2), coffee machine 31.8 (12), bottle warmer 27.2 (1), bread maker
23.6 (12), toaster 21.9 (65), grill 12.8 (5), extractor hood 11.7 (39), yoghurt maker 8.0 (1), food
mixer 0.5 (4). Appendix VI's own index (p.471) lists "Hob" among the small appliances to profile,
but no Hob entry actually appears between Grill and Toaster — the only hob figures in the report
are from chapter 11.7, not Appendix VI.

## 2. Per-use energy and uses per day/week

No mean kWh-per-use is published for any cooking appliance. The only per-use data is a
distribution for the kettle (ch.11.9.1, p.325-326), not a mean: "98% of cycles consume fewer than
0.2 kWh and 65% fewer than 0.1 kWh" (Fig 450); for max power per cycle, "1% of the cycles have a
maximum power greater than 3 kW, 40% greater than 2 kW and 80% greater than 1 kW" (Fig 451).
Not published: any kWh/cycle mean, or uses-per-day/week, for oven, hob, kettle, microwave or
toaster (contrast the dishwasher, which gets an explicit cycles/year figure in Tables 21-22 that
cooking appliances do not).

## 3. Cooking contribution to the evening peak (W, ~18:00-19:00)

Not published as a number. Ch.11.4 (p.304) states only that the combined cooking load's "main peak
for both types of day was found in the evening between 17:00 and 19:00"; ch.11.5/11.7 (pp.311, 317)
say the oven and hob are "mainly used in the evening between 17:00 and 18:00." These are
qualitative statements attached to load-curve charts (Figs 420-429 cooking total, 432-433 oven,
440-441 hob) with no printed numeric labels at specific hours. I have not read a wattage off a
chart image, since that would be estimation.

## 4. Sample size

**251 households in England**; 1 gave insufficient data, leaving **250** usable (pp.1136, 2028,
3553). Of the 251, **26 were monitored for a full calendar year**; the rest for **one month only**
(p.1161; repeated p.300, ch.11.1). The 26 one-year households produced the seasonal correction
curve (Fig 413) used to annualise the one-month households' cooking consumption. Per-appliance
monitored counts (not household counts) are in Table 15 (p.245), given in section 1 above.

## 5. EFUS/EHS: gas cooking conditional on gas central heating

**NOT FOUND.** EFUS 2011 Report 9 gives only unconditional national figures: Table 13 (p.15) —
95.4% of households own an oven, 93.3% a hob (n=2,503/2,448); Table 15 (p.17) — of households
with an oven, 68.7% electric vs 29.3% gas; of households with a hob, 37.9% electric vs 61.2% gas.
No table in that report cross-tabulates cooking fuel against heating fuel. EFUS 2017 "Heating
patterns and occupancy" (searched for "electric oven/hob", "gas hob/cooker", "cooking fuel" — zero
matches) covers heating only, not appliances. EHS Energy Report 2017-18 (same search terms, zero
matches) covers EPCs, tariffs and gas-grid access, not cooking fuel. I did not locate, and have not
inferred, a published share of gas-centrally-heated English homes cooking with electricity.

## What is not established

- Per-use (per oven-use, per kettle-boil) mean kWh; uses-per-day/week — for any appliance.
- A numeric evening-peak wattage for cooking, oven or hob — only qualitative time windows.
- Gas-cooking-household kWh or appliance counts (chapter 11 excludes them, never quantifies them).
- Cell-level n for Table 23's household-type x appliance breakdown.
- A published cross-tab of cooking fuel conditional on heating fuel, in any of the three sources
  checked.
- Two small internal HES inconsistencies, unresolved in the source itself: hob n = 10 vs 11;
  toaster n = 65 vs 68.

## Against the world (seat, 2026-10-08)

The catalogue in `simulation/premise_trace.py` implies, per owning home at unit intensity, oven
~301, hob ~161 and kettle ~204 kWh/yr (seasonal-swing finding, 2026-10-08). Against HES: the oven is
on it (290), the hob is BELOW it (226, n=11), and the kettle is 22% ABOVE it (167, n=243). Per-use
energy therefore cannot be most of the world's remaining 0.21 kWh/h evening excess. The kettle is
the only clear overstatement, and the hob reads the other way.

The lead this opens is **timing, not level**. HES places oven and hob use mainly at 17:00–18:00, and
all cooking at 17:00–19:00. The world's cooking windows start at half-hours 32–42 and 33–43, shifted
by each home's routine. Its peak is at 20:00, against SERL's 18:30. A peak that is too late and too
tall is what a too-narrow, too-late start window produces: every home's evening meal lands in the
same few half-hours. That is a hypothesis, and nothing here measures it.

**Measured, 2026-10-08 (later).** Measured over the drawn population, the kettle was 223 kWh/yr per
owner, not the 204 at unit intensity given above. The boil is now 0.105 kWh
(`_KETTLE_KWH_PER_BOIL`), which reads back at 167. The timing lead was tested and refuted. Moving the
oven and hob 90 minutes earlier takes 0.018 kWh/h off the peak. With no cooking at all the peak is at
20:30. See the seasonal-swing finding in `docs/staging/`.

**By household type, 2026-10-09.** Table 23 shows no headcount gradient in cooking. The kettle reads
141–185 by type, and a multiple-pensioner home boils more than one with children. The oven reads
183 in a home with children and 375 for a single non-pensioner. The world scaled every appliance by
(n/2.4)^0.6, so it gave a one-person home a 91 kWh kettle and a home with children 200. The kettle
no longer scales, and its boil is refitted to 0.114 kWh. See
`docs/staging/SEAT_FINDING_THE_KETTLE_DOES_NOT_SCALE_WITH_HEADCOUNT_IN_HES_2026-10-09.md`. Later the
same day the oven, hob, toaster and microwave stopped scaling too, with no per-use energy refitted.
Flat, the oven reads 242 against HES's 290 x 0.80 = 232. The microwave's level (26 vs 56) is
unsourced and still open. See
`docs/staging/SEAT_FINDING_THE_COOKING_CLASS_DOES_NOT_SCALE_WITH_HEADCOUNT_IN_HES_2026-10-09.md`.

**The microwave level, 2026-10-09 (later).** HES gives the microwave only as a level: 56 kWh/yr
per owner, §11.8. It is not in Appendix VI, and HES publishes no uses a day and no energy per use.
At the world's 0.9 kW, 56 kWh is about 62 h of use a year. The world gave 29. DOE's US microwave
TSD (ch.7, survey-scaled, not metered) gives 71. So the gap is time in use, not power.
`_MICROWAVE_USES_PER_DAY` takes it (0.8 -> 1.70), and the six-minute use is held. **Not
established:** how time in use splits into uses a day and minutes a use. The world also gives every
home a microwave, where EFUS 2017 has 89.7%. See
`docs/staging/SEAT_FINDING_THE_MICROWAVE_LEVEL_IS_TIME_IN_USE_AGAINST_HES_56_2026-10-09.md`.

**Microwave ownership, 2026-10-09 (later still).** `owned_stock` now draws the microwave at EFUS
2017's 89.7%, flat by size. EFUS 2017 says microwave ownership "did not vary by household
characteristics". The 2011 Table 14 row by persons (80-87%) is inside its own sampling error, so it
is not used. The world's mean falls from 56 to 50.5 kWh/yr, and an owner's year stays at 56. See
`docs/staging/SEAT_FINDING_A_HOME_OWNS_A_MICROWAVE_AT_EFUS_2017_NOT_ALWAYS_2026-10-09.md`.

**The one-person kettle step, two HES cuts reconciled into a range, 2026-12-08.** The step that the
2026-10-15 addendum to the kettle finding asked for had two published sizes. Both come from the same 234 kettle
owners in the same five household types (Intertek Table 8: 34/35/29/78/74 homes):

| Source | One person | Rest | One ÷ rest |
|---|---|---|---|
| CAR/Loughborough/Element, *Electrical appliances at home: tuning in to energy saving* (DECC/DEFRA, Nov 2013), p.87, by size | 116 (n 67) | 189 (n 167) | **0.61** (t −5.6) |
| Same report, p.87, by type: single pensioner 124 (33), single non-pensioner 105 (33) | 114.5 | 189 | 0.61 |
| Intertek R66141 Table 23 (above), single types 141/153, weighted by the CAR type n's | 147 | 174.5 | **0.84** |

Each source is internally consistent. CAR's type rows re-add to 168 and Table 23's re-add to 167, so neither
row is a typo. The CAR report says it seasonally adjusted each one-month home with a fitted "electric
cooking" curve built from the 26 year-long homes (pp.8–9). Table 23's annualisation is not described in
the pages read, and Intertek warns (p.326) that type × appliance cells "can vary considerably". Season
cannot close the gap by sampling alone. The kettle's seasonal range is 32% of its mean (CAR p.146), so a home's
month factor has an SD of about 0.11, and over 33 homes that is a standard error of about 2%, not 25%.
**GAP: why the two cuts differ.** It can only be settled from the HES microdata (UK Data Service, read
off-repo under W11).

**What is established, and what the world should carry.** The sign is established: one-person homes boil less
in both cuts. Above two people neither shows a significant headcount effect (CAR: 3 persons t 1.4, 4+ t 1.5).
Two persons run high in CAR (190 against 156, t 2.7), and Table 23 does not cut by size. The size is a
stated belief with a range: **one-person ÷ two-or-more = 0.61–0.84**. Today's FLAT world gives 1.0
(singles 166–168), so it sits above both cuts. The source note: the t-test tables that the texture page's
2026-10-15 section credits to "Powering the Nation 2 (2014), pp. 79–87" are in the 2013 CAR report. PtN2 is
its 33-page summary, and it carries none of them. That page is corrected beside the claim.
Read from `assets.publishing.service.gov.uk/media/5a7c2e05ed915d7d70d1d17a/electricity_survey_2_tuning_in_to_energy_saving.pdf`
and `.../5a7ebc67e5274a2e87db192b/Powering_the_Nation_2_260614.pdf`, 2026-12-08.

**Built, 2026-12-08: the world's kettle takes the one-person step at the midpoint, 0.725.** The design choices,
and why. (1) The point is the midpoint of 0.61–0.84, because the GAP above gives no reason to prefer either cut.
Against Table 23's five type means the RMS miss is 7.0 at 0.84, 12.3 at 0.725 and 23.2 at 0.61, which only
restates that Table 23 is one of the two cuts. (2) The step rides on the count, not the boil. Fig 450 bounds the
boil (0.08–0.12) and nothing publishes the count. Carrying the step in the boil would have pushed it to
0.114 ÷ 0.912 = 0.125, outside that band. (3) The count of a two-or-more home is refitted from 4.0 to 4.40, so
the all-owner year stays at 167. Pre-registered and graded over 3,000 drawn homes (seeds 17/29/41, C1 2022):
33.0% are one-person; with the step at four a day the mean is 151.7; after the refit, singles read 133 and the
rest 184 (ratio 0.726), and all homes read 167.0. Code: `_KETTLE_ONE_PERSON_RATIO` and `daily_event_rate` in
`simulation/premise_trace.py`. Still to build, as a separate change: a per-home kettle factor at CV 0.55.

**Built, 2026-12-08: homes of one size boil differently, at CV 0.55.** The CAR report's p.87 t-tests on kettle
owners by size imply an SD of 90–95 kWh/yr on every row, a CV of about 0.55 against HES's 167. The world's only
spread was day-to-day noise, so owners of one size sat at CV 0.06. Design choices: (1) the factor is drawn once
per home and kept, at mean 1, so the 167 level is unchanged. (2) **SIMPLIFICATION, a stated belief: the shape is
lognormal.** HES publishes an SD, not a shape, and a rate is positive and right-skewed. (3) The CV is the same at
every size. A t-test SD is pooled across the two groups it compares, so it cannot tell a constant CV from a
constant SD. The world's pooled SD of singles (75) and the rest (103) is 95, at the top of CAR's 90–95. Over
3,000 drawn homes (seeds 17/29/41, C1 2022): the factor reads mean 0.999 and CV 0.566. The kettle year reads 166.5
overall, CV 0.56–0.58 within each size, ratio of singles to the rest 0.736, p5/p50/p95 58/144/360 kWh, maximum 1,101.
**GAP: the tail.** HES publishes no maximum or percentile for a kettle year, so a heavy home at 6× is a
consequence of the shape and has no evidence behind it. Code: `_KETTLE_BETWEEN_HOME_CV`, `_home_rate_factor` and
`BehaviourProfile.home_rate_factors` in `simulation/premise_trace.py`. Still to do: re-take the value arms after
both changes.

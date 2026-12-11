**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_18_the_housing_joint_the_sample_and_the_ceiling` (blocks its heating-timing lever)
**Knowledge:** what-a-house-does-to-its-energy (`docs/market_research/housing_joint_phase1_what_the_draw_already_carries.md`, the 2026-12-11 timing section)

# Every home in the world heats the same hours, whoever is in (2026-12-11)

**Found by** a worker tick on W2_18. It read the schedule that the heating-timing lever's ceiling would
act on, before building that ceiling.

## What it is

The heating-timing lever is the heat a house stops buying when its heating hours fit the hours it is
occupied. So its ceiling can be no more right than two inputs: the schedule the house runs now, and
who is at home when.

## What was measured

At 4,000 premises (`draw_premise_population`, seed 42, as of 2019-06-01), this is the schedule that
`premise_trace` actually runs, through `daily_schedule` with no constraint:

| presence band (world) | share | weekday hours, median (p10–p90) | heats twice a day |
|---|---|---|---|
| in all day | 15.2% | 8.5 (7.5–9.5) | 100% |
| variable | 14.7% | 8.5 (7.5–9.5) | 100% |
| out all day | 70.1% | 8.5 (7.5–9.5) | 100% |
| weekend, all | | 8.5 (7.5–9.5) | |

Published (EFUS 2017; `gas_demand_what_drives_it_and_the_term_the_model_is_missing.md`): the medians are
8h30, 7h00 and 6h00. Twice-a-day shares are 48%, 60% and 77%, and 3.5 million households heat once a
day. Weekday daytime presence is 43% in all day, 39% variable and 18% out all day
(`occupancy_consumption_volume_shape_w2_13.md`).

There are three defects. Each would survive fixing the others.

1. **The EFUS join is dead code.** `heating_schedule_for` takes `daytime_occupancy_rate` and turns it into
   EFUS's hours and its once- or twice-a-day pattern. No caller passes it. `premise_trace` calls it
   without the argument, and so does `household_physical_layer`. The only caller that forwards it is
   `simulate_premise`, and nothing passes it to that function either. So every home runs the old
   fixed shape: about 2h in the morning and about 6h in the evening, every day, whoever lives there.
2. **The join's input is two different quantities.** `presence_band` says its input is
   `demand_model._daytime_occupancy_rate`. That is the *share of households* of a composition that
   have someone in all day: a probability, with a population mean of about 0.44. The only value a
   premise carries is `BehaviourProfile.daytime_occupancy`, which is the *fraction of the working day*
   somebody is home. It is drawn from uncited uniform ranges. Thresholding a probability at 0.60 and
   0.45 assigns every member of a composition to one band, when EFUS says only that share of them are
   in. Thresholding the fraction instead gives the inverted split above: 70% out all day against
   EFUS's 18%.
3. **The band cuts are not the tertiles the docstring claims.** They are fixed at 0.60 and 0.45.

## Why it matters for the mission

A household out all day that heats from 06:30 to 22:00 is exactly the one a timing nudge helps. In the
world, no house's schedule depends on its presence. So the timing ceiling would be noise on a constant.
Wiring the join as it stands would be worse: 70% of homes would heat 6 hours, the gas total would fall,
and the largest timing value would sit in the wrong 70%.

## The fix, and what is not known

- **Known:** EFUS's three presence shares (43/39/18), hours by band, the twice-daily share by band, and
  the 8h weekend.
- **The fix:** *draw* the band. The composition rate is P(in all day). The split of the remainder
  between variable and out all day keeps EFUS's 39:18 ratio unless a composition cut of it is found.
  Then pass the band to `heating_schedule_for` from `premise_trace`, which means the function should take
  a band, not a rate. `daily_schedule`'s `max(1, …)` floor on the morning length must also allow zero,
  or a once-a-day home gets a half-hour morning.
- **GAP:** the joint of presence band with heating hours *beyond* the three medians. EFUS publishes
  medians and the twice-daily share, not the spread inside a band.
- This is a baseline fidelity change, decided blind to company results. It moves gas totals, so it is
  its own measured step.

**Prediction, filed before any fix:** wired with drawn bands, the weekday median falls from 8.5h to about
7.5h, a households-weighted mean of 0.43×8.5 + 0.39×7 + 0.18×6. The once-a-day share rises from 0% to
about 37%. The population's space-heating gas falls by a few percent, not tens, because heating hours
act on the setback-to-comfort lift, not on the whole load. If it falls by more than 10%, the fabric's
setback recovery is doing something this finding has not understood.

## Also read here

Every gas home's hot water is billed at the draw (`_dhw_fuel_kwh`: heat ÷ combi efficiency). A system
boiler's cylinder has no standing loss and no timer, so the hot-water timing lever's ceiling is zero by
construction for gas homes. Electric storage homes carry a cylinder (`STORAGE_DHW_CYLINDER_LITRES`,
G3–G5). This is recorded here and not filed separately: the hot-water timing ceiling cannot be built
until a gas system boiler's cylinder exists in the world.

## What it blocks

- W2_18's heating-timing lever ceiling (kWh of heating gas saved by fitting hours to presence).
- The behavioural ladder's free-and-easy rungs, whose potential depends on where the house is now (ruling §2.5).

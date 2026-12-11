**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_18_the_housing_joint_the_sample_and_the_ceiling` (blocks its EV-charging lever)
**Knowledge:** what-a-house-does-to-its-energy (`docs/market_research/housing_joint_phase1_what_the_draw_already_carries.md`, the 2026-12-11 parking section)

# The world gives a driveway to every detached and semi-detached home, and to no terrace or flat (2026-12-11)

**Found by** a worker tick on W2_18, reading the input the EV lever's ceiling needs before building it.
The ruling defines that ceiling as "parking → shiftable kWh", so the ceiling cannot be more right than
the parking draw beneath it.

## What it is

`Household.has_driveway` means the home has somewhere off the street where a car can be charged from
the home's own meter. It gates home charging in `premise_trace` (line ~1846: no driveway, no EV kWh on
the meter) and EV adoption in `life_events` (line ~552). The published figure closest to it is the RAC
Foundation's "has, or could have, off-street parking" per household (*Standing Still*, 2021). Its
"could have" is wider than the world's field, so the published level is an upper bound on it, not an
equal.

## What was measured

Both draw paths set `has_driveway = property_type in (DETACHED, SEMI_DETACHED)`
(`simulation/premise_population.py`, `draw_premise` and `draw_premise_from_joint`). At 20,000 joint draws,
seed 42, as of 2019-06-01: detached 24.8%, semi 25.5%, terraced 28.7%, flat 21.1%. **Driveway share
50.3%** (`draw_premise` at 5,000: 49.4%).

Published: 65% of GB households (England 68%, London 44%, Wales 75%). NTS0908 (2024) puts about 72% of
*vehicles* off-street overnight, with 28.6% on the street in urban areas and 7.8% in small rural ones
(`who_drives_how_far_and_where_they_park_2026-10-25.md` §4).

So the world is about 15 points low on the level. Its split by type is 100% versus 0%, which no
source supports. It also does not vary by area, though the published figure runs from 7%
(Westminster) to 84% (Flintshire).

## Why it matters for the mission

The households that can move EV load to the night are the ones the method should find. In the world
they are exactly the detached and semi-detached homes, which is a label rather than a property. A
supplier's targeting that learns "house type predicts EV-shift value" would be learning the world's
shortcut. This is the ruling's failure mode (b), an archetype doing the work of a quantity.

## The fix, and what is not known

- **Known:** the GB, nation and local-authority levels (RAC 2021), and the per-vehicle urban-rural split
  (NTS0908).
- **GAP:** off-street parking for homes (not vehicles) by dwelling type. The drivers page §7.2 found no
  English Housing Survey table and no type split in the RAC table. The next step is a discovery pass on
  the EHS physical survey's parking variable and its stock-report annex tables, before any per-type rate
  is written. If nothing is published, the per-type rates are a Choice. They should be constrained to
  reproduce 65% GB and the urban-rural gradient, and the page should say they are a Choice.
- This is a fidelity change to the baseline, decided blind to company results.

**Prediction, filed before any fix:** raising the level to about 65% increases the world's home-charged
EV kWh, and its count of EV-eligible homes, by about a quarter to a third (65/50 = 1.29 on eligibility).
The increase is concentrated in terraces, because they are the largest group that currently has none.

## What it blocks

- W2_18's EV-charging lever ceiling (shiftable kWh per home), in physical units.
- Any EV-adoption or EV-tariff figure read off the world's population, because eligibility is gated on
  this field.

**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** what-a-house-does-to-its-energy

# Electric-heated fabric homes against SERL: is it the stock mix or the heat demand per dwelling? (2026-12-01)

Continues `docs/staging/done/WORKER_FINDING_AN_ELECTRIC_HEATED_FABRIC_HOME_PRICES_ITS_PRIOR_BILL_AT_THE_GAS_RATE_AND_RUNS_TWO_TO_FOUR_TIMES_SERL_2026-10-17.md`.
That finding's grade refuted the gas-rate price as the main cause: storage homes went 25.64 → 24.73 kWh/day
in 2022, against SERL's 12.46. This page reads the next lead, which the refutation clause names. No build.

## What SERL publishes, and what it does not (read 2026-12-01 from figshare 25472560 v2, `/var/tmp/serl1/v2.xlsx`)

Electricity imports, kWh/day, homes without PV, by central heating type (Figure_46 for 2022, Figure_13 for 2023):

| Heating | 2022 median (p25–p75), mean, n | 2023 median (p25–p75), n |
|---|---|---|
| Electric storage radiators | 12.46 (6.91–17.53), mean 13.46, n 120 | 11.93 (8.00–16.67), n 120 |
| Electric radiators (direct) | 10.65 (6.73–15.57), mean 11.96, n 160 | 9.55 (6.52–15.57), n 160 |
| Other electric | 15.44 (9.87–21.25), n 60 | 14.39, n 60 |
| Gas boiler | 7.06 (4.88–10.13), n 7,060 | 6.80, n 7,020 |

**GAP: SERL does not split electric-heated homes by dwelling type, floor area or EPC.** Every
building-type and floor-area figure in the release (Figures 11–12, 44–45, 64–67) is gas-heated homes
only. So the ask "read Figure_46/13 by dwelling type/size" cannot be met from this source. What the
release does give, for gas-heated homes in 2022, is how heat scales with dwelling:

| Gas-heated, 2022 gas kWh/day median (n) | by building type (Fig 45) | | by floor area (Fig 44) |
|---|---|---|---|
| Purpose-built flat | 13.53 (550) | ≤50 m² | 11.92 (260) |
| Converted flat | 18.28 (100) | 51–100 | 21.62 (2,200) |
| Terraced | 24.19 (1,700) | 101–150 | 33.12 (880) |
| Semi-detached | 27.08 (2,130) | 151–200 | 43.37 (230) |
| Detached | 35.90 (1,770) | >200 | 57.19 (120) |

Read together: a storage home's median electricity is 5.4 kWh/day above a gas-boiler home's. If
that difference were all space and water heat, it is about 2,000 kWh a year, against roughly 8,000
of gas (×0.85 boiler efficiency ≈ 6,800 delivered) for the smallest band of gas-heated homes. SERL's
electric-heated homes therefore heat at well under half what the smallest gas-heated homes deliver.
Stock mix alone (small flats) cannot close that; under-heating against the price (the prebound
channel) must carry part of it. That is an inference from two published medians, not a measurement.

## Pre-registration (written before the world's stock was read)

Measured on the 89b48166d post-arm book (`/var/tmp/se-elecprebound/run_output_post.json`), with the
register at 2020-01-01, fabric-provider homes only:

- **Q1 (stock mix).** I expect the world's electric-heated fabric homes to be mostly houses
  (detached/semi/terraced), with flats under a third, and median floor-area band 3 or above.
  If flats are a third or more and the median band is 2 or below, stock mix is NOT the lead.
- **Q2 (per-dwelling physics, the gas control).** The world's gas-heated fabric homes' 2022 gas
  kWh/day, by property type, sits within ±30% of SERL's Fig 45 medians. If it does, the fabric
  physics is calibrated on gas and the electric excess is electric-specific.
- **Q3 (like for like).** Within a property type, an electric-heated home's 2022 electricity minus
  ~7 kWh/day of non-heat use is within ±30% of a gas home's gas ×0.85 of the same type. If so, the
  world heats an electric home exactly as it heats a gas one, and what is missing is the
  under-heating SERL's electric homes show, not the fabric.
- **Q4 (the P4 hypothesis).** Of the occupied own-reads flags under 0.65 in the post book, most
  (over half) fall in months where the home's own consumption is below the same calendar month a
  year before by more than 25%, i.e. they come from a year-on-year drop, not from a low level.

- **Q4' (a rival to Q4, added before measuring after reading `occupied_windows`).** The
  expectation is `estimate_unread_kwh` over trailing actual reads, which carries a generic seasonal
  profile, not the home's own. A home whose winter-to-summer swing is steeper than that profile reads
  low every summer whatever its level or its year-on-year change. If this is the mechanism, over 70%
  of electric-heated homes' flags fall in April–September, and their year-on-year change is small.

My prior: Q1 holds (stock skews to houses), Q2 holds, Q3 holds. Between Q4 and Q4' I lean to Q4'
(seasonal mismatch), because the flaggers are the high-DJ/JJA homes; Q4 was the earlier worker's
hypothesis.

## Results (seat, 2026-12-01)

Probe: `/var/tmp/se-elecfabric/probe.py` on the post-arm book; output `/var/tmp/se-elecfabric/post.json`.
Fabric-provider homes, heating at 2020-01-01: 23 storage, 16 direct electric, 365 gas. Only 12 electric
homes have a whole calendar 2022, so every electric figure below is a small sample. Gas bills key the
account as `<id>g`.

**Q1, stock mix: my prior FAILS, and stock mix is not the lead.** Flats are 9 of 23 storage homes
(39%) and 7 of 16 direct (44%). Floor-area bands are mostly 2 or missing (17 of 39 have no band).
EPC C–D dominate (34 of 39), E four, no F or G. The October finding's "EPC E–F detached dominate" was
true of its ten flaggers, not of the stock. What sets the level is built form:

| Electric homes with a whole 2022 | n | 2022 electricity kWh/day |
|---|---|---|
| Flats | 5 | 8.3, 8.9, 10.3, 11.2, 18.4 (median 10.3) |
| Houses | 7 | 24.7, 26.2, 32.7, 33.8, 37.9, 38.8, 58.9 (median 33.8) |

The flats sit at SERL's level (storage median 12.46). Every house is above SERL's storage p75 (17.53).

**Q2, the gas control: FAILS for flats and detached.** The world's gas-heated fabric homes, 2022 gas
kWh/day medians against SERL Fig 45: detached 22.2 (n 26) against 35.9 (−38%); semi 29.6 (25) against
27.1 (+9%); terraced 30.2 (23) against 24.2 (+25%); flats 21.5 (16) against 13.5 (+59%). By floor
area (Fig 44): band 1 21.8 (8) against 11.9 (+83%); band 2 20.1 (21) against 21.6; band 3 29.6 (15)
against 33.1; band 5 32.2 (3) against 57.2. **The world's heat demand barely scales with dwelling
size.** Small homes heat too much and large ones too little, and the middle is about right, so a
median over all gas homes hides it. This is a second defect, in the shared fabric physics, and it is
not electric-specific.

**Q3, like for like: HOLDS for houses.** Electricity minus a gas home's non-heat electricity (about
6.6 kWh/day), against a gas home's gas ×0.85 for the same built form: terraced 26.4 (n 4) against
25.7; semi 32.2 (n 1) against 25.1; detached 35.2 (n 2) against 18.8. Flats are the exception:
3.8 (n 5) against 18.3. **So the world heats an electric house as it heats a gas house.** SERL says a
real electric-heated home heats far less. Its storage median implies about 5.4 kWh/day of heat above a
gas home's electricity, and even its p75 implies about 10.5. That is under half what the smallest
gas-heated homes deliver.

**Answer to the question asked: per-dwelling heat demand, not stock mix.** And it is two things,
which should be measured apart:
1. *Electric-specific.* An electric-heated house heats to a gas house's delivered heat. The behaviour
   SERL implies is missing: lower setpoints, fewer rooms heated, shorter hours at three to four times
   the unit price. The 89b48166d price fix reaches it only through the 0.35 response, which is capped
   (0.45 comfort hours lost, 3.5 °C setpoint floor). That is why it moved storage only 3.5%. Whether
   the cap is wrong for electric homes or a partial-home heating behaviour is missing is not yet
   established. It needs published evidence on heating patterns by main fuel (EFUS 2017 heating
   patterns, EHS), and none is held. **GAP.**
2. *Shared.* Gas heat demand is compressed across dwelling size (Q2). Electric houses inherit this.
   Fixing it would RAISE detached homes, which would push electric detached homes further from SERL.
   So the two must not be fixed in one arm.

**SERL's own composition is a GAP.** The release does not say what built forms its 120 storage and
160 direct homes are. If they are mostly flats, SERL's medians are a stock-mix comparison and the
world's houses could be right. Against that: every world electric house sits above SERL's p75. With
SERL's sample 40% houses or more, its p75 would land in the houses. So the stock-mix reading cannot
rescue the houses. That is an inference, not a measurement.

*Correction, 2026-12-01 (seat): the population composition is published, though SERL's sample's is
not. EHS 2012/13–2013/14, via Ofgem's 2015 insights appendix Table 5: England's storage-heated homes
are 37% houses and 63% flats, direct-acting 33% and 67%. The world's 39% and 44% flats under-represent
flats by about 24 points, so stock mix is part of the book-level gap. It still does not rescue the
houses. See `docs/market_research/how_electric_heated_homes_heat_by_main_fuel_efus_ehs_2026-12-01.md`
(E14), which also answers Q3: a partial-home heating behaviour is missing, and the cap is not too
small.*

**Q4, year-on-year drop: FAILS. Q4', the seasonal expectation: HOLDS.** Occupied own-reads flags
under 0.65 in the post book:

| Heating | Flags | In Apr–Sep | Year-on-year drop over 25% (of those with a prior-year month) |
|---|---|---|---|
| Storage | 192 | 186 (97%) | 22 of 161 (14%) |
| Direct electric | 129 | 122 (95%) | 20 of 108 (19%) |
| Gas | 64 | 14 (22%) | 19 of 41 (46%) |
| Other / unlabelled | 175 | 128 (73%) | 28 of 126 (22%) |

The electric homes' false positives are summer months, read against an expectation that spreads
trailing winter-heavy reads with `estimate_unread_kwh`'s single PC1 shape. They are not a crisis-year
drop. The earlier worker's hypothesis is refuted. The company already holds a PC2 per-register
estimate (`estimate_unread_register_kwh`), but no meter read in this book carries registers. Every
electric home here is read as one total, on 1,425 traditional reads and 132 smart reads. So a storage
home is not on an Economy 7 register in this world. That is the 2026-10-15 storage-heater finding's
ground, and it is a meter-configuration question, not a heat-demand one.

Why P4 rose when the level fell is not attributed: two things move together, winter heating and the
summer-over-trailing ratio. "I cannot yet say."

**Against my prior.** Q1 wrong: I expected houses to dominate the stock, and 40% are flats. Q2 wrong:
I expected the gas physics to be calibrated by built form, and it is not. Q3 right. Q4' right over Q4.

## What follows (no build on this page)

- **Next, knowledge first (K8):** a knowledge page on how electric-heated homes heat (setpoint, heated
  fraction, hours, by main fuel), from EFUS 2017 / EHS, before any change to the electric response.
  Hand-off `electric-heated-home-heating-behaviour-knowledge-first`.
- **Separately filed here:** the gas heat-demand compression by built form and floor area (Q2). It is a
  shared-physics defect with its own SERL comparator (Figs 44 and 45) and wants its own pre-registered
  arm.
- **P4:** the occupied screen's own-reads expectation uses PC1 for homes whose seasonal swing is
  heat-driven. That is a screen-design question, and it waits for the meter-configuration finding (E7
  registers for storage homes). Fixing the level will not clear it.

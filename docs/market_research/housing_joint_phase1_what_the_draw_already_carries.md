**Severity:** RECORDED · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** W2_18_the_housing_joint_the_sample_and_the_ceiling

**Knowledge:** what-a-house-does-to-its-energy

*Corrected 2026-11-18: this line said `none` because the housing page (deliverable 4 of the ruling)
was not written. It has since landed and cites this record in its sources. What follows is the
2026-09-05 measurement as taken. Since then the drawn `Household` has gained `floor_area_band` and
`has_mains_gas_supply` (`simulation/household.py`). Current settings (`flow_temp`) and roof
geometry are still on no drawn record.*

# The housing joint, phase 1: what the premise draw already carries, and the four things it does not

**Measured 2026-09-05**, delivery seat, as the first step of `W2_18` under the director's stage-1
sequencing. Every figure below came from drawing a population and reading the objects, not from
reading the ruling's own account of the gaps.

---

## Why this was measured before anything was built

The housing ruling opens by saying the existing premise draw "stands" and names the gaps it wants
closed. That account is the advisor's, and CLAUDE.md's rule is that a closed atom's ground gets
opened before it is built on — which is exactly what nearly cost us a duplicate change-of-tenancy
build this morning.

`python3 tools/closed_atom_delivery.py --prior-art <ground>` on the housing subjects returns
substantial prior art, and all of it is live:

| Closed atom | Verdict | Reaches |
|---|---|---|
| `W1_11_fabric_physics_core` | DELIVERED | `simulation/fabric_physics.py`, `fabric_demand_path.py` — imported |
| `W2_2_population_draw` | DELIVERED | `simulation/population_draw.py` — imported |
| `C14_thermal_parameter_inference` | DELIVERED | `simulation/premise_population.py` — imported |
| `W1_12_premise_trace_generator` | DELIVERED | `simulation/premise_trace.py` — imported |
| EPC register | *no closed atom names it* | **new ground** |

So phase 1 EXTENDS four live modules and opens one genuinely new source. Anything here that forks a
parallel premise generator is the defect, not the deliverable.

## What a drawn premise carries today

`draw_population()` returns `SyntheticCustomer`, whose `premise` is a `DrawnPremise` of five fields
— `premise_id`, `epc_band`, `epc_lodged`, `meter_cadence_days`, and a `household`. That `Household`
carries twenty:

    battery_kwh, bedrooms, boiler_age, build_era, customer_id, epc_rating, ev_charger_kw,
    has_battery, has_driveway, has_ev, has_smart_meter, has_solar, heating_system, income_stress,
    insulation, property_type, roof_aspect, smart_meter_install_year, solar_install_year, solar_kwp

And `fabric_physics` already computes, per premise, `heat_loss_coefficient_kw_per_k` and
`mass_time_constant_hours` — so **fabric heat loss and thermal mass, two of the ruling's §3.1 list,
are built and live.** Off-street parking (`has_driveway`) and roof orientation (`roof_aspect`) are
there too.

## The four things it does not carry

Checked against the drawn record itself, not against mention counts — a grep for a name is blind to
whether the thing is an attribute, and counting mentions is how three separate measurements went
wrong earlier today:

| §3.1 quantity | On the drawn record? | Note |
|---|---|---|
| **Floor area** | **No** | The ruling's own gap: it rests on an unpublished bedrooms table. `bedrooms` is drawn; area is not derived from it. The EPC register is the anchor named for closing this. *Corrected 2026-12-11: wrong when written. The joint path draws `floor_area_band` (NEED's five bands) as part of the joint row, and `fabric_physics.floor_area_m2` reads it, so for joint homes the area does not rest on bedrooms. The older `draw_premise` path still infers it from type and bedrooms.* |
| **Roof area, pitch, flat-vs-house** | **No** | Only `roof_aspect` (orientation) exists. The ruling expects roof geometry beyond flat-vs-house and orientation to be a REGISTERED GAP rather than a number, so this is where that entry goes. |
| **Mains gas / off-gas** | **No** | No field on either record. "Heating system and fuel including no mains gas" needs the fuel to be drawn, not inferred from the heating system. *Corrected 2026-12-11: wrong when written. `has_mains_gas_supply` is drawn on both paths as a meter fact, and the heating draw is conditioned on it (W2_30, `premise_population.heating_weights_given_supply`; page `mains_gas_is_a_meter_fact_not_a_grid_fact_need_2026.md`).* |
| **Current settings** | **No** | Flow temperature, heating and hot-water schedules, thermostat set-point. `flow_temp` has **zero occurrences in the whole `simulation/` tree.** |

The last is the one worth flagging to the director: §2.5 makes current settings hidden state
("the free-and-easy rungs' potential depends entirely on where the house is now"), and §2.3 makes
flow-temperature turn-down one of the seven phase-1 levers. Both rest on an attribute that does not
exist anywhere yet, so the ceiling on that lever is currently unstateable rather than merely
uncomputed.

## What this fixes about the ruling's own gap list

The ruling names bungalows-folded-into-detached and the EPC model-versus-metered gap as open. Those
are not re-measured here and stay open on the ruling's word. What this measurement adds is that
**two of the quantities it lists as needed are already built** (fabric heat loss, thermal mass) and
one it does not emphasise — current settings — is the emptiest of the four, with no representation
of any kind.

## What comes next

Floor area from the EPC register, because it is the anchor the ruling names, it is new ground with
no prior art to reconcile, and three of the other gaps are cheaper once a real area exists.

## 2026-12-11: the per-asset split of the meter (scope added by the use-case register, §3.1)

**What it is.** For one premise and one meter, the annualised metered kWh broken out by the end use that
put it there: space heating, hot water, cooking (gas), appliances, cold appliances, EV, boiler auxiliary,
supplementary heating. PV generation is reported beside the split, not inside it, because the meter
total is gross. `PremiseTrace.end_use_annual_kwh(commodity)` in `simulation/premise_trace.py`.

**Anchored, not invented.** The parts are not shares applied to a total. They are the streams the
premise trace already generates, each from its own sourced mechanism, and already adds into the meter.
So the ruling's failure mode (b), a decomposition invented rather than anchored, cannot arise here:
each part has the anchor its own stream has. `end_uses_sum_to_the_meter` holds the identity, so no
published total moves. Its test goes red when any one of EV, boiler auxiliary, supplementary heating
or cooking is dropped from the split (four mutations, run 2026-12-11).

**At real inputs**, C1 weather for 2019, seed 42, a 1965–80 home rated EPC D. The households and the
cooking fuel were drawn by the generator. Annual kWh, with each part's share of its own meter:

| Home | Gas: space / hot water / cooking | Electricity: appliances / cold / EV / aux / supp. heat / space / hot water |
|---|---|---|
| gas combi semi | 7,519 (77%) / 1,322 (14%) / 881 (9%) | 1,373 / 530 / 0 / 105 / 683 / – / – |
| gas semi, EV + 3.5 kWp PV (cooks electric) | 7,734 (82%) / 1,667 (18%) / 0 | 1,370 / 262 / 2,090 / 113 / 0 / – / – |
| storage-heated flat | – | 2,238 / 292 / 0 / 0 / 0 / 995 / 1,376 |
| air-source heat pump, detached | – | 2,993 / 545 / 0 / 0 / 0 / 3,612 / 693 |
| oil boiler, detached (heat reaches no meter) | – | 3,681 / 512 / 0 / 0 / 0 / – / – |

**Against what is published.** The gas lines sit inside the published range: about 75% space heating,
hot water 12–25% and cooking 5–10% (DESNZ 2024, as recorded in
`gas_demand_what_drives_it_and_the_term_the_model_is_missing.md`). Cooking at 9% is the upper end of
that range. This follows from how the stream is built: the population's 7.5% is kept, and it is
divided among only the homes that cook on gas. A home that cooks electrically burns none.

**What this does not deliver.** The split is per premise, on the fabric path. The legacy overlay path
(`household_demand.eac_multiplier_for_date`) has no streams to split, so it gets no split and is not
given one. The ceilings per lever and the current-settings draw remain open, and W2_18 stays at L1.

## 2026-12-11: the boiler's flow temperature, and the ceiling on turning it down (§2.5, §2.3)

**What it is.** The temperature a wet boiler sends water to the radiators, as the household has it set.
This is the first current setting on a drawn record that was not there before: set-point and schedule were
already drawn from EFUS (`fabric_physics.heating_schedule_for`). `fabric_physics.flow_temperature_setting_for`
gives each premise with a gas or oil/LPG boiler a setting. It gives none to a heat pump (out of the housing
phases), resistive, communal or no-heating home. `PremiseTrace.flow_temperature_c` carries it as hidden truth.

**No published distribution exists.** We searched on 2026-12-11. What is published only bounds it:

- Settings are "typically 70–80°C" (Nesta, Oct 2022).
- CAR estimates about 90% of combis at about 75°C. This is a model, not a count.
- In early October 2022, before Nesta's campaign, 21% of GB adults said they had lowered the setting at some point. By March 2023 it was 32%. Both are self-reports.

So the draw is a **stated belief** on those bounds:

- *Choice:* 21% already sit at their floor; the rest are uniform over 70–80°C. 21% is the top of the 10–21% range. It gives the smaller ceiling, which is the direction against our own thesis (F11).
- *Fact (EST):* the floor is 60°C for a combi. It is 65°C for anything heating a cylinder (Legionella), and an oil boiler takes the cylinder floor because its cylinder is not on the record.
- *GAP:* the shape inside 70–80°C, and where a lowered setting actually sits, are unpublished.
- *Named empty slot (§4):* a household lowering its flow temperature during 2022–25 is a person acting. It is not drift on this draw.

**The ceiling.** `PremiseTrace.flow_temperature_ceiling_annual_kwh()` gives the heating gas saved in a year by
turning down to the floor: metered space heating × (1 − e_now / e_floor). The efficiencies are SAP 10's seasonal
figures for a modulating boiler with no compensation (BRE S10TP-12: 80°C 87.1%, 55°C 89.3%), read linearly between
the points. The ceiling counts **the efficiency leg only**. CAR's other 4.4 points come from cooler rooms, which is a
comfort cost rather than a technical saving. It also assumes the radiators still reach the set-point on a
design-cold day. *GAP:* there is no GB distribution of radiator oversizing.

**At real inputs** (C1 weather, Jan–Jun 2022, the suite's 1965–80 semi at seed 42), the combi's ceiling depends
on where its flow is set:

| Flow now | 60°C | 70°C | 75°C | 80°C |
|---|---|---|---|---|
| Ceiling, kWh/yr | 0 | 62 | 93 | 125 |
| Share of the gas meter | 0% | 0.7% | 1.0% | 1.4% |

**Against what is published.** From 80°C to 60°C the ceiling is 1.4% of the meter. That matches the Nesta/Loop RCT's
in-use −1.4% (intention to treat, not significant, spring). It is far below the Salford test house's rated 9%, which
includes cooler rooms.

There is a **disagreement we have not resolved**. SAP 10's table puts the efficiency gain for 75→60°C at about
1.5% of heating gas. CAR puts it at 3.6 points and Nesta at "nearly 4%". We take the SAP figure because it is the
smaller one (F11), and we publish the larger one here, beside it.

**What this does not deliver.** The run's own fuel still takes boiler efficiency from age alone
(`_fuel_for`), so it is not yet a function of flow temperature. The ceiling is therefore hidden truth about the house,
not a response the world gives: a household that turned down would not see the saving in its meter. Making the
world's efficiency depend on flow is a fidelity change that moves gas totals, so it needs its own measured step.
The other lever ceilings are still owed, and W2_18 stays at L1.

## 2026-12-11: the PV lever's ceiling is held, because the world's sun is too strong

**What it would be.** For a house with its own roof, the kWh a year that one kWp would generate on that roof's
facing, in its weather. Flats would get none. The array size the roof can take is a GAP, because roof area is not on
the record (the ruling's expected gap), so the ceiling would be published per kWp.

**Why it was not built.** Printed at real inputs before building, the world's yield facing south is 1,127-1,352
kWh/kWp (C1-C4, 2016-2024). PVGIS gives 886 at the same latitude, and the FiT fleet's measured median is 806-920
(`pv_roofs_orientation_and_yield_2026-10-25.md` §5). A ceiling built on that physics would be 1.3-1.5× too large
on every roof. The cause is upstream, in the reconstructed irradiance: its clear-sky envelope is 6% high, Kasten-Czeplak
is applied to daily-mean cloud, and the plane-of-array ratio is 1.28. The same irradiance is the thermal model's
solar gain, so heating gas is probably understated too. Filed as `docs/staging/SEAT_FINDING_THE_WORLDS_PV_YIELDS_HALF_AGAIN_THE_PUBLISHED_FIGURE_AND_ITS_SUNLIGHT_IS_TOO_STRONG_2026-12-11.md` (W1 lane).

**What follows.** The PV ceiling is a short build once the sun matches a sourced annual irradiation. The battery
ceiling is conditional on PV, so it waits too. The insulation ceiling is the next lever this page can take
without that fix. It has its own prior defect to check first: the NEED scheme-flag misread
(`need_insulation_flags_count_scheme_installs_not_insulated_homes_2026-11-11.md`). W2_18 stays at L1.


## 2026-12-11: the insulation lever's ceiling is held, because the world's insulation saves 3-4 times what NEED measures

**What it would be.** For a house with a loft or a wall it has not insulated, the heating kWh a year
that insulating it would save. It would be stated per measure (loft, cavity, solid wall), because
those are the levers. NEED measures them separately, and they cost £600-£15,000 apiece.

**The prior defect was checked first.** The NEED scheme-flag misread
(`need_insulation_flags_count_scheme_installs_not_insulated_homes_2026-11-11.md`) is fixed in
`premise_population.insulation_presence_rates`, so the stock now reproduces HEE's 67% of lofts and 71% of cavities.

**Why it was not built.** Before building, the world's own saving was printed at real inputs: C1
weather for 2019, seed 42, three people, a gas combi, each home drawn POOR, then PARTIAL, then FULL.
The table gives the share of the gas meter saved:

| Era | Type | Gas at POOR, kWh | POOR→PARTIAL | POOR→FULL | PARTIAL→FULL |
|---|---|---|---|---|---|
| pre-1919 | semi | 14,674 | 19.3% | 41.3% | 27.3% |
| pre-1919 | terraced | 11,568 | 17.4% | 38.3% | 25.3% |
| 1945-64 | semi | 11,161 | 17.6% | 38.4% | 25.2% |
| 1965-80 | semi | 8,185 | 14.7% (1,203 kWh) | 32.2% (2,636 kWh) | 20.6% |
| 1965-80 | detached | 11,339 | 16.7% | 36.7% | 24.0% |
| 1981-2000 | terraced | 4,641 | 9.4% | 19.5% | 11.1% |

Across all twelve era-and-type pairs printed, POOR→PARTIAL is 9-22% and POOR→FULL is 20-45%.

**Against what is published.** NEED's measured median savings
(`heat_pumps_and_fabric_measures_2026-10-25.md`) are loft 2-4%, cavity 7.3-9.5%, cavity plus loft 9%,
and solid wall plus loft 14%. Modelled savings (SAP, EST) exceed NEED's measured ones by roughly
1/0.73 to 1.75 times. Even on that allowance, a technical ceiling would sit near 12-16% for cavity
plus loft, and the world's FULL is 1.3-3.4 times that
(2.2-4.7 times NEED's measured figure, median about 3.3). There are two causes, and both are already on
`what_rdsap_and_sap_publish_for_a_homes_fabric_by_age_band.md`:

- **`PARTIAL` is not a measure.** It multiplies *every* opaque element by 0.70. RdSAP instead insulates
  one element to its own ratio and leaves the others as built. So the world gives a loft and a cavity
  the same saving, while NEED's are 2-4% and 7-10%.
- **`FULL` is a deep retrofit, not cavity plus loft.** It applies 0.40 to walls and roof, and 0.85 to
  infiltration, on every era. A pre-1919 solid wall thus reaches 41%, against NEED's 14%.

The draw already decides per element. `draw_premise_from_joint` computes `loft_present` and
`wall_present`, then collapses them to the three-level enum, so the physics cannot see which one is
missing. The fix is to carry both onto the `Household` and apply RdSAP's per-element ratios. That
is a fidelity change to the baseline that moves every home's gas, so it needs its own measured step.
Filed as `docs/staging/SEAT_FINDING_THE_WORLDS_INSULATION_SAVES_THREE_TO_FOUR_TIMES_WHAT_NEED_MEASURES_AND_CANNOT_TELL_A_LOFT_FROM_A_WALL_2026-12-11.md`.

**What follows.** Once the physics is per element, the insulation ceiling is a short build: the trace
re-run with the missing measure present. The flow-temperature ceiling is the only lever ceiling built so far,
and it is unaffected: it reads the efficiency of the home's heating gas, not its fabric. The PV and
battery ceilings stay held on the sunlight finding. W2_18 stays at L1.

## 2026-12-11: the EV lever's ceiling is held, because the world parks by house type

**What it is.** The ruling's EV-charging ceiling is "parking → shiftable kWh". Mileage is a people slot,
so it stays a named empty slot. The house supplies whether the car can be charged from the home's own
meter at all. In the world that is `has_driveway`, which gates home charging in `premise_trace` and EV
adoption in `life_events`.

**At real inputs.** Both draw paths set `has_driveway` to true for every detached and semi-detached
home and false for every terrace and flat. At 20,000 joint draws (seed 42, as of 2019-06-01), that gives
**50.3%** of homes a driveway.

**Against what is published.** 65% of GB households have, or could have, off-street parking (RAC
Foundation 2021). That is England 68%, London 44% and Wales 75%, ranging from 7% to 84% by local
authority. NTS0908 puts about 72% of vehicles off-street overnight, with urban areas well below rural
ones (`who_drives_how_far_and_where_they_park_2026-10-25.md` §4). "Could have" is wider than the
world's field, so 65% bounds it from above. Even so, the world's level is low. Its 100%-versus-0% split
by type is unsupported, and it does not vary by area. No published split of homes by dwelling type was
found, which is a GAP the drivers page already names. A ceiling built on this field would teach that
house type is the EV-shift signal, an archetype standing in for a quantity, so it was not built.
Filed as `docs/staging/SEAT_FINDING_THE_WORLD_GIVES_A_DRIVEWAY_TO_EVERY_DETACHED_AND_SEMI_AND_TO_NO_TERRACE_OR_FLAT_2026-12-11.md`.

**Also read here, already registered.** Both paths also face every pitched roof east-west
(`roof_aspect`), so no home in the world has a south-facing roof. That is the PV page's largest named
gap (`pv_roofs_orientation_and_yield_2026-10-25.md`, named gap 1, blocked on the OCF read token). It
compounds the sunlight finding for the PV ceiling, and it is not refiled.

**Where the phase-1 ceilings stand.**
- Built: flow-temperature turn-down.
- Held on findings: PV and battery (sunlight; orientation), insulation (per-element physics) and EV
  (parking).
- Not yet examined: heating and hot-water timing, the behavioural ladder, and tariff fit.

W2_18 stays at L1.

## 2026-12-11: the heating-timing lever's ceiling is held, because no home's hours depend on who is in

**What it is.** It is the heating fuel a house stops buying when its heating hours fit the hours someone
is at home. So it rests on two things: the schedule the house runs now (ruling §2.5) and its presence.

**At real inputs.** We drew 4,000 premises (seed 42, as of 2019-06-01) and ran the schedule `premise_trace`
actually uses. Every band came out the same: a weekday median of 8.5h (p10–p90 7.5–9.5h), heating
twice a day in 100% of homes, whatever the presence band.

**Against what is published.** EFUS 2017 gives medians of 8h30, 7h00 and 6h00 for in all day, variable
and out all day. It finds 48%, 60% and 77% of those bands heat twice a day, and 3.5 million households
heat once a day.

The EFUS join exists in `fabric_physics.heating_schedule_for`, but no caller passes its argument.
The join's input is also undefined. Its docstring names a share of households (a probability), while the
premise carries a fraction of the day. Thresholding that fraction puts 70% of homes out all day, against
EFUS's 18%. A ceiling built now would be noise on a constant, so it was not built.

Gas hot water is billed at the draw, with no cylinder, standing loss or timer. So the hot-water timing
ceiling is zero by construction for gas homes.

Filed, with a prediction, as
`docs/staging/SEAT_FINDING_EVERY_HOME_IN_THE_WORLD_HEATS_THE_SAME_HOURS_WHOEVER_IS_IN_2026-12-11.md`.

**Where the phase-1 ceilings stand.**
- Built: flow-temperature turn-down.
- Held on findings: PV and battery, insulation, EV, heating and hot-water timing.
- Not yet examined: the behavioural ladder, whose free-and-easy rungs sit on the same schedule, and
  tariff fit.

W2_18 stays at L1.

## 2026-12-11: the tariff-fit lever's ceiling (§3, ruling 2026-09-05)

**What it is.** A tariff choice has two sides, and a house sets the size of each:

- **Time-of-use.** It can pay for the electricity a home uses in the evening peak and could use at
  another hour with no loss of the service.
- **A fixed or levelised payment.** It smooths how far the home's meters swing across the year.

So the ceiling is four quantities. All are in kWh or are shares, and none is in money:

- peak kWh in 16:00–19:00;
- **shiftable** peak kWh: the washing machine, dishwasher and tumble dryer (`WET_APPLIANCES`) plus EV
  charging that lands in that window;
- for each meter, the October–March share of the year's kWh;
- for each meter, the max/min of its mean daily kWh by calendar month.

These are `PremiseTrace.tariff_fit()` and `TariffFit` in `simulation/premise_trace.py`.

Storage heating and storage hot water are left out of the shiftable count. They already charge
off-peak, and counting them would claim a shift the home has already made. Whether a household
*does* move its laundry is a person acting. That is the ruling's §4 people slot, and it is left empty.

**Choices.** The peak window is 16:00–19:00, the window GB peak-rate tariffs and most DNO red bands
use. *GAP:* the regional red bands were not read per region, and they differ by up to half an hour.
The company-side shift model (`simulation/demand_response.PEAK_PERIODS`) uses 15:30–19:00. That is
its own window and is not this lever's. Kettles, hobs and ovens are not shiftable: the cooking is
wanted at that moment.

**Population, at real inputs.** 800 premises, `draw_premise_population` (seed 42, as of
2019-06-01), C1 weather for 2019. Of the 800, 734 are gas-heated. The wet-appliance figures come
from a separate run of 400 premises, of which 361 are gas-heated.

| | Gas-heated homes | Storage-heated | Direct electric |
|---|---|---|---|
| Electricity in 16:00–19:00, median (p10–p90) | 17.5% (15.4–20.2%) | 6.7% (3.1–12.4%) | 20.7% (15.7–25.2%) |
| Wet appliances, share of the home's peak kWh, median (p10–p90) | 13.5% (7.1–22.6%) | – | – |
| Wet appliances, kWh/yr, median (mean) | 297 (394) | – | – |
| Electricity, Oct–Mar share | 0.52 | 0.74 | 0.74 |
| Gas, Oct–Mar share | 0.80 (0.71–0.84) | – | – |
| Gas, monthly max/min, median | 10.9 | – | – |

**Fixture homes** (C1 2019, seed 42; `test_premise_trace.make_household`):

| Home | Peak kWh (share) | Shiftable (share of peak) | Elec. swing | Gas swing |
|---|---|---|---|---|
| gas combi semi | 457 (18.0%) | 94 (20.6%) | 1.43 | 9.6 |
| same semi + 7 kW EV | 967 (19.7%) | 604 (62.5%) | 1.56 | 9.6 |
| storage-heated flat | 569 (9.8%) | 55 (9.7%) | 3.08 | – |

The order of magnitude is the finding. Without an EV, a gas-heated home can move about a seventh of
its evening kWh, about 60 kWh a year at the median. With an EV it can move nearly two-thirds. For a
gas home, the bill's seasonal swing lives on the gas meter: about 80% of its gas is bought from
October to March. So for most of the world's homes, the value of stability is much larger than the
value of time-of-use.

**Against what is published.**

- **Evening share.** Profile Class 1 (1997 GAD, `sim/profile_class_1.py`) puts 18.6% of the year in
  16:00–19:00. Gas homes in the world sit at 17.5%. PC1 includes some electrically heated homes and
  is 29 years old, so this is a sanity reference, not a validation.
- **Electricity seasonal swing.** The SERL-comparable figure is the median across homes for each
  month, then max/min. For the world's gas homes in 2019 it is **1.25**: January is highest (7.7
  kWh/day) and June is lowest (6.2). SERL Vol 2 gives 1.36–1.47 for 2021–23
  (`the_seasonal_swing_of_a_gas_heated_homes_electricity.md`). The shape is right and the size is
  about two-thirds of the published one. The years differ, and 2021 had lockdowns. This was 1.01 in
  October, before boiler auxiliary and supplementary heating landed.
- **The shiftable share against in-use response.** `demand_response.py` cites trial peak reductions
  of 13–18% for active time-of-use users (Ofgem 2020). That is *unverified at source* here. The
  world's *technical* ceiling for a gas home without an EV is 13.5% at the median, which is no
  larger than the in-use response the trials report. A technical ceiling should sit above what
  people actually do. So the world's ceiling is probably understated, because real households also
  move cooking, hot drinks and the immersion heater. The error runs against our own thesis, which is
  the safe direction (F11). *GAP:* the annual kWh of the wet appliances was not checked against HES
  or ECUK this turn.

**What this does not deliver.**

- No premise in the population draw carries an EV or PV (`premise_population.py` draws neither), so
  the EV term is zero across the drawn population. It is live only on authored homes. It waits on the
  EV parking finding and on phase 3's adoption curves.
- The battery ceiling stays held on PV.
- The ceiling is not monetised: a spread is a price, and prices belong to the value cycle.

**Where the phase-1 ceilings stand.**

- Built: flow-temperature turn-down and tariff fit.
- Held on findings: PV and battery, insulation, EV, and heating and hot-water timing.
- Not yet examined: the behavioural ladder.

W2_18 stays at L1.

## 2026-12-11: the behavioural ladder's first rung, the thermostat one degree down (§3, §5)

**What it is.** The ruling asks for "a ladder of energy-efficiency behavioural actions from
free-and-easy to effort-and-expense", each starting from where the house is now (§5). The first rung
is the free one every adviser names first: the room thermostat one degree lower (EST: 22→21°C).

Its ceiling is the heating kWh the house stops buying, on the meter that heats it, with the hours
left alone. It may not cross the health floor. PHE 2014 puts minimal risk at 18°C (confirmed at
source on `heating_behaviour_comfort_and_health_floors_2026-10-25.md`, checks row 7). So the rung
takes `min(1°C, set-point − 18°C)`: nothing from a house at or below 18°C, and part of a degree from
one just above it. A household already rationing is turned down from its rationed set-point, so a
house rationed to the floor has no rung left.

This is `thermostat_rung()` and `ThermostatRung` in `simulation/premise_trace.py`. It runs the house
twice on the same weather, seed and draws, once as it is and once a degree cooler, and differences
the heating meter.

**Choices.**
- The floor is applied to the set-point. A room does not run warmer than its thermostat, so this is
  the lenient reading of the floor.
- *GAP:* PHE's higher floors (over-65s; 21°C for nine hours for COPD) read people, and no premise
  carries them yet. Until it does, the rung is offered to some homes that should not be offered it.
- Only the heating meter is counted. In a gas home the electricity also falls, by a median of 7 kWh
  a year, because the fridge works less in a cooler room. That is left out.

**Population, at real inputs.** 400 premises, `draw_premise_population` (seed 42, as of
2019-06-01), C1 weather for 2019.

| | Gas-heated (322) | Electric-heated (33) |
|---|---|---|
| Space heating, kWh/yr, median (p10–p90) | 6,228 (1,540–20,910) | 5,277 (1,514–13,335) |
| Saved by the rung, kWh/yr, median (p10–p90) | 625 (222–1,732) | 509 (173–1,180) |
| Saved per degree, share of space heating, median (p10–p90) | 11.5% (8.4–16.1%) | 11.5% (8.8–13.5%) |

Of the 400 homes, 45 (11%) set 18°C or less and are not offered the rung, and 53 (13%) can take only
part of a degree.

**Against what is published.**
- **Per degree.** Which?, citing EST, says each degree adds about 10% to heating cost. The world's
  median is 11.5%. The physics was not tuned to this. The two agree.
- **Per house.** EST's £120 for 22→21°C implies about 1,900 kWh of gas, 17% of TDCV. EST's
  archetype is larger and warmer than the median house here (`household_carbon_and_the_measures_that_save_it.md`
  §5). The world's p90 home saves 1,732 kWh.
- **The share at or below the floor.** In the world, 11% of homes set 18°C or less. SERL found 6.7%
  below 18°C in 2019–21, rising to 15.2% in 2023. The world sits between them. Its set-point clips at
  17°C, so no home sits below that.

**What biases it, and which way.** The schedule finding holds here too: every home heats about 8.5
hours a day, whoever is in, against EFUS medians of 6–8.5 hours. A degree off a longer day saves
more, so the rung is probably **overstated** for homes that are out all day. That runs *towards* our
thesis, so it is said here and not left for a reader to find. Persistence is not modelled. The rung
is a technical ceiling, not what a household advised to take it would do.

**Effort.** One action, no money. The minutes it costs and the comfort given up (a degree cooler) are
the mission's time and comfort, measured in their own units. *GAP:* no published figure was found
for the minutes, and the comfort cost is the degree itself.

**Where the ladder stands.**
- Free rungs: the thermostat is **built**. Flow temperature is built (its own section above). Heating
  and hot-water timing is held on the schedule finding. A gas home's hot-water temperature rung is
  zero by construction, because gas hot water is billed at the draw with no cylinder.
- Effort-and-expense rungs (draught-proofing, controls and TRVs, a cylinder jacket) are not built.
  Draught-proofing waits on the insulation finding's per-element physics. Controls are a schedule
  change, so they wait on the timing finding.

**Where the phase-1 ceilings stand.**
- Built: flow-temperature turn-down, tariff fit, and the thermostat rung.
- Held on findings: PV and battery, insulation, EV, and heating and hot-water timing.

W2_18 stays at L1. L2 is owed the held ceilings, and each waits on a world fix named in its own
finding.

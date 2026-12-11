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
| **Floor area** | **No** | The ruling's own gap: it rests on an unpublished bedrooms table. `bedrooms` is drawn; area is not derived from it. The EPC register is the anchor named for closing this. |
| **Roof area, pitch, flat-vs-house** | **No** | Only `roof_aspect` (orientation) exists. The ruling expects roof geometry beyond flat-vs-house and orientation to be a REGISTERED GAP rather than a number, so this is where that entry goes. |
| **Mains gas / off-gas** | **No** | No field on either record. "Heating system and fuel including no mains gas" needs the fuel to be drawn, not inferred from the heating system. |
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


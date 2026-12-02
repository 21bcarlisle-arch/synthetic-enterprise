**Knowledge:** what-a-house-does-to-its-energy

# How electric-heated homes heat, by main fuel: EFUS 2011 and 2017, EHS via Ofgem (2026-12-01)

K8 page for `electric-heated-home-heating-behaviour-knowledge-first`, written before any build. It
answers Q3 of `docs/staging/SEAT_FINDING_ELECTRIC_HEATED_FABRIC_HOMES_STOCK_MIX_OR_HEAT_DEMAND_AGAINST_SERL_2026-12-01.md`.
The world heats an electric-heated house the way it heats a gas house of the same built form
(25–59 kWh/day in 2022, all above SERL's storage p75 of 17.53). Is that because the prebound
response's cap is too small (0.35 slope, 3.5 °C setpoint floor, 0.45 of comfort hours), or because a
behaviour is missing? General heating behaviour, not split by fuel, is on
`heating_behaviour_comfort_and_health_floors_2026-10-25.md`. This page adds only what is published
**by main fuel or heating type**.

Sources were read 2026-12-01 as text extracted from the PDFs (`/var/tmp/se-elecheat-src/`, outside the repo):
- **EFUS17-HP**: [BEIS EFUS 2017, Heating patterns & occupancy](https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/1018727/efus-heating-patterns-occupancy.pdf)
- **EFUS17-T**: [BEIS EFUS 2017, Thermal comfort, damp and ventilation](https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/1018726/efus-thermal.pdf)
- **EFUS11-M**: [DECC/BRE EFUS 2011, Report 4, Main heating systems](https://assets.publishing.service.gov.uk/media/5a7ca92aed915d6969f46736/4_Main_heating_systems.pdf)
- **EFUS11-S**: [DECC/BRE EFUS 2011, Report 5, Secondary heating](https://assets.publishing.service.gov.uk/media/5a74a0b3e5274a44083b8337/5_Secondary_Heating.pdf)
- **OFG15**: [Ofgem, Insights paper on households with electric and other non-gas heating, 11 Dec 2015](https://www.ofgem.gov.uk/sites/default/files/docs/insights_paper_on_households_with_electric_and_other_non-gas_heating_1.pdf), with its [appendices](https://www.ofgem.gov.uk/sites/default/files/docs/appendices_for_insights_paper_on_households_with_electric_and_other_non-gas_heating_0.pdf). The England figures are Ofgem's analysis of EHS 2012/13 and 2013/14.
- **FHB20** (blog only): [UKERC, Flower, Hawker & Bell, 12 Aug 2020](https://ukerc.ac.uk/news/low-carbon-heating-can-improve-living-standards-of-financially-challenged-households/), about *Energy Policy* 144:111593. The paper itself could not be opened.

EFUS 2017 groups storage heaters and room heaters (any fuel) as "non-central"; 83% of that group is
electric (EFUS17-HP §3.1). EFUS 2011 also splits by main fuel. Non-central samples are small
(n≈63–260), and both reports say to read them with caution.

## What is published

### Temperature: the living room is NOT colder; the bedroom is

- **E1.** Winter 2017/18 measured means, EFUS17-T §5.1 (p.50):
  - Bedrooms were "significantly colder in households with non-central heating systems (bedroom
    17.2°C) compared with households with central heating (bedroom 18.3°C)".
  - "No significant differences were observed for mean internal temperatures in the living room or
    bedroom by floor area or main heating fuel type."
  - Living rooms were colder in houses (18.5 °C) than in flats (19.5 °C).
- **E2.** Feeling uncomfortably cold in the bedroom, EFUS17-T §5.2: 22% of electricity main fuel
  against 8% of gas or other fuels; 22% of non-central against 8% of central.
- **E3.** Finding it difficult to heat the living room (EHS, OFG15 ¶3.15): 22% of storage, 18% of
  direct-acting, 11% of mains gas. The reason given is "mainly because households find it not
  possible to heat the room to a comfortable temperature but also because of the costs of heating".
  The Scottish Household Survey says 42% of electric-heated homes and 23% of gas homes do not feel
  their heating keeps them warm enough.

### Rooms heated: the published difference is large

- **E4.** At least one room not heated by the main heating system:
  - EFUS 2011 (EFUS11-S Table 4): central heating 62.7%, storage radiators 88.5%, room heaters
    about 90%.
  - EFUS11-M, by main fuel: electricity 87%, mains gas 63%.
- **E5.** At least one *habitable* room unheated by any system, EFUS17-HP §3.5.2: non-central 44%,
  central 23%. Where rooms are unheated it is mostly one room (89%), and that room is mostly a bedroom
  (91%). Not split by fuel: of all households turning the main heating off in at least one room, 53%
  did so in one room, 28% in two and 19% in three or more (footnote 20).
- **E6.** An alternative heater used in a room where the main heating is off: EFUS 2011 storage
  56.3%, room heaters 51%, central 21.0% (EFUS11-S Table 5). EFUS 2017 non-central 20%, central 3%
  (EFUS17-HP §3.5.1). Where one is used it is mostly a direct electric heater, on the peak rate.

### Hours and regularity: storage homes do not heat for fewer hours

- **E7.** Storage heaters, EFUS 2011 (EFUS11-M §3.3.1, Tables 21–22, n=124 regular):
  - 82% report one heating period a day, median 16 hours.
  - The modal periods are evening-start, at 17 hours or more (42%) or 4–10 hours (27%).
  - The report warns that the 4–10 hour answers may be the *charging* time.
  - Non-central homes, all, report a median of 13.0 hours on a weekday (12.5 from temperature data).
- **E8.** Non-central regular heaters, EFUS 2017 (EFUS17-HP §3.4.2, n=63): 67% heat in one period,
  median 7.5 hours, and 22% in two periods, median 7 hours.
- **E9.** Irregular heating: non-central 40% against central 27% (EFUS17-HP Fig 3.8). In EFUS 2011,
  storage 32%, room heaters 56%, central 25% (EFUS11-M Table 23).
- **E10.** Heating season: electricity 5.5 months, mains gas 5.6 (EFUS11-M). No difference.

### Consumption and stock

- **E11.** Storage heater homes, EFUS 2011 metered (EFUS11-M §5.2):
  - median 6,700 kWh/yr of electricity (n=78), which is 18.4 kWh/day [derived];
  - half of all electric-heated homes use 4,000–9,500 kWh;
  - the top 10% use over 16,000 kWh.
  - "There is no obvious correlation between the mean electricity consumption and heating hours"
    (n=42).
- **E12.** The National Household Model's SAP-based mean for storage homes is 13,000 kWh, 74% off-peak.
  OFG15 ¶4.19 declines to use it because SAP "is known to overestimate actual ... consumptions".
  Published actual consumption is about half the SAP figure.
- **E13.** Like-for-like heat demand (FHB20, blog): for "cavity-walled flats with two heated rooms",
  normalised by floor area, storage-heated homes' end-use heat demand "is half as much as those heated
  with natural gas". Lower-income electric households "appear to be under-heating", and cheaper heat
  could raise their demand by up to double. The numbers, data source and controls are in the paper,
  which was not read. **Not established beyond the blog.**
- **E14.** Dwelling type of electric-heated homes, England, EHS 2012/13–2013/14 (OFG15 appendix
  Table 5):

  | Heating | House or bungalow | Low-rise flat | High-rise flat |
  |---|---|---|---|
  | Storage | 37% | 55% | 8% |
  | Direct-acting | 33% | 62% | 5% |
  | Mains gas | 84% | 15% | 1% |

  In Scotland (SHS) the storage split is 43% house and 57% flat. Across GB, 25% of flats are
  electric-heated against 4% of houses (OFG15 Fig 2).

## Answer to Q3

**The evidence points to a missing partial-home heating behaviour, not to a cap that is too small.**

1. **The world's response turns the wrong knobs.** At full intensity `comfort_constraint_for`
   lowers the whole-home setpoint by 3.5 °C and keeps 55% of comfort hours. Published electric-heated
   homes show neither change:
   - their living rooms are as warm as gas homes' (E1);
   - storage homes report long single periods, a median of 16 h (E7);
   - their heating season is the same length (E10).

   What differs is **how much of the home is heated**: rooms off (E4, E5), bedrooms 1.1 °C colder
   (E1), and peak-rate top-up in one room (E6). Raising the cap would make the world's electric homes
   colder in the living room than published homes, and shorten hours that are not shorter. It would
   reach SERL's level by the wrong route, and comfort and the health floor read that route.
2. **The cap does not bind anyway** [derived from `premise_trace.comfort_constraint_for` at the
   17.72p reference]:

   | Electric home, kWh/day | Bill at 17.72p | Bill pressure | Intensity added | Intensity at low / moderate / high stress |
   |---|---|---|---|---|
   | 17.5 (SERL storage p75) | £1,132 | 0 | 0 | 0.05 / 0.40 / 0.80 |
   | 24.7 (lowest world house) | £1,598 | 0.33 | 0.12 | 0.17 / 0.52 / 0.92 |
   | 33.8 (median world house) | £2,186 | 0.82 | 0.29 | 0.34 / 0.69 / 1 |
   | 58.9 (highest world house) | £3,809 | 2.17 | 0.76 | 0.81 / 1 / 1 |

   A low-stress home saturates only at 68.9 kWh/day. Below £1,200, about 18.5 kWh/day, bill pressure
   is zero by construction. So a home cannot be pushed down to SERL's range by its bill: as it nears
   that range the push switches off. The levels in the table are post-response and the book is gone,
   so where each house sits in equilibrium is not measured.
3. **Stock mix is part of the gap at book level, and the finding's GAP is partly closed.** EHS puts
   63% of England's storage homes and 67% of its direct-acting homes in flats (E14). The world has 39%
   and 44%. So the world under-represents flats among electric-heated homes by about 24 points. This
   does not rescue the houses: no published figure puts a storage *house* anywhere near 25–59
   kWh/day. EFUS 2011's all-storage median is 18.4 kWh/day (E11), with flats nearly two-thirds of the
   stock. SERL's own sample composition is still not published (GAP).

## Why the electric house's heated zone runs high (amended 2026-12-02)

With the partial-home arm built (choice 1), the world's electric houses still run at about twice SERL's
storage p75. Two leads were proposed: (a) the 2R2C fabric over-reads for these homes, as SAP does (E12);
(b) a storage heater's release differs from the world's thermostat-led delivery. Discovery and one
pre-registered run (`docs/staging/SEAT_FINDING_ELECTRIC_HOUSE_AGAINST_ITS_GAS_TWIN_2026-12-02.md`) say:

- **(a) is not supported.** The same fabric, heated by gas, lands on SERL Fig 45's gas level: +6%
  across the 23 electric houses' gas twins, and within 14% for terraced, semi and detached across 90 gas
  homes (4b7ba1008b). E12 compares SAP's *full-comfort* physics against households that buy less heat.
  That is the behaviour gap seen from the model's side, not a fabric error.
- **(b) is absent from the world, so it cannot be the lead there.** The world's storage heater releases
  exactly what the thermostat calls for (`fabric_physics`, "THE ROOM IS UNTOUCHED"). Storage and direct
  houses deliver the same heat per W/K (69.4 and 69.2 kWh/day per kW/K in 2022). Direct-electric houses
  are as high as storage houses. What a real storage heater does is **G5**.
- **The lead is (c): how much heat an electric household buys.** The world's electric house delivers
  81% of its gas twin's space heat (median, 0.60–0.93). The cut comes from the fuel-blind bill response.
  E13 says about 50% like-for-like, but it is a blog, not established (G2). The constants that make the
  cut (G3) are unsourced and are not moved until a by-fuel behaviour source is read.
- **Space heat is not the whole meter.** In the 7 whole-2022 houses, 12.0 of 32.8 kWh/day is not space
  heat: 3.7 is electric hot water, and the rest is the house's other electricity. Halving space heat
  would leave about 24.5 kWh/day [derived], still above E11's 18.4. **G6.**

## What is not established (GAP)

- **G1. Heated fraction of floor area by main fuel.** EFUS publishes counts of unheated rooms by
  heating type (E4, E5), not the share of floor area or heat-loss area left unheated. No source
  read here gives a distribution a zone model could draw from by fuel.
- **G2. Like-for-like heat demand, electric against gas, by built form.** FHB20 says half, for
  flats with two heated rooms, but its paper was not read. Next read: *Energy Policy* 144:111593
  (DOI 10.1016/j.enpol.2020.111593), by a route that returns the text.
- **G3. Whether the 0.35 slope, the £1,200 reference and the income-stress intensities are right for
  any fuel.** All three are unsourced. This page does not move them.
- **G4. SERL's electric-heated sample by built form.** Still unpublished in figshare 25472560 v2. EHS
  (E14) is the population comparator.
- **G5. What a real storage heater delivers against what the room calls for.** Two published hints
  point opposite ways. Uncontrolled release and case losses mean more heat than needed (no figure
  read). Running out by evening (E3's 22% who cannot heat the living room; E7's 4–10 h answers that
  may be the charge time) means less. The net effect on delivered heat is not established.
- **G6. Non-space-heat electricity in electric-heated homes.** No published figure is held for an
  electric-heated house's hot-water and appliance electricity against a gas-heated house's.

## Choices for the build that should follow (proposed, not made)

1. **Add a heated-fraction mechanism to the world**, and leave the cap alone. Each premise carries
   the share of its heat-loss area kept at setpoint. Rooms outside it float, coupled through internal
   walls. Draw it by heating type so that the share of homes with an unheated room matches E4 (about
   87–90% of electric-heated homes and 63% of gas homes, counting any room). The living-room setpoint
   stays at the existing EFUS draw (E1). The grade is two-sided:
   - the electric-heated houses' 2022 electricity falls toward SERL's range;
   - the bedroom-equivalent zone runs about 1 °C colder than a gas home's (E1).

   A drop in consumption that does not carry the cold-bedroom signature would mean the mechanism got
   there by the wrong route.
2. **Gas homes get the same mechanism at their own published rate.** E4 says 63% of gas homes have
   an unheated room, and that is missing from the world too. Adding it lowers gas heat demand. That
   interacts with the gas built-form compression (Q2 of the finding), which wants the opposite for
   detached homes. **The two arms must be separate and pre-registered**, as the finding says.
3. **Stock mix (E14) is its own one-variable arm.** It reweights the population generator's
   built-form draw for electric-heated homes toward EHS.

Each is a world change for fidelity reasons, decided blind to company results. None is built on this
page.

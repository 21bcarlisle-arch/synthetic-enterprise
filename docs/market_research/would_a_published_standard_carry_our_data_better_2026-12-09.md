# Would a published standard carry our data better? Weather, markets, homes, devices, people, units and the GB data catalogue

**Knowledge:** none -- this is the evidence for a later decision, asked for in the director's 9 Dec reading (item 3, the advisor's 3 Dec recommendation). Its site page is handed on as `standards-evidence-check-site-page`, and this file becomes that page's anchor once the page lands.

**Severity:** RECORDED · **Asked by:** `docs/staging/advisor/done/DIRECTOR_READING_USAGE_42PCT_SPEND_TO_ABOUT_95PCT_BY_1700_WITH_WIDE_PARALLEL_WORK_2026-12-09.md` item 3 · **No build.**

**Method.** There were four read-only research passes (sonnet), one per domain group, on 9 Dec 2026. Each pass first recorded what the repository already carries, citing files, and then read each standard's own published pages. Where a page could not be fetched, the claim is marked *search snippet* or *not found* rather than filled from memory. I spot-checked one load-bearing absence myself (see People). Verdicts are recommendations for a later decision, not decisions.

## The answer on one screen

| Domain | Standard | Verdict | What would move the verdict |
|---|---|---|---|
| Weather | CF conventions (NetCDF metadata) | **Adopt at the boundary only** | A consumer that needs NetCDF (comparison with HadUK-Grid or ERA5, both NetCDF) |
| Units | QUDT | **Not worth it at runtime; boundary only** for a published data dictionary | — |
| Wholesale markets | IEC CIM 62325 | **Not worth it** | A GB source published in CIM, or modelled continental flows |
| GB industry data | DTC, now REC EMDS | **Adopt at the boundary only, after a GAP closes** | Read the primary EMDS item names and confirm what is public |
| Homes | EPC / SAP | **Adopt at the boundary only** (the company-visible schema) | — |
| Homes | BEDES | Not worth it | — |
| Homes | Brick Schema | Not worth it | Simulating non-domestic sites at building-system point level |
| Devices | SAREF4ENER | Not worth it; borrow names | A device-flexibility model (then revisit its Power Profile) |
| Devices | OCPP | Not worth it | A managed EV-charging product decision |
| Devices | SunSpec | Not worth it (inverter registers sit behind the meter and never cross the wall) | — |
| Devices | OpenADR | Not worth it | A template for the seam's flex-event messages |
| People | ONS (SOC 2020, NS-SEC, HRP, composition) | **Adopt at the boundary only** (labels for the cells we fit to and publish) | Drawing occupation, once a mechanism reads it |
| People | ESS | Not worth it | International expansion reopening |
| People | BSA | **GAP**: evaluate it as a *source* for carbon and time weights, not as a schema | Read its energy and climate variable lists and its licence against W11 |
| People | DDI | **Adopt at the boundary only**: its field names in the existing fusion register, no XML toolchain | — |
| People | SDMX | Not worth it | Publishing aggregates for machine consumption off-site |

**Across all seven groups, no standard earns a place inside the world or the company's runtime.** Three earn a place at the seam or at publication. Each of the three is a supplier-observable vocabulary or a provenance record, and none is a model.

1. **The DTC/EMDS names for seam observables.** Each observable would carry "arrives by flow X from party Y". That turns *"only what a real supplier could see"* from an argument in a docstring into a lookup, and it is the strongest case of the three. The 2026-10-11 hedge-volume leak (`company/interfaces/sim_interface.py` around `supplier_annual_volume_kwh`) was found by hand, and a column like this would have flagged it. *Inferred, not demonstrated.*
2. **EPC register field names for what the company believes about a home.** The EPC register is the only one of the seven home and device standards that a real GB supplier actually observes. It is open data, under the Open Government Licence.
3. **DDI-style provenance fields for every survey-fitted figure:** source, wave, variable, universe, weight, n and disclosure rule. Today these live as prose in the per-source pages.

## Weather and units

**What we have.**
- `sim/weather_world/daily.csv.gz` is 62 MB and covers 3,653 days. Its columns are `cell_id, date, temperature_{min,max,mean}_c, wind_speed_mean_ms, cloud_cover_pct, precipitation_mm`.
- The unit and the daily aggregation are carried in the column-name suffix.
- Cells are 1 km British National Grid squares (`E152N0039`, built by `cell_id()` in `sim/weather_world.py`). The coordinate system is implicit, and the date carries no time zone.
- Irradiance is not stored; only cloud cover is.
- Elsewhere, units are identifier suffixes (`_gbp`, `_kwh`, `_p_per_kwh`, `tco2e`) on plain floats, and no unit registry was found.
- Scale conversions are hand-written, for example `rate_mwh / 10.0` in `company/pricing/switching_recommendation.py` and `/1000.0` and `*100.0` in `company/pricing/tariff_comparison.py`.

**CF** (cfconventions.org, v1.12) would add machine-readable `cell_methods` ("time: maximum") and a declared `grid_mapping` (EPSG:27700). Both exist today only as naming and prose. CF is explicitly a NetCDF standard, so runtime adoption means a new dependency and re-encoding 62 MB for no simulation gain. An attribute sidecar, or a NetCDF export for publication, costs tens of lines.

**QUDT** (qudt.org could not be fetched; search snippets only) would add dimension checking and shared unit identifiers. It would not stop a bare float being passed at the wrong scale. The real defect class here, p against £ and kWh against MWh, is localised to a few hand-written conversions. A single conversion module or a thin unit-tagged type removes it more cheaply than an ontology. *GAP:* the QUDT identifiers for kWh, MWh, GBP, tCO2e and minute are not verified against the live vocabulary.

## Wholesale markets and the GB data catalogue

**What we have.**
- Elexon system prices come straight from BMRS JSON (`sim/system_prices_history.py`, starting 2015-11-07 under P305).
- Settlement time lives in one module (`sim/settlement_clock.py`: 46, 48 or 50 periods a day, UTC instants).
- No BM-unit-level data is modelled.
- The seam names observables after our own concepts (`get_settlement_data`, `get_payment_method`, `get_meter_supply_events`). Its supplier-visibility reasoning is prose, for example "a supplier holds the MPRN, and the MPRN's LDZ comes with it".
- No D-flow number (D0010, D0086, D0150) appears in code.
- `docs/domain_artefact_library/INDEX.md` registers the "REC / EMDS / DTC flow catalogue" as un-surveyed.
- The MPAN commons page lists the REC data-item definitions as a GAP.

**IEC 62325** (entsoe.eu CIM page) covers EU market message exchange: day-ahead, capacity, balancing and publication. It is a set of paid IEC documents, and no GB or Elexon source publishes in it. Adopting it would add a translation layer and no new fact.

**DTC → REC EMDS.** Ofgem's 2019 approach moved the DTC's data items and flows into the REC Energy Market Data Specification, which keeps a DTC legacy reference per item. This rests on search summaries: the Ofgem PDF came back as binary, and the REC site did not resolve from this machine.

- **Adopt at the boundary only.** That means one vocabulary file mapping each seam observable to its EMDS item and carrying flow, with no change to `sim/` and no flow messages generated by the world.
- **Not yet "adopt now":** the item names are a GAP, and so is what is public against what is licensed to parties.
- **The settling step is knowledge first (K8):** read the primary EMDS for MPAN, MPRN, SSC, profile class, EAC and AQ, and put them in the commons beside the MPAN page.

## Homes and devices

**What we have.**
- **The world.** `simulation/household.py` holds the dwelling record: property type, six build eras, insulation, EPC band A–G, an EHS-anchored `HeatingSystem`, and scalar solar, battery, EV and smart-meter fields. `simulation/fabric_physics.py` maps it onto a 2R2C thermal model and cites the RdSAP/SAP age-band tables. `simulation/premise_population.py` rakes premises to the type, era and EPC-band marginals.
- **The company.** It holds a belief with provenance, not a copy. `company/crm/property_discovery.py` opens EPC, floor area, PV and EV at a default stamped with source, confidence and as-of. The seam (`sim_interface.py` around `supplier_annual_volume_kwh`) states that the world's EV, solar, heat-pump and EPC multipliers are invisible to a supplier.
- **Prior reasoning.** `docs/market_research/the_bus_matrix_events_conformed_dimensions_and_metrics_defined_once_2026-12-03.md` already says of SAREF4ENER: "borrow names where they fit; do not adopt".

**EPC / SAP** (get-energy-performance-data.communities.gov.uk: an API and bulk CSV, under the Open Government Licence v3, for England and Wales). Its field names (`CURRENT_ENERGY_EFFICIENCY` in SAP points, `MAINS_GAS_FLAG`, `CONSTRUCTION_AGE_BAND`, `MAINHEAT_DESCRIPTION`, `TOTAL_FLOOR_AREA`) are what a supplier would really parse.

- SAP points are finer than the letter band.
- `MAINS_GAS_FLAG` is a gas-meter observable.
- A modelled register view would need the coverage and staleness draw already documented in `epc_certificate_staleness_and_coverage_by_tenure_2026-11-18.md`: about 79% of dwellings ever certificated, about 52% with a valid certificate.
- *GAP:* the register's full column list, and whether UPRN is in the open data.

**BEDES** (US DOE) and **Brick** (building management systems) have no GB register and no domestic building-system points behind them.

**OCPP, SunSpec and OpenADR** are wire protocols for data a retail supplier does not receive.
- OCPP covers the charge-point-to-operator link.
- SunSpec covers inverter registers that sit behind the meter. Using them would also risk carrying ground truth across the wall.
- OpenADR has been IEC 62746-10-1 since 2018. It is US-origin, while GB flexibility runs through the DFS and Elexon routes.

**SAREF4ENER** (ETSI TS 103 410-1) is a demand-response appliance vocabulary aligned to EN 50631 and the S2 standard. Borrow its names if a device-flexibility model is built.

## People and attitudes

**What we have.**
- The household carries `income_stress`, an event-driven state (`simulation/household.py`). Occupancy bands come from Census 2021 TS017 (`simulation/household_segments.py`).
- Vulnerability is a hidden state on its own substream (`simulation/vulnerability_state.py`).
- Survey provenance is prose and tables in the per-source pages. For example, the Understanding Society wave 14 page names `xphsdba`, `finnow`, `tenure_dv`, the weight `hhdeng2_xw` and the n ≥ 30 cell rule. The licensed files stay outside the repository under W11.
- `docs/market_research/population_fusion_assumptions_register.json` records observed, fused or assumed for each cell pair.

**ONS.** The ONS standards (NS-SEC on SOC 2020, the household reference person, Census 2021 composition) supply the value sets needed to join our households to Census and Understanding Society cells. Census 2021 NS-SEC is not comparable with 2011.
- Use the labels and the household-reference-person definition where we fit and publish.
- Do not draw occupation until a mechanism reads it: an attribute nothing consumes is a plausible number in waiting.

**DDI and SDMX.** DDI-Codebook's fields (variable, question, universe, weight, wave, code list, lineage) are exactly what our survey provenance records by hand. Reuse the field names in the existing register, and do not adopt the XML. What DDI and SDMX model is described from background knowledge: the fetched pages did not say, so treat it as inferred. SDMX helps only if aggregates are published for machine consumption.

**ESS.** Cross-country harmonisation, for a GB-only company. The ESS data page returned 404, and UK round participation was not confirmed.

**BSA.** Possibly the only GB trend series on environmental and distributive attitudes. That makes it a candidate *source* for the carbon and time weights M3 requires, not a schema. *GAP:* its variable lists and licence have not been read.

**The finding that outranks every standard here.** No per-household need-weight field turns up anywhere in `simulation/`. The research pass found none, and my own grep for weight, utility and hidden-weight names over `simulation/`, `sim/`, `company/` and `saas/` found none either. That is a grep, not proof of absence, and the weights may be named otherwise. M3's hidden weighted utility is tracked as the `value-test-hidden-weighted-utility-knowledge-page-first` commitment in `docs/direction/DIRECTION.yaml`. Until the world carries the weights, no standard has anything to carry for them.

## What this does not settle

- No verdict here authorises a build. The three boundary adoptions each go K8 first when they are drawn.
- The DTC/EMDS gap is the one worth closing first, because it is the strongest case.
- Several pages could not be fetched: qudt.org, bedes.org, sunspec.org, the ETSI PDF, the ESS data page, the Ofgem 2019 PDF and the REC site. Claims resting on them are marked.

## Sources

- https://cfconventions.org/Data/cf-conventions/cf-conventions-1.12/cf-conventions.html
- https://qudt.org/pages/QUDToverviewPage.html (search snippet only)
- https://entsoe.eu/digital/common-information-model/cim-for-energy-markets
- https://www.ofgem.gov.uk/system/files/docs/2019/11/appendix_1_data_specification_approach_0.pdf (not readable as text)
- https://get-energy-performance-data.communities.gov.uk/
- https://www.energy.gov/eere/buildings/building-energy-data-exchange-specification-bedes
- https://brickschema.org/
- https://saref.etsi.org/saref4ener
- https://ocpp-spec.org/
- https://sunspec.org/sunspec-modbus/
- https://www.openadr.org/overview
- https://www.ons.gov.uk/methodology/classificationsandstandards/standardoccupationalclassificationsoc/soc2020/soc2020volume3thenationalstatisticssocioeconomicclassificationnssecrebasedonthesoc2020
- https://www.ons.gov.uk/census/census2021dictionary/variablesbytopic/labourmarketvariablescensus2021/ns-secofthehouseholdreferenceperson
- https://natcen.ac.uk/british-social-attitudes
- https://ddialliance.org/ · https://sdmx.org/

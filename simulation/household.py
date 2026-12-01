"""Phase A — Household physical model.

Each simulated customer has a physical home with attributes that drive:
- Base energy consumption (calibrated to EPC rating and property type)
- Seasonal consumption shape (better-insulated = flatter curve)
- ToU eligibility (smart meter required)
- EV charging load (if has_ev, adds overnight demand)
- Solar export (if has_solar, reduces net consumption)

Source calibration: docs/market_research/HUMAN_SIMULATION_RESEARCH.md
UK benchmarks: English Housing Survey 2022, EPC register (MHCLG),
               BEIS heat pump statistics, DfT EV statistics, DUKES Table 3.4

Epistemic constraint: The company layer does not read Household records
directly from the SIM. It observes consumption patterns and infers
physical characteristics from HH meter data, EPC lookups, and customer
interactions. The SIM's ground truth is never exposed to company code.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum


class PropertyType(str, Enum):
    TERRACED = "terraced"
    SEMI_DETACHED = "semi_detached"
    DETACHED = "detached"
    FLAT = "flat"
    COMMERCIAL_OFFICE = "commercial_office"
    COMMERCIAL_WAREHOUSE = "commercial_warehouse"
    INDUSTRIAL = "industrial"


class BuildEra(str, Enum):
    PRE_1919 = "pre_1919"
    ERA_1919_1944 = "1919_1944"
    ERA_1945_1964 = "1945_1964"
    ERA_1965_1980 = "1965_1980"
    ERA_1981_2000 = "1981_2000"
    POST_2000 = "post_2000"


class HeatingSystem(str, Enum):
    GAS_BOILER_COMBI = "gas_boiler_combi"
    GAS_BOILER_SYSTEM = "gas_boiler_system"
    HEAT_PUMP_AIR = "heat_pump_air"
    HEAT_PUMP_GROUND = "heat_pump_ground"
    ELECTRIC_STORAGE = "electric_storage"
    ELECTRIC_DIRECT = "electric_direct"
    DISTRICT_HEAT = "district_heat"
    # HEAT THAT REACHES NO REGISTER (W2_20). EHS 2017-18 AT3.5: oil, LPG and solid fuel heat ~5.7%
    # of homes and communal networks ~2.1%. A supplier holds no meter for either, so the trace keeps
    # their heat off both registers. `DISTRICT_HEAT` above is the authored warehouse's system and
    # is still billed on electricity; it is not this.
    NON_MAINS_FUEL_BOILER = "non_mains_fuel_boiler"
    COMMUNAL_HEAT = "communal_heat"
    NONE = "none"


class BoilerAge(str, Enum):
    NEW = "new"        # 0-5 years
    MID = "mid"        # 5-12 years
    OLD = "old"        # 12+ years
    NA = "na"          # no boiler (heat pump or electric)


class InsulationLevel(str, Enum):
    FULL = "full"           # loft + cavity/solid wall
    PARTIAL = "partial"     # loft only, or partial wall
    POOR = "poor"           # uninsulated
    NA = "na"               # commercial / no roof


class IncomeStress(str, Enum):
    LOW = "low"             # employed / stable income
    MODERATE = "moderate"   # reduced income for a dated spell — new baby, separation, job-loss scar
    HIGH = "high"           # job loss / acute financial distress


# Phase F/G: BEIS-calibrated ASHP annual electricity uplift (kWh/yr).
ASHP_BASE_ELECTRICITY_KWH: float = 5_500.0

@dataclass(frozen=True)
class Household:
    """Physical attributes of a customer's premises.

    Frozen — assigned once at simulation start and does not change
    (except via life events: boiler replacement, solar install, EV acquisition).
    """

    customer_id: str
    property_type: PropertyType
    build_era: BuildEra
    epc_rating: str            # A/B/C/D/E/F/G
    bedrooms: int | None       # None for commercial
    heating_system: HeatingSystem
    boiler_age: BoilerAge

    # Solar generation
    has_solar: bool
    solar_kwp: float           # 0.0 if no solar
    solar_install_year: int | None

    # Battery storage
    has_battery: bool
    battery_kwh: float         # 0.0 if no battery

    # Electric vehicle
    has_ev: bool
    ev_charger_kw: float       # 0.0 if no EV (3.7 / 7.0 / 22.0 common)

    # Smart meter
    has_smart_meter: bool
    smart_meter_install_year: int | None

    # Insulation
    insulation: InsulationLevel

    # Physical suitability — drive EV/solar/HP eligibility in life events
    has_driveway: bool       # off-street parking; required for home EV charging
    roof_aspect: str         # "south" / "east_west" / "north" / "na" (flat/commercial)

    # Economic stress — updated by life events (job_loss, illness, income_recovery, new_baby, divorce,
    # reemployed, income_scar_ended)
    income_stress: IncomeStress = IncomeStress.LOW

    # --- The attributes the DEMAND VECTOR is defined over (2026-09-10) ------------------------
    #
    # WHY THEY WERE ADDED. `tools/demand_vector_coverage` measures six axes -- gas, electricity,
    # weather sensitivity, peak share, insulation ceiling, turn-down ceiling -- and the physics
    # behind them reads a dwelling's FLOOR AREA and its insulation level.
    #
    # CORRECTED BESIDE THE CLAIM (2026-09-10). The first version of this comment said the demand
    # vector was UNMEASURABLE on the world's population. That is too strong and it is wrong:
    # `fabric_physics.floor_area_m2` derives an area from property type and bedroom count, so the
    # axes always evaluated. What was true is narrower and is the actual reason to add these:
    #
    #   * the area was INFERRED FROM A BEDROOM COUNT that was itself drawn from property type
    #     alone, so it carried no information the property type did not already carry;
    #   * `insulation` was a lookup on the EPC letter -- six values for the whole country -- and
    #     the EPC letter is a rating, not a record of what an installer fitted;
    #   * `has_solar` was hardcoded `False` on every drawn home.
    #
    # MEASURED, at 4,400 homes, holding weather constant: the mean REMAINING insulation ceiling
    # -- what is left to do, which is the size of the intervention the company could actually sell
    # -- goes from 41.5 W/K to 61.4 W/K. The old model understated the country's remaining
    # insulation opportunity by a third, and put a tenth of homes at exactly ZERO remaining
    # opportunity because an A/B rating mapped to FULL insulation by construction. The spread is
    # comparable (cv 0.73 -> 0.74 on fabric W/K); it is the LEVEL that was wrong.
    #
    # `None` MEANS "NOT DRAWN FROM THE FITTED JOINT" and never "no insulation". A dwelling minted
    # by the older path has no measured value for these, and a `False` there would be a claim the
    # evidence never made -- the same reason `demand_vector_coverage.gb_households()` returns an
    # honest `None` when the census tables are off the machine.
    #
    # Vocabulary is NEED's own, untranslated, for the reason `MAINS_GAS` records one module over:
    # a re-spelling that compares equal to nothing fails silently.
    floor_area_band: str | None = None          # NEED FLOOR_AREA_BAND: "1".."5", midpoints 40-230 m2
    has_loft_insulation: bool | None = None     # NEED LI_FLAG
    has_cavity_wall_insulation: bool | None = None   # NEED CWI_FLAG

    #: NEED's `MAIN_HEAT_FUEL`, and it is A FACT ABOUT A METER, not about a heating system.
    #: DELIBERATELY NOT FOLDED INTO `heating_system`. The 2026-09-07 measurement found 50.3% of
    #: flats reading as "not gas" -- which cannot be off-grid, it is communal or electric heating
    #: with no individual meter -- so NEED's derived fuel answers "is there a gas supply this
    #: dwelling is billed on", and `heating_system` answers "what burns". Mapping one onto the
    #: other would be the *bill shock* mistake again: one word, two populations, differenced.
    has_mains_gas_supply: bool | None = None

    #: THE 2021 OUTPUT AREA THIS HOME IS IN (W2_19 layer one), drawn inside the 1 km cell the home
    #: was sited in (`household_siting.output_area_for_customer`). It is on the household, and not
    #: only on the property record, because the headcount is read from both. A property record
    #: conditioned on the area beside a fabric path that is not would give one house two
    #: headcounts, which `test_one_home_has_one_headcount` exists to refuse. None where the home
    #: was never sited.
    output_area: str | None = None

    @property
    def is_residential(self) -> bool:
        return self.property_type in (
            PropertyType.TERRACED,
            PropertyType.SEMI_DETACHED,
            PropertyType.DETACHED,
            PropertyType.FLAT,
        )

    @property
    def is_gas_heated(self) -> bool:
        return self.heating_system in (
            HeatingSystem.GAS_BOILER_COMBI,
            HeatingSystem.GAS_BOILER_SYSTEM,
        )

    @property
    def heat_reaches_no_register(self) -> bool:
        return self.heating_system in (
            HeatingSystem.NON_MAINS_FUEL_BOILER,
            HeatingSystem.COMMUNAL_HEAT,
        )

    @property
    def is_heat_pump(self) -> bool:
        return self.heating_system in (
            HeatingSystem.HEAT_PUMP_AIR,
            HeatingSystem.HEAT_PUMP_GROUND,
        )

    @property
    def hp_eligible(self) -> bool:
        """True if property is physically suitable for heat pump installation.

        Excludes flats (no outdoor unit space, shared building) and
        single-bedroom homes (too small to justify ~GBP10k install cost).
        Source: MCS HP installer guidance / BEIS Heat Pump Roadmap.
        """
        if not self.is_residential:
            return False
        if self.property_type == PropertyType.FLAT:
            return False
        if self.bedrooms is not None and self.bedrooms < 2:
            return False
        return True

    def epc_consumption_multiplier(self) -> float:
        """Multiplier on segment-average EAC based on EPC rating and actual insulation level.

        C=1.00 reference (modal UK band, 44.8% of England stock per EHS 2022-23).
        Derived from EHS AT1_6 SAP-modelled costs adjusted 50% toward 1.0 for
        prebound effect (Firth et al. 2013 — lower-efficiency households under-heat
        to manage bills, narrowing the modelled gap).
        Source: docs/market_research/HUMAN_SIMULATION_RESEARCH.md Finding 8.

        Phase E: insulation upgrades (via ECO scheme life events) cap the multiplier:
        - FULL insulation -> cap at 1.00 (EPC-C equivalent performance)
        - PARTIAL insulation -> cap at 1.25 (EPC-D equivalent performance)
        This means an EPC-E home that receives PARTIAL insulation bills at EPC-D rates
        from the upgrade date onwards. Flows through electricity (Phase C) and gas (Phase D).
        """
        base = {
            "A": 0.75,
            "B": 0.75,
            "C": 1.00,
            "D": 1.25,
            "E": 1.55,
            "F": 1.85,
            "G": 2.20,
        }.get(self.epc_rating.upper(), 1.00)
        if self.insulation == InsulationLevel.FULL and base > 1.00:
            return 1.00
        if self.insulation == InsulationLevel.PARTIAL and base > 1.25:
            return 1.25
        return base

    def seasonal_flatness_factor(self) -> float:
        """Higher value = flatter winter/summer ratio for electricity demand.

        Better-insulated homes maintain temperature more easily, reducing
        the winter heating electricity spike (relevant for heat pumps) and
        summer cooling demand. Gas seasonality is separately modelled.
        Scale: 0.0 (very peaked seasonal demand) to 1.0 (perfectly flat).
        """
        base = {
            "A": 0.85,
            "B": 0.75,
            "C": 0.60,
            "D": 0.45,
            "E": 0.30,
            "F": 0.20,
            "G": 0.10,
        }.get(self.epc_rating.upper(), 0.45)
        # Insulation uplift
        if self.insulation == InsulationLevel.FULL:
            base = min(1.0, base + 0.10)
        elif self.insulation == InsulationLevel.POOR:
            base = max(0.0, base - 0.10)
        return base

    def ev_annual_kwh(self) -> float:
        """Estimated additional annual electricity demand from EV charging.

        UK average EV driver travels ~7,500 miles/year at ~3.5 miles/kWh.
        Source: DfT EV statistics / National Grid ESO.
        """
        if not self.has_ev:
            return 0.0
        return 7500 / 3.5  # ~2,143 kWh/year

    def ashp_annual_kwh(self) -> float:
        """Estimated additional annual electricity demand from ASHP space heating + hot water.

        BEIS Electrification of Heat trial 2021-22: 3,503 kWh/yr for well-insulated stock.
        DESNZ 2023 Heat Pump Roadmap median: 5,200 kWh/yr for pre-2000 stock.
        Using 5,500 kWh/yr for synthetic portfolio (EPC C-D mix, pre-2000 build era).
        """
        if not self.is_heat_pump:
            return 0.0
        return ASHP_BASE_ELECTRICITY_KWH

    def solar_annual_generation_kwh(self) -> float:
        """Estimated annual solar generation (kWh) from panels.

        UK average yield: ~850 kWh per kWp per year (SAP 10.2 / MCS data).
        Source: BEIS solar photovoltaics deployment statistics.
        """
        if not self.has_solar:
            return 0.0
        return self.solar_kwp * 850.0


# ---------------------------------------------------------------------------
# Home-type to property-type mapping (for existing CUSTOMERS records)
# ---------------------------------------------------------------------------

_HOME_TYPE_TO_PROPERTY: dict[str, PropertyType] = {
    "urban_flat": PropertyType.FLAT,
    "tenement_flat": PropertyType.FLAT,
    "suburban_semi": PropertyType.SEMI_DETACHED,
    "rural_detached": PropertyType.DETACHED,
    "small_office": PropertyType.COMMERCIAL_OFFICE,
    "warehouse_unit": PropertyType.COMMERCIAL_WAREHOUSE,
    "office_building": PropertyType.COMMERCIAL_OFFICE,
    "chemical_plant": PropertyType.INDUSTRIAL,
    "supermarket": PropertyType.COMMERCIAL_WAREHOUSE,
}

# Representative build eras for each home type
# Source: English Housing Survey 2022 — stock profile by dwelling type
_HOME_TYPE_TO_ERA: dict[str, BuildEra] = {
    "urban_flat": BuildEra.ERA_1965_1980,          # London flats: 60s-70s council/private
    "tenement_flat": BuildEra.PRE_1919,             # Scottish tenements: Victorian
    "suburban_semi": BuildEra.ERA_1945_1964,        # Post-war semi boom
    "rural_detached": BuildEra.PRE_1919,            # Rural stock tends to be older
    "small_office": BuildEra.ERA_1965_1980,
    "warehouse_unit": BuildEra.ERA_1981_2000,
    "office_building": BuildEra.ERA_1981_2000,
    "chemical_plant": BuildEra.ERA_1965_1980,
    "supermarket": BuildEra.ERA_1981_2000,
}

# Representative heating systems by segment and home type (2016 baseline)
# UK 2016: ~85% gas-heated resi homes, ~9% electric, ~1% heat pump (rising)
# Source: BEIS DUKES Table 4.8
_HEATING_SYSTEM: dict[str, HeatingSystem] = {
    "urban_flat": HeatingSystem.GAS_BOILER_COMBI,
    "tenement_flat": HeatingSystem.GAS_BOILER_SYSTEM,
    "suburban_semi": HeatingSystem.GAS_BOILER_COMBI,
    "rural_detached": HeatingSystem.GAS_BOILER_SYSTEM,   # older system boiler, larger home
    "small_office": HeatingSystem.GAS_BOILER_SYSTEM,
    "warehouse_unit": HeatingSystem.DISTRICT_HEAT,
    "office_building": HeatingSystem.GAS_BOILER_SYSTEM,
    "chemical_plant": HeatingSystem.NONE,                  # process heat via gas, not domestic boiler
    "supermarket": HeatingSystem.NONE,
}

# Insulation levels by EPC rating
# Source: English Housing Survey — insulation rates by EPC band
_EPC_TO_INSULATION: dict[str, InsulationLevel] = {
    "A": InsulationLevel.FULL,
    "B": InsulationLevel.FULL,
    "C": InsulationLevel.PARTIAL,
    "D": InsulationLevel.PARTIAL,
    "E": InsulationLevel.POOR,
    "F": InsulationLevel.POOR,
    "G": InsulationLevel.POOR,
}


def make_household(customer: dict, drawn: Household | None = None) -> Household:
    """Build a Household for a customer record from simulation/run_phase2b.py.

    Assigns representative attributes based on home_type, epc_rating, and
    segment. Solar, battery, and EV defaulted to False at 2016 baseline
    — upgrade events (solar install, EV acquisition) layer in over time
    via the life events engine (Phase B).

    `drawn` (B12) is the world's own stock-representative household for a DRAWN
    (SYN-*) home — `simulation.premise_population.draw_premise().household`, fitted
    to the published EHS marginals. When supplied it IS the household: there is
    nothing here to derive, because the archetype maps below key on the authored
    roster's `home_type`, which a drawn record does not have. Without it every drawn
    home collapsed to `suburban_semi`/`"D"` (the defaults on the two lines below) —
    a population of clones whose EPC band happened to equal the company's own
    zero-knowledge guess, which is the belief-is-truth inversion B12 repairs.
    A mismatched id RAISES rather than silently building the wrong home.
    """
    if drawn is not None:
        if drawn.customer_id != customer["customer_id"]:
            raise ValueError(
                f"drawn household {drawn.customer_id!r} handed to customer "
                f"{customer['customer_id']!r} — one home, one id"
            )
        return drawn
    home_type = customer.get("home_type", "suburban_semi")
    epc = customer.get("epc_rating", "D")
    segment = customer.get("segment", "resi")
    cid = customer["customer_id"]

    property_type = _HOME_TYPE_TO_PROPERTY.get(home_type, PropertyType.SEMI_DETACHED)
    build_era = _HOME_TYPE_TO_ERA.get(home_type, BuildEra.ERA_1945_1964)
    heating = _HEATING_SYSTEM.get(home_type, HeatingSystem.GAS_BOILER_COMBI)

    # Boiler age: older build eras tend to have older boilers
    if heating in (HeatingSystem.GAS_BOILER_COMBI, HeatingSystem.GAS_BOILER_SYSTEM):
        boiler_age = {
            BuildEra.PRE_1919: BoilerAge.OLD,
            BuildEra.ERA_1919_1944: BoilerAge.OLD,
            BuildEra.ERA_1945_1964: BoilerAge.MID,
            BuildEra.ERA_1965_1980: BoilerAge.MID,
            BuildEra.ERA_1981_2000: BoilerAge.NEW,
            BuildEra.POST_2000: BoilerAge.NEW,
        }.get(build_era, BoilerAge.MID)
    else:
        boiler_age = BoilerAge.NA

    # Smart meter: use existing smart_meter field if present
    has_smart = bool(customer.get("smart_meter") or customer.get("metering") == "HH")
    smart_year = 2016 if has_smart else None

    # Solar PV: resi only; rural detached homes more likely (garden, south-facing roof)
    # 2016 UK baseline: ~2.8% of homes had solar (BEIS REPD)
    has_solar = (home_type == "rural_detached" and segment == "resi")
    solar_kwp = 3.8 if has_solar else 0.0
    solar_year = 2014 if has_solar else None  # early adopter

    insulation = _EPC_TO_INSULATION.get(epc, InsulationLevel.PARTIAL)

    # Driveway: required for home EV charging. Detached/semi always have one;
    # flats and terraced (inner-city) typically don't.
    _has_driveway = property_type in (PropertyType.DETACHED, PropertyType.SEMI_DETACHED)

    # Roof aspect: drives solar PV eligibility. Detached assumed south-facing;
    # semi-detached east/west (party wall on one side); terraced variable;
    # flats and commercial: N/A.
    _roof_aspect_map: dict[str, str] = {
        "urban_flat": "na",
        "tenement_flat": "na",
        "suburban_semi": "east_west",
        "rural_detached": "south",
        "small_office": "na",
        "warehouse_unit": "na",
        "office_building": "na",
        "chemical_plant": "na",
        "supermarket": "na",
    }
    _roof_aspect = _roof_aspect_map.get(home_type, "east_west")

    return Household(
        customer_id=cid,
        property_type=property_type,
        build_era=build_era,
        epc_rating=epc,
        bedrooms=customer.get("bedrooms"),
        heating_system=heating,
        boiler_age=boiler_age,
        has_solar=has_solar,
        solar_kwp=solar_kwp,
        solar_install_year=solar_year,
        has_battery=False,
        battery_kwh=0.0,
        has_ev=False,
        ev_charger_kw=0.0,
        has_smart_meter=has_smart,
        smart_meter_install_year=smart_year,
        insulation=insulation,
        has_driveway=_has_driveway,
        roof_aspect=_roof_aspect,
    )


def build_household_register(
    customers: list[dict],
    drawn_households: "dict[str, Household] | None" = None,
) -> dict[str, Household]:
    """Build a {customer_id: Household} lookup for all customers.

    `drawn_households` (B12) carries the world's drawn dwelling for each SYN-* home
    (`simulation.live_population.live_drawn_households()`); a customer absent from it
    is served by the authored-roster path exactly as before.

    ONE PROPERTY, ONE HOUSEHOLD -- a gas leg is ALIASED to its electricity point's Household
    rather than given one of its own. `household_of` below has said since KNIFE step 28 that
    `C1` and `C1g` are two registrations against one physical property; this function did not
    ask it, and minted a second Household per gas leg. The register is still keyed by SUPPLY
    POINT, so `register["C1g"]` still resolves -- it now resolves to the SAME OBJECT as
    `register["C1"]`.

    WHAT THAT WAS COSTING (measured 2026-08-27, on the roster of the day): 197 of 419 supply
    points were gas legs, and every one was residential and therefore drew its own independent
    stream of life events. The world was giving each dual-fuel home two unrelated lives -- two
    sets of babies, divorces and home moves against one dwelling, with the two halves free to
    disagree about whether anybody still lived there. It was latent while only the authored
    roster had gas legs (C1g-C4g, four of them); the 2026-08-26 dual-fuel draw scaled it to
    197 and `test_lowgated_demographic_events_hold_on_real_roster_seed42` caught it, because
    each extra pseudo-household is another seed sampled against a known latent generator
    defect.

    FAIL-VISIBLE, NOT FAIL-SILENT: a leg whose primary is not in `customers` gets its own
    Household as before rather than a KeyError. That is a supply book that registered a gas
    point with no electricity point, which is a real thing to notice and not a reason to stop
    the run -- but it must not be silently identical to the healthy case, so it is counted in
    `ORPHANED_GAS_LEGS` for anything that wants to assert on it.
    """
    drawn = drawn_households or {}
    register: dict[str, Household] = {}
    legs: list[str] = []
    for c in customers:
        cid = c["customer_id"]
        if household_of(cid) != cid:
            legs.append(cid)
            continue
        register[cid] = make_household(c, drawn.get(cid))
    by_id = {c["customer_id"]: c for c in customers}
    for cid in legs:
        primary = household_of(cid)
        if primary in register:
            register[cid] = register[primary]
        else:
            ORPHANED_GAS_LEGS.add(cid)
            register[cid] = make_household(by_id[cid], drawn.get(cid))
    return register


#: Gas legs seen with no electricity point in the same supply book. Empty on a healthy roster.
ORPHANED_GAS_LEGS: set[str] = set()


# --- WHICH SUPPLY POINTS ARE ONE HOUSEHOLD (KNIFE step 28, register §3w) ------
# A dual-fuel household is ONE household. Its electricity and gas supply points
# are two registrations against one physical property, and when the people
# living there leave, BOTH stop -- whatever their supplier happened to do with
# its billing arrangements.
#
# The world used to ask the supplier that question: `simulation.run_phase2b` and
# `simulation.customer_events` both imported `saas.customer_reaction.
# _billing_account_id` (a PRIVATE name, across the wall) to decide which supply
# points churn together and which share a lifecycle roll. That made a supplier's
# ACCOUNT-GROUPING decision -- something a real supplier gets wrong routinely,
# leaving a dual-fuel customer billed as two unlinked accounts -- into the
# world's ground truth about who lives where. The two must be free to disagree;
# that disagreement is a gap the COUPLED TRIAD can score, and while the world
# read the supplier's grouping it was structurally unmeasurable.
#
# The world derives it instead from the supply book it is published. A gas leg
# is registered under its electricity point's id with this suffix -- the roster
# mints `C1`/`C1g` for one property, `C_IC3`/`C_IC3g` for one site -- so the
# grammar of the published register answers the question without consulting any
# supplier belief.
GAS_LEG_ID_SUFFIX = "g"


def household_of(supply_point_id: str) -> str:
    """The household a registered supply point belongs to.

    `C1g` (the gas leg) and `C1` (the electricity point) are one household;
    an electricity-only point (`C5`), an I&C site (`C_IC1`), a successor
    registration after a home move (`C1_2`) and a drawn point (`SYN-2021-001`)
    each are their own.

    Deliberately NOT the supplier's billing account, even though the two agree
    on today's book: this is a fact about the property, and it must keep its
    answer if the supplier changes how it groups bills.
    """
    if supply_point_id.endswith(GAS_LEG_ID_SUFFIX) and len(supply_point_id) > 1:
        return supply_point_id[: -len(GAS_LEG_ID_SUFFIX)]
    return supply_point_id


def supply_points_that_left(
    departed_households: Iterable[str], supply_point_ids: Iterable[str],
) -> set[str]:
    """Every supply point whose household is on the departed roster, plus the roster itself.

    `churned_billing_accounts` is keyed by household (`C1`); bills, read events and arrears
    rows are keyed by supply point (`C1`, `C1g`). Asking `bill["customer_id"] in roster`
    therefore silently answers "stayed" for every gas leg of a household that left. On the
    2026-09-28 book that was 28 gas legs: 17 closed on an estimate with no SLC 21B final read,
    and the arrears engine treated their unpaid bills as a stayer's. Any consumer testing a
    supply point against the roster takes its set from here.
    """
    departed = set(departed_households)
    return departed | {sp for sp in supply_point_ids if household_of(sp) in departed}


def households_whose_account_closed(phase2b_result: Mapping) -> set[str]:
    """Every household whose account closed in the run: the departures, plus the home movers.

    A move is not a registration loss, because the supplier keeps the premise on deemed terms, so
    `run_phase2b` keeps movers off `churned_billing_accounts`. The MOVER'S ACCOUNT still closes on
    the move date. It gets the closing-read request, the final bill that asks for the closing
    balance, the SLC 14 refund of any credit, and the write-off at close. Until 2026-10-10 none of
    these reached a mover: an unpaid final bill sat as a stayer's live arrears, and a credit was
    never refunded. The incoming occupant is supplied under its own id, so it is not swept in.
    """
    return (set(phase2b_result.get("churned_billing_accounts", []))
            | {m["household"] for m in phase2b_result.get("home_move_outs") or []})

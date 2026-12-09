"""The fabric physics IN the settlement path — W1_11/W1_12 -> the shipped demand seam.

Knowledge: docs/market_research/what_rdsap_and_sap_publish_for_a_homes_fabric_by_age_band.md

PURPOSE
-------
`simulation.fabric_physics` (W1_11) and `simulation.premise_trace` (W1_12) built a
per-premise, physically-driven half-hourly trace, and `tools/couple_fabric.py`
measured the company's belief against it on a *side panel*. Neither reached the
demand path the company actually settles, bills and hedges on: that path still
rescales one national PC1 shape per customer per day. This module is the seam that
closes it. It turns a customer + the household register + the real weather archive
into the SAME `shape_fn(date_str) -> [48 kWh]` callable every term-pricing path in
`run_phase2b` already consumes, so the provider changes and no consumer does.

That is the whole of W1_11's stated L2->L3 step: with this wired, a company
capability (EAC estimation, hedging, billing, imbalance) faces the fabric world, and
the belief-vs-truth gap is a number measured on the SHIPPED path rather than on a
harness panel standing beside it.

GUARANTEES
----------
1. **No double count.** The trace already contains space heating fuel, hot water,
   appliances, lighting, base load, EV charging and PV generation. For a
   fabric-driven customer the legacy overlay stack — `build_demand_shape`'s HDD/CDD
   heating term, occupancy shape/volume, EV and solar, plus `run_phase2b`'s EPC
   consumption multiplier, ASHP uplift and overnight-EV overlay — is REPLACED, never
   stacked on top. `overlays_are_mutually_exclusive` is the failable control.
2. **No fail-open.** Eligibility is decided up front from real fields
   (`fabric_eligibility`). A customer that IS eligible and whose trace cannot be
   built RAISES; there is no `except: return legacy_shape` anywhere here. A date the
   archive does not cover raises rather than returning zeros — a settlement day of
   zero demand would price as a real (and free) day.
3. **The LCT timeline survives.** The household record changes across the window
   (boiler replacement, solar install, EV acquisition, income stress). The trace is
   generated in contiguous SEGMENTS of a constant household with the thermal state
   CHAINED across each boundary, while the behaviour profile and the away-day
   calendar are drawn ONCE over the whole window — so acquiring an EV cannot
   silently re-roll who lives there or when they go on holiday.
4. **Determinism / C-S2.** Everything here is a pure function of
   `(customer_id, household sequence, weather, seed)`. No global RNG is touched; the
   draws happen inside `premise_trace`'s own named substream.

WHY THIS SHAPE
--------------
The alternative — pushing fabric physics down into `demand_model.build_demand_shape`
— would have to invent a base shape to rescale and would keep the additive overlay
stack that is precisely the smoothing artefact being removed. Replacing the
*provider* at the `shape_fn` seam leaves settlement, billing, hedging and reporting
untouched, and makes the change reversible by one predicate
(`fabric_eligibility(...).is_eligible`).

R12 / R13 PRE-COMMITMENT (recorded BEFORE any downstream number was looked at)
-----------------------------------------------------------------------------
This is a BASELINE fidelity change, decided blind to company P&L. A real premise is
spikier than a rescaled national average and its annual level is set by its fabric
rather than by a declared EAC, so **imbalance cost and net margin will very likely
get WORSE, and per-customer volumes will move materially**. That is the correct
consequence of removing a smoothing artefact and an assumed level. It must not be
treated as a regression, and nothing here may be tuned to bring the old numbers
back (R12: the margin is a diagnostic, never a target).

EPISTEMIC NOTE
--------------
SIM-side generation only. This module imports no `company.*` or `saas.*` state. The
company continues to observe metered totals through its own interfaces; the fabric
parameters, the away-day calendar and the comfort constraint never cross the wall.
"""

from __future__ import annotations

import collections.abc as _abc
import contextlib
import datetime as dt
import math
from array import array
from dataclasses import dataclass, field
from typing import Callable, Mapping, Sequence

from sim.weather_world import WeatherWorld, WeatherWorldRefusal
from simulation.fabric_physics import (
    PERIODS_PER_DAY,
    DailyWeather,
    ThermalState,
    texture_is_not_a_rescaled_shape,
)
from simulation.household import Household

# THE HEADCOUNT THE CENSUS MARGINAL SETS, not the one bedrooms imply. Used in
# `build_fabric_series`, where the comment on the call records what it was measured to move.
# Imported from the physical layer rather than re-derived: two draws of one quantity is the defect
# `household_physical_layer.occupancy_band_for` already names, and a second copy here would be a
# third answer to "how many people live here".
from simulation.household_physical_layer import people_count_for
from simulation.premise_trace import (
    REFERENCE_ELECTRICITY_UNIT_PRICE_P_PER_KWH,
    REFERENCE_UNIT_PRICE_P_PER_KWH,
    ComfortConstraint,
    TraceWeatherDay,
    away_day_calendar,
    behaviour_profile_for,
    comfort_constraint_for,
    generate_premise_trace,
    load_trace_weather,
)

# The seed for the settlement-path traces. Distinct from `couple_fabric`'s panel
# seed (17) on purpose: the panel and the shipped book are different populations
# and must not accidentally share draws.
DEFAULT_TRACE_SEED = 2016


# ---------------------------------------------------------------------------
# Eligibility — decided up front, from real fields, with the reason recorded
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FabricEligibility:
    """Why a customer is (or is not) driven by fabric physics.

    The reason is carried rather than discarded so a customer silently dropping
    back to the legacy path is visible in the run, not inferred from its numbers.
    """

    customer_id: str
    is_eligible: bool
    reason: str


#: The leading phrase of the archive-breadth refusal, kept as a constant so a reader can group
#: the book's verdicts by it. What follows the colon NAMES THE SITE, and that is the whole point:
#: 213 occurrences of one identical sentence cannot tell anyone which archives to pull, which is
#: the state this refusal was in from the day it was written until 2026-09-16.
NO_ARCHIVE_REFUSAL = "no weather archive for this customer's location"


#: THE REMEDY SENTENCE, and it names a CELL because the archive is per-cell. It was
#: "sim/weather_data/{site}.csv does not exist -- pull that coordinate" until 2026-09-17, which
#: was an instruction to do the thing the director refused in writing: one download per property,
#: so that two households in one cell get two skies and any difference between them stops being
#: attributable to fabric. A refusal that names the wrong remedy is worse than one that names
#: none -- it recruits the reader into rebuilding the design. See `sim/weather_world.py`.
ADD_THE_CELL_REMEDY = ("add that CELL to the per-cell store "
                       "(`python3 -m tools.build_weather_world --build`), never a per-property pull")


def _no_archive_refusal(customer: Mapping, weather_site: str | None) -> str:
    """The archive-breadth refusal, naming the cell it could not read and where that cell is.

    A refusal is only useful to the person who has to CLEAR it. This one is cleared by extending
    the per-cell store, so it names the two things that needs -- which cell the premise resolved
    to, and the coordinate it resolved from -- and nothing else changes about the decision.

    The coordinate is reported as the premise carries it, never rounded or defaulted: a refusal
    that prints `(0.0, 0.0)` for a premise with no coordinate would send someone to pull the Gulf
    of Guinea. `lat`/`lon` absent is its OWN sentence, because that premise needs a coordinate at
    the draw and no build can help it.
    """
    location = customer.get("location") or {}
    lat, lon = location.get("lat"), location.get("lon")
    site = repr(weather_site) if weather_site else "no site (the resolver was not asked)"
    if lat is None or lon is None:
        return (f"{NO_ARCHIVE_REFUSAL}: resolved to {site}, and the premise carries no coordinate "
                f"(lat/lon are None), so NO PULL CAN CLEAR THIS ONE -- it needs a coordinate at "
                f"the draw first")
    return (f"{NO_ARCHIVE_REFUSAL}: resolved to {site} at ({lat}, {lon}), and the store holds no "
            f"complete weather for it -- {ADD_THE_CELL_REMEDY}")


def fabric_eligibility(
    customer: Mapping,
    household: Household | None,
    *,
    is_half_hourly_metered: bool,
    weather_available: bool,
    weather_site: str | None = None,
) -> FabricEligibility:
    """The eligibility predicate. Fabric-driven demand requires a DOMESTIC premise
    with a household record and a weather archive; everything else keeps the legacy
    provider and says so.

    Half-hourly-metered customers are excluded because their demand is READ from
    actual metered data, which outranks any generator — replacing a real read with a
    simulated trace would be a fidelity loss dressed up as a gain.
    """
    cid = str(customer.get("customer_id", ""))
    if not cid:
        raise ValueError("a customer record without a customer_id cannot be classified")
    if is_half_hourly_metered:
        return FabricEligibility(cid, False, "half-hourly metered: real reads outrank a generator")
    if household is None:
        return FabricEligibility(cid, False, "no household record in the register")
    if not household.is_residential:
        return FabricEligibility(cid, False, f"non-domestic premise ({household.property_type})")
    if household.bedrooms is None:
        return FabricEligibility(cid, False, "no bedroom count: the occupancy prior cannot be drawn")
    if not weather_available:
        return FabricEligibility(cid, False, _no_archive_refusal(customer, weather_site))
    return FabricEligibility(cid, True, "domestic premise with fabric parameters and local weather")


# ---------------------------------------------------------------------------
# Household segmentation — the LCT timeline, preserved
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HouseholdSegment:
    """A contiguous run of days over which the household record does not change,
    within a single calendar year.

    The calendar-year boundary is a segment boundary as well as a life-event one
    because the prebound response below is re-evaluated annually, when the household
    has had a year's worth of bills to react to.
    """

    household: Household
    year: int
    start_index: int
    end_index: int  # exclusive

    @property
    def n_days(self) -> int:
        return self.end_index - self.start_index


def household_segments(
    household_at_date: Callable[[str], Household | None], dates: Sequence[dt.date]
) -> list[HouseholdSegment]:
    """Split the window into contiguous runs of an unchanged household record within
    one calendar year.

    A life event (boiler replacement, solar install, EV acquisition, a change of
    income stress) starts a new segment, as does 1 January. Raises on an empty window
    or a missing household rather than returning an empty segment list — a book of no
    segments would generate a trace of no days and price as a customer who used
    nothing.
    """
    if not dates:
        raise ValueError("cannot segment an empty window")
    segments: list[HouseholdSegment] = []
    current: Household | None = None
    current_year = dates[0].year
    start = 0
    for index, day in enumerate(dates):
        household = household_at_date(day.isoformat())
        if household is None:
            raise ValueError(f"no household record on {day.isoformat()}: cannot build a fabric trace")
        if current is None:
            current = household
        elif household != current or day.year != current_year:
            segments.append(HouseholdSegment(current, current_year, start, index))
            current = household
            current_year = day.year
            start = index
    segments.append(HouseholdSegment(current, current_year, start, len(dates)))
    return segments


# ---------------------------------------------------------------------------
# The series
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FabricDemandSeries:
    """One customer's fabric-driven half-hourly demand across the whole window.

    `gross_electricity_kwh` is consumption BEFORE on-site PV, and
    `pv_generation_kwh` is the generation, kept separate so a caller that dispatches
    a battery can net them itself — exactly the composition the legacy path uses.
    """

    customer_id: str
    heating_commodity: str
    gross_electricity_kwh: dict[str, Sequence[float]]
    pv_generation_kwh: dict[str, Sequence[float]]
    gas_kwh: dict[str, Sequence[float]]
    segments: tuple[HouseholdSegment, ...]
    annual_electricity_kwh: float
    annual_gas_kwh: float
    constraint_by_year: dict[int, ComfortConstraint]
    """The comfort constraint each calendar year was generated under — the prebound
    response, recorded rather than discarded so it can be read back and judged."""
    gas_space_heating_kwh: dict[str, float] = field(default_factory=dict)
    """The part of each day's `gas_kwh` that is SPACE HEATING, the rest being hot water and
    cooking. Carried because the trace already knows the split and the seasonal gas fit
    (`household_demand_shape.seasonal_gas_split`) must read it, not regress it: a straight line
    of gas on HDD through a home whose heating switches off above its balance point pins the
    summer base far below what the trace burns (SYN-2016-005: 1.9 fitted against 6.3 kWh/day
    burned in July), and settlement then bills a 5,000 kWh home 42 kWh a summer month."""

    def dates(self) -> list[str]:
        return sorted(self.gross_electricity_kwh)


def build_fabric_series(
    *,
    customer_id: str,
    household_at_date: Callable[[str], Household | None],
    weather: Sequence[TraceWeatherDay],
    latitude_deg: float,
    seed: int = DEFAULT_TRACE_SEED,
    reference_unit_price_p_per_kwh: float = REFERENCE_UNIT_PRICE_P_PER_KWH,
    reference_electricity_unit_price_p_per_kwh: float = REFERENCE_ELECTRICITY_UNIT_PRICE_P_PER_KWH,
    price_response: bool = False,
) -> FabricDemandSeries:
    """Generate one customer's whole-window fabric trace, segment by segment.

    The behaviour profile and the away-day calendar are drawn ONCE, from the FIRST
    segment's household and over the FULL window, and passed into every segment: a
    life event changes the building and the money, never the occupants' routine or
    the holidays they had already booked. The thermal state chains across segment
    boundaries, so a boiler swap on 3 March does not reset the walls to setback.

    THE PREBOUND CHANNEL, FED
    -------------------------
    `premise_trace.comfort_constraint_for` already implements the bill-pressure half
    of the prebound response — and NO caller supplied `prior_year_bill_gbp`, so on the
    settlement path it was a live mechanism with a dead input: every household heated
    to full comfort no matter what its dwelling cost to run. That is what makes an
    uninsulated solid-wall detached simulate at its SAP-theoretical demand, which is
    precisely where the empirical prebound gap is largest.

    So each calendar year's constraint is built from the PREVIOUS year's heating
    bill, computed here from the trace's own kWh at a published reference price. The
    first year has no prior bill and is generated unconstrained, which is honest: the
    household has not yet had one. No coefficient of the response is touched — 0.35
    per unit of bill pressure and the £1,200 affordability reference are
    `premise_trace`'s, fixed before any number in this book was looked at, and
    re-tuning either to move an outcome would be the R12 defect this note exists to
    forbid.

    TWO SIMPLIFICATIONS, REGISTERED
    -------------------------------
    (1) the reference price is FIXED, so the prebound bill does not see the
    2021-22 crisis prices. The crisis response is the separate price-response leg
    below, at the cap rate rather than the tariff the company charged (that coupling
    belongs to W1_12, not to this seam); (2) an electrically heated premise's whole electricity
    is priced at the pre-crisis ELECTRICITY rate (`reference_electricity_unit_price_p_per_kwh`).
    Until 2026-12-01 it took the gas rate, so a 26 MWh storage home 'paid' £1,040, felt no
    pressure, and ran at two to four times SERL's level. A home whose heat reaches no register
    (oil, LPG, solid fuel) still prices its electricity at the gas rate, as before: that is wrong
    too, and it was left alone so the electric correction moved one variable.

    THE 2022 PRICE RESPONSE (`price_response`)
    ------------------------------------------
    When on, each day's gas and electricity are scaled by `price_response.household_multipliers`:
    a per-household SERL elasticity against the household's prior winter's cap rate. It is applied
    AFTER the trace, so the prebound bill above still reads the unscaled heating kWh. Feeding the
    cut back into next year's prebound bill would be a second variable. OFF by default here; the
    settled book takes it through `SETTLED_BOOK_PRICE_RESPONSE` at `build_fabric_series_for_site`.
    """
    if not weather:
        raise ValueError("cannot build a fabric series with no weather days")
    if not (reference_unit_price_p_per_kwh > 0 and reference_electricity_unit_price_p_per_kwh > 0):
        raise ValueError("the reference unit prices must be positive")
    dates = [day.date for day in weather]
    segments = household_segments(household_at_date, dates)

    # THE CENSUS-ANCHORED HEADCOUNT, and it reaches the settled book here for the first time
    # (2026-09-16). `behaviour_profile_for` has always ACCEPTED `people_count` and fell back to
    # an unsourced bedrooms table when a caller omitted it (deleted 2026-10-09; the fallback is
    # the census draw now, so this argument is belt and braces). The 2026-09-08 finding anchored the draw on ONS
    # TS017 and wired it into `household_physical_layer._profile_for` -- but not here, and THIS is
    # the path `run_phase2b` settles real money on. Measured over 2,000 residential premises off
    # the live draw, this one call was the whole gap:
    #
    #     one-person households   11.0% here   against   30.1% census-anchored and 30.1% ONS
    #     mean headcount           2.71 here   against    2.34 census-anchored and 2.37 ONS
    #
    # A BASELINE FIDELITY CHANGE, decided blind to P&L (R13). One-person households are the largest
    # single band in GB and the world settled a third of them: lowest annual volume, flattest
    # half-hourly shape, highest standing-charge share of bill, and the population most exposed to
    # the fixed-cost leg of the cap. The direction this moves margin was not looked at before the
    # change and is not a reason for it.
    profile = behaviour_profile_for(
        customer_id, segments[0].household, seed=seed,
        people_count=people_count_for(customer_id, segments[0].household.output_area,
                                      bedrooms=segments[0].household.bedrooms),
    )
    away = away_day_calendar(customer_id, profile, dates, seed=seed)

    # Each day is an `array('f')`, not a list of float objects: every trace in the book is alive
    # at the run's peak (the end of the settlement loop), so only a smaller day lowers it. Float32
    # is 256 B a day against 464 B for `'d'`. It holds: a founders-only 40-founder leg settled
    # identical records to within 0.0001 kWh and 0.00002 GBP, inside the half-hourly register's
    # 0.001 kWh. Readers index, sum and zip; none mutates a day.
    gross: dict[str, array] = {}
    pv: dict[str, array] = {}
    gas: dict[str, array] = {}
    gas_space_heating: dict[str, float] = {}
    constraint_by_year: dict[int, ComfortConstraint] = {}
    heating_bill_gbp_by_year: dict[int, float] = {}
    state: ThermalState | None = None
    heating_commodity = ""
    for segment in segments:
        constraint = comfort_constraint_for(
            income_stress=segment.household.income_stress,
            prior_year_bill_gbp=heating_bill_gbp_by_year.get(segment.year - 1),
        )
        constraint_by_year[segment.year] = constraint
        trace = generate_premise_trace(
            premise_id=customer_id,
            household=segment.household,
            weather=weather[segment.start_index : segment.end_index],
            seed=seed,
            behaviour=profile,
            constraint=constraint,
            away_days=away,
            latitude_deg=latitude_deg,
            initial_state=state,
        )
        state = trace.final_state
        heating_commodity = trace.heating_commodity
        # Priced at the rate of the fuel the kWh was used in, so a mid-window boiler swap carries
        # each year at its own rate.
        p_per_kwh = (reference_electricity_unit_price_p_per_kwh
                     if heating_commodity == "electricity" else reference_unit_price_p_per_kwh)
        for day in trace.days:
            key = day.date.isoformat()
            gross[key] = array("f", day.electricity_kwh)
            pv[key] = array("f", day.pv_generation_kwh)
            gas[key] = array("f", day.gas_kwh)
            gas_space_heating[key] = (
                sum(day.heating_fuel_kwh) if heating_commodity == "gas" else 0.0
            )
            heating_bill_gbp_by_year[segment.year] = heating_bill_gbp_by_year.get(
                segment.year, 0.0) + (
                day.gas_total_kwh if heating_commodity == "gas" else day.electricity_total_kwh
            ) * p_per_kwh / 100.0

    if price_response:
        from simulation.price_response import household_multipliers

        multiplier = household_multipliers(customer_id, dates, seed=seed)
        for key in gross:
            m_gas, m_elec = multiplier["gas"][key], multiplier["electricity"][key]
            if m_gas != 1.0:
                gas[key] = array("f", (v * m_gas for v in gas[key]))
                gas_space_heating[key] *= m_gas
            if m_elec != 1.0:
                gross[key] = array("f", (v * m_elec for v in gross[key]))

    n_days = len(dates)
    return FabricDemandSeries(
        customer_id=customer_id,
        heating_commodity=heating_commodity,
        gross_electricity_kwh=gross,
        pv_generation_kwh=pv,
        gas_kwh=gas,
        segments=tuple(segments),
        annual_electricity_kwh=sum(sum(v) for v in gross.values()) / n_days * 365.25,
        annual_gas_kwh=sum(sum(v) for v in gas.values()) / n_days * 365.25,
        constraint_by_year=constraint_by_year,
        gas_space_heating_kwh=gas_space_heating,
    )


# ---------------------------------------------------------------------------
# Where the weather comes from — ONE SKY PER CELL
# ---------------------------------------------------------------------------

#: The five fields `DailyWeather` requires. A cell missing ANY of them on ANY day of the window is
#: refused whole rather than answered with a NaN: `fabric_physics` does arithmetic on all five, and
#: a NaN propagates to a kWh that is neither an error nor a number, settles, and prices.
TRACE_WEATHER_FIELDS = (
    "temperature_min_c",
    "temperature_max_c",
    "temperature_mean_c",
    "cloud_cover_pct",
    "wind_speed_mean_ms",
)

#: What `site_for` returns for a premise with no usable coordinate. NOT a cell id and deliberately
#: not shaped like one, so a marker can never be mistaken for a cell the store might hold.
NO_CELL_SITE = "no cell (the premise has no usable coordinate)"


class WeatherWorldSource:
    """`sim.weather_world` behind the accessors `fabric_providers_for_book` takes.

    WHY THIS EXISTS. The seam already took `weather_site_for`/`weather_available` callables, and
    `run_phase2b` filled them with "the customer_id whose `sim/weather_data/*.csv` covers this
    premise" — four files, so four of the book's premises settled on physics and the rest were
    refused. This class fills the same two callables from the per-cell store, which is not a
    wider version of the same thing but a different architecture:

        "The world exists, and a property reads its conditions from it... Two households in the
         same cell must experience identical weather -- that's what makes the difference in their
         demand attributable to fabric and people rather than to two separate downloads."

    So `site_for` returns a CELL, and every premise that snaps to one gets the identical list of
    days. `weather_days_for_two_premises_in_one_cell_is_the_same_sky` is the failable control.

    THE STORE IS READ ONCE. `WeatherWorld.load()` reads an 18 MB gzip; doing that per premise is
    the per-property design wearing a different coat, and it is why this is an object holding a
    loaded world rather than three module-level functions.
    """

    def __init__(self, world: WeatherWorld):
        self.world = world
        self._complete: dict[str, bool] = {}
        self._days: dict[str, list[TraceWeatherDay]] = {}

    @classmethod
    def load(cls) -> "WeatherWorldSource":
        return cls(WeatherWorld.load())

    def site_for(self, customer: Mapping) -> str:
        """The cell this premise reads, or a marker that is not a cell id.

        A marker rather than an exception because the caller's next move is to record WHY this
        premise is not fabric-driven, beside every other reason, in one verdict list.
        """
        location = customer.get("location") or {}
        lat, lon = location.get("lat"), location.get("lon")
        if lat is None or lon is None:
            return NO_CELL_SITE
        try:
            return self.world.cell_id_for(float(lat), float(lon))
        except WeatherWorldRefusal as exc:
            return f"no cell ({exc})"

    def available(self, site: str) -> bool:
        """Does the store hold a COMPLETE series for this cell?

        Completeness is asked over all five fields and every day, not over the cell's existence.
        The store's own validator counts 18 cells holding temperature and no wind, cloud or
        precipitation; `for_cell` answers for every one of them, with NaN in three columns. A
        membership test would call those cells available and hand `simulate_premise` a NaN.
        """
        if site in self._complete:
            return self._complete[site]
        try:
            rows = self.world.for_cell(site)
        except WeatherWorldRefusal:
            self._complete[site] = False
            return False
        ok = bool(rows) and all(
            _is_a_number(row.get(field)) for row in rows for field in TRACE_WEATHER_FIELDS
        )
        self._complete[site] = ok
        return ok

    def days(self, site: str, *, start: dt.date, end: dt.date) -> list[TraceWeatherDay]:
        """The cell's window as `TraceWeatherDay`s — memoised, so two premises in one cell get
        the SAME list object and cannot diverge even by a rounding step.

        Raises rather than truncating: a short window is a coverage refusal decided up front by
        `fabric_providers_for_book`, never a trace quietly generated over fewer days.
        """
        key = f"{site}|{start.isoformat()}|{end.isoformat()}"
        if key in self._days:
            return self._days[key]
        rows = self.world.for_cell(site, start=start.isoformat(), end=end.isoformat())
        days: list[TraceWeatherDay] = []
        for row in rows:
            missing = [f for f in TRACE_WEATHER_FIELDS if not _is_a_number(row.get(f))]
            if missing:
                raise WeatherWorldRefusal(
                    f"cell {site!r} has no {', '.join(missing)} on {row['date']} -- "
                    f"{ADD_THE_CELL_REMEDY}")
            date = dt.date.fromisoformat(row["date"])
            days.append(TraceWeatherDay(
                date=date,
                weather=DailyWeather(
                    day_of_year=date.timetuple().tm_yday,
                    temperature_min_c=row["temperature_min_c"],
                    temperature_max_c=row["temperature_max_c"],
                    temperature_mean_c=row["temperature_mean_c"],
                    cloud_cover_pct=row["cloud_cover_pct"],
                    wind_speed_mean_ms=row["wind_speed_mean_ms"],
                ),
            ))
        if not days:
            raise WeatherWorldRefusal(
                f"cell {site!r} holds no day between {start} and {end}")
        self._days[key] = days
        return days


def _is_a_number(value) -> bool:
    """A real float. `load_daily` writes NaN for an empty column, and `NaN != NaN` is the only
    thing that distinguishes it from a reading of zero -- which cloud cover legitimately is."""
    return isinstance(value, (int, float)) and value == value


def _archive_days(site: str, *, start: dt.date, end: dt.date) -> list[TraceWeatherDay]:
    """The legacy per-customer archive as a `weather_days_for`. Kept as the DEFAULT only because
    the tests and `tools/fabric_settlement_gap` still drive the seam with four archive sites; the
    settlement path passes `WeatherWorldSource.days` and `the_runner_reads_the_cell_store` is the
    control that says so."""
    return load_trace_weather(site, start=start, end=end)


#: Traces already built inside a `sharing_traces()` scope, keyed on every explicit input. None outside one.
_SHARED_TRACES: dict | None = None


@contextlib.contextmanager
def sharing_traces():
    """Let every `run_phase2b` inside this scope reuse a trace an earlier one built.

    The trace build is ~45 s of a forced 16-month run (137 premises; profiled 2026-10-02), and it
    is the same 45 s every time: the window, the households and the weather do not depend on what
    a test forces into the company. The key is all of those, so a run whose inputs differ builds its own.

    OPT-IN AND SCOPED, NOT A MODULE CACHE, because the inputs are not the whole state: the 2026-08-24
    note at the end of `fabric_physics` records a cache that served traces computed under one test's
    monkeypatched physics to another. Enter this only around runs that leave the physics alone.
    """
    global _SHARED_TRACES
    outer = _SHARED_TRACES
    _SHARED_TRACES = {} if outer is None else outer
    try:
        yield
    finally:
        _SHARED_TRACES = outer


#: THE SETTLED BOOK TAKES THE 2022 PRICE RESPONSE (2026-10-11). Graded before it was switched on:
#: SERL's winter 22/23 gas distribution reproduced (11.7%, IQR 0.4-20.7 against 10.78%, 1.19-22.44)
#: and nothing moves before April 2022 -- `docs/staging/records/SEAT_RESULT_A_PER_HOUSEHOLD_SERL_
#: ELASTICITY_GETS_THE_2022_GAS_DISTRIBUTION_AND_MISSES_ELECTRICITY_AND_THE_CALENDAR_YEAR_2026-10-11.md`.
#: A module constant rather than a literal at the call so the world's demand digest
#: (`world_home_identity.home_demand_identity`) can read which response the book settles on.
SETTLED_BOOK_PRICE_RESPONSE = True


def build_fabric_series_for_site(
    *,
    customer_id: str,
    household_at_date: Callable[[str], Household | None],
    weather_site: str,
    latitude_deg: float,
    start: dt.date,
    end: dt.date,
    seed: int = DEFAULT_TRACE_SEED,
    weather_days_for: Callable[..., list[TraceWeatherDay]] = _archive_days,
) -> FabricDemandSeries:
    """`build_fabric_series` against the real weather for a location.

    The weather read is deliberately not wrapped: a missing or short archive raises, because a
    trace built on invented weather would settle real money against a number with no meaning.
    """
    weather = weather_days_for(weather_site, start=start, end=end)
    if _SHARED_TRACES is not None:
        key = (
            customer_id,
            tuple(weather),
            tuple(household_at_date(day.date.isoformat()) for day in weather),
            latitude_deg,
            seed,
            SETTLED_BOOK_PRICE_RESPONSE,
        )
        if key not in _SHARED_TRACES:
            _SHARED_TRACES[key] = build_fabric_series(
                customer_id=customer_id,
                household_at_date=household_at_date,
                weather=weather,
                latitude_deg=latitude_deg,
                seed=seed,
                price_response=SETTLED_BOOK_PRICE_RESPONSE,
            )
        return _SHARED_TRACES[key]
    return build_fabric_series(
        customer_id=customer_id,
        household_at_date=household_at_date,
        weather=weather,
        latitude_deg=latitude_deg,
        seed=seed,
        price_response=SETTLED_BOOK_PRICE_RESPONSE,
    )


# ---------------------------------------------------------------------------
# The book-level provider set — ONE eligibility decision, shared by the runner
# and the measurement tool
# ---------------------------------------------------------------------------

# The two refusals below are NOT the same kind of thing, and conflating them is
# how a thrown switch un-throws itself in silence.
#
# A STRUCTURAL refusal (half-hourly metered, non-domestic, no household record) is
# a permanent property of the premise: that customer was never going to settle on
# fabric, and the legacy provider is the right answer forever.
#
# A COVERAGE refusal is a property of the ARCHIVE, not the premise. The premise is
# domestic, has fabric parameters and has local weather — it passed every
# structural test — and it is dropped back to the legacy rescaled-PC1 shape only
# because the weather file stops short of the settlement window. Extend the window
# by one day past the archive, or truncate the archive, and every fabric premise in
# the book silently reverts while `settlement_providers_match_eligibility` keeps
# returning True: nobody was declared eligible, so nobody failed to be switched.
# That is a FAIL-OPEN of exactly the R15 shape (a control that passes on an empty
# set), and it is why the marker exists and why the runner asserts on it separately.
COVERAGE_REFUSAL = "archive does not cover the settlement window"

# NEITHER STRUCTURAL NOR COVERAGE: the premise joins after the window ends, so it settles nothing
# in it and no trace is built. Only a run cut short of the book reaches this (a full window holds
# every win). It was a full-window trace per such premise, read by nothing but a registry EAC for
# an account that never settles: at 40 founders and an end of 2019-12-31, 461 of them held about
# 1 GB of the run's peak and 200 s of its wall time for an identical settled book
# (docs/staging/SEAT_FINDING_THE_TERM_LOOPS_MEMORY_THAT_SCALES_WITH_ACCOUNTS_IN_THE_BOOK_2026-10-07.md).
JOINS_AFTER_WINDOW_REFUSAL = "joins after the settlement window ends, so no trace is built"


# ---------------------------------------------------------------------------
# The trace's days on disk: what keeps the book's memory flat in its size
# ---------------------------------------------------------------------------

# WHY THE DAYS LEAVE THE HEAP (steer of 8 Dec 2026, "memory roughly flat in book size"). The holder
# census of 9 Dec named this module's output the largest thing a book holds: `fabric_series_by_customer`
# was 157 MB at 40 founders, 283 MB at 80 and 1,430 MB at 400, about 3.6 MB a premise. Each premise
# carries a whole-window trace (thermal state and the prior-year bill chain across years, so it is
# built whole), and every one is alive for the whole settlement loop. So the three day-arrays go to a
# file per premise under `SPILL_DIR` once built, and a day is read back with `pread` when settlement
# asks for it. The page cache holds what is hot, the kernel can reclaim it, and it is not the
# process's anonymous memory. Bytes are unchanged: a day is written and read as the same float32
# array, so every reader gets the values it got before. Not /tmp, which is tmpfs here and so is
# memory by another name.
#
# ON SINCE A BOOK SHOWED IT CHANGES NOTHING. The steer asked for off/on bit-identical on a book
# before it went live: prereg P14 (9 Dec, 40 founders, /var/tmp/se-spill-pair) read all 141
# top-level output keys' sha256 equal, off against on. `SE_TRACE_SPILL=0` keeps the heap path.
SPILL_DIR_DEFAULT = "/var/tmp"
SPILL_BY_DEFAULT = True


def _spill_enabled() -> bool:
    import os
    env = os.environ.get("SE_TRACE_SPILL", "").strip()
    return SPILL_BY_DEFAULT if not env else env != "0"


_INDEX_BY_KEYS: dict[tuple, dict[str, int]] = {}


def _shared_index(keys: tuple) -> dict[str, int]:
    """One date-to-row dict per distinct window, shared by every premise on it: a per-premise
    index of 3,650 ten-character keys would be a tenth of what the spill saves."""
    index = _INDEX_BY_KEYS.get(keys)
    if index is None:
        index = _INDEX_BY_KEYS[keys] = {k: i for i, k in enumerate(keys)}
    return index


class _TraceFile:
    """One premise's spilled days: `n_days` records of `n_cols` float32 rows of `width` values.
    Pickles as its path until the parent has opened and unlinked it; after that, its views pickle
    as plain dicts (`_SpilledDays.__reduce__`), so a copy never shares an fd it cannot own."""

    __slots__ = ("path", "width", "n_cols", "fd", "__weakref__")

    def __init__(self, path: str, width: int, n_cols: int):
        self.path, self.width, self.n_cols, self.fd = path, width, n_cols, None

    def __getstate__(self):
        if self.fd is not None:
            raise TypeError("an opened trace file is pickled through its views, as dicts")
        return (self.path, self.width, self.n_cols)

    def __setstate__(self, state):
        self.path, self.width, self.n_cols = state
        self.fd = None

    def open_and_unlink(self) -> None:
        import os
        import weakref
        if self.fd is None:
            self.fd = os.open(self.path, os.O_RDONLY)
            os.unlink(self.path)
            weakref.finalize(self, os.close, self.fd)

    def row(self, day: int, col: int) -> array:
        import os
        if self.fd is None:
            self.open_and_unlink()
        n = self.width * 4
        out = array("f")
        out.frombytes(os.pread(self.fd, n, (day * self.n_cols + col) * n))
        return out


class _SpilledDays(_abc.Mapping):
    """`date_str -> array('f')`, read from a `_TraceFile`: a read-only stand-in for the dict
    `build_fabric_series` fills, with its keys in the same order. Each read is a fresh array;
    readers index, sum and zip and none mutates a day (the note at `build_fabric_series`)."""

    __slots__ = ("_file", "_index", "_col")

    def __init__(self, file: _TraceFile, index: dict[str, int], col: int):
        self._file, self._index, self._col = file, index, col

    def __getitem__(self, key: str) -> array:
        return self._file.row(self._index[key], self._col)

    def __contains__(self, key) -> bool:
        return key in self._index

    def __iter__(self):
        return iter(self._index)

    def __len__(self) -> int:
        return len(self._index)

    def __reduce__(self):
        # Unopened (a forked worker handing its result back): the file travels by path. Opened:
        # the copy is a plain dict, never a second owner of this process's fd.
        if self._file.fd is None:
            return (_SpilledDays, (self._file, self._index, self._col))
        return (dict, (list(self.items()),))


class _HeatingByDay(_abc.Mapping):
    """`gas_space_heating_kwh` as one float64 array on the shared index: exact, since a Python
    float is a double, at 8 bytes a day against about 60 in a dict."""

    __slots__ = ("_values", "_index")

    def __init__(self, values: array, index: dict[str, int]):
        self._values, self._index = values, index

    def __getitem__(self, key: str) -> float:
        return self._values[self._index[key]]

    def __contains__(self, key) -> bool:
        return key in self._index

    def __iter__(self):
        return iter(self._index)

    def __len__(self) -> int:
        return len(self._index)

    def __reduce__(self):
        return (_HeatingByDay, (self._values, self._index))


def spill_series(series: FabricDemandSeries, directory: str) -> FabricDemandSeries:
    """The same series with its three day-dicts on disk, or the series unchanged when its days are
    not one rectangular block (keys that differ between commodities, or a day not `PERIODS_PER_DAY`
    long): a refusal to spill is a heap-held series, never a different one."""
    import dataclasses
    import os
    import tempfile

    cols = (series.gross_electricity_kwh, series.pv_generation_kwh, series.gas_kwh)
    keys = tuple(series.gross_electricity_kwh)
    if not keys or any(tuple(c) != keys for c in cols[1:]):
        return series
    if (series.gas_space_heating_kwh and tuple(series.gas_space_heating_kwh) != keys):
        return series
    if any(len(c[k]) != PERIODS_PER_DAY or getattr(c[k], "typecode", None) != "f"
           for c in cols for k in keys):
        return series
    fd, path = tempfile.mkstemp(prefix=f"se-trace-{series.customer_id}-", suffix=".f32",
                                dir=directory)
    with os.fdopen(fd, "wb") as fh:
        for k in keys:
            for c in cols:
                c[k].tofile(fh)
    file = _TraceFile(path, PERIODS_PER_DAY, len(cols))
    index = _shared_index(keys)
    heating = series.gas_space_heating_kwh
    if heating:
        heating = _HeatingByDay(array("d", (heating[k] for k in keys)), index)
    return dataclasses.replace(
        series,
        gross_electricity_kwh=_SpilledDays(file, index, 0),
        pv_generation_kwh=_SpilledDays(file, index, 1),
        gas_kwh=_SpilledDays(file, index, 2),
        gas_space_heating_kwh=heating,
    )


def open_spilled(series: FabricDemandSeries) -> None:
    """Open a spilled series' file in THIS process and unlink it, so nothing is left on disk
    however the run ends. A heap-held series is left alone."""
    days = series.gross_electricity_kwh
    if isinstance(days, _SpilledDays):
        days._file.open_and_unlink()
        # Each forked worker's result arrives as its own pickle, carrying its own copy of the
        # index; re-intern it here or the sharing `_shared_index` promises is lost at the fork.
        index = _shared_index(tuple(days._index))
        for view in (series.gross_electricity_kwh, series.pv_generation_kwh, series.gas_kwh,
                     series.gas_space_heating_kwh):
            if isinstance(view, (_SpilledDays, _HeatingByDay)):
                view._index = index


def fabric_providers_for_book(
    *,
    customers: Sequence[Mapping],
    household_at_date: Callable[[str, str], Household | None],
    is_half_hourly_metered: Callable[[Mapping], bool],
    weather_site_for: Callable[[Mapping], str],
    weather_available: Callable[[str], bool],
    latitude_for: Callable[[Mapping], float],
    start: dt.date,
    end: dt.date,
    seed: int = DEFAULT_TRACE_SEED,
    weather_days_for: Callable[..., list[TraceWeatherDay]] = _archive_days,
) -> tuple[dict[str, FabricDemandSeries], list[FabricEligibility]]:
    """Decide, ONCE for the whole book, which customers settle on fabric physics,
    and build their traces.

    `run_phase2b` (which settles real money in the sim) and
    `tools/fabric_settlement_gap` (which reports what switching does) must not be
    able to disagree about who is fabric-driven — a measurement of a different
    population from the one that settles is not a measurement of the switch. So the
    predicate, the segmentation and the trace generation all live here and both
    callers pass their own accessors in.

    COVERAGE IS PART OF ELIGIBILITY, decided up front. A customer whose weather
    archive does not span the whole settlement window is recorded INELIGIBLE with
    that reason and keeps the legacy provider, rather than being handed a
    `shape_fn` that raises on the first uncovered day halfway through a run. This
    is not the fail-open the module forbids: nothing silently substitutes a shape,
    the refusal is decided before any settlement happens, and the reason is carried
    into the run's own record where an unexplained population drop is visible.

    Returns `(series_by_customer_id, eligibility_for_every_customer)`. The second
    element covers EVERY customer passed in, eligible or not, so a caller can log
    the reason a premise is not fabric-driven instead of inferring it from an
    absence.
    """
    if end < start:
        raise ValueError(f"an empty settlement window ({start}..{end}) has no providers")
    window = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]

    # TWO PASSES, SO THE TRACES CAN BE BUILT IN PARALLEL. The first decides eligibility (cheap, in
    # order); the second builds every eligible trace in forked workers (`fork_map`), and the third
    # assembles in the original order. Same verdicts, same order, same traces: each trace is seeded
    # per premise. `SE_FORK_WORKERS=1` is the serial path, kept for the control that compares them.
    planned: list[tuple] = []
    verdicts: list = []
    for customer in customers:
        cid = str(customer.get("customer_id", ""))
        site = weather_site_for(customer)
        verdict = fabric_eligibility(
            customer,
            household_at_date(cid, start.isoformat()),
            is_half_hourly_metered=is_half_hourly_metered(customer),
            weather_available=weather_available(site),
            weather_site=site,
        )
        if not verdict.is_eligible:
            verdicts.append(verdict)
            continue
        joins = customer.get("acquisition_date")
        if joins and str(joins)[:10] > end.isoformat():
            verdicts.append(FabricEligibility(
                cid, False, f"{JOINS_AFTER_WINDOW_REFUSAL}: joins {str(joins)[:10]}, the window "
                f"ends {end.isoformat()}"))
            continue
        planned.append((cid, site, customer, verdict, len(verdicts)))
        verdicts.append(None)  # this slot is filled below, so the verdicts keep customer order

    spill_dir = None
    if _spill_enabled():
        import os
        import tempfile
        spill_dir = tempfile.mkdtemp(prefix="se-fabric-traces-",
                                     dir=os.environ.get("SE_TRACE_SPILL_DIR") or SPILL_DIR_DEFAULT)

    def _build(plan: tuple) -> FabricDemandSeries:
        series = _build_on_heap(plan)
        return series if spill_dir is None else spill_series(series, spill_dir)

    def _build_on_heap(plan: tuple) -> FabricDemandSeries:
        cid, site, customer, _, _ = plan
        return build_fabric_series_for_site(
            customer_id=cid,
            household_at_date=lambda d, _cid=cid: household_at_date(_cid, d),
            weather_site=site,
            latitude_deg=latitude_for(customer),
            start=start,
            end=end,
            seed=seed,
            weather_days_for=weather_days_for,
        )

    from simulation.fork_map import fork_map

    try:
        built = fork_map(_build, planned)
        for series in built:
            open_spilled(series)
    finally:
        if spill_dir is not None:
            import shutil
            shutil.rmtree(spill_dir, ignore_errors=True)
    series_by_customer: dict[str, FabricDemandSeries] = {}
    for (cid, site, customer, verdict, slot), series in zip(planned, built):
        if not series_covers_window(series, window):
            verdicts[slot] = FabricEligibility(
                cid,
                False,
                f"{COVERAGE_REFUSAL}: weather archive {site!r} does not cover the "
                f"whole settlement window {start.isoformat()}..{end.isoformat()}",
            )
            continue
        series_by_customer[cid] = series
        verdicts[slot] = verdict
    return series_by_customer, verdicts


# ---------------------------------------------------------------------------
# The seam itself
# ---------------------------------------------------------------------------


def fabric_shape_fn(
    series: FabricDemandSeries,
    commodity: str = "electricity",
    *,
    battery_dispatch: Callable[[list[float], list[float], str], list[float]] | None = None,
) -> Callable[[str], list[float]]:
    """A `shape_fn(date_str) -> [48 kWh]` backed by the fabric trace.

    Contract-identical to `run_phase2b._weather_adjusted_shape_fn`'s return value,
    which is the point: every consumer (deemed/flex/fixed term pricing, demand
    response, settlement) keeps working unchanged.

    Electricity is returned NET of on-site PV and floored at zero, matching the
    legacy provider's treatment of solar. `battery_dispatch(gross, generation,
    date_str)` is the one composition left to the caller, because the battery is
    the single asset the trace generator does not model.

    A date outside the trace RAISES. The legacy provider falls back to an
    unadjusted base shape when weather is missing; doing the same here would settle
    a physically-driven customer against a national average for that day and hide it
    in the totals.
    """
    if commodity not in ("electricity", "gas"):
        raise ValueError(f"unknown commodity {commodity!r}")

    def shape_fn(date_str: str) -> list[float]:
        if commodity == "gas":
            try:
                return list(series.gas_kwh[date_str])
            except KeyError:
                raise KeyError(
                    f"{series.customer_id}: no fabric trace for {date_str}"
                ) from None
        try:
            gross = series.gross_electricity_kwh[date_str]
            generation = series.pv_generation_kwh[date_str]
        except KeyError:
            raise KeyError(f"{series.customer_id}: no fabric trace for {date_str}") from None
        if battery_dispatch is not None:
            return [max(0.0, v) for v in battery_dispatch(list(gross), list(generation), date_str)]
        return [max(0.0, g - p) for g, p in zip(gross, generation)]

    return shape_fn



#: Why a registry EAC is read off the home's own trace rather than drawn from a band. Kept as
#: the reason string the run prints beside each settled value, so a reader of the log can tell
#: an own-reads EAC from a trailing-year one that had to borrow the first year of the window.
OWN_READS_TRAILING = "trailing 365 days of its own metered import before acquisition"
OWN_READS_FIRST_YEAR = (
    "first 365 days of its own metered import: acquisition is within a year of the window's "
    "start, so the trailing year is outside the weather the world holds -- a stable-use proxy, "
    "right in level, wrong in which winter it saw"
)
OWN_READS_LAST_YEAR_HELD = (
    "last 365 days of the trace: the join is after the window ends, so the account never "
    "settles here and only a truncated run reaches this"
)


def registry_eac_from_own_reads(
    shape_fn: Callable[[str], list[float]],
    trace_dates: Sequence[str],
    acquisition_date: str,
) -> tuple[float, str]:
    """The EAC a gaining supplier is handed for a settled home: that home's own recent use.

    BSCP504 v53.0: the NHHDC recomputes the EAC from each read's Annualised Advance (s3.3.11,
    App. 4.9) and the new NHHDC takes "the latest EAC" from the old supplier (s3.2.6.51), so a
    class average is only for a meter with no history. Every premise this world draws is a
    settled, existing dwelling, so its registry EAC is its trailing-year import -- NOT a TDCV
    band drawn before and independent of the dwelling, which is what put 1,600-2,500 kWh on
    electrically heated homes using 10-20 MWh
    (docs/staging/SEAT_FINDING_A_SETTLED_HOMES_EAC_IS_ITS_OWN_SMOOTHED_READS_AND_THE_WORLD_DRAWS_IT_BLIND_TO_THE_DWELLING_2026-10-01.md).

    IMPORT, through the same `shape_fn` settlement uses: net of PV and the battery, which is
    what the meter recorded. A LAG-ONLY model with ZERO READ ERROR. App. 4.9 smooths AAs, so a
    real EAC lags a change of use by a read period or two and carries estimation error; nothing
    published sizes that error (gap 4 of `what_a_supplier_holds_to_size_a_direct_debit.md`), so
    none is invented here. Returns `(kwh, basis)`.
    """
    dates = sorted(trace_dates)
    if len(dates) < 365:
        raise ValueError(
            f"a registry EAC needs a year of the home's own reads; the trace holds {len(dates)} days"
        )
    after_trace = (dt.date.fromisoformat(dates[-1]) + dt.timedelta(days=1)).isoformat()
    window_close = min(acquisition_date, after_trace)
    window_open = (dt.date.fromisoformat(window_close) - dt.timedelta(days=365)).isoformat()
    if window_open < dates[0]:
        return sum(sum(shape_fn(d)) for d in dates[:365]), OWN_READS_FIRST_YEAR
    trailing = [d for d in dates if window_open <= d < window_close]
    basis = OWN_READS_TRAILING if window_close == acquisition_date else OWN_READS_LAST_YEAR_HELD
    return sum(sum(shape_fn(d)) for d in trailing) * 365 / len(trailing), basis

# ---------------------------------------------------------------------------
# R15-failable controls
#
# Each RAISES on insufficient input rather than passing vacuously, and each has a
# named mutation in tests/simulation/test_fabric_demand_path.py that makes it fire.
# ---------------------------------------------------------------------------


# The legacy overlays a fabric-driven customer must NOT also receive, because the
# trace already contains each of them. Named rather than described so the control
# below compares against a list, not against a docstring.
LEGACY_OVERLAYS = (
    "hdd_heating_uplift",
    "epc_consumption_multiplier",
    "ashp_electricity_uplift",
    "overnight_ev_overlay",
    "solar_generation_offset",
    "occupancy_shape_and_volume",
)


def overlays_are_mutually_exclusive(
    fabric_driven: bool, applied_overlays: Sequence[str]
) -> bool:
    """GUARANTEE 1, as a failable predicate: True iff a fabric-driven customer
    received NONE of the legacy overlays.

    It FIRES the moment the wiring stacks the physical trace on top of an overlay
    that already accounts for the same energy — the double-count that would make a
    fabric-driven customer's bill silently wrong in the customer's favour or the
    company's. An unrecognised overlay name RAISES rather than passing: a control
    that ignores what it does not recognise is fail-open.
    """
    unknown = [name for name in applied_overlays if name not in LEGACY_OVERLAYS]
    if unknown:
        raise ValueError(f"unrecognised overlay(s) {unknown}: cannot judge the double-count")
    if not fabric_driven:
        return True
    return not applied_overlays


# The provider names a settled customer's demand can have come from. Named rather
# than described so the control below compares against a list.
FABRIC_PROVIDER = "fabric_physics"
LEGACY_PROVIDER = "legacy_pc1_rescaled"
METERED_PROVIDER = "hh_metered_reads"
DEMAND_PROVIDERS = (FABRIC_PROVIDER, LEGACY_PROVIDER, METERED_PROVIDER)


def settlement_providers_match_eligibility(
    provider_by_customer: Mapping[str, str],
    eligibility: Sequence[FabricEligibility],
) -> bool:
    """THE SWITCH ITSELF, as a failable predicate: True iff every customer the
    eligibility pass declared fabric-driven actually SETTLED on the fabric
    provider, and no other customer did.

    This is the control the wiring needed and did not have. `fabric_eligibility`
    deciding a customer is eligible has never made `run_phase2b` use the trace —
    the branch that chooses the provider is separate code, and a switch that is
    declared but not thrown reads identically to one that is thrown from
    everywhere except the settled numbers. It FIRES on a branch that computes the
    eligibility and then keeps the legacy shape, and on a branch that hands a
    fabric shape to a customer with no trace.

    Raises on an unrecognised provider name, on an empty book, and on a customer
    that SETTLED without ever being classified: a control that ignores what it
    cannot classify reports a clean switch on a book it did not check. The
    converse — a classified customer that never settled — is legitimate (a
    successor customer gated behind a churn event that did not fire) and is
    simply not judged.
    """
    unknown = sorted({p for p in provider_by_customer.values() if p not in DEMAND_PROVIDERS})
    if unknown:
        raise ValueError(f"unrecognised demand provider(s) {unknown}: cannot judge the switch")
    if not provider_by_customer:
        raise ValueError("a book with no settled customers is not a switched book")
    judged = {v.customer_id: v for v in eligibility}
    unclassified = sorted(set(provider_by_customer) - set(judged))
    if unclassified:
        raise ValueError(
            f"customers {unclassified} settled without an eligibility verdict: "
            "cannot judge whether the switch reached them"
        )
    for cid, provider in provider_by_customer.items():
        if (provider == FABRIC_PROVIDER) != judged[cid].is_eligible:
            return False
    return True


def rebind_fabric_verdict_to_new_home(
    customer_id: str,
    destination_series: FabricDemandSeries | None,
    *,
    series_by_customer: dict[str, FabricDemandSeries],
    verdicts: list[FabricEligibility],
) -> None:
    """A leg that MOVES WITH US takes its new home's trace AND its new home's verdict, in place.

    Eligibility is a verdict on the premise, so the two travel together or the settled book carries
    a fabric trace under a "not eligible" verdict (or the reverse), and
    `settlement_providers_match_eligibility` stops the run. That happened on fresh seeds 61110-61112
    (e71d5c1db) when the relocation copied the trace inline and left the old verdict behind; it is a
    function so a fast test can reach it -- the only other witness is a multi-minute fresh-seed run.
    """
    verdicts[:] = [v for v in verdicts if v.customer_id != customer_id]
    if destination_series is not None:
        series_by_customer[customer_id] = destination_series
        verdicts.append(FabricEligibility(
            customer_id, True, "moved with us: the destination home's fabric trace"))
    else:
        series_by_customer.pop(customer_id, None)
        verdicts.append(FabricEligibility(
            customer_id, False, "moved with us: the destination home has no fabric trace"))


def coverage_refusals(eligibility: Sequence[FabricEligibility]) -> list[str]:
    """The customers that would have settled on fabric physics but for the weather
    archive stopping short of the settlement window.

    Separated from `settlement_providers_match_eligibility` on purpose: that control
    asks "did the switch reach everyone it was DECLARED for", and this one asks "was
    the declaration itself quietly emptied". A book where every fabric premise was
    coverage-refused satisfies the first control perfectly — nobody was declared, so
    nobody was missed — while settling the entire book on the rescaled national
    shape the switch exists to replace.

    Raises on an empty verdict list rather than returning `[]`: a book nothing was
    judged on has not been checked, and reporting "no coverage refusals" for it is
    the fail-silent half of the same defect.
    """
    if not eligibility:
        raise ValueError("no eligibility verdicts: the book was never judged for coverage")
    return sorted(
        v.customer_id
        for v in eligibility
        if not v.is_eligible and v.reason.startswith(COVERAGE_REFUSAL)
    )


def settled_shape_is_physically_textured(
    shape_fn: Callable[[str], list[float]],
    dates: Sequence[str],
    *,
    max_day_multiplicity: int | None = None,
) -> bool:
    """THE CONTROL ON THE SHAPE SETTLEMENT ACTUALLY RECEIVES, and the one the other
    two cannot be: they judge the LABEL and the DECLARATION, this judges the NUMBERS.

    `settlement_providers_match_eligibility` asks whether the customers declared
    fabric-driven carry the fabric provider name, and `coverage_refusals` asks
    whether that declaration was quietly emptied. BOTH PASS UNCHANGED on a book
    where `fabric_shape_fn` returns the rescaled national shape for every premise —
    the provider string is assigned by the same branch that builds the callable, so
    a label can never disagree with itself. That is the fail-open this closes: a
    switch is only thrown if the series arriving at settlement is texturally
    different from the artefact it replaces, and nothing on the shipped path
    checked that.

    WHY IT IS NOT ENOUGH THAT `fabric_physics` ALREADY CHECKS TEXTURE. The L1.5
    control `texture_is_not_a_rescaled_shape` runs inside the physics module on the
    RAW trace. Between that point and settlement the series passes through PV
    netting, battery dispatch and a zero floor (`fabric_shape_fn`), each of which
    can flatten or degenerate a day, and none of which is covered upstream. L3 for
    this atom is the claim that the company SETTLES on physics, so the control has
    to stand at the settlement seam and consume the same callable
    `run_phase2b` hands to term pricing — not a value computed beside it.

    Reuses the physics module's own measured threshold rather than inventing a
    second one, so there is exactly one definition of "this is a rescaled shape".

    Raises rather than passing on: fewer than two days (nothing to compare), a
    non-finite value, or an all-zero book (a premise settling at zero demand every
    day is not a textured premise, and `max(0.0, ...)` in `fabric_shape_fn` makes
    that reachable rather than theoretical).
    """
    if len(dates) < 2:
        raise ValueError(
            "a settled shape cannot be judged for texture on fewer than two days"
        )
    days: list[list[float]] = []
    for date_str in dates:
        day = list(shape_fn(date_str))
        if len(day) != 48:
            raise ValueError(
                f"settled shape for {date_str} has {len(day)} periods, not 48: "
                "this is not a settlement shape"
            )
        if any(not math.isfinite(v) for v in day):
            raise ValueError(
                f"settled shape for {date_str} contains a non-finite value: "
                "a NaN compares False against every threshold, so it must be "
                "rejected before the texture test, not by it"
            )
        days.append(day)
    if not any(v > 0.0 for day in days for v in day):
        raise ValueError(
            "every settled period is zero across the sampled window: a premise that "
            "settles at zero demand has no texture to judge and is not fabric-driven"
        )
    return texture_is_not_a_rescaled_shape(days, max_day_multiplicity=max_day_multiplicity)


def untextured_premises_within_a_textured_book(
    verdicts: Sequence[tuple[str, bool]], *, min_share: float = 0.5,
) -> list[str]:
    """The premises whose settled shape failed `settled_shape_is_physically_textured`, NAMED, for a
    book that is textured as a whole -- or an AssertionError if it is not.

    ASKED OF THE BOOK, NOT OF EACH PREMISE, for the reason `the_switch_reaches_the_book` records for
    the volume control, which this mirrors and shares its floor with. `run_phase2b` raised on the
    first untextured premise; that was the right shape for a fabric population of four, where one
    failure meant the switch was largely unthrown. A 4,000-founder book has ~1,200 fabric premises
    and on 2026-10-06 ONE of them (`SYN-2016-4264`) failed and aborted the run. One premise in
    1,200 is not an unthrown switch: the defect this control exists for -- a rescaled base shape
    reaching settlement because the switch is labelled and not thrown -- recurs on every premise by
    construction, so it fails a majority and still aborts here.

    NOT SILENCE. Every failing premise is returned by name for the run to print and record; a
    minority failure is a FINDING about that premise, not a pass. Whether a lone failure is a
    false positive of the 28-day recurrence test or a real degenerate premise is not established
    by this function and is not assumed.

    Raises ValueError on an empty book: a texture verdict over no premises is undefined, and
    returning [] would pass exactly the book the switch reached nobody in.
    """
    if not verdicts:
        raise ValueError(
            "no premise settles on the fabric provider, so whether the book's settled shape is "
            "physically textured is undefined -- an empty population cannot answer it"
        )
    untextured = sorted(cid for cid, textured in verdicts if not textured)
    if not the_switch_reaches_the_book([textured for _, textured in verdicts], min_share=min_share):
        raise AssertionError(
            f"{len(untextured)} of {len(verdicts)} fabric premise(s) settle a shape that is a "
            "rescaled base shape, not physics: the switch is labelled but not thrown across the "
            f"book. Untextured: {untextured[:12]}"
        )
    return untextured


def the_switch_moves_the_settled_volume(
    fabric_shape_fn_: Callable[[str], list[float]],
    legacy_shape_fn: Callable[[str], list[float]],
    dates: Sequence[str],
    *,
    min_relative_change: float = 0.02,
) -> bool:
    """THE CONTROL ON WHETHER THE SWITCH IS INERT, and the one no sibling can be.

    Its three siblings judge the LABEL (`settlement_providers_match_eligibility`),
    the DECLARATION (`coverage_refusals`) and the TEXTURE
    (`settled_shape_is_physically_textured`). ALL THREE STAY GREEN on a book whose
    fabric premises settle exactly the volume the legacy provider would have given
    them: a textured shape that happens to integrate to the same annual kWh is
    texturally perfect and economically invisible. A demand-generator switch that
    moves no volume has not reached the book, whatever the provider string says.

    WHY THIS EXISTS, and it is not hypothetical. On 2026-08-03 a tick concluded from
    two published run artefacts that this switch "moves no premise volume, no
    imbalance cost and no margin", and held the level on that. The conclusion was
    wrong -- both artefacts were on the SAME side of the switch -- but nothing in the
    control set could say so, because no control compared the two providers against
    each other. The measurement was left to whoever happened to diff two run outputs
    by hand, and the hand was wrong. That is a CONTROL SET hole, not a control
    defect, and it is the second one this atom has had of exactly that shape.

    Compares ANNUAL-SCALE TOTALS, not shapes: the question is whether the settled
    volume moves, and a relative change is the only form of it that carries no
    pinned figure (R12 -- this asserts a relationship, never a target, and is
    deliberately indifferent to the SIGN and SIZE of the move beyond a floor that
    separates a real change from float noise).

    Raises rather than passing on: an empty window, a non-finite value on either
    provider, or a legacy total of zero (no denominator, so no relative change is
    definable -- the fail-open a bare `!=` would walk straight into).
    """
    if not dates:
        raise ValueError(
            "an empty window cannot show whether the switch moved the settled volume"
        )
    if min_relative_change <= 0.0:
        raise ValueError(
            "a non-positive threshold makes this control unfailable: any float "
            "difference would pass it"
        )

    def _total(shape_fn: Callable[[str], list[float]], which: str) -> float:
        total = 0.0
        for date_str in dates:
            day = list(shape_fn(date_str))
            if any(not math.isfinite(v) for v in day):
                raise ValueError(
                    f"the {which} provider returned a non-finite value for "
                    f"{date_str}: a NaN total compares False against every "
                    "threshold, so it must be rejected before the test, not by it"
                )
            total += sum(day)
        return total

    fabric_total = _total(fabric_shape_fn_, "fabric")
    legacy_total = _total(legacy_shape_fn, "legacy")
    if legacy_total <= 0.0:
        raise ValueError(
            "the legacy provider settles zero volume across the sampled window: "
            "there is no baseline to measure the switch against, and dividing by it "
            "would pass every book"
        )
    return abs(fabric_total - legacy_total) / legacy_total >= min_relative_change


def the_switch_reaches_the_book(verdicts: Sequence[bool], *, min_share: float = 0.5) -> bool:
    """Did the switch move the settled volume across the BOOK, not merely somewhere in it?

    `the_switch_moves_the_settled_volume` answers for ONE premise, and `run_phase2b` used to
    raise on the first premise that said no. That was the right shape for a fabric population of
    four; over 91 premises it asserts a per-premise fidelity claim rather than the inertness one
    the control was written for. Measured over all 91 on 2026-09-17: every premise moves, median
    44%, and four move less than the 2% floor -- one of them C1, whose 1 km cell reads +1.19 C
    warmer than its old point archive, so its heating falls into GAS (-8.3%) and its electricity
    moves +0.45%. A gas-heated premise settling nearly the legacy ELECTRICITY volume is fidelity.

    THE FLOOR IS A MAJORITY AND NOT TODAY'S 96%, deliberately: keyed to "the switch reached the
    book", which is the property, rather than to this book's answer, which would go red the first
    time the world got more honest.

    Raises on an empty book rather than returning True. A switch nobody was eligible for is the
    fail-open this whole control set exists to refuse, and `vacuously reached` is not a reading.
    """
    if not verdicts:
        raise ValueError(
            "no premise settles on the fabric provider, so whether the switch moves the book's "
            "volume is undefined -- an empty population cannot answer it, and returning True "
            "would pass exactly the book where the switch reached nobody"
        )
    if not (0.0 < min_share <= 1.0):
        raise ValueError(
            f"a share of {min_share} makes this control unfailable or unsatisfiable: it must "
            "name a real fraction of the book"
        )
    return sum(1 for moved in verdicts if moved) >= min_share * len(verdicts)


def prebound_channel_is_fed(series: FabricDemandSeries) -> bool:
    """GUARANTEE: the prebound response is a LIVE input on the shipped path, not a
    mechanism with a dead argument.

    True iff a premise whose bill exceeds the affordability reference actually
    tightened its comfort constraint across the window. FIRES on the defect this
    seam was built to close — `prior_year_bill_gbp` left at None, so every household
    heats to full SAP comfort however expensive its dwelling is to run. It also fires
    if a future refactor stops threading the prior-year bill through.

    A premise whose bill never reaches the reference is legitimately unconstrained,
    so it is reported as satisfied — the control asks whether the CHANNEL works, not
    whether every household rations. Raises on a series with fewer than two years:
    a response to last year's bill is not observable in one year.
    """
    years = sorted(series.constraint_by_year)
    if len(years) < 2:
        raise ValueError("the prebound channel needs at least two years to be observable")
    intensities = [series.constraint_by_year[y].rationing_intensity for y in years]
    annual_bill = (
        series.annual_gas_kwh * REFERENCE_UNIT_PRICE_P_PER_KWH
        if series.heating_commodity == "gas"
        else series.annual_electricity_kwh * (
            REFERENCE_ELECTRICITY_UNIT_PRICE_P_PER_KWH
            if series.heating_commodity == "electricity" else REFERENCE_UNIT_PRICE_P_PER_KWH)
    ) / 100.0
    if annual_bill <= _AFFORDABLE_BILL_REFERENCE_GBP:
        return True
    return max(intensities) > intensities[0] + 1e-9


# `premise_trace.comfort_constraint_for`'s own affordability reference, restated
# here ONLY so this control can decide whether a premise should have responded.
# Drift between the two is caught by
# tests/simulation/test_fabric_demand_path.py::test_the_affordability_reference_has_not_drifted.
_AFFORDABLE_BILL_REFERENCE_GBP = 1200.0


def series_covers_window(series: FabricDemandSeries, dates: Sequence[dt.date]) -> bool:
    """True iff the trace has a shape for EVERY settlement day in the window.

    FIRES on a gap. A missing day is not a small error: `shape_fn` raises on it
    mid-run, and a provider that silently skipped days would bill a customer for a
    shorter year than they lived. Raises on an empty window rather than passing —
    covering no days is not coverage.
    """
    if not dates:
        raise ValueError("an empty window is not covered by anything")
    return all(day.isoformat() in series.gross_electricity_kwh for day in dates)


def trace_carries_half_hourly_texture(series: FabricDemandSeries) -> bool:
    """True iff the electricity series still has WITHIN-DAY structure once the
    trace reaches the seam — i.e. the seam did not flatten what Layer 1 generated.

    This is the seam's own plumbing guard, deliberately NOT a restatement of the
    harness's texture cell (which this module must not know about, let alone
    import): it fires if a plumbing bug — a daily total spread evenly across 48
    periods, a stale list reused for every day — drained the texture between the
    generator and the settlement path. Raises on a series too short to have a
    distribution.
    """
    days = list(series.gross_electricity_kwh.values())
    if len(days) < 2:
        raise ValueError("half-hourly texture needs at least two days")
    flat_days = 0
    for day in days:
        if len(day) != PERIODS_PER_DAY:
            raise ValueError(f"a settlement day must have {PERIODS_PER_DAY} periods, got {len(day)}")
        span = max(day) - min(day)
        mean = sum(day) / len(day)
        if mean <= 0.0 or span / mean < 0.10:
            flat_days += 1
    return flat_days == 0

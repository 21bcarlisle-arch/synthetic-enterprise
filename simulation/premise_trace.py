"""Premise trace generator — Layer 2 of the two-layer premise demand engine (W1_12).

Knowledge:
docs/market_research/the_half_hourly_texture_of_real_homes_electricity_read_from_low_carbon_london.md

PURPOSE
-------
Turn one premise's *behaviour* — who is in, when they heat, what they switch on,
when they go away, and how hard the bill is squeezing them — into per-premise
**half-hourly gas and electricity traces**, by driving W1_11's fabric physics
rather than by rescaling a stored national shape.

GUARANTEES
----------
1. **The separability contract is the hard requirement, and it is TESTED.**
   Layer 1 (`simulation.fabric_physics`) is a pure function of
   `(fabric, weather, assets, setpoint schedule)` and knows nothing of segments,
   engagement, psychology or tariffs. Layer 2's ENTIRE influence on Layer 1 is
   the three fields of `LayerTwoInputs` — setpoint schedule, gain profile `Phi_p`,
   and the income/comfort constraint. There is exactly ONE call into Layer 1 in
   this module (`fabric_physics.simulate_day`) and it is fed from that dataclass.
   Two controls make the contract falsifiable rather than conventional:
   `fabric_only_moves_level_and_character` and
   `behaviour_only_moves_timing_and_volume`.
2. **Texture is generated, never injected.** Nothing here adds per-period noise to
   an output series. Half-hourly texture comes from DISCRETE EVENTS with physical
   power ratings and durations (a kettle is 2.8 kW for three minutes; an oven is
   2 kW for three quarters of an hour) plus the Layer 1 burner duty cycle. An
   empty house is representable: on an away day the premise falls to base load,
   which is the only way L1.3's trough requirement can be met honestly.
3. **Determinism / C-S2.** Every draw comes from this module's OWN named seeded
   substream (`STREAM_NAME`), salted per premise AND per day, so (a) a draw here
   can never shift another subsystem's sequence, and (b) any single day is
   reproducible without replaying the days before it (thermal state excepted,
   which chains by design).

THE BLOCKING QUESTION THE FRAME TOLD US TO ANSWER FIRST — ANSWERED, MEASURED
---------------------------------------------------------------------------
The FRAME (`maturity_map.yaml`, W1_12, 2026-08-03) said the computational cost of
a per-premise 2R2C simulation across the full book "is plausibly the BINDING
constraint on this atom's design and may force an archetype-and-perturb approach
rather than true per-premise simulation. Answer it at this atom's FRAME close
before any BUILD shape is fixed."

`observed 2026-08-03, measured on the project hardware` (i5-13400F, CPython,
single core, real Open-Meteo archive `sim/weather_data/C1.csv`, 3,446 days,
four fabric archetypes): **0.438 s per premise-year**, 1.20 ms per premise-day,
25 us per settlement period. Spread across archetypes is small (0.42–0.48 s);
the cost is set by the 1,440 sub-steps/day, not by the fabric.

| book | premise-years | CPU cost | 16-thread wall |
|---|---|---|---|
| **9 distinct domestic premises (the book that actually exists)** | 85 | **37 s** | seconds |
| 18 records incl. gas twins | 170 | 74 s | seconds |
| 1,000 | 9,400 | 1.1 h | 4 min |
| 100,000 | 943,000 | 4.8 CPU-days | 7.2 h |

**Verdict: TRUE PER-PREMISE. Archetype-and-perturb is NOT taken.** The measured
headroom at the real book size is ~3 orders of magnitude (37 seconds against a
sim run measured in minutes), so cost cannot be the thing that decides this
atom's shape — and archetype-and-perturb has a *fidelity* cost that is fatal
here, not merely unattractive: sharing one Layer 1 solve between premises is
precisely the "clone one home N times" mutation the harness spec names as the
defect for L2.1 and L2.2. Buying speed we do not need with the exact defect the
programme exists to remove would be indefensible.

The decision is recorded so it can be RE-decided, not assumed: `PREMISE_YEAR_
SECONDS_MEASURED` + `estimate_book_cost()` make the cost model explicit and
re-measurable, and the crossing point is stated — per-premise stays under one
CPU-hour to ~870 premises over the ten-year window, and the generator is a pure
function per premise (no shared state), so a process pool is the first lever
long before archetyping is. Full working: `docs/design/PREMISE_TRACE_SIZING_AND_
BUILD_NOTE.md`.

GAS — HALF-HOURLY BY CONSTRUCTION, DAILY BY EVIDENCE (binding, from the FRAME)
-----------------------------------------------------------------------------
The 2R2C model produces `Phi_h` every step regardless, so the gas trace here is
half-hourly and truncating it would discard information the model already has.
But public anchor data for half-hourly DOMESTIC gas texture is far weaker than
for electricity, so the controls in this module hold gas to DAILY targets only —
annual level, seasonal ratio, per-home HDD-response gradient, day-to-day
variability. **Half-hourly gas texture is registered as an explicitly UNVALIDATED
SIMPLIFICATION** on the atom. That is a recorded refusal to claim fidelity
without an anchor, not an oversight.

R12 / R13 PRE-COMMITMENT (recorded BEFORE any downstream number was looked at)
-----------------------------------------------------------------------------
This is a BASELINE fidelity change decided blind to company P&L. Real premise
traces are spikier than a rescaled national average, so imbalance cost and margin
will very likely get WORSE when this is wired into the demand path. That is the
CORRECT consequence of removing a smoothing artefact and must not be treated as a
regression or tuned back. No band in this module is a target (R12).

ANCHOR INDEPENDENCE
-------------------
Ofgem TDCV (published typical domestic consumption values) and NEED are used to
JUDGE annual level and spread; they are never used to parameterise anything here.
The appliance catalogue is parameterised from equipment power ratings and usage
frequencies (`domain-knowledge`), which are not the same source. SAP/RdSAP
parameterises Layer 1 and judges nothing.

EPISTEMIC NOTE
--------------
SIM-side generation. It reads no `company.*` or `saas.*` state and exposes no
simulation internal: the company sees metered totals through its own interfaces,
never the `ComfortConstraint`, the away-day calendar or the appliance event list.
"""

from __future__ import annotations

import csv
import datetime as dt
import functools
import hashlib
import math
import random
from dataclasses import dataclass, field, replace
from pathlib import Path
from statistics import NormalDist
from typing import Iterable, Mapping, Sequence

from simulation.demand_model import heating_degree_days
from simulation.dwelling_records import children_count_for, composition_cuts_for
from simulation.fabric_physics import (
    DEFAULT_DEADBAND_C,
    DEFAULT_LATITUDE_DEG,
    PERIODS_PER_DAY,
    WHOLE_HOME_HEATED,
    DailyWeather,
    FabricParameters,
    HeatingSchedule,
    HeatSource,
    PartialHomeHeating,
    ThermalState,
    daylight_hours,
    fabric_parameters,
    flow_temperature_ceiling_kwh,
    flow_temperature_setting_for,
    heat_pump_cop,
    heat_source_for,
    heating_schedule_for,
    partial_home_heating_for,
    reconstruct_ambient_profile,
    reconstruct_irradiance_profile,
    simulate_day,
    solar_declination_deg,
    solar_elevation_sin,
    storage_charge_kwh,
)
from simulation.household import (
    BoilerAge,
    HeatingSystem,
    Household,
    IncomeStress,
    InsulationLevel,
    PropertyType,
)
from simulation.rng_substream import substream

STREAM_NAME = "W1_12_premise_trace"

PERIOD_HOURS = 0.5

# `observed 2026-08-03` — measured on the project hardware, four archetypes, the
# real 3,446-day weather archive. A MEASURED CONSTANT, not a budget or a target:
# it exists so the sizing decision above can be re-checked rather than believed.
PREMISE_YEAR_SECONDS_MEASURED = 0.438
PREMISE_YEAR_SECONDS_MEASURED_ON = "i5-13400F / CPython / single core / 2026-08-03"


# ---------------------------------------------------------------------------
# C-S2 — this module's own named substream
# ---------------------------------------------------------------------------


def _substream(base_seed: int, salt: str = "") -> random.Random:
    """An ISOLATED `random.Random` seeded from a STABLE sha256 of
    (`STREAM_NAME`::`salt`::`base_seed`).

    Shares no state with the global `random`, with W1_11's substream, or with any
    other subsystem, so no draw here can shift another sequence (C-S2).
    """
    return substream(STREAM_NAME, salt, base_seed)


def _base_seed_for(premise_id: str, seed: int | None) -> int:
    key = premise_id if seed is None else f"{premise_id}::{seed}"
    return int.from_bytes(hashlib.md5(key.encode("utf-8")).digest()[:8], "big")


def _require_finite(name: str, value: float) -> float:
    """Reject non-finite input FIRST — `abs(nan) <= tol` is False by luck, not by
    design, so every guard in this module rejects NaN/inf before comparing."""
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(float(value)):
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    return float(value)


# ---------------------------------------------------------------------------
# Weather input (the real daily archive, plus the day it fell on)
# ---------------------------------------------------------------------------

WEATHER_DATA_DIR = Path(__file__).resolve().parents[1] / "sim" / "weather_data"


@dataclass(frozen=True)
class TraceWeatherDay:
    """One archive day, carrying the CALENDAR date as well as the weather.

    Layer 2 needs the date that `DailyWeather` does not carry: weekday/weekend
    behaviour and the away-day calendar are day-of-week and year facts.
    """

    date: dt.date
    weather: DailyWeather

    @property
    def is_weekend(self) -> bool:
        return self.date.weekday() >= 5


def load_trace_weather(
    location_id: str,
    *,
    start: dt.date | None = None,
    end: dt.date | None = None,
    directory: Path | None = None,
) -> list[TraceWeatherDay]:
    """Read `sim/weather_data/{location_id}.csv` — the REAL Open-Meteo reanalysis
    archive (Historical Ground Truth). Raises if the file is absent: a missing
    weather file must FAIL, never silently produce an empty (vacuously passing)
    trace."""
    path = (directory or WEATHER_DATA_DIR) / f"{location_id}.csv"
    if not path.exists():
        raise FileNotFoundError(f"no weather archive for location {location_id!r} at {path}")
    days: list[TraceWeatherDay] = []
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            date = dt.date.fromisoformat(row["date"])
            if start is not None and date < start:
                continue
            if end is not None and date > end:
                continue
            days.append(
                TraceWeatherDay(
                    date=date,
                    weather=DailyWeather(
                        day_of_year=date.timetuple().tm_yday,
                        temperature_min_c=float(row["temperature_min_c"]),
                        temperature_max_c=float(row["temperature_max_c"]),
                        temperature_mean_c=float(row["temperature_mean_c"]),
                        cloud_cover_pct=float(row["cloud_cover_pct"]),
                        # sixth column of the archive since the fetch, read by nothing until
                        # 2026-09-06 -- see fabric_physics.SAP_REFERENCE_WIND_MS
                        wind_speed_mean_ms=float(row["wind_speed_mean_ms"]),
                    ),
                )
            )
    if not days:
        raise ValueError(f"weather archive {path} yielded no days in the requested window")
    return days


# ---------------------------------------------------------------------------
# Layer 2 — the behaviour profile (STRUCTURAL: drawn once per premise)
# ---------------------------------------------------------------------------

# `domain-knowledge` — UNSOURCED for the household quantity (empty-home days). Read
# 2026-12-12 against the published per-person figure (about 19 nights away a
# person-year in 2019, ONS Travel Trends + GBTS), which is a ceiling and not an
# anchor. The world's mean of 14.3 sits under it. But no home draws 0 (ABTA: ~12% of
# adults took no holiday), and 2020-21 draw the 2019 range. Register row
# days_away_from_home; SEAT_FINDING_EVERY_HOME_IS_AWAY_AND_2020_IS_AWAY_LIKE_2019.
_AWAY_DAYS_PER_YEAR_RANGE = (6, 26)
_AWAY_BLOCK_LENGTH_RANGE = (2, 12)
AWAY_SETPOINT_C = 12.0
"""Frost-protection setpoint while the premise is empty. Not zero: a real house
is left on frost protection, and asserting zero would make away days trivially
detectable in a way real meter data is not."""

# `domain-knowledge` — households keep HABITS, and the habit is the household's,
# not the nation's. Some homes sit down to eat at 17:30, some at 20:30, and each
# does so on MOST days. An appliance window like the washer's (14, 40) is the
# population ENVELOPE; it is not any single household's clock.
#
# Drawing each day's start uniformly from that envelope gives every home a
# different day-to-day timing but the SAME long-run centre — the envelope mean.
# In population terms that is a point mass, which is the identical defect L2.3
# exists to catch (`HEATING_PERIOD_WEIGHTS` as one national constant), one level
# subtler: it hides behind within-home variation instead of being visibly
# constant. The routine offset is what makes the centre the HOUSEHOLD'S.
#
# The systematic part is the part that has a reason: retired households eat
# earlier, commuting households later, and children pull the evening meal
# forward. The idiosyncratic part is everything else about a family's clock.
_ROUTINE_RETIRED_PERIODS = -1.5
_ROUTINE_COMMUTER_PERIODS = 1.0
_ROUTINE_CHILDREN_PERIODS = -0.5
_ROUTINE_IDIOSYNCRATIC_SD_PERIODS = 1.0
_MAX_ROUTINE_OFFSET_PERIODS = 3.0
"""+/- three half-hours. With an ~18:45 envelope centre that spans roughly
17:15-20:15, which is the realistic UK spread of the evening main meal. It is a
DIAGNOSTIC envelope drawn from domain knowledge, never a value chosen to move
L2.3 (R12) — the population sd it implies is a consequence, not a target."""


@dataclass(frozen=True)
class BehaviourProfile:
    """One premise's own behavioural structure. Drawn ONCE per premise from this
    module's substream — never re-drawn per period, so between-premise diversity
    is structural rather than sprinkled."""

    people_count: int
    children_count: int
    pensioner_present: bool
    someone_employed: bool
    wake_period: int
    """Half-hour index at which the household gets up on a weekday."""
    sleep_period: int
    """Last awake half-hour on a weekday. 48 and above is after midnight (see `occupancy_at`)."""
    weekend_shift_periods: int
    daytime_occupancy: float
    """Fraction of the working day for which somebody is at home."""
    away_days_per_year: int
    appliance_intensity: float
    """Sublinear scale on event rates with household size."""
    routine_offset_periods: float = 0.0
    """This household's habitual shift, in half-hours, of its discretionary
    activity relative to the national envelope — the home's own clock.

    Drawn ONCE per premise and applied every day, so it is a HABIT rather than
    noise: it moves the home's long-run centre, which is what distinguishes two
    households from each other, while leaving each home's day-to-day variation
    intact. It drives both fuels — a household that eats at 20:30 also heats at
    20:30 — so it is read by `draw_appliance_events`, `draw_dhw_events` and
    `daily_schedule` alike, and never re-drawn in any of them."""
    home_rate_factors: tuple[tuple[str, float], ...] = ()
    """This home's own use of an appliance against the average home of its size, drawn once
    (`ApplianceSpec.between_home_cv`). An appliance not named here is at 1.0."""

    @property
    def adult_count(self) -> int:
        return max(1, self.people_count - self.children_count)

    def home_rate_factor(self, appliance: str) -> float:
        return dict(self.home_rate_factors).get(appliance, 1.0)


def behaviour_profile_for(
    premise_id: str,
    household: Household,
    *,
    seed: int | None = None,
    people_count: int | None = None,
    children_count: int | None = None,
    pensioner_present: bool | None = None,
    someone_employed: bool | None = None,
) -> BehaviourProfile:
    """Draw a premise's behavioural structure.

    The existing segmentation fields (`people_count`, `children_count`,
    `pensioner_present`, `someone_employed`) attach UNCHANGED where a caller has
    them — the fabric layer must not fork the segmentation programme. Where the
    headcount is absent it is the book's own: `people_count_for_area`, the Census
    TS017 draw the settled run passes in (see the note at the branch below).
    """
    base = _base_seed_for(premise_id, seed)

    if people_count is None:
        # THE BOOK'S HEADCOUNT, not a second one (2026-10-09). This branch drew from an unsourced
        # bedrooms table (mean 3.02 on gas homes, 18.5% at 5+) while the settled run drew TS017
        # (2.29, 5.8%), so every instrument that built a profile-less trace measured a population
        # the book never settles -- the "+200 kWh gas level excess" was that population. One home,
        # one headcount, whichever door asks.
        from simulation.dwelling_records import people_count_for_area

        people_count = people_count_for_area(premise_id, household.output_area,
                                            bedrooms=household.bedrooms)
    people_count = max(1, int(people_count))
    if children_count is None:
        children_count = children_count_for(premise_id, people_count)
    children_count = max(0, min(int(children_count), people_count - 1))
    # ONE FUNCTION ANSWERS THESE THREE, for every reader — the same rule the headcount above is
    # under, and `children_count_for` just above closes the last of them (2026-09-23). The
    # children draw this module used to do here was `randint(0, people_count - 1)` above a size
    # guard of 3: uncited, flat where the Census conditional is bimodal, and disagreeing with it
    # in BOTH directions — no child was possible in a 2-person home against the Census's 8.7%,
    # and a 7-person home averaged 2.98 against 2.32. It is now the Census conditional itself.
    #
    # This module used to draw the two below here, on its own substreams, at an uncited 0.22 and
    # 0.25-given-a-pensioner, while `dwelling_records.build_properties` left them absent
    # altogether: one home, two answers, and the property record's answer was silence. Measured
    # over 2,000 premises before the change (2026-09-23), the local draw gave pensioner 0.2075 and
    # employed 0.8445 — and neither reproduces EFUS's own published all-household daytime headline
    # when fed back through its own cut rates (0.4002 and 0.3889 against a published 0.43), so the
    # book's composition was systematically less at-home-in-the-day than GB is. The delegate's
    # shares ARE that headline inverted, so both cuts reproduce it by construction.
    # A BASELINE FIDELITY CHANGE, DECIDED BLIND TO P&L (R13).
    if pensioner_present is None or someone_employed is None:
        drawn_pensioner, drawn_employed = composition_cuts_for(premise_id)
        if pensioner_present is None:
            pensioner_present = drawn_pensioner
        if someone_employed is None:
            someone_employed = drawn_employed

    rise = _substream(base, "rise")
    # Weekday rise 05:30–08:30, retire 21:30–23:30 (half-hour indices). The retire range is
    # UNSOURCED and CONTRADICTED: GB adults' mean sleep onset was 23:13–23:49 in 2000-01 (UKTUS),
    # a third still awake at 23:20 on a working weekday, and a household retires with its last
    # member. No household distribution for 2016–2025 is published, so none replaces it yet:
    # docs/market_research/when_gb_adults_go_to_sleep_read_from_the_uk_time_use_surveys.md.
    # The awake window now crosses midnight (`occupancy_at`), so a sleep_period past 47 is legal and
    # a replacement draw here would reach the small hours; 76f1679e6's arm could not, being clamped.
    wake_period = rise.randint(11, 17)
    sleep_period = rise.randint(43, 47)
    weekend_shift = rise.randint(1, 4)

    # Daytime occupancy: a pensioner or non-working household is largely in; a
    # fully-employed household largely out.
    occ = _substream(base, "daytime")
    if pensioner_present and not someone_employed:
        daytime = occ.uniform(0.70, 0.95)
    elif someone_employed and children_count == 0:
        daytime = occ.uniform(0.05, 0.35)
    else:
        daytime = occ.uniform(0.25, 0.65)

    away = _substream(base, "away_days").randint(*_AWAY_DAYS_PER_YEAR_RANGE)
    if pensioner_present:
        away = int(away * 0.7)

    # The household's own clock. Structural, drawn once, from its own substream:
    # two premises differ in WHEN they live, not only in how much they use.
    systematic = 0.0
    if pensioner_present and not someone_employed:
        systematic += _ROUTINE_RETIRED_PERIODS
    elif someone_employed:
        systematic += _ROUTINE_COMMUTER_PERIODS
    if children_count > 0:
        systematic += _ROUTINE_CHILDREN_PERIODS
    routine_offset = systematic + _substream(base, "routine").gauss(
        0.0, _ROUTINE_IDIOSYNCRATIC_SD_PERIODS
    )
    routine_offset = max(
        -_MAX_ROUTINE_OFFSET_PERIODS, min(_MAX_ROUTINE_OFFSET_PERIODS, routine_offset)
    )

    # Each appliance with a between-home spread draws its factor on its own substream, so adding one
    # moves no other draw.
    home_rate_factors = tuple(
        (spec.name, _home_rate_factor(_substream(base, f"home_rate::{spec.name}"), spec.between_home_cv))
        for spec in APPLIANCE_CATALOGUE
        if spec.between_home_cv > 0
    )

    return BehaviourProfile(
        people_count=people_count,
        children_count=children_count,
        pensioner_present=bool(pensioner_present),
        someone_employed=bool(someone_employed),
        wake_period=wake_period,
        sleep_period=sleep_period,
        weekend_shift_periods=weekend_shift,
        daytime_occupancy=daytime,
        away_days_per_year=away,
        # Sublinear in headcount, as EFUS/NEED volume scaling is.
        appliance_intensity=(people_count / 2.4) ** 0.6,
        routine_offset_periods=routine_offset,
        home_rate_factors=home_rate_factors,
    )


def _home_rate_factor(rng: random.Random, cv: float) -> float:
    """One home's factor at mean 1 and coefficient of variation `cv`.

    SIMPLIFICATION, a stated belief: the shape is lognormal. HES publishes the spread (an SD), not
    its shape; a rate is positive and right-skewed, and lognormal is the plainest law with both.
    """
    sigma = math.sqrt(math.log(1.0 + cv * cv))
    return math.exp(rng.gauss(-sigma * sigma / 2.0, sigma))


def away_day_calendar(
    premise_id: str,
    profile: BehaviourProfile,
    dates: Sequence[dt.date],
    *,
    seed: int | None = None,
) -> frozenset[dt.date]:
    """The premise's away days, drawn as BLOCKS (holidays are consecutive), from
    this module's own substream, per calendar year present in `dates`."""
    if not dates:
        raise ValueError("away_day_calendar needs at least one date")
    base = _base_seed_for(premise_id, seed)
    by_year: dict[int, list[dt.date]] = {}
    for date in dates:
        by_year.setdefault(date.year, []).append(date)

    away: set[dt.date] = set()
    for year, year_dates in by_year.items():
        if profile.away_days_per_year <= 0:
            continue
        rng = _substream(base, f"away::{year}")
        remaining = profile.away_days_per_year
        guard = 0
        while remaining > 0 and guard < 50:
            guard += 1
            length = min(remaining, rng.randint(*_AWAY_BLOCK_LENGTH_RANGE))
            start = rng.randrange(len(year_dates))
            for offset in range(length):
                if start + offset < len(year_dates):
                    away.add(year_dates[start + offset])
            remaining -= length
    return frozenset(away)


# ---------------------------------------------------------------------------
# Layer 2 — the PREBOUND / income-comfort constraint (a LIVE mechanism)
# ---------------------------------------------------------------------------

# `domain-knowledge` — the prebound effect (Sunikka-Blank & Galvin 2012; Firth et
# al. 2013): households in poorly-performing homes consume materially less than
# the standard-occupancy model predicts, because they UNDER-HEAT to manage the
# bill. Today that lives in this codebase as a hard-coded constant in
# `Household.epc_consumption_multiplier`'s docstring ("adjusted 50% toward 1.0
# for prebound effect") — a number, applied identically to every household in
# every year at every price. Here it becomes a MECHANISM: the household lowers
# its setpoint and shortens its heating hours, and the consumption reduction
# EMERGES from the physics instead of being multiplied on.
_MAX_SETPOINT_REDUCTION_C = 3.5
_MAX_COMFORT_HOURS_LOST = 0.45
_INCOME_STRESS_INTENSITY: dict[IncomeStress, float] = {
    IncomeStress.LOW: 0.05,
    IncomeStress.MODERATE: 0.40,
    IncomeStress.HIGH: 0.80,
}
# The price response is not here. A leg (`_PRICE_ELASTICITY = 0.45`, unsourced) sat here with no
# caller feeding it a price; it was deleted 2026-10-11 when the settled book took the per-household
# SERL elasticity in `simulation.price_response`, applied after the trace by `fabric_demand_path`.
REFERENCE_UNIT_PRICE_P_PER_KWH = 4.0
"""Pre-crisis domestic gas unit rate, at which `fabric_demand_path` prices last year's heating
bill for the prebound constraint. The household's own reference point, not a market datum.
UNSOURCED: on the cap model's basis it is 3.59p (see the electricity rate below), so it is ~11% high;
left alone so the electricity correction moves one variable."""


def _pre_crisis_electricity_unit_price_p_per_kwh() -> float:
    """The electricity counterpart of the gas reference, READ, not picked: the median single-rate
    direct-debit cap unit rate over the capped periods before the October 2021 rise, including VAT.

    Before this, an electric-heated home's whole electricity was priced at the 4.0p GAS rate, so a
    26 MWh storage home 'paid' £1,040, never felt bill pressure, and heated to SAP comfort at two to
    four times SERL's level. Knowledge:
    docs/market_research/what_an_electric_heated_home_paid_last_year_is_priced_at_electricity_rates_2026-12-01.md
    """
    import json
    from statistics import median

    from simulation.price_cap_enforcement import DOMESTIC_VAT_RATE

    artefact = (Path(__file__).resolve().parents[1] / "docs" / "domain_artefact_library"
                / "regulatory" / "ofgem_cap_unit_rate_composition.json")
    periods = json.loads(artefact.read_text())["by_payment_method"]["direct_debit"]["periods"]
    rates = [float(p["unit_rate_p_per_kwh_ex_vat"]) for p in periods
             if p.get("cap_in_force") and p["starts"] < _CRISIS_STARTS]
    if not rates:
        raise ValueError(f"{artefact}: no capped electricity period before {_CRISIS_STARTS}")
    return median(rates) * (1.0 + DOMESTIC_VAT_RATE)


#: The first cap period of the crisis (19.8p ex-VAT against 16-18p before it). "Pre-crisis" in the
#: gas constant's own definition ends here.
_CRISIS_STARTS = "2021-10-01"

REFERENCE_ELECTRICITY_UNIT_PRICE_P_PER_KWH = _pre_crisis_electricity_unit_price_p_per_kwh()
"""17.72p today. What an electric-heated home's prior-year bill is priced at, for the same
prebound constraint the gas rate feeds."""


def reference_unit_price_for(heating_commodity: str) -> float:
    """The prior-year bill's unit rate for a home heated by `heating_commodity`. Refuses an
    unknown commodity rather than pricing it at gas, which is the defect this exists to end."""
    if heating_commodity == "gas":
        return REFERENCE_UNIT_PRICE_P_PER_KWH
    if heating_commodity == "electricity":
        return REFERENCE_ELECTRICITY_UNIT_PRICE_P_PER_KWH
    raise ValueError(f"no reference unit price for heating commodity {heating_commodity!r}")


@dataclass(frozen=True)
class ComfortConstraint:
    """The income/comfort constraint — one of the exactly three things Layer 2
    hands Layer 1. Nothing in it is read from the thermal model."""

    rationing_intensity: float
    setpoint_reduction_c: float
    comfort_hours_retained: float

    @staticmethod
    def unconstrained() -> "ComfortConstraint":
        return ComfortConstraint(0.0, 0.0, 1.0)


def comfort_constraint_for(
    *,
    income_stress: IncomeStress,
    rationing_severity: float = 0.0,
    prior_year_bill_gbp: float | None = None,
    affordable_bill_gbp: float = 1200.0,
) -> ComfortConstraint:
    """The LIVE prebound response: income stress + (optionally) last year's bill
    -> how much comfort the household gives up.

    Every argument is something the HOUSEHOLD knows — its own circumstances and
    the bill it received. None of them is a fabric parameter,
    which is what keeps the separability contract one-way: Layer 2 never reads
    inside the thermal model. `prior_year_bill_gbp` is an OBSERVABLE (a bill the
    household was sent) and is therefore an INPUT here, not a live feedback loop;
    the across-year coupling that produces is real household behaviour and is
    recorded as such, not smuggled in as a fabric read.

    `rationing_severity` is the coupling to `simulation.self_rationing` — the
    hidden budget-driven "pay but don't heat" state. There the severity is applied
    as a scalar cut to annual kWh; here the same severity becomes the physical act
    that causes the cut.
    """
    _require_finite("rationing_severity", rationing_severity)
    _require_finite("affordable_bill_gbp", affordable_bill_gbp)
    if affordable_bill_gbp <= 0:
        raise ValueError("affordable bill must be positive")
    if not 0.0 <= rationing_severity <= 1.0:
        raise ValueError(f"rationing_severity must be in [0, 1], got {rationing_severity!r}")
    if income_stress not in _INCOME_STRESS_INTENSITY:
        raise ValueError(f"unknown income stress {income_stress!r}")

    intensity = _INCOME_STRESS_INTENSITY[income_stress]
    if prior_year_bill_gbp is not None:
        _require_finite("prior_year_bill_gbp", prior_year_bill_gbp)
        bill_pressure = max(0.0, prior_year_bill_gbp / affordable_bill_gbp - 1.0)
        intensity += 0.35 * bill_pressure
    # The self-rationing state is a stronger signal than either: it is already the
    # household having decided to stop heating.
    intensity = max(intensity, rationing_severity)
    intensity = max(0.0, min(1.0, intensity))

    return ComfortConstraint(
        rationing_intensity=intensity,
        setpoint_reduction_c=_MAX_SETPOINT_REDUCTION_C * intensity,
        comfort_hours_retained=1.0 - _MAX_COMFORT_HOURS_LOST * intensity,
    )


# ---------------------------------------------------------------------------
# Layer 2 — the appliance event stream (non-heating electricity texture)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ApplianceSpec:
    """One appliance's PHYSICS: a real power rating and a real duration.

    Texture is generated from these, never injected: a 2.8 kW kettle for three
    minutes IS 0.14 kWh in one half hour and nothing in the next.
    """

    name: str
    power_kw: float
    duration_hours: float
    events_per_day: float
    window: tuple[int, int]
    """Inclusive half-hour index range in which the event may start."""
    heat_fraction: float = 0.9
    """Share of the electricity that ends up as useful internal gain. Cooking
    extract and a vented dryer put much of it outside."""
    scales_with_people: bool = True
    one_person_rate_ratio: float = 1.0
    """The event rate in a one-person home as a share of the rate in a home of two or more."""
    between_home_cv: float = 0.0
    """The spread of a home's own rate around the average for its size, as a coefficient of
    variation. Drawn once per home (`BehaviourProfile.home_rate_factors`)."""
    load_by_hour: tuple[float, ...] | None = None
    """A measured 24-hour load curve. When set, the start is drawn across the window in
    proportion to it (`start_weights`), not uniformly."""


# `domain-knowledge` — HES (Intertek R66141, 2012) Table 14: an electric kettle uses 167 kWh/yr per
# owning household (n=243). At 0.14 kWh a boil (2.8 kW for three minutes) the world gave 223 over
# the first 200 drawn premises (seed 17). HES Fig 450 says which term ran high: 65% of boils use
# under 0.1 kWh and 98% under 0.2, so it is the boil, not the four a day. 0.14 x 167/223 = 0.105.
# The power stays at nameplate, so the boil is shorter: a part-filled kettle.
# Refitted 2026-10-09: 0.105 was fitted on the deleted bedrooms headcount (mean 3.02). HES Table 23
# gives the kettle year by household type as 141 / 153 / 185 / 167 / 178 (single pensioner, single
# non-pensioner, multiple pensioner, with children, multiple no-dependent): it does not grow with
# headcount, so the kettle no longer scales with people. Flat on the book's census headcount the year
# was 153.7 (3,000 homes, seeds 17/29/41), so 0.105 x 167/153.7 = 0.114, still inside Fig 450.
# docs/staging/SEAT_FINDING_THE_KETTLE_DOES_NOT_SCALE_WITH_HEADCOUNT_IN_HES_2026-10-09.md.
_KETTLE_KWH_PER_BOIL = 0.114
_KETTLE_KW = 2.8

# `domain-knowledge`, a stated belief with a range: a one-person home boils 0.61-0.84 as much as a
# home of two or more. Both ends come from the same 234 HES owners: the CAR report (DECC/DEFRA 2013,
# p.87) gives 116 against 189 (t -5.6), and Table 23's single types give 0.84. Why the cuts differ is
# a GAP only the microdata can settle; the world takes the midpoint. Above two people neither shows a
# headcount effect. The step rides on the count, not the boil: Fig 450 bounds the boil and nothing
# publishes the count, so the count of two-or-more homes is refitted (4.0 x 167/151.7 = 4.40) to keep
# the all-owner year at 167 (3,000 homes, seeds 17/29/41).
# docs/market_research/what_a_cooking_appliance_uses_in_a_year_hes_2012.md (2026-12-08 section).
_KETTLE_ONE_PERSON_RATIO_RANGE = (0.61, 0.84)
# The midpoint of the range above. docs/market_research/what_a_cooking_appliance_uses_in_a_year_hes_2012.md.
_KETTLE_ONE_PERSON_RATIO = 0.725
# 4.0 x 167 / 151.7: the count that holds HES Table 14's 167 under the step.
# docs/market_research/what_a_cooking_appliance_uses_in_a_year_hes_2012.md, 2026-12-08 section.
_KETTLE_BOILS_PER_DAY = 4.40

# `domain-knowledge` — homes differ in how much they boil, at a CV of 0.55 among owners of one size.
# The CAR report (DECC/DEFRA 2013, p.87) gives t-tests on HES kettle owners by household size; the SD
# they imply is 90-95 kWh/yr on all four rows, against a mean of 167. The world's only spread was
# day-to-day noise, 0.06. Drawn once per home at mean 1, so HES's 167 is kept.
# docs/market_research/what_a_cooking_appliance_uses_in_a_year_hes_2012.md (2026-12-08 sections).
_KETTLE_BETWEEN_HOME_CV = 0.55

# `domain-knowledge`, dated to 2022 on 2026-10-08. An electric oven's and hob's energy per use is
# HES's 2010-11 use carried to 2022 by DESNZ ECUK 2023 Electrical Products tables (A1/A2, per
# appliance, refreshed 2017): oven 120 -> 96 kWh/yr (x0.80), hob 232 -> 194 (x0.84). Only the ratio
# is carried; ECUK's levels are not HES's. The power stays at nameplate, so the use is shorter.
# Paired over 2,921 gas no-PV homes (seeds 17/29/41, C1 2022) the annual median fell 61 kWh, as
# pre-registered. Source: docs/market_research/the_seasonal_swing_of_a_gas_heated_homes_electricity.md.
_ECUK_OVEN_RATIO_TO_2022 = 0.80
_ECUK_HOB_RATIO_TO_2022 = 0.84
_HES_OVEN_HOURS_PER_USE = 0.75
_HES_HOB_HOURS_PER_USE = 0.35

# `domain-knowledge` — HES (Intertek R66141, 2012) §11.8 and Table 14: a microwave uses 56 kWh/yr per
# owning household (n=219), "throughout the day", mostly reheating. At 0.9 kW that is ~62 h of use a
# year; the world's 0.8 uses x 6 minutes gave 29 h and 26.3 kWh (3,000 homes, seeds 17/29/41). DOE's
# microwave TSD (ch.7, US, survey-scaled) puts use at 71 h/yr, so the gap is time in use, not power.
# No source splits time in use into uses x minutes: the use count carries it, because a six-minute
# use is already long for a reheat. 0.8 x 56/26.3 = 1.70. ECUK's microwave series is a 2010
# projection, so no dating ratio is applied.
# docs/staging/SEAT_FINDING_THE_MICROWAVE_LEVEL_IS_TIME_IN_USE_AGAINST_HES_56_2026-10-09.md.
_MICROWAVE_USES_PER_DAY = 1.70

# `domain-knowledge` — HES (Intertek R66141, 2012) Figs 404-408: the dishwasher's daily average load
# curve, W in each hour from 00:00, for each household type, read by eye to about +/-3 W. This is
# their unweighted mean, because HES publishes no weights for the types. It is spread over the day:
# 0.40 of the energy falls in 18:00-24:00, the peak is 19:00, and the mornings from 08:00 carry
# almost as much. The world used to start every cycle in 18:00-23:00, which put 0.92 of the
# dishwasher's energy there. HES dates the hour and ECUK has no time-of-use series, so this
# 2010-11 shape is the decade's.
# docs/staging/SEAT_FINDING_THE_EVENING_NON_COOKING_STACK_AGAINST_HES_TIME_OF_USE_2026-10-09.md.
_HES_DISHWASHER_W_BY_HOUR: tuple[float, ...] = (
    26.6, 11.6, 12.2, 14.6, 10.4, 6.6, 6.0, 20.4, 31.8, 41.8, 43.8, 37.6,
    32.6, 37.0, 41.2, 32.4, 24.6, 25.8, 42.2, 68.4, 57.6, 49.8, 41.0, 41.6,
)


# `domain-knowledge` — HES (Intertek R66141, 2012) Figs 432-433 (oven) and 440-441 (electric hob):
# each appliance's daily average load curve over its owning households, W in each hour from 00:00,
# read by pixel colour on the charts' own gridlines and weighted (5 workdays + 2 holidays) / 7. The
# oven peaks at 17:00 with 0.358 of its day in 18:00-24:00 and 0.378 before 16:00; the hob peaks at
# 18:00 with 0.410 (n=11 homes, so its shape is the thinner). Against HES's annual table the reading
# gives oven 272 kWh (290) and hob 275 (226): only the shape is used. The world used to start both
# uniformly from 16:00/16:30 to 21:00/21:30, which put none of either before 16:00.
# docs/staging/SEAT_FINDING_THE_EVENING_COOKING_HOUR_AGAINST_HES_2026-10-09.md.
_HES_OVEN_W_BY_HOUR: tuple[float, ...] = (
    3.7, 3.4, 4.1, 4.8, 3.5, 4.1, 9.6, 22.8, 27.9, 15.5, 19.1, 26.8,
    43.9, 33.3, 23.7, 34.6, 76.4, 120.1, 115.9, 67.1, 43.9, 20.5, 13.3, 6.0,
)
_HES_HOB_W_BY_HOUR: tuple[float, ...] = (
    1.2, 1.3, 3.5, 2.2, 1.6, 4.7, 7.4, 19.3, 35.5, 23.6, 23.2, 29.4,
    41.3, 48.5, 30.4, 19.1, 42.0, 109.9, 132.0, 79.0, 69.5, 21.4, 4.5, 2.3,
)


def daily_event_rate(spec: ApplianceSpec, profile: BehaviourProfile) -> float:
    """This home's events a day before the season and the weekend: the catalogue rate, scaled by the
    home's intensity if the appliance scales with people, by the one-person step if it has one, and by
    the home's own factor."""
    rate = spec.events_per_day * (profile.appliance_intensity if spec.scales_with_people else 1.0)
    rate *= profile.home_rate_factor(spec.name)
    return rate * spec.one_person_rate_ratio if profile.people_count == 1 else rate


def start_weights(spec: ApplianceSpec, lo: int, hi: int, offset: float) -> list[float]:
    """Weights over start periods `lo..hi` from `spec.load_by_hour`, on a clock moved by `offset`
    periods (the weekend shift plus the routine, as the window is moved).

    A load curve is where the ENERGY falls, and a cycle's energy is centred half its duration after
    it starts. So a start in period p is weighted by the curve at p + duration/2.
    SIMPLIFICATION: a shift, not a deconvolution. It moves the curve's centre to the right place and
    smooths it by one cycle length. HES's 00:00-06:00 delay-timer starts (about 0.10 of the energy)
    cannot happen, because a start is clamped to waking hours, so their weight goes to the rest.
    """
    assert spec.load_by_hour is not None and len(spec.load_by_hour) == 24
    lag = spec.duration_hours / 2 / PERIOD_HOURS
    return [
        spec.load_by_hour[int(math.floor((p + lag - offset) * PERIOD_HOURS)) % 24]
        for p in range(lo, hi + 1)
    ]


# `domain-knowledge` — nameplate ratings and usage frequencies. Judged (never
# parameterised) against Ofgem TDCV medium non-heating electricity, 2,700 kWh/yr.
# No cooking appliance scales with headcount: HES Table 23 shows none (oven 267/375/211/183/396 by
# household type, cooking total 422-505), and the oven's per-use level was fitted at unit intensity.
# docs/staging/SEAT_FINDING_THE_COOKING_CLASS_DOES_NOT_SCALE_WITH_HEADCOUNT_IN_HES_2026-10-09.md.
APPLIANCE_CATALOGUE: tuple[ApplianceSpec, ...] = (
    ApplianceSpec(
        "kettle", _KETTLE_KW, _KETTLE_KWH_PER_BOIL / _KETTLE_KW, _KETTLE_BOILS_PER_DAY, (12, 45),
        heat_fraction=0.95, scales_with_people=False, one_person_rate_ratio=_KETTLE_ONE_PERSON_RATIO,
        between_home_cv=_KETTLE_BETWEEN_HOME_CV,
    ),
    ApplianceSpec(
        "toaster", 1.1, 0.05, 0.8, (12, 20), heat_fraction=0.95, scales_with_people=False,
    ),
    ApplianceSpec(
        "microwave", 0.9, 0.10, _MICROWAVE_USES_PER_DAY, (20, 43), heat_fraction=0.8, scales_with_people=False,
    ),
    ApplianceSpec(
        "oven", 2.0, _HES_OVEN_HOURS_PER_USE * _ECUK_OVEN_RATIO_TO_2022, 0.55, (0, 47),
        heat_fraction=0.6, scales_with_people=False, load_by_hour=_HES_OVEN_W_BY_HOUR,
    ),
    ApplianceSpec(
        "hob", 1.8, _HES_HOB_HOURS_PER_USE * _ECUK_HOB_RATIO_TO_2022, 0.70, (0, 47),
        heat_fraction=0.6, scales_with_people=False, load_by_hour=_HES_HOB_W_BY_HOUR,
    ),
    ApplianceSpec("washing_machine", 0.55, 1.5, 0.60, (14, 40), heat_fraction=0.5),
    ApplianceSpec("dishwasher", 0.70, 1.5, 0.50, (0, 47), heat_fraction=0.5, load_by_hour=_HES_DISHWASHER_W_BY_HOUR),
    ApplianceSpec("tumble_dryer", 2.2, 0.70, 0.22, (16, 42), heat_fraction=0.3),
    ApplianceSpec("vacuum_iron", 1.2, 0.30, 0.25, (18, 40), heat_fraction=0.9),
)

#: The appliances whose run can move to another hour with no loss of the service: the load is a
#: cycle, not a need at the moment (a kettle or an oven is). W2_18's tariff-fit lever counts these and
#: the EV, and nothing else behavioural.
WET_APPLIANCES = frozenset({"washing_machine", "dishwasher", "tumble_dryer"})

# `domain-knowledge` — cooking and laundry have a SEASON; nothing else in the catalogue does.
# HES final report (Intertek R66141, 2012), 52-week seasonality curves fitted on the 26 year-long
# homes, each normalised to an annual mean of 1. Read by eye, ±0.05 on each factor, as
# (Dec–Feb mean, Jun–Aug mean):
#   Fig. 413, cooking (kettle, toaster, microwave, oven, hob): 1.09, 0.87
#   Fig. 359, washing/drying (washer, tumble dryer):           1.27, 0.86
# Source and read-off: docs/market_research/the_seasonal_swing_of_a_gas_heated_homes_electricity.md.
# The dishwasher and vacuum/iron are not on either curve, and audiovisual has no season (HES §13.1).
# That is also why `occupancy_at` stays unseasonal: being at home more in winter would show in the
# screens first, and HES measured them flat.
#
# SIMPLIFICATION: only the two seasons' means were read, so the factor is a step by meteorological
# season. Spring and autumn take the one value that keeps the annual mean at 1 (HES's own
# normalisation), so annual kWh, and with it the TDCV judgement, is unchanged by construction.
# The real curve is smooth, so the steps on 1 Mar, 1 Jun, 1 Sep and 1 Dec overstate the month-to-month
# jump at the boundaries and leave each season's mean right. Doing it properly would mean reading
# the 52 weekly points off the two figures.
_HES_SEASON_DJF_JJA: dict[str, tuple[float, float]] = {
    "cooking": (1.09, 0.87),
    "laundry": (1.27, 0.86),
}
_HES_SEASON_GROUP: dict[str, str] = {
    "kettle": "cooking",
    "toaster": "cooking",
    "microwave": "cooking",
    "oven": "cooking",
    "hob": "cooking",
    "washing_machine": "laundry",
    "tumble_dryer": "laundry",
}
# Days in each meteorological season of a 365-day year: DJF 90, JJA 92, MAM + SON 183.
_DJF_DAYS, _JJA_DAYS, _SHOULDER_DAYS = 90, 92, 183


def appliance_season_factor(name: str, month: int) -> float:
    """The HES season factor on one appliance's `events_per_day` in `month`; 1.0 for an
    appliance on no HES curve. A year's day-weighted mean is 1 for every appliance."""
    group = _HES_SEASON_GROUP.get(name)
    if group is None:
        return 1.0
    winter, summer = _HES_SEASON_DJF_JJA[group]
    if month in (12, 1, 2):
        return winter
    if month in (6, 7, 8):
        return summer
    return (365 - _DJF_DAYS * winter - _JJA_DAYS * summer) / _SHOULDER_DAYS

# `domain-knowledge` — the always-on load, and it is NOT a constant.
#
# A fridge and a freezer are THERMOSTATIC CYCLING devices: exactly the same class
# of mechanism as W1_11's boiler deadband, one level down. The compressor runs for
# part of a cycle whose length is not a whole number of half hours, so the
# overlap with each settlement period differs period to period AND drifts across
# days. That is where the overnight texture of a real home comes from — an empty
# house is not flat, it hums. Modelling this as a flat 0.075 kW would reproduce
# exactly the artefact this atom exists to remove (a smooth series), and adding
# noise instead would fail L1.5.
UNIFORM_STANDBY_KW = 0.025
"""Router, alarm, standby draws — genuinely constant. What EVERY home drew before W1_29's
always-on draw (below); kept for a caller that must hold the always-on load fixed."""

# `domain-knowledge` — A HOME'S ALWAYS-ON LOAD, drawn once per premise. Until W1_29 every home drew
# the same 25 W, so the world's base load sat in a 31–54 W band where real homes spread from about
# 16 W to 224 W. That spread is where the calmest real tenth comes from. EFUS 2011 §4.1, 79 monitored
# homes without electric space or water heating, power exceeded 90% of the time at 10-second
# resolution: median 90 W, mean 136 W
# (docs/market_research/what_appliances_an_english_home_owns_efus_2011_and_2017.md).
# SIMPLIFICATION: the shape is LOGNORMAL, fitted to those two published moments (σ = √(2 ln(mean ÷
# median)) = 0.909). EFUS publishes no quantiles. The check is out of sample: the drawn 60's base
# load, read by the p5-half-hour estimator, is [40, 58, 88, 143, 243] W at p10/p25/median/p75/p90,
# against [16, 40, 80, 136, 224] W in 313 Low Carbon London homes, which played no part in the fit.
# The ceiling is EFUS's own: no home's base can exceed its mean demand, and the largest mean hourly
# demand EFUS saw was 2,438 W. The EFUS base includes a gas boiler's ~3 W standby, which the world
# also draws as `BOILER_STANDBY_KW`, so a gas home carries ≤3 W twice. That is left as it stands.
_ALWAYS_ON_MEDIAN_KW = 0.090
_ALWAYS_ON_MEAN_KW = 0.136
_ALWAYS_ON_CEILING_KW = 2.438
_ALWAYS_ON_SIGMA = math.sqrt(2.0 * math.log(_ALWAYS_ON_MEAN_KW / _ALWAYS_ON_MEDIAN_KW))


def always_on_kw(base_seed: int) -> float:
    """This premise's constant always-on load in kW: the router, alarm, set-top boxes and
    everything left on standby. Drawn ONCE per premise from its own substream."""
    u = _substream(base_seed, "always-on").random()
    z = NormalDist().inv_cdf(min(max(u, 1e-12), 1.0 - 1e-12))
    return min(_ALWAYS_ON_CEILING_KW, _ALWAYS_ON_MEDIAN_KW * math.exp(_ALWAYS_ON_SIGMA * z))


# `domain-knowledge` (L2.4) — A HOME THAT LEAVES MORE ON ALSO USES MORE. Its active use (the
# people-scaled event rate, lighting kW and electronics kW) rides with its always-on draw as
# (always-on ÷ 90 W)^β. STATED BELIEF: EFUS 2011 §4.1 publishes base load (Fig 10) and mean demand
# (Fig 11) only as separately sorted charts, and no source states the coupling, so β is MEASURED,
# not cited. Low Carbon London Std homes, Jan–Apr 2013 (n 290), slope of ln(mean − p5) on ln(p5) is
# 0.459 (Jun–Aug 0.384). The same estimator on this world reads 0.11 at β 0 (its noise floor) and
# 0.444–0.475 at β 0.7, so β = 0.7. Out of fit: NEED 2026's within-cell log-sd 0.562 against the
# world's 0.54, and LCL's L2.4 5.38 against 4.6–5.1. Range 0.6–0.8
# (docs/market_research/the_half_hourly_texture_of_real_homes_electricity_read_from_low_carbon_london.md,
# 2026-10-15 build section). Without it, the world's between-home size was its always-on draw alone
# and L2.4 sat at 2.97.
_ACTIVE_USE_BETA = 0.7


def active_use_multiplier(standby_kw: float) -> float:
    """How much more (or less) a home with this always-on load uses actively than one at the
    90 W median. 1.0 at the median; a caller holding the old world fixed passes `active_use=1.0`."""
    return (standby_kw / _ALWAYS_ON_MEDIAN_KW) ** _ACTIVE_USE_BETA

_FROZEN_COMPARTMENT_TARGET_C = -18.0
"""EU Reg. 2019/2016 / IEC 62552-2 frozen-compartment target temperature."""


@dataclass(frozen=True)
class ColdApplianceSpec:
    name: str
    power_kw: float
    cycle_minutes: float
    duty: float
    cabinet_c: float
    """The temperature the compressor works AGAINST, and the reason `duty` cannot
    be a constant.

    Published, not chosen: EU Regulation 2019/2016 (and IEC 62552-2, which it
    references) sets the frozen-compartment target temperature at **-18 C**. Both
    appliances here have a frozen compartment, and in a domestic fridge-freezer a
    single compressor works against an evaporator held at freezer temperature, so
    -18 C is what sets the duty in both cases. Using the fresh-food target (+5 C)
    instead would make the ambient sensitivity roughly three times as steep; -18 C
    is therefore the CONSERVATIVE reading of the same regulation, which is the
    right bias for a coupling introduced to remove an artefact (R12 — the point is
    the mechanism, never the size of its effect on the statistic).
    """


COLD_APPLIANCES: tuple[ColdApplianceSpec, ...] = (
    ColdApplianceSpec("fridge_freezer", 0.090, 47.0, 0.32, _FROZEN_COMPARTMENT_TARGET_C),
    ColdApplianceSpec("freezer", 0.100, 61.0, 0.30, _FROZEN_COMPARTMENT_TARGET_C),
)

# `domain-knowledge` — WHICH OF THE STOCK A HOME OWNS. Until W1_29 every home owned all of it,
# so homes differed only in headcount and clock, and the texture of each was one home's shape scaled
# by occupants (corr(texture, kWh/day) −0.95 against LCL's −0.32). Read at source 2026-10-06 in
# docs/market_research/what_appliances_an_english_home_owns_efus_2011_and_2017.md:
#   * dishwasher, tumble dryer (incl. washer-dryer): EFUS 2011 Report 9 Tables 8 and 2, by persons
#     1, 2, 3, 4, 5+. EFUS 2017 gives the same gradient (one-person 27% / 43%).
#   * separate freezer: EFUS 2017 Table 4.1, 38.2% of homes. The fridge-freezer is kept in every
#     home (any freezer 93%, fridge 99%).
#   * microwave: EFUS 2017 Table 4.1, 89.7%; "did not vary by household characteristics". EFUS 2011
#     Table 14 gives 80-87% by persons, every CI overlapping, at a 2011 level seven points lower, so
#     its row is not used. HES's 56 kWh (`_MICROWAVE_USES_PER_DAY`) is per OWNING home.
#     SIMPLIFICATION: held at 2017 across the run, where it rose ten points 2011 -> 2017.
# SIMPLIFICATION: the freezer share is national. EFUS publishes "any freezer" by size, not the
# separate freezer, so a one-person home is drawn as likely as a five-person one to own one; the
# real gradient (any freezer 88% → 96–98%) says this overstates the small homes. And the draws are
# independent, where real ownership is correlated through income and tenure (dishwashers 24% →
# 74% across income quintiles in 2017). Neither survey publishes the joint, and the world has no
# income on a premise here. Each appliance's events per owner are unchanged: the catalogue rates
# were always per-owner, so the population's energy falls by what non-owners never used.
_OWNERSHIP_BY_PERSONS: dict[str, tuple[float, float, float, float, float]] = {
    "dishwasher": (0.19, 0.45, 0.47, 0.60, 0.48),
    "tumble_dryer": (0.49, 0.65, 0.66, 0.70, 0.65),
}
_SEPARATE_FREEZER_SHARE = 0.382
_MICROWAVE_SHARE = 0.897
FULL_STOCK: frozenset[str] = frozenset(
    spec.name for spec in (*APPLIANCE_CATALOGUE, *COLD_APPLIANCES)
)
"""Every appliance the module models: what every home owned before W1_29. For a caller that must
hold stock fixed, e.g. a matched pair that differs only in how it heats."""


def owned_stock(base_seed: int, people_count: int) -> frozenset[str]:
    """The appliances this premise owns, drawn ONCE per premise, each from its own substream so
    that owning one never shifts the draw for another. Names cover `APPLIANCE_CATALOGUE` and
    `COLD_APPLIANCES` together; anything without a published ownership rate is owned by all."""
    size = max(1, min(5, int(people_count))) - 1
    owned = set(FULL_STOCK)
    shares = {name: by_size[size] for name, by_size in _OWNERSHIP_BY_PERSONS.items()}
    shares["freezer"] = _SEPARATE_FREEZER_SHARE
    shares["microwave"] = _MICROWAVE_SHARE
    for name, share in shares.items():
        if _substream(base_seed, f"owns::{name}").random() >= share:
            owned.discard(name)
    return frozenset(owned)

# `domain-knowledge` — WHICH COOKING A GAS HOME DOES ON GAS. Until 2026-10-08 no cooking fuel was
# drawn, so every gas-DHW home ran the catalogue's electric oven and hob AND burned the full cooking
# gas: both fuels, every evening. Against SERL 2022 that was most of a 0.32 kWh/h evening excess.
# EFUS 2017 Fig 4.5, England: electric oven and hob 37%, electric oven and gas hob 33%, gas oven and
# hob 20%, another combination 9%. EFUS does not publish the split for homes with gas. EHS 2017 AT3.5
# puts 14.0% of homes without a gas meter. The INFERENCE, marked: every off-gas home cooks
# all-electric, so all of that 14.0% comes out of the 37%. SIMPLIFICATION: the unnamed 9% is
# renormalised away. Sources: docs/market_research/what_appliances_an_english_home_owns_efus_2011_and_2017.md,
# docs/market_research/mains_gas_is_a_meter_fact_not_a_grid_fact_need_2026.md.
_EFUS_2017_COOKING_FUEL: dict[frozenset[str], float] = {
    frozenset(): 0.37,                   # electric oven and hob
    frozenset({"hob"}): 0.33,            # electric oven, gas hob
    frozenset({"oven", "hob"}): 0.20,    # gas oven and hob
}
_EHS_2017_OFF_GAS_SHARE = 0.140
_ON_GAS = {
    fuel: share - (_EHS_2017_OFF_GAS_SHARE if not fuel else 0.0)
    for fuel, share in _EFUS_2017_COOKING_FUEL.items()
}
_GAS_HOME_COOKING_FUEL: dict[frozenset[str], float] = {
    fuel: share / sum(_ON_GAS.values()) for fuel, share in _ON_GAS.items()
}
"""Among homes with a gas supply: all-electric 30.3%, gas hob only 43.4%, all-gas 26.3%."""
_ANY_GAS_COOKING_SHARE = sum(v for k, v in _GAS_HOME_COOKING_FUEL.items() if k)


def gas_cooked(base_seed: int) -> frozenset[str]:
    """Which of `oven` and `hob` this premise cooks on gas, IF it has a gas supply. Drawn once per
    premise on its own substream, so the rest of the stock is unshifted. A caller with no gas
    supply must not ask: an off-gas home cooks electrically."""
    u = _substream(base_seed, "cooking-fuel").random()
    for combination, share in _GAS_HOME_COOKING_FUEL.items():
        if u < share:
            return combination
        u -= share
    return combination

# `domain-knowledge`, the hour dated 2026-10-09. A light can be on in daylight. CAR's re-analysis of
# HES (*Further analysis of the Household Electricity Survey: Lighting*, p.25) puts mean lighting at
# 24 W from April to September, 09:00-18:00 BST, against an annual mean of 59-63 W (518-550 kWh/yr).
# So summer-daytime lighting is 0.38-0.41 of the year's mean. The world lit nothing in daylight (0.02),
# which put 0.79 of lighting in 18:00-24:00 against HES Fig 245's 0.54. Awake and home in daylight, a
# light now switches with probability occupancy x this share. Both readings are linear in it: over 731
# gas no-PV homes (seeds 17/29/41, C1 2022), the summer-daytime mean was 0.4 + 40.0 x share W and the
# annual mean 17.2 + 17.8 x share W, so a ratio of 0.39 needs 0.19.
_DAYLIGHT_LIGHTING_SHARE = 0.19
# The annual level stays where 0.035 kW/person put it: daylight use is taken out of the dark hours, so
# this moves when light is used and not how much. The 2016-2025 level is not established (ECUK brackets
# 137-430 kWh/yr; docs/market_research/the_seasonal_swing_of_a_gas_heated_homes_electricity.md).
# docs/staging/SEAT_FINDING_THE_EVENING_NON_COOKING_STACK_AGAINST_HES_TIME_OF_USE_2026-10-09.md.
_LIGHTING_KW_PER_PERSON = 0.035 * 17.2 / (17.2 + 17.8 * _DAYLIGHT_LIGHTING_SHARE)
# `domain-knowledge`, dated to 2022 on 2026-10-08. HES (Intertek R66141, 2010-11) on-mode
# electronics per HOUSEHOLD is the annual (Table 26 AV 553, Table 29 computer 240 kWh) less the
# standby (Figs 501, 535): about 651-671 kWh/yr. Not 557: that is per-SITE power times hours. HES's
# stock is CRT/plasma and desktops; DESNZ ECUK 2023 Electrical Products tables carry it to 2022 at
# AV x0.52 and computing x0.70, about 370-382. The fall is almost all before 2016 (the ratio moves
# ~7% inside 2016-2025), so this is one level for the decade, not a trend. The load is linear in
# this constant: over gas-heated no-PV homes, seed 17, C1 2022, 0.055 gave a mean of 673, so 0.031
# gives about 379. Source: docs/market_research/the_seasonal_swing_of_a_gas_heated_homes_electricity.md.
_ELECTRONICS_KW_PER_PERSON = 0.031

# `domain-knowledge` — lighting and electronics are SWITCHED devices, and this is
# the same argument the note on `UNIFORM_STANDBY_KW` already makes for the fridge, just
# applied to the loads it was not applied to. A room is lit or it is not; a TV is
# on or it is not. Multiplying a per-person wattage by an occupancy fraction
# produces a load that is CONSTANT for the whole of an occupancy block — the
# quiet-afternoon signature `0.1453, 0.1453, 0.1536` — which is the smooth series
# this atom exists to remove, reappearing in the one place the module had not yet
# swept.
#
# Each unit is a two-state chain whose STATIONARY probability is the occupancy
# this module already computes, so the expected load in every period is EXACTLY
# what the continuous form produced. Level, annual kWh and the L2.5 aggregate
# reconciliation are therefore untouched by construction; only the texture
# changes. That is the difference between generating texture and injecting it.
_LIGHTING_UNITS_PER_PERSON = 2.0
"""Rooms lit at once. A three-person household lighting six rooms across an
evening is `domain-knowledge`, not a fitted count."""
_ELECTRONICS_UNITS_PER_PERSON = 2.0
"""Screens/devices drawing at once."""
_SWITCH_PERSISTENCE = 0.7
"""Lag-1 autocorrelation of a unit's on/off state: a mean dwell of
1/(1-0.7) = 3.3 half-hours, i.e. a light left on for about an hour and a half.
A DIAGNOSTIC of how long people leave things on, never a texture setting (R12)."""
_METABOLIC_GAIN_KW_PER_PERSON = 0.085


def _square_wave_on_hours(
    start_h: float, end_h: float, *, cycle_h: float, duty: float, phase_h: float
) -> float:
    """Hours for which a cycling compressor is ON within `[start_h, end_h)`.

    Exact, not sampled: the on-window of every cycle overlapping the settlement
    period is intersected with it. Determinism is structural — the phase is drawn
    once per premise, and nothing is re-drawn per period.
    """
    if cycle_h <= 0 or not 0.0 < duty <= 1.0:
        raise ValueError("cold-appliance cycle must be positive with duty in (0, 1]")
    on_h = 0.0
    first = math.floor((start_h - phase_h) / cycle_h)
    last = math.floor((end_h - phase_h) / cycle_h)
    for k in range(first, last + 1):
        cycle_start = phase_h + k * cycle_h
        on_start = cycle_start
        on_end = cycle_start + duty * cycle_h
        on_h += max(0.0, min(end_h, on_end) - max(start_h, on_start))
    return on_h


def switched_units_on(
    rng: random.Random,
    units: int,
    occupancy: float,
    state: int,
    *,
    previous_occupancy: float | None = None,
) -> int:
    """Step one period of a bank of `units` two-state switched loads.

    `occupancy` is the STATIONARY on-probability of each unit and `state` is how
    many were on last period. Transition probabilities are set so the chain's
    stationary distribution is Binomial(units, occupancy): within a block of
    constant occupancy the expected load is exactly the continuous form's value,
    and the persistence only decides HOW the same energy is arranged in time.

    When occupancy STEPS — the household wakes, leaves, comes home — the bank is
    re-seeded from the new stationary distribution instead of relaxing into it.
    That is both the physical moment (a step in occupancy IS everyone switching
    things on at once) and the only way the mean is preserved: a chain that
    relaxes with a 3.3-period time constant across a step spends the first few
    periods of every block below its own stationary level, which measured as a
    systematic -2.2% of non-heating electricity — a silent baseline drift, and
    the sort of thing R13 forbids far more firmly than it forbids being smooth.

    Raises on an occupancy outside [0, 1]: a probability that is not one must
    FAIL rather than be silently clipped into a plausible-looking load (R15).
    """
    if units < 0:
        raise ValueError("a bank cannot have a negative number of units")
    if not 0.0 <= occupancy <= 1.0:
        raise ValueError(f"occupancy must be a probability in [0, 1], got {occupancy}")
    if previous_occupancy is None or abs(previous_occupancy - occupancy) > 1e-9:
        return sum(1 for _ in range(units) if rng.random() < occupancy)
    state = max(0, min(units, state))
    turn_on = (1.0 - _SWITCH_PERSISTENCE) * occupancy
    turn_off = (1.0 - _SWITCH_PERSISTENCE) * (1.0 - occupancy)
    on = 0
    for unit in range(units):
        if unit < state:
            on += 0 if rng.random() < turn_off else 1
        else:
            on += 1 if rng.random() < turn_on else 0
    return on


def cold_appliance_phases(
    base_seed: int, *, specs: Sequence[ColdApplianceSpec] = COLD_APPLIANCES
) -> tuple[float, ...]:
    """Compressor phases — STRUCTURAL, drawn ONCE per premise. Two premises differ
    overnight because their fridges are out of step, not because noise was added."""
    return tuple(
        _substream(base_seed, f"cold::{spec.name}").uniform(0.0, spec.cycle_minutes / 60.0)
        for spec in specs
    )


def duty_at_room_temperature(
    spec: ColdApplianceSpec, room_c: float, reference_room_c: float
) -> float:
    """The compressor's duty cycle in a room at `room_c`.

    STEADY-STATE HEAT BALANCE, not a fitted curve. A cold appliance holds its
    cabinet at a fixed temperature; heat leaks in through the walls in proportion
    to `(room - cabinet)`; the compressor must remove exactly that heat, and it
    removes it at a fixed rate whenever it runs. So the fraction of the time it
    runs is proportional to `(room - cabinet)` — the same conductance argument
    W1_11 makes one level up for the dwelling itself. It is the linear-in-ambient
    form that IEC 62552-3 relies on when it derives a declared annual consumption
    by interpolating between its two test ambients.

    `reference_room_c` is the room the spec's own `duty` describes, and the caller
    supplies the premise's OWN comfort setpoint for it rather than a constant:
    "0.32 duty" is a figure for a fridge in a normally-heated home, and this
    home's normal temperature is the temperature it heats itself to. That keeps
    the whole coupling free of any new unanchored number — the reference is a
    value the model already holds per premise, so a home sitting at its setpoint
    draws EXACTLY what it drew before this coupling existed.

    A room at or below the cabinet returns zero duty (a compressor with nothing to
    remove does not run), and a reference at or below the cabinet RAISES rather
    than dividing by a non-positive span.
    """
    span = reference_room_c - spec.cabinet_c
    if span <= 0.0:
        raise ValueError(
            f"reference room {reference_room_c} C is not above {spec.name}'s "
            f"cabinet at {spec.cabinet_c} C — there is no duty to scale"
        )
    scaled = spec.duty * (room_c - spec.cabinet_c) / span
    return min(1.0, max(0.0, scaled))


def cold_appliance_kwh(
    phases: Sequence[float],
    day_index: int,
    period: int,
    *,
    room_c: float,
    reference_room_c: float,
    specs: Sequence[ColdApplianceSpec] = COLD_APPLIANCES,
) -> float:
    """Cold-appliance energy in one settlement period, from the cycling model.

    `room_c` and `reference_room_c` are REQUIRED, with no default. A default here
    would be the fail-open shape (R15): a caller that forgot the room would get a
    plausible, ambient-invariant series back — which is precisely the defect this
    signature exists to make impossible to reintroduce silently.
    """
    if len(phases) != len(specs):
        raise ValueError("one phase per cold-appliance spec is required")
    absolute_start = day_index * 24.0 + period * PERIOD_HOURS
    total = 0.0
    for spec, phase in zip(specs, phases):
        duty = duty_at_room_temperature(spec, room_c, reference_room_c)
        if duty <= 0.0:
            continue
        on_h = _square_wave_on_hours(
            absolute_start,
            absolute_start + PERIOD_HOURS,
            cycle_h=spec.cycle_minutes / 60.0,
            duty=duty,
            phase_h=phase,
        )
        total += spec.power_kw * on_h
    return total


@dataclass(frozen=True)
class ApplianceEvent:
    name: str
    start_period: int
    power_kw: float
    duration_hours: float
    heat_fraction: float

    @property
    def energy_kwh(self) -> float:
        return self.power_kw * self.duration_hours


def _weighted_index(rng: random.Random, weights: Sequence[float]) -> int:
    """One draw from `weights` on a single uniform, so the substream's use stays one draw per event."""
    u = rng.random() * sum(weights)
    for i, w in enumerate(weights):
        if u < w:
            return i
        u -= w
    return len(weights) - 1


def draw_appliance_events(
    base_seed: int,
    day_index: int,
    profile: BehaviourProfile,
    *,
    month: int,
    is_weekend: bool,
    is_away: bool,
    owned: frozenset[str],
) -> list[ApplianceEvent]:
    """Draw one day's appliance events from this module's own substream, salted
    per day so any single day replays without the days before it (C-S2).

    `month` sets the HES season factor on cooking and laundry (`appliance_season_factor`).
    It is required: a default would let a caller drop the season without anyone noticing.
    `owned` (`owned_stock`) is required for the same reason. An appliance the home does not own
    still consumes its draws, so the appliances it does own replay exactly as if it owned them all.

    An away day draws NOTHING — the empty house is the point.
    """
    if is_away:
        return []
    rng = _substream(base_seed, f"appliance::{day_index}")
    shift = profile.weekend_shift_periods if is_weekend else 0
    events: list[ApplianceEvent] = []
    for spec in APPLIANCE_CATALOGUE:
        rate = daily_event_rate(spec, profile)
        rate *= appliance_season_factor(spec.name, month)
        if is_weekend:
            rate *= 1.15  # more at home, more cooking and washing
        # Poisson-ish integer count: floor plus a Bernoulli on the remainder.
        count = int(rate) + (1 if rng.random() < rate - int(rate) else 0)
        # The spec window is the population envelope; this household lives on its
        # OWN clock inside it, so the envelope is shifted by the routine before
        # the day's draw. The offset is read from the profile, never re-drawn
        # here — that is what makes it a habit rather than another day's noise.
        routine = profile.routine_offset_periods
        lo, hi = spec.window
        lo = max(profile.wake_period + shift, int(math.floor(lo + shift + routine)))
        hi = min(profile.sleep_period + shift, int(math.ceil(hi + shift + routine)))
        if hi <= lo:
            continue
        weights = (
            start_weights(spec, lo, hi, shift + routine) if spec.load_by_hour is not None else None
        )
        for _ in range(count):
            if weights is None:
                start = rng.randint(lo, hi)
            else:
                start = lo + _weighted_index(rng, weights)
            if spec.name not in owned:
                continue
            events.append(
                ApplianceEvent(
                    name=spec.name,
                    start_period=start,
                    power_kw=spec.power_kw,
                    duration_hours=spec.duration_hours,
                    heat_fraction=spec.heat_fraction,
                )
            )
    return events


# `domain-knowledge` — SUPPLEMENTARY ELECTRIC HEATING in a gas-heated home: the portable or
# panel heater "used occasionally" to top up in cold weather (HES §15.2). SERL names it first
# among the causes of a gas-heated home's winter electricity. Sources, all in
# docs/market_research/the_seasonal_swing_of_a_gas_heated_homes_electricity.md:
#   * WHO: "10% of households with gas also use electric heating to top up in cold weather"
#     (HES, Dunbabin, Palmer & Terry, ECEEE 2015). EFUS 2011 (21%, any use) and EFUS 2017
#     (~11% of households, living room) bracket it. HES is taken because the energy figure
#     below is HES's own, measured on the same homes.
#   * HOW MUCH: 656 kWh/yr per home (5–95%: 610–700), CAR's re-analysis of HES for DECC (Further
#     Analysis of HES, Report 3, pp.74–80) over the 36 homes "with electric space heaters that were
#     monitored and for which the main heating is not electric", summed week by week Oct–Apr.
#     NOT HES Table 14's 1,505 "with additional electric heating", which the world carried until
#     2026-10-06: spread over EFUS's hours below, 1,505 needs 5–6 kW from a lower-quartile session on
#     any cold day, and a plug-in heater on a 13 A socket draws at most ~3 kW. 656 needs 2.3–2.7 kW.
#   * WHEN IN THE YEAR: HES Fig. 537, about 2.3x the annual mean in Dec–Feb and about zero in
#     Jun–Aug. Here the day's energy follows the day's heating degree days, so the season comes
#     out of the weather. It is not a calendar.
#   * WHEN IN THE DAY and FOR HOW LONG: see the operating-pattern block below.
# NOT ESTABLISHED, and so not used: the heater's power when on (2 kW is a nameplate, not an
# operating point; no source read publishes a measured on-power). The energy is anchored, and the
# power follows from it. Thermostat cycling is unsourced too, but it switches within minutes, so a
# half-hourly meter sees the session's mean power, which is the even spread used here.
SUPPLEMENTARY_ELECTRIC_HEATING_SHARE = 0.10
SUPPLEMENTARY_ELECTRIC_HEATING_KWH_PER_YEAR = 656.0

# `domain-knowledge` — THE HEATER'S OPERATING PATTERN. Sources read at source 2026-10-06, all in
# docs/market_research/the_seasonal_swing_of_a_gas_heated_homes_electricity.md:
#   * WHEN: HES (Intertek R66141) Appendix IX, "Heater (individual)", 46 monitored heaters, daily
#     average load curves for workdays and holidays, read by eye to about ±100 on each bar. Only
#     the SHAPE is used (the axis is not per heater). The 46 are in homes of every main fuel, not
#     gas homes only.
#   * HOW LONG: EFUS 2017 (BEIS 2021) §3.6, daily users of a living-room supplementary heater:
#     median 4 h on a weekday (IQR 2.5–6) and 5 h at the weekend (IQR 4–8). The tails are not
#     published, so a draw outside the IQR is held at the quartile rather than invented.
#   * SET TIMES OR NOT: EFUS 2011 Report 5 §3.3.3, of weekly users 28% run supplementary heaters at
#     set times and 65% do not (7% mix); of the set-time users, 30% change their times at the
#     weekend. A set-time home keeps one session per day type; the rest draw theirs each day.
_HES_HEATER_WORKDAY_HOURLY = (
    550, 450, 250, 150, 200, 150, 300, 300, 1450, 650, 250, 100,
    100, 800, 550, 450, 600, 850, 2200, 2450, 3350, 4350, 3600, 1800,
)
_HES_HEATER_HOLIDAY_HOURLY = (
    1400, 600, 300, 150, 200, 150, 250, 250, 2700, 4750, 5950, 3250,
    3650, 2400, 1100, 700, 900, 750, 2900, 3000, 2200, 3050, 5200, 4100,
)
_EFUS_HEATER_HOURS_QUARTILES = {False: (2.5, 4.0, 6.0), True: (4.0, 5.0, 8.0)}
"""Keyed on is_weekend: (lower quartile, median, upper quartile) hours a day."""
_SET_TIME_SHARE = 0.28
"""SIMPLIFICATION: EFUS 2011's 7% who mix set and irregular times are drawn as irregular."""
_SET_TIME_WEEKEND_CHANGE_SHARE = 0.30
_SUPPLEMENTARY_HEATING_NORMAL_SITE = "C1"
"""SIMPLIFICATION: CAR's 656 kWh/yr is read as the use in a year of NORMAL heating degree days,
and the normal is this one archive's mean over its own full years (2016 onward), whatever site the
premise is at. A colder site therefore uses more, as it should. The error runs two ways. HES's year
(2010–11) had a cold December, so 656 is probably above a normal year's figure. And one site's
normal stands in for every site's."""


def has_supplementary_electric_heating(household: Household, base_seed: int) -> bool:
    """Whether this gas-heated home owns a supplementary electric heater. Drawn once per premise,
    on its own substream, so the draw moves nothing else in the trace."""
    if not household.is_gas_heated:
        return False
    return _substream(base_seed, "supplementary-electric-heater").random() < SUPPLEMENTARY_ELECTRIC_HEATING_SHARE


@functools.lru_cache(maxsize=None)
def _normal_annual_heating_degree_days() -> float:
    by_year: dict[int, list[float]] = {}
    for day in load_trace_weather(_SUPPLEMENTARY_HEATING_NORMAL_SITE):
        by_year.setdefault(day.date.year, []).append(heating_degree_days(day.weather.temperature_mean_c))
    full = [sum(v) for v in by_year.values() if len(v) >= 365]
    if not full:
        raise ValueError(f"no full year in the {_SUPPLEMENTARY_HEATING_NORMAL_SITE} archive to take a normal from")
    return sum(full) / len(full)


def _heater_session_periods(u: float, *, is_weekend: bool) -> int:
    """EFUS's session length at quantile `u`: linear between the published quartiles, held at the
    quartile outside them."""
    lq, median, uq = _EFUS_HEATER_HOURS_QUARTILES[is_weekend]
    if u <= 0.25:
        hours = lq
    elif u <= 0.5:
        hours = lq + (median - lq) * (u - 0.25) / 0.25
    elif u <= 0.75:
        hours = median + (uq - median) * (u - 0.5) / 0.25
    else:
        hours = uq
    return max(1, int(round(hours / PERIOD_HOURS)))


@functools.lru_cache(maxsize=None)
def _heater_start_weights(is_weekend: bool) -> tuple[float, ...]:
    """Start-period weights whose sessions, at EFUS's lengths, put the energy where HES's curve
    does. HES publishes WHEN the energy falls, not when sessions start; a session spreads its
    energy forward over its length, so the curve is the start weights convolved with that spread.
    Recovered by Richardson-Lucy deconvolution on the circular day: non-negative, and derived
    entirely from the two sources, with nothing fitted to a world outcome."""
    curve = _HES_HEATER_HOLIDAY_HOURLY if is_weekend else _HES_HEATER_WORKDAY_HOURLY
    target = [curve[p // 2] / (2 * sum(curve)) for p in range(PERIODS_PER_DAY)]
    grid = [_heater_session_periods((i + 0.5) / 400, is_weekend=is_weekend) for i in range(400)]
    kernel = [0.0] * PERIODS_PER_DAY  # share of a session's energy d periods after its start
    for length in grid:
        for d in range(length):
            kernel[d] += 1.0 / (length * len(grid))
    w = list(target)
    for _ in range(500):
        blur = [sum(w[(t - d) % PERIODS_PER_DAY] * kernel[d] for d in range(PERIODS_PER_DAY))
                for t in range(PERIODS_PER_DAY)]
        ratio = [target[t] / blur[t] for t in range(PERIODS_PER_DAY)]
        w = [w[s] * sum(kernel[d] * ratio[(s + d) % PERIODS_PER_DAY] for d in range(PERIODS_PER_DAY))
             for s in range(PERIODS_PER_DAY)]
    return tuple(w)


def _heater_session(rng: random.Random, *, is_weekend: bool) -> tuple[int, int]:
    """One heater session as (first period, periods): the start from HES's curve deconvolved, the
    length from EFUS's daily-user distribution for the day type."""
    start = rng.choices(range(PERIODS_PER_DAY), weights=_heater_start_weights(is_weekend))[0]
    return start, _heater_session_periods(rng.random(), is_weekend=is_weekend)


def heater_habit(base_seed: int) -> dict[bool, tuple[int, int]] | None:
    """A set-time home's fixed session for each day type (keyed on is_weekend), or None for a home
    that runs its heater at no set time. Drawn once per premise on its own substream."""
    rng = _substream(base_seed, "supplementary-heater-habit")
    if rng.random() >= _SET_TIME_SHARE:
        return None
    weekday = _heater_session(rng, is_weekend=False)
    weekend = _heater_session(rng, is_weekend=True)
    return {False: weekday, True: weekend if rng.random() < _SET_TIME_WEEKEND_CHANGE_SHARE else weekday}


def supplementary_heating_kwh(
    mean_temp_c: float,
    *,
    is_weekend: bool,
    is_away: bool,
    rng: random.Random,
    habit: dict[bool, tuple[int, int]] | None = None,
) -> list[float]:
    """One day's supplementary-heater electricity, by period, for a home that owns one.

    Energy: 656 kWh/yr x (today's HDD / the normal year's HDD), spread evenly over one session:
    the home's set session if it has one (`heater_habit`), else one drawn today from `rng`. A
    session that runs past midnight wraps to the small hours of the same day, which keeps the day's
    energy whole and HES's overnight share in place. An away day, or a day with no heating degree
    days, carries none."""
    out = [0.0] * PERIODS_PER_DAY
    hdd = heating_degree_days(mean_temp_c)
    if is_away or hdd <= 0.0:
        return out
    kwh = SUPPLEMENTARY_ELECTRIC_HEATING_KWH_PER_YEAR * hdd / _normal_annual_heating_degree_days()
    start, periods = habit[is_weekend] if habit is not None else _heater_session(rng, is_weekend=is_weekend)
    for i in range(periods):
        out[(start + i) % PERIODS_PER_DAY] += kwh / periods
    return out


def _spread_event(event: ApplianceEvent, series: list[float], *, scale: float = 1.0) -> None:
    """Lay one event's energy across the half hours it actually spans."""
    remaining_h = event.duration_hours
    period = event.start_period
    # Past 23:30 the event wraps onto this day's own small hours, as EV charging and the heater do.
    # It used to stop at period 47 and DROP the rest: a late dishwasher's tail, a weekend kettle
    # after midnight -- energy the home used and the meter never saw.
    while remaining_h > 1e-9:
        used = min(PERIOD_HOURS, remaining_h)
        series[period % PERIODS_PER_DAY] += event.power_kw * used * scale
        remaining_h -= used
        period += 1


def occupancy_at(profile: BehaviourProfile, period: int, *, is_weekend: bool, is_away: bool) -> float:
    """People at home in `period`, as a fraction of the household. The single
    driver of lighting, electronics, metabolic gain and DHW timing."""
    if is_away:
        return 0.0
    shift = profile.weekend_shift_periods if is_weekend else 0
    wake = profile.wake_period + shift
    # The last awake half-hour may fall after midnight (index >= 48). It used to be clamped to 47,
    # so no bedtime of any shape could reach 00:00. Past midnight it wraps onto this day's own small
    # hours -- the convention EV charging and the heater already use, which keeps any day replayable
    # alone (C-S2). It also puts a late Saturday/Sunday onto Saturday/Sunday morning rather than
    # Sunday/Monday, which is closer to when GB adults stay up (Friday and Saturday nights).
    sleep = profile.sleep_period + shift
    if not (wake <= period <= sleep or period + PERIODS_PER_DAY <= sleep):
        return 0.25  # asleep in the house: present, but nothing switched on
    if is_weekend:
        return 0.9
    # Weekday: the daytime window (09:00–17:00) is the part that varies.
    if 18 <= period < 34:
        return max(profile.daytime_occupancy, 0.05)
    return 0.9


# ---------------------------------------------------------------------------
# Layer 2 — domestic hot water
# ---------------------------------------------------------------------------

# VOLUME FROM SAP, ENERGY ANCHORED TO A MEASUREMENT.
#
# THIS BLOCK USED TO READ: "`domain-knowledge` — BS EN 12831 / SAP hot-water draw: ~40 litres
# per person per day at a 45 K rise", with `_DHW_LITRES_PER_PERSON_DAY = 40.0` and NO fixed term.
# It cited SAP and implemented a relationship SAP does not contain, and the product of the two
# errors put this path at **1.4-1.6x the measured value** on every fabric-eligible customer --
# about +730 kWh a year each, on the demand the company settles, bills and hedges on. Recorded in
# `SEAT_FINDING_THE_SETTLEMENT_PATHS_HOT_WATER_IS_HALF_AGAIN_THE_MEASURED_VALUE_AND_I_BUILT_THE
# _SECOND_COPY_2026-09-08`; corrected on the director's decision of the same day to fix it and
# RE-BASELINE rather than carry the old number for continuity.
#
# It survived because the old form and the new one agree EXACTLY at the average occupancy --
# 40 x 2.4 = 96 litres, 36 + 25 x 2.4 = 96 litres -- so any check at the mean passes. They
# disagree everywhere else, and the disagreement is the whole shape of the relationship.

# SAP 2012 / BREDEM: Vd,average = 36 + 25 x N litres/day. A FIXED draw-off plus a per-person one,
# and the STRUCTURE carries the claim: some hot water is drawn whatever the headcount (a boiler's
# own draw-off, a sink run) and the rest is showers. So four people use about 1.58x the hot water
# of two, not 2x. The old strictly-proportional form asserted 2.00.
_DHW_FIXED_LITRES_PER_DAY = 36.0
_DHW_LITRES_PER_PERSON_DAY = 25.0

#: The occupancy SAP states its figures at, and the one the DESNZ median corresponds to.
_DHW_REFERENCE_OCCUPANCY = 2.4

#: DESNZ, *Domestic hot-water use: observations from connected devices*, March 2024: 45,000 metered
#: homes on gas combi boilers, median daily hot-water GAS 3.9 kWh (September) to 4.5 kWh (May).
#: The mean of the two published seasonal points, which is what the model is anchored to.
_DHW_MEASURED_MEDIAN_GAS_KWH_PER_DAY = 4.2

_DHW_COMBI_EFFICIENCY = 0.80

# DERIVED, NOT CHOSEN, and this is the second of the two errors it replaces. The temperature rise
# is whatever makes the SAP volume deliver the DESNZ measured median GAS at the reference
# occupancy, given the combi efficiency above. Written as the arithmetic rather than as a number so
# it cannot drift away from the measurement it is anchored to: change the volume or the median and
# this follows.
#
# It comes out at ~30 K, and THAT IS THE PLAUSIBILITY CHECK rather than a coincidence: a 10 C cold
# main to about 40 C is a blended draw-off temperature, which is what a shower actually runs at.
# The old 45 K was a storage temperature applied to a delivered volume, which is why it over-read.
# A value here of 5 K or 90 K would have refuted the frame instead of confirming it.
_DHW_DELTA_T_K = (
    _DHW_MEASURED_MEDIAN_GAS_KWH_PER_DAY
    * _DHW_COMBI_EFFICIENCY
    * 3600.0
    / (
        4.18
        * (_DHW_FIXED_LITRES_PER_DAY + _DHW_LITRES_PER_PERSON_DAY * _DHW_REFERENCE_OCCUPANCY)
    )
)
_DHW_KWH_PER_LITRE = 4.18 * _DHW_DELTA_T_K / 3600.0


def dhw_daily_litres(people_count: float) -> float:
    """SAP's daily hot-water volume for a household of this size.

    The one place the volume relationship lives. `tools/hot_water_base` imports it rather than
    carrying a second copy -- which is the defect this correction exists to end."""
    return _DHW_FIXED_LITRES_PER_DAY + _DHW_LITRES_PER_PERSON_DAY * people_count
_DHW_HEAT_PUMP_COP_PENALTY = 0.62  # a cylinder at 55 C is a worse duty than space heat


# ---------------------------------------------------------------------------
# A storage home's cylinder charges off-peak; its electric shower does not
# ---------------------------------------------------------------------------
# Stream 2 of "a storage home charges off-peak" (stream 1, space heat: `fabric_physics.
# storage_charge_kwh`). Source for all of it: docs/market_research/
# when_an_electrically_heated_homes_water_heater_runs.md, E1, E2, E5 and GAPs G1, G4, G5. The water
# drawn, its heat and its gain to the room are unchanged; only the METER moves, and the day's total
# is conserved.

#: G4 and G5 are GAPs, so these are RdSAP 10 conventions held as beliefs: a dual immersion wherever the
#: meter is two-rate (§11.7), on a 110 L cylinder (RdSAP's normal default; 210 L is its inaccessible
#: off-peak default). 110 L gives the HIGHEST Table 13 fraction, so the error runs toward the day.
STORAGE_DHW_CYLINDER_LITRES = 110.0
#: SAP 10.2 Table 13, 7-hour tariff, dual immersion, over 1-5 occupants and 110-210 L: 0.011-0.271.
#: Printed so that the convention above is read against everything the table allows.
TABLE_13_DUAL_HIGH_RATE_RANGE = (0.011, 0.271)
#: G1 is a GAP: the share of storage homes whose shower is an instantaneous electric one (SAP J step 8,
#: costed at the draw, never on the cylinder) is not established. 0.35 is the all-household secondary
#: figure (Statista 2010-12, not read at source), here read as a share of the day's hot-water ENERGY
#: kept at the draws, because `draw_dhw_events` labels no showers. No midpoint is picked. The trace runs
#: the UPPER end, the one that moves least to the night: erring against any off-peak claim (F11).
ELECTRIC_SHOWER_SHARE_RANGE = (0.0, 0.35)


def table_13_dual_high_rate_fraction(occupants: float, litres: float) -> float:
    """SAP 10.2 Table 13 note 2, 7-hour tariff, dual immersion: the share of an off-peak cylinder's
    electricity drawn at the high rate, `[(6.8 - 0.024V)N + 14 - 0.07V] / 100` clipped to [0, 1].
    N is the household's headcount here, where SAP uses its assumed occupancy."""
    return min(1.0, max(0.0, ((6.8 - 0.024 * litres) * occupants + 14.0 - 0.07 * litres) / 100.0))


def storage_dhw_meter_kwh(
    dhw_fuel_kwh: Sequence[float],
    occupants: float,
    *,
    electric_shower_share: float,
    litres: float = STORAGE_DHW_CYLINDER_LITRES,
) -> list[float]:
    """A storage home's hot-water electricity as its two-rate meter carries it: the electric-shower
    share stays at the draws; of the cylinder's share, Table 13's high-rate fraction stays at the
    draws as the day element's boost and the rest is charged across the off-peak window."""
    lo, hi = ELECTRIC_SHOWER_SHARE_RANGE
    if not lo <= electric_shower_share <= hi:
        raise ValueError(
            f"electric-shower share {electric_shower_share} is outside the GAP range {lo}-{hi} (G1)"
        )
    cylinder = storage_charge_kwh(
        [kwh * (1.0 - electric_shower_share) for kwh in dhw_fuel_kwh],
        high_rate_fraction=table_13_dual_high_rate_fraction(occupants, litres),
    )
    return [kwh * electric_shower_share + c for kwh, c in zip(dhw_fuel_kwh, cylinder)]
_DHW_EVENT_HOURS = 0.2


# ---------------------------------------------------------------------------
# Layer 2 — cooking gas
# ---------------------------------------------------------------------------
#
# THE MODEL ASSERTED COOKING GAS = 0 FOR EVERY HOUSEHOLD, and the assertion was invisible because
# the hot-water term was over-reading by enough to hide it. Correcting hot water to its measured
# value exposed it immediately: the fixture premise's winter/summer gas ratio left its diagnostic
# band, because SUMMER GAS IS THE FLAT TERM and the flat term was hot water alone.
#
# Two other modules in this tree already assume cooking exists -- `household_demand`'s
# post-heat-pump residual is "cooking only", and `gas_settlement` splits domestic gas 70/30 with
# the 30 being "DHW + cooking (flat year-round)". This layer is the third place, and it was the
# only one actually generating a demand series, so it was the one that mattered.
#
# THE LEVEL IS SOURCED AND NO NEW CONSTANT IS MINTED. DESNZ 2024 puts cooking at 5-10% of
# domestic gas end use; Ofgem's published TDCV medium band anchors what a domestic gas total is.
# The product of two published figures is the level, and the range is carried rather than
# collapsed.
_COOKING_SHARE_OF_DOMESTIC_GAS = 0.075
_COOKING_SHARE_RANGE = (0.05, 0.10)

#: THE OCCUPANCY SHAPE IS AN ASSUMPTION AND IS MARKED AS ONE. A household cooks a meal whatever
#: its size and the portions scale with the people eating them, so cooking is sub-linear in
#: headcount for the same structural reason hot water is. That reasoning is strong; the SPLIT
#: between the fixed and per-person parts is not measured -- `ASSUMPTIONS.md` records the cooking
#: fuel split by household composition as NOT FOUND. So the hot-water proportion is borrowed,
#: stated here as a borrowing, and left as a parameter so being wrong about it is measurable.
_COOKING_FIXED_FRACTION = _DHW_FIXED_LITRES_PER_DAY / (
    _DHW_FIXED_LITRES_PER_DAY + _DHW_LITRES_PER_PERSON_DAY * _DHW_REFERENCE_OCCUPANCY
)


def _tdcv_medium_gas_kwh() -> float:
    """Ofgem's published typical domestic gas consumption, imported not restated."""
    from simulation.population_draw import TDCV_BANDS_KWH

    low, high = TDCV_BANDS_KWH["gas"]["MEDIUM"]
    return (low + high) / 2.0


def cooking_daily_kwh(
    people_count: float, *, share: float = _COOKING_SHARE_OF_DOMESTIC_GAS
) -> float:
    """Metered cooking gas per day, flat across the year and sub-linear in headcount.

    FLAT ACROSS THE YEAR on purpose: cooking is the other half of the summer gas base and it does
    not follow the weather. It also does not follow FABRIC -- a well-insulated house does not cook
    less -- which is why the level is anchored to a national typical consumption rather than to
    this household's own gas.
    """
    reference = _tdcv_medium_gas_kwh() * share / 365.0
    fixed = reference * _COOKING_FIXED_FRACTION
    per_person = (reference - fixed) / _DHW_REFERENCE_OCCUPANCY
    return fixed + per_person * people_count


def gas_cooking_daily_kwh(people_count: float, cooked_on_gas: frozenset[str]) -> float:
    """This home's cooking gas: none for an all-electric cook. DESNZ's share is a mean over ALL gas
    homes, the all-electric cooks included, so a home cooking on any gas burns that mean divided by
    the share of gas homes that do. The population's cooking gas is conserved.
    SIMPLIFICATION: a gas hob alone burns what a gas oven and hob burn. No source splits them."""
    if not cooked_on_gas:
        return 0.0
    return cooking_daily_kwh(people_count) / _ANY_GAS_COOKING_SHARE


#: How the day's cooking splits between the two meals that use gas. Breakfast is short and the
#: evening meal is the long one; the household's OWN clock places them, not a national 18:00,
#: which is the same treatment `draw_dhw_events` gives its evening cluster.
_COOKING_MEAL_SHARES = ((0.30, 0), (0.70, 2))       # (share, periods to spread over from start)


def cooking_period_kwh(profile: BehaviourProfile, daily_kwh: float,
                       *, is_away: bool) -> list[float]:
    """The day's cooking gas across 48 periods, on this household's meal clock.

    NOT SMEARED FLAT. A constant trickle would put cooking gas in the small hours and would be the
    same artefact the cold-appliance duty cycle exists to remove -- this module's whole subject is
    texture, and a term added without it is a term that shows up wrong in any half-hourly use.

    An empty house does not cook, the same rule `draw_dhw_events` already applies.
    """
    out = [0.0] * PERIODS_PER_DAY
    if is_away or daily_kwh <= 0.0:
        return out
    breakfast = min(PERIODS_PER_DAY - 1, max(0, profile.wake_period + 1))
    evening = min(PERIODS_PER_DAY - 1,
                  max(0, int(36 + profile.routine_offset_periods)))
    for start, (share, spread) in zip((breakfast, evening), _COOKING_MEAL_SHARES):
        periods = [min(PERIODS_PER_DAY - 1, start + k) for k in range(spread + 1)]
        for period in periods:
            out[period] += daily_kwh * share / len(periods)
    return out


def draw_dhw_events(
    base_seed: int,
    day_index: int,
    profile: BehaviourProfile,
    *,
    is_weekend: bool,
    is_away: bool,
) -> list[ApplianceEvent]:
    """Hot-water draws as EVENTS (showers, baths, washing up), not a flat rate."""
    if is_away:
        return []
    rng = _substream(base_seed, f"dhw::{day_index}")
    shift = profile.weekend_shift_periods if is_weekend else 0
    daily_kwh = dhw_daily_litres(profile.people_count) * _DHW_KWH_PER_LITRE
    n_events = max(2, int(round(profile.people_count * 1.4)))
    events: list[ApplianceEvent] = []
    weights = []
    for _ in range(n_events):
        # Most draws cluster on the morning rise and the evening; the rest scatter.
        roll = rng.random()
        # Starts past 23:30 wrap onto the small hours (`_spread_event`); they used to pile on 23:30.
        if roll < 0.5:
            start = profile.wake_period + shift + rng.randint(0, 3)
        elif roll < 0.85:
            # The evening cluster sits on the household's own clock, not on a
            # national 18:00 — the same routine that moves its cooking.
            evening_base = 36 + shift + profile.routine_offset_periods
            start = max(0, int(math.floor(evening_base)) + rng.randint(0, 6))
        else:
            start = rng.randint(
                profile.wake_period + shift,
                max(profile.wake_period + shift, profile.sleep_period + shift),
            )
        weight = rng.uniform(0.5, 1.5)
        weights.append(weight)
        events.append(
            ApplianceEvent(
                name="dhw",
                start_period=start,
                power_kw=1.0,  # rescaled below once the weights are known
                duration_hours=_DHW_EVENT_HOURS,
                heat_fraction=0.15,  # standing/pipe losses that stay in the house
            )
        )
    total_weight = sum(weights) or 1.0
    return [
        ApplianceEvent(
            name=e.name,
            start_period=e.start_period,
            power_kw=daily_kwh * w / total_weight / _DHW_EVENT_HOURS,
            duration_hours=e.duration_hours,
            heat_fraction=e.heat_fraction,
        )
        for e, w in zip(events, weights)
    ]


# ---------------------------------------------------------------------------
# LCT rewiring — EV (event-driven) and PV (by orientation)
# ---------------------------------------------------------------------------

# `domain-knowledge` — DfT NTS: ~20 miles/day mean car use, heavily skewed, with a
# large share of zero-mileage days. Efficiency ~3.5 mi/kWh.
_EV_MEAN_MILES_PER_DAY = 20.0
_EV_ZERO_MILEAGE_DAY_PROBABILITY = 0.25
_EV_MILES_PER_KWH = 3.5
_EV_USABLE_BATTERY_KWH = 55.0
_EV_CHARGE_EFFICIENCY = 0.90
_EV_PLUG_IN_THRESHOLD = 0.55
"""Drivers plug in when the battery is down, not every night — the single biggest
reason real EV load is event-driven rather than a nightly block."""


@dataclass(frozen=True)
class EvState:
    soc_kwh: float


def draw_ev_day(
    base_seed: int,
    day_index: int,
    household: Household,
    state: EvState,
    *,
    is_away: bool,
    smart_charging_window: tuple[int, int] | None = None,
) -> tuple[list[float], EvState]:
    """One day of EV charging as an EVENT: miles driven -> SoC deficit -> a charge
    that starts when the car gets home and runs until it is full.

    Returns (per-period kWh, new state). Away days consume no home charge — the
    car is not there — which is part of what makes an away day visible.
    """
    series = [0.0] * PERIODS_PER_DAY
    if not household.has_ev or household.ev_charger_kw <= 0.0 or not household.has_driveway:
        return series, state
    rng = _substream(base_seed, f"ev::{day_index}")
    if is_away:
        return series, state

    if rng.random() < _EV_ZERO_MILEAGE_DAY_PROBABILITY:
        miles = 0.0
    else:
        # Lognormal-ish spread about the mean: most days short, a few long.
        miles = min(300.0, rng.lognormvariate(math.log(_EV_MEAN_MILES_PER_DAY), 0.75))
    used_kwh = miles / _EV_MILES_PER_KWH
    soc = max(0.0, state.soc_kwh - used_kwh)

    if soc >= _EV_USABLE_BATTERY_KWH * _EV_PLUG_IN_THRESHOLD:
        return series, EvState(soc)

    deficit = _EV_USABLE_BATTERY_KWH - soc
    if smart_charging_window is not None:
        start = smart_charging_window[0]
    else:
        start = rng.randint(32, 42)  # home between 16:00 and 21:00
    remaining = deficit
    period = start
    while remaining > 1e-6 and period < PERIODS_PER_DAY + 20:
        idx = period % PERIODS_PER_DAY
        delivered = min(household.ev_charger_kw * PERIOD_HOURS, remaining)
        # Charging that runs past midnight lands on the following morning's
        # periods, which is exactly what an overnight charge does.
        series[idx] += delivered / _EV_CHARGE_EFFICIENCY
        remaining -= delivered
        period += 1
    return series, EvState(_EV_USABLE_BATTERY_KWH)


# `domain-knowledge` — array tilt and the orientation azimuths a UK EPC records.
_PV_TILT_DEG = 35.0
_PV_SYSTEM_DERATE = 0.80
_PV_BEAM_FRACTION = 0.80
_ROOF_AZIMUTH_DEG: dict[str, tuple[float, ...]] = {
    "south": (180.0,),
    "east_west": (90.0, 270.0),
    "north": (0.0,),
    "na": (180.0,),
}


def solar_azimuth_deg(latitude_deg: float, day_of_year: int, hour: float) -> float:
    """Solar azimuth, degrees clockwise from north. Needed because PV output
    TIMING is what orientation actually changes — an east-facing array peaks
    before breakfast-time and a west-facing one after the evening peak begins."""
    lat = math.radians(latitude_deg)
    dec = math.radians(solar_declination_deg(day_of_year))
    hour_angle = math.radians(15.0 * (hour - 12.0))
    sin_alt = solar_elevation_sin(latitude_deg, day_of_year, hour)
    alt = math.asin(max(-1.0, min(1.0, sin_alt)))
    cos_alt = math.cos(alt)
    if abs(cos_alt) < 1e-6:
        return 180.0
    cos_az = (math.sin(dec) - sin_alt * math.sin(lat)) / (cos_alt * math.cos(lat))
    az = math.degrees(math.acos(max(-1.0, min(1.0, cos_az))))
    return az if hour_angle <= 0 else 360.0 - az


def pv_generation_kwh(
    household: Household,
    *,
    irradiance_kw_per_m2: Sequence[float],
    day_of_year: int,
    latitude_deg: float,
) -> list[float]:
    """PV output by ORIENTATION against the same reconstructed irradiance field
    the thermal model uses — one weather truth, two consumers."""
    series = [0.0] * PERIODS_PER_DAY
    if not household.has_solar or household.solar_kwp <= 0.0:
        return series
    azimuths = _ROOF_AZIMUTH_DEG.get((household.roof_aspect or "na").lower(), (180.0,))
    share = 1.0 / len(azimuths)
    tilt = math.radians(_PV_TILT_DEG)
    for period in range(PERIODS_PER_DAY):
        ghi = irradiance_kw_per_m2[period]
        if ghi <= 0.0:
            continue
        hour = (period + 0.5) * PERIOD_HOURS
        sin_alt = solar_elevation_sin(latitude_deg, day_of_year, hour)
        if sin_alt <= 0.02:
            continue
        sun_az = math.radians(solar_azimuth_deg(latitude_deg, day_of_year, hour))
        alt = math.asin(max(-1.0, min(1.0, sin_alt)))
        beam = ghi * _PV_BEAM_FRACTION
        diffuse = ghi - beam
        for azimuth_deg in azimuths:
            panel_az = math.radians(azimuth_deg)
            cos_theta = math.sin(alt) * math.cos(tilt) + math.cos(alt) * math.sin(tilt) * math.cos(
                sun_az - panel_az
            )
            cos_theta = max(0.0, cos_theta)
            # Transposition, clamped: at very low sun the beam ratio explodes.
            beam_poa = beam * min(3.0, cos_theta / max(sin_alt, 0.05))
            diffuse_poa = diffuse * (1.0 + math.cos(tilt)) / 2.0
            poa = beam_poa + diffuse_poa
            series[period] += (
                poa * household.solar_kwp * _PV_SYSTEM_DERATE * share * PERIOD_HOURS
            )
    return series


# ---------------------------------------------------------------------------
# THE SEAM — the only three things Layer 2 may hand Layer 1
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LayerTwoInputs:
    """Layer 2's ENTIRE influence on Layer 1. Three fields, by contract.

    If a fourth ever appears here, the separability contract has been broken and
    the two contract controls below will say which half moved.
    """

    schedule: HeatingSchedule
    internal_gain_kw: tuple[float, ...]
    constraint: ComfortConstraint


LAYER_TWO_TO_LAYER_ONE_FIELDS: frozenset[str] = frozenset(
    {"schedule", "internal_gain_kw", "constraint"}
)


def daily_schedule(
    base_schedule: HeatingSchedule,
    profile: BehaviourProfile,
    constraint: ComfortConstraint,
    *,
    is_weekend: bool,
    is_away: bool,
) -> HeatingSchedule:
    """Layer 2's first argument: the setpoint schedule for ONE day.

    Weekend shift, away-day frost protection, and the prebound constraint (a lower
    comfort setpoint AND shorter heating hours) all land here — never inside the
    thermal model.
    """
    if is_away:
        return HeatingSchedule(
            comfort_setpoint_c=AWAY_SETPOINT_C,
            setback_setpoint_c=AWAY_SETPOINT_C,
            morning_start_period=0,
            morning_end_period=0,
            evening_start_period=0,
            evening_end_period=0,
            deadband_c=base_schedule.deadband_c,
            continuous=base_schedule.continuous,
        )
    shift = profile.weekend_shift_periods if is_weekend else 0
    # One routine drives both fuels: a household that eats at 20:30 heats at
    # 20:30 too. Without this the gas and electricity legs of the SAME home
    # would tell two different stories about when its occupants are up.
    routine = int(round(profile.routine_offset_periods))
    comfort = base_schedule.comfort_setpoint_c - constraint.setpoint_reduction_c
    setback = min(base_schedule.setback_setpoint_c, comfort - 1.0)
    retained = max(0.0, min(1.0, constraint.comfort_hours_retained))

    morning_len = base_schedule.morning_end_period - base_schedule.morning_start_period
    evening_len = base_schedule.evening_end_period - base_schedule.evening_start_period
    morning_len = max(1, int(round(morning_len * retained)))
    evening_len = max(1, int(round(evening_len * retained)))
    morning_start = base_schedule.morning_start_period + shift
    # A shortened evening period is given up at the START (people heat when they
    # get cold in the evening), which is why rationing moves the peak as well as
    # shrinking it.
    evening_start = base_schedule.evening_start_period + shift + routine + (
        (base_schedule.evening_end_period - base_schedule.evening_start_period) - evening_len
    )
    return HeatingSchedule(
        comfort_setpoint_c=comfort,
        setback_setpoint_c=setback,
        morning_start_period=morning_start,
        morning_end_period=morning_start + morning_len,
        evening_start_period=evening_start,
        evening_end_period=evening_start + evening_len,
        deadband_c=base_schedule.deadband_c,
        continuous=base_schedule.continuous,
    )


def internal_gain_profile(
    profile: BehaviourProfile,
    appliance_kwh: Sequence[float],
    appliance_heat_kwh: Sequence[float],
    *,
    is_weekend: bool,
    is_away: bool,
) -> list[float]:
    """Layer 2's second argument: Phi_p, the occupant + appliance gain in kW.

    This is the hook the FRAME names — the appliance event stream that supplies
    non-heating electricity texture is the SAME series that warms the house, so
    the two cannot drift apart.
    """
    gains = []
    for period in range(PERIODS_PER_DAY):
        occupancy = occupancy_at(profile, period, is_weekend=is_weekend, is_away=is_away)
        metabolic = _METABOLIC_GAIN_KW_PER_PERSON * profile.people_count * occupancy
        appliance = appliance_heat_kwh[period] / PERIOD_HOURS
        gains.append(metabolic + appliance)
    return gains


# ---------------------------------------------------------------------------
# The trace
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PremiseDayTrace:
    """One premise-day at half-hourly resolution."""

    date: dt.date
    day_of_year: int
    is_weekend: bool
    is_away: bool
    mean_ambient_c: float
    setpoint_c: tuple[float, ...]
    indoor_air_c: tuple[float, ...]
    heat_delivered_kwh: tuple[float, ...]
    heating_fuel_kwh: tuple[float, ...]
    behavioural_electricity_kwh: tuple[float, ...]
    """Appliances + lighting + electronics + base load. NOT hot water.

    THE "+ electric DHW" IN THIS LINE WAS WRONG AND IS CORRECTED (2026-08-10,
    H38). Water heating is added to the METER further down (`electricity[period]
    += dhw_fuel[period]`) and has never been part of this stream — measured on
    P0008, a resistive home: meter 17.8475 = behavioural 9.8144 + dhw 6.2700 +
    space heat 1.7630, exactly. The stale line mattered because the harness reads
    both fields to net the water heater out of L1.1's denominator, and a reader
    checking that work against this docstring would have concluded it
    double-counts.

    NOT fabric-independent as a whole, and the part that is not is broken out as
    `cold_appliance_kwh` below. The separability control checks this series NET of
    that one term — see `fabric_only_moves_level_and_character`."""
    cold_appliance_kwh: tuple[float, ...]
    """The fridge/freezer stream, carried SEPARATELY because it is the one load in
    here that is not behaviour.

    A cold appliance is a THERMOSTATIC device coupled to the room, the same class
    of mechanism as W1_11's boiler deadband one level down: its compressor duty
    is set by `(room - cabinet)`, so a leaky home that runs cold genuinely spends
    less on its fridge than a tight one. That coupling is physics, not the thermal
    model reaching back into what the household DOES, and separating the stream is
    what lets the separability law keep its full strength over the behaviour it is
    actually about while the coupling stays measured (and directional) in its own
    test rather than exempted."""
    dhw_fuel_kwh: tuple[float, ...]
    ev_kwh: tuple[float, ...]
    pv_generation_kwh: tuple[float, ...]
    electricity_kwh: tuple[float, ...]
    """Gross electricity consumption at the premise, before PV offset."""
    gas_kwh: tuple[float, ...]
    internal_gain_kw: tuple[float, ...]
    #: Cooking gas, carried as its OWN field rather than folded silently into `gas_kwh`. A
    #: term added to a total but not exposed cannot be asserted on exactly -- the
    #: commodity-split control would have had to difference medians instead of checking an
    #: identity, and a statistical proxy for an exact property is a control that cries wolf.
    cooking_fuel_kwh: tuple[float, ...] = ()
    #: The gas boiler's own electricity (pump, fan, controls, standby), carried as its own field for
    #: the same reason as cooking gas: it is inside `electricity_kwh`, and only an exposed term can
    #: be asserted on exactly. Zero for a premise with no gas boiler.
    boiler_auxiliary_kwh: tuple[float, ...] = ()
    supplementary_heating_kwh: tuple[float, ...] = ()
    #: The washing machine, dishwasher and tumble dryer (`WET_APPLIANCES`), inside
    #: `behavioural_electricity_kwh` and carried out for the tariff-fit lever: the one behavioural load
    #: a household can move to another hour with no loss of the service.
    wet_appliance_kwh: tuple[float, ...] = ()

    @property
    def net_electricity_kwh(self) -> tuple[float, ...]:
        """Consumption net of on-site PV. May go negative (export) — that is a
        real premise, not an error."""
        return tuple(c - g for c, g in zip(self.electricity_kwh, self.pv_generation_kwh))

    @property
    def electricity_total_kwh(self) -> float:
        return sum(self.electricity_kwh)

    @property
    def gas_total_kwh(self) -> float:
        return sum(self.gas_kwh)

    @property
    def heat_total_kwh(self) -> float:
        return sum(self.heat_delivered_kwh)


#: The evening window a time-of-use tariff prices highest, [first, last) periods: 16:00-19:00. CHOICE:
#: the window GB peak-rate tariffs and most DNO red bands use; the regional red bands differ by up to
#: half an hour either side (GAP: not read per region). `demand_response.PEAK_PERIODS` is 15:30-19:00
#: and is the company-side shift model's own window, not this lever's.
TARIFF_PEAK_WINDOW_PERIODS = (32, 38)
#: October to March: the half of the year a levelised payment carries the other half.
_WINTER_HALF_MONTHS = frozenset({10, 11, 12, 1, 2, 3})


@dataclass(frozen=True)
class TariffFit:
    """W2_18's tariff-fit ceiling for one house, annualised kWh and dimensionless shares. Hidden truth.

    `shiftable_peak_kwh` is the TECHNICAL ceiling: wet-appliance and EV kWh in the peak window, the
    loads that can run at another hour with no loss of the service. Storage heating and storage hot
    water already charge off-peak and are not in it. Whether a household does move them is a people
    slot (ruling 2026-09-05 section 4), left empty here. Monthly swings are max/min of the mean daily
    kWh by calendar month; None where a meter carries nothing (no gas) or a month reads zero."""

    electricity_annual_kwh: float
    peak_kwh: float
    shiftable_peak_kwh: float
    electricity_winter_share: float | None
    electricity_month_swing: float | None
    gas_winter_share: float | None
    gas_month_swing: float | None

    @property
    def peak_share(self) -> float:
        return self.peak_kwh / self.electricity_annual_kwh if self.electricity_annual_kwh else 0.0

    @property
    def shiftable_share_of_peak(self) -> float:
        return self.shiftable_peak_kwh / self.peak_kwh if self.peak_kwh else 0.0


@dataclass(frozen=True)
class PremiseTrace:
    premise_id: str
    heating_commodity: str
    days: tuple[PremiseDayTrace, ...]
    fabric: FabricParameters
    behaviour: BehaviourProfile
    constraint: ComfortConstraint
    source: HeatSource
    base_schedule: HeatingSchedule
    final_state: ThermalState
    """The thermal state at the END of the last day, so a caller that generates the
    window in segments (a life event changes the household mid-window) can CHAIN
    them. Without it every segment boundary would reset the walls to setback and
    inject a fake heating spike the premise never had."""
    partial_home: PartialHomeHeating = WHOLE_HOME_HEATED
    """The share of the home its heating leaves off (`fabric_physics.partial_home_heating_for`).
    `fabric` is the WHOLE home; the heated zone the solve ran on is `partial_home.apply(fabric)`."""
    dhw_commodity: str | None = None
    """The meter hot water is on: "gas", "electricity", or "none" (an unmetered boiler or network).
    Not always `heating_commodity`: a home with no heating system heats its water electrically."""
    heating_system: HeatingSystem | None = None
    flow_temperature_c: float | None = None
    """The boiler's current flow setting (`fabric_physics.flow_temperature_setting_for`): hidden
    truth, None for a home with no wet boiler. It does not yet move the fuel: `_fuel_for` still
    takes efficiency from the boiler's age alone (see `flow_temperature_ceiling_annual_kwh`)."""

    def daily(self, commodity: str) -> list[float]:
        if commodity == "gas":
            return [d.gas_total_kwh for d in self.days]
        if commodity == "electricity":
            return [d.electricity_total_kwh for d in self.days]
        raise ValueError(f"unknown commodity {commodity!r}")

    def half_hourly(self, commodity: str) -> list[list[float]]:
        if commodity == "gas":
            return [list(d.gas_kwh) for d in self.days]
        if commodity == "electricity":
            return [list(d.electricity_kwh) for d in self.days]
        raise ValueError(f"unknown commodity {commodity!r}")

    def behavioural_electricity(self) -> list[list[float]]:
        return [list(d.behavioural_electricity_kwh) for d in self.days]

    def annual_kwh(self, commodity: str) -> float:
        """Annualised total — the level NEED and TDCV judge."""
        daily = self.daily(commodity)
        if not daily:
            raise ValueError("an empty trace has no annual total")
        return sum(daily) / len(daily) * 365.25

    @property
    def away_days(self) -> int:
        return sum(1 for d in self.days if d.is_away)

    def end_use_annual_kwh(self, commodity: str) -> dict[str, float]:
        """This premise's annualised METERED kWh on `commodity`, by end use (W2_18, use-case register
        3.1). The parts are the streams the generator already adds into the meter, so they sum to
        `annual_kwh(commodity)` by construction -- `end_uses_sum_to_the_meter` holds that.

        Electricity `appliances` is everything behavioural except the fridge/freezer: lighting,
        electronics, always-on load and ELECTRIC cooking (an appliance event here). Gas `cooking` is
        the hob and oven burning gas. PV is not a consumption end use: `electricity_kwh` is gross, and
        generation is `pv_generation_annual_kwh`. A commodity that carries no part of an end use omits
        the key rather than reporting a zero it never measured."""
        if not self.days:
            raise ValueError("an empty trace has no annual end uses")
        if self.dhw_commodity is None:
            raise ValueError(
                f"{self.premise_id}: this trace does not record which meter its hot water is on, "
                "so its end uses cannot be split")
        scale = 365.25 / len(self.days)

        def annual(stream: str) -> float:
            return sum(sum(getattr(d, stream)) for d in self.days) * scale

        if commodity == "electricity":
            behavioural = annual("behavioural_electricity_kwh")
            cold = annual("cold_appliance_kwh")
            parts = {
                "appliances": behavioural - cold,
                "cold_appliances": cold,
                "ev": annual("ev_kwh"),
                "boiler_auxiliary": annual("boiler_auxiliary_kwh"),
                "supplementary_heating": annual("supplementary_heating_kwh"),
            }
            if self.heating_commodity == "electricity":
                parts["space_heating"] = annual("heating_fuel_kwh")
            if self.dhw_commodity == "electricity":
                parts["hot_water"] = annual("dhw_fuel_kwh")
            return parts
        if commodity == "gas":
            parts = {}
            if self.heating_commodity == "gas":
                parts["space_heating"] = annual("heating_fuel_kwh")
            if self.dhw_commodity == "gas":
                parts["hot_water"] = annual("dhw_fuel_kwh")
                parts["cooking"] = annual("cooking_fuel_kwh")
            return parts
        raise ValueError(f"unknown commodity {commodity!r}")

    def flow_temperature_ceiling_annual_kwh(self) -> float | None:
        """W2_18's flow-temperature lever: metered heating gas saved a year by turning the flow down
        to its floor, efficiency leg only. None when the home has no gas boiler on a meter, including
        an oil or LPG boiler, whose saving is real but reaches no register this trace keeps.

        A ceiling on hidden truth, not yet a response the world gives: the run's own fuel does not
        depend on flow temperature, so a household that turned down would not see this saving here."""
        if self.heating_commodity != "gas" or self.heating_system is None:
            return None
        space = self.end_use_annual_kwh("gas").get("space_heating", 0.0)
        return flow_temperature_ceiling_kwh(space, self.heating_system, self.flow_temperature_c)

    def tariff_fit(self) -> "TariffFit":
        """W2_18's tariff-fit lever, in kWh: how much of this home's electricity falls in the evening
        peak, how much of that could move with no loss of service, and how its meters swing across the
        year. These are the house's two sides of a tariff choice: shiftable peak kWh is what time-of-use
        can pay for, and the seasonal swing is what a fixed or levelised payment smooths.

        Needs all twelve calendar months: a swing read off part of a year is a season's level, not a
        swing, so a shorter trace is refused rather than answered."""
        months = {d.date.month for d in self.days}
        if len(months) < 12:
            raise ValueError(
                f"{self.premise_id}: tariff fit needs all twelve months for its seasonal swing; "
                f"this trace covers {len(months)}")
        first, last = TARIFF_PEAK_WINDOW_PERIODS
        scale = 365.25 / len(self.days)

        def in_peak(stream: str) -> float:
            return sum(sum(getattr(d, stream)[first:last]) for d in self.days) * scale

        def swing(commodity: str) -> tuple[float | None, float | None]:
            by_month: dict[int, list[float]] = {}
            for day, total in zip(self.days, self.daily(commodity)):
                by_month.setdefault(day.date.month, []).append(total)
            daily_mean = {m: sum(v) / len(v) for m, v in by_month.items()}
            year = sum(self.daily(commodity))
            if year <= 0.0:
                return None, None
            winter = sum(sum(v) for m, v in by_month.items() if m in _WINTER_HALF_MONTHS) / year
            low = min(daily_mean.values())
            return winter, (max(daily_mean.values()) / low if low > 0.0 else None)

        e_winter, e_swing = swing("electricity")
        g_winter, g_swing = swing("gas")
        return TariffFit(
            electricity_annual_kwh=self.annual_kwh("electricity"),
            peak_kwh=in_peak("electricity_kwh"),
            shiftable_peak_kwh=in_peak("wet_appliance_kwh") + in_peak("ev_kwh"),
            electricity_winter_share=e_winter,
            electricity_month_swing=e_swing,
            gas_winter_share=g_winter,
            gas_month_swing=g_swing,
        )

    def pv_generation_annual_kwh(self) -> float:
        if not self.days:
            raise ValueError("an empty trace has no annual generation")
        return sum(sum(d.pv_generation_kwh) for d in self.days) * 365.25 / len(self.days)


def end_uses_sum_to_the_meter(trace: PremiseTrace, *, rel_tol: float = 1e-9) -> bool:
    """The per-asset split moves no published figure: on each commodity the end uses sum to the
    meter's annual total. False on any premise where a stream reaches the meter and not the split, or
    the split and not the meter."""
    for commodity in ("electricity", "gas"):
        meter = trace.annual_kwh(commodity)
        parts = sum(trace.end_use_annual_kwh(commodity).values())
        if not math.isclose(parts, meter, rel_tol=rel_tol, abs_tol=1e-6):
            return False
    return True


def generate_premise_trace(
    *,
    premise_id: str,
    household: Household,
    weather: Sequence[TraceWeatherDay],
    seed: int | None = None,
    behaviour: BehaviourProfile | None = None,
    constraint: ComfortConstraint | None = None,
    away_days: Iterable[dt.date] | None = None,
    latitude_deg: float,
    deadband_c: float = DEFAULT_DEADBAND_C,
    initial_state: ThermalState | None = None,
    smart_charging_window: tuple[int, int] | None = None,
    owned: frozenset[str] | None = None,
    standby_kw: float | None = None,
    cooked_on_gas: frozenset[str] | None = None,
    active_use: float | None = None,
    electric_shower_share: float = ELECTRIC_SHOWER_SHARE_RANGE[1],
) -> PremiseTrace:
    """Generate one premise's half-hourly gas and electricity trace.

    A PURE FUNCTION of its arguments with no shared state, which is why the
    sizing answer above can lean on a process pool: two premises can be generated
    in any order, in any process, with identical results.

    Empty weather RAISES rather than returning an empty trace — a statistic over
    a vacuous trace must fail, never pass (R15 fail-open).

    `owned` attaches a stock where a caller holds it fixed, as `behaviour` does; absent, the
    premise draws its own (`owned_stock`). `standby_kw` does the same for the always-on load
    (`always_on_kw`), and `cooked_on_gas` for the cooking fuel (`gas_cooked`); it is read only where
    hot water is on gas, because an off-gas home cooks electrically. `active_use` is the multiplier
    on active use (`active_use_multiplier` of the standby in force when absent).
    """
    if not weather:
        raise ValueError("generate_premise_trace needs at least one weather day")
    if not household.is_residential:
        raise ValueError(
            f"the premise trace generator is DOMESTIC; {household.property_type} is not residential"
        )
    for day in weather:
        _require_finite("temperature_mean_c", day.weather.temperature_mean_c)
        _require_finite("temperature_min_c", day.weather.temperature_min_c)
        _require_finite("temperature_max_c", day.weather.temperature_max_c)

    base_seed = _base_seed_for(premise_id, seed)
    profile = behaviour or behaviour_profile_for(premise_id, household, seed=seed)
    comfort = constraint or ComfortConstraint.unconstrained()
    away = (
        frozenset(away_days)
        if away_days is not None
        else away_day_calendar(premise_id, profile, [d.date for d in weather], seed=seed)
    )

    params = fabric_parameters(household)
    base_schedule = heating_schedule_for(premise_id, household, seed=seed, deadband_c=deadband_c)
    # The heat source is sized on the UNCONSTRAINED comfort setpoint: a household
    # that starts rationing does not get a smaller boiler.
    source = heat_source_for(household, params, base_schedule.comfort_setpoint_c)
    # ROOMS LEFT OFF (electric-heated homes, EFUS E4): the solve runs on the heated zone only, while
    # the source above stays sized on the whole home -- the storage heater in the room that is off is
    # still on the wall. The living-room setpoint and the hours are not touched (E1, E7).
    partial_home = partial_home_heating_for(premise_id, household, seed=seed)
    heated_zone = partial_home.apply(params)
    state = initial_state or ThermalState(
        indoor_air_c=base_schedule.setback_setpoint_c, mass_c=base_schedule.setback_setpoint_c
    )
    ev_state = EvState(_EV_USABLE_BATTERY_KWH)
    # STRUCTURAL, drawn once per premise: two premises hum out of step with each
    # other because their compressors are out of phase, never because noise was
    # added to either output series.
    owned = owned_stock(base_seed, profile.people_count) if owned is None else owned
    standby_kw = always_on_kw(base_seed) if standby_kw is None else standby_kw
    active_use = active_use_multiplier(standby_kw) if active_use is None else active_use
    event_profile = replace(profile, appliance_intensity=profile.appliance_intensity * active_use)
    cold_specs = tuple(spec for spec in COLD_APPLIANCES if spec.name in owned)
    cold_phases = cold_appliance_phases(base_seed, specs=cold_specs)
    # THE ROOM THE FRIDGE STANDS IN, lagged one day — and the lag is structural,
    # not a shortcut. Today's cold-appliance energy is part of today's internal
    # gain, which is an INPUT to today's thermal solve, so today's indoor
    # temperature cannot be read before it. A one-day explicit coupling breaks
    # that loop honestly: a house's temperature moves slowly, and yesterday's is
    # what a compressor sizing itself against a room has actually experienced.
    # Day 0 has no yesterday, so it uses the premise's own comfort setpoint —
    # the same referent the duty is expressed against, i.e. no scaling at all.
    previous_indoor_air_c: tuple[float, ...] | None = None

    # THREE answers, not two (W2_20): oil, LPG, solid fuel and communal heat reach no register, and
    # until 2026-10-07 every one of them would have been billed on electricity at 1:1.
    heating_commodity = (
        "gas" if household.is_gas_heated
        else "none" if household.heat_reaches_no_register
        else "electricity"
    )
    # Drawn once, against the window's first day: the boiler's install date does not move with it.
    pump_kw = boiler_pump_kw(household, base_seed, weather[0].date)
    has_heater = has_supplementary_electric_heating(household, base_seed)
    habit = heater_habit(base_seed) if has_heater else None
    dhw_commodity = heating_commodity if household.heating_system != HeatingSystem.NONE else "electricity"
    if dhw_commodity != "gas":
        cooked_on_gas = frozenset()
    elif cooked_on_gas is None:
        cooked_on_gas = gas_cooked(base_seed)
    electric_stock = owned - cooked_on_gas
    daily_cooking_gas_kwh = gas_cooking_daily_kwh(profile.people_count, cooked_on_gas)

    days: list[PremiseDayTrace] = []
    for day_index, wx in enumerate(weather):
        is_weekend = wx.is_weekend
        is_away = wx.date in away

        # --- Layer 2: events -------------------------------------------------
        events = draw_appliance_events(
            base_seed, day_index, event_profile, month=wx.date.month, is_weekend=is_weekend, is_away=is_away,
            owned=electric_stock,
        )
        appliance_kwh = [0.0] * PERIODS_PER_DAY
        appliance_heat_kwh = [0.0] * PERIODS_PER_DAY
        wet_kwh = [0.0] * PERIODS_PER_DAY
        for event in events:
            _spread_event(event, appliance_kwh)
            _spread_event(event, appliance_heat_kwh, scale=event.heat_fraction)
            if event.name in WET_APPLIANCES:
                _spread_event(event, wet_kwh)

        dhw_events = draw_dhw_events(
            base_seed, day_index, profile, is_weekend=is_weekend, is_away=is_away
        )
        dhw_heat_kwh = [0.0] * PERIODS_PER_DAY
        dhw_gain_kwh = [0.0] * PERIODS_PER_DAY
        for event in dhw_events:
            _spread_event(event, dhw_heat_kwh)
            _spread_event(event, dhw_gain_kwh, scale=event.heat_fraction)

        # Base load: standby is constant, the cold appliances cycle, and lighting
        # and electronics SWITCH. Each bank carries its state across the day, so a
        # lit room stays lit; the day-salted substream keeps any single day
        # replayable without the days before it (C-S2).
        sunrise, sunset = daylight_hours(latitude_deg, wx.weather.day_of_year)
        behavioural = [0.0] * PERIODS_PER_DAY
        cold_kwh = [0.0] * PERIODS_PER_DAY
        switch_rng = _substream(base_seed, f"switched::{day_index}")
        light_units = max(1, int(round(_LIGHTING_UNITS_PER_PERSON * profile.people_count)))
        device_units = max(1, int(round(_ELECTRONICS_UNITS_PER_PERSON * profile.people_count)))
        light_kw_per_unit = active_use * _LIGHTING_KW_PER_PERSON * profile.people_count / light_units
        device_kw_per_unit = active_use * _ELECTRONICS_KW_PER_PERSON * profile.people_count / device_units
        lights_on = 0
        devices_on = 0
        prev_device_p: float | None = None
        prev_light_p: float | None = None
        for period in range(PERIODS_PER_DAY):
            hour = (period + 0.5) * PERIOD_HOURS
            occupancy = occupancy_at(profile, period, is_weekend=is_weekend, is_away=is_away)
            awake = occupancy > 0.25
            dark = hour < sunrise + 0.5 or hour > sunset - 0.5
            # The always-on load is this home's standby (constant within the home,
            # drawn between homes: `always_on_kw`) PLUS the cycling cold appliances —
            # the deliberate non-constant, per the note on `UNIFORM_STANDBY_KW`. A flat base load here would re-introduce the smooth
            # series this atom exists to remove, and it runs on an away day too:
            # the fridge does not go on holiday.
            kw = standby_kw
            live = awake and not is_away
            device_p = occupancy if live else 0.0
            light_p = (occupancy if dark else occupancy * _DAYLIGHT_LIGHTING_SHARE) if live else 0.0
            devices_on = switched_units_on(
                switch_rng, device_units, device_p, devices_on,
                previous_occupancy=prev_device_p,
            )
            lights_on = switched_units_on(
                switch_rng, light_units, light_p, lights_on,
                previous_occupancy=prev_light_p,
            )
            prev_device_p, prev_light_p = device_p, light_p
            kw += devices_on * device_kw_per_unit + lights_on * light_kw_per_unit
            cold_kwh[period] = cold_appliance_kwh(
                cold_phases,
                day_index,
                period,
                room_c=(
                    previous_indoor_air_c[period]
                    if previous_indoor_air_c is not None
                    else base_schedule.comfort_setpoint_c
                ),
                reference_room_c=base_schedule.comfort_setpoint_c,
                specs=cold_specs,
            )
            behavioural[period] = kw * PERIOD_HOURS + cold_kwh[period] + appliance_kwh[period]

        # A resistive heater turns all of its electricity into heat in the room. It enters as gain
        # BEFORE the thermal solve, so the boiler's thermostat delivers that much less: the term
        # offsets boiler gas through the physics rather than by a subtraction written here.
        heater_kwh = (
            supplementary_heating_kwh(
                wx.weather.temperature_mean_c,
                is_weekend=is_weekend,
                is_away=is_away,
                rng=_substream(base_seed, f"supplementary-heater-day::{day_index}"),
                habit=habit,
            )
            if has_heater
            else [0.0] * PERIODS_PER_DAY
        )

        # --- Layer 2 -> Layer 1: the three arguments, and nothing else -------
        gains = internal_gain_profile(
            profile,
            appliance_kwh,
            # A cold appliance moves heat from its box to the room and its motor
            # dissipates there too, so ALL of its electrical energy lands in the
            # dwelling as gain — the one appliance whose heat fraction is 1.0.
            [
                a + d + c + h
                for a, d, c, h in zip(appliance_heat_kwh, dhw_gain_kwh, cold_kwh, heater_kwh)
            ],
            is_weekend=is_weekend,
            is_away=is_away,
        )
        schedule = daily_schedule(
            base_schedule, profile, comfort, is_weekend=is_weekend, is_away=is_away
        )
        layer_two = LayerTwoInputs(
            schedule=schedule, internal_gain_kw=tuple(gains), constraint=comfort
        )

        ambient = reconstruct_ambient_profile(
            temperature_min_c=wx.weather.temperature_min_c,
            temperature_max_c=wx.weather.temperature_max_c,
            temperature_mean_c=wx.weather.temperature_mean_c,
            day_of_year=wx.weather.day_of_year,
            latitude_deg=latitude_deg,
        )
        irradiance = reconstruct_irradiance_profile(
            cloud_cover_pct=wx.weather.cloud_cover_pct,
            day_of_year=wx.weather.day_of_year,
            latitude_deg=latitude_deg,
        )

        result = simulate_day(
            household=household,
            params=heated_zone,
            schedule=layer_two.schedule,
            source=source,
            ambient_profile=ambient,
            irradiance_kw_per_m2=irradiance,
            initial_state=state,
            internal_gain_kw=list(layer_two.internal_gain_kw),
        )
        state = result.end_state
        previous_indoor_air_c = tuple(result.indoor_air_c)

        # --- assets ----------------------------------------------------------
        ev_kwh, ev_state = draw_ev_day(
            base_seed,
            day_index,
            household,
            ev_state,
            is_away=is_away,
            smart_charging_window=smart_charging_window,
        )
        pv_kwh = pv_generation_kwh(
            household,
            irradiance_kw_per_m2=irradiance,
            day_of_year=wx.weather.day_of_year,
            latitude_deg=latitude_deg,
        )

        # --- fuel composition -------------------------------------------------
        dhw_fuel = [
            _dhw_fuel_kwh(household, heat_kwh, ambient.temperatures_c[p])
            for p, heat_kwh in enumerate(dhw_heat_kwh)
        ]
        if household.heating_system == HeatingSystem.ELECTRIC_STORAGE:
            dhw_fuel = storage_dhw_meter_kwh(
                dhw_fuel, profile.people_count, electric_shower_share=electric_shower_share
            )
        # COOKING GAS, on the same commodity as hot water: both are "the gas base". Zero for a home
        # that cooks all-electric (`gas_cooked`); until 2026-10-08 every gas home burned it AND ran
        # an electric oven and hob.
        cooking_kwh = cooking_period_kwh(profile, daily_cooking_gas_kwh, is_away=is_away)
        electricity = list(behavioural)
        gas = [0.0] * PERIODS_PER_DAY
        auxiliary_kwh = (
            boiler_auxiliary_kwh(
                pump_kw=pump_kw,
                rated_output_kw=source.rated_output_kw,
                space_heat_kwh=result.heat_delivered_kwh,
                space_duty_fraction=result.duty_cycle_fraction,
                dhw_heat_kwh=dhw_heat_kwh,
            )
            if heating_commodity == "gas"
            else [0.0] * PERIODS_PER_DAY
        )
        for period in range(PERIODS_PER_DAY):
            electricity[period] += ev_kwh[period] + auxiliary_kwh[period] + heater_kwh[period]
            if heating_commodity == "gas":
                gas[period] += result.fuel_kwh[period]
            elif heating_commodity == "electricity":
                electricity[period] += result.fuel_kwh[period]
            if dhw_commodity == "none":
                pass  # hot water from the same unmetered boiler or network
            elif dhw_commodity == "gas":
                # COOKING GAS ONLY WHERE THERE IS GAS. The first version of this attached cooking
                # to whichever commodity carries hot water, which put a "cooking gas" term on an
                # all-electric premise's ELECTRICITY -- where `draw_appliance_events` already
                # carries cooking as an appliance. It double-counted, and it showed up as the
                # company's thermal inference refusing to fit a heat-pump premise at all.
                #
                gas[period] += dhw_fuel[period] + cooking_kwh[period]
            else:
                electricity[period] += dhw_fuel[period]

        days.append(
            PremiseDayTrace(
                date=wx.date,
                day_of_year=wx.weather.day_of_year,
                is_weekend=is_weekend,
                is_away=is_away,
                mean_ambient_c=wx.weather.temperature_mean_c,
                setpoint_c=tuple(schedule.setpoint_at(p) for p in range(PERIODS_PER_DAY)),
                indoor_air_c=tuple(result.indoor_air_c),
                heat_delivered_kwh=tuple(result.heat_delivered_kwh),
                heating_fuel_kwh=tuple(result.fuel_kwh),
                behavioural_electricity_kwh=tuple(behavioural),
                cold_appliance_kwh=tuple(cold_kwh),
                dhw_fuel_kwh=tuple(dhw_fuel),
                cooking_fuel_kwh=tuple(
                    cooking_kwh if dhw_commodity == "gas" else [0.0] * PERIODS_PER_DAY
                ),
                ev_kwh=tuple(ev_kwh),
                boiler_auxiliary_kwh=tuple(auxiliary_kwh),
                supplementary_heating_kwh=tuple(heater_kwh),
                wet_appliance_kwh=tuple(wet_kwh),
                pv_generation_kwh=tuple(pv_kwh),
                electricity_kwh=tuple(electricity),
                gas_kwh=tuple(gas),
                internal_gain_kw=tuple(gains),
            )
        )

    return PremiseTrace(
        premise_id=premise_id,
        heating_commodity=heating_commodity,
        days=tuple(days),
        fabric=params,
        behaviour=profile,
        constraint=comfort,
        source=source,
        base_schedule=base_schedule,
        final_state=state,
        partial_home=partial_home,
        dhw_commodity=dhw_commodity,
        heating_system=household.heating_system,
        flow_temperature_c=flow_temperature_setting_for(premise_id, household, seed=seed),
    )


# ---------------------------------------------------------------------------
# W2_18: the behavioural ladder's first rung, the thermostat turned down a degree
# ---------------------------------------------------------------------------

#: The rung as EST and Which? state it: the room thermostat one degree lower (EST: 22 -> 21°C).
#: Docs: docs/market_research/heating_behaviour_comfort_and_health_floors_2026-10-25.md.
THERMOSTAT_RUNG_C = 1.0

#: The floor the rung may not cross: PHE 2014, *Minimum home temperature thresholds*, 18°C is minimal
#: risk for a healthy adult (confirmed at source, row 7 of the checks in
#: docs/market_research/heating_behaviour_comfort_and_health_floors_2026-10-25.md). Applied to the
#: SET-POINT, which the achieved room temperature does not exceed, so it is the lenient reading. GAP: PHE's higher floor for over-65s and COPD reads people, which no
#: premise carries yet.
HEALTH_FLOOR_SETPOINT_C = 18.0


@dataclass(frozen=True)
class ThermostatRung:
    """W2_18's thermostat rung for one house: its current comfort set-point, the degrees the rung can
    take before the health floor (0 at or below 18°C, part of a degree just above), and the annual
    kWh it saves on the meter that heats the house. Hidden truth, in kWh, never in money.
    `saved_annual_kwh` is None, with `reason`, where the house has nothing the rung can save."""

    comfort_setpoint_c: float
    turn_down_c: float
    heating_commodity: str
    space_heating_annual_kwh: float | None
    saved_annual_kwh: float | None
    reason: str | None = None

    @property
    def saved_share_per_degree(self) -> float | None:
        if not self.saved_annual_kwh or not self.space_heating_annual_kwh or not self.turn_down_c:
            return None
        return self.saved_annual_kwh / self.space_heating_annual_kwh / self.turn_down_c


def thermostat_turn_down_c(comfort_setpoint_c: float) -> float:
    """Degrees the rung can take from this set-point without crossing the health floor."""
    _require_finite("comfort_setpoint_c", comfort_setpoint_c)
    return max(0.0, min(THERMOSTAT_RUNG_C, comfort_setpoint_c - HEALTH_FLOOR_SETPOINT_C))


def thermostat_rung(**trace_kwargs) -> ThermostatRung:
    """Run the house as it is and with its thermostat turned down, on the same weather, seed and
    draws, and difference the heating meter. The rung starts from where the house is NOW (ruling
    2026-09-05 §5): a household already rationing (`constraint`) is turned down from its rationed
    set-point, so a house rationed to the floor has no rung left. Hours are untouched, so the size
    inherits the schedule finding (every home heats ~8.5h whoever is in)."""
    now = generate_premise_trace(**trace_kwargs)
    current = now.base_schedule.comfort_setpoint_c - now.constraint.setpoint_reduction_c
    turn_down = thermostat_turn_down_c(current)
    commodity = now.heating_commodity
    if commodity not in ("gas", "electricity"):
        return ThermostatRung(current, turn_down, commodity, None, None,
                              f"heated by {commodity!r}: no meter this trace keeps carries the saving")
    space = now.end_use_annual_kwh(commodity).get("space_heating", 0.0)
    if turn_down == 0.0:
        return ThermostatRung(current, 0.0, commodity, space, None,
                              f"set-point {current:.1f}°C is at or below the {HEALTH_FLOOR_SETPOINT_C:.0f}°C "
                              "health floor: the rung is not offered")
    lowered = replace(now.constraint,
                      setpoint_reduction_c=now.constraint.setpoint_reduction_c + turn_down)
    down = generate_premise_trace(**{**trace_kwargs, "constraint": lowered})
    return ThermostatRung(current, turn_down, commodity, space,
                          now.annual_kwh(commodity) - down.annual_kwh(commodity))


def _dhw_fuel_kwh(household: Household, heat_kwh: float, ambient_c: float) -> float:
    """Hot-water HEAT -> metered fuel, by system. A heat pump makes hot water at a
    worse COP than space heat because the cylinder needs a higher flow temperature
    — a real effect that a flat efficiency hides."""
    if heat_kwh <= 0.0:
        return 0.0
    if household.is_gas_heated:
        return heat_kwh / _DHW_COMBI_EFFICIENCY
    if household.is_heat_pump:
        cop = heat_pump_cop(
            ambient_c, ground_source=household.heating_system == HeatingSystem.HEAT_PUMP_GROUND
        )
        return heat_kwh / max(1.3, cop * _DHW_HEAT_PUMP_COP_PENALTY)
    # ELECTRIC_DIRECT stays "at the draw": a thermostat-only immersion reheats within the hour, and
    # whether the stock's single-rate immersions run on timers instead is NOT ESTABLISHED (G3).
    return heat_kwh  # immersion / instantaneous electric: resistive, 1:1


# ---------------------------------------------------------------------------
# Boiler auxiliary electricity — the gas boiler's own pump, fan and controls
# ---------------------------------------------------------------------------
# A gas boiler draws electricity while it fires. Until 2026-10-06 the trace put a gas-heated home's
# space heat 100% on gas, so the one heating-season electrical load such a home certainly has was
# absent. All sources: docs/market_research/the_seasonal_swing_of_a_gas_heated_homes_electricity.md.
#
# STRUCTURE, HEM-TP-14 §5 (DESNZ Home Energy Model boiler methodology, v3.0, 2025):
#     P_circ x running time + P_SB x standby time + el_flue x running time,
# with el_flue interpolated between the Ecodesign part-load and full-load powers. Running time is the
# boiler's OWN, read from the thermal solve and the hot-water draw, never from a calendar. So the
# season is an output of the weather, not an input. SAP 10.2 Table 4f's kWh/yr allowances are a
# rating convention and are NOT used here; they bound the result.
#
# NOT MODELLED, and named: the pump's ~10 W heat gain to the room (SAP Table 5a); the oldest boilers
# that may have no fan-assisted flue (that share is NOT ESTABLISHED, so every gas boiler here has
# one); a pump-overrun after the burner stops.

#: Reg. 813/2013 fiches, median of three current UK boilers (Worcester-Bosch 24 kW, 31 kW; Vaillant
#: ecoTEC plus 637): elmax 29/42/38 W, elmin 14/18/13 W, PSB 1/4/3 W. Three products are not the
#: stock, and the spread is the honest error bar.
BOILER_ELECTRICAL_FULL_LOAD_KW = 0.038
BOILER_ELECTRICAL_PART_LOAD_KW = 0.014
BOILER_STANDBY_KW = 0.003
#: The output fraction at which Reg. 813/2013 measures `elmin`: 30% of rated heat output.
_ELMIN_TEST_LOAD_FRACTION = 0.30

#: Grundfos UPS 15-50 N 130 datasheet: 35 W at speed 1, 45 W at speed 2, 50 W maximum. Speed 2 is
#: the middle setting; which speed the stock is set to is NOT ESTABLISHED (35-50 W is the range).
FIXED_SPEED_PUMP_KW = 0.045
#: SAP 10.2 Table 4f, p.168: circulation pump 41 kWh/yr (2013 or later), 165 (2012 or earlier).
SAP_TABLE_4F_PUMP_KWH_PER_YEAR = {"2013_or_later": 41.0, "2012_or_earlier": 165.0}
#: A variable-speed pump's datasheet gives a range (Grundfos UPM3 AUTO 15-70: 5-52 W), not an
#: operating point. This is the fixed-speed rating scaled by SAP's ratio of its two pump allowances,
#: assuming SAP gives both the same running hours: 11.2 W, inside the UPM3 range. A DERIVATION from
#: two sources, not a measurement; the operating point itself is NOT ESTABLISHED.
VARIABLE_SPEED_PUMP_KW = FIXED_SPEED_PUMP_KW * (
    SAP_TABLE_4F_PUMP_KWH_PER_YEAR["2013_or_later"] / SAP_TABLE_4F_PUMP_KWH_PER_YEAR["2012_or_earlier"]
)
#: Reg. 641/2009 as amended by 622/2012: circulators INTEGRATED in products must meet EEI <= 0.23
#: from this date, which in practice means a variable-speed pump.
ECODESIGN_INTEGRATED_CIRCULATOR_FROM = dt.date(2015, 8, 1)
#: The `BoilerAge` bands as `simulation.household` defines them (NEW 0-5 y, MID 5-12 y, OLD 12+ y).
#: OLD has no upper bound, so only its newest possible install date is known.
_BOILER_AGE_BAND_YEARS: dict[BoilerAge, tuple[float, float | None]] = {
    BoilerAge.NEW: (0.0, 5.0),
    BoilerAge.MID: (5.0, 12.0),
    BoilerAge.OLD: (12.0, None),
}


def boiler_pump_kw(household: Household, base_seed: int, as_of: dt.date) -> float:
    """The rated power of this premise's central-heating pump, 0.0 where there is no gas boiler.

    Which pump a boiler has follows from its install date against the Ecodesign date. The age band
    bounds that date; WHERE in the band this boiler sits is one uniform draw per premise. UNIFORM IS
    AN ASSUMPTION, NOT A SOURCE: the stock's install-year distribution is not established, and the
    band itself is assigned from build era in `simulation.household`, not observed.
    """
    if not household.is_gas_heated:
        return 0.0
    band = _BOILER_AGE_BAND_YEARS.get(household.boiler_age)
    if band is None:
        raise ValueError(
            f"a gas boiler with boiler_age={household.boiler_age.value!r} has no install window, so "
            "its pump cannot be told fixed- from variable-speed"
        )
    youngest, oldest = band
    newest_install = as_of - dt.timedelta(days=youngest * 365.25)
    if newest_install < ECODESIGN_INTEGRATED_CIRCULATOR_FROM:
        return FIXED_SPEED_PUMP_KW
    if oldest is None:
        raise ValueError(
            f"an OLD boiler ({youngest:.0f}+ years) on {as_of} may postdate "
            f"{ECODESIGN_INTEGRATED_CIRCULATOR_FROM}, and the band has no upper bound to draw within"
        )
    age_years = youngest + (oldest - youngest) * _substream(base_seed, "boiler_install").random()
    installed = as_of - dt.timedelta(days=age_years * 365.25)
    return VARIABLE_SPEED_PUMP_KW if installed >= ECODESIGN_INTEGRATED_CIRCULATOR_FROM else FIXED_SPEED_PUMP_KW


def boiler_auxiliary_kwh(
    *,
    pump_kw: float,
    rated_output_kw: float,
    space_heat_kwh: Sequence[float],
    space_duty_fraction: Sequence[float],
    dhw_heat_kwh: Sequence[float],
) -> list[float]:
    """Half-hourly boiler electricity (pump + fan/controls + standby), per HEM-TP-14 §5.

    Space heating runs for the thermal solve's own duty fraction, at the output that fraction
    implies; the fan's power is interpolated on that output between `elmin` (30%) and `elmax`
    (100%). Hot water is fired at full output for as long as its heat takes. Running time is capped
    at the whole period; outside it the boiler sits on standby.
    """
    if rated_output_kw <= 0.0:
        raise ValueError("a boiler auxiliary term needs a boiler with a rated output")
    span = 1.0 - _ELMIN_TEST_LOAD_FRACTION
    period_capacity_kwh = rated_output_kw * PERIOD_HOURS
    out: list[float] = []
    for heat, duty, dhw in zip(space_heat_kwh, space_duty_fraction, dhw_heat_kwh, strict=True):
        space_hours = duty * PERIOD_HOURS
        if space_hours > 0.0 and heat > 0.0:
            load = heat / (rated_output_kw * space_hours)
            weight = min(1.0, max(0.0, (load - _ELMIN_TEST_LOAD_FRACTION) / span))
            space_fan_kw = BOILER_ELECTRICAL_PART_LOAD_KW + weight * (
                BOILER_ELECTRICAL_FULL_LOAD_KW - BOILER_ELECTRICAL_PART_LOAD_KW
            )
        else:
            space_hours, space_fan_kw = 0.0, 0.0
        dhw_hours = max(0.0, dhw) / period_capacity_kwh * PERIOD_HOURS
        running = min(PERIOD_HOURS, space_hours + dhw_hours)
        # Where the two would overrun the period, hot water keeps its share (a combi gives it
        # priority) and space heating takes what is left.
        dhw_hours = min(dhw_hours, running)
        space_hours = running - dhw_hours
        out.append(
            pump_kw * running
            + space_fan_kw * space_hours
            + BOILER_ELECTRICAL_FULL_LOAD_KW * dhw_hours
            + BOILER_STANDBY_KW * (PERIOD_HOURS - running)
        )
    return out


# ---------------------------------------------------------------------------
# Sizing — the FRAME's blocking question, kept re-measurable
# ---------------------------------------------------------------------------


def estimate_book_cost(
    n_premises: int,
    n_days: int,
    *,
    seconds_per_premise_year: float = PREMISE_YEAR_SECONDS_MEASURED,
    workers: int = 1,
) -> dict[str, float]:
    """Projected CPU cost of generating a whole book, from the MEASURED rate.

    Deliberately arithmetic rather than a benchmark: a timing assertion in a test
    suite is flaky and would measure the CI host, not the decision. The decision
    this supports is recorded in the module docstring; this function exists so it
    can be re-derived when the book or the hardware changes, instead of being
    folklore.
    """
    if n_premises <= 0 or n_days <= 0:
        raise ValueError("book cost needs a positive premise count and day count")
    if workers <= 0:
        raise ValueError("workers must be positive")
    _require_finite("seconds_per_premise_year", seconds_per_premise_year)
    if seconds_per_premise_year <= 0:
        raise ValueError("seconds_per_premise_year must be positive")
    premise_years = n_premises * n_days / 365.25
    cpu_seconds = premise_years * seconds_per_premise_year
    return {
        "premise_years": premise_years,
        "cpu_seconds": cpu_seconds,
        "cpu_hours": cpu_seconds / 3600.0,
        "wall_hours_at_workers": cpu_seconds / 3600.0 / workers,
    }


# ---------------------------------------------------------------------------
# R15-failable controls
#
# Every one of these: rejects non-finite values FIRST, RAISES on insufficient
# input rather than passing vacuously, and has a named mutation in
# tests/simulation/test_premise_trace.py that makes it fire.
# ---------------------------------------------------------------------------


def _check_series(series: Sequence[float], *, name: str, minimum: int) -> None:
    if len(series) < minimum:
        raise ValueError(f"{name} needs at least {minimum} values, got {len(series)}")
    for value in series:
        _require_finite(name, value)


SEPARABILITY_EPSILON_KWH = 1e-12
"""The bound below which two behavioural streams count as the SAME stream.

Not a tolerance on the physics — a bound on arithmetic. The net stream is
recovered as `gross - cold`, and `(x + c) - c` is not bit-identical to `x` in
binary floating point, so two homes whose behaviour is genuinely identical differ
here by a few ULPs of a ~0.1 kWh value, i.e. of order 1e-17 kWh. 1e-12 kWh is a
nanowatt-hour — five orders of magnitude ABOVE that noise and ten orders BELOW
the 0.01 kWh perturbation the R15 mutation uses, so it is nowhere near either
edge. A leak worth the name moves a real load, not a nanowatt-hour.
"""


def _behaviour_net_of_cold(day: PremiseDayTrace) -> tuple[float, ...]:
    """The genuinely-behavioural part of the electricity stream: everything the
    household DOES, with the one thermostatic device taken back out."""
    return tuple(
        v - c for v, c in zip(day.behavioural_electricity_kwh, day.cold_appliance_kwh)
    )


def cold_appliance_load_tracks_the_room(
    cold_trace: PremiseTrace,
    warm_trace: PremiseTrace,
    *,
    min_indoor_gap_c: float = 0.5,
) -> bool:
    """The control that PAYS FOR the cold-appliance exemption in the separability
    law above: the coupling that law stops policing must be shown to exist, and to
    run in the physically correct direction.

    `cold_trace` must be the home that actually ran COLDER over the window (that
    is checked, not assumed — passing the two traces the wrong way round must fail
    rather than silently invert the claim). Given that, its fridge and freezer
    must have used STRICTLY LESS energy, because a compressor in a cold room has
    less heat to remove.

    RAISES rather than returning True when the two homes did not differ in indoor
    temperature by `min_indoor_gap_c`: a directional claim tested on two homes at
    the same temperature is vacuous, and a vacuous pass is the fail-open shape
    this project keeps finding (R15).
    """
    if not cold_trace.days or not warm_trace.days:
        raise ValueError("the room-coupling control needs at least one day on each trace")
    if len(cold_trace.days) != len(warm_trace.days):
        raise ValueError("the room-coupling control compares the SAME weather days")

    def mean_indoor(trace: PremiseTrace) -> float:
        values = [v for day in trace.days for v in day.indoor_air_c]
        for value in values:
            _require_finite("indoor air", value)
        return sum(values) / len(values)

    def cold_total(trace: PremiseTrace) -> float:
        total = sum(v for day in trace.days for v in day.cold_appliance_kwh)
        return _require_finite("cold appliance energy", total)

    gap = mean_indoor(warm_trace) - mean_indoor(cold_trace)
    if gap < min_indoor_gap_c:
        raise ValueError(
            f"the two homes differ by only {gap:.3f} C of mean indoor air, below the "
            f"{min_indoor_gap_c} C this claim needs to be non-vacuous — and a negative "
            "gap means the traces were passed in the wrong order"
        )
    return cold_total(cold_trace) < cold_total(warm_trace)


def fabric_only_moves_level_and_character(
    trace_a: PremiseTrace,
    trace_b: PremiseTrace,
    *,
    min_level_ratio: float = 1.25,
) -> bool:
    """SEPARABILITY, half one: hold Layer 2 FIXED and vary the fabric, and ONLY
    the level and the thermal character may move.

    Fires when (a) the fabric change leaked into Layer 2 — the behavioural
    electricity series or the setpoint schedule moved, which would mean the
    thermal model is reaching back into behaviour — or (b) the fabric change did
    NOT move the heat level, which would mean the fabric is not doing the work
    the design claims.

    THE ONE EXEMPTION, AND WHY IT IS NOT A HOLE (2026-08-09). The comparison is
    made NET of `cold_appliance_kwh`. A fridge is a thermostatic device, not a
    behaviour: its duty is set by the temperature of the room it stands in, so a
    leaky home that runs cold spends less on it, and requiring the gross stream to
    be bit-identical would be requiring a physically false invariance. The
    exemption is narrow (one named stream, carried in its own field) and it is
    PAID FOR rather than asserted: `cold_appliance_load_tracks_the_room` states
    the coupling as a signed claim and fires if it is absent or backwards, so the
    channel this control stops watching is watched by a control of its own. The
    mutation that proves this one still has teeth perturbs the behavioural stream
    and leaves the cold stream alone, so narrowing the comparison does not blunt
    it — see tests/simulation/test_premise_trace.py.
    """
    if not trace_a.days or not trace_b.days:
        raise ValueError("separability needs at least one day on each trace")
    if len(trace_a.days) != len(trace_b.days):
        raise ValueError("separability compares traces over the SAME weather days")

    for day_a, day_b in zip(trace_a.days, trace_b.days):
        net_a = _behaviour_net_of_cold(day_a)
        net_b = _behaviour_net_of_cold(day_b)
        for va, vb in zip(net_a, net_b):
            _require_finite("behavioural electricity", va)
            _require_finite("behavioural electricity", vb)
            if abs(va - vb) > SEPARABILITY_EPSILON_KWH:
                return False  # fabric leaked into the appliance stream
        for sa, sb in zip(day_a.setpoint_c, day_b.setpoint_c):
            if sa != sb:
                return False  # fabric leaked into the setpoint schedule

    heat_a = sum(d.heat_total_kwh for d in trace_a.days)
    heat_b = sum(d.heat_total_kwh for d in trace_b.days)
    _require_finite("heat total", heat_a)
    _require_finite("heat total", heat_b)
    if min(heat_a, heat_b) <= 0.0:
        return False
    ratio = max(heat_a, heat_b) / min(heat_a, heat_b)
    return ratio >= min_level_ratio


def _free_running_character(trace: PremiseTrace) -> float:
    """A pure Layer 1 statistic: the mean overnight indoor-air fall while the heat
    source is off. It depends on tau_m and the heat-loss coefficient, and on
    nothing Layer 2 supplies."""
    falls: list[float] = []
    for day in trace.days:
        # Periods 0-10 (00:00-05:00): before any morning schedule, heat off.
        window = day.indoor_air_c[0:11]
        if sum(day.heating_fuel_kwh[0:11]) > 1e-9:
            continue
        falls.append(window[0] - window[-1])
    if not falls:
        raise ValueError("no free-running window found — cannot judge fabric character")
    return sum(falls) / len(falls)


def behaviour_only_moves_timing_and_volume(
    trace_a: PremiseTrace,
    trace_b: PremiseTrace,
    *,
    character_tolerance_c: float = 0.02,
) -> bool:
    """SEPARABILITY, half two: hold the FABRIC fixed and vary Layer 2, and ONLY
    the timing and the volume may move.

    Fires when Layer 2 has reached inside the thermal model: the fabric parameter
    vector or the free-running thermal character changed. Also fires when varying
    Layer 2 changed nothing at all, which would mean the seam is dead.
    """
    if not trace_a.days or not trace_b.days:
        raise ValueError("separability needs at least one day on each trace")
    fa, fb = trace_a.fabric, trace_b.fabric
    for attr in ("r_ia_k_per_kw", "r_im_k_per_kw", "c_i_kwh_per_k", "c_m_kwh_per_k", "floor_area_m2"):
        va, vb = getattr(fa, attr), getattr(fb, attr)
        _require_finite(attr, va)
        _require_finite(attr, vb)
        if va != vb:
            return False  # behaviour moved the fabric — contract broken

    char_a = _free_running_character(trace_a)
    char_b = _free_running_character(trace_b)
    _require_finite("free-running character", char_a)
    _require_finite("free-running character", char_b)
    if abs(char_a - char_b) > character_tolerance_c:
        return False

    # ... and the seam must actually DO something: timing or volume must move.
    timing_a = tuple(trace_a.days[0].setpoint_c)
    timing_b = tuple(trace_b.days[0].setpoint_c)
    volume_a = sum(d.heat_total_kwh for d in trace_a.days)
    volume_b = sum(d.heat_total_kwh for d in trace_b.days)
    return timing_a != timing_b or volume_a != volume_b


def away_days_are_representable(
    trace: PremiseTrace,
    *,
    low_period_kwh: float = 0.05,
    min_block_periods: int = 6,
    min_blocks: int = 1,
) -> bool:
    """L1.3: an empty house must be REPRESENTABLE AND PRESENT.

    Fires when the trace never falls to an unoccupied level for a sustained block
    — the shipped generator's defect (no half-hour below 0.05 kWh in ten years).
    """
    if len(trace.days) < 30:
        raise ValueError("trough behaviour needs at least 30 days to be meaningful")
    _require_finite("low_period_kwh", low_period_kwh)
    blocks = 0
    for day in trace.days:
        run = 0
        for value in day.electricity_kwh:
            _require_finite("electricity", value)
            if value < low_period_kwh:
                run += 1
                if run == min_block_periods:
                    blocks += 1
            else:
                run = 0
    return blocks >= min_blocks


def hdd_response_gradient(
    daily_kwh: Sequence[float],
    daily_mean_temp_c: Sequence[float],
    *,
    base_temp_c: float = 15.5,
) -> float:
    """kWh per heating-degree-day for ONE premise — the per-home version of the
    single national constant `GAS_HEATING_KWH_PER_DEGREE_DAY = 8.0`."""
    if len(daily_kwh) != len(daily_mean_temp_c):
        raise ValueError("daily series must be the same length")
    _check_series(daily_kwh, name="daily kwh", minimum=60)
    _check_series(daily_mean_temp_c, name="daily mean temp", minimum=60)
    hdd = [max(0.0, base_temp_c - t) for t in daily_mean_temp_c]
    n = len(hdd)
    mean_h = sum(hdd) / n
    mean_k = sum(daily_kwh) / n
    cov = sum((h - mean_h) * (k - mean_k) for h, k in zip(hdd, daily_kwh))
    var = sum((h - mean_h) ** 2 for h in hdd)
    if var <= 0.0:
        raise ValueError("no heating-degree-day variation in the window — gradient undefined")
    return cov / var


def hdd_response_varies_between_homes(
    gradients: Mapping[str, float], *, min_spread_ratio: float = 1.5
) -> bool:
    """G.3: the HDD response must VARY between homes with fabric.

    Fires on the shipped defect — one national constant applied to every home.
    """
    if len(gradients) < 3:
        raise ValueError("between-home spread needs at least three homes")
    values = list(gradients.values())
    for value in values:
        _require_finite("hdd gradient", value)
    lo, hi = min(values), max(values)
    if lo <= 0.0:
        return False
    return hi / lo >= min_spread_ratio


def seasonal_ratio(daily_kwh: Sequence[float], day_of_year: Sequence[int]) -> float:
    """Winter (Dec–Feb) mean daily kWh divided by summer (Jun–Aug) mean."""
    if len(daily_kwh) != len(day_of_year):
        raise ValueError("daily series must be the same length")
    _check_series(daily_kwh, name="daily kwh", minimum=180)
    winter = [k for k, d in zip(daily_kwh, day_of_year) if d <= 59 or d >= 335]
    summer = [k for k, d in zip(daily_kwh, day_of_year) if 152 <= d <= 243]
    if not winter or not summer:
        raise ValueError("window does not cover both a winter and a summer")
    summer_mean = sum(summer) / len(summer)
    if summer_mean <= 0.0:
        raise ValueError("summer consumption is zero — seasonal ratio undefined")
    return (sum(winter) / len(winter)) / summer_mean


def seasonal_gas_ratio_in_band(
    daily_kwh: Sequence[float],
    day_of_year: Sequence[int],
    *,
    band: tuple[float, float] = (2.5, 9.0),
) -> bool:
    """G.2: the winter/summer gas ratio must stay in its DIAGNOSTIC band.

    The band is a sanity flag anchored on the currently-observed ~4.6x for
    dual-fuel homes, NEVER a target (R12). Drift toward an edge triggers R4
    (diagnose the mechanism), never a tuning pass.
    """
    ratio = seasonal_ratio(daily_kwh, day_of_year)
    _require_finite("seasonal ratio", ratio)
    return band[0] <= ratio <= band[1]


def daily_variability_is_non_degenerate(
    daily_kwh: Sequence[float], *, min_coefficient_of_variation: float = 0.15
) -> bool:
    """G.4: day-to-day variability of daily totals must be non-degenerate.

    Fires on a generator whose daily total is a smooth function of the daily mean
    temperature alone.
    """
    _check_series(daily_kwh, name="daily kwh", minimum=60)
    n = len(daily_kwh)
    mean = sum(daily_kwh) / n
    if mean <= 0.0:
        raise ValueError("cannot judge variability of an all-zero series")
    sd = math.sqrt(sum((k - mean) ** 2 for k in daily_kwh) / n)
    return sd / mean >= min_coefficient_of_variation


def annual_level_spread_is_material(
    annual_kwh: Mapping[str, float], *, min_p90_p10_ratio: float = 1.8
) -> bool:
    """L2.4: annual totals must span a real range across the population.

    Fires on the shipped defect (annual totals within 8% of each other) and on the
    named mutation (set every home to the population mean). Judged against NEED /
    Ofgem TDCV spread, which parameterise nothing here.
    """
    if len(annual_kwh) < 5:
        raise ValueError("scale spread needs at least five homes")
    values = sorted(annual_kwh.values())
    for value in values:
        _require_finite("annual kwh", value)
    p10 = values[max(0, int(0.10 * (len(values) - 1)))]
    p90 = values[min(len(values) - 1, int(math.ceil(0.90 * (len(values) - 1))))]
    if p10 <= 0.0:
        return False
    return p90 / p10 >= min_p90_p10_ratio


def prebound_response_is_live(
    responses: Sequence[ComfortConstraint], *, min_total_movement: float = 0.25
) -> bool:
    """The prebound effect must be a MECHANISM, not a constant.

    `responses` is a sequence ordered by increasing stress (income stress, price,
    bill). The constraint must be MONOTONE NON-DECREASING and must move
    materially end-to-end. Fires on the shipped defect: one hard-coded constant
    ("adjusted 50% toward 1.0") that is the same for every household at every
    price.
    """
    if len(responses) < 3:
        raise ValueError("liveness needs at least three points on the stress axis")
    intensities = [r.rationing_intensity for r in responses]
    for value in intensities:
        _require_finite("rationing intensity", value)
    for earlier, later in zip(intensities, intensities[1:]):
        if later < earlier - 1e-12:
            return False
    return (intensities[-1] - intensities[0]) >= min_total_movement


def implied_cop_series(trace: PremiseTrace) -> list[tuple[float, float]]:
    """(mean ambient, implied COP) per day for a heat-pump premise."""
    if not trace.days:
        raise ValueError("an empty trace has no COP series")
    out: list[tuple[float, float]] = []
    for day in trace.days:
        heat = sum(day.heat_delivered_kwh)
        fuel = sum(day.heating_fuel_kwh)
        if heat <= 0.0 or fuel <= 0.0:
            continue
        _require_finite("heat", heat)
        _require_finite("fuel", fuel)
        out.append((day.mean_ambient_c, heat / fuel))
    if len(out) < 30:
        raise ValueError("too few heating days to judge the COP relationship")
    return out


def heat_pump_cop_falls_with_cold(trace: PremiseTrace, *, min_drop: float = 0.3) -> bool:
    """The LCT rewiring made falsifiable: a heat pump's implied COP must FALL as
    ambient falls, so its electricity rises super-linearly in a cold snap.

    Fires on the mutation that flattens the COP — which is exactly today's flat
    `ELEC_HEATING_KWH_PER_DEGREE_DAY["heat_pump"] = 1.2`.
    """
    series = implied_cop_series(trace)
    series.sort(key=lambda pair: pair[0])
    cut = max(5, len(series) // 4)
    coldest = sum(c for _, c in series[:cut]) / cut
    mildest = sum(c for _, c in series[-cut:]) / cut
    _require_finite("coldest COP", coldest)
    _require_finite("mildest COP", mildest)
    return (mildest - coldest) >= min_drop


def annual_level_in_band(
    annual_kwh: float, band: tuple[float, float], *, label: str = "annual"
) -> bool:
    """G.1 / L2.4 level check against an EXTERNAL anchor (Ofgem TDCV, NEED).

    A DIAGNOSTIC BAND, never a target (R12): a value outside it triggers R4, and
    it may never be closed by tuning the generator toward the anchor.
    """
    _require_finite(label, annual_kwh)
    if band[0] >= band[1] or band[0] <= 0:
        raise ValueError(f"invalid band {band!r}")
    return band[0] <= annual_kwh <= band[1]

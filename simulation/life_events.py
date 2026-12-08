"""Phase B — Life events engine.

Generates household-level life events that change physical attributes over time.
Events are timestamped, typed, and immutable — state is reconstructed by replaying
the event log from the household's baseline.

Event types modelled:
- solar_install: customer installs solar PV (typically 1-3 kWp resi, 3-10 kWp SME)
- ev_acquired: customer acquires an electric vehicle
- boiler_replaced: old boiler replaced with new (resets boiler_age to NEW)
- heat_pump_installed: gas boiler replaced with heat pump (changes heating_system)
- battery_installed: battery storage added (typically after solar install)
- smart_meter_installed: smart meter fitted (if not already). Not emitted by the
  per-household generator loop below: `smart_meter_installed_event` emits it per
  PREMISE, and the read feed acts on it behind `meter_reads.SMART_METER_EXCHANGE`
  (default on since 2026-12-01, the D48 flip).
- insulation_upgraded: loft or wall insulation improved (upgrades InsulationLevel)
- job_loss: economic life event (income_stress -> HIGH), and it draws its own spell
- reemployed: the job-loss spell ends at its drawn date (HIGH -> MODERATE, the scar)
- income_scar_ended: a reduced-income spell ends on its date (MODERATE -> LOW): five years after
  re-employment or a separation, 52 weeks after a birth
- income_recovery: the annual coin out of HIGH, now only for illness and the opening stock
- new_baby: economic life event (income_stress LOW -> MODERATE)
- retirement_starts: leaves income_stress alone (a level change, not a strain; see below)
- illness: economic life event (income_stress -> HIGH, shares income_recovery's own
  HIGH->LOW transition -- W2_5_life_event_stream, 2026-07-13)
- divorce: economic life event (income_stress LOW -> MODERATE -- W2_5_life_event_stream,
  2026-07-13)

Epistemic constraint: these events are SIM ground truth.  The company layer
cannot read this log directly.  It observes consequences — higher electricity
consumption, change in MPAN metering type, outbound contact from customer, or
EPC rating update from the national register.  The company-side detection/
inference twin (C7_life_event_detection) must recover these events from
observable behaviour; it never reads this stream.

RNG substream discipline (C-S2, CLAUDE.md; W2_5_life_event_stream 2026-07-13):
each event type draws from its OWN named, deterministically-seeded substream
(see `_substream` / `_LIFE_EVENT_SUBSTREAMS`).  A new draw in one subsystem
therefore can NEVER shift the random numbers another subsystem draws — the
structural fix for the real 01:09Z incident where adding illness/divorce draws
to a single shared econ RNG shifted every downstream (job_loss/new_baby/
retirement) draw.  Substream seeds derive from a STABLE hash (sha256/md5), so
replay is deterministic across processes regardless of PYTHONHASHSEED.

Calibration sources: docs/market_research/HUMAN_SIMULATION_RESEARCH.md
- Solar: Finding 5 (DESNZ REPD, 3% 2016 → 5.7% 2025)
- EV: Finding 6 (DfT + EHS, 0.3% 2016 → 7% 2025)
- Heat pump: Finding 4 (EHS AT4, ~0.8% 2022 → ~2% 2025)
"""

from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, fields, replace
from datetime import date, timedelta
from typing import Literal

from simulation.household import (
    BoilerAge,
    BuildEra,
    HeatingSystem,
    Household,
    IncomeStress,
    InsulationLevel,
    PropertyType,
)


EventType = Literal[
    "solar_install",
    "ev_acquired",
    "boiler_replaced",
    "heat_pump_installed",
    "battery_installed",
    "smart_meter_installed",
    "insulation_upgraded",
    "job_loss",
    "reemployed",
    "income_scar_ended",
    "income_recovery",
    "new_baby",
    "retirement_starts",
    "illness",
    "divorce",
]


@dataclass(frozen=True)
class LifeEvent:
    """An immutable event that changes a household's physical state."""

    customer_id: str
    event_date: str          # YYYY-MM-DD
    event_type: EventType
    payload: dict            # event-specific attributes (e.g. solar_kwp=3.8)


# ---------------------------------------------------------------------------
# Annual probability tables — calibrated to UK-wide penetration curves
# ---------------------------------------------------------------------------

# Solar PV: year → marginal annual install probability for a resi home without solar.
# Derived from DESNZ REPD cumulative domestic installs / 28.4M households.
# Finding 5: 3.0% stock in 2016, rising to 5.7% by 2025 (~0.3% annual new installs/yr).
_SOLAR_INSTALL_PROB_BY_YEAR: dict[int, float] = {
    2016: 0.0030,
    2017: 0.0028,
    2018: 0.0025,
    2019: 0.0023,
    2020: 0.0025,
    2021: 0.0030,
    2022: 0.0035,   # energy crisis drove installs
    2023: 0.0040,
    2024: 0.0038,
    2025: 0.0035,
}

# EV acquisition: year → annual probability for a household without EV.
# Finding 6: stock 0.3% (2016) → 7% (2025); annual new penetration 0.1%→1.0%.
_EV_ACQUIRED_PROB_BY_YEAR: dict[int, float] = {
    2016: 0.001,
    2017: 0.002,
    2018: 0.003,
    2019: 0.005,
    2020: 0.007,
    2021: 0.010,
    2022: 0.013,
    2023: 0.015,
    2024: 0.016,
    2025: 0.016,
}

# Heat pump: year → annual probability for a gas-heated home.
# Finding 4: ~0.1% 2016, ~0.3% 2022, ~0.4% 2025; BUF target 600k/yr by 2028.
_HEAT_PUMP_INSTALL_PROB_BY_YEAR: dict[int, float] = {
    2016: 0.001,
    2017: 0.001,
    2018: 0.002,
    2019: 0.002,
    2020: 0.002,
    2021: 0.003,
    2022: 0.003,
    2023: 0.004,
    2024: 0.005,
    2025: 0.006,
}

# Boiler replacement: annual probability for homes with an OLD boiler (~14-year life).
# Source: Valiant / Worcester Bosch industry data — average UK boiler lifespan 12-15 yrs.
_BOILER_REPLACE_PROB_OLD = 0.09    # ~11yr expected remaining life for OLD boiler
_BOILER_REPLACE_PROB_MID = 0.04    # ~25yr for MID
_BOILER_REPLACE_PROB_NEW = 0.01    # almost never replaced when new

# Insulation upgrade: resi customers with POOR insulation, annual ECO scheme eligibility.
# Source: ECO4 budget allocation — ~400k homes/yr in 2022-25.
_INSULATION_UPGRADE_PROB_POOR = 0.03
_INSULATION_UPGRADE_PROB_PARTIAL = 0.01

# Battery storage: conditional on solar install; annual probability of adding battery.
# BEIS: ~15% of solar homes have batteries as of 2024; growing.
_BATTERY_INSTALL_PROB_WITH_SOLAR_BY_YEAR: dict[int, float] = {
    2016: 0.002,
    2017: 0.004,
    2018: 0.006,
    2019: 0.008,
    2020: 0.012,
    2021: 0.018,
    2022: 0.025,
    2023: 0.035,
    2024: 0.040,
    2025: 0.045,
}


# Economic life events: income stress
#
# BOTH RATES BELOW ARE PER PERSON, and they are drawn over the household's own composition
# (`_household_draw_prob`). Until 2026-10-03 each was applied once per HOUSEHOLD, so a home of four
# drew one person's chance of a birth and a retired couple drew a worker's chance of losing a job
# (finding SEAT_FINDING_TWO_LIFE_EVENT_RATES_ARE_PER_PERSON_FIGURES_APPLIED_PER_HOUSEHOLD_2026-10-02).
# The names carry their unit so the next reader cannot apply one per household again;
# `tests/simulation/test_a_per_person_life_event_rate_is_drawn_per_person.py` refuses it.
#
# Job loss: UK annual unemployment entry rate ~2.2% of working-age EMPLOYED people.
# Source: ONS Labour Market Statistics 2016-2025
_JOB_LOSS_ANNUAL_PROB_PER_EMPLOYED_PERSON = 0.022

# Income recovery: conditional on HIGH stress, tried once a year. A household state transition,
# so per household is the right unit here. Its comment used to say "median UK unemployment spell
# ~6 months"; as written it gives a 19-month median (docs/market_research/
# income_shock_depth_and_duration_b7.md s4). Since B7 slice (d) a JOB LOSS no longer uses it: the
# spell is drawn below. Illness and a household already HIGH at the draw still do. GAP: no
# published illness-spell length has been read, and the opening stock's elapsed spell is unknown.
_INCOME_RECOVERY_ANNUAL_PROB = 0.50

# The job-loss spell, a stated belief from two ONS sources (income_shock_depth_and_duration_b7.md
# s6.1): new spells are two geometric types. A long type of about a tenth (6-15%) exits at about
# 0.06-0.08 a month. The short type's hazard is DERIVED, so that the median time from job loss to
# work is 4 months (the 3-6 month band). At that point a new spell is still running at 12 months
# 13.7% of the time (band 4-15%). 4 is the longest median the band allows before the 12-month tail
# leaves it, so of the admissible spells it is the one that errs against the thesis (F11).
_JOB_LOSS_SPELL_LONG_TYPE_SHARE = 0.10
# EVIDENCE RANGE 0.06-0.08 a month (income_shock_depth_and_duration_b7.md s6.1).
_JOB_LOSS_SPELL_LONG_TYPE_MONTHLY_EXIT = 0.07
# EVIDENCE RANGE 3-6 months, the top the 12-month tail admits (same page, s6.1).
_JOB_LOSS_SPELL_MEDIAN_MONTHS = 4.0
_JOB_LOSS_SPELL_SHORT_TYPE_MONTHLY_EXIT = 1.0 - (
    (0.5 - _JOB_LOSS_SPELL_LONG_TYPE_SHARE
     * (1.0 - _JOB_LOSS_SPELL_LONG_TYPE_MONTHLY_EXIT) ** _JOB_LOSS_SPELL_MEDIAN_MONTHS)
    / (1.0 - _JOB_LOSS_SPELL_LONG_TYPE_SHARE)
) ** (1.0 / _JOB_LOSS_SPELL_MEDIAN_MONTHS)
_DAYS_PER_MONTH = 365.25 / 12

# The scar after re-employment (Beduk et al. 2025, s6.2): household income about 17% under its
# old level in year one, fading to nothing over about five years. It is carried as MODERATE
# ("reduced income") for the whole five years, which overstates the later, smaller years: the
# error runs against the thesis (F11). GAP: the year-by-year UK path, in a full text not yet read.
_INCOME_SCAR_YEARS = 5

# Every route into MODERATE ends on a date. Until 2026-11-30 only the job-loss scar did, and MODERATE
# rose every year in every build era (finding WORKER_FINDING_THE_WORLDS_MODERATE_STRESS_HAS_NO_EXIT_
# SO_STRESS_DRIFTS_FROM_8_TO_20_PERCENT_2026-10-16.md). Evidence:
# docs/market_research/moderate_income_stress_duration_after_birth_separation_retirement_2026-11-30.md.
# A separation: a separating woman's household income is ~38% down in the split year, ~22% at year
# 3, 10-18% at year 5+ (Fisher & Low 2016; Jenkins 2008); men's is not reduced on average. EVIDENCE
# RANGE 3 years (low-income third) to never (high-income third); 5 matches the job-loss scar's
# fade to ~10%.
_SEPARATION_SCAR_YEARS = 5
# A birth: no published years-since-birth household path (GAP), and the one UK household estimate
# finds no average effect (Vagni & Breen 2021, abstract only). The strain carried is the leave: 52
# weeks of statutory maternity leave, 39 of them paid. EVIDENCE RANGE 39-52 weeks; the top errs
# towards more strain (F11).
_BIRTH_STRAIN_DAYS = 52 * 7

# New baby: UK crude birth rate 10.7 per 1,000 POPULATION (all ages, so every person in the home
# counts toward it -- that is what makes the book's total births match the published rate).
# Source: ONS Birth Summary Tables
_NEW_BABY_ANNUAL_PROB_PER_PERSON = 0.0107


def _household_draw_prob(per_person: float, persons: int) -> float:
    """Chance at least one of `persons` independent people has the event this year."""
    return 1.0 - (1.0 - per_person) ** max(0, persons)


def _household_persons(household: Household) -> tuple[int, int]:
    """`(people, employed_people)` for this home, from the world's own composition record.

    The same draws every other reader of this home sees (`dwelling_records`), so the life-event
    stream cannot disagree with the demand model about who lives here.

    EMPLOYED PEOPLE IS A LOWER BOUND, AND THE GAP IS NAMED. The record carries
    `someone_employed` -- whether ANYONE works -- not how many do. So a working home counts one
    employed person and a workless one counts none. A two-earner home therefore draws job loss
    for one earner. The published per-household figure that would close this is the ONS
    "working and workless households" release (employed adults per working household). It has
    not been sourced into the knowledge layer, so no multiplier is invented to stand in for it.
    """
    from simulation.dwelling_records import composition_cuts_for, people_count_for_area

    people = people_count_for_area(household.customer_id, household.output_area,
                                   bedrooms=household.bedrooms)
    _pensioner, someone_employed = composition_cuts_for(household.customer_id)
    return people, (1 if someone_employed else 0)

# Retirement: calibrated to build era. Typical UK retirement age ~65.
# ERA_1945_1964 occupants: born 1945–64, aged 52–71 in 2016 — peak cohort.
# Source: ONS Labour Force Survey — economic inactivity by age
_RETIREMENT_PROB_BY_ERA: dict[str, float] = {
    "pre_1919":   0.000,  # already retired pre-simulation
    "1919_1944":  0.000,  # already retired pre-simulation
    "1945_1964":  0.035,  # peak retirement cohort 2016-2025
    "1965_1980":  0.008,  # approaching retirement by 2025
    "1981_2000":  0.000,  # too young
    "post_2000":  0.000,  # too young
}

# Illness (serious/long-term, income_stress -> HIGH, W2_5_life_event_stream 2026-07-13):
# no direct UK annual NEW-ONSET incidence rate was found (2026-07-13 DISCOVER pass,
# two search attempts) -- ONS/Health Foundation data gives disability PREVALENCE
# growth of ~0.9 percentage points/year (2019-2023), used here as an honestly-caveated
# proxy. This is a NET figure (new onset minus recovery/death already netted out), so
# it likely UNDERSTATES true gross onset incidence -- a real, named limitation, not
# hidden. Recovery shares job_loss's own income_recovery transition (income_stress is
# a single state variable in this model, not tracked per-cause).
_ILLNESS_ANNUAL_PROB = 0.009

# Divorce (income_stress LOW -> MODERATE, W2_5_life_event_stream 2026-07-13):
# 102,678 divorces in England & Wales, 2023 (ONS) / 28.4 million UK households, 2023
# (ONS Families and Households) =~ 0.36% per household/year. Applied to ALL households
# (not conditioned on marital status, which this model does not track) -- same
# simplification level as new_baby's own per-household (not per-fertile-age-woman) rate.
_DIVORCE_ANNUAL_PROB = 0.0036


# Demographic / economic life events model PEOPLE living in a dwelling: income
# stress from redundancy (job_loss/income_recovery), a new child (new_baby),
# retirement, long-term illness, divorce.  They are RESIDENTIAL-ONLY by
# construction -- a business account (SME/I&C) has no "new baby" or "retirement"
# (that residential-only-semantics-on-a-business absurdity is exactly the R10
# class W2_6_sme_distress_twin exists to replace, modelling the SME/I&C
# population's distress via sector shocks / insolvency instead).  The generator
# gates this WHOLE set behind `household.is_residential`; the physical-adoption
# events (solar/EV/heat-pump/boiler/insulation/battery/smart-meter) are NOT in
# this set -- each has its own per-event physical-eligibility gate above.
#
# `is_residential` is a PROPERTY_TYPE test, used here as a proxy for
# segment=='resi' because Household does not carry `segment`.  For the authored
# customer roster the two are an exact match (no business-segment customer maps
# to a residential property_type); that alignment is a locked invariant, not an
# assumption -- see tests/simulation/test_phase_b_life_events.py
# ::test_real_roster_business_segment_never_residential, which fails loudly the
# moment a future roster puts an SME/I&C account in a residential dwelling.
_RESIDENTIAL_ONLY_DEMOGRAPHIC_EVENTS: frozenset[str] = frozenset({
    "job_loss",
    "reemployed",
    "income_scar_ended",
    "income_recovery",
    "new_baby",
    "retirement_starts",
    "illness",
    "divorce",
})


# ---------------------------------------------------------------------------
# Named RNG substreams — one per emitted event type (C-S2 substream discipline)
# ---------------------------------------------------------------------------
# Every event type the generator can EMIT draws from its own named substream.
# Order is irrelevant to isolation (each substream is an independent function of
# (base_seed, name)); this tuple exists so tests can enumerate the contract and
# so a future event type is added by APPENDING a name, never by threading a new
# draw through an existing stream.
_LIFE_EVENT_SUBSTREAMS: tuple[str, ...] = (
    "solar_install",
    "battery_installed",
    "ev_acquired",
    "heat_pump_installed",
    "boiler_replaced",
    "insulation_upgraded",
    "job_loss",
    "income_recovery",
    "new_baby",
    "retirement_starts",
    "illness",
    "divorce",
    # The job-loss spell's type and length, which date `reemployed`. Kept apart from the onset
    # stream (the B7 FRAME): reshaping the spell must not change WHICH households lose a job.
    "reemployed",
)

# Emitted, and draws nothing: its date is the start of the reduced-income spell plus its length.
_DRAW_FREE_EVENTS: frozenset[str] = frozenset({"income_scar_ended"})


def _substream(base_seed: int, name: str) -> random.Random:
    """Return an independent RNG for a named event-type substream.

    Derived from a STABLE sha256 of ``base_seed:name`` (not Python's
    per-process-salted ``hash()``), so the same (base_seed, name) always yields
    the same stream across processes — a hard requirement for C-S2 deterministic
    replay.  Because each name seeds an independent generator, introducing a new
    named substream can never consume from, or shift, any existing substream's
    sequence.
    """
    digest = hashlib.sha256(f"{base_seed}:{name}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _base_seed_for(household: Household, seed: int | None) -> int:
    """Resolve the base seed for a household's event streams.

    Uses a STABLE md5 of the customer_id when no explicit seed is given (the
    built-in ``hash()`` is salted per process and would break replay).
    """
    if seed is not None:
        return seed
    return int(hashlib.md5(household.customer_id.encode()).hexdigest()[:8], 16)


def _annual_prob(table: dict[int, float], year: int) -> float:
    """Look up annual probability, clamping to table bounds."""
    if year <= min(table):
        return table[min(table)]
    if year >= max(table):
        return table[max(table)]
    return table[year]


def _job_loss_spell_days(rng: random.Random) -> int:
    """Draw one job-loss spell, in days, from the two-type mixture above (continuous geometric)."""
    if rng.random() < _JOB_LOSS_SPELL_LONG_TYPE_SHARE:
        hazard = _JOB_LOSS_SPELL_LONG_TYPE_MONTHLY_EXIT
    else:
        hazard = _JOB_LOSS_SPELL_SHORT_TYPE_MONTHLY_EXIT
    months = math.log(1.0 - rng.random()) / math.log(1.0 - hazard)
    return max(1, round(months * _DAYS_PER_MONTH))


def _random_date_in_year(year: int, rng: random.Random) -> str:
    """Return a random date within the calendar year."""
    start = date(year, 1, 1)
    day_of_year = rng.randint(0, 364)
    return (start + timedelta(days=day_of_year)).isoformat()


def generate_life_events(
    household: Household,
    sim_start_year: int,
    sim_end_year: int,
    seed: int | None = None,
    adoption_eligibility_multiplier: "float | dict" = 1.0,
) -> list[LifeEvent]:
    """Generate all life events for a household over the simulation period.

    Events are generated independently per year via Bernoulli trials on
    annual probability tables calibrated to UK government statistics.

    Args:
        household: The household's baseline physical state at sim_start_year.
        sim_start_year: First year to generate events for (inclusive).
        sim_end_year: Last year to generate events for (inclusive).
        seed: Optional RNG seed for reproducibility. Derived from customer_id
              if None, ensuring deterministic per-customer event streams.
        adoption_eligibility_multiplier: BUILD_PLAN step 2 (tenure→low-carbon-
              adoption gating, SEGMENTATION_GENERATOR_BUILD_PLAN.md /
              SEGMENTATION_RECONCILIATION_FRAME.md §0). Multiplies the annual
              probability of the three LOW-CARBON adoption events (solar_
              install, ev_acquired, heat_pump_installed) ONLY -- boiler
              replacement, insulation, and the economic/demographic events are
              untouched.

              Accepts EITHER form:
                * a float -- applied to ALL THREE gates identically (the
                  original asset-agnostic API, unchanged).
                * a dict {"solar_pv": x, "ev": y, "heat_pump": z} -- a PER-ASSET
                  factor (director CONFIRMED 2026-07-22): each gate uses its own
                  asset's factor, because a renter's barrier to solar (roof mod),
                  to an EV (already carried by has_driveway) and to a heat pump
                  (landlord capital call) are physically distinct. Produced by
                  `simulation.population_draw.low_carbon_adoption_eligibility_
                  multipliers_by_asset(cohort_tenure)`. A missing asset key falls
                  back to 1.0 (that gate ungated).

              DEFAULT 1.0 (no gating -- byte-identical to every existing call
              site, proven by `test_default_multiplier_is_byte_identical_to_no_
              multiplier`; a uniform dict {a:v,...} is byte-identical to the
              float v). Live-run WIRING (passing a real per-household tenure
              factor) is deliberately NOT done in this pass (R13: population-draw
              live-run activation is director-reserved curriculum, matching the
              precedent on W2_2_population_draw's maturity-map history -- this
              parameter is the tested MECHANISM, item 5 is the activation). Each
              per-gate factor is clamped to [0, 1] (a multiplier can only reduce/
              preserve eligibility, never manufacture probability mass above 1.0
              -- R15 fail-closed on a malformed caller value).

    Returns:
        Sorted list of LifeEvents. Empty list if no events occur.
    """
    base_seed = _base_seed_for(household, seed)

    # Resolve the adoption gating to one clamped [0,1] factor PER asset gate. A
    # scalar applies to all three (byte-identical to the original API); a dict is
    # read per-asset with a missing key defaulting to 1.0 (that gate ungated).
    def _gate_factor(asset: str) -> float:
        if isinstance(adoption_eligibility_multiplier, dict):
            raw = adoption_eligibility_multiplier.get(asset, 1.0)
        else:
            raw = adoption_eligibility_multiplier
        # Reject a non-finite (NaN / +-inf) caller value EXPLICITLY and fail
        # CLOSED (0.0 = no adoption), independent of the min/max operand order
        # below (R15 NaN-blind class, feedback_comparison_guards_are_nan_blind).
        # A NaN sails through comparison guards -- NaN < x and NaN > x are BOTH
        # False -- so the clamp `min(1.0, max(0.0, raw))` happens to map NaN to
        # 0.0 only by the incidental order of its operands: flip it to the
        # semantically-identical-for-finite-inputs `max(0.0, min(1.0, raw))` and
        # NaN would clamp to 1.0 (fail-OPEN: a malformed multiplier manufactures
        # FULL ungated adoption). This isfinite guard makes the docstring's
        # "R15 fail-closed on a malformed caller value" true by construction,
        # not by luck. isfinite(inf) is False too, so a runaway +inf also fails
        # closed here rather than clamping to 1.0.
        if not (isinstance(raw, (int, float)) and math.isfinite(raw)):
            return 0.0
        return min(1.0, max(0.0, raw))

    _adopt_mult_solar = _gate_factor("solar_pv")
    _adopt_mult_ev = _gate_factor("ev")
    _adopt_mult_hp = _gate_factor("heat_pump")
    # One independent, named substream per emitted event type (C-S2). A draw in
    # any one of these can never shift the sequence any other one produces, so a
    # future event type is added by APPENDING a substream, not by threading a new
    # draw through a shared stream (the 01:09Z incident's root cause).
    sub = {name: _substream(base_seed, name) for name in _LIFE_EVENT_SUBSTREAMS}

    events: list[LifeEvent] = []

    # Track mutable state for conditional logic (e.g. battery only if solar)
    has_solar = household.has_solar
    has_battery = household.has_battery
    has_ev = household.has_ev
    boiler_age = household.boiler_age
    insulation = household.insulation
    heating = household.heating_system
    income_stress = household.income_stress
    is_retired = False
    # A job-loss spell ends, and a scar fades, on a DATE, not on a yearly coin. Each is carried
    # across years until the year it falls in.
    spell_end: date | None = None
    scar_end: date | None = None
    if household.is_residential:
        _people, _employed = _household_persons(household)
        job_loss_prob = _household_draw_prob(_JOB_LOSS_ANNUAL_PROB_PER_EMPLOYED_PERSON, _employed)
        new_baby_prob = _household_draw_prob(_NEW_BABY_ANNUAL_PROB_PER_PERSON, _people)

    for year in range(sim_start_year, sim_end_year + 1):

        # -- Solar PV install --
        if (not has_solar
                and household.is_residential
                and household.property_type != PropertyType.FLAT
                and household.roof_aspect not in ("north", "na")):
            prob = _annual_prob(_SOLAR_INSTALL_PROB_BY_YEAR, year) * _adopt_mult_solar
            _s = sub["solar_install"]
            if _s.random() < prob:
                kwp = round(_s.uniform(2.5, 4.5), 1)
                events.append(LifeEvent(
                    customer_id=household.customer_id,
                    event_date=_random_date_in_year(year, _s),
                    event_type="solar_install",
                    payload={"solar_kwp": kwp},
                ))
                has_solar = True

        # -- Battery install (conditional on solar) --
        if has_solar and not has_battery:
            prob = _annual_prob(_BATTERY_INSTALL_PROB_WITH_SOLAR_BY_YEAR, year)
            _s = sub["battery_installed"]
            if _s.random() < prob:
                kwh = round(_s.uniform(4.0, 13.5), 1)
                events.append(LifeEvent(
                    customer_id=household.customer_id,
                    event_date=_random_date_in_year(year, _s),
                    event_type="battery_installed",
                    payload={"battery_kwh": kwh},
                ))
                has_battery = True

        # -- EV acquisition --
        if not has_ev and household.is_residential and household.has_driveway:
            prob = _annual_prob(_EV_ACQUIRED_PROB_BY_YEAR, year) * _adopt_mult_ev
            _s = sub["ev_acquired"]
            if _s.random() < prob:
                charger_kw = _s.choice([3.7, 7.0, 7.0, 22.0])  # weighted toward 7kW
                events.append(LifeEvent(
                    customer_id=household.customer_id,
                    event_date=_random_date_in_year(year, _s),
                    event_type="ev_acquired",
                    payload={"ev_charger_kw": charger_kw},
                ))
                has_ev = True

        # -- Heat pump installation (gas-heated resi, physically eligible) --
        if (household.hp_eligible
                and heating in (HeatingSystem.GAS_BOILER_COMBI, HeatingSystem.GAS_BOILER_SYSTEM)):
            prob = _annual_prob(_HEAT_PUMP_INSTALL_PROB_BY_YEAR, year) * _adopt_mult_hp
            _s = sub["heat_pump_installed"]
            if _s.random() < prob:
                events.append(LifeEvent(
                    customer_id=household.customer_id,
                    event_date=_random_date_in_year(year, _s),
                    event_type="heat_pump_installed",
                    payload={"heating_system": HeatingSystem.HEAT_PUMP_AIR.value},
                ))
                heating = HeatingSystem.HEAT_PUMP_AIR
                boiler_age = BoilerAge.NA

        # -- Boiler replacement (gas-heated only, no heat pump installed yet) --
        # `if`, not `elif` (2026-12-08): as an `elif` of the heat-pump branch, a home eligible for a
        # heat pump never replaced its boiler in any year it did not fit one.
        if heating in (HeatingSystem.GAS_BOILER_COMBI, HeatingSystem.GAS_BOILER_SYSTEM):
            prob = {
                BoilerAge.OLD: _BOILER_REPLACE_PROB_OLD,
                BoilerAge.MID: _BOILER_REPLACE_PROB_MID,
                BoilerAge.NEW: _BOILER_REPLACE_PROB_NEW,
                BoilerAge.NA: 0.0,
            }.get(boiler_age, 0.0)
            _s = sub["boiler_replaced"]
            if prob and _s.random() < prob:
                events.append(LifeEvent(
                    customer_id=household.customer_id,
                    event_date=_random_date_in_year(year, _s),
                    event_type="boiler_replaced",
                    payload={"boiler_age": BoilerAge.NEW.value},
                ))
                boiler_age = BoilerAge.NEW

        # -- Insulation upgrade --
        _s = sub["insulation_upgraded"]
        if insulation == InsulationLevel.POOR:
            if _s.random() < _INSULATION_UPGRADE_PROB_POOR:
                events.append(LifeEvent(
                    customer_id=household.customer_id,
                    event_date=_random_date_in_year(year, _s),
                    event_type="insulation_upgraded",
                    payload={"insulation": InsulationLevel.PARTIAL.value},
                ))
                insulation = InsulationLevel.PARTIAL
        elif insulation == InsulationLevel.PARTIAL:
            if _s.random() < _INSULATION_UPGRADE_PROB_PARTIAL:
                events.append(LifeEvent(
                    customer_id=household.customer_id,
                    event_date=_random_date_in_year(year, _s),
                    event_type="insulation_upgraded",
                    payload={"insulation": InsulationLevel.FULL.value},
                ))
                insulation = InsulationLevel.FULL

        # -- Economic / demographic life events (RESIDENTIAL ONLY) --
        # The whole block below emits only _RESIDENTIAL_ONLY_DEMOGRAPHIC_EVENTS
        # and is gated by is_residential: a business account has no new_baby /
        # retirement / divorce (R10 -- W2_6_sme_distress_twin models SME/I&C
        # distress instead).  Each event type draws from its OWN named substream
        # (C-S2): adding or removing any one of them cannot shift the random
        # draws of the others, the structural fix for the 01:09Z shared-econ-RNG
        # incident.  Any NEW demographic event added here must be added to
        # _RESIDENTIAL_ONLY_DEMOGRAPHIC_EVENTS and stay inside this gate -- the
        # business-exclusion control test enforces that.
        if household.is_residential:
            # A spell or a scar carried in from an earlier year ends first, at its own date, and
            # the year's gates are dated after it: they read the state it leaves.
            year_floor = date(year, 1, 1)
            if spell_end is not None and spell_end.year == year:
                events.append(LifeEvent(
                    customer_id=household.customer_id,
                    event_date=spell_end.isoformat(),
                    event_type="reemployed",
                    payload={},
                ))
                income_stress = IncomeStress.MODERATE
                scar_end = spell_end + timedelta(days=round(_INCOME_SCAR_YEARS * 365.25))
                year_floor, spell_end = spell_end + timedelta(days=1), None
            elif scar_end is not None and scar_end.year == year:
                if income_stress == IncomeStress.MODERATE:
                    events.append(LifeEvent(
                        customer_id=household.customer_id,
                        event_date=scar_end.isoformat(),
                        event_type="income_scar_ended",
                        payload={},
                    ))
                    income_stress = IncomeStress.LOW
                year_floor, scar_end = scar_end + timedelta(days=1), None

            first_demographic = len(events)
            spell_days: int | None = None
            strain: tuple[str, int] | None = None
            # Job loss (only when not already in high stress)
            if income_stress != IncomeStress.HIGH:
                _s = sub["job_loss"]
                if _s.random() < job_loss_prob:
                    events.append(LifeEvent(
                        customer_id=household.customer_id,
                        event_date=_random_date_in_year(year, _s),
                        event_type="job_loss",
                        payload={},
                    ))
                    income_stress = IncomeStress.HIGH
                    spell_days = _job_loss_spell_days(sub["reemployed"])
                    scar_end = None

            # Income recovery (only when in high stress that no job-loss spell is timing)
            elif income_stress == IncomeStress.HIGH and spell_end is None:
                _s = sub["income_recovery"]
                if _s.random() < _INCOME_RECOVERY_ANNUAL_PROB:
                    events.append(LifeEvent(
                        customer_id=household.customer_id,
                        event_date=_random_date_in_year(year, _s),
                        event_type="income_recovery",
                        payload={},
                    ))
                    income_stress = IncomeStress.LOW

            # New baby (only when stable income)
            if income_stress == IncomeStress.LOW:
                _s = sub["new_baby"]
                if _s.random() < new_baby_prob:
                    events.append(LifeEvent(
                        customer_id=household.customer_id,
                        event_date=_random_date_in_year(year, _s),
                        event_type="new_baby",
                        payload={},
                    ))
                    income_stress = IncomeStress.MODERATE
                    strain = ("new_baby", _BIRTH_STRAIN_DAYS)

            # Retirement (era-calibrated, only fires once)
            if not is_retired:
                retire_prob = _RETIREMENT_PROB_BY_ERA.get(household.build_era.value, 0.0)
                _s = sub["retirement_starts"]
                if retire_prob > 0 and _s.random() < retire_prob:
                    events.append(LifeEvent(
                        customer_id=household.customer_id,
                        event_date=_random_date_in_year(year, _s),
                        event_type="retirement_starts",
                        payload={},
                    ))
                    # Retirees report LESS financial difficulty than any working-age group (FCA
                    # FLS 2024: 13% low resilience against 24% of adults), so it is not a strain.
                    is_retired = True

            # Illness (serious/long-term; only when not already in high stress --
            # shares job_loss's own HIGH-stress gate and income_recovery's own
            # recovery transition, since income_stress is a single state variable
            # not tracked per-cause)
            if income_stress != IncomeStress.HIGH:
                _s = sub["illness"]
                if _s.random() < _ILLNESS_ANNUAL_PROB:
                    events.append(LifeEvent(
                        customer_id=household.customer_id,
                        event_date=_random_date_in_year(year, _s),
                        event_type="illness",
                        payload={},
                    ))
                    income_stress = IncomeStress.HIGH
                    scar_end = None
                    strain = None

            # Divorce (only when stable income, same gate as new_baby/retirement)
            if income_stress == IncomeStress.LOW:
                _s = sub["divorce"]
                if _s.random() < _DIVORCE_ANNUAL_PROB:
                    events.append(LifeEvent(
                        customer_id=household.customer_id,
                        event_date=_random_date_in_year(year, _s),
                        event_type="divorce",
                        payload={},
                    ))
                    income_stress = IncomeStress.MODERATE
                    strain = ("divorce", round(_SEPARATION_SCAR_YEARS * 365.25))

            events[first_demographic:] = _dated_in_gate_order(
                events[first_demographic:], year, year_floor,
            )
            if strain is not None:
                # Dated from the event's re-dated day; never inside its own year, whose gates
                # have already read the state.
                began = next(
                    date.fromisoformat(e.event_date) for e in events[first_demographic:]
                    if e.event_type == strain[0]
                )
                scar_end = max(began + timedelta(days=strain[1]), date(year + 1, 1, 1))
            if spell_days is not None:
                job_loss_on = next(
                    date.fromisoformat(e.event_date) for e in events[first_demographic:]
                    if e.event_type == "job_loss"
                )
                spell_end = job_loss_on + timedelta(days=spell_days)
                # A spell that ends inside its own year ends after every gate this year has read;
                # only retirement can follow a job loss in-year, and it does not read the state.
                if spell_end.year == year:
                    events.append(LifeEvent(
                        customer_id=household.customer_id,
                        event_date=spell_end.isoformat(),
                        event_type="reemployed",
                        payload={},
                    ))
                    income_stress = IncomeStress.MODERATE
                    scar_end = spell_end + timedelta(days=round(_INCOME_SCAR_YEARS * 365.25))
                    spell_end = None

    events.sort(key=lambda e: e.event_date)
    return events


SMART_METER_EXCHANGE_STREAM = "smart_meter_exchange"


def smart_meter_exchange_hazard(year: int) -> float:
    """Chance a meter still traditional at the start of `year` is exchanged for a smart one in it.

    The conditional hazard (p(y) - p(y-1)) / (1 - p(y-1)) on the DESNZ installed stock
    (`premise_population.smart_meter_penetration`). A cohort drawn smart at p(A) on acquisition and
    exchanged at this hazard after it is smart at p(Y) at the end of every later year Y: the
    product telescopes. Knowledge: unbilled_energy_and_revenue_assurance.md s.4e, with the GAP
    that no published series separates in-book installs from the national stock.
    """
    from simulation.premise_population import smart_meter_penetration

    before = smart_meter_penetration(year - 1)
    if before >= 1.0:
        return 0.0
    return max(0.0, smart_meter_penetration(year) - before) / (1.0 - before)


def smart_meter_installed_event(
    premise_id: str, base_seed: int, acquired: date, smart_at_acquisition: bool,
    last_year: int = 2025,
) -> LifeEvent | None:
    """The `smart_meter_installed` event for a supply point already on supply, or None.

    Keyed on the PREMISE, so the two legs of a dual-fuel home are exchanged in one visit. Its own
    `rng_substream` stream, keyed per premise, so it moves no other draw and is independent of the
    order premises are asked in. A meter smart at acquisition is never exchanged; the first exchange
    can fall in the year after acquisition, because the acquisition draw already stood at p(A).
    """
    if smart_at_acquisition:
        return None
    from simulation.rng_substream import substream

    rng = substream(SMART_METER_EXCHANGE_STREAM, premise_id, base_seed)
    for year in range(acquired.year + 1, last_year + 1):
        if rng.random() < smart_meter_exchange_hazard(year):
            return LifeEvent(premise_id, _random_date_in_year(year, rng), "smart_meter_installed",
                             {"reason": "exchange"})
    return None


def _dated_in_gate_order(
    year_events: list[LifeEvent], year: int, floor: date | None = None,
) -> list[LifeEvent]:
    """Give one year's demographic events their dates in the order their gates were evaluated.

    Each gate above reads `income_stress` as the events BEFORE it in processing order left it, but
    every consumer replays `apply_events` in DATE order. Each event's date is an independent
    substream draw, so a same-year `income_recovery` could be dated after the `new_baby` it
    enabled. The birth then landed while the replayed household was still HIGH-stress: a gate
    held in the generator and broken in the timeline anyone reads (the W2_5 queued defect in
    `tests/simulation/test_phase_b_life_events.py`). It went live on the book on 2026-10-03,
    once births were drawn per person and became twice as common.

    The fix keeps every substream's draws, so C-S2 still holds. The year's dates are sorted and
    handed out in emission order, made strictly increasing so no two events share a day. A shared
    day would leave the order to a sort's tie-break.

    ``floor`` is the first day the gates may use: the day after a spell or scar carried in from an
    earlier year ended, because the gates read the state that ending left. A date before it is
    lifted to it. A crowded late floor can still be pushed back below it by the year-end ceiling.
    """
    if floor is not None and floor > date(year, 1, 1):
        year_events = [
            replace(e, event_date=max(date.fromisoformat(e.event_date), floor).isoformat())
            for e in year_events
        ]
    if len(year_events) < 2:
        return year_events
    dates = sorted(date.fromisoformat(e.event_date) for e in year_events)
    for i in range(1, len(dates)):
        if dates[i] <= dates[i - 1]:
            dates[i] = dates[i - 1] + timedelta(days=1)
    ceiling = date(year, 12, 31)
    for i in range(len(dates) - 1, -1, -1):
        if dates[i] > ceiling:
            dates[i] = ceiling
        ceiling = dates[i] - timedelta(days=1)
    return [replace(e, event_date=d.isoformat()) for e, d in zip(year_events, dates)]


def apply_events(household: Household, events: list[LifeEvent]) -> Household:
    """Reconstruct household state at a point in time by replaying events.

    Returns a new Household with all events applied (up to and including
    the last event in the list). Events should be filtered to the desired
    date range before calling this function.

    ORDER-TOLERANCE (C-S1, event-arrival-tolerance): the canonical point-in-time
    state is DATE-ordered by definition, so replay must be date-ordered
    regardless of the caller's list order.  The income_stress state machine is
    order-sensitive (the conditional LOW->MODERATE bumps for new_baby / divorce /
    retirement, and the last-write-wins physical-adoption fields), so replaying a
    caller's list in raw list order silently corrupts the reconstruction the
    moment events arrive singly / late / out of order (C-S1 forbids assuming
    batch completeness).  generate_life_events() already returns a date-sorted
    list, so this stable sort is a no-op for the production path (household_demand
    -> household_at_date) but makes the primitive self-defensive for any future
    accumulating consumer.  Stable sort keeps generation order for same-date ties.
    """
    events = sorted(events, key=lambda e: e.event_date)
    # Every field, read from the dataclass: a hand-written list here stopped at `income_stress` and
    # silently reset every field added after it -- the NEED fabric and gas-supply fields and, until
    # W2_19, the output area -- to its default at the first event, a job loss included.
    state = {f.name: getattr(household, f.name) for f in fields(Household)}

    for event in events:
        if event.event_type == "solar_install":
            state["has_solar"] = True
            state["solar_kwp"] = event.payload["solar_kwp"]
            state["solar_install_year"] = int(event.event_date[:4])

        elif event.event_type == "battery_installed":
            state["has_battery"] = True
            state["battery_kwh"] = event.payload["battery_kwh"]

        elif event.event_type == "ev_acquired":
            state["has_ev"] = True
            state["ev_charger_kw"] = event.payload["ev_charger_kw"]

        elif event.event_type == "heat_pump_installed":
            state["heating_system"] = HeatingSystem(event.payload["heating_system"])
            state["boiler_age"] = BoilerAge.NA

        elif event.event_type == "boiler_replaced":
            state["boiler_age"] = BoilerAge(event.payload["boiler_age"])

        elif event.event_type == "insulation_upgraded":
            state["insulation"] = InsulationLevel(event.payload["insulation"])

        elif event.event_type == "smart_meter_installed":
            state["has_smart_meter"] = True
            state["smart_meter_install_year"] = int(event.event_date[:4])

        elif event.event_type == "job_loss":
            state["income_stress"] = IncomeStress.HIGH

        elif event.event_type == "income_recovery":
            state["income_stress"] = IncomeStress.LOW

        elif event.event_type == "reemployed":
            state["income_stress"] = IncomeStress.MODERATE

        elif event.event_type == "income_scar_ended":
            if state["income_stress"] == IncomeStress.MODERATE:
                state["income_stress"] = IncomeStress.LOW

        elif event.event_type == "new_baby":
            if state["income_stress"] == IncomeStress.LOW:
                state["income_stress"] = IncomeStress.MODERATE

        elif event.event_type == "retirement_starts":
            pass

        elif event.event_type == "illness":
            state["income_stress"] = IncomeStress.HIGH

        elif event.event_type == "divorce":
            if state["income_stress"] == IncomeStress.LOW:
                state["income_stress"] = IncomeStress.MODERATE

    return Household(**state)


def household_at_date(
    household: Household,
    events: list[LifeEvent],
    as_of_date: str,
) -> Household:
    """Return the household state as of a specific date (YYYY-MM-DD).

    Filters events to those on or before as_of_date, then applies them.
    This is the canonical way to get a point-in-time household state.
    """
    applicable = [e for e in events if e.event_date <= as_of_date]
    return apply_events(household, applicable)

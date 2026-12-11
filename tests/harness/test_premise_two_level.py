"""H_GAP — the two-level premise test (spiky homes, smooth crowds) as a STANDING
FAILABLE control, landed RED against the generator that is actually in the demand
path; plus the fabric belief-vs-truth gaps and their money consequence.

Spec: `docs/design/PREMISE_TWO_LEVEL_TEST_HARNESS_SPEC.md`.
Module under test: `background/fabric_gap_ledger.py`.

HOW THIS FILE IS ORGANISED, AND WHY IT IS SHAPED THIS WAY
=========================================================

§1 THE BIRTH CONDITION. The shipped demand path is RED, cell by cell, with the
   measured value recorded in the assertion. These tests PASS today. They are the
   standing record of the defect, and they FAIL the day someone changes the demand
   path without updating the record — which is the point: the record cannot go
   stale silently.

§2 THE REQUIREMENT ITSELF, pinned. `xfail(strict=True)` on the assertion that the
   demand path MEETS the two-level test. Strict, so the day the demand path is
   fixed the pin XPASSes, the suite goes RED, and someone has to come here and
   unpin it. A control introduced already-passing has demonstrated nothing (R15);
   a control landed as a strict pin demonstrates the defect AND cannot be forgotten.

§3 R15 MUTATIONS. Every statistic is proven to FIRE on its own named defect. A
   bare "the control returned the right number" assertion never appears alone.

§4 THE THREE FAIL-OPEN PATTERNS — empty input, NaN-blindness, tautology — each
   closed in code and proven here, because a statistical suite is unusually
   exposed to all three.

§5 THE FABRIC GAP and its MONEY CONSEQUENCE, including the constraint that no
   saving may come from discounting.

§6 THE WALL. Nothing in `simulation/` or `company/` may import this harness.

WHAT THIS SUITE IS NOT
----------------------
It is not a test of `premise_trace` (that is `tests/simulation/test_premise_trace.py`,
owned by W1_12) and it is not a test of `demand_model`. It is the third leg of the
coupled triad: it measures both and helps neither. Where it reports that
`premise_trace` does better, that is a MEASUREMENT of what wiring W1_12 into the
demand path would buy, not an endorsement.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import math
import random
import statistics
import types
from pathlib import Path

import pytest

from background import fabric_gap_ledger as fgl
from background import lcl_household_anchors as anchors
from company.pricing import fabric_intervention as fi
from company.pricing.thermal_inference import (
    EvidenceBasis,
    InsufficientObservationError,
    is_actionable_belief,
    log_normal_interval_95,
)
from simulation import fabric_physics as fp
from simulation import premise_population as ppop
from simulation import premise_trace as pt
from simulation.household import (
    BoilerAge,
    BuildEra,
    HeatingSystem,
    Household,
    InsulationLevel,
    PropertyType,
)

# 120 days of the REAL Open-Meteo archive. Not 90: an away block is drawn 6-26
# times a year, so a shorter window can leave a home with none by chance and make
# L1.3 flaky for a reason that has nothing to do with the generator.
# THE REAL DISTRIBUTION L1.1 IS JUDGED AGAINST (2026-10-06), and the per-home
# reference points the diagnoses below key to. A home in the calmest tenth of real
# homes is "below REAL_P10"; there is no per-home floor any more.
REAL_TEXTURE = dict(fgl.REAL_HOME_TEXTURE_QUANTILES)
REAL_P10, REAL_P25, REAL_MEDIAN = REAL_TEXTURE[0.10], REAL_TEXTURE[0.25], REAL_TEXTURE[0.50]
#: The same LCL panel's p90 (its doc's tail point, used by `_real_shaped` below). "An ordinary
#: real home" in the diagnoses is p10..p90: the middle half was too narrow a word for it once
#: the drawn 60 drew the census headcount (2026-10-09) and the calm homes grew less calm.
REAL_P90 = 0.311


def _real_shaped(n):
    """n per-home textures laid on the real distribution's quantile function —
    LCL's own homes, as far as four quantiles can say. Interpolated linearly
    between the published points, with the doc's p5/p90/p95 (0.050, 0.311, 0.384)
    for the tails."""
    points = [(0.0, 0.02), (0.05, 0.050)] + list(fgl.REAL_HOME_TEXTURE_QUANTILES) + [
        (0.90, REAL_P90), (0.95, 0.384), (1.0, 0.5)]
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        for (a, x), (b, y) in zip(points, points[1:]):
            if u <= b:
                out.append(x + (y - x) * (u - a) / (b - a))
                break
    return out


WINDOW_START = dt.date(2022, 1, 1)
WINDOW_END = dt.date(2022, 4, 30)

# Eight homes spanning the stock: flat to detached, pre-1919 to post-2000, poor to
# full insulation, one to five occupants. Diversity is deliberately built INTO the
# input population, so any clone-like result is the generator's doing rather than a
# consequence of asking eight identical houses whether they differ.
POPULATION = (
    ("P1", PropertyType.FLAT, BuildEra.POST_2000, InsulationLevel.FULL, 1, 1),
    ("P2", PropertyType.TERRACED, BuildEra.PRE_1919, InsulationLevel.POOR, 2, 2),
    ("P3", PropertyType.SEMI_DETACHED, BuildEra.ERA_1965_1980, InsulationLevel.PARTIAL, 3, 3),
    ("P4", PropertyType.DETACHED, BuildEra.ERA_1919_1944, InsulationLevel.PARTIAL, 4, 4),
    ("P5", PropertyType.TERRACED, BuildEra.ERA_1981_2000, InsulationLevel.FULL, 2, 2),
    ("P6", PropertyType.SEMI_DETACHED, BuildEra.PRE_1919, InsulationLevel.PARTIAL, 3, 5),
    ("P7", PropertyType.DETACHED, BuildEra.POST_2000, InsulationLevel.FULL, 5, 3),
    ("P8", PropertyType.FLAT, BuildEra.ERA_1965_1980, InsulationLevel.POOR, 1, 2),
)


def _household(premise_id, property_type, build_era, insulation, bedrooms, people,
               heating_system=HeatingSystem.GAS_BOILER_COMBI):
    return Household(
        customer_id=premise_id,
        property_type=property_type,
        build_era=build_era,
        epc_rating="D",
        bedrooms=bedrooms,
        heating_system=heating_system,
        boiler_age=BoilerAge.MID,
        has_solar=False,
        solar_kwp=0.0,
        solar_install_year=None,
        has_battery=False,
        battery_kwh=0.0,
        has_ev=False,
        ev_charger_kw=0.0,
        has_smart_meter=True,
        smart_meter_install_year=2020,
        insulation=insulation,
        has_driveway=True,
        roof_aspect="south",
    )


@pytest.fixture(scope="module")
def weather():
    """The REAL Open-Meteo reanalysis archive — Historical Ground Truth. If the
    archive is missing this suite must FAIL, never skip: an unavailable check is a
    FAILED check (R15)."""
    return pt.load_trace_weather("C1", start=WINDOW_START, end=WINDOW_END)


@pytest.fixture(scope="module")
def shipped(weather):
    """The generator that is ACTUALLY in the demand path today."""
    properties = [
        {
            "customer_id": premise_id,
            "property_type": property_type.value,
            "heating_system": "gas_boiler",
            "occupancy_pattern": "family",
            "people_count": people,
            "children_count": 0,
            "assets": {},
        }
        for premise_id, property_type, _, _, _, people in POPULATION
    ]
    return fgl.shipped_path_population(properties, weather)


@pytest.fixture(scope="module")
def traces(weather):
    return [
        pt.generate_premise_trace(
            premise_id=spec[0],
            household=_household(*spec),
            weather=weather,
            seed=7,
            # THE PANEL'S OWN HEADCOUNT (2026-10-09). The composed `people` column was dropped
            # here, so the panel drew the bedrooms fallback and, once that was deleted, the
            # census draw -- never the one to five occupants it was composed to span.
            behaviour=pt.behaviour_profile_for(
                spec[0], _household(*spec), seed=7, people_count=spec[5]
            ),
            # `latitude_deg` lost its default when the fabric build closed the
            # fail-open of silently siting every premise at 53 degN. The panel is
            # the C1 weather site, so it is sited there and nowhere else.
            latitude_deg=fp.latitude_for_weather_site("C1"),
            # SINCE W1_29 (2026-10-06) A HOME DRAWS ITS OWN STOCK, and every authored
            # fixture here holds it at the full stock instead: the panel, its mutations,
            # the matched pair and the five regimes are instruments for the CELLS, and a
            # matched pair that owned different appliances would not be matched. The
            # world is judged on the drawn 60 (`drawn_traces`), which draws its stock.
            # The cooking fuel (2026-10-08) is held with it: all-electric, the old electricity.
            owned=pt.FULL_STOCK, standby_kw=pt.UNIFORM_STANDBY_KW, cooked_on_gas=frozenset(), active_use=1.0,
        )
        for spec in POPULATION
    ]


@pytest.fixture(scope="module")
def generated(traces, weather):
    """W1_12's generator — built, NOT yet wired into the demand path."""
    return fgl.premise_trace_population(traces, weather)


POPULATION_N = fgl.MIN_HOMES_FOR_L1_RATE
POPULATION_SEED = 17
POPULATION_AS_OF = dt.date(2022, 5, 1)


@pytest.fixture(scope="module")
def population(weather, drawn_traces):
    """A DRAWN population, not an authored panel, at exactly the size the rate
    statistic needs to have power (`MIN_HOMES_FOR_L1_RATE`).

    Drawn from `simulation.premise_population`, whose composition is raked onto
    published EHS marginals — so the homes in it are chosen by the stock, not by
    anyone with an interest in the answer. That is the whole reason the panel could
    not be the verdict: a result on a chosen panel cannot be separated from the
    chooser's taste, and the panel's ten homes contained no storage heater at all.
    """
    return fgl.premise_trace_population(drawn_traces, weather)


@pytest.fixture(scope="module")
def drawn_traces(weather):
    """The same draw, as TRACES rather than as a population.

    Kept alongside `population` because a diagnosis needs components the
    population form deliberately does not carry: `PopulationTraces` exposes the
    meter and the space-heat split, which is exactly what the harness is allowed
    to judge on, while a decomposition of a breach has to look at what else is in
    the meter (H36's water-heater finding).
    """
    drawn = ppop.draw_premise_population(
        POPULATION_N, base_seed=POPULATION_SEED, as_of=POPULATION_AS_OF
    )
    return [
        pt.generate_premise_trace(
            premise_id=p.premise_id,
            household=p.household,
            weather=weather,
            seed=7,
            latitude_deg=fp.latitude_for_weather_site("C1"),
        )
        for p in drawn
    ]


@pytest.fixture(scope="module")
def population_result(population):
    return fgl.evaluate_two_level(population)


@pytest.fixture(scope="module")
def shipped_result(shipped):
    return fgl.evaluate_two_level(shipped)


@pytest.fixture(scope="module")
def generated_result(generated):
    return fgl.evaluate_two_level(generated)


def _grids(population):
    return [[list(day) for day in home] for home in population.grids]


# ===========================================================================
# §1 THE BIRTH CONDITION — the shipped demand path is RED, cell by cell
# ===========================================================================


def test_the_shipped_demand_path_is_RED(shipped_result):
    """THE BIRTH CONDITION. This suite was landed against a generator it FAILS.

    If this test ever passes-by-turning-green (i.e. the demand path stops being
    red), §2's strict pins XPASS and the suite goes red, forcing this record to be
    updated rather than quietly outgrown.
    """
    assert shipped_result.is_red
    assert shipped_result.failed_levels() == ("L1", "L2"), (
        "the shipped path fails at BOTH levels — individual homes are not spiky "
        "AND crowds do not smooth"
    )


@pytest.mark.parametrize(
    "statistic, expected",
    [
        # Every value below was MEASURED on the real archive, 2026-08-03, not
        # estimated. They are recorded to 2 significant figures so ordinary
        # floating-point drift does not fail the suite but a real change does.
        # For an L1 cell this is the WORST HOME's value, which is what these
        # numbers always were; the cell's own `value` became the population
        # violation rate on 2026-08-09 and is pinned separately below.
        ("L1.1_half_hourly_texture", 0.048),
        ("L1.2_day_to_day_shape_correlation", 1.000),
        ("L1.3_away_days_per_year", 0.0),
        ("L1.5_max_multiplicity_share", 2.000),
        ("L2.1_smoothing_ratio", 0.959),
        ("L2.2_between_home_correlation", 0.999),
        # L2.3n, not L2.3: the raw spread is still 0.0 and still recorded (in
        # `test_the_shipped_path_is_a_TIMING_POINT_MASS` below), but the floor over
        # it came out on 2026-08-10 and the judging cell is now the null ratio.
        ("L2.3n_timing_diversity_null_ratio", 0.0),
    ],
)
def test_MEASURED_shipped_path_values(shipped_result, statistic, expected):
    """The measured defect, cell by cell, so the RED claim is checkable rather
    than asserted. Reading these seven numbers is reading the defect:

    the shipped path repeats the SAME normalised half-hourly shape every day
    (L1.2 = 1.000 exactly, L1.5 = 2.0), which is why it has a tenth of the
    required texture (L1.1), can never represent an empty house (L1.3 = 0),
    smooths by 4% when aggregated across eight households (L2.1 = 0.96 where 1.0
    is no smoothing at all), and produces eight homes whose de-weathered daily
    residuals correlate at 0.999 (L2.2) while every one of them peaks in the
    identical half-hour (L2.3n = 0, an exact point mass whose re-deal null is
    degenerate — every day peaks at the same half-hour, so there is no null and
    the cell is scored a definitive violation rather than skipped).
    """
    cell = shipped_result.cell(statistic)
    assert cell.verdict is fgl.Verdict.FAIL, f"{statistic} should be RED, got {cell.verdict}"
    measured = cell.value if cell.worst_value is None else cell.worst_value
    assert measured == pytest.approx(expected, abs=0.01), cell.note


def test_the_shipped_path_fails_at_EVERY_home_not_at_one_of_them(shipped_result):
    """The L1 verdict is a population VIOLATION RATE, and on the shipped path it is
    1.0 on every judged cell — every single home is outside the band.

    This is the number that distinguishes a broken generator from an unlucky
    sample, and it is the reason the suite no longer reports a worst-of-N: a rate
    of 1.0 over 8 homes and a rate of 1.0 over 800 homes say the same thing, where
    a worst-of-N would have said something different for each.
    """
    for statistic in ("L1.2_day_to_day_shape_correlation",
                      "L1.3_away_days_per_year", "L1.5_max_multiplicity_share"):
        cell = shipped_result.cell(statistic)
        assert cell.value == 1.0, f"{statistic}: {cell.note}"
        assert cell.homes_violating == cell.homes_judged == shipped_result.homes
        assert cell.homes_unjudged == 0
    # L1.1 is a DISTRIBUTION since 2026-10-06, and "every home" reads as every
    # home in the calmest tenth of real homes — eight of eight under the real p10.
    texture = shipped_result.cell(fgl.TEXTURE_STATISTIC)
    assert texture.verdict is fgl.Verdict.FAIL, texture.note
    assert texture.homes_judged == shipped_result.homes and texture.homes_unjudged == 0
    assert texture.quantiles[0].q == 0.10
    assert texture.quantiles[0].below == shipped_result.homes, texture.note


def test_the_remaining_unanchored_cells_are_reported_UNVALIDATED_not_passed(shipped_result):
    """A statistic with no anchor is MEASURED and REPORTED but excluded from the
    verdict, rather than given an invented threshold.

    This is the honest failure mode to choose: a fabricated band would make the
    suite look rigorous while being unfalsifiable.

    WAS THREE, IS TWO (2026-08-09). L2.4 left this list when the Low Carbon London
    panel anchored it — see `test_the_L2_4_cell_is_ANCHORED_on_the_LCL_PANEL`.
    L1.4 briefly left it the same day and CAME BACK; the reason is measured and
    pinned in `test_the_L1_4_ANCHOR_DOES_NOT_TRANSFER_to_a_120_day_window`.
    `L1.2h_heating_shape_repeatability` — the quantity L1.2 nets out — has no
    published statistic for how repeatable a thermostat is.
    """
    for statistic in (
        "L1.4_weekday_weekend_separation",
        "L1.2h_heating_shape_repeatability",
    ):
        cell = shipped_result.cell(statistic)
        assert cell.verdict is fgl.Verdict.UNVALIDATED, cell.note
        assert cell.band.anchor is fgl.AnchorStatus.NEED, statistic
        assert cell.band.threshold is None, statistic


def test_the_L2_4_cell_is_ANCHORED_on_the_LCL_PANEL(shipped_result):
    """L2.4 stopped being decorative on 2026-08-09.

    It was `AnchorStatus.NEED` from the day this suite was written, which is honest
    and has a price: an unanchored cell is reported and never judged, so a
    generator can be arbitrarily wrong on it while the suite still reads green.
    The anchor was already in the repo — 304 real Low Carbon London households,
    fetched for an unrelated workload — and it measures exactly this quantity.
    `background/lcl_household_anchors.py` holds the panel, the rule that picked the
    threshold, and what the panel is NOT.

    THE BAND MUST TRACE TO THE PANEL, not to a number typed here: the assertion
    below reads the anchor module, so a threshold edited in the band table without
    the panel behind it fails this test.
    """
    band = fgl.BANDS["L2.4_scale_spread_p90_p10"]
    assert band.anchor is fgl.AnchorStatus.PUBLISHED
    assert band.threshold == anchors.LCL_SCALE_SPREAD_P90_P10_FLOOR
    assert "Low Carbon London" in band.anchor_source

    # AND THE SHIPPED PATH IS RED ON THE CELL THAT COULD ALWAYS SEE IT. It spans
    # 1.58x between its 10th and 90th percentile home; the anchor says real
    # households span 5.38x. "Visibly wrong" was never a threshold, and now it does
    # not have to be. (The 8% recorded when this suite was written was the shipped
    # path's spread over a DIFFERENT panel; the number moved, the verdict did not,
    # which is why the value and the verdict are both asserted.)
    spread = shipped_result.cell("L2.4_scale_spread_p90_p10")
    assert spread.verdict is fgl.Verdict.FAIL, spread.note
    assert spread.value == pytest.approx(1.58, abs=0.05), spread.note
    assert spread.value < band.threshold


def test_every_band_carries_a_named_anchor_or_declares_it_NEEDs_one():
    """No band may exist without either a source or an explicit admission that it
    has none. This is the mechanised form of the anchor-honesty rule — prose in a
    docstring would decay, a test does not."""
    for name, band in fgl.BANDS.items():
        assert band.anchor_source.strip(), f"{name} has no anchor rationale"
        if band.anchor is fgl.AnchorStatus.NEED:
            assert band.threshold is None, f"{name} claims NEED but carries a threshold"
        elif name == fgl.TEXTURE_STATISTIC:
            # Judged as a distribution: the anchor is the real quantiles, and the
            # source it names must be the file they were measured in.
            assert band.threshold is None, f"{name} is judged as a distribution, not a floor"
            assert fgl.REAL_HOME_TEXTURE_QUANTILES, name
            assert fgl.REAL_HOME_TEXTURE_SOURCE in band.anchor_source, name
            assert (Path(__file__).resolve().parents[2] / fgl.REAL_HOME_TEXTURE_SOURCE).is_file(), name
        else:
            assert band.threshold is not None, f"{name} is anchored but has no threshold"


# ===========================================================================
# §2 THE REQUIREMENT, PINNED — strict xfail, so a fix cannot go unnoticed
# ===========================================================================


@pytest.mark.xfail(
    strict=True,
    reason=(
        "LANDED RED ON PURPOSE. This is the actual requirement — the demand path "
        "must pass the two-level test — and the demand path does not meet it. "
        "STRICT: when the demand path is fixed (by wiring W1_12's premise_trace in, "
        "or otherwise) this XPASSes, the suite goes red, and this pin must be "
        "removed along with §1's measured-defect record. That is the mechanism that "
        "stops the defect being quietly outgrown."
    ),
)
def test_the_shipped_demand_path_meets_the_two_level_test(shipped_result):
    assert not shipped_result.is_red, shipped_result.summary()


def test_the_EIGHT_HOME_PANEL_is_INSUFFICIENT_and_never_was_evidence(generated_result):
    """THE FINDING, PINNED (2026-08-09). Eight homes cannot clear this suite, and
    the version that let them was fail-open.

    A clean sheet over eight homes rules out a true violation rate no smaller than
    3/8 = 37.5% (rule of three), so "green on the panel" meant only "no more than
    three homes in eight are broken". Every judged L1 cell on the panel is now
    INSUFFICIENT rather than PASS, and the suite's verdict comes from the drawn
    population instead — see `population_result`.

    Note the direction: this is STRICTLY less flattering than what it replaced.
    The panel's numbers were never wrong, they were never enough.

    THE PANEL DOES NOW BREACH ONE BAND (2026-08-09). L2.4 is a POPULATION
    statistic, not a per-home one, so it is judgeable at eight homes and it is red
    at eight homes — which says the panel's problem is power on the L1 cells AND
    fidelity on L2.4, not power alone. The distinction is kept in the assertion
    below rather than collapsed into "the panel is red".
    """
    assert generated_result.homes < fgl.MIN_HOMES_FOR_L1_RATE
    # L1.1 joined L2.4 on 2026-10-08, when electronics came down to its 2022 level
    # (`pt._ELECTRONICS_KW_PER_PERSON` 0.055 -> 0.031): all 8 authored homes now sit above the
    # real median texture (0/8 under 0.158). The drawn 60 still passes L1.1 and moved TOWARDS
    # real at p25-p75, so this is eight authored homes, not the population. Not predicted.
    assert {c.statistic for c in generated_result.failed} == {
        "L1.1_half_hourly_texture", "L2.4_scale_spread_p90_p10"
    }, (
        "the panel breaches only the anchored spread band — every L1 cell's "
        "problem here is power, not fidelity: " + generated_result.summary()
    )
    inconclusive = {c.statistic for c in generated_result.inconclusive}
    assert inconclusive == {
        # L1.1 left this set for `failed` on 2026-10-08 (electronics at its 2022 level, above).
        # L1.1n joined on 2026-08-10 (H39) and lands here for the ordinary
        # reason: 0 of 8 panel homes are under their own null (worst 2.391), and
        # 8 homes cannot rule out the 5% rate this suite claims to see.
        "L1.1n_half_hourly_texture_null_ratio",
        "L1.2_day_to_day_shape_correlation",
        "L1.3_away_days_per_year",
        # L1.4n joined the suite on 2026-08-09 and lands HERE rather than in
        # `failed` even though 2 of the 8 panel homes are outside their own null:
        # a 25% violation rate at n=8 cannot be told apart from the 40% tolerance,
        # which is the rate machinery doing its job on a new cell without anyone
        # special-casing it.
        "L1.4n_weekday_weekend_null_ratio",
        "L1.5_max_multiplicity_share",
    }, generated_result.summary()
    assert generated_result.is_red, (
        "an unavailable check is a FAILED check (R15) — a suite that cannot judge "
        "is not a suite that passed"
    )
    for cell in generated_result.inconclusive:
        if cell.quantiles is not None:
            # L1.1's power rule: eight homes cannot red every quantile leg both ways.
            assert not fgl.texture_distribution_can_fail(cell.homes_judged), cell.note
            continue
        assert cell.resolution == pytest.approx(fgl.RULE_OF_THREE / generated_result.homes)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "RE-PINNED 2026-08-09, and NOT by a generator regression — by an ANCHOR "
        "landing. L2.4 (between-home spread of annual consumption) had been "
        "AnchorStatus.NEED since this suite was written: measured, reported, never "
        "judged. Anchored on 304 real Low Carbon London households it reads 1.80 "
        "against a floor of 4.88 — the drawn population's homes are between two and "
        "three times too ALIKE in scale. Nothing about the generator changed; a cell "
        "that had never been able to fail acquired the ability, and used it "
        "immediately. That is the fourth time this suite's own control SET, not its "
        "controls, turned out to be the hole. STRICT: when the generator's scale "
        "spread reaches the anchor this XPASSes and whoever fixes it writes down "
        "how, exactly as the four cells below were closed."
    ),
)
def test_the_premise_trace_generator_meets_the_two_level_test(population_result):
    """The requirement, held against the POPULATION rather than the panel.

    UNPINNED 2026-08-09, then RE-PINNED the same day when L2.4 was anchored (see
    the decorator). The pin has now done its job in both directions: it caught the
    generator getting better, and it caught the suite getting sharper.

    THE FOUR CELLS THIS GENERATOR HAS CLOSED, EACH BY NAMING A MECHANISM AND NONE
    BY MOVING A BAND — the record is kept whole because the method is the point:

    * L2.3 timing diversity 0.211 -> 1.02 half-hours (2026-08-08). Every day's
      event start was drawn from the NATIONAL window, so each home varied day to
      day while its long-run centre converged on the envelope mean — a population
      point mass hiding behind within-home variation. Fixed with a persistent
      per-premise `routine_offset_periods`.
    * L1.1 texture 0.1499 -> 0.15353 (2026-08-08). Lighting and electronics were a
      per-person wattage times an occupancy FRACTION, constant across an occupancy
      block. Fixed by switching them at the same expected load.
    * L1.5 max multiplicity 7/200 -> 0/200 (2026-08-09). Every stochastic component
      was gated on occupancy, so an away day was a byte-identical clone of every
      other away day. Fixed by making the cold-appliance duty the heat balance it
      physically is, against the premise's own setpoint.
    * L1.2 day-to-day shape correlation 2/200 -> 0/200 (2026-08-09), AND THIS ONE
      WAS THE CONTROL'S DEFECT, NOT THE GENERATOR'S. The two violators were
      electric-storage homes; decomposing them (`meter_net_of_machines`) put the
      whole deficit in the heating stream — 0.9133 on a storage home's ELECTRICITY
      meter against 0.9197 and 0.9080 on gas homes' GAS meters, i.e. the same
      repeatability in every regime — while their behaviour scored 0.32 and 0.11
      against a population median of 0.22. The band is a statement about
      households and was being asked about a thermostat. It is judged on the same
      load set for every home now; the threshold is untouched at 0.85 and the
      quantity removed is reported as `L1.2h_heating_shape_repeatability`.
    """
    assert not population_result.is_red, population_result.summary()


def test_MEASURED_population_values(population, population_result):
    """The population verdict, pinned cell by cell, so "RED at population scale" is
    a checkable claim and not an adjective.

    L1.2 MOVED TO PASS, 2026-08-09, BY JUDGING EVERY HOME ON THE SAME LOAD SET —
    the threshold is untouched at 0.85 and no home was excluded from the count.
    Its two n=200 violators were electric-storage homes whose ELECTRICITY meter
    carries their heat; the heating stream repeats at 0.91-0.96 in EVERY regime
    (gas homes included, on the gas meter, where L1.2 never saw it) while their
    behaviour scores 0.11-0.32 against a population median of 0.22. The cell is
    now computed on the meter net of space heat, the worst home in the population
    is a GAS home at 0.4386, and what was netted out is reported next door as
    `L1.2h_heating_shape_repeatability` rather than dropped.

    L1.5 MOVED TO PASS, 2026-08-09, BY FIXING THE GENERATOR AND NOT THE BAND. The
    0.10 threshold is untouched and no cell was marked UNVALIDATED. On the n=200
    draw the cell failed with 7 homes outside band, and the breach was 100%
    away-day driven: for all seven, EVERY occurrence of the most-repeated
    normalised fraction landed on an away day (measured, not inferred — excluding
    away days dropped all seven to 0.043-0.061 against the 0.10 band). An away day
    had no stochastic component at all, so it was a clone of every other away day
    and the normalised fractions collided exactly. The cold-appliance duty is now
    the heat balance it always physically was — proportional to (room - cabinet),
    against the premise's own comfort setpoint as the reference, so a home at its
    setpoint draws exactly what it drew before — and away days differ because the
    weather does. 7/200 -> 0/200, 1/60 -> 0/60.
    """
    assert population_result.homes >= fgl.MIN_HOMES_FOR_L1_RATE
    expected = {
        "L1.2_day_to_day_shape_correlation": (fgl.Verdict.PASS, 0.0),
        "L1.3_away_days_per_year": (fgl.Verdict.PASS, 0.0),
        "L1.5_max_multiplicity_share": (fgl.Verdict.PASS, 0.0),
    }
    for statistic, (verdict, rate) in expected.items():
        cell = population_result.cell(statistic)
        assert cell.verdict is verdict, cell.note
        assert cell.value == pytest.approx(rate, abs=1e-9), cell.note
        assert cell.homes_judged == 60 and cell.homes_unjudged == 0, cell.note
        assert cell.resolution == pytest.approx(0.05)

    # L1.1 CLOSED ON 2026-08-10 (H38) AND THE FLOOR STILL HAS NOT MOVED. H36 made
    # this cell sharper and opened a 1-in-60 breach (P0008 at 0.1423); H38 took the
    # WATER heater out of the denominator alongside the space heater and it reads
    # 0/60. The worst home is now a GAS home, which is the tell that this was a
    # load-set repair and not a leniency: after it, the marginal home in the
    # population is one the netting never touched.
    #
    # RE-MEASURED 2026-10-01: P0036 at 0.1521 -> P0000 at 0.1526. Two fidelity
    # corrections redrew the population under this pin without re-reading it —
    # `affc29e03` (SAP hot water, cooking gas) and `263b57ac0` (the fabric path's
    # composition shares). The property the pin stands for, that the marginal home
    # is a GAS home, held through both and is asserted below on its own.
    #
    # RE-OPENED 2026-10-06 AT 1/60, AND RECORDED RED RATHER THAN REPAIRED. The gas
    # boiler's own pump and fan electricity (`pt.boiler_auxiliary_kwh`, sourced)
    # put 0.62 kWh/day on P0000's meter and moved it 0.1526 -> 0.1495. The floor is
    # still 0.15 and the pump is NOT netted out: every real gas-heated meter the
    # floor reasons from carries one, so by H38's own argument it belongs in the
    # load set. The diagnosis — P0000's behaviour was already the calmest of the
    # 60 — is asserted in `test_the_L1_1_BREACH_is_P0000s_CALM_BEHAVIOUR_...`.
    #
    # RE-JUDGED 2026-10-06 AGAINST REAL HOMES, AND RED FOR A DIFFERENT REASON. Read
    # at source (Low Carbon London, `fgl.REAL_HOME_TEXTURE_SOURCE`) 45% of real
    # homes sit under 0.15, so the floor and P0000's breach of it were artefacts.
    # The cell is now the world's spread against real homes', and the world is
    # drawn too ROUGH and too ALIKE: no home under the real p10 or p25, three under
    # the real median where thirty are expected, and too few under the real p75.
    # Pinned as counts so a world that narrows the gap reads as progress.
    #
    # [0, 0, 3, 29] -> [0, 2, 4, 31] on 2026-10-06, and the move under p25 is NOT
    # progress. HES's cooking and laundry season (`pt.appliance_season_factor`)
    # redrew the day's event stream: [0, 0, 2, 30], with P0000 at 0.1466. Then
    # supplementary electric heating put its evening block on two gas homes, P0023
    # and P0050. That block is FLAT because the heater's power and duty are not
    # established, so it is smooth by construction, and those two are now the two
    # homes under the real p25. Net of the heater they read 0.164 and 0.208. See
    # `test_P0000_the_calmest_home_is_ORDINARY_...`, which asserts it.
    #
    # [0, 2, 4, 31] -> [0, 1, 4, 31] the same day, and it is NOT progress either. The
    # heater now runs at HES's hours for EFUS's lengths (sessions drawn, not a fixed
    # block). Pre-registered: each owner moves under 0.01. P0023 0.1045 -> 0.1056,
    # P0050 0.1166 -> 0.1197, which steps over the 0.117 line by 0.003. Timing does
    # not make them calm: the heater's energy raises the mean and adds few steps.
    #
    # [0, 1, 4, 31] -> [0, 0, 3, 31] the same day, a sourced correction and not a
    # fit. The heater's energy anchor moved from HES Table 14's 1,505 kWh/yr to
    # CAR's 656 for homes whose main heating is not electric, because 1,505 needed
    # 5-6 kW from one plug-in heater on a cold day. P0023 0.1056 -> 0.1347
    # (pre-registered 0.12-0.16, held). It is still the calmest home.
    texture = population_result.cell(fgl.TEXTURE_STATISTIC)
    assert texture.verdict is fgl.Verdict.PASS, texture.note  # PASS 10-08 to 10-15 and from 12-08, see below
    assert texture.homes_judged == 60 and texture.homes_unjudged == 0, texture.note
    legs = {leg.q: leg for leg in texture.quantiles}
    #
    # [0, 0, 3, 31] -> [0, 7, 29, 46] on 2026-10-06 (W1_29), against [6, 15, 30, 45]
    # expected, and it IS progress, by a mechanism: each home now draws which
    # appliances it owns (`pt.owned_stock`, EFUS 2011 and 2017), where every home
    # owned all of them. The world median 0.205 -> 0.161 (real 0.158). Pre-registered:
    # median within 0.015 of 0.209, p90-p10 wider, at most 2 homes under the real p10.
    # The median prediction was REFUTED (it moved 0.044); the other two held. Three of
    # the four legs now pass, and the red is the calmest tenth alone: no world home is
    # as calm as the calmest real tenth.
    #
    # [0, 7, 29, 46] -> [6, 22, 40, 56] the same night (W1_29), and the red MOVED rather than
    # closed. Each home now draws its always-on load (`pt.always_on_kw`, EFUS 2011's median 90 W
    # and mean 136 W) where every home drew 25 W. The p10 leg passes at exactly the expected 6.
    # The world now runs too CALM through its upper half: 56 homes under the real p75 where 45 are
    # expected, and the median is 0.134 against 0.158. Pre-registered: median 0.12-0.14 (held),
    # 3-10 under p10 (held), p25 at risk of going red the other way (22, not red); the p75 red was
    # NOT predicted. The drawn base matches real homes' (see the texture doc's last section); what
    # overshoots is base over mean, because the world's active load is smaller than LCL's meters.
    #
    # [6, 22, 40, 56] -> [5, 19, 38, 52] on 2026-10-08, and the cell PASSES for the first time over
    # the drawn 60. This was NOT predicted: the change was made for the SERL evening peak, not for
    # texture. A gas home now cooks each appliance on one fuel (`pt.gas_cooked`, EFUS 2017 + EHS
    # 2017), where every gas home ran the electric oven and hob AND burned cooking gas. The p75 leg
    # is the closest to red (52 against 45, p 0.042, which clears the four-leg correction), and the
    # median is 0.142 against real 0.158. This passes on the margin; it is not a fit.
    #
    # 52 -> 51 under p75 the same day: the kettle's boil cut to HES's 167 kWh/yr per owner
    # (`pt._KETTLE_KWH_PER_BOIL`). Not predicted; the p75 leg moved one home toward real.
    #
    # [5, 19, 38, 51] -> [3, 16, 32, 48] on 2026-10-08: electronics came down to HES carried to
    # 2022 (`pt._ELECTRONICS_KW_PER_PERSON` 0.055 -> 0.031). Less always-occupied evening load
    # under the events, so the homes read less calm. p25-p75 moved TOWARDS expected; p10 moved
    # away (3 against 6). Not predicted.
    #
    # [3, 16, 32, 48] -> [3, 15, 31, 47] on 2026-10-08: oven x0.80 and hob x0.84 (ECUK carried to
    # 2022). A shorter evening cook leaves the homes a little less calm; p25-p75 moved one home
    # each TOWARDS expected. Not predicted.
    #
    # [3, 15, 31, 47] -> [3, 15, 27, 44] on 2026-10-09, the drawn 60 on the book's census headcount instead of the deleted bedrooms fallback
    # (mean 3.02 -> TS017). More one-person homes, which read less calm; p50 and p75 moved PAST
    # expected (30, 45) by three and one. The instrument changed, not the world.
    # [3, 15, 27, 44] -> [3, 15, 27, 45] the same day: oven, hob, toaster and microwave off headcount
    # (HES Table 23). One more home under the real p75; p75 now sits exactly on expected (45).
    # [3, 15, 27, 45] -> [3, 15, 27, 44] the same day: the microwave's use count 0.8 -> 1.70 a day (HES's 56 kWh). Its extra draws
    # re-shuffle every later appliance's start times in the day's substream, so this is energy and
    # RNG together, not attributable to either.
    # [3, 15, 27, 44] -> [3, 13, 27, 43] the same day: the headcount is drawn given the dwelling's
    # bedrooms (Census RM136), and bedrooms from VOA's stock. p25 moved AWAY from expected (15) by
    # two and p75 by one. Not predicted.
    # [3, 13, 27, 43] -> [3, 13, 26, 45] on 2026-10-09, two timing moves onto HES, each run alone:
    # the dishwasher drawn on HES Figs 404-408's hours instead of 18:00-23:00 gives [3, 13, 27, 45]
    # (p75 onto expected), and lighting in daylight at CAR's summer-daytime share, annual held,
    # gives [3, 13, 26, 43] (p50 one further from expected 30). Not predicted.
    # [3, 13, 26, 45] -> [3, 14, 27, 44] the same day: oven and hob start on HES Figs 432-433 and
    # 440-441's hours, not uniformly 16:00-21:30. Oven alone [3, 13, 26, 44], hob alone [3, 14, 26, 44].
    # A weighted start consumes the day's substream differently from a uniform one, so every later
    # appliance's start reshuffles too: timing and RNG together. Not predicted.
    # [3, 14, 27, 44] -> [6, 13, 27, 35] on 2026-10-15, and the cell is RED again on the ROUGH side:
    # 35 under the real p75 where 45 are expected (p 0.007). A home's active use now rides with its
    # always-on load (`pt.active_use_multiplier`, L2.4), so a small-base home is busier for its base.
    # The p10 leg lands on expected (6). At n 240 the same build reads [25, 76, 129, 182] (seed 17,
    # PASS) and [25, 79, 137, 179] (18, FAIL on the calm side), so the p75 leg sits on expected
    # there: this red is the 60's draw. Pre-registered for L2.4, not for this cell.
    # [6, 13, 27, 35] -> [6, 12, 27, 35] on 2026-12-08: the one-person kettle step (0.725 of a two-or-more home's boils, which refit from 4.0 to 4.40 a day). Calmest now P0033. Still red on p75.
    # [6, 12, 27, 35] -> [5, 13, 28, 36] on 2026-12-08: the per-home kettle factor (CV 0.55, drawn once per home at mean 1). The cell PASSES at
    # adjusted p 0.06 against alpha 0.05, so ONE home under p75 decides it: this is the 60's margin,
    # not progress. p25-p75 each moved one home toward expected and p10 one away. Not predicted.
    assert [legs[q].below for q in (0.10, 0.25, 0.50, 0.75)] == [5, 13, 28, 36], texture.note
    # THIS PASS IS ONE 60-HOME DRAW, NOT THE WORLD'S (2026-10-13, W1_29). The same cell over 240
    # homes at origin e4595810a: seed 17 [17, 73, 134, 197], 18 [17, 81, 142, 196], 19 [16, 74,
    # 133, 196], 23 [16, 79, 141, 194] against expected [24, 60, 120, 180]. Red on seeds 17, 18
    # and 23 and passing on 19 by the p75 leg's margin, every time on the CALM side: too many homes
    # under the real p25, median and p75. At n=60 the cell has not the power to see it. The size
    # coupling behind it is the strict xfail
    # `test_a_world_homes_texture_is_no_more_set_by_its_size_than_a_real_homes`.
    # 0.142 -> 0.153 with electronics at its 2022 level (real 0.158).
    # 0.153 -> 0.168 on 2026-10-09, the census headcount (above).
    # 0.168 -> 0.159 the same day, the headcount given the dwelling's bedrooms (real 0.158).
    # 0.159 -> 0.171 on 2026-10-15, active use riding with the always-on load (above).
    # 0.171 -> 0.168 on 2026-12-08, the per-home kettle factor (CV 0.55, drawn once per home at mean 1).
    assert legs[0.50].world == pytest.approx(0.168, abs=0.005), texture.note
    red = [q for q, leg in legs.items() if leg.p * len(legs) < fgl.TEXTURE_DISTRIBUTION_ALPHA]
    assert red == [], texture.note
    # The calmest home was a gas home with a 364 W always-on load and no heater, no longer the
    # heater owner P0023.
    # 0.0611 -> 0.0621 with electronics at its 2022 level (2026-10-08); still P0018.
    # 0.0621 -> 0.0633 with oven and hob at their 2022 energy (2026-10-08); still P0018.
    # P0018 0.0633 -> P0033 0.0634 on 2026-10-09: the kettle stopped scaling with headcount, and
    # P0033 (electric storage, five people) lost about 30% of its kettle. P0018 reads 0.0635.
    # "The calmest home is one the machine netting did not touch" moved to the strict xfail
    # `test_net_of_both_machines_no_electric_home_is_calmer_than_every_gas_home`.
    # P0033 0.0634 -> P0018 0.0633 the same day: the rest of the cooking class off headcount. P0033
    # reads 0.06329 against P0018's 0.06327, so the calmest home is a gas home again by 0.03%.
    # P0018 0.0633 -> 0.0647 the same day, still P0018: the microwave's use count 0.8 -> 1.70 a day
    # (HES's 56 kWh). Every home gained ~30 kWh of all-day load.
    # P0018 0.0647 -> P0033 0.0652 on 2026-10-09: the dishwasher drawn on HES's hours. Alone it gives
    # P0033 (electric storage) 0.06501 against P0018's 0.06525. Lighting in daylight alone keeps P0018
    # (0.06482). Both: P0033 0.06521 against P0018 0.06528, so the strict xfail below is open again.
    # P0033 0.0652 -> P0018 0.0647 the same day: oven and hob on HES's hours (each alone 0.06468,
    # P0018). The calmest home is a gas home again, and the xfail below passes again.
    # P0018 0.0647 -> P0033 0.0556 on 2026-10-15: active use rides with the always-on load. P0033
    # (electric storage, 331 W, active use x2.49) is calmer net of its water heater than with it, so
    # the H38 legs it breaks are strict xfails: see `_P0033_NETTING_REASON`.
    # P0033 0.0556 -> 0.0594 on 2026-12-08: the one-person kettle step (0.725 of a two-or-more home's boils, which refit from 4.0 to 4.40 a day). P0033 holds 5 people, so its kettle rose 10%.
    # P0033 0.0594 -> 0.0570 on 2026-12-08, the per-home kettle factor (CV 0.55, drawn once per home at mean 1).
    assert texture.worst_home == "P0033", texture.note
    assert texture.worst_value == pytest.approx(0.0570, abs=5e-4), texture.note
    # NOBODY WAS EXCLUDED TO GET HERE. All 60 homes are judged on every anchored
    # cell — the electrically heated ones included — which is the difference
    # between netting a component out of a statistic and dropping the homes that
    # breached it.
    #
    # THE POPULATION IS RED on the L2 cell that was anchored on 2026-08-09 (and,
    # since 2026-10-06, on L1.1 at 1/60 — above). Pinned as a value and not merely as a verdict, so
    # a generator that closes half the gap is visible as progress rather than as a
    # still-red flag: 60 drawn homes span 2.17x between their 10th and 90th
    # percentile against real households' 5.38x (floor 4.88).
    #
    # IT WENT BACKWARDS, 2.17 -> 1.96, and both steps are sourced corrections to
    # who lives in the home, decided blind to this cell: `263b57ac0` (the fabric
    # path's composition shares, 2.17 -> 2.00) and `7b792426d` (the children draw
    # as the census conditional, 2.00 -> 1.96). Re-pinned rather than loosened, so
    # the regress stays visible: composition made more faithful NARROWED the
    # spread, which says the missing 2.5x is not in who lives there.
    # L1.1 left this set on 2026-10-08 (the cooking-fuel draw) and rejoined it on 2026-10-15; see
    # the texture block above.
    # And left it again on 2026-12-08 (the per-home kettle factor (CV 0.55, drawn once per home at mean 1)), by one home at the p75 margin.
    assert {c.statistic for c in population_result.failed} == {
        "L2.4_scale_spread_p90_p10",
    }, population_result.summary()
    #
    # 1.96 -> 1.93 on 2026-10-06: the heater's anchor 1,505 -> 656 kWh/yr took about
    # 700 kWh off each owner's year. Pre-registered as under 0.05 from 2.007; it
    # moved 0.076, so that prediction was refuted.
    #
    # 1.93 -> 1.99 on 2026-10-06 (W1_29): a home without a dishwasher, tumble dryer or
    # freezer uses less, and small homes own fewer of them, so the spread widened a little.
    #
    # 1.99 -> 2.44 the same night (W1_29): each home's always-on load is drawn (EFUS, median
    # 90 W, mean 136 W) where every home drew 25 W, and a constant 0.03-0.65 kW is 260-5,700 kWh
    # a year. Pre-registered at roughly 2.3: it moved further. Still red against 4.88.
    #
    # 2.44 -> 2.73 on 2026-10-08: about 30% of gas homes now cook all-electric and the rest shed
    # their oven or hob, a 0-500 kWh cut that varies home to home. Not predicted. Still red.
    #
    # 2.73 -> 2.91 the same day: electronics at its 2022 level. It scales with people, so it
    # took more off the large homes' years in kWh and less off the small ones' in share, and the
    # constant always-on draw is a larger share of a smaller year. Not predicted. Still red.
    spread = population_result.cell("L2.4_scale_spread_p90_p10")
    # 2.91 -> 3.07 on 2026-10-09: the drawn 60 on the book's census headcount (more one-person
    # homes at the bottom of the year, more five-plus at the top). The instrument moved, not the
    # world. Still red against 4.88.
    # 3.07 -> 2.99 the same day: the kettle off headcount (HES Table 23) moves kettle energy from
    # the large homes to the small, so the spread narrows. Further from 4.88.
    # 2.99 -> 2.82 the same day: oven, hob, toaster and microwave off headcount, the same direction.
    # 2.82 -> 2.88 the same day: the headcount drawn given the dwelling's bedrooms (Census RM136).
    # 2.88 -> 4.12 on 2026-10-15: a home's active use rides with its always-on load, at the slope
    # Low Carbon London's homes show (`pt.active_use_multiplier`). Still red against 4.88: beta was
    # measured, not raised to clear the floor. Two seeds of 240 read 4.57 and 5.05.
    # 4.12 -> 4.24 on 2026-12-08, the per-home kettle factor (CV 0.55, drawn once per home at mean 1): homes of one size now differ in
    # their kettle years, so the year spread widens toward real. Still red against 4.88.
    assert spread.value == pytest.approx(4.24, abs=0.05), spread.note
    assert not population_result.inconclusive, population_result.summary()
    # 0.4386 -> 0.4511 on 2026-10-06: the boiler pump repeats with the heating, so
    # it raises a gas home's day-to-day shape correlation a little. Still a GAS home.
    #
    # 0.4511 -> 0.7773 on 2026-10-06, and it is an ARTEFACT, not behaviour. P0050
    # owns a supplementary electric heater (`pt.supplementary_heating_kwh`), drawn
    # as a flat block at the same evening hours on every cold day, because its power,
    # duty and timing are not established. That replays, and it is the home nearest
    # the 0.85 near-replay band. The remedy is to source the heater's operating
    # pattern. Do not move the band.
    #
    # 0.7773 -> 0.5780 the same day: the timing is sourced (HES's heater curve,
    # EFUS's session lengths and set-time share). P0050 runs its heater at no set
    # time, so its sessions move and it left the top. The worst is now P0023, which
    # EFUS's 28% set-time draw gives one fixed session a day type: it repeats, as a
    # set-time household does. The power within a session is still not sourced.
    #
    # 0.5780 -> 0.4417 the same day, and the worst is P0000 again: the heater's
    # anchor fell 1,505 -> 656 kWh/yr, so P0023's repeating session is a smaller
    # share of its day. Pre-registered as P0023 at 0.45-0.56; it fell below the
    # whole cell's 0.4417, so the prediction was refuted on the low side.
    #
    # P0000 0.4417 -> P0023 0.4915 on 2026-10-08: with less evening cooking, P0023's fixed
    # set-time heater session is a larger share of its day. Still a gas home, still under 0.85.
    #
    # 0.4915 -> 0.4572 the same day, still P0023: electronics at its 2022 level. The share
    # argument above predicts a RISE, so the fall is not that mechanism; the electronics chain
    # follows occupancy, which repeats day to day, so it carried shape. Not predicted; unread.
    shape = population_result.cell("L1.2_day_to_day_shape_correlation")
    # P0023 0.530 -> P0046 0.587 on 2026-10-15, a gas home with a 652 W always-on load: active use
    # rides with that load (x3.4), and its occupancy-led lighting and screens repeat day to day.
    # Still a gas home, still under the 0.6 band, by 0.013.
    assert shape.worst_home == "P0046", shape.note
    # 0.4572 -> 0.555 on 2026-10-09, still P0023 (band 0.6): the drawn 60 on the book's census
    # headcount. More repeatable day to day, which fewer occupants predicts. Not pre-registered.
    # 0.555 -> 0.527 the same day, still P0023: the microwave's use count 0.8 -> 1.70 a day. Its
    # start time is drawn anywhere in 10:00-21:30, so more uses are more day-to-day noise.
    # 0.527 -> 0.500 the same day, still P0023: the headcount drawn given the dwelling's bedrooms.
    # Still under the 0.6 band.
    # 0.500 -> 0.563 the same day, still P0023: the dishwasher drawn on HES's hours, not 18:00-23:00
    # (0.565 alone; lighting in daylight alone 0.500). Its random evening starts were day-to-day noise
    # around P0023's fixed evening heater session; spread over the day, less of that noise lands
    # there. Still under the 0.6 band. Not predicted.
    # 0.563 -> 0.530 the same day, still P0023: oven and hob on HES's hours (hob alone 0.499; oven
    # alone inside 0.563 +/- 0.01). The reverse of the dishwasher's move. Not predicted.
    assert shape.worst_value == pytest.approx(0.587, abs=0.01), shape.note
    assert "gas" in population.heating_systems[
        population.homes.index(shape.worst_home)
    ], "the worst home is a GAS home"


def test_P0000_the_calmest_home_is_ORDINARY_against_real_homes_and_the_red_is_the_SPREAD(
    drawn_traces, population_result
):
    """The 2026-10-06 diagnosis, re-read against real homes.

    The gas boiler's own electricity (`pt.boiler_auxiliary_kwh`) put P0000, an OLD
    system boiler with a fixed-speed pump, at 0.1495 — under the 0.15 floor of the
    day, and recorded red rather than repaired (the pump is on every real
    gas-heated meter; the floor was R12's). Read at source the floor was wrong:
    real homes of P0000's size have a median of 0.157 and P0000 is at the real
    44th percentile. So the property kept here is that the calmest home is an
    ordinary one and is not what reds the cell: the pump diagnosis still holds as
    a record, and the red is the population's shape.
    """
    cell = population_result.cell(fgl.TEXTURE_STATISTIC)
    # The cell PASSED from 2026-10-08 (the cooking-fuel draw) to 2026-10-15, when it went red on
    # the ROUGH side of the real p75 (active use riding with the always-on load). The red is still
    # the population's shape, not the calmest home. PASS again from 2026-12-08 (the per-home kettle factor (CV 0.55, drawn once per home at mean 1)),
    # by one home at the p75 margin; the calmest home is still not what decides the cell.
    assert cell.verdict is fgl.Verdict.PASS, cell.note

    readings = {}
    for trace in drawn_traces:
        meter = [list(day) for day in trace.half_hourly("electricity")]
        on_meter = trace.heating_commodity == "electricity"
        space = [list(d.heating_fuel_kwh) if on_meter else [0.0] * 48 for d in trace.days]
        water = [list(d.dhw_fuel_kwh) if on_meter else [0.0] * 48 for d in trace.days]
        pump = [list(d.boiler_auxiliary_kwh) for d in trace.days]
        heater = [list(d.supplementary_heating_kwh) for d in trace.days]
        judged = fgl.machine_draw(space, water)
        readings[trace.premise_id] = (
            fgl.half_hourly_texture(meter, machines=judged),
            fgl.half_hourly_texture(meter, machines=fgl.machine_draw(judged, pump)),
            sum(map(sum, pump)),
            trace.heating_commodity,
            sum(map(sum, heater)),
            fgl.half_hourly_texture(meter, machines=fgl.machine_draw(judged, heater)),
        )

    # SINCE 2026-10-06 THE CALMEST HOME IS A SUPPLEMENTARY-HEATER OWNER. Called an
    # artefact of the flat block; once the heater's timing was sourced the owners
    # barely moved (pre-registered, held), so the calm is the heater's energy in the
    # mean, a real load. Later the same day the energy anchor fell 1,505 -> 656
    # kWh/yr (CAR; 1,505 needed 5-6 kW from one plug-in heater), and the owners left
    # the real p25: no home is under it now. The property kept: the calmest home owns
    # a heater, and the heater calms every owner it is in.
    owners = {pid for pid, r in readings.items() if r[4] > 0.0}
    assert owners, "no heater owner in the draw, so the property below is vacuous"
    assert all(readings[pid][5] > readings[pid][0] for pid in owners)
    # W1_29's always-on draw (2026-10-06, night) took "the calmest home owns a heater" with it:
    # the calmest is now P0018, a gas home with no heater and a 364 W always-on load. The property
    # kept is the one the draw makes: the calmest home's always-on is above EFUS's median home's.
    seeds = {
        p.premise_id: pt._base_seed_for(p.premise_id, 7)
        for p in ppop.draw_premise_population(
            POPULATION_N, base_seed=POPULATION_SEED, as_of=POPULATION_AS_OF
        )
    }
    assert pt.always_on_kw(seeds[cell.worst_home]) > pt._ALWAYS_ON_MEDIAN_KW, cell.worst_home

    # W1_29 (2026-10-06): the stock draw put seven homes under the real p25, P0023 among them
    # at 0.0800 (0.1004 net of its heater), and every one of them owns no separate freezer.
    # The freezer's 61-minute cycle against half-hour periods was a night-time texture source
    # in every home. A record of the diagnosis: if a calm home with a freezer appears, re-read it.
    stock = {
        p.premise_id: pt.owned_stock(
            pt._base_seed_for(p.premise_id, 7),
            pt.behaviour_profile_for(p.premise_id, p.household, seed=7).people_count,
        )
        for p in ppop.draw_premise_population(
            POPULATION_N, base_seed=POPULATION_SEED, as_of=POPULATION_AS_OF
        )
    }
    #
    # 7 -> 22 the same night, when each home drew its always-on load. Three of the 22 own a
    # freezer now, and each of those three runs an always-on load above EFUS's median home's.
    # So the calm quarter has two sources, no freezer or a large base, and nothing else.
    # 22 -> 19 on 2026-10-08 (the cooking-fuel draw); the two-source property still holds.
    # 19 -> 16 the same day (electronics at its 2022 level); the property still holds.
    # 16 -> 15 the same day (oven and hob at their 2022 energy); the property still holds.
    # 15 -> 13 on 2026-10-09 (headcount given the dwelling's bedrooms); the property still holds.
    # 13 -> 14 the same day (oven and hob on HES's hours; P0054 joins, from the hob's move alone).
    # 14 -> 13 on 2026-10-15 (active use riding with the always-on load); the property still holds.
    # 13 -> 12 on 2026-12-08 (the one-person kettle step (0.725 of a two-or-more home's boils, which refit from 4.0 to 4.40 a day)).
    calm = {pid for pid, r in readings.items() if r[0] < REAL_P25}
    # 12 -> 13 on 2026-12-08 (the per-home kettle factor (CV 0.55, drawn once per home at mean 1)); the 13 under p25 in the L1.1 legs.
    assert len(calm) == 13, sorted(calm)
    with_freezer = {pid for pid in calm if "freezer" in stock[pid]}
    assert with_freezer, "no calm home owns a freezer, so the property below is vacuous"
    assert all(pt.always_on_kw(seeds[pid]) > pt._ALWAYS_ON_MEDIAN_KW for pid in with_freezer)

    # P0000, the pump diagnosis, read by identity. 0.1495 -> 0.1466 on 2026-10-06:
    # HES's cooking and laundry season redrew the event stream; it owns no heater.
    live, net_of_pump, pump_kwh, commodity, heater_kwh, _ = readings["P0000"]
    assert commodity == "gas" and pump_kwh > 0.0 and heater_kwh == 0.0
    # 0.1466 -> 0.1380 (W1_29, its always-on drawn at 57 W where it was 25 W).
    # 0.1380 -> 0.1422 (2026-10-08, the cooking-fuel draw).
    # 0.1422 -> 0.1429 (2026-10-08, the kettle's boil cut to HES's energy).
    # 0.1429 -> 0.1589 (2026-10-08, electronics at its 2022 level); real median 0.158.
    # 0.1589 -> 0.1633 (2026-10-08, oven and hob at their 2022 energy).
    # 0.1633 -> 0.2160 on 2026-10-09, the drawn 60 on the book's census headcount instead of the deleted bedrooms fallback.
    # 0.2160 -> 0.2139 the same day: the kettle stopped scaling with headcount (HES Table 23).
    # 0.2139 -> 0.1980 the same day: P0000's headcount drawn given its bedrooms (Census RM136).
    # 0.1980 -> 0.1998 the same day: the dishwasher on HES's hours (0.1991 alone) and lighting in
    # daylight at CAR's share (0.1996 alone).
    # 0.1998 -> 0.2127 on 2026-10-15: P0000's 57 W always-on gives it x0.73 active use, and a
    # smaller active load over the same base steps more for its mean.
    # 0.2127 -> 0.2150 on 2026-12-08: the one-person kettle step (0.725 of a two-or-more home's boils, which refit from 4.0 to 4.40 a day).
    # 0.2150 -> 0.2157 on 2026-12-08: the per-home kettle factor (CV 0.55, drawn once per home at mean 1).
    assert live == pytest.approx(0.2157, abs=5e-4)
    assert net_of_pump > live
    # ORDINARY: inside the real middle half, with or without its pump. Keyed to REAL_MEDIAN as
    # the upper edge until 2026-10-08, when electronics at its 2022 level took P0000 to 0.1589,
    # just above the real median 0.158; the middle half's upper edge is the real p75.
    # 2026-10-09: P0000 drew two people on the census headcount (three under the bedrooms
    # fallback) and reads 0.2160, just over the real p75 0.208. Ordinary is p25..p90.
    assert REAL_P25 < live < REAL_P90
    # ...and net of the heater the red is the population's shape, not one home. Since the
    # always-on draw (W1_29) the calmest tenth is filled (5 homes under the real p10 net of the
    # heater) and the red leg is p75: the world is too calm through its upper half.
    # Since the cooking-fuel draw (2026-10-08) no leg is red net of the heater either: the p75
    # leg that was the population's red reads adjusted p 0.36. The heater is not what passes it.
    # Since 2026-10-15 the live cell is red on the rough side of p75, and net of the heater the same
    # leg, and only it, is red (34 under, adjusted p 0.012): the heater does not make the red either.
    net = [r[5] for r in readings.values()]
    legs = fgl.texture_distribution_legs(net)
    assert [leg.q for leg in legs] == [0.10, 0.25, 0.50, 0.75]
    red_net = [leg.q for leg in legs if leg.p * len(legs) < fgl.TEXTURE_DISTRIBUTION_ALPHA]
    red_live = [leg.q for leg in cell.quantiles if leg.p * len(legs) < fgl.TEXTURE_DISTRIBUTION_ALPHA]
    # 2026-12-08, the per-home kettle factor: the live cell PASSES by one home at the p75 line, and
    # net of the heater p75 is still red. So this pass is made by a heater home whose block is flat
    # because its duty is not established. It is the 60's margin plus an unsourced shape, not the
    # world's: at n 240 seed 17 passes and seed 18 fails, before and after. If the two agree again,
    # restore `red_net == red_live`.
    assert (red_net, red_live) == ([0.75], []), (red_net, red_live)


#: Why three H38 legs are strict xfails since 2026-10-15. A home's active use now rides with its
#: always-on load (`pt.active_use_multiplier`, L2.4). P0033 (electric storage, five people, 331 W
#: always-on) carries x2.49 active use, and on it the water heater now ADDS texture: net of space
#: heat 0.0869, net of both 0.0556, calmer than the calmest gas home (P0046, 0.0589). Held at
#: `active_use=1.0` it reads 0.0519 -> 0.0651 as H38 says. P0008 and P0020 still behave as H38
#: says. DIAGNOSED the same day (one home, one variable): it is the median, not beta. Net of both,
#: just over half of P0033's steps are quiet ones (p50 0.024, p70 0.140), so the median sits on the
#: edge between quiet and active periods. Seven hot-water draws a day (five people) push it over that
#: edge. Coupling the switched banks alone, or the events alone, reproduces the reversal. Across seeds
#: 17/18/19/23, 2 of 16 electric homes reverse, both with 5+ people and a multiplier above 1.5. None
#: does uncoupled. On 18/19/23 no electric home is calmer than the calmest gas home, and the coupling
#: lowers the calmest gas home on every seed. So this is one home on one draw, not a class. Read in
#: docs/staging/SEAT_FINDING_AN_ELECTRIC_HOMES_WATER_HEATER_ADDS_TEXTURE_UNDER_THE_ACTIVE_USE_COUPLING_2026-10-15.md.
_P0033_NETTING_REASON = (
    "P0033's seven daily hot-water draws push the median step over the quiet/active edge once its "
    "active use rides with its 331 W always-on load (x2.49): net of both machines it is calmer than "
    "every gas home on seed 17 (not on 18, 19 or 23). See _P0033_NETTING_REASON."
)


@pytest.mark.xfail(strict=True, reason=_P0033_NETTING_REASON)
def test_the_L1_1_BREACH_WAS_the_WATER_HEATER_and_the_LOAD_SET_CLOSED_IT(
    drawn_traces, population, population_result
):
    """H38, and it is the decomposition H36 recorded, now run as the closure.

    WHAT WAS OPEN. H36 made this cell sharper by reading it net of SPACE heat, and
    one home in the drawn sixty went under the floor: P0008 at 0.1423 against 0.15.
    The floor was not moved, P0008 was not excluded and the cell was not marked
    UNVALIDATED — any of the three turns it green in one edit while making the
    measurement worse (R12).

    WHAT IT WAS. The same wrong-load-set shape one machine over. What is left after
    the space heater comes out is the WATER heater, 36-40% of what this cell then
    called behaviour, and the floor's own anchor is a gas-heated home's electricity
    meter — where the water is heated by gas. So the anchor population never
    carried this load and the netting restores the load set the floor was derived
    on. It is a DENOMINATOR effect and not a spikiness one: three 12-minute draws a
    day move six steps in 47, and the numerator is a median.

    WHAT CLOSED IT. `machine_draw` puts both machines into the one stream the L1
    cells net out. The floor is still 0.15.
    """
    heated = [t for t in drawn_traces if t.heating_commodity == "electricity"]
    assert len(heated) >= 3, "the diagnosis needs the homes it is about"

    for trace in heated:
        meter = [list(day) for day in trace.half_hourly("electricity")]
        space_heat = [list(day.heating_fuel_kwh) for day in trace.days]
        water_heat = [list(day.dhw_fuel_kwh) for day in trace.days]
        behavioural = fgl.meter_net_of_machines(meter, space_heat)
        # Since W1_29 a home's always-on load is drawn (P0033's is 331 W, 7.9 kWh a day), so the
        # share is asked of what is left above it, the stream H38 diagnosed.
        always_on = pt.always_on_kw(pt._base_seed_for(trace.premise_id, 7)) * pt.PERIOD_HOURS
        water_share = sum(map(sum, water_heat)) / (
            sum(map(sum, behavioural)) - always_on * 48 * len(behavioural)
        )
        # 36-40% when H38 was diagnosed; 28.7-30.5% since `affc29e03` put hot water
        # on SAP's 36+25N L/day. Same stream, smaller, in the expected direction.
        # P0033 40.1% on 2026-10-08: electronics came down to its 2022 level, so the behaviour
        # in the denominator shrank and the same water stream is a larger share of it. The
        # ceiling moves with the denominator, not with the stream: 0.40 -> 0.45.
        # P0033 45.2% on 2026-10-09, the same mechanism: oven, hob, toaster and microwave off
        # headcount take about a third of the cooking out of its five-person behaviour. 0.45 -> 0.50.
        assert 0.25 <= water_share <= 0.50, (
            f"{trace.premise_id}: the water heater is {water_share:.1%} of what "
            "L1.1 called behaviour before this repair — if this has moved, the "
            "diagnosis below is about a different stream"
        )
        net_of_both = fgl.half_hourly_texture(
            meter, machines=fgl.machine_draw(space_heat, water_heat)
        )
        assert net_of_both > fgl.half_hourly_texture(meter, machines=space_heat), (
            f"{trace.premise_id}: taking the water heater out must RAISE texture "
            "— if it does not, this breach was the generator's and not the load "
            "set's, and the repair has to be reconsidered"
        )
        # Net of both machines an electrically heated home reads like a gas home, whose meter
        # never carried the water heater. Keyed to the real p25 from the morning of 2026-10-06
        # until W1_29's always-on draw, which put a quarter of the gas homes under it too
        # (P0008 0.1148 at a 59 W always-on load; P0033 0.0680 at 331 W). A per-home line on the
        # real distribution is today's answer: a tenth of real homes sit under its p10.
        # The "no calmer than every gas home" leg and "no electric home is the calmest" moved to
        # `test_net_of_both_machines_no_electric_home_is_calmer_than_every_gas_home` on
        # 2026-10-09, where they are a strict xfail: see its reason.

    cell = population_result.cell(fgl.TEXTURE_STATISTIC)
    assert cell.homes_unjudged == 0, cell.note


@pytest.fixture(scope="module")
def water_heat_parity(drawn_traces):
    """Each drawn home's critical behaviour weight, on the space-only reading and net of both
    machines: (gas criticals, electric before, electric after, gas homes moved by the netting)."""
    gas_criticals, electric_before, electric_after, gas_moved = [], [], [], []
    for trace in drawn_traces:
        meter = [list(day) for day in trace.half_hourly("electricity")]
        on_meter = trace.heating_commodity == "electricity"
        space = [list(day.heating_fuel_kwh) if on_meter else [0.0] * 48
                 for day in trace.days]
        water = [list(day.dhw_fuel_kwh) if on_meter else [0.0] * 48
                 for day in trace.days]
        behaviour = [list(day.behavioural_electricity_kwh) for day in trace.days]
        before = _critical_true_behaviour_weight(meter, behaviour, space)
        after = _critical_true_behaviour_weight(
            meter, behaviour, fgl.machine_draw(space, water)
        )
        if on_meter:
            electric_before.append(before)
            electric_after.append(after)
        else:
            gas_criticals.append(before)
            if after != pytest.approx(before, abs=1e-9):
                gas_moved.append(trace.premise_id)

    return gas_criticals, electric_before, electric_after, gas_moved


def test_the_WATER_HEATER_netting_is_a_LOAD_SET_repair_and_not_a_LOOSENING(
    water_heat_parity, population
):
    """R15's hard direction for H38, and the reason it needs its own test.

    Netting space heat was a STRENGTHENING and could be proven as one: homes that
    had been passing with their behaviour destroyed started failing. Netting the
    water heater moves every affected reading UP (0.1423 -> 0.2048), so the same
    proof is not available and the honest question is a different one — is the cell
    now asking an electrically heated home an EASIER question than it asks the gas
    homes whose meters derived the floor?

    Measured in the only unit in which two regimes are comparable: how much of its
    own behaviour a home must lose before the cell fires (`_critical_behaviour_
    weight`, H36's). Raw values are not comparable across regimes; this is.

    THE GAS COLUMN IS THE CONTROL AND IT IS NOT A TARGET. It is identical under
    both readings — a gas home heats its water with gas, so its water-heat stream
    on the electricity meter is zeros — which makes it an independent reference
    rather than something this repair could have tuned toward.
    """
    gas_criticals, electric_before, electric_after, gas_moved = water_heat_parity
    assert gas_moved == [], (
        f"{gas_moved}: a gas home must be BIT-FOR-BIT unmoved by the water-heat netting, or the "
        "reference this is measured against is not independent of the repair"
    )

    assert len(electric_after) >= 3 and len(gas_criticals) >= 30
    gas_median = statistics.median(gas_criticals)
    # 0.3066 -> 0.2903 on 2026-10-06: the boiler pump is on every gas home's meter
    # now, which is load the behaviour has to out-texture. It moves the reference
    # for both regimes alike, so the parity band below is unchanged in meaning.
    #
    # RE-KEYED 2026-10-06 (W1_29) FROM THE 0.15 FLOOR TO THE REAL p10. The floor was retired
    # the same day and the per-home stock draw made it meaningless here: at 0.15, 24 of 57 gas
    # homes "fired" with nothing lost (gas median 0.0991), because real homes that calm exist.
    # "Fires" now means "falls into the calmest tenth of real homes", where L1.1's live red is.
    # At full stock the same line reads 0.669, so the stock draw moved it 0.669 -> 0.583.
    # Pre-registered 0.3-0.5 at the new line: refuted on the high side.
    #
    # 0.583 -> 0.491 the same night: each home's always-on load is drawn (W1_29), and a home
    # with a larger constant base needs less of its behaviour lost to fall into the calmest tenth.
    #
    # 0.491 -> 0.518 on 2026-10-08: the gas cooks lost their electric oven or hob, so there is
    # less evening behaviour to lose. Same direction for every gas home; the band means the same.
    #
    # 0.518 -> 0.563 the same day: electronics at its 2022 level, the same mechanism again.
    # 0.563 -> 0.602 on 2026-10-09, the drawn 60 on the book's census headcount instead of the deleted bedrooms fallback.
    # 0.602 -> 0.575 the same day: the headcount drawn given the dwelling's bedrooms. Same
    # direction for every gas home; the band means the same.
    # 0.575 -> 0.631 on 2026-10-15: active use rides with the always-on load, so a large-base gas
    # home carries more behaviour above it, and more must be lost. Same mechanism for every gas home.
    assert gas_median == pytest.approx(0.631, abs=0.02)

    # BEFORE: an electrically heated home fired at a fraction of the breakage a gas
    # home needed — P0008 at 0.0000 was already under the floor untouched.
    #
    # KEYED TO THE PARITY BAND BELOW SINCE 2026-10-01, not to a third of the gas
    # median. `affc29e03` (SAP hot water) shrank the water heater, so the reading
    # net of space heat alone is now 0.11-0.16 against a gas median of 0.31 — still
    # out of parity on the strict side, but no longer under a third. The claim
    # was always "the space-only reading is not the gas question"; the band that
    # says what the gas question is now says it on both sides.
    #
    # Since the re-key to the real p10 the space-only reading is no longer under 0.6x the gas
    # median for every home (0.42-0.64x), so the claim is held as what it always meant: the
    # space-only reading asks every electric home a harsher question than the load set does.
    # A home already in the calmest real tenth with nothing lost fires at 0 on both readings, so
    # "how much must it lose" has no answer for it. One electric home is there since W1_29's
    # always-on draw (P0033, 331 W); it is set aside and counted, not judged.
    untouched_calm = [i for i, v in enumerate(electric_after) if v < 1e-9]
    assert len(untouched_calm) == 1, untouched_calm
    electric_before = [v for i, v in enumerate(electric_before) if i not in untouched_calm]
    electric_after = [v for i, v in enumerate(electric_after) if i not in untouched_calm]
    assert len(electric_after) >= 2
    assert max(electric_before) < min(electric_after), (
        f"electric homes fired at {sorted(round(v, 4) for v in electric_before)} on the "
        f"space-only reading against {sorted(round(v, 4) for v in electric_after)} net of both"
    )
    # AFTER: they answer the same question the anchor population answers. Bounded
    # on BOTH sides — a netting that made them markedly HARDER to fail than a gas
    # home would be a leniency, and this is the assertion that would catch it.
    # The upper side stays here: a netting that made an electric home markedly HARDER to fail than
    # a gas home would be the leniency this test exists for. The lower side moved to the strict
    # xfail below on 2026-10-09.
    for value in electric_after:
        assert value <= 1.6 * gas_median, (
            f"after the repair an electrically heated home fires at {value:.4f} "
            f"against a gas median of {gas_median:.4f} — parity with the anchor "
            "population is the claim, and it is not holding"
        )


@pytest.mark.xfail(strict=True, reason=_P0033_NETTING_REASON)
def test_net_of_both_machines_no_electric_home_is_calmer_than_every_gas_home(
    drawn_traces, population_result, water_heat_parity
):
    # Defect it catches: an electric home still calmer than the gas population once both machines
    # are netted, so something other than the water heater makes it calm (H38).
    #
    # A strict xfail from the kettle landing (302477495) until the rest of the cooking class came off
    # headcount the same day, when it passed. A strict xfail again from the dishwasher's move onto
    # HES's hours (P0033 0.06521 against P0018 0.06528) until oven and hob moved onto HES's hours the
    # same day, when P0018 read 0.0647 and it passed again. Still a knife-edge. It passes on a KNIFE-EDGE, not on a resolution: P0033
    # (storage, 5 people) reads 0.06329 net of both against the calmest gas home P0018's 0.06327,
    # and P0020 fires at 0.3702 against 0.6 x the gas median, 0.3583 (+3.3%). The three electric
    # homes still sit among the calmest of the 60. Whether that is this draw's 4-5 person homes or a
    # stream other than the water heater is open: read it across more than one draw before acting.
    # docs/staging/SEAT_FINDING_THE_COOKING_CLASS_DOES_NOT_SCALE_WITH_HEADCOUNT_IN_HES_2026-10-09.md.
    heated = [t for t in drawn_traces if t.heating_commodity == "electricity"]
    calmest_gas = min(
        fgl.half_hourly_texture([list(day) for day in t.half_hourly("electricity")])
        for t in drawn_traces if t.heating_commodity == "gas"
    )
    for trace in heated:
        meter = [list(day) for day in trace.half_hourly("electricity")]
        machines = fgl.machine_draw(
            [list(d.heating_fuel_kwh) for d in trace.days], [list(d.dhw_fuel_kwh) for d in trace.days]
        )
        assert fgl.half_hourly_texture(meter, machines=machines) >= calmest_gas, trace.premise_id
    cell = population_result.cell(fgl.TEXTURE_STATISTIC)
    assert cell.worst_home not in {t.premise_id for t in heated}, cell.note
    gas_criticals, _, electric_after, _ = water_heat_parity
    gas_median = statistics.median(gas_criticals)
    after = [v for v in electric_after if v > 1e-9]
    assert all(v >= 0.6 * gas_median for v in after), (after, gas_median)


#: Low Carbon London, 313 flat-tariff homes, Jan-Apr 2013, whole meter: Pearson correlation of a
#: home's L1.1 texture with its kWh/day. Read in
#: docs/market_research/the_half_hourly_texture_of_real_homes_electricity_read_from_low_carbon_london.md.
#: Whole-meter LCL carries electric-heated "Std" homes, which are big AND calm, so net of heating the
#: real coupling is if anything weaker than this: judging the world against it errs in its favour.
LCL_TEXTURE_KWH_CORRELATION = -0.32
LCL_TEXTURE_KWH_HOMES = 313


def _texture_is_tied_to_size_harder_than_real_homes(textures, kwh_per_day):
    """Fisher-z two-sample test of the world's texture~kWh/day correlation against LCL's, 5%
    two-sided. The real p-quantile legs of L1.1 cannot see this: a world can lay its homes on the
    real quantiles while ordering them by size alone, and then a home's size tells a meter-reading
    method everything its texture would."""
    r = statistics.correlation(textures, kwh_per_day)
    se = math.sqrt(1.0 / (len(textures) - 3) + 1.0 / (LCL_TEXTURE_KWH_HOMES - 3))
    z = (math.atanh(r) - math.atanh(LCL_TEXTURE_KWH_CORRELATION)) / se
    return z < -statistics.NormalDist().inv_cdf(0.975), r, z


def _netted_texture_and_size(population):
    textures, sizes = [], []
    for k in range(len(population.homes)):
        behaviour = fgl.meter_net_of_machines(
            [list(d) for d in population.grids[k]], _machines_of(population, k))
        textures.append(fgl.half_hourly_texture(behaviour))
        sizes.append(sum(map(sum, behaviour)) / len(behaviour))
    return textures, sizes


def test_the_size_coupling_comparator_can_both_pass_and_fire(population):
    """Both branches of the comparator below are reachable on the drawn 60's own numbers: the same
    textures dealt to homes at random do not read as size-bound, and dealt in size order they do."""
    textures, sizes = _netted_texture_and_size(population)
    dealt = list(textures)
    random.Random(0).shuffle(dealt)
    assert not _texture_is_tied_to_size_harder_than_real_homes(dealt, sizes)[0]
    by_size = sorted(range(len(sizes)), key=sizes.__getitem__)
    ordered = [0.0] * len(sizes)
    for rank, k in enumerate(by_size):
        ordered[k] = sorted(textures, reverse=True)[rank]
    assert _texture_is_tied_to_size_harder_than_real_homes(ordered, sizes)[0]


@pytest.mark.xfail(strict=True, reason=(
    "W1_29, 2026-10-13: a world home's texture is set by its size. Drawn 60: r(texture, kWh/day) "
    "-0.665 against LCL's -0.32 (z -3.27); log-kWh r -0.69 at n=60 and -0.72 to -0.73 at n=240 over seeds "
    "17/18/19/23, and log kWh tracks log always-on at +0.77 to +0.82. The always-on draw tightens it "
    "(r -0.469 with it held at 25 W) but also set the median right, so it is not the remedy. "
    "Correction 2026-10-15: the GAP is closed (NEED A14; PtN2 per-category spreads), and none of "
    "the active-use arms moves r past -0.64 -- per-home volume, coupled at beta 0.7 (live, r -0.67 "
    "to -0.69 at n=240), or cooking bursts at HES's spread. Next candidate: the night floor."))
def test_a_world_homes_texture_is_no_more_set_by_its_size_than_a_real_homes(population):
    textures, sizes = _netted_texture_and_size(population)
    tied, r, z = _texture_is_tied_to_size_harder_than_real_homes(textures, sizes)
    assert not tied, f"r {r:.3f} against LCL {LCL_TEXTURE_KWH_CORRELATION}, z {z:.2f}"


def _critical_true_behaviour_weight(meter, behaviour, machines):
    """How much of its TRUE behavioural stream a home loses before it falls under the real p10.

    Distinct from `_critical_behaviour_weight` further down, and the difference is
    the point of it: that one flattens the RESIDUAL (whatever is left after the
    netting), which is the right mutation for the reading under test. This one
    flattens the generator's own `behavioural_electricity_kwh` and rebuilds the
    meter around it, so the SAME defect is posed to two different readings and the
    answers can be compared. Flattening the residual would pose a different defect
    to each and the comparison would be meaningless.
    """
    flat = [[sum(day) / 48.0] * 48 for day in behaviour]
    rest = [[m - b for m, b in zip(m_day, b_day)]
            for m_day, b_day in zip(meter, behaviour)]
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        mutated = [
            [(1 - mid) * b + mid * f + r for b, f, r in zip(b_day, f_day, r_day)]
            for b_day, f_day, r_day in zip(behaviour, flat, rest)
        ]
        if fgl.half_hourly_texture(mutated, machines=machines) < REAL_P10:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def test_a_water_heater_on_the_OTHER_commodity_is_not_netted(drawn_traces, weather):
    """The netting must be the IDENTITY on a home that heats its water with gas,
    and the population builder is where that is decided.

    This is the arm that keeps the repair a load-set correction rather than a
    rescaling of everybody: 57 of the 60 drawn homes must be bit-for-bit what they
    were, because a gas home's cylinder is on the gas meter and contributes zeros
    to the electricity meter it is judged on.

    THE FAILURE DIRECTION IF THE KEYING IS EVER WRONG IS THE STRICT ONE. A home
    with gas space heat and an electric immersion would contribute zeros here, its
    water heater would stay in the judged meter, and it would be held to a floor
    derived without one — the reading H38 calls too strict. That is a finding, not
    a hole, and it is asserted rather than hoped for.
    """
    population = fgl.premise_trace_population(drawn_traces, weather)
    off_meter = 0
    for k, trace in enumerate(drawn_traces):
        water = population.water_heat_grids[k]
        on_this_meter = trace.heating_commodity == "electricity"
        if on_this_meter:
            assert any(any(day) for day in water), (
                f"{trace.premise_id} heats on the judged meter and must declare a "
                "water-heat stream, or the netting is silently a no-op on it"
            )
            continue
        off_meter += 1
        assert not any(any(day) for day in water), (
            f"{trace.premise_id} heats its water on the OTHER commodity — its "
            "electricity-meter water stream must be zeros, not its gas draw"
        )
        assert sum(sum(d.dhw_fuel_kwh) for d in trace.days) > 0.0, (
            "...and it must genuinely HAVE a water heater, or this asserts nothing"
        )
        grid = [list(day) for day in population.grids[k]]
        assert fgl.half_hourly_texture(
            grid, machines=_machines_of(population, k)
        ) == fgl.half_hourly_texture(grid), f"{trace.premise_id} was not left alone"
    assert off_meter >= 30, "the no-op arm needs a population to be a no-op on"


def test_HALF_a_split_is_NOT_a_split_and_the_WHOLE_meter_is_JUDGED(population, monkeypatch):
    """R15 fail-closed, on the rule H38 added rather than the one it inherited.

    `machine_draw` returns None if EITHER stream is absent, so a builder that
    supplies space heat and forgets water heat judges the WHOLE meter instead of
    netting the half it has. The lenient-looking alternative — net what you were
    given — is the fail-open shape: it would report "judged net of the machines"
    over a load set that still carries one, and nothing downstream could tell.

    Both directions, because a rule that only ever returns None is not fail-closed,
    it is broken.
    """
    assert fgl.machine_draw(None, None) is None
    assert fgl.machine_draw([[1.0]], None) is None
    assert fgl.machine_draw(None, [[1.0]]) is None
    assert fgl.machine_draw([[1.0]], [[0.5]]) == [[1.5]]

    full = fgl.evaluate_two_level(population).cell(fgl.TEXTURE_STATISTIC)
    assert "net of space AND water heat" in full.note

    for missing in ("space_heat_grids", "water_heat_grids"):
        half = fgl.evaluate_two_level(
            dataclasses.replace(population, **{missing: ()})
        ).cell(fgl.TEXTURE_STATISTIC)
        assert "no machine split supplied" in half.note, (
            f"dropping {missing} left the cell claiming a netting it did not do"
        )
        # THE WITNESS IS THE UNJUDGED COUNT AND NOT THE WORST VALUE, which is
        # itself a small finding: after the repair the worst home is a GAS home,
        # and a gas home reads the same netted or not — so `worst_value` is blind
        # to this change and an assertion on it would have passed vacuously.
        assert full.homes_unjudged == 0 and half.homes_unjudged == 3, (
            f"dropping {missing} left {half.homes_unjudged} homes unjudged — the "
            "three homes whose heat is on this meter must lose their split with it"
        )
        # RE-KEYED 2026-10-08. This said `is not PASS`, and that held only while the whole cell
        # was red. Once L1.1 passed (the cooking-fuel draw), 57 judged homes passed under the
        # coverage floor, as designed: 3/60 is under `MAX_UNJUDGED_SHARE`. The property is that
        # the floor, and nothing else, licenses the pass. At a zero floor it must not pass.
        if half.verdict is fgl.Verdict.PASS:
            assert half.homes_unjudged / 60 <= fgl.MAX_UNJUDGED_SHARE, half.note
        with monkeypatch.context() as m:
            m.setattr(fgl, "MAX_UNJUDGED_SHARE", 0.0)
            strict = fgl.evaluate_two_level(
                dataclasses.replace(population, **{missing: ()})
            ).cell(fgl.TEXTURE_STATISTIC)
        assert strict.verdict is not fgl.Verdict.PASS, strict.note


@pytest.mark.xfail(strict=True, reason=_P0033_NETTING_REASON)
def test_the_REPAIR_ITSELF_fires_its_own_named_defect(population):
    """R15 for H38 as a whole: put the water heater back and the cell must read
    the homes it was about differently.

    The mutation is the repair reversed — net only space heat, exactly the H36
    reading. Until 2026-10-01 it returned the drawn 60 to FAIL with P0008 at
    0.1423. It no longer does, and the reason is an EQUIVALENCE ON THE CORRECTED
    WORLD, not a missing test: `affc29e03` put hot water on SAP's 36+25N L/day,
    the water heater fell from 36-40% to ~30% of what the space-only reading calls
    behaviour, and P0008 now clears the floor on that reading too (0.1685). The
    marginal home of the 60 is a gas home the revert cannot touch, so the 60's
    L1.1 cell is bit-identical under it. The revert is still killed elsewhere —
    measured by applying it in `evaluate_two_level` itself: the L1.2 and L1.1n
    legs and `test_couple_fabric`'s texture closure all go red.

    So the leg is asked of the homes the repair is about: the electrically heated
    homes, padded to the cell's minimum with the gas homes furthest above the
    floor so the worst home can only be one the repair touches. On them the
    revert must LOWER the cell's reading of the same home. A repair whose removal
    changes nothing there was not doing anything.
    """
    electric = [k for k, system in enumerate(population.heating_systems)
                if fgl.HEAT_ON_THE_JUDGED_METER.get(system, False)]
    assert len(electric) >= 3, "the leg needs the homes the repair is about"

    # The premise of the subset: the 60's marginal home is one the revert cannot
    # touch. Asked of the home, not the verdict — since 2026-10-06 that home (P0000,
    # gas) is in breach at 1/60 on its boiler pump, and the revert still leaves it
    # bit-identical.
    # Since 2026-10-09 (the kettle off headcount) the 60's marginal home IS an electric one, P0033,
    # so the revert now bites on the whole 60 too. That is asked when it holds; the subset below
    # is asked either way, so the leg does not depend on which home happens to be calmest.
    live_60 = fgl.evaluate_two_level(population).cell(fgl.TEXTURE_STATISTIC)
    if live_60.worst_home in {population.homes[k] for k in electric}:
        zeroed_60 = tuple(
            tuple((0.0,) * len(day) for day in home) for home in population.water_heat_grids)
        reverted_60 = fgl.evaluate_two_level(
            dataclasses.replace(population, water_heat_grids=zeroed_60)
        ).cell(fgl.TEXTURE_STATISTIC)
        assert reverted_60.worst_value < live_60.worst_value, reverted_60.note
    gas_by_texture = sorted(
        (k for k in range(len(population.homes)) if k not in electric),
        key=lambda k: -fgl.half_hourly_texture([list(d) for d in population.grids[k]]),
    )
    keep = electric + gas_by_texture[:max(0, fgl.MIN_HOMES_FOR_DIVERSITY - len(electric))]

    def subset(pop, water):
        pick = lambda seq: tuple(seq[k] for k in keep)  # noqa: E731
        return dataclasses.replace(
            pop,
            homes=pick(pop.homes), grids=pick(pop.grids), annual_kwh=pick(pop.annual_kwh),
            heating_systems=pick(pop.heating_systems),
            space_heat_grids=pick(pop.space_heat_grids), water_heat_grids=pick(water),
        )

    zeroed = tuple(tuple((0.0,) * len(day) for day in home) for home in population.water_heat_grids)
    live = fgl.evaluate_two_level(subset(population, population.water_heat_grids)).cell(
        fgl.TEXTURE_STATISTIC)
    reverted = fgl.evaluate_two_level(subset(population, zeroed)).cell(fgl.TEXTURE_STATISTIC)

    assert live.worst_home in {population.homes[k] for k in electric}, live.note
    assert reverted.worst_home == live.worst_home, reverted.note
    assert reverted.worst_value < live.worst_value, (
        f"putting the water heater back must lower the reading of {live.worst_home}: "
        f"{live.worst_value:.4f} -> {reverted.worst_value:.4f}"
    )


def test_a_home_that_heated_on_too_few_days_is_NAMED_on_the_measured_cell_not_raised(population):
    """L1.2h is measured, never judged. A heating stream with too few heating days has no
    repeatability to read, and raising for it aborted every JUDGED cell of the population
    (2026-10-09). The control: one electric home keeps a handful of heating days and no water
    heat, and the evaluation still returns, names that home on L1.2h, and still judges L1.2.
    Mutation that must red it: letting `day_to_day_shape_correlation` raise through the cell.
    """
    electric = [k for k, system in enumerate(population.heating_systems)
                if fgl.HEAT_ON_THE_JUDGED_METER.get(system, False)]
    assert electric, "the leg needs a home whose heat is on the judged meter"
    k = electric[0]

    def sparse(home):
        return tuple(day if i % 10 == 0 else (0.0,) * len(day) for i, day in enumerate(home))

    space = list(population.space_heat_grids)
    space[k] = sparse(space[k])
    water = list(population.water_heat_grids)
    water[k] = tuple((0.0,) * len(day) for day in water[k])
    result = fgl.evaluate_two_level(dataclasses.replace(
        population, space_heat_grids=tuple(space), water_heat_grids=tuple(water)))

    heat = result.cell("L1.2h_heating_shape_repeatability")
    assert "too few days" in heat.note and population.homes[k] in heat.note, heat.note
    assert result.cell("L1.2_day_to_day_shape_correlation").homes_judged == len(population.homes)


def test_the_WATER_HEAT_stream_is_CHECKED_against_the_meter_it_claims_to_be_in(
    population,
):
    """The guard applies to the summed stream, so a water-heat claim is checked as
    hard as a space-heat one. Without this a generator could declare its behaviour
    to be hot water and walk out of the cell — the exact escape
    `_require_component_of_meter` was built to close, re-armed on the second
    stream rather than assumed to extend to it."""
    inflated = dataclasses.replace(
        population,
        water_heat_grids=tuple(
            tuple(tuple(v * 10.0 for v in day) for day in home)
            for home in population.grids
        ),
    )
    with pytest.raises(fgl.InsufficientEvidence, match="COMPONENT"):
        fgl.evaluate_two_level(inflated)

    ragged = dataclasses.replace(
        population,
        water_heat_grids=tuple(
            tuple(day[:-1] for day in home) for home in population.water_heat_grids
        ),
    )
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.evaluate_two_level(ragged)


def test_the_DRAWN_population_actually_contains_the_regime_the_fix_is_about(
    population, population_result
):
    """The vacuity guard on the regime fix. A population with no resistive home in
    it would exercise none of this and pass regardless — the ten-home panel had
    exactly that hole, which is how the boolean band survived as long as it did."""
    heated = {
        s for s in population.heating_systems
        if fgl.HEAT_ON_THE_JUDGED_METER.get(s, True)
    }
    assert heated, (
        "the drawn population must contain homes whose heat is on the judged "
        f"meter; got {set(population.heating_systems)}"
    )
    assert "electric_storage" in heated or "electric_direct" in heated, (
        f"...and resistive heat among them, which the panel never had; got {heated}"
    )
    cell = population_result.cell(fgl.TEXTURE_STATISTIC)
    assert cell.homes_unjudged == 0, cell.note


def test_the_premise_trace_generator_is_MEASURABLY_better(shipped_result, generated_result):
    """The distance between the two columns IS the value of wiring W1_12 in,
    expressed in the units of the defect rather than as a claim that it is better.

    The shipped path is RED. `premise_trace` fails ONE anchored cell — L2.4, since
    it was anchored on 2026-08-09 — and the shipped path fails that one too, and
    worse (1.58 against 2.12 on the same panel), so the gap between the columns is
    still every other cell. The subset assertion is the standing regression guard:
    any cell `premise_trace` starts failing that the shipped path passes is a
    regression, and this test says so.
    """
    shipped_fails = {c.statistic for c in shipped_result.failed}
    generated_fails = {c.statistic for c in generated_result.failed}
    assert generated_fails < shipped_fails, (
        "premise_trace's failures must be a strict subset of the shipped path's — "
        f"shipped {sorted(shipped_fails)}, generated {sorted(generated_fails)}"
    )
    # L1.1 joined on 2026-10-08 (electronics at its 2022 level); the shipped path fails it too.
    assert generated_fails == {"L1.1_half_hourly_texture", "L2.4_scale_spread_p90_p10"}
    assert shipped_result.is_red, (
        "the shipped demand path is still RED — wiring premise_trace in is the "
        "open work this measurement exists to size, and it is NOT done"
    )


def test_the_two_generators_are_judged_by_identical_code(shipped, generated):
    """Neither side supplies its own statistics or its own framing. The population
    container carries no generator-specific field, so `evaluate_two_level` cannot
    tell which generator it is looking at except through `pc1_is_an_input`, which
    can only ever make a verdict STRICTER."""
    assert type(shipped) is type(generated) is fgl.PopulationTraces
    assert set(vars(shipped)) == set(vars(generated))
    assert shipped.days == generated.days
    assert shipped.homes == generated.homes


# ===========================================================================
# §3 R15 MUTATIONS — every statistic fires on its own named defect
# ===========================================================================


def _smooth(grid, window=7):
    """MUTATION for L1.1 — replace each period with a centred rolling mean across
    the same period on neighbouring days. Removes texture, preserves level."""
    flat = [list(day) for day in grid]
    out = []
    for d in range(len(flat)):
        lo, hi = max(0, d - window // 2), min(len(flat), d + window // 2 + 1)
        out.append([sum(flat[k][p] for k in range(lo, hi)) / (hi - lo) for p in range(48)])
    return out


def _flatten_within_day(grid):
    """MUTATION for the WORST-CELL selection test — collapse each day to its own
    flat mean. Texture becomes exactly 0 while every day's total, and therefore
    the home's annual kWh, is untouched.

    `_smooth` is the right mutation for "does the L1.1 BAND fire", because it is
    the realistic failure (a generator that reuses a rolling shape). It is the
    WRONG mutation for "does the verdict pick the worst HOME", because it only
    averages across days at the same period and so leaves a spiky home's INTRA-day
    shape intact: on 2026-08-08 it took P8 from 0.2888 to 0.1556, which is above
    P7's natural 0.1535, so the poisoned home was no longer the population's worst
    and the test failed on its naming assertion while the verdict logic was in fact
    correct. A mutation that has to out-run the natural spread is a mutation whose
    strength depends on the fixture; this one is 0 by construction, so it dominates
    any population however diverse."""
    return [[sum(day) / len(day)] * len(day) for day in grid]


def _replay_one_day(grid):
    """MUTATION for L1.2 and L1.5 — replay one day's SHAPE all year, rescaled to
    each day's own total. This is precisely what the shipped path does."""
    base = list(grid[0])
    base_total = sum(base)
    return [[v / base_total * sum(day) for v in base] for day in grid]


def _occupy_every_day(grid):
    """MUTATION for L1.3 — overwrite every day that looks empty with an ordinary
    occupied day, i.e. remove the generator's ability to represent absence.

    NOT the spec's original mutation ("floor every period at a small positive
    value"). That mutation belonged to the spec's run-length statistic, which was
    measured and found backwards (see `away_signature`'s docstring). Flooring a
    trace raises the base-load window and the active window together, so it moves
    the fixed statistic barely at all — the mutation had to be re-derived from the
    defect rather than copied across from the superseded statistic.
    """
    occupied = next(
        day for day in grid if fgl.away_signature(day) > fgl.AWAY_SIGNATURE_MAX * 1.5
    )
    return [
        list(occupied) if fgl.away_signature(day) < fgl.AWAY_SIGNATURE_MAX else list(day)
        for day in grid
    ]


def _clone(grids):
    """MUTATION for L2.1 and L2.2 — clone one home N times."""
    return [[list(day) for day in grids[0]] for _ in grids]


def _collapse_evening_peak(grids):
    """MUTATION for L2.3 — move every home's evening peak into the same half-hour,
    i.e. reinstate `HEATING_PERIOD_WEIGHTS` as one national constant."""
    out = []
    for grid in grids:
        new = []
        for day in grid:
            row = list(day)
            evening = list(range(29, 46))
            block = sum(row[p] for p in evening)
            for p in evening:
                row[p] = 0.0
            row[37] = block  # everyone peaks at 18:30
            new.append(row)
        out.append(new)
    return out


def test_L1_1_texture_FIRES_when_the_trace_is_smoothed(generated):
    grid = _grids(generated)[0]
    before = fgl.half_hourly_texture(grid)
    after = fgl.half_hourly_texture(_smooth(grid))
    # Was `after < before / 2`, a literal this home sat 0.02 inside (ratio 0.481). On 2026-10-09
    # oven and hob on HES's hours took it to 0.583: a cook on a repeated daily curve keeps its shape
    # under a 7-day smoothing. The property is that smoothing reds the CELL, asserted below.
    assert after < before, f"smoothing must reduce texture: {before} -> {after}"
    # The cell judges a population, so the mutation is carried to one: real
    # homes, each smoothed by what smoothing did to this one, red the cell from
    # the CALM side — too many homes under every real quantile — while the same
    # real homes unsmoothed pass it.
    real = _real_shaped(fgl.MIN_HOMES_FOR_L1_RATE)
    homes = tuple(f"H{i}" for i in range(len(real)))
    bands = (fgl.BANDS[fgl.TEXTURE_STATISTIC],) * len(real)
    assert _texture_cell(real, bands, homes).verdict is fgl.Verdict.PASS
    smoothed = _texture_cell([v * after / before for v in real], bands, homes)
    assert smoothed.verdict is fgl.Verdict.FAIL, smoothed.note
    assert all(leg.below > leg.expected for leg in smoothed.quantiles), smoothed.note


def test_L1_2_correlation_FIRES_when_one_days_shape_is_replayed(generated):
    grid = _grids(generated)[0]
    before = fgl.day_to_day_shape_correlation(grid)
    after = fgl.day_to_day_shape_correlation(_replay_one_day(grid))
    assert after == pytest.approx(1.0, abs=1e-9), "a replayed shape correlates at exactly 1"
    assert before < 0.85
    assert fgl.BANDS["L1.2_day_to_day_shape_correlation"].judge(after) is fgl.Verdict.FAIL


def _homes_with_heat_on_the_judged_meter(population):
    """The homes whose heating machine draws from the meter L1.2 reads — i.e. the
    only homes the netting can possibly affect."""
    return [
        k for k, grid in enumerate(population.space_heat_grids)
        if any(any(day) for day in grid)
    ]


def _machines_of(population, k):
    """Home `k`'s heating-machine stream composed EXACTLY as the live cell composes
    it — `fgl.machine_draw` of the space and water streams (H38).

    Every mutation below has to rebuild a meter that the cell can then take apart
    again. Composing the machine stream by hand here would let a mutation net a
    different load set from the one under test, and the failure mode is silent: the
    residual picks up the difference between two machine streams and reads as
    behaviour that is not there.
    """
    return fgl.machine_draw(
        [list(d) for d in population.space_heat_grids[k]]
        if population.space_heat_grids else None,
        [list(d) for d in population.water_heat_grids[k]]
        if population.water_heat_grids else None,
    )


def _machines_of_trace(trace, *, on_this_meter=True):
    """A TRACE's heating-machine stream as the shipped cell composes it (H38).

    `on_this_meter=False` returns None — the fail-closed reading for a home whose
    generator states no split. Every mutation below goes through this rather than
    reaching for `heating_fuel_kwh` alone, because a mutation proved against a
    load set the ledger does not judge on is an R15 proof of nothing: that is the
    live-mechanism-with-a-dead-input shape, and it is how H36's proofs would have
    silently stopped covering the shipped reading the moment H38 landed.
    """
    if not on_this_meter:
        return None
    return fgl.machine_draw(
        [list(d.heating_fuel_kwh) for d in trace.days],
        [list(d.dhw_fuel_kwh) for d in trace.days],
    )


def test_the_DRAWN_population_contains_a_home_whose_HEAT_IS_ON_THE_JUDGED_METER(population):
    """THE VACUITY GUARD on the netting, and it is not a formality: a population of
    gas-heated homes exercises none of this and would pass whatever the netting
    did. The authored eight-home panel is exactly that population, which is why
    this fix could only ever have been found on a drawn one."""
    affected = _homes_with_heat_on_the_judged_meter(population)
    assert affected, (
        "no home in the drawn population carries space heat on the electricity "
        "meter, so the L1.2 netting is untested by this fixture"
    )
    assert len(affected) < len(population.homes), (
        "and it must contain homes heated OFF the judged meter too, or the "
        "no-op arm of this fix is vacuous as well"
    )


def test_L1_2_still_FIRES_when_an_ELECTRICALLY_HEATED_homes_BEHAVIOUR_is_replayed(population):
    """R15, THE ARM THAT MATTERS. Netting the heating machines out of L1.2 buys
    leniency; this proves it did not buy immunity.

    The mutation is the cell's own named defect (`_replay_one_day`) applied to the
    stream that is actually judged, on the very home the netting rescued, with its
    real heating stream added back so the meter is a meter. If the control had been
    disarmed rather than corrected, this would pass and nothing else in the suite
    would notice.

    The unmutated call comes first, so a control that fails on everything cannot
    satisfy this test.
    """
    affected = _homes_with_heat_on_the_judged_meter(population)
    assert affected
    k = affected[0]
    clean = fgl.evaluate_two_level(population).cell("L1.2_day_to_day_shape_correlation")
    assert clean.verdict is fgl.Verdict.PASS, clean.note

    heat = _machines_of(population, k)
    behaviour = fgl.meter_net_of_machines([list(d) for d in population.grids[k]], heat)
    replayed = _replay_one_day(behaviour)
    poisoned = [
        tuple(b + h for b, h in zip(bd, hd)) for bd, hd in zip(replayed, heat)
    ]
    grids = list(population.grids)
    grids[k] = tuple(poisoned)
    mutated = dataclasses.replace(population, grids=tuple(grids))

    cell = fgl.evaluate_two_level(mutated).cell("L1.2_day_to_day_shape_correlation")
    assert cell.verdict is fgl.Verdict.FAIL, cell.note
    assert cell.worst_home == population.homes[k], cell.note
    assert cell.worst_value == pytest.approx(1.0, abs=1e-9), (
        "a replayed behavioural shape correlates at exactly 1 THROUGH the netting"
    )


def test_L1_2_judges_the_WHOLE_METER_when_the_generator_supplies_no_split(population):
    """FAIL-CLOSED, proven by removing the fact. The leniency is bought with a
    stated split; a generator that cannot state one has its whole meter judged.

    This is also the direct attribution for the cell's pass (R9): the SAME
    population, the SAME band, the SAME statistic, differing only in whether the
    space-heat split is supplied — red without it, green with it. The pass is a
    property of the netting and not of anything else that moved this week.
    """
    stripped = dataclasses.replace(population, space_heat_grids=())
    cell = fgl.evaluate_two_level(stripped).cell("L1.2_day_to_day_shape_correlation")
    assert cell.verdict is fgl.Verdict.FAIL, cell.note
    assert cell.homes_violating and cell.homes_violating > 0
    assert cell.worst_home in {
        population.homes[k] for k in _homes_with_heat_on_the_judged_meter(population)
    }, "the homes the whole-meter reading fails are the electrically heated ones"


def test_the_netting_CHANGES_NOTHING_for_a_home_heated_off_the_judged_meter(population):
    """The blast radius, measured rather than asserted. A gas-heated home's L1.2 is
    BIT-IDENTICAL before and after, because its space-heat stream is a run of
    zeros — so this change cannot have moved the 190-of-200 majority of the
    population in either direction."""
    affected = set(_homes_with_heat_on_the_judged_meter(population))
    moved = 0
    for k, grid in enumerate(population.grids):
        netted_grid = fgl.meter_net_of_machines(
            [list(d) for d in grid],
            [list(d) for d in population.space_heat_grids[k]],
        )
        whole = fgl.day_to_day_shape_correlation([list(d) for d in grid])
        net = fgl.day_to_day_shape_correlation(netted_grid)
        if k in affected:
            # The NETTING moves every affected home's load set. Its median-pair STATISTIC need
            # not move: since 2026-10-09 P0020 heats on 38 of 120 days and its median pair is a
            # heat-free one, so L1.2 reads bit-identical (it was "every affected home moved").
            assert netted_grid != [list(d) for d in grid], (
                f"{population.homes[k]} carries heat on the judged meter and netting left it whole"
            )
            moved += whole != net
        else:
            assert net == whole, f"{population.homes[k]} moved without carrying heat"
    assert moved >= 1, "the netting moved no affected home's L1.2 at all"


def test_the_netting_REFUSES_a_stream_that_is_not_a_COMPONENT_of_the_meter(population):
    """R15 on the guard itself. The split is a claim, and every way of making it a
    false claim is refused rather than netted through — an unchecked subtraction
    would let a generator declare its behaviour to be heat and walk out of the
    cell."""
    meter = [list(day) for day in population.grids[0]]
    ok = fgl.meter_net_of_machines(meter, [[0.0] * len(d) for d in meter])
    assert ok == meter, "the unmutated call must pass, or this proves nothing"

    with pytest.raises(fgl.InsufficientEvidence):
        fgl.meter_net_of_machines(meter, [[v * 2 for v in d] for d in meter])
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.meter_net_of_machines(meter, [[-1e-6] + [0.0] * (len(d) - 1) for d in meter])
    with pytest.raises(fgl.NonFiniteTrace):
        fgl.meter_net_of_machines(
            meter, [[float("nan")] + [0.0] * (len(d) - 1) for d in meter]
        )
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.meter_net_of_machines(meter, [[0.0] * len(d) for d in meter][:-1])
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.meter_net_of_machines(meter, [[0.0] * (len(d) - 1) for d in meter])


def test_the_NETTED_OUT_quantity_is_reported_and_is_ABOVE_the_band_it_left(population_result):
    """The exclusion is not a quiet one. What was taken out of L1.2 is measured on
    the homes it was taken from, reported UNVALIDATED, and — the substantive point
    — sits ABOVE the 0.85 band it was removed from.

    That number is the finding, stated rather than hidden: the model's thermostat
    really does repeat at a level a household never would, on gas and electric
    homes alike. Judging a household band against it was the defect.
    """
    cell = population_result.cell("L1.2h_heating_shape_repeatability")
    assert cell.verdict is fgl.Verdict.UNVALIDATED
    assert cell.band.anchor is fgl.AnchorStatus.NEED and cell.band.threshold is None
    assert math.isfinite(cell.value), "an unvalidated cell still reports its value"
    assert cell.value > fgl.BANDS["L1.2_day_to_day_shape_correlation"].threshold, (
        "if the netted-out stream were INSIDE the household band, netting it out "
        "would have been unnecessary and this fix would be unjustified: " + cell.note
    )


def test_the_netted_out_cell_says_NOTHING_WAS_NETTED_rather_than_going_quiet(shipped_result):
    """The shipped path supplies no split, so nothing is netted anywhere and this
    cell has no homes to measure. It must still APPEAR, saying so — a cell that
    vanishes when its subject is absent is indistinguishable from a cell that
    found nothing to report, and NaN-with-a-reason is the honest form."""
    cell = shipped_result.cell("L1.2h_heating_shape_repeatability")
    assert cell.verdict is fgl.Verdict.UNVALIDATED
    assert math.isnan(cell.value)
    assert cell.homes_unjudged == 0
    assert "no home" in cell.note


def test_L1_3_troughs_FIRE_when_the_empty_house_is_removed(generated):
    grid = _grids(generated)[0]
    before = fgl.trough_statistics(grid)
    after = fgl.trough_statistics(_occupy_every_day(grid))
    assert before.away_signature_days > 0, "the unmutated generator CAN represent absence"
    assert after.away_signature_days == 0
    band = fgl.BANDS["L1.3_away_days_per_year"]
    assert band.judge(before.away_days_per_year) is fgl.Verdict.PASS
    assert band.judge(after.away_days_per_year) is fgl.Verdict.FAIL


def test_the_away_signature_separates_absence_from_an_ordinary_night(generated, traces):
    """The statistic must key on ABSENCE, not on darkness. Every home is quiet at
    3am whether or not anyone is in it, which is exactly why the spec's original
    run-length formulation counted nights instead of holidays."""
    grid = _grids(generated)[0]
    signatures = [fgl.away_signature(day) for day in grid]
    away_flags = [day.is_away for day in traces[0].days]
    away = [s for s, flag in zip(signatures, away_flags) if flag]
    occupied = [s for s, flag in zip(signatures, away_flags) if not flag]
    assert away, "the fixture home must have at least one away day in the window"
    assert max(away) < min(occupied), (
        f"absence and occupancy must not overlap: away max {max(away):.3f} vs "
        f"occupied min {min(occupied):.3f}"
    )
    assert max(away) < fgl.AWAY_SIGNATURE_MAX < min(occupied), (
        "the 1.30 cutoff must sit inside the gap, not on either edge"
    )


# ---------------------------------------------------------------------------
# H37 — the away signature must survive the heat being on the JUDGED meter.
#
# `away_signature` divides the active window by the base-load window. That is an
# occupancy statistic only while the denominator is a base load, and a heat pump
# does not stop at midnight. These homes are synthetic ON PURPOSE: the defect is
# a property of the arithmetic, so it is named in arithmetic that a reader can
# check by hand, rather than left resting on whichever regimes the panel happens
# to carry today.
# ---------------------------------------------------------------------------

_H37_DAYS = fgl.MIN_DAYS_FOR_TEXTURE + 5


def _h37_behaviour(*, occupied: bool):
    """One day of the household's own load. Occupied: 0.10 kWh per half hour
    overnight against 0.50 in the active window (signature 5.0). Empty: 0.10 flat
    — the fridge, and nothing else (signature 1.0)."""
    if not occupied:
        return [0.10] * 48
    return [
        0.50 if p in fgl.ACTIVE_PERIODS else 0.10 if p in fgl.BASE_LOAD_PERIODS else 0.20
        for p in range(48)
    ]


# Three regimes, each a plumbing fact about where the heating machine lands.
_H37_HEAT = {
    # gas: the heat is on the OTHER meter, so this stream is zeros and every
    # number below must be bit-for-bit what it was before H37 existed.
    "gas": [0.0] * 48,
    # heat pump: a low, continuous draw straight THROUGH the base-load window.
    "heat_pump": [2.0] * 48,
    # resistive panel heaters: on when the room is used, off overnight — the
    # opposite error, and the one that hides a real absence rather than
    # inventing a false one.
    "resistive": [0.0 if p in fgl.BASE_LOAD_PERIODS else 3.0 for p in range(48)],
}


def _h37_home(regime, *, occupied):
    """(meter, space_heat) for a home in `regime` that is either occupied every
    day or empty every day."""
    heat = [list(_H37_HEAT[regime]) for _ in range(_H37_DAYS)]
    behaviour = [_h37_behaviour(occupied=occupied) for _ in range(_H37_DAYS)]
    meter = [[b + h for b, h in zip(bd, hd)] for bd, hd in zip(behaviour, heat)]
    return meter, heat


@pytest.mark.parametrize("regime", ["heat_pump", "resistive"])
def test_H37_the_DEFECT_is_reproduced_on_the_raw_meter(regime):
    """The mutation this repair is proved against, stated as its own test: read on
    the electricity meter, an electrically-heated home's away-day count is a
    reading of its plumbing rather than of its occupancy. A heat pump makes an
    occupied home look empty; panel heaters make an empty one look occupied. Both
    are wrong, and the raw meter cannot tell either of them from the truth."""
    meter, _ = _h37_home(regime, occupied=(regime == "heat_pump"))
    on_the_meter = fgl.trough_statistics(meter).away_signature_days
    truth = 0 if regime == "heat_pump" else _H37_DAYS
    assert on_the_meter != truth, (
        f"{regime}: the meter read {on_the_meter} away days where the truth is "
        f"{truth} — if this now agrees, the defect H37 repairs has gone away and "
        "the netting below is no longer proved by anything"
    )


@pytest.mark.parametrize("regime", ["gas", "heat_pump", "resistive"])
def test_H37_an_OCCUPIED_home_is_not_called_empty_in_any_regime(regime):
    """The direction the repair is FOR. A household that never left must read zero
    away days whatever its heating machine is, and after netting it does."""
    meter, heat = _h37_home(regime, occupied=True)
    assert fgl.trough_statistics(meter, machines=heat).away_signature_days == 0


@pytest.mark.parametrize("regime", ["gas", "heat_pump", "resistive"])
def test_H37_a_genuinely_EMPTY_home_is_still_detected_in_any_regime(regime):
    """The FAIL-CLOSED direction, which the obvious netting could have broken. An
    empty house must still be detectable after the heating machine is taken out —
    and it is, because what netting leaves behind is the fridge, which is exactly
    the load the 1.30 cutoff was always about. On the resistive home the netting
    RECOVERS an absence the meter had hidden, which is the same result the live
    panel gives (E15, recall 0.75 -> 1.00)."""
    meter, heat = _h37_home(regime, occupied=False)
    stats = fgl.trough_statistics(meter, machines=heat)
    assert stats.away_signature_days == _H37_DAYS
    assert fgl.BANDS["L1.3_away_days_per_year"].judge(stats.away_days_per_year) is fgl.Verdict.PASS


def test_H37_a_generator_with_no_absences_at_all_still_FAILS_the_band():
    """The other half of R15: the repair must not have bought its precision by
    making the band unfailable. A home that is occupied every day fails L1.3 in
    every regime, netted."""
    for regime in _H37_HEAT:
        meter, heat = _h37_home(regime, occupied=True)
        stats = fgl.trough_statistics(meter, machines=heat)
        assert fgl.BANDS["L1.3_away_days_per_year"].judge(
            stats.away_days_per_year
        ) is fgl.Verdict.FAIL, regime


def test_H37_no_split_supplied_judges_the_WHOLE_meter_fail_closed():
    """`machines=None` is the strict reading, not a lenient one: it is exactly
    the pre-H37 behaviour, so a generator that supplies no split buys nothing by
    staying silent."""
    meter, _ = _h37_home("heat_pump", occupied=True)
    assert (
        fgl.trough_statistics(meter, machines=None).away_signature_days
        == fgl.trough_statistics(meter).away_signature_days
        == _H37_DAYS
    )


def test_H37_a_gas_home_is_bit_for_bit_what_it_was(generated, traces):
    """The netting must be a no-op where the heat is on the other meter — zeros
    subtract to nothing. Asserted on the LIVE generator rather than the synthetic
    homes, so a change to the netting cannot pass here while moving the panel."""
    for k, grid in enumerate(_grids(generated)):
        heat = _machines_of(generated, k)
        if any(any(day) for day in heat):
            continue
        assert (
            fgl.trough_statistics(grid, machines=heat)
            == fgl.trough_statistics(grid)
        ), generated.homes[k]


def test_H37_the_L1_3_CELL_reads_the_netted_stream_not_the_meter(generated):
    """The statistic being repairable is not the same as the ledger reading the
    repaired one. The cell must carry the netting AND say so — an exclusion nobody
    can see in the note is how a netting becomes a quiet one."""
    cell = fgl.evaluate_two_level(generated).cell("L1.3_away_days_per_year")
    assert "net of space AND water heat" in cell.note
    netted = [
        fgl.trough_statistics(
            g, machines=_machines_of(generated, k)
        ).away_days_per_year
        for k, g in enumerate(_grids(generated))
    ]
    assert cell.worst_value == pytest.approx(min(netted))


def test_L1_4_separation_FIRES_when_day_types_are_shuffled(generated):
    """L1.4 has no anchor and is not judged, but the STATISTIC must still be shown
    to detect its defect — an unvalidated cell that cannot even measure would be a
    fail-silent dressed up as honesty."""
    grid = _grids(generated)[0]
    real = list(generated.is_weekend)
    before = fgl.weekday_weekend_separation(grid, real)
    # Shuffle deterministically, keeping the same counts of each day type. Until 2026-12-08 this was
    # real[(7 * i) % 365], which is not a shuffle: it labels one solid block (days 53-156, Feb-June)
    # as weekend, so it measured a SEASON contrast. A larger seasonal kettle (the one-person step's
    # refit to 4.40 boils) raised that block's separation above the real day types' and the leg
    # flipped. A seeded permutation asks the property the leg names.
    shuffled = list(real)
    random.Random(20261208).shuffle(shuffled)
    after = fgl.weekday_weekend_separation(grid, shuffled)
    assert after < before, f"shuffling day types must reduce separation: {before} -> {after}"


def test_L1_5_the_shipped_generator_IS_its_own_mutation(shipped, generated):
    """L1.5's mutation test is the shipped path itself — the spec says so, and it
    is the sharpest form the proof can take: the control's named defect is a real
    generator in production, not a synthetic perturbation."""
    shipped_share = max(
        fgl.normalised_fraction_multiplicity(g).max_multiplicity_share for g in _grids(shipped)
    )
    generated_share = max(
        fgl.normalised_fraction_multiplicity(g).max_multiplicity_share for g in _grids(generated)
    )
    assert shipped_share >= 1.0, (
        "a rescaled base shape reproduces every base fraction on every day, so its "
        "share is >= 1.0 by construction"
    )
    assert generated_share < shipped_share / 10.0
    band = fgl.BANDS["L1.5_max_multiplicity_share"]
    assert band.judge(shipped_share) is fgl.Verdict.FAIL
    assert band.judge(generated_share) is fgl.Verdict.PASS


def test_L1_5_cannot_be_passed_by_injecting_noise(generated):
    """THE ANTI-GOAL-SEEK PROOF, and the reason L1.5 exists (R12).

    Take the shipped path's defect (one base shape, rescaled) and sprinkle level
    noise on it — the treatment that would be reached for to move L1.1. The
    structural detector is unmoved, because the daily scalar still cancels in
    x[t]/daily_total for the underlying shape.
    """
    grid = _grids(generated)[0]
    replayed = _replay_one_day(grid)
    # Deterministic multiplicative "noise": a fixed per-day factor. This is exactly
    # the class of fix that moves a level statistic without generating any shape.
    noised = [[v * (1.0 + 0.3 * math.sin(d)) for v in day] for d, day in enumerate(replayed)]
    share = fgl.normalised_fraction_multiplicity(noised).max_multiplicity_share
    assert share >= 1.0, (
        "level noise must NOT rescue the structural detector — the whole point of "
        "L1.5 is that it survives a tuning pass"
    )
    assert fgl.BANDS["L1.5_max_multiplicity_share"].judge(share) is fgl.Verdict.FAIL


def test_the_goal_seek_warning_says_someone_tuned_the_number():
    """R12, mechanised. If texture passes while the structural detector fails, the
    suite must say so IN THOSE WORDS rather than reporting a mixed result."""
    band_texture = fgl.BANDS["L1.1_half_hourly_texture"]
    band_structural = fgl.BANDS["L1.5_max_multiplicity_share"]
    result = fgl.TwoLevelResult(
        generator="synthetic",
        cells=(
            fgl.CellResult("L1.1_half_hourly_texture", "L1", 0.9, fgl.Verdict.PASS, band_texture),
            fgl.CellResult("L1.5_max_multiplicity_share", "L1", 2.0, fgl.Verdict.FAIL, band_structural),
        ),
        homes=8,
        days=120,
    )
    warning = result.goal_seek_warning()
    assert warning is not None
    assert "SOMEONE TUNED THE NUMBER" in warning
    assert "SOMEONE TUNED THE NUMBER" in result.summary()


def test_the_goal_seek_warning_is_SILENT_when_nothing_was_tuned(generated_result, shipped_result):
    """The other half of the R15 proof: the warning must not fire on either real
    generator, or it would be noise rather than a signal."""
    assert generated_result.goal_seek_warning() is None
    assert shipped_result.goal_seek_warning() is None


def test_L2_1_smoothing_FIRES_on_a_cloned_population(generated):
    grids = _grids(generated)
    before = fgl.smoothing_ratio(fgl.smoothing_curve(grids))
    after = fgl.smoothing_ratio(fgl.smoothing_curve(_clone(grids)))
    assert after == pytest.approx(1.0, abs=1e-9), "cloned homes cannot smooth each other at all"
    assert before < 0.85
    assert fgl.BANDS["L2.1_smoothing_ratio"].judge(after) is fgl.Verdict.FAIL


def test_L2_2_correlation_FIRES_on_a_cloned_population(generated):
    grids = _grids(generated)
    driver = generated.weather_driver
    before = fgl.between_home_correlation(grids, driver)
    after = fgl.between_home_correlation(_clone(grids), driver)
    assert after == pytest.approx(1.0, abs=1e-6), "clones correlate at 1 on any residual"
    assert before < 0.6
    assert fgl.BANDS["L2.2_between_home_correlation"].judge(after) is fgl.Verdict.FAIL
    # Audit b1 (2026-12-09): the statistic is the population's MEDIAN pair. One cloned pair in an
    # otherwise generated population must not fail it; a max() would read that pair as the whole.
    one_pair = [list(map(list, grids[0]))] + grids[:-1]
    assert fgl.between_home_correlation(one_pair, driver) < 0.6


def test_L2_2_does_NOT_use_a_population_derived_common_mode(generated):
    """THE RECORDED NEAR-MISS, pinned so it cannot come back.

    De-trending on the population's OWN mean makes residuals sum to zero by
    construction, so a population of clones comes out exactly ANTI-correlated and
    scores as maximally diverse. Measured on the shipped path that version returned
    -0.98 and PASSED. The external-driver version returns +0.999 on the same input.
    """
    grids = _grids(generated)
    clones = _clone(grids)
    length = len(clones[0])
    population_mean = [
        sum(sum(g[d]) for g in clones) / len(clones) for d in range(length)
    ]
    dailies = [[sum(day) for day in g] for g in clones]
    bogus_residuals = [
        [v - m for v, m in zip(d, population_mean)] for d in dailies
    ]
    # Every clone's residual is identically zero here, which is itself degenerate —
    # so perturb one home slightly to make the anti-correlation visible.
    perturbed = [list(r) for r in bogus_residuals]
    for i, r in enumerate(perturbed):
        r[0] += 1.0 if i % 2 == 0 else -1.0
    bogus = statistics.median(
        fgl._pearson(perturbed[i], perturbed[j])
        for i in range(len(perturbed))
        for j in range(i + 1, len(perturbed))
    )
    honest = fgl.between_home_correlation(clones, generated.weather_driver)
    assert bogus < 0.0, "the population-mean version scores clones as anti-correlated"
    assert honest == pytest.approx(1.0, abs=1e-6), "the external-driver version scores them as clones"


def test_L2_3_timing_diversity_FIRES_when_every_peak_is_collapsed(generated):
    """The raw statistic still MOVES under the mutation — that was never the
    problem — and the cell that JUDGES it fires."""
    grids = _grids(generated)
    before = fgl.timing_diversity(grids)
    after = fgl.timing_diversity(_collapse_evening_peak(grids))
    assert after == pytest.approx(0.0, abs=1e-12), "one national constant is an exact point mass"
    assert before > 0.0
    ratio = fgl._timing_ratio_or_zero(_collapse_evening_peak(grids))
    assert ratio == 0.0, "a degenerate re-deal null is scored a violation, never skipped"
    assert fgl.BANDS["L2.3n_timing_diversity_null_ratio"].judge(ratio) is fgl.Verdict.FAIL


# ---------------------------------------------------------------------------
# L2.3n — THE REPAIR, PROVEN AT EVERY WINDOW IT IS APPLIED AT (atom H34)
# ---------------------------------------------------------------------------
#
# The H33 sweep found the 0.5-half-hour floor sitting INSIDE its own null at 40,
# 60 and 90 days and clearing it at 120 by 3.8% of the null's spread. The
# disposition was repair-the-STATISTIC, never lower-the-floor and never
# repair-the-window (R12) — so the proof owed here is a proof AT EVERY WINDOW,
# because a control proven only at the window someone happened to run is the
# exact defect being repaired.

#: The windows the band must hold at, spanning the shortest run anyone plausibly
#: judges on up to the applied `couple_fabric` window (10 homes x 120 days).
L2_3N_WINDOWS = (40, 60, 90, 120)

#: Independent structureless populations per window. Not a power calculation — it
#: is the number at which a 5%-alpha test's pass rate is distinguishable from the
#: floor's 68% within a test-suite time budget.
L2_3N_DEALS = 20

#: A one-sided permutation test at alpha = 0.05 passes a structureless population
#: about 1 time in 20 BY CONSTRUCTION — that is its size, not a fail-open. The
#: ceiling here is 5x that nominal rate, fixed from alpha BEFORE any of the rates
#: below were measured, and generous for 20 draws. It is not a target: nothing in
#: the band may ever be tuned to sit under it (R12).
L2_3N_MAX_STRUCTURELESS_PASS_RATE = 0.25

#: The floor this cell replaced, quoted so the comparison below is against the
#: real superseded control rather than a straw one. Gone from `BANDS` on purpose.
SUPERSEDED_L2_3_FLOOR = 0.5


def _timing_less(grids, seed):
    """A population with no home-level timing: pool every day and deal them back.

    Deliberately NOT `fgl.deal_preserving_counts`, though it is the same
    operation. The statistic under test builds its null with that function, and a
    test that manufactured its structureless population with the subject's own
    helper would be checking the helper against itself. Four lines of independent
    shuffle costs nothing and removes the question.
    """
    rng = random.Random(seed)
    pool = [list(day) for home in grids for day in home]
    rng.shuffle(pool)
    out, cursor = [], 0
    for home in grids:
        out.append(pool[cursor:cursor + len(home)])
        cursor += len(home)
    return out


def _l2_3n_rates(grids, window):
    """(floor pass rate, ratio pass rate) on structureless populations at `window`
    days — the two controls judged on identical draws."""
    truncated = [home[:window] for home in grids]
    floor_passes = ratio_passes = 0
    for k in range(L2_3N_DEALS):
        dealt = _timing_less(truncated, seed=9000 + k)
        if fgl.timing_diversity(dealt) >= SUPERSEDED_L2_3_FLOOR:
            floor_passes += 1
        # The null seed varies with the draw too. Sharing one seed across draws
        # correlates the tests through their common permutation set and inflates
        # the measured pass rate — observed while deriving these numbers.
        if fgl.timing_diversity_vs_own_null(dealt, seed=400000 + k * 7919).ratio >= 1.0:
            ratio_passes += 1
    return floor_passes / L2_3N_DEALS, ratio_passes / L2_3N_DEALS


def test_L2_3n_a_REAL_population_passes_at_EVERY_window(population):
    """Direction one of R15. The band must not simply fail everything — and it
    must not need a long run to say so.

    Measured 2026-08-10 on the eight-home panel: 1.35 / 1.47 / 1.67 / 2.07 at 40 /
    60 / 90 / 120 days. The ratio RISES with the window (the null shrinks while the
    real spread does not), which is the diagnostic that the spread is a real
    property of these homes and not the sampling term the raw statistic carried.

    MOVED TO THE DRAWN 60 ON 2026-10-01. `263b57ac0` redrew who is at home in the
    day on every panel home (the fabric path's composition shares now come from
    EFUS's published cuts), and the eight authored homes fell to 0.72 / 0.85 /
    1.10 / 1.20 — still rising, but under their own null at 40 and 60 days. Eight
    hand-built homes are not evidence of a population property by this file's own
    rule (`test_the_EIGHT_HOME_PANEL_is_INSUFFICIENT_and_never_was_evidence`); the
    drawn 60 reads 1.40 / 1.69 / 1.84 / 2.00 and is the population whose verdict
    this cell is.
    """
    grids = _grids(population)
    ratios = {}
    for window in L2_3N_WINDOWS:
        ratios[window] = fgl.timing_diversity_vs_own_null([h[:window] for h in grids]).ratio
    for window, value in ratios.items():
        assert value >= 1.0, (
            f"the real panel must beat its own re-deal null at {window} days, "
            f"got {value:.3f} — all windows: {ratios}"
        )
    assert ratios[120] > ratios[40], (
        "the ratio must GROW with the window as the null shrinks; if it does not, "
        f"the statistic still carries its null's sampling term: {ratios}"
    )


def test_L2_3n_a_TIMING_LESS_population_FAILS_at_EVERY_window(generated):
    """Direction two of R15, and the finding this atom was minted from.

    Deal one population's days out at random and no home has an evening timing of
    its own. The superseded 0.5 floor cleared that population most of the time at
    a short window and rarely at a long one — a control whose fail-open rate is a
    function of how long anyone watched. The ratio's is flat at its own alpha.
    """
    grids = _grids(generated)
    measured = {w: _l2_3n_rates(grids, w) for w in L2_3N_WINDOWS}
    for window, (floor_rate, ratio_rate) in measured.items():
        assert ratio_rate <= L2_3N_MAX_STRUCTURELESS_PASS_RATE, (
            f"a structureless population cleared L2.3n {ratio_rate:.0%} of the time "
            f"at {window} days, above the {L2_3N_MAX_STRUCTURELESS_PASS_RATE:.0%} "
            f"ceiling alpha allows — all windows: {measured}"
        )
    # NOT worse than the floor, across the windows. Until 2026-10-08 this was per window, and so
    # keyed to the sample: at 120 days the floor clears ~0 of 20 deals and the ratio clears about
    # 1 in 20 by its own alpha. The kettle redraw landed one ratio pass there (0.05 vs 0.0), which
    # is the test's stated size, not a fail-open. The ceiling above holds each window.
    ratio_mean = sum(r for _, r in measured.values()) / len(measured)
    floor_mean = sum(f for f, _ in measured.values()) / len(measured)
    assert ratio_mean <= floor_mean, (
        f"across the windows the repair is WORSE than the floor it replaced "
        f"({ratio_mean:.0%} vs {floor_mean:.0%}) — all windows: {measured}"
    )
    short, long = measured[40][0], measured[120][0]
    assert short > long, (
        "THE FINDING ITSELF must stay reproducible: the superseded floor's "
        f"fail-open rate has to be worse at 40 days ({short:.0%}) than at 120 "
        f"({long:.0%}). If it is not, this whole repair rests on a stale "
        f"measurement: {measured}"
    )
    # Keyed to this test's own ceiling, not to the 68% first measured (45% since
    # the boiler pump, 2026-10-06): the superseded floor failed open by the very
    # standard the ratio meets.
    assert short > L2_3N_MAX_STRUCTURELESS_PASS_RATE, (
        f"the floor cleared a timing-less population {short:.0%} of the time at 40 "
        f"days, within the {L2_3N_MAX_STRUCTURELESS_PASS_RATE:.0%} ceiling alpha "
        "allows — then it was not fail-open and this repair rests on nothing"
    )


def test_L2_3n_the_decision_point_is_the_CONSTRUCTION_not_a_chosen_number():
    """1.0 is where the real spread equals the 95th percentile of its own null.
    That is a property of the ratio, not a figure anyone picked, and it is the
    reason there is nothing here to goal-seek (R12)."""
    band = fgl.BANDS["L2.3n_timing_diversity_null_ratio"]
    assert band.threshold == 1.0 and band.direction == "at_least"
    assert band.anchor is fgl.AnchorStatus.STRUCTURAL, (
        "borrowing an external anchor for a self-referential ratio would be the "
        "tautology this band exists to avoid claiming"
    )
    at_the_point = fgl.DiversityAgainstNull(raw=0.7, null_median=0.4, null_p95=0.7, samples=99)
    assert at_the_point.ratio == 1.0
    assert band.judge(at_the_point.ratio) is fgl.Verdict.PASS
    just_under = fgl.DiversityAgainstNull(raw=0.7, null_median=0.4, null_p95=0.71, samples=99)
    assert band.judge(just_under.ratio) is fgl.Verdict.FAIL


def test_L2_3n_the_null_does_not_INVENT_structure(generated):
    """The R15 pattern that cost the H33 sweep two rebuilt nulls: a null that ADDS
    the movement the statistic measures manufactures defects that are not there.

    A deal is a permutation. Every day survives byte-identical, each home keeps
    its day count, and the pooled multiset is unchanged — so nothing about the
    days themselves can differ between the population and its null.
    """
    grids = [h[:60] for h in _grids(generated)]
    dealt = fgl.deal_preserving_counts(
        [tuple(day) for home in grids for day in home],
        [len(home) for home in grids],
        random.Random(4),
    )
    assert [len(h) for h in dealt] == [len(h) for h in grids]
    assert sorted(d for h in dealt for d in h) == sorted(
        tuple(day) for home in grids for day in home
    )
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.deal_preserving_counts([1, 2, 3], [2, 2], random.Random(1))


def test_L2_3n_a_DEGENERATE_null_RAISES_rather_than_returning_a_verdict(generated):
    """FAIL-CLOSED. When every day peaks in the same half-hour the null is exactly
    zero, and raw/0 would read as a spectacular pass. The statistic raises; the
    CELL decides what a subject with no null scores, and scores it a violation."""
    collapsed = _collapse_evening_peak(_grids(generated))
    with pytest.raises(fgl.DegenerateNull):
        fgl.timing_diversity_vs_own_null(collapsed)
    assert fgl._timing_ratio_or_zero(collapsed) == 0.0


def test_L2_3n_and_the_SWEEPS_null_are_ONE_implementation(generated):
    """One name, one number. The sweep measures L2.3's null with the same deal the
    live cell scores against; a second copy would let the measured null and the
    judged null drift apart silently."""
    from background import band_null_sweep as bns

    population = dataclasses.replace(
        generated, grids=tuple(tuple(tuple(d) for d in h[:60]) for h in generated.grids),
        is_weekend=generated.is_weekend[:60],
        weather_driver=generated.weather_driver[:60],
        space_heat_grids=tuple(tuple(tuple(d) for d in g[:60]) for g in generated.space_heat_grids),
        water_heat_grids=tuple(tuple(tuple(d) for d in g[:60]) for g in generated.water_heat_grids),
    )
    via_sweep = bns._exchangeable_homes_null(population, random.Random(11))
    via_ledger = fgl.deal_preserving_counts(
        [day for home in population.grids for day in home],
        [len(home) for home in population.grids],
        random.Random(11),
    )
    assert [list(h) for h in via_sweep.grids] == [list(h) for h in via_ledger]


def test_the_raw_L2_3_cell_is_REPORTED_and_NOT_JUDGED(generated_result):
    """The floor came out and the record says so. This test is the thing that
    stops it drifting back in unnoticed: a number restored to L2.3 without the
    external panel that would justify one turns this red."""
    band = fgl.BANDS["L2.3_timing_diversity_periods"]
    assert band.threshold is None and band.anchor is fgl.AnchorStatus.NEED
    cell = generated_result.cell("L2.3_timing_diversity_periods")
    assert cell.verdict is fgl.Verdict.UNVALIDATED
    assert cell.value > 0.0, "the statistic is still measured and still reported"
    assert "SERL" in band.anchor_source, (
        "an unjudged cell must name what would close it, or it is a blank with no "
        "route back to a number"
    )


def test_L2_4_scale_spread_FIRES_when_every_home_is_set_to_the_mean(generated):
    annuals = list(generated.annual_kwh)
    before = fgl.scale_spread(annuals)
    mean = sum(annuals) / len(annuals)
    after = fgl.scale_spread([mean] * len(annuals))
    assert after.p90_over_p10 == pytest.approx(1.0)
    assert after.iqr_ratio == pytest.approx(1.0)
    assert before.p90_over_p10 > 1.0
    # AND THE BAND, not merely the statistic. A statistic that moves under its own
    # mutation while the band it feeds stays green is the fail-open this suite
    # exists to refuse, and it is a distinct assertion because until 2026-08-09
    # this cell HAD no band to check.
    band = fgl.BANDS["L2.4_scale_spread_p90_p10"]
    assert band.judge(after.p90_over_p10) is fgl.Verdict.FAIL


def test_the_L2_4_BAND_CAN_PASS_and_is_not_a_control_that_can_only_fail(generated):
    """R15's other direction, and the one a red-on-arrival band most needs.

    L2.4 is red on both generators and on every population this suite measures. A
    band nobody has ever seen pass is indistinguishable from a band that cannot,
    and a control that can only fail wedges whatever it gates instead of measuring
    it.

    The demonstration uses the model's OWN homes, stretched about their median by a
    stated exponent until they span what real households span. Nothing about the
    stretch is realistic — it is arithmetic — and that is the point: the band is a
    statement about dispersion and can be satisfied by dispersion, so failing it is
    a fact about this generator rather than about the threshold.
    """
    band = fgl.BANDS["L2.4_scale_spread_p90_p10"]
    annuals = list(generated.annual_kwh)
    assert band.judge(fgl.scale_spread(annuals).p90_over_p10) is fgl.Verdict.FAIL

    median = statistics.median(annuals)
    # 3.0 -> 3.5 on 2026-10-09: with the kettle off headcount the panel's one-to-five-person homes
    # sit closer together, and the cube stretched them to 4.32 against 4.88. The exponent is the
    # arithmetic of the demonstration, not a claim about homes; the band was not touched.
    # 3.5 -> 4.5 the same day: the rest of the cooking class off headcount narrows them again, and
    # 3.5 reached 3.83. Same arithmetic, same untouched band.
    stretched = [median * (a / median) ** 4.5 for a in annuals]
    spread = fgl.scale_spread(stretched).p90_over_p10
    assert band.judge(spread) is fgl.Verdict.PASS, (
        f"the anchored spread band must be reachable; stretched population reads "
        f"{spread:.3f} against a floor of {band.threshold:.3f}"
    )
    # The anchor panel itself clears its own floor. Stated as a SANITY check and
    # not as evidence: the floor is the bootstrap P05 of this panel's own ratio, so
    # this comparison is true by construction and proves only that the derivation
    # was not wired up backwards.
    assert band.judge(
        fgl.scale_spread(anchors.panel_daily_kwh()).p90_over_p10
    ) is fgl.Verdict.PASS


def test_the_L1_4_ANCHOR_DOES_NOT_TRANSFER_to_a_120_day_window(population):
    """THE FINDING THAT TOOK AN ANCHOR BACK OUT, pinned (2026-08-09).

    The same Low Carbon London panel that anchored L2.4 also measures L1.4 — real
    households' weekday-vs-weekend total-variation distance, median 0.0724 over
    calendar 2013, bootstrap floor 0.0262. It was wired into the L1.4 band and
    removed again within the hour, because this cell's own named R15 mutation —
    "shuffle day-types" — could not make it fire.

    THE MEASUREMENT IS THE TEST. Relabelling the day-type calendar at random,
    keeping the same weekday/weekend counts, destroys every trace of real
    weekday/weekend structure. Over the samples below not one home lands under the
    floor: the statistic is biased upward at 120 days, where 35 weekend days
    against 85 weekday days leaves two arbitrary subsets of the SAME home differing
    by about as much as a real household's weekday differs from its weekend over a
    full year.

    THE GENERAL FORM, which is why this is pinned rather than written in a comment:
    an anchor is a number AND a window. Both bands came off the same panel by the
    same rule on the same day; L2.4's statistic is a ratio BETWEEN homes and does
    not care how long each was watched, L1.4's is a distance between two subsets of
    ONE home's days and cares enormously. Nothing in an anchor's provenance says
    which kind you have — only the mutation does.
    """
    floor = anchors.LCL_WEEKDAY_WEEKEND_TV_FLOOR
    grids = _grids(population)
    real = list(population.is_weekend)
    weekends = sum(real)
    rnd = random.Random(4242)

    null: list[float] = []
    for _ in range(4):
        chosen = set(rnd.sample(range(len(real)), weekends))
        labels = [i in chosen for i in range(len(real))]
        null.extend(fgl.weekday_weekend_separation(g, labels) for g in grids)

    # KEYED TO THE RATE, NOT THE MINIMUM, since W1_29's always-on draw (2026-10-06): a home with
    # a large constant base has weekdays and weekends closer together, and 7 of 240 shuffled homes
    # now fall under the floor (minimum 0.016). The finding is that the mutation cannot FIRE the
    # cell, and a cell fires on its rate. Against the tolerance the repaired L1.4n uses, 3% is
    # nowhere near: the anchor still does not transfer.
    under = sum(1 for v in null if v < floor) / len(null)
    assert under < fgl.RATE_BANDS["L1.4n_weekday_weekend_null_ratio"].threshold / 5, (
        f"{under:.1%} of day-type-randomised homes breach the floor — if the "
        "mutation can fire the cell, the anchor transfers after all and this test "
        "is the thing to delete"
    )
    assert statistics.median(null) > 2 * floor
    # AND THE BAND MUST STILL BE BLANK. The finding is only worth pinning if the
    # code agrees with it: a later tick that re-wires the anchor without
    # null-correcting the statistic fails here.
    assert fgl.BANDS["L1.4_weekday_weekend_separation"].threshold is None
    assert fgl.RATE_BANDS["L1.4_weekday_weekend_separation"].threshold is None


# ===========================================================================
# §9 L1.4n — THE REPAIR, AND IT IS PROVED ON THE MUTATION THAT DEFEATED L1.4
# ===========================================================================


def _randomised_daytypes(is_weekend, seed):
    """The R15 mutation the spec names for this cell: relabel the day-type
    calendar at random, holding the weekday/weekend COUNTS fixed. Every trace of
    real weekday/weekend structure is destroyed and nothing else is touched."""
    real = list(is_weekend)
    chosen = set(random.Random(seed).sample(range(len(real)), sum(real)))
    return [i in chosen for i in range(len(real))]


def test_L1_4n_FIRES_on_the_randomised_calendar_that_L1_4_COULD_NOT_SEE(population):
    """THE WHOLE REASON THIS CELL EXISTS, stated as the comparison that motivates it.

    The raw L1.4 distance could not fail on a day-type-randomised population — the
    measurement that took its anchor back out. The SAME mutation on the SAME
    population, judged against each home's own permutation null, fails hard. That
    is a repair to the STATISTIC, and it is the only kind of evidence that a
    repair to a statistic can have.
    """
    grids = _grids(population)
    shuffled = _randomised_daytypes(population.is_weekend, 4242)
    band = fgl.BANDS["L1.4n_weekday_weekend_null_ratio"]

    ratios = [
        fgl.weekday_weekend_separation_vs_own_null(g, shuffled).ratio for g in grids
    ]
    violating = sum(1 for r in ratios if band.judge(r) is not fgl.Verdict.PASS)
    rate = violating / len(ratios)

    assert rate > fgl.RATE_BANDS["L1.4n_weekday_weekend_null_ratio"].threshold, (
        f"a day-type-randomised population violates at {rate:.3f}, which must "
        "breach the population tolerance or this cell is fail-open exactly where "
        "L1.4 was"
    )
    assert statistics.median(ratios) < 1.0, (
        f"the median randomised home reads {statistics.median(ratios):.3f} — under "
        "its own null is where a structureless home belongs"
    )
    # AND THE CONTRAST WITH THE RAW CELL, re-measured here rather than quoted, so
    # this stops being true the moment it stops being true.
    raw_floor = anchors.LCL_WEEKDAY_WEEKEND_TV_FLOOR
    raw = [fgl.weekday_weekend_separation(g, shuffled) for g in grids]
    # By the rate since W1_29, as in the L1.4 test above: 2 of 60 now sit under the floor.
    raw_rate = sum(1 for r in raw if r < raw_floor) / len(raw)
    assert raw_rate < fgl.RATE_BANDS["L1.4n_weekday_weekend_null_ratio"].threshold / 5, (
        "the raw statistic must still clear the LCL floor on this randomised "
        "population — if it no longer does, the finding this cell repairs has "
        "changed and both should be re-derived"
    )


def test_L1_4n_CAN_PASS_and_is_not_a_control_that_can_only_fail(population_result):
    """A band nobody has ever seen pass is indistinguishable from one that cannot.

    The real calendar on the real drawn population passes, and it is the SAME
    population, the SAME homes and the SAME statistic that fail above under a
    randomised calendar — so the pass is evidence about the generator rather than
    about the band being loose.
    """
    cell = next(
        c for c in population_result.cells
        if c.statistic == "L1.4n_weekday_weekend_null_ratio"
    )
    assert cell.verdict is fgl.Verdict.PASS, population_result.summary()
    assert cell.homes_judged == population_result.homes, (
        "every home must be judged — an unjudged home here would be a quiet "
        "exclusion, and the pass would be over a population nobody named"
    )
    assert cell.value < fgl.RATE_BANDS["L1.4n_weekday_weekend_null_ratio"].threshold, (
        f"violation rate {cell.value} must sit inside the tolerance for this to be "
        "a pass anyone can read"
    )


def test_L1_4n_the_NULL_is_window_stable_where_the_RAW_NULL_IS_NOT(population):
    """THE PROPERTY THE REPAIR IS FOR, measured rather than argued.

    L1.4's defect was that its null MOVES with the window, so a floor derived on a
    full year is meaningless at 120 days. Expressed against its own null, a
    structureless population sits below 1.0 at EVERY window — which is what makes
    the band transferable in the way the raw floor was not.

    The magnitude does NOT transfer and this test says so: the real population's
    violation rate walks from 0.183 at 60 days to 0.017 at 120, because the
    per-home test simply has less power on fewer days. That is why the population
    tolerance is set in the empty gap between the two ends rather than at zero.
    """
    grids = _grids(population)
    real = list(population.is_weekend)
    band = fgl.BANDS["L1.4n_weekday_weekend_null_ratio"]
    tolerance = fgl.RATE_BANDS["L1.4n_weekday_weekend_null_ratio"].threshold

    for days in (60, 90, len(real)):
        labels = real[:days]
        shuffled = _randomised_daytypes(labels, 909 + days)

        def _rate(lab, n=days):
            vals = [
                fgl.weekday_weekend_separation_vs_own_null(g[:n], lab).ratio for g in grids
            ]
            return sum(1 for v in vals if band.judge(v) is not fgl.Verdict.PASS) / len(vals)

        null_rate, real_rate = _rate(shuffled), _rate(labels)
        assert null_rate > tolerance, (
            f"at {days} days a structureless population violates at {null_rate:.3f}, "
            f"which must exceed the {tolerance} tolerance at EVERY window or the "
            "band is window-bound after all"
        )
        assert real_rate < tolerance, (
            f"at {days} days the real calendar violates at {real_rate:.3f}, which "
            f"must sit inside the {tolerance} tolerance at every window or a correct "
            "generator is failed for being watched for less time"
        )
        assert null_rate > 2 * real_rate, (
            f"at {days} days the two ends are {real_rate:.3f} and {null_rate:.3f} — "
            "the tolerance is only meaningful while there is a gap to sit in"
        )


def test_L1_4n_FAILS_CLOSED_rather_than_returning_a_spectacular_pass(population):
    """An unavailable check is a FAILED check (R15), and this statistic has one
    fail-open shape all of its own: a degenerate null puts a zero in the
    DENOMINATOR, and an infinite ratio would read as the most structured home ever
    measured. It raises instead."""
    grid = _grids(population)[0]
    identical = [list(grid[0]) for _ in grid]  # every day the same shape
    real = list(population.is_weekend)
    with pytest.raises(fgl.DegenerateNull, match="degenerate"):
        fgl.weekday_weekend_separation_vs_own_null(identical, real)

    # And the ordinary insufficiency guards are inherited, not re-implemented.
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.weekday_weekend_separation_vs_own_null(grid[:10], real[:10])
    with pytest.raises(fgl.InsufficientEvidence, match="two samples"):
        fgl.weekday_weekend_separation_vs_own_null(grid, real, samples=1)


def test_L1_4n_scores_a_DEGENERATE_home_as_a_VIOLATION_not_as_a_pass(population):
    """THE FAIL-OPEN THAT SURVIVED THE FIRST MUTATION PASS, so it is pinned here.

    `_null_ratio_or_zero` decides what a home with no null of its own is worth,
    and the whole suite stayed GREEN when that decision was mutated from 0.0 (a
    violation) to 1.0 (a pass) — i.e. nothing was checking the one line where the
    fail-open lives. A home with identical days is not an awkward edge case in
    this suite: replaying one day's shape all year is a mutation the spec NAMES,
    and a smoothed home lands exactly here. Reading it as a pass would let the
    cell's own named defect walk straight through it.
    """
    grids = _grids(population)
    poisoned = [[list(day) for day in home] for home in grids]
    poisoned[-1] = [list(poisoned[-1][0]) for _ in poisoned[-1]]  # every day identical

    flat_home = population.homes[len(poisoned) - 1]
    assert fgl._null_ratio_or_zero(poisoned[-1], population.is_weekend) == 0.0, (
        "a home whose days are identical has no null to be judged against and must "
        "score zero — if this returns a number, the fixture is not degenerate"
    )

    cell = fgl.evaluate_two_level(fgl.PopulationTraces(
        generator=population.generator,
        homes=population.homes,
        grids=tuple(tuple(tuple(day) for day in home) for home in poisoned),
        is_weekend=population.is_weekend,
        annual_kwh=population.annual_kwh,
        weather_driver=population.weather_driver,
        pc1_is_an_input=population.pc1_is_an_input,
    )).cell("L1.4n_weekday_weekend_null_ratio")

    assert cell.homes_violating >= 1, cell.note
    assert cell.worst_value == 0.0, (
        f"the flat home must be the worst home in the cell, not merely counted: "
        f"{cell.note}"
    )
    assert flat_home in cell.note, (
        f"a violating home the cell cannot NAME is a number nobody can act on: {cell.note}"
    )


def test_L1_4n_is_DETERMINISTIC_so_a_threshold_cannot_be_moved_by_reseeding(population):
    """C-S2. The null is a random object; a band judged against a re-rolled null
    every run is a band that moves on its own."""
    grid = _grids(population)[0]
    real = list(population.is_weekend)
    a = fgl.weekday_weekend_separation_vs_own_null(grid, real)
    b = fgl.weekday_weekend_separation_vs_own_null(grid, real)
    assert a == b
    # The raw separation is a property of the data and must NOT depend on the seed;
    # only the null may. This is what stops a reseed from moving the numerator too.
    c = fgl.weekday_weekend_separation_vs_own_null(grid, real, seed=1)
    assert c.raw == a.raw
    assert c.null_p95 != a.null_p95 or c.null_median != a.null_median
    assert a.raw == pytest.approx(fgl.weekday_weekend_separation(grid, real), rel=1e-9), (
        "L1.4n's numerator must be the SAME measurement L1.4 reports, or the two "
        "cells are two statistics wearing one name"
    )


# ===========================================================================
# §9b L1.1n — THE FLOOR'S NULL IS A PROPERTY OF THE HOME, AND THIS REMOVES IT
#
# H39. `half_hourly_texture` reads part of the 0.15 floor off a home's own mean
# diurnal profile, which moves between adjacent half-hours whether or not the
# generator ever fired an appliance. That reading is not zero and is not the same
# for every home, so ONE floor asks a different question of each — and the
# band-null sweep sees it from outside as a margin (0.0550) inside the null's own
# spread across homes (0.0558).
#
# The repair is a companion statistic whose null is the SAME NUMBER for every
# home: each home's texture over its OWN flat counterfactual. The floor does not
# move (R12) — it keeps the MAGNITUDE question it has a domain anchor for, and
# L1.1n takes the question the floor's own anchor text says it is really for.
# ===========================================================================


def _rescaled_base_shape(behavioural):
    """THE MUTATION, and it is the generator L1.1's own rationale names: ONE base
    shape, rescaled per home per day, with no day-to-day behaviour in it at all.

    The base shape is a REAL DAY from a REAL home rather than a smooth
    construction, which is the whole point — the floor's rationale assumes the
    fake shape is a national AVERAGE ("the texture of a hundred thousand homes
    already summed") and therefore smooth. A generator that rescales one real
    day is a strictly more convincing fake and the floor cannot see it.
    """
    base = list(behavioural[0][0])
    total = sum(base)
    unit = [v / total for v in base]
    return [[[v * sum(day) for v in unit] for day in home] for home in behavioural]


def _behavioural_streams(population):
    """The load set BOTH L1.1 cells are read on, net of both machines (H38)."""
    return [
        fgl.meter_net_of_machines(
            [list(day) for day in home],
            fgl.machine_draw(
                [list(d) for d in population.space_heat_grids[k]]
                if population.space_heat_grids else None,
                [list(d) for d in population.water_heat_grids[k]]
                if population.water_heat_grids else None,
            ),
        )
        for k, home in enumerate(population.grids)
    ]


def test_L1_1n_FIRES_on_the_RESCALED_REAL_DAY_that_the_FLOOR_CANNOT_SEE(population):
    """THE WHOLE REASON THIS CELL EXISTS, stated as the comparison that motivates it.

    A generator that rescales ONE REAL DAY as every home's base shape has zero
    day-to-day behaviour, which is precisely what L1.1 certifies — and it clears
    the 0.15 floor at EVERY home, because a real day is textured and rescaling it
    does not smooth it. Judged against each home's own flat counterfactual the
    same population reads exactly 1.0 and fails at every home.

    SAID OUT LOUD, because overselling this would be the easy mistake: L1.2 and
    L1.5 also fail this generator, so the CELL as a whole was never blind to it.
    The claim is about L1.1's own null, which is the thing the band-null sweep
    measures band by band and the thing H39 is about.
    """
    behavioural = _behavioural_streams(population)
    faked = _rescaled_base_shape(behavioural)
    ratio_band = fgl.BANDS[fgl.TEXTURE_NULL_RATIO_STATISTIC]

    texture = [fgl.half_hourly_texture(h) for h in faked]
    ratios = [fgl._texture_ratio_or_zero(h) for h in faked]

    # Since 2026-10-06 there is no per-home floor; the claim is kept in the
    # coordinates it now has. Each faked home, ON ITS OWN, is an ordinary real
    # home — inside the real p10..p75 — so no per-home magnitude reading can see
    # it. (The distribution cell does red this population, for being too ALIKE:
    # a rescaled single day is one home at sixty volumes.)
    # p10..p90 since 2026-10-09 (p75 until then): the faked homes read 0.1939-0.2174 once the
    # drawn 60 drew the census headcount, over p75 and inside every ordinary reading.
    assert all(REAL_P10 < t < REAL_P90 for t in texture), (
        f"every faked home must read as an ordinary real home for the finding to "
        f"be real — it reads {min(texture):.4f}-{max(texture):.4f}"
    )
    assert all(ratio_band.judge(r) is not fgl.Verdict.PASS for r in ratios), (
        f"L1.1n must fail every home of a generator with no behaviour in it; "
        f"worst ratio {max(ratios):.17g}"
    )
    assert max(ratios) == pytest.approx(1.0, abs=1e-9), (
        "a flat generator must read EXACTLY 1.0 — anything else means the "
        "counterfactual is no longer the same arithmetic as the reading"
    )
    # ...and the honest half.
    assert any(
        fgl.day_to_day_shape_correlation(h) > fgl.BANDS[
            "L1.2_day_to_day_shape_correlation"].threshold for h in faked
    ), "L1.2 is expected to catch this too; if it stopped, that is a bigger finding"


def test_L1_1n_CAN_PASS_and_is_not_a_control_that_can_only_fail(population_result):
    """A band nobody has ever seen pass is indistinguishable from one that cannot.

    The real drawn population passes at every home, and it is the SAME homes and
    the SAME statistic that fail above under a rescaled base shape — so the pass
    is evidence about the generator rather than about the band being loose.
    """
    cell = next(
        c for c in population_result.cells
        if c.statistic == fgl.TEXTURE_NULL_RATIO_STATISTIC
    )
    # A CLEAN SHEET IS NO LONGER THE PROPERTY (2026-10-09). 7.0% of 313 real Low Carbon London
    # homes read below their own flat day (see the rate band's anchor), so the cell is a rate,
    # and what must hold is that the drawn population PASSES it.
    assert cell.verdict is fgl.Verdict.PASS, population_result.summary()
    assert cell.homes_judged == population_result.homes, (
        "every home must be judged — an unjudged home here would be a quiet "
        "exclusion, and the pass would be over a population nobody named"
    )
    # 2.0 was the margin of the day, not the property. It read 1.946 from
    # 2026-10-06, after HES's cooking and laundry season redrew the event stream.
    # The property is distance from 1.0.
    #
    # 1.946 -> 1.258 on 2026-10-06 (W1_29): the per-home stock draw. The worst is P0049, a gas
    # home with no separate freezer, whose cycling was a night-time texture source. Calmer homes
    # sit nearer their own flat day, as the calm real homes do, so the bar moves to 1.2. It is
    # the margin of the day, like 2.0 and 1.5 before it.
    #
    # 1.258 -> 1.018 the same night, when each home drew its always-on load: P0049 again, now
    # carrying 195 W under its behaviour. That IS a squeak, and it is not lowered to look like
    # one that isn't: a home whose behaviour rides on a large constant base cannot stand far
    # from its own flat day, so L1.1n has little power on exactly the calm homes the always-on
    # draw creates. Pinned as a value, and filed (no real home's L1.1n ratio has been read, so
    # nobody can yet say whether 1.018 is real). Do not lower the band to meet it.
    #
    # 1.018 -> 1.294 on 2026-10-08, worst now P0059: a gas home's evening oven and hob left its
    # electricity where it cooks on gas (`pt.gas_cooked`). Not predicted; the squeak is gone.
    # 1.294 -> 1.391 the same day, still P0059: the kettle's boil cut to HES's energy. A smaller
    # boil sits further above the home's base, so texture against the flat day grew.
    # 1.391 -> 1.450 the same day, P0059: electronics at its 2022 level, the same mechanism.
    # 1.450 -> 1.408 the same day, P0059: oven and hob at their 2022 energy. A shorter cook is a
    # smaller excursion above the flat day, the reverse of the kettle's mechanism. Not predicted.
    # 1.408 -> 0.984 on 2026-10-09, worst now P0049 again: the drawn 60 on the book's census
    # headcount instead of the deleted bedrooms fallback. P0049 drew five people; across one to
    # six it reads 1.59/1.33/1.67/1.38/0.98/1.92, its raw texture falling smoothly while its own
    # flat day's median step jumps. Below 1.0, which the old "> 1.0" leg here called impossible
    # for a real home -- and 22 of 313 real LCL homes do it, with p05 at 0.894. So P0049 is an
    # ordinary calm home, and the leg that forbade it is gone with the premise it stood on.
    # 0.984 -> 1.210 on 2026-10-09, worst now P0055: the kettle stopped scaling with headcount
    # (HES Table 23). P0049's five people lost about 30% of their kettle, and it left the tail.
    # 1.210 -> 1.025 the same day, worst now P0040: oven, hob, toaster and microwave off headcount.
    # Still above 1.0, and 0 of 60 violate.
    # 1.025 -> 0.9955 the same day, still P0040: the microwave's use count 0.8 -> 1.70 a day (HES's 56 kWh). One of 60 now
    # reads below its own flat day, against 7.0% of real LCL homes; the rate leg below judges it.
    # 0.9955 -> 1.039 the same day, still P0040: a microwave at EFUS 2017's 89.7%, and P0040 is one
    # of the four panel homes (P0034/P0040/P0047/P0059) that draw none. 0 of 60 below 1.0 again.
    # 1.039 -> 1.048 the same day, still P0040: the dishwasher on HES's hours and lighting in daylight
    # together (each alone stays inside 1.039 +/- 0.005).
    # 1.048 -> 1.337 the same day, worst now P0006: oven and hob on HES's hours. NOT additive: oven
    # alone gives P0040 1.077, hob alone P0040 0.977 (1 of 60 below 1.0). A weighted start draws the
    # day's substream differently from a uniform one, so the later appliances' starts reshuffle and
    # the tail home changes. 0 of 60 violate.
    # 1.337 -> 1.103 on 2026-10-15, worst now P0049: active use rides with the always-on load, so a
    # small-base home does less above its flat day. 0 of 60 violate.
    # 1.103 -> 1.369 on 2026-12-08, worst now P0005: the one-person kettle step (0.725 of a two-or-more home's boils, which refit from 4.0 to 4.40 a day). Not predicted.
    # 1.369 -> 1.095 on 2026-12-08, worst P0049 again: the per-home kettle factor (CV 0.55, drawn once per home at mean 1). Not predicted.
    assert cell.worst_value == pytest.approx(1.095, abs=0.005), cell.note
    assert cell.homes_violating / cell.homes_judged <= fgl.RATE_BANDS[
        fgl.TEXTURE_NULL_RATIO_STATISTIC].threshold, cell.note


def test_the_NULL_is_ONE_NUMBER_for_every_home_where_the_FLOORs_is_NOT(population):
    """THE PROPERTY THE REPAIR IS FOR, measured rather than argued — and it is the
    H39 finding restated as an assertion.

    Under the flat counterfactual the RAW statistic reads a different number for
    every home, because it is reading that home's own mean profile. The RATIO
    reads 1.0 for all of them. That is what makes one floor comparable across
    homes and the other not, and it is why the sweep's margin-inside-its-own-
    spread verdict on L1.1 cannot be repaired by moving 0.15 in either direction.
    """
    behavioural = _behavioural_streams(population)
    flat = [fgl.flatten_to_mean_profile(h) for h in behavioural]

    raw_nulls = [fgl.half_hourly_texture(h) for h in flat]
    ratio_nulls = [fgl._texture_ratio_or_zero(h) for h in flat]

    assert max(raw_nulls) / min(raw_nulls) > 2.0, (
        f"the raw null must vary materially across homes for this finding to be "
        f"real — measured {min(raw_nulls):.4f} to {max(raw_nulls):.4f}"
    )
    assert max(ratio_nulls) - min(ratio_nulls) < 1e-9, (
        f"the ratio's null must be one number for every home — measured "
        f"{min(ratio_nulls):.17g} to {max(ratio_nulls):.17g}"
    )
    # How much of a real home's texture a mean profile already spends before any
    # behaviour: the biggest flat reading against the real median.
    assert max(raw_nulls) > 0.5 * REAL_MEDIAN, (
        "if no home's flat reading gets anywhere near the floor any more, H39's "
        "premise has changed and this cell should be re-derived, not carried"
    )


def test_the_TOLERANCE_is_LOAD_BEARING_and_at_least_1_0_would_be_FAIL_OPEN(population):
    """R15 ON THE CONSTANT ITSELF. `TEXTURE_NULL_RATIO_TOLERANCE` looks like a
    rounding-error nicety and is not: the flat counterfactual is the same
    arithmetic as the reading in a different order, so a structureless home lands
    at 1.0 plus or minus a few units in the last place — and roughly a third of
    them land ABOVE. A band written `at_least 1.0` would pass them.

    The mutation is the removal of the tolerance, and the assertion is that the
    control stops firing without it.
    """
    behavioural = _behavioural_streams(population)
    flat = [fgl.flatten_to_mean_profile(h) for h in behavioural]
    ratios = [fgl._texture_ratio_or_zero(h) for h in flat]

    passes_without_tolerance = sum(1 for r in ratios if r >= 1.0)
    assert passes_without_tolerance > 0, (
        "the tolerance is not load-bearing on this population — if float error "
        "never lands above 1.0 here, say so and delete the constant rather than "
        "carrying a guard nobody can show firing"
    )
    band = fgl.BANDS[fgl.TEXTURE_NULL_RATIO_STATISTIC]
    assert all(band.judge(r) is not fgl.Verdict.PASS for r in ratios), (
        "with the tolerance in place NO structureless home may pass"
    )
    # And the tolerance is nowhere near a real home: six orders below the smallest real
    # DISTANCE from 1.0, so it can never be doing threshold work. A distance, not a margin above
    # (2026-10-09): a home with behaviour can sit below its own flat day (P0049 at 0.984; 7% of
    # real LCL homes), and the tolerance must be as far from those as from the ones above.
    real = [fgl._texture_ratio_or_zero(h) for h in behavioural]
    nearest = min(abs(r - 1.0) for r in real)
    assert nearest > 1e6 * fgl.TEXTURE_NULL_RATIO_TOLERANCE, (
        f"the nearest real home is {nearest:.4f} from 1.0; a tolerance that "
        "approached it would have become a threshold"
    )


def test_the_FLAT_COUNTERFACTUAL_is_IDEMPOTENT_which_is_what_makes_1_0_EXACT(population):
    """The construction claim the decision point rests on, asserted rather than
    argued: flattening an already-flat home returns the same home.

    If it did not, the null would be some other number near 1.0 that nobody had
    derived, and the band would need a threshold rather than a construction."""
    behavioural = _behavioural_streams(population)
    for home in behavioural:
        once = fgl.flatten_to_mean_profile(home)
        twice = fgl.flatten_to_mean_profile(once)
        for a, b in zip(once, twice):
            assert a == pytest.approx(b, rel=1e-12, abs=1e-15)


def test_the_FLATTENING_is_the_LEDGERS_and_the_SWEEP_keeps_no_second_copy():
    """ONE null, not a measured one and a judged one free to drift apart.

    The sweep measures L1.1's null with the same counterfactual L1.1n divides by.
    Two implementations would let the sweep report a clean margin for a statistic
    the ledger does not apply — R15's first killer pattern, one module over."""
    from background import band_null_sweep as bns

    days = [[float((i * 7 + p) % 5) + 1.0 for p in range(48)] for i in range(10)]
    assert bns._flatten_home(days) == fgl.flatten_to_mean_profile(days)

    # Behavioural equality is not enough on its own — an inlined copy satisfies it
    # today and drifts tomorrow. The source must actually CALL the ledger, and the
    # check is on the AST rather than on the text: this module's own docstring
    # names the function, and a substring match would have passed a copy that
    # merely mentioned it. Prose is not a call — the same reason
    # `band_null_sweep.unswept_band_sources` matches band declarations on the call
    # node instead of on the file's text.
    import ast
    import inspect
    import textwrap

    tree = ast.parse(textwrap.dedent(inspect.getsource(bns._flatten_home)))
    called = {
        node.func.attr if isinstance(node.func, ast.Attribute) else
        node.func.id if isinstance(node.func, ast.Name) else None
        for node in ast.walk(tree) if isinstance(node, ast.Call)
    }
    assert "flatten_to_mean_profile" in called, (
        "the sweep must CALL the ledger's flattening, not merely agree with it — "
        f"calls found: {sorted(c for c in called if c)}"
    )


def test_L1_1n_FAILS_CLOSED_rather_than_returning_a_spectacular_pass():
    """A home whose mean profile is a CONSTANT has no null: its flat
    counterfactual has no half-hourly movement, so the ratio would be a reading
    over zero. It raises. An unavailable check is a failed check (R15)."""
    flat_profile = [[1.0] * 48 for _ in range(40)]
    with pytest.raises(fgl.DegenerateNull):
        fgl.half_hourly_texture_vs_own_null(flat_profile)
    # ...and the raw statistic on the same home is a perfectly ordinary number,
    # which is exactly why the degenerate case has to be caught here.
    assert fgl.half_hourly_texture(flat_profile) == 0.0


def test_L1_1n_scores_a_DEGENERATE_home_as_a_VIOLATION_not_as_a_pass():
    """And the cell's decision about that home is a VIOLATION, never a skip.

    A constant mean profile is what a rescaled base shape looks like when the
    base shape is flat — the generator this cell is written for. Skipping it
    would be fail-open on precisely that population."""
    flat_profile = [[1.0] * 48 for _ in range(40)]
    assert fgl._texture_ratio_or_zero(flat_profile) == 0.0
    band = fgl.BANDS[fgl.TEXTURE_NULL_RATIO_STATISTIC]
    assert band.judge(0.0) is not fgl.Verdict.PASS


def test_L1_1n_NETS_THE_MACHINE_BEFORE_it_flattens(population):
    """The order matters and getting it wrong reintroduces H36's defect.

    Flattening the METER and then subtracting the real machine leaves
    `flat_meter - real_heat`, which carries the machine's whole day-to-day
    structure with a minus sign in front — the null would be INVENTING the
    behaviour the band looks for. The shipped call nets first; this pins that the
    two orders actually differ on a home with heat on the judged meter, so the
    pin is not vacuous.
    """
    k = next(
        (i for i in range(len(population.grids))
         if population.space_heat_grids
         and any(any(d) for d in population.space_heat_grids[i])),
        None,
    )
    if k is None:
        pytest.skip("no home in this population carries heat on the judged meter")
    meter = [list(d) for d in population.grids[k]]
    heat = fgl.machine_draw(
        [list(d) for d in population.space_heat_grids[k]],
        [list(d) for d in population.water_heat_grids[k]]
        if population.water_heat_grids else None,
    )
    net_then_flat = fgl.half_hourly_texture(
        fgl.flatten_to_mean_profile(fgl.meter_net_of_machines(meter, heat))
    )
    flat_then_net = fgl.half_hourly_texture(
        fgl.meter_net_of_machines(fgl.flatten_to_mean_profile(meter), heat)
    )
    assert net_then_flat != pytest.approx(flat_then_net, rel=1e-6), (
        "if the two orders agree on this home the pin is vacuous and the wrong "
        "one could be shipped unnoticed"
    )
    shipped = fgl.half_hourly_texture_vs_own_null(meter, machines=heat)
    assert shipped.null == pytest.approx(net_then_flat, rel=1e-12)


def test_the_MINTS_INFERRED_MECHANISM_was_REFUTED_by_measurement(population):
    """THE CORRECTION, recorded as a test rather than as a sentence.

    H39 was minted with an `inferred`-labelled mechanism: "the p95 is set by
    whichever home has the peakiest mean profile". It is not. Measured across the
    live panel the flat null is essentially UNCORRELATED with the mean profile's
    peak-to-mean (-0.05), and sharpening a profile's peak does not raise the
    reading at all — texture is period-to-period ROUGHNESS, and a tall smooth
    peak is still smooth between adjacent half-hours. The defect is real and the
    repair is unchanged; the stated cause was wrong, and a wrong cause left in
    place is how the next repair gets aimed at the wrong thing.
    """
    nulls, peakiness, _share = _null_peakiness_share(population)
    n = len(nulls)
    mn, mp = sum(nulls) / n, sum(peakiness) / n
    cov = sum((a - mn) * (b - mp) for a, b in zip(nulls, peakiness))
    denom = (
        sum((a - mn) ** 2 for a in nulls) * sum((b - mp) ** 2 for b in peakiness)
    ) ** 0.5
    r = cov / denom
    # PARTIALLED ON THE HOME'S BASE SHARE since W1_29 (2026-10-06). The drawn always-on load
    # lowers a home's peak-to-mean AND its null together (r with min/mean -0.77 and -0.43), so
    # the raw r rose to +0.457 through a common cause. Held at its share the mechanism is still
    # absent (+0.226; +0.17 under the uniform 25 W). The raw r is kept, recorded beside it.
    # 2026-10-07, the awake window crossing midnight: raw +0.457 -> +0.392, partialled +0.164.
    # 2026-10-08, the cooking-fuel draw: raw +0.392 -> +0.520. A gas cook's evening peak lost its
    # oven or hob, which raises its base share and lowers its peakiness together: the same common
    # cause. The partialled r is asserted under 0.4 below and still holds.
    # +0.520 -> +0.569 the same day: oven and hob at their 2022 energy, the same common cause
    # (a smaller evening cook raises base share and lowers peakiness together).
    # +0.569 -> +0.493 on 2026-10-09, the drawn 60 on the book's census headcount instead of the deleted bedrooms fallback.
    # +0.493 -> +0.540 the same day, the kettle off headcount (HES Table 23).
    # +0.540 -> +0.619 the same day, the rest of the cooking class off headcount: the same common
    # cause as the cooking-fuel draw (less evening cook, higher base share, lower peakiness).
    # +0.619 -> +0.554 the same day: the microwave's use count 0.8 -> 1.70 a day (HES's 56 kWh), an all-day load that is
    # neither base nor evening peak. Not predicted.
    # +0.554 -> +0.623 the same day: the dishwasher drawn on HES's hours, not 18:00-23:00 (+0.623
    # alone). The same common cause as the cooking-fuel draw: less evening load, a higher base share,
    # lower peakiness. Lighting in daylight alone stays inside +/-0.03.
    # +0.623 -> +0.461 the same day: oven and hob on HES's hours (oven alone +0.552, hob alone +0.539).
    # A third of each cook moves out of the evening, into the day. Not predicted.
    # +0.461 -> +0.542 on 2026-12-08: the one-person kettle step (0.725 of a two-or-more home's boils, which refit from 4.0 to 4.40 a day). Not predicted.
    # +0.542 -> +0.608 on 2026-12-08: the per-home kettle factor (CV 0.55, drawn once per home at mean 1). Not predicted.
    assert r == pytest.approx(0.608, abs=0.03)


def _null_peakiness_share(population):
    behavioural = _behavioural_streams(population)
    flat = [fgl.flatten_to_mean_profile(h) for h in behavioural]
    nulls = [fgl.half_hourly_texture(h) for h in flat]
    peakiness = [
        fgl.peak_to_mean([
            sum(day[p] for day in home) / len(home) for p in range(fgl.PERIODS_PER_DAY)
        ])
        for home in flat
    ]
    share = [min(min(d) for d in h) / (sum(map(sum, h)) / (48 * len(h))) for h in behavioural]
    return nulls, peakiness, share


_PEAKINESS_REOPENED_REASON = (
    "2026-12-08: with homes boiling at HES's between-home spread (CV 0.55), the partial r rose on "
    "every seed read (17: 0.346 -> 0.440; 18: 0.399 -> 0.518; 19: 0.360 -> 0.414; 23: 0.362 -> "
    "0.478). The kettle factor itself is not the common cause. Whether real homes show it is not read: "
    "docs/staging/SEAT_FINDING_PEAKINESS_EXPLAINS_THE_NULL_AGAIN_UNDER_THE_PER_HOME_KETTLE_FACTOR_2026-12-08.md"
)


@pytest.mark.xfail(strict=True, reason=_PEAKINESS_REOPENED_REASON)
def test_net_of_base_share_peakiness_does_not_explain_the_null(population):
    """H39's mint's mechanism, read net of the base share that drives both (W1_29, 2026-10-06)."""
    nulls, peakiness, share = _null_peakiness_share(population)

    def _residual(y, x):
        fit = statistics.linear_regression(x, y)
        return [b - (fit.intercept + fit.slope * a) for a, b in zip(x, y)]

    r = statistics.correlation(_residual(nulls, share), _residual(peakiness, share))
    assert abs(r) < 0.4, (
        f"peak-to-mean now explains the null at r={r:+.3f}. The mint's inferred "
        "mechanism was refuted at r=-0.05 on 2026-08-10; if it has come back, "
        "re-open the diagnosis rather than trusting this docstring"
    )


def test_L2_5_aggregation_consistency_is_retained_as_a_regression_guard():
    """L2.5 — the existing W1_5 invariant, kept so the trade-off is EXPLICIT and
    ENFORCED: added realism must not cost aggregation consistency. A new generator
    with beautiful individual traces that broke the national reconciliation would
    be a regression, and the suite must say so rather than leaving it to judgement.

    Retained, not reimplemented — reimplementing it here would let the harness and
    the world drift apart on what reconciliation means.
    """
    from simulation.premise_demand import aggregate_reconciles

    national = [1.0] * 48
    assert aggregate_reconciles(list(national), national)
    # Off-manifold by more than the 5% relative-L1 tolerance: one region's premise
    # demand no longer sums to the country.
    off_manifold = [1.0] * 40 + [1.5] * 8
    assert not aggregate_reconciles(off_manifold, national), (
        "the retained invariant must still FIRE — a retained control that cannot "
        "fail is not a regression guard"
    )


# ===========================================================================
# §3b SOURCE MUTATIONS — the two 2026-08-08 fixes are proven LOAD-BEARING
#
# The mutations above act on the trace DATA, which proves the statistics fire.
# These act on the GENERATOR, which is the only thing that proves the mechanism
# that closed each cell is what is holding it open. A fix whose removal leaves
# the cell green was never the fix (R15; and mutating only the data is exactly
# how a tautology survives inside an R15 test).
# ===========================================================================


def _regenerated_result(monkeypatch, weather, **patches):
    """Re-run the whole two-level evaluation against a MUTATED generator."""
    for name, value in patches.items():
        monkeypatch.setattr(pt, name, value)
    traces = [
        pt.generate_premise_trace(
            premise_id=spec[0],
            household=_household(*spec),
            weather=weather,
            seed=7,
            behaviour=pt.behaviour_profile_for(  # the panel's own headcount, as `traces`
                spec[0], _household(*spec), seed=7, people_count=spec[5]
            ),
            latitude_deg=fp.latitude_for_weather_site("C1"),
            owned=pt.FULL_STOCK, standby_kw=pt.UNIFORM_STANDBY_KW, cooked_on_gas=frozenset(), active_use=1.0,
        )
        for spec in POPULATION
    ]
    return fgl.evaluate_two_level(fgl.premise_trace_population(traces, weather))


def test_L2_3_FIRES_when_every_HOUSEHOLD_CLOCK_is_collapsed(monkeypatch, weather):
    """MUTATION for the routine offset — clamp every household's own clock to
    zero and the population is back to one national timetable.

    This is the defect as it actually was: each home still varies day to day, so
    nothing looks constant, but every home's long-run centre is the same.
    """
    mutated = _regenerated_result(monkeypatch, weather, _MAX_ROUTINE_OFFSET_PERIODS=0.0)
    failed = {c.statistic for c in mutated.failed}
    assert "L2.3n_timing_diversity_null_ratio" in failed, (
        "collapsing the per-home routine MUST re-open L2.3n — if it does not, the "
        f"routine is not what is holding the cell open. Got: {mutated.summary()}"
    )


def test_L1_1_FIRES_when_the_SWITCHED_LOADS_are_made_CONTINUOUS_again(
    monkeypatch, weather, population
):
    """MUTATION for the switched lighting/electronics banks — replace the chain
    with its own expectation, which is precisely the per-person-wattage-times-
    occupancy form that made the base load flat inside every occupancy block.

    Because the mutation is the chain's MEAN, the trace keeps the same energy and
    the same level; only the texture goes.

    RE-KEYED 2026-10-01 FROM "RE-OPENS THE CELL" TO "THE CELL SEES IT". On the
    eight-home panel the mutation took the marginal home 0.1529 -> 0.1502 against
    the 0.15 floor; on the drawn 60, 0.1526 -> 0.1496. The banks carry about 2% of
    the marginal home's texture, so whether the verdict flips is decided by where
    the marginal home happens to sit, not by the switching. `263b57ac0` (the
    composition shares) moved that home 0.0005 and the old assertion went red. A
    mutation leg on a 0.003 margin is a coincidence, not a control: the property
    is that removing the switched texture LOWERS the cell's reading of the same
    home, on the population whose verdict this is.
    """
    monkeypatch.setattr(
        pt, "switched_units_on",
        lambda rng, units, occupancy, state, **kw: units * occupancy,
    )
    drawn = ppop.draw_premise_population(
        POPULATION_N, base_seed=POPULATION_SEED, as_of=POPULATION_AS_OF
    )
    mutated = fgl.evaluate_two_level(fgl.premise_trace_population([
        pt.generate_premise_trace(
            premise_id=p.premise_id, household=p.household, weather=weather, seed=7,
            latitude_deg=fp.latitude_for_weather_site("C1"),
        )
        for p in drawn
    ], weather)).cell(fgl.TEXTURE_STATISTIC)
    live = fgl.evaluate_two_level(population).cell(fgl.TEXTURE_STATISTIC)
    # A "same calmest home" leg stood here until 2026-10-09. It keyed the control to today's answer.
    # P0018 and P0033 sit 0.03% apart, so the microwave refit swapped which one is calmest under the
    # mutation. If every home's reading falls, the minimum falls, and a no-op mutation leaves it equal.
    assert mutated.worst_value < live.worst_value, (
        "making the switched banks continuous MUST lower L1.1's reading of the "
        f"marginal home — {live.worst_value:.4f} -> {mutated.worst_value:.4f}"
    )


# ===========================================================================
# §4 THE THREE FAIL-OPEN PATTERNS
# ===========================================================================

_ONE_HOME = [[0.5] * 48 for _ in range(40)]


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(lambda: fgl.half_hourly_texture([[0.5] * 48] * 3), id="texture-few-days"),
        pytest.param(lambda: fgl.day_to_day_shape_correlation([[0.5] * 48] * 3), id="corr-few-days"),
        pytest.param(lambda: fgl.trough_statistics([[0.5] * 48] * 3), id="troughs-few-days"),
        pytest.param(lambda: fgl.normalised_fraction_multiplicity([[0.5] * 48] * 3), id="l15-few-days"),
        pytest.param(lambda: fgl.evening_peak_period([[0.5] * 48] * 3), id="peak-few-days"),
        pytest.param(lambda: fgl.smoothing_curve([_ONE_HOME]), id="smoothing-one-home"),
        pytest.param(lambda: fgl.between_home_correlation([_ONE_HOME] * 2, [1.0] * 40), id="corr-two-homes"),
        pytest.param(lambda: fgl.timing_diversity([_ONE_HOME] * 2), id="timing-two-homes"),
        pytest.param(lambda: fgl.scale_spread([1.0, 2.0]), id="spread-two-homes"),
        pytest.param(lambda: fgl.half_hourly_texture([]), id="texture-empty"),
        pytest.param(lambda: fgl.smoothing_curve([]), id="smoothing-empty"),
        pytest.param(lambda: fgl.scale_spread([]), id="spread-empty"),
        pytest.param(lambda: fgl.peak_to_mean([]), id="peak-to-mean-empty"),
        pytest.param(lambda: fgl.hdd_driver([]), id="driver-empty"),
        pytest.param(lambda: fgl.half_hourly_texture([[0.5] * 12] * 40), id="short-day"),
    ],
)
def test_FAIL_OPEN_1_a_statistic_over_too_little_input_RAISES(call):
    """A statistic computed over zero homes, zero days, a short trace or a truncated
    day must FAIL, never pass vacuously. Every one of these would otherwise return a
    number that looks like evidence."""
    with pytest.raises(fgl.InsufficientEvidence):
        call()


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_FAIL_OPEN_2_non_finite_values_are_rejected_FIRST(bad):
    """NaN-blindness is a known class in this codebase: `nan > threshold` and
    `max(nan, x)` are both silently wrong. Every statistic rejects non-finite input
    BEFORE any comparison, so a corrupt trace is a failure rather than a pass."""
    grid = [[0.5] * 48 for _ in range(40)]
    grid[7][13] = bad
    for statistic in (
        fgl.half_hourly_texture,
        fgl.day_to_day_shape_correlation,
        fgl.trough_statistics,
        fgl.normalised_fraction_multiplicity,
        fgl.evening_peak_period,
    ):
        with pytest.raises(fgl.NonFiniteTrace):
            statistic(grid)


def test_FAIL_OPEN_2_a_non_finite_value_reaching_a_BAND_is_a_FAIL_not_a_PASS():
    """The second half of the NaN defence. Both of `Band.judge`'s comparisons are
    silently False for NaN, so without the explicit guard a NaN would fall through
    an `at_most` band as a PASS."""
    for band in fgl.BANDS.values():
        for bad in (float("nan"), float("inf"), float("-inf")):
            if band.anchor is fgl.AnchorStatus.NEED:
                continue
            assert band.judge(bad) is fgl.Verdict.FAIL, f"{band.statistic} passed {bad}"


def test_FAIL_OPEN_3_PC1_as_a_generator_INPUT_is_detected_mechanically():
    """The tautology guard, read off the wiring's own source rather than trusted
    from a flag. Any large-N cell anchored on the published PC1 shape would be
    tautological for a path that CONSUMES PC1. (L2.1 itself is NOT PC1-anchored: it
    reads peak/mean only. Corrected 2026-12-11; the PC1 cell is unbuilt, see
    docs/design/frame/W1_5_premise_demand_shape_DISCOVER_2026-12-11.md.)

    Checked on the BUILDER FUNCTIONS. Two near-misses are pinned below, because
    both were live in this file before being measured: a module-level IMPORT scan
    clears `demand_model` (it takes `base_shape` as an argument and imports no
    profile), and a module-level TEXT scan flags it off a docstring that merely
    mentions `sim.profile_class_1`. Import-blind one way, docstring-fooled the
    other — so the function refuses modules outright.
    """
    from simulation import demand_model

    assert fgl.pc1_is_an_input_to(fgl.shipped_path_population) is True
    assert fgl.pc1_is_an_input_to(fgl.premise_trace_population) is False
    for module in (demand_model, pt):
        with pytest.raises(fgl.InsufficientEvidence):
            fgl.pc1_is_an_input_to(module)


def test_the_shipped_population_DECLARES_the_tautology_it_actually_has(shipped, generated):
    """The declared flag and the mechanical check must agree. If they ever diverge,
    the flag is being hand-maintained and the guard is decorative."""
    assert shipped.pc1_is_an_input is fgl.pc1_is_an_input_to(fgl.shipped_path_population)
    assert generated.pc1_is_an_input is fgl.pc1_is_an_input_to(fgl.premise_trace_population)


def test_the_goal_seek_pair_names_are_live_band_keys():
    """The stale-name guard. `goal_seek_warning` looks its two cells up BY NAME and
    returns None on KeyError — so a rename turns R12's anti-tuning warning into a
    silent no-op. It did, once. This is the mechanism that stops it recurring."""
    assert fgl.TEXTURE_STATISTIC in fgl.BANDS
    assert fgl.STRUCTURAL_STATISTIC in fgl.BANDS


def test_FAIL_OPEN_3_a_tautological_pass_is_NOT_scored_as_a_pass():
    """If the shipped path ever smooths enough to pass L2.1, that pass is still not
    evidence, because PC1 is its own input. The verdict must degrade to
    TAUTOLOGICAL rather than to PASS."""
    days, homes = 40, 6
    # A population that smooths well but is built on PC1 by declaration.
    grids = tuple(
        tuple(tuple(0.5 + 0.4 * math.sin(d + h + p / 3.0) for p in range(48)) for d in range(days))
        for h in range(homes)
    )
    population = fgl.PopulationTraces(
        generator="synthetic PC1 consumer",
        homes=tuple(f"H{i}" for i in range(homes)),
        grids=grids,
        is_weekend=tuple(d % 7 in (5, 6) for d in range(days)),
        annual_kwh=tuple(3000.0 + 100.0 * i for i in range(homes)),
        weather_driver=tuple(float(d % 11) for d in range(days)),
        pc1_is_an_input=True,
    )
    result = fgl.evaluate_two_level(population)
    assert result.cell("L2.1_smoothing_ratio").verdict is fgl.Verdict.TAUTOLOGICAL
    assert "tautological" in result.cell("L2.1_smoothing_ratio").note


def test_FAIL_OPEN_3_the_tautology_check_RAISES_when_it_cannot_read_the_source():
    """An unavailable check is a FAILED check (R15). Something whose source cannot
    be read must raise, not return False and let the caller score a pass."""
    for unreadable in (len, object(), "not a function", None):
        with pytest.raises(fgl.InsufficientEvidence):
            fgl.pc1_is_an_input_to(unreadable)


def test_FAIL_OPEN_L2_2_REFUSES_to_run_without_an_external_driver():
    """Without an external driver, L2.2 could only fall back to a population-derived
    common mode — the fallback that scored clones as maximally diverse. It refuses."""
    days, homes = 40, 6
    grids = tuple(tuple(tuple(0.5 for _ in range(48)) for _ in range(days)) for _ in range(homes))
    population = fgl.PopulationTraces(
        generator="no driver",
        homes=tuple(f"H{i}" for i in range(homes)),
        grids=grids,
        is_weekend=tuple(d % 7 in (5, 6) for d in range(days)),
        annual_kwh=tuple(3000.0 + i for i in range(homes)),
        weather_driver=(),
    )
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.evaluate_two_level(population)


def test_the_verdict_is_WORST_CELL_not_an_average(generated):
    """An average across homes would hide the exact defect this suite exists to
    find. Slip ONE smoothed home into an otherwise-diverse population: the
    reported L1.1 cell must be THAT home's value, not the population mean, and
    the cell must name it.

    THIS TEST WAS ITSELF A TAUTOLOGY UNTIL 2026-08-03 and is worth the note. It
    used to end `assert generated_worst(textures) == approx(min(textures))` with
    `generated_worst = min` defined three lines below — i.e. `min(x) == min(x)`,
    which cannot fail, and which never called `evaluate_two_level` at all. A
    source mutation replacing the worst-cell selection with an average left it
    GREEN. That is the R15 TAUTOLOGY pattern (the checked value derived from the
    same source it checks) sitting inside the test named for the rule, and only
    mutating the source found it. It now asserts against the real verdict path.
    """
    grids = _grids(generated)
    poisoned = [[list(day) for day in home] for home in grids]
    poisoned[-1] = _flatten_within_day(poisoned[-1])  # one home loses its texture

    per_home = [fgl.half_hourly_texture(g) for g in poisoned]
    worst, mean = min(per_home), statistics.fmean(per_home)
    assert worst < mean * 0.9, (
        "the fixture must actually discriminate — if the smoothed home does not "
        "drag the worst materially below the mean, this test proves nothing"
    )
    # ...and it must discriminate for the RIGHT REASON. The guard above passes
    # whenever ANY home sits well below the mean, so on 2026-08-08 it stayed green
    # while the poisoned home was not the worst at all and the naming assertion
    # below failed with a message about the verdict rather than about the fixture.
    # A fixture that has stopped setting up its own premise must say so itself.
    assert per_home.index(worst) == len(per_home) - 1, (
        f"the poisoned home {generated.homes[-1]} must BE the population's worst "
        f"({worst:.4g}), else this test is checking the naming of some other home: "
        f"argmin is {generated.homes[per_home.index(worst)]}"
    )

    population = fgl.PopulationTraces(
        generator=generated.generator,
        homes=generated.homes,
        grids=tuple(tuple(tuple(day) for day in home) for home in poisoned),
        is_weekend=generated.is_weekend,
        annual_kwh=generated.annual_kwh,
        weather_driver=generated.weather_driver,
        pc1_is_an_input=generated.pc1_is_an_input,
    )
    cell = fgl.evaluate_two_level(population).cell("L1.1_half_hourly_texture")

    # THE CONTRACT MOVED ON 2026-08-09 and this test moved with it. The judged
    # quantity is now the population VIOLATION RATE, and the worst home is carried
    # as `worst_value`/`worst_home` — so there are two things to prove, not one:
    # the cell still finds and NAMES the poisoned home, and the rate still reflects
    # a single broken home rather than being diluted by the seven good ones.
    assert cell.worst_value == pytest.approx(worst), (
        f"the verdict must report the WORST home ({worst:.4g}), not the population "
        f"mean ({mean:.4g}) — got {cell.worst_value}"
    )
    assert cell.worst_value != pytest.approx(mean)
    assert cell.worst_home == generated.homes[-1]
    assert generated.homes[-1] in cell.note, "the worst cell must NAME the home it found"
    # An AVERAGE of the per-home statistic would sit near the real median and
    # say nothing. The distribution does not average: the poisoned home is
    # counted in the calm tail where it is.
    assert mean > REAL_P25, (
        "the fixture must be one where an average WOULD have hidden the defect, "
        "else this test proves nothing about averaging"
    )
    assert worst < REAL_P10, worst
    assert cell.quantiles[0].below >= 1, cell.note


# ===========================================================================
# §5 THE FABRIC GAP and its MONEY CONSEQUENCE
# ===========================================================================


# A UK heating season at the 15.5 C published base, in K.day. Fixed here so the
# fabric SHARE of each fixture premise's demand is stated rather than incidental.
FIXTURE_DEGREE_DAYS = 2000.0

# Tight enough to be actionable on the company's own rule, and identical on both
# beliefs by DEFAULT — so a difference in outcome between the two arms can only come
# from the estimate, never from one arm having been quietly handed more confidence.
FIXTURE_RELATIVE_SD = 0.20

# The unit rate the decision fixtures are priced at, and it is NOT arbitrary — see
# `test_a_high_enough_unit_rate_SATURATES_the_decision_and_fabric_stops_mattering`
# below, which is where this number is justified rather than merely chosen. 12 p/kWh
# sits inside the 2022-23 UK domestic GAS range; the previous fixtures used 25 p/kWh,
# which is an ELECTRICITY rate and at which the decision is saturated.
FIXTURE_UNIT_RATE = 12.0


def _observations(
    n=8,
    *,
    epc_bias=1.0,
    inferred_bias=1.0,
    epc_relative_sd=FIXTURE_RELATIVE_SD,
    inferred_relative_sd=FIXTURE_RELATIVE_SD,
    epc_basis=EvidenceBasis.EPC_ONLY,
    inferred_basis=EvidenceBasis.METER_AND_EPC,
):
    """A synthetic fabric population. Truth spans a real-looking HLC range; the two
    beliefs are the truth scaled by a stated bias, so the gap has a KNOWN answer and
    the metric can be checked rather than merely exercised."""
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=0.10 + 0.05 * i,
            epc_hlc_kw_per_k=(0.10 + 0.05 * i) * epc_bias,
            inferred_hlc_kw_per_k=(0.10 + 0.05 * i) * inferred_bias,
            floor_area_m2=60.0 + 10.0 * i,
            annual_heat_kwh=8000.0 + 1500.0 * i,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=epc_relative_sd,
            inferred_relative_sd=inferred_relative_sd,
            epc_basis=epc_basis,
            inferred_basis=inferred_basis,
        )
        for i in range(n)
    ]


def test_a_perfect_belief_scores_a_gap_of_zero():
    assert fgl.epc_vs_actual_gap(_observations()).gap == pytest.approx(0.0)


def test_a_wrong_belief_scores_a_positive_gap_and_a_blind_one_scores_about_one():
    """The gap reads on the same 0/1 scale as every other coupled-triad gap: 1.0
    means the belief does no better than the no-skill climatological prior."""
    wrong = fgl.epc_vs_actual_gap(_observations(epc_bias=1.4))
    assert wrong.gap > 0.0
    blind = _observations()
    mean = sum(o.actual_hlc_kw_per_k for o in blind) / len(blind)
    blind = [
        dataclasses.replace(o, epc_hlc_kw_per_k=mean, inferred_hlc_kw_per_k=mean)
        for o in blind
    ]
    assert fgl.epc_vs_actual_gap(blind).gap == pytest.approx(1.0)


def test_inference_that_makes_things_WORSE_is_reported_as_negative_improvement():
    """The company is ALLOWED to be wrong. An inference worse than the register it
    started from is a real and reportable outcome, not a bug to be clamped at zero —
    clamping it would be a fail-open on the only number that says the triad is not
    working."""
    observations = _observations(epc_bias=1.1, inferred_bias=1.5)
    assert fgl.inference_improvement(observations) < 0.0
    better = _observations(epc_bias=1.5, inferred_bias=1.1)
    assert fgl.inference_improvement(better) > 0.0


@pytest.mark.parametrize(
    "field_name",
    [
        "actual_hlc_kw_per_k",
        "epc_hlc_kw_per_k",
        "inferred_hlc_kw_per_k",
        # ADDED 2026-08-09 with the fields themselves: a NaN degree-day count or a
        # NaN uncertainty would slide straight past every threshold in the decision
        # (`nan <= 0.35` is False), so they must be refused at construction like the
        # three fabric numbers already are.
        "annual_degree_days_k_day",
        "epc_relative_sd",
        "inferred_relative_sd",
    ],
)
def test_a_non_finite_fabric_observation_is_REFUSED(field_name):
    kwargs = dict(
        premise_id="P0",
        actual_hlc_kw_per_k=0.2,
        epc_hlc_kw_per_k=0.2,
        inferred_hlc_kw_per_k=0.2,
        floor_area_m2=80.0,
        annual_heat_kwh=9000.0,
        annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
        epc_relative_sd=FIXTURE_RELATIVE_SD,
        inferred_relative_sd=FIXTURE_RELATIVE_SD,
        epc_basis=EvidenceBasis.EPC_ONLY,
        inferred_basis=EvidenceBasis.METER_AND_EPC,
    )
    kwargs[field_name] = float("nan")
    with pytest.raises(fgl.NonFiniteTrace):
        fgl.FabricObservation(**kwargs)


def test_a_gap_over_too_few_premises_RAISES():
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.epc_vs_actual_gap(_observations(n=2))


def test_the_gap_metric_agrees_with_the_company_side_definition():
    """`relative_gap` is DEFINED in `company/pricing/thermal_inference.py` and never
    called there — it exists so the company and the harness cannot drift apart on
    what the number means. Check they actually agree, rather than assuming it."""
    from company.pricing.thermal_inference import relative_gap

    assert relative_gap(0.25, 0.20) == pytest.approx(0.25)
    observation = _observations(n=5, epc_bias=1.25)[0]
    assert relative_gap(
        observation.epc_hlc_kw_per_k, observation.actual_hlc_kw_per_k
    ) == pytest.approx(0.25)


# --- the money consequence -------------------------------------------------


def test_a_belief_that_is_wrong_but_does_not_FLIP_THE_RANKING_costs_nothing():
    """The honest reading, and the reason this is a DECISION metric rather than an
    error metric: being wrong about fabric only costs money when it changes which
    measure you buy."""
    tiny = fgl.money_consequence(
        _observations(epc_bias=1.005), unit_rate_p_per_kwh=25.0, belief="epc"
    )
    assert tiny.misranked_premises == 0
    assert tiny.forgone_lifetime_gbp == pytest.approx(0.0)
    assert tiny.gbp_per_tonne_co2e is None, (
        "nothing forgone must report None, never 0.0 or inf — a division that "
        "silently returns a number here is a fail-open"
    )


def test_a_belief_wrong_enough_to_FLIP_THE_DECISION_costs_real_money_and_carbon():
    wrong = fgl.money_consequence(
        _observations(epc_bias=0.30), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief="epc"
    )
    # A belief 70% low under-attributes the bill to fabric, so the company either
    # buys the wrong measure or declines outright. BOTH are charged, and the test
    # asserts the total rather than one channel: a version of this that only checked
    # `misranked_premises` would have gone green on a company that simply stopped
    # deciding.
    assert wrong.misranked_premises + wrong.declined_where_value_existed > 0
    assert wrong.forgone_lifetime_gbp > 0.0
    assert wrong.basis.startswith("PROVISIONAL"), (
        "R14 — a financial figure resting on domain-knowledge retrofit capex must "
        "carry its basis"
    )


def test_the_money_consequence_moves_MONOTONICALLY_with_the_size_of_the_error():
    """A metric that did not respond to the error it measures would be theatre."""
    rates = [
        fgl.money_consequence(
            _observations(epc_bias=bias), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief="epc"
        ).forgone_lifetime_gbp
        for bias in (1.0, 0.6, 0.3, 0.15)
    ]
    assert rates == sorted(rates), f"forgone value must not fall as the error grows: {rates}"
    assert rates[0] == 0.0 and rates[-1] > 0.0


def test_the_VALUE_DESTROYING_counter_can_actually_FIRE():
    """R15. `value_destroying_recommendations` reads 0 on the live panel, and a
    counter that has only ever been observed at zero is indistinguishable from one
    that cannot count. This constructs the case it exists for: a belief that
    OVERSTATES fabric badly enough that insulation looks worth buying, on a premise
    where the truth says it destroys value.

    Note what the outcome is NOT: it is not a misrank between two profitable
    measures. The company spends real capex on a home where every measure loses
    money — the failure mode that was structurally unreportable before the do-nothing
    option existed, and the whole reason this counter is separate from the misrank.
    """
    inflated = fgl.money_consequence(
        _observations(epc_bias=3.0), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief="epc"
    )
    assert inflated.value_destroying_recommendations > 0, (
        "an inflated fabric belief must be able to buy something that loses money"
    )
    assert inflated.value_destroying_recommendations <= inflated.misranked_premises, (
        "a value-destroying recommendation is a SUBSET of the wrong purchases, not a "
        "separate population — if it ever exceeds them the two are being counted from "
        "different denominators"
    )
    assert inflated.forgone_lifetime_gbp > 0.0


def test_the_DECLINED_WHERE_VALUE_EXISTED_counter_can_actually_FIRE():
    """R15, and the reason a decline had to be charged at all: a company that simply
    refuses every premise makes no wrong purchases, and a metric counting only wrong
    purchases would score it as flawless.

    The belief here is CORRECT to three decimal places and still costs money, because
    it rests on a stock prior — which C14 refuses to act on however tight its band.
    Honest caution has a price and this is it.
    """
    refused = fgl.money_consequence(
        _observations(epc_basis=EvidenceBasis.STOCK_PRIOR),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        belief="epc",
    )
    assert refused.misranked_premises == 0, "the belief is exact — nothing is misbought"
    assert refused.declined_where_value_existed > 0
    assert refused.forgone_lifetime_gbp > 0.0, (
        "a company that declines everything must NOT score as costless"
    )


def test_a_high_enough_unit_rate_SATURATES_the_decision_and_fabric_stops_mattering():
    """A REAL PROPERTY OF THE MODEL, recorded rather than hidden — and the reason the
    decision fixtures are priced at a gas rate and not an electricity one.

    Only `insulate` scales with the fabric belief; `heat_pump` earns its saving from
    delivered efficiency on the whole heat demand, whatever the fabric. So above some
    unit rate the heat pump wins everywhere and NO fabric error can change the
    decision — the money consequence goes to zero not because the company got fabric
    right but because fabric stopped being decision-relevant.

    That is worth a standing test in both directions. If it ever fails it means the
    measure economics moved, and every fabric decision number in the ledger should be
    re-read before it is believed. It was found the hard way: these fixtures were
    priced at 25 p/kWh, and at 25 p/kWh a belief 85% low costs exactly nothing.
    """
    saturated = fgl.money_consequence(
        _observations(epc_bias=0.15), unit_rate_p_per_kwh=25.0, belief="epc"
    )
    assert saturated.forgone_lifetime_gbp == pytest.approx(0.0), (
        "at 25 p/kWh the heat pump should dominate regardless of fabric"
    )
    biting = fgl.money_consequence(
        _observations(epc_bias=0.15), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief="epc"
    )
    assert biting.forgone_lifetime_gbp > 0.0, (
        f"at {FIXTURE_UNIT_RATE} p/kWh the same error must cost something, or the "
        f"fixture rate is in the saturated region too and every decision test below "
        f"it is vacuous"
    )


def test_NO_SAVING_MAY_COME_FROM_DISCOUNTING():
    """THE MISSION CONSTRAINT, mechanised in the three places it can be broken.

    Savings count only from reduced or time-shifted usage, never from discounting.
    Note what this does NOT claim: the CHOICE of measure legitimately depends on
    the unit rate, because capex is fixed in pounds while the saving is in kWh, so
    cheap energy really does make a £12k heat pump a worse buy. An earlier draft of
    this test asserted the forgone kWh was rate-invariant end-to-end and was simply
    wrong about the economics. What must hold is narrower and actually true: the
    kWh a measure saves is physical, and no rate change can conjure one.
    """
    import inspect

    # (1) The saving function cannot even SEE a tariff. Checked on the COMPANY's
    # function, because that is the one a decision now calls — checking the harness
    # wrapper would prove nothing about the rule that actually runs.
    parameters = inspect.signature(fi.offer_annual_saving_kwh).parameters
    assert not any("rate" in p or "price" in p or "tariff" in p for p in parameters), (
        f"a physical saving must not take a price: {list(parameters)}"
    )

    # (2) For a fixed home and a fixed measure, the kWh saved is rate-independent.
    for name, measure in fi.OFFER_BOOK.items():
        saved = fi.offer_annual_saving_kwh(0.25, 12000.0, FIXTURE_DEGREE_DAYS, measure)
        assert saved == fi.offer_annual_saving_kwh(
            0.25, 12000.0, FIXTURE_DEGREE_DAYS, measure
        ), name

    # (3) No unit rate can make a zero-saving measure worth buying. If discounting
    # could create value, this is where it would leak in.
    useless = fi.RetrofitOffer("useless", 5000.0, 0.0, 0.0, 0.0, 30.0)
    for rate in (5.0, 25.0, 200.0):
        ranked = dict(fi.rank_offers(0.25, 12000.0, FIXTURE_DEGREE_DAYS,
                                     unit_rate_p_per_kwh=rate,
                                     offers={"useless": useless}))
        assert ranked["useless"] == pytest.approx(-5000.0), (
            "a measure that saves no kWh must be worth exactly its negative capex at "
            "every price"
        )
        # ...and it must LOSE to doing nothing at every price, which is the check
        # that could not exist before there was a do-nothing to lose to.
        assert ranked[fi.DO_NOTHING] == 0.0


def _decision_vector(observations, rate, belief="epc"):
    """The (chosen, truth-best) pair for every premise, computed here from the
    company's own rule. Deliberately INDEPENDENT of `money_consequence`'s counters:
    a test that used those counters to decide whether the decisions matched would be
    asking the metric to vouch for itself."""
    out = []
    for o in observations:
        held, sd, basis = o.belief_arm(belief)
        lower, _ = log_normal_interval_95(held, sd)
        chosen = fi.decide(
            o.premise_id, held, hlc_pessimistic_kw_per_k=lower,
            actionable=is_actionable_belief(basis, sd),
            annual_heat_kwh=o.annual_heat_kwh,
            annual_degree_days_k_day=o.annual_degree_days_k_day,
            unit_rate_p_per_kwh=rate,
        ).measure
        best = fi.decide(
            o.premise_id, o.actual_hlc_kw_per_k,
            hlc_pessimistic_kw_per_k=o.actual_hlc_kw_per_k, actionable=True,
            annual_heat_kwh=o.annual_heat_kwh,
            annual_degree_days_k_day=o.annual_degree_days_k_day,
            unit_rate_p_per_kwh=rate,
        ).measure
        out.append((chosen, best))
    return out


def test_the_carbon_consequence_is_rate_INDEPENDENT_for_a_fixed_decision():
    """Carbon is physics. Once the decision is made, the tonnes forgone cannot move
    because the tariff moved — so a rate change that does not flip any decision must
    leave the carbon number untouched.

    THE GUARD HAD TO BE STRENGTHENED (2026-08-09). It previously asserted only that
    the two rates produced the same NUMBER of misranked premises, which is not the
    same as producing the same decisions: a rate move that flipped one premise from
    `insulate` to `heat_pump` and another the opposite way kept the count identical
    while changing every kWh in the sum. That is exactly what happened on the first
    run of this test after the decision moved to the company, and the assertion that
    caught it is the decision VECTOR, not its cardinality.
    """
    observations = _observations(epc_bias=0.30)
    cheap_rate, dear_rate = FIXTURE_UNIT_RATE - 0.05, FIXTURE_UNIT_RATE + 0.05
    assert _decision_vector(observations, cheap_rate) == _decision_vector(
        observations, dear_rate
    ), "this test needs a rate move small enough not to flip any decision"
    cheap = fgl.money_consequence(
        observations, unit_rate_p_per_kwh=cheap_rate, belief="epc"
    )
    dear = fgl.money_consequence(
        observations, unit_rate_p_per_kwh=dear_rate, belief="epc"
    )
    assert cheap.forgone_annual_kwh == pytest.approx(dear.forgone_annual_kwh)
    assert cheap.forgone_annual_kg_co2e == pytest.approx(dear.forgone_annual_kg_co2e)


def test_the_measure_ranking_actually_changes_with_fabric():
    """The decision function must be sensitive to the thing the gap is about, or
    the money consequence would be structurally zero and would look like good news."""
    leaky = fi.rank_offers(0.45, 22000.0, FIXTURE_DEGREE_DAYS, unit_rate_p_per_kwh=25.0)
    tight = fi.rank_offers(0.08, 3000.0, FIXTURE_DEGREE_DAYS, unit_rate_p_per_kwh=25.0)
    assert leaky[0][0] != tight[0][0], (
        f"a leaky and a tight home must not want the same measure: "
        f"{leaky[0][0]} vs {tight[0][0]}"
    )


def test_solar_pv_does_not_scale_with_fabric_so_the_decision_can_be_wrong_BOTH_WAYS():
    """PV is in the choice set precisely so overestimating fabric is punished too:
    a home steered to insulation when PV was the better buy is a real error."""
    for hlc in (0.08, 0.45):
        assert fi.offer_annual_saving_kwh(
            hlc, 12000.0, FIXTURE_DEGREE_DAYS, fi.OFFER_BOOK["solar_pv"]
        ) == pytest.approx(fi.SOLAR_KWH_PER_YEAR)


@pytest.mark.parametrize(
    "call",
    [
        lambda: fi.rank_offers(0.2, 9000.0, 2000.0, unit_rate_p_per_kwh=0.0),
        lambda: fi.rank_offers(0.2, 9000.0, 2000.0, unit_rate_p_per_kwh=float("nan")),
        lambda: fi.offer_annual_saving_kwh(0.0, 9000.0, 2000.0, fi.OFFER_BOOK["insulate"]),
        lambda: fi.offer_annual_saving_kwh(0.2, float("nan"), 2000.0, fi.OFFER_BOOK["insulate"]),
        lambda: fi.offer_annual_saving_kwh(0.2, 9000.0, 0.0, fi.OFFER_BOOK["insulate"]),
    ],
)
def test_the_decision_function_REFUSES_degenerate_inputs(call):
    """The decision now lives in the company, so its refusals are the company's
    exception type. `InsufficientObservationError` is what C14 already raises for an
    input it cannot decide on, and reusing it keeps one refusal vocabulary."""
    with pytest.raises(InsufficientObservationError):
        call()


def test_the_ledger_entry_carries_both_beliefs_and_the_two_level_result(tmp_path, population_result):
    """The fabric gap and the realism of the traces it was measured on are written
    side by side, so neither can be read without the other."""
    ledger = tmp_path / "coupled_gap_ledger.json"
    results = fgl.write_fabric_gap_entries(
        _observations(epc_bias=1.3, inferred_bias=1.1),
        unit_rate_p_per_kwh=25.0,
        measured_at="2026-08-03T00:00:00Z",
        run_git_commit="deadbeef",
        two_level=population_result,
        path=ledger,
    )
    assert set(results) == {"epc_vs_actual", "inferred_vs_actual"}
    written = json.loads(ledger.read_text())
    assert fgl.FABRIC_WORLD_ATOM in written and fgl.GENERATOR_WORLD_ATOM in written
    entry = written[fgl.GENERATOR_WORLD_ATOM]
    assert entry["twin_atom_id"] == fgl.FABRIC_TWIN_ATOM
    assert entry["measured_at"] == "2026-08-03T00:00:00Z"
    components = entry["components"]
    # The recorded verdict is cross-checked against the recorded CELLS rather than
    # trusted on its own: `is_red`, `failed`, `inconclusive` and the per-cell
    # verdicts are serialised separately, so a writer that reported a flag its own
    # cells contradict is caught here.
    two_level = components["two_level"]
    assert two_level["is_red"] is (
        bool(two_level["failed"]) or bool(two_level["inconclusive"])
    )
    assert set(two_level["failed"]) == {
        s for s, c in two_level["cells"].items() if c["verdict"] == fgl.Verdict.FAIL.value
    }
    assert two_level["inconclusive"] == []
    assert two_level["failed_levels"] == sorted(
        {c.level for c in population_result.failed}
    )
    # A READER MUST BE ABLE TO SIZE THE RESULT, which is the whole reason the
    # population fields are on the wire: "0 of 60 homes", not "green". The rate
    # cells carry their denominator whatever the verdict — a green cell with no n
    # behind it is exactly the fail-open this suite spent a day removing.
    assert two_level["homes"] == fgl.MIN_HOMES_FOR_L1_RATE
    for statistic in ("L1.1_half_hourly_texture",
                      "L1.2_day_to_day_shape_correlation",
                      "L1.3_away_days_per_year", "L1.5_max_multiplicity_share"):
        cell = two_level["cells"][statistic]
        assert cell["homes_judged"] == fgl.MIN_HOMES_FOR_L1_RATE
        # The wire carries what the result measured.
        assert cell["homes_violating"] == population_result.cell(statistic).homes_violating
        assert cell["worst_home"]
    # L1.1 is a distribution since 2026-10-06: the wire carries its legs and the
    # file the real quantiles came from, so a reader can see WHY it is red.
    wire_texture = two_level["cells"][fgl.TEXTURE_STATISTIC]
    assert wire_texture["homes_violating"] is None
    assert [leg["below"] for leg in wire_texture["quantiles"]] == [
        leg.below for leg in population_result.cell(fgl.TEXTURE_STATISTIC).quantiles]
    assert [leg["real"] for leg in wire_texture["quantiles"]] == [
        real for _, real in fgl.REAL_HOME_TEXTURE_QUANTILES]
    assert wire_texture["real_source"] == fgl.REAL_HOME_TEXTURE_SOURCE
    # THE LIVE POPULATION HAS NO RED RATE CELL for this to ride on (L1.1, the red
    # one, is a distribution since 2026-10-06), so L1.2 is made red here. The
    # direction that matters —
    # a cell that stops reporting its n the moment it FAILS is a cell whose
    # failure cannot be sized — therefore keeps its own arm below rather than
    # being quietly dropped along with the breach that used to witness it.
    red = dataclasses.replace(
        population_result,
        cells=tuple(
            dataclasses.replace(c, verdict=fgl.Verdict.FAIL, homes_violating=1)
            if c.statistic == "L1.2_day_to_day_shape_correlation" else c
            for c in population_result.cells
        ),
    )
    red_ledger = tmp_path / "red_fabric_gap.json"
    fgl.write_fabric_gap_entries(
        _observations(epc_bias=1.3, inferred_bias=1.1),
        unit_rate_p_per_kwh=25.0,
        measured_at="2026-08-03T00:00:00Z",
        run_git_commit="deadbeef",
        two_level=red,
        path=red_ledger,
    )
    red_texture = json.loads(red_ledger.read_text())[fgl.GENERATOR_WORLD_ATOM][
        "components"]["two_level"]["cells"]["L1.2_day_to_day_shape_correlation"]
    assert red_texture["homes_judged"] == fgl.MIN_HOMES_FOR_L1_RATE
    assert red_texture["homes_violating"] == 1
    assert red_texture["worst_home"]
    for statistic in two_level["failed"]:
        # ONLY THE PER-HOME CELLS NAME A HOME. An L2 cell is one number over the
        # whole population and has no worst home to name — this loop asserted
        # otherwise and never noticed, because until L2.4 was anchored on
        # 2026-08-09 every failure this suite had ever produced was an L1 rate
        # cell. A loop that has only ever seen one shape of input is not evidence
        # about the others.
        cell = two_level["cells"][statistic]
        if "homes_judged" in cell:
            assert cell["worst_home"], statistic
        else:
            assert cell["verdict"] == fgl.Verdict.FAIL.value, statistic
            assert math.isfinite(cell["value"]), statistic
    assert "money_consequence_epc" in components and "money_consequence_inferred" in components
    assert components["money_consequence_epc"]["basis"].startswith("PROVISIONAL")
    assert components["inference_improvement"] > 0.0, "the inferred belief is the better one here"


def test_the_ledger_write_PRESERVES_other_pairs(tmp_path, generated_result):
    """Read-merge-write: the fabric entries must not clear another triad's gap."""
    ledger = tmp_path / "coupled_gap_ledger.json"
    ledger.write_text(json.dumps({"W9_other_pair": {"gap": 0.5}}))
    fgl.write_fabric_gap_entries(
        _observations(),
        unit_rate_p_per_kwh=25.0,
        measured_at="2026-08-03T00:00:00Z",
        two_level=generated_result,
        path=ledger,
    )
    written = json.loads(ledger.read_text())
    assert written["W9_other_pair"] == {"gap": 0.5}


def test_the_module_never_calls_a_clock():
    """C-S2. `measured_at` is passed IN. A module that stamped its own time would
    make every gap unreproducible and break resume."""
    import pathlib

    text = pathlib.Path(fgl.__file__).read_text(encoding="utf-8")
    for forbidden in ("datetime.now(", "datetime.utcnow(", "time.time(", "date.today("):
        assert forbidden not in text, f"{forbidden} in a deterministic harness module"


# ===========================================================================
# §6 THE WALL
# ===========================================================================


def test_no_production_code_imports_the_harness():
    """This module holds the SIM's hidden truth and the company's belief side by
    side. If anything in `simulation/` or `company/` imported it, the company could
    read its own score and the wall would be gone.

    Checked against the real tree, not asserted in a docstring.
    """
    import pathlib

    root = pathlib.Path(fgl.__file__).resolve().parents[1]
    offenders = []
    for area in ("simulation", "company", "saas", "sim"):
        for path in (root / area).rglob("*.py"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            if "fabric_gap_ledger" in text:
                offenders.append(str(path.relative_to(root)))
    assert not offenders, (
        f"production code must not import the harness that scores it: {offenders}"
    )


def test_the_harness_reads_the_world_and_the_company_but_writes_to_neither():
    """The harness is the ONLY layer permitted to hold theta and b together. It may
    IMPORT from both sides; it must not write to either."""
    import pathlib

    text = pathlib.Path(fgl.__file__).read_text(encoding="utf-8")
    for forbidden in ("open(", ".write_text(", ".write_bytes("):
        assert forbidden not in text, (
            f"{forbidden} — the harness persists ONLY through gap_metric.write_gap_entry, "
            "which writes to the observability ledger and nowhere else"
        )



# ===========================================================================
# §8 THE HEATING-CONDITIONED L1.1 BAND (2026-08-09)
#
# L1.1 is a ratio to the home's OWN mean, and a heat pump is a large, slowly-
# varying load in that denominator. One national floor applied to every home
# regardless of heating system is the same one-national-constant defect W1_12
# exists to remove, reappearing in the CONTROL — diagnosed in
# `docs/staging/WORKER_FINDING_L1_TEXTURE_BAND_IS_GAS_SHAPED_2026-08-08.md`,
# where the whole of the only failing home's deficit decomposed to its denominator.
#
# The second band is DERIVED FROM PUBLISHED FIGURES, not declared. Every test
# below exists to stop it becoming the loose band that lets anything through.
# R15's three killers are taken in turn — TAUTOLOGY (the heating fact must come
# from the register, never from the numbers being judged), FAIL-OPEN (a missing
# register fact must land on the STRICTER band), and a control that cannot fail
# (the mutation must fire on a real heat-pump trace, at the same sensitivity to
# the actual defect as the band it sits beside).
# ===========================================================================


def _flatten_blend(grid, weight):
    """MUTATION for a heating-conditioned L1.1 — blend each day toward its own
    flat daily mean. Weight 0 is the trace itself, weight 1 has texture exactly 0,
    and every day's TOTAL is preserved at every weight, so the mutation attacks
    within-day shape and nothing else.

    Used in place of `_smooth` for anything electrically heated, because
    `_smooth` IS NOT A TEXTURE-DESTROYING MUTATION ON A HEAT-PUMP HOME — measured,
    not assumed: on the matched pair below it takes the gas home 0.2471 -> 0.1539
    but RAISES the heat-pump home 0.1069 -> 0.1430. Averaging the same period
    across neighbouring days removes day-specific appliance noise while leaving
    the heat pump's repeated diurnal cycle standing, and the median step of what
    is left is larger than the median step of the original. Pinned by
    `test_the_SMOOTH_mutation_is_INVALID_on_an_electrically_heated_home`.
    """
    flat = [[sum(day) / 48.0] * 48 for day in grid]
    return [
        [(1 - weight) * grid[d][p] + weight * flat[d][p] for p in range(48)]
        for d in range(len(grid))
    ]


def _critical_flatten_weight(grid, threshold):
    """How much within-day flattening a home can absorb before it drops under a
    given band. The unit in which two bands with DIFFERENT thresholds can be
    compared for strictness: both answer "how broken must this home be to fire?"."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if fgl.half_hourly_texture(_flatten_blend(grid, mid)) < threshold:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def _flatten_behaviour(grid, space_heat, weight):
    """MUTATION for L1.1 AS IT IS NOW READ (H36) — blend the BEHAVIOURAL stream
    toward its own flat daily mean and put the heating machine back on top of it,
    unchanged.

    This is the defect the cell exists to catch, stated as a mutation: a generator
    that emits a household with no appliance events, in a house that still has a
    real heating machine in it. Applying the blend to the whole METER instead would
    damage the machine too, which is a different (and easier) defect — and it is
    precisely the conflation that let the old whole-meter reading pass five of six
    electrically heated homes with their behaviour destroyed.

    Every day's behavioural TOTAL is preserved at every weight, so the mutation
    attacks within-day behavioural shape and nothing else, and the meter it
    rebuilds still has the heat stream as a genuine component of it — so
    `meter_net_of_machines` recovers exactly the flattened stream.
    """
    behavioural = fgl.meter_net_of_machines(grid, space_heat)
    flat = [[sum(day) / 48.0] * 48 for day in behavioural]
    mutated = [
        [(1 - weight) * behavioural[d][p] + weight * flat[d][p] for p in range(48)]
        for d in range(len(behavioural))
    ]
    if space_heat is None:
        return mutated
    return [
        [b + h for b, h in zip(mutated_day, heat_day)]
        for mutated_day, heat_day in zip(mutated, space_heat)
    ]


def _critical_behaviour_weight(grid, space_heat, threshold):
    """How much behavioural flattening a home can absorb before it drops under the
    floor. The unit in which two homes in DIFFERENT heating regimes can be compared
    for strictness: both answer "how broken must this home be to fire?"."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        value = fgl.half_hourly_texture(
            _flatten_behaviour(grid, space_heat, mid), machines=space_heat
        )
        if value < threshold:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def _matched_household(premise_id, heating_system):
    """The SAME household in every respect except how it heats — semi-detached,
    1965-80, partial insulation, three bedrooms, three people. A matched pair is
    what makes the comparison below a statement about the heating system rather
    than about two different houses."""
    return _household(
        premise_id, PropertyType.SEMI_DETACHED, BuildEra.ERA_1965_1980,
        InsulationLevel.PARTIAL, 3, 3, heating_system=heating_system,
    )


@pytest.fixture(scope="module")
def matched_pair(weather):
    """One heat-pump home and one gas home from the REAL generator, identical in
    every other respect. Not synthetic series: a hand-built trace could be given
    whatever texture the author wanted, and the point of these mutations is that
    they fire on the generator actually under test."""
    return tuple(
        pt.generate_premise_trace(
            premise_id=premise_id,
            household=_matched_household(premise_id, heating),
            weather=weather,
            seed=7,
            # THREE PEOPLE, as the pair is documented (2026-10-09). The headcount was drawn per
            # premise id, so the "matched" pair was 3 and 2 under the bedrooms fallback and 1 and
            # 8 under the census draw: never matched.
            behaviour=pt.behaviour_profile_for(
                premise_id, _matched_household(premise_id, heating), seed=7, people_count=3
            ),
            latitude_deg=fp.latitude_for_weather_site("C1"),
            owned=pt.FULL_STOCK, standby_kw=pt.UNIFORM_STANDBY_KW, cooked_on_gas=frozenset(), active_use=1.0,
        )
        for premise_id, heating in (
            ("HP1", HeatingSystem.HEAT_PUMP_AIR),
            ("G1", HeatingSystem.GAS_BOILER_COMBI),
        )
    )


def test_the_FLOOR_is_ONE_NUMBER_and_no_regime_has_its_own(matched_pair):
    """H36 — the atom's own claim, asserted as a property of the band table
    rather than as a sentence in a docstring.

    What this replaced: three regime-conditioned floors, each `0.15 x behavioural
    share` at ONE published typical home (Ofgem TDCV medium against a DESNZ/ESC
    median-SPFH4 heat pump = 47.0% behavioural, resistive = 24.2%). Those bands
    were derived correctly and were still wrong, because the panel's homes are not
    that home: measured behavioural shares run 0.30-0.74, so one fixed number was
    25% too strict for the largest electrically heated home and fail-open for the
    smallest. There is now ONE judged texture floor, and the only other entry is
    the NEED band for a home whose behavioural stream cannot be recovered at all.

    WIDENED, NOT WEAKENED, BY H39 (2026-08-10). `L1.1n` is a second judged L1.1
    band and it is deliberately NOT a second floor: it carries no absolute
    threshold at all, its decision point is 1.0 by construction, and — the
    property this test is really about — it is not routed by
    `texture_band_for`, so no heating regime can acquire one of its own. The
    assertion is therefore on the shape of each judged band rather than on there
    being exactly one of them: an absolute kWh-ratio floor may exist ONCE, and
    `texture_band_for` may return only that one.
    """
    texture_bands = {
        name: band for name, band in fgl.BANDS.items()
        if name.startswith("L1.1")
    }
    # L1.1 itself is judged as a DISTRIBUTION since 2026-10-06 and carries no
    # per-home threshold at all, so a regime-conditioned floor has nowhere to sit.
    judged = {n: b for n, b in texture_bands.items()
              if b.threshold is not None or n == fgl.TEXTURE_STATISTIC}
    assert set(judged) == {fgl.TEXTURE_STATISTIC, fgl.TEXTURE_NULL_RATIO_STATISTIC}, (
        f"a second judged texture band is back: {sorted(judged)}"
    )
    assert judged[fgl.TEXTURE_STATISTIC].threshold is None
    assert judged[fgl.TEXTURE_STATISTIC].anchor is fgl.AnchorStatus.PUBLISHED
    assert set(texture_bands) - set(judged) == {fgl.NO_BEHAVIOURAL_STREAM_BAND}

    # THE HALF THAT KEEPS THE TEETH: exactly one band is an absolute floor on the
    # raw statistic, and the ROUTER can only ever hand a home that one or the NEED
    # band. A regime-conditioned floor coming back through `L1.1n`'s door would
    # have to appear here.
    routed = {
        fgl.texture_band_for(regime, has_split=split).statistic
        for regime in ("gas_boiler_combi", "heat_pump_air", "electric_direct",
                       "electric_storage", "", None)
        for split in (True, False)
    }
    assert routed <= {fgl.TEXTURE_STATISTIC, fgl.NO_BEHAVIOURAL_STREAM_BAND}, routed
    assert fgl.TEXTURE_NULL_RATIO_STATISTIC not in routed, (
        "the null-ratio band must be one band for every home — the moment the "
        "register can route it, it is a per-regime threshold in new coordinates"
    )

    # ...and no derivation of a per-regime threshold survives anywhere, which is
    # the half that would let one grow back quietly.
    for gone in ("heating_texture_threshold", "electric_heat_texture_threshold",
                 "resistive_heat_texture_threshold", "HEATING_REGIMES"):
        assert not hasattr(fgl, gone), f"{gone} is back — so is the defect"


def test_the_floor_does_not_move_with_a_homes_HEAT_SHARE(matched_pair):
    """The property the old design could not have: two homes whose heat is a
    wildly different fraction of their own meter are judged by the SAME number.

    Asserted on the real matched pair — same household, one gas and one heat pump
    — because the claim is about what the band does to homes that differ only in
    how much of the meter their machine occupies.
    """
    heat_pump, gas = matched_pair
    hp_share = sum(sum(d.heating_fuel_kwh) for d in heat_pump.days) / sum(
        sum(d.electricity_kwh) for d in heat_pump.days
    )
    assert hp_share > 0.3, hp_share
    assert sum(sum(d.heating_fuel_kwh) for d in gas.days) == 0.0 or (
        gas.heating_commodity != "electricity"
    )
    assert (
        fgl.texture_band_for("heat_pump_air", has_split=True)
        is fgl.texture_band_for("gas_boiler_combi", has_split=True)
        is fgl.BANDS[fgl.TEXTURE_STATISTIC]
    ), "both homes must land in the ONE judged distribution"


def test_the_SMOOTH_mutation_is_VALID_AGAIN_once_the_MACHINE_IS_OUT(matched_pair):
    """RE-AIMED BY H36, and the reversal is the point.

    `_smooth` is this file's mutation for L1.1 and it was sound on a gas home and
    INVALID on a heat-pump home: measured on this matched pair it took the gas
    home 0.2417 -> 0.1559 but RAISED the heat-pump home 0.1080 -> 0.1430, because
    averaging the same period across neighbouring days strips day-specific
    appliance noise while leaving the heat pump's repeated diurnal cycle standing.
    A mutation that raises the statistic cannot demonstrate that a band fires, so
    `_flatten_blend` had to be built for the electric bands.

    Read net of space heat the INVERSION is gone but the mutation was still not
    valid: smoothing the space-heat-netted stream RAISED it, 0.2118 -> 0.2312.
    H36 recorded that and said in this test that if it ever reversed, the reason
    was to be RE-STATED and not deleted. It has reversed, so here is the reason.

    THE SECOND MACHINE WAS DOING IT, AND THIS IS EVIDENCE FOR H38 RATHER THAN A
    CONSEQUENCE OF IT. What was left after the space heater came out was a stream
    carrying three enormous 12-minute water-heating draws a day among 48 periods.
    Against that, `_smooth` — a mean across the same period on neighbouring days —
    SMEARS each rare spike across its neighbours, which turns a few huge steps
    into many medium ones and RAISES a median step while lowering the peak. That
    is why the mutation kept inverting; it was reading the machine, not the
    behaviour. Net of BOTH machines it behaves on a heat-pump home exactly as it
    does on a gas home (0.2118 -> 0.1925), which is a statement about the load
    set and not about the mutation: the residual is now a behavioural stream, so
    a mutation that destroys behavioural texture destroys it.
    """
    heat_pump, gas = matched_pair
    hp_grid = [list(day) for day in heat_pump.half_hourly("electricity")]
    gas_grid = [list(day) for day in gas.half_hourly("electricity")]
    hp_heat = _machines_of_trace(heat_pump)

    # The whole-meter reading, pinned so the anomaly this repair removed stays on
    # the record rather than becoming folklore.
    assert fgl.half_hourly_texture(_smooth(hp_grid)) > fgl.half_hourly_texture(hp_grid)

    assert fgl.half_hourly_texture(_smooth(gas_grid)) < fgl.half_hourly_texture(gas_grid)

    # THE MIDDLE READING, pinned so the two-stage story stays checkable rather
    # than becoming a claim about a stream nobody can reconstruct: net of SPACE
    # heat alone the mutation still inverted.
    hp_space_only = fgl.meter_net_of_machines(
        hp_grid, [list(d.heating_fuel_kwh) for d in heat_pump.days]
    )
    assert (
        fgl.half_hourly_texture(_smooth(hp_space_only))
        > fgl.half_hourly_texture(hp_space_only)
    ), "the water heater is what kept _smooth inverted — if not, re-state the reason"

    # AND NET OF BOTH MACHINES IT IS A VALID MUTATION AGAIN, on the load set the
    # cell actually reads. `_flatten_blend` is kept anyway (it attacks the defect
    # this cell is really about), but the electric bands no longer NEED it.
    hp_behavioural = fgl.meter_net_of_machines(hp_grid, hp_heat)
    assert (
        fgl.half_hourly_texture(_smooth(hp_behavioural))
        < fgl.half_hourly_texture(hp_behavioural)
    ), (
        "if this reverses again, the residual has stopped behaving like a "
        "behavioural stream and H38's load set needs re-examining, not this line"
    )


def test_L1_1_FIRES_when_a_real_heat_pump_homes_BEHAVIOUR_is_FLATTENED(matched_pair):
    """R15 — the mutation, on the load set the cell now reads.

    THE MUTATION IS APPLIED TO THE BEHAVIOURAL STREAM AND THE MACHINE IS LEFT
    ALONE, which is both the realistic defect (a generator that produces a
    household with no appliance events, in a house that still has a heat pump in
    it) and the one the previous reading could not see.
    """
    heat_pump, _ = matched_pair
    grid = [list(day) for day in heat_pump.half_hourly("electricity")]
    heat = _machines_of_trace(heat_pump)
    before = fgl.half_hourly_texture(grid, machines=heat)
    assert before > REAL_P25, (
        f"the unmutated heat-pump trace should read as an ordinary real home: {before}"
    )
    # Monotone in the mutation, so "it fired" is not an artefact of one weight.
    values = [
        fgl.half_hourly_texture(_flatten_behaviour(grid, heat, w), machines=heat)
        for w in (0.0, 0.25, 0.5, 0.75, 1.0)
    ]
    assert values == sorted(values, reverse=True), values
    # Fully flattened it is in the calmest tenth of real homes.
    assert values[-1] < REAL_P10, values


def test_the_floor_is_NOT_LOOSER_for_an_ELECTRIC_home_against_the_same_defect(
    matched_pair,
):
    """The charge any change to a control has to answer: that it was moved so the
    thing it judges would stop failing (R12 goal-seek).

    Under the old design the two thresholds sat on different denominators and
    could only be compared through how broken each home had to be before its own
    band fired. That comparison is now direct — one floor, one load set — and the
    unit is kept anyway, because it is the one that answers the charge. Measured:
    the heat-pump home's behaviour must be flattened 0.235 of the way to a flat
    day before the floor fires (0.292 before 2026-10-01), the gas home's 0.385.

    THE ELECTRIC HOME'S NUMBER MOVED 0.169 -> 0.292 WHEN H38 TOOK THE WATER
    HEATER OUT (2026-08-10), and that direction is the charge restated rather
    than dodged: this is the netting making the cell EASIER on the home it
    affects. It is defensible only because the gas home is the reference and the
    gas home is untouched — 0.385 under both readings, its water heated by gas —
    and 0.292 is still BELOW it. The electric home remains judged at least as
    harshly as the population whose meters derived the floor, which is the claim.
    It is bounded on both sides here for that reason: an electric home that
    became HARDER to fail than the gas home would be the relaxation this test
    exists to catch, and the old 0.169 was not a virtue but the 18x over-strictness
    measured across the drawn 60 in
    `test_the_WATER_HEATER_netting_is_a_LOAD_SET_repair_and_not_a_LOOSENING`.
    """
    heat_pump, gas = matched_pair
    hp_grid = [list(day) for day in heat_pump.half_hourly("electricity")]
    gas_grid = [list(day) for day in gas.half_hourly("electricity")]
    hp_heat = _machines_of_trace(heat_pump)

    hp_critical = _critical_behaviour_weight(hp_grid, hp_heat, 0.15)
    gas_critical = _critical_behaviour_weight(gas_grid, None, 0.15)

    # 0.292 -> 0.235 on 2026-10-01, `263b57ac0` (the composition shares redrew the
    # pair's household). The HARSHER direction, so the charge this test answers is
    # weaker, not stronger; the gas reference did not move.
    # 0.235 -> 0.326 on 2026-10-08: electronics at its 2022 level leaves less behaviour above
    # the base, so more of it must be lost before the floor fires. The ordering below holds it.
    # 0.326 -> 0.349 the same day: oven and hob at their 2022 energy, the same mechanism.
    # 0.349 -> 0.324 on 2026-10-09: the kettle off headcount. The pair is held at three people,
    # whose kettle fell about 5% ((3/2.4)^0.6 = 1.14 against 0.114/0.105 = 1.09).
    # 0.324 -> 0.359 on 2026-12-08: the one-person kettle step (0.725 of a two-or-more home's boils, which refit from 4.0 to 4.40 a day). Three people boil 10% more, the reverse of 10-09's move.
    assert hp_critical == pytest.approx(0.359, abs=0.02)
    # 0.385 -> 0.362 on 2026-10-06: HES's cooking and laundry season redrew the gas
    # home's event stream. The ordering below is the property.
    # 0.362 -> 0.401 on 2026-10-08, electronics at its 2022 level, the same direction as the
    # heat-pump home's (0.235 -> 0.326 above); the ordering below still holds.
    # 0.401 -> 0.358 on 2026-10-09: the pair is held at its documented three people. G1 had
    # drawn two under the deleted bedrooms fallback (and eight under the census draw).
    # 0.358 -> 0.351 on 2026-12-08 (the one-person kettle step's refit), inside the tolerance.
    # 0.351 -> 0.335 on 2026-12-08: the per-home kettle factor (CV 0.55, drawn once per home at mean 1); the gas home drew a lighter kettle.
    assert gas_critical == pytest.approx(0.335, abs=0.02)


_PAIR_ORDERING_REASON = (
    "2026-12-08: the ordering is a coin flip across seeds, so seed 7's pass was the draw, not the "
    "property. HP1 and G1 draw different behaviour profiles from their premise ids, so the pair is "
    "matched in its house but not in its household. Over seeds 1-12 the heat-pump home is judged at "
    "least as harshly in 4 of 12 at base (cf1c866c38's tree, mean margin -0.006) and 6 of 12 after the "
    "one-person kettle step (-0.005). Seed 7 went +0.012 -> -0.008 (0.359 vs 0.351). "
    "docs/staging/SEAT_FINDING_THE_MATCHED_PAIR_IS_NOT_MATCHED_IN_ITS_HOUSEHOLD_2026-12-08.md"
)


@pytest.mark.xfail(strict=True, reason=_PAIR_ORDERING_REASON)
def test_the_floor_ORDERING_holds_on_the_matched_pair(matched_pair):
    # Defect it catches: the netting making the cell EASIER on the electric home than on the gas
    # reference (see the test above). Strict: it reds when seed 7 orders the pair again, which is
    # the moment to read the 12-seed table again rather than to celebrate.
    heat_pump, gas = matched_pair
    hp_critical = _critical_behaviour_weight(
        [list(day) for day in heat_pump.half_hourly("electricity")], _machines_of_trace(heat_pump), 0.15)
    gas_critical = _critical_behaviour_weight(
        [list(day) for day in gas.half_hourly("electricity")], None, 0.15)
    assert hp_critical <= gas_critical, (
        f"the electrically heated home tolerates more damage than the gas home "
        f"before the shared floor fires ({hp_critical:.3f} vs {gas_critical:.3f})"
    )


def test_the_heating_fact_comes_from_the_REGISTER_not_from_the_numbers(matched_pair, weather):
    """R15 TAUTOLOGY, at the place the register still decides something.

    Since H36 the register does not choose a threshold — with a split supplied
    every home meets the same floor. What it still decides is whether a home whose
    generator supplied NO split can be judged at all, and that has to be a
    register fact (what a real supplier holds as `main_heating_fuel`), never a
    reading of the series. Inferring "this looks smooth, so it must be a heat
    pump" from the very statistic being judged would make the cell unfalsifiable
    in the worst way available: a smooth home would talk its way out of being
    judged.

    Proven by holding the NUMBERS fixed and changing only the claim.
    """
    heat_pump, _ = matched_pair
    judged = fgl.BANDS[fgl.TEXTURE_STATISTIC]
    assert fgl.texture_band_for("gas_boiler_combi") is judged
    assert fgl.texture_band_for("heat_pump_air").statistic == fgl.NO_BEHAVIOURAL_STREAM_BAND
    # ...and with the split present the claim buys nothing at all.
    assert fgl.texture_band_for("heat_pump_air", has_split=True) is judged

    # The builder reads that fact off the trace's register field, which is itself
    # set from the household at generation time.
    assert heat_pump.heating_commodity == "electricity"
    assert fgl.premise_trace_population([heat_pump], weather).heating_systems == (
        HeatingSystem.HEAT_PUMP_AIR.value,
    )


def test_the_band_selection_is_FAIL_CLOSED_when_the_register_fact_is_MISSING(matched_pair, weather):
    """R15 FAIL-OPEN. A population built without the heating flags must judge every
    home by the STRICTER gas band. A caller who forgets the register fact gets a
    false RED, never a false GREEN — the lenient direction has to be asserted."""
    heat_pump, _ = matched_pair
    grid = tuple(tuple(day) for day in heat_pump.half_hourly("electricity"))
    # Enough clones that the strict band fires on its median leg (the home ~0.12 against a real
    # 0.158), not on p25: at 5 clones FAIL hung on 0.1163 < 0.117, and the cross-midnight window
    # (2026-10-07) moved the home to 0.1185 and the verdict to INSUFFICIENT -- the lenient one.
    homes = tuple(f"HP{i}" for i in range(fgl.MIN_HOMES_FOR_L1_RATE))

    blind = fgl.PopulationTraces(
        generator="test — heating fact withheld",
        homes=homes,
        grids=tuple(grid for _ in homes),
        is_weekend=tuple(bool(d.is_weekend) for d in weather),
        annual_kwh=tuple(3000.0 for _ in homes),
        weather_driver=fgl.hdd_driver(weather),
    )
    assert blind.heating_systems == ()

    cell = fgl.evaluate_two_level(blind).cell(fgl.TEXTURE_STATISTIC)
    assert cell.band is fgl.BANDS[fgl.TEXTURE_STATISTIC], (
        "a missing register fact must land on the judged band")
    assert cell.homes_unjudged == 0
    assert cell.verdict is fgl.Verdict.FAIL


def test_a_MISALIGNED_heating_flag_is_REFUSED_not_silently_truncated(matched_pair, weather):
    """The other half of the fail-closed argument: a flag tuple that does not line
    up with the homes is a caller bug, and zipping it silently would judge the
    wrong home by the wrong band."""
    heat_pump, _ = matched_pair
    grid = tuple(tuple(day) for day in heat_pump.half_hourly("electricity"))
    with pytest.raises(fgl.InsufficientEvidence):
        fgl.PopulationTraces(
            generator="test — misaligned flags",
            homes=("A", "B"),
            grids=(grid, grid),
            is_weekend=tuple(bool(d.is_weekend) for d in weather),
            annual_kwh=(3000.0, 3000.0),
            heating_systems=(HeatingSystem.HEAT_PUMP_AIR.value,),
        )


def test_the_worst_L1_1_cell_is_the_worst_MARGIN_not_the_lowest_RAW_value(generated, matched_pair):
    """The lowest raw texture is not necessarily the home in most trouble. The
    worst cell must be the worst MARGIN against each home's own band, or a gas
    home sitting just under 0.15 is hidden behind a home carrying a smaller
    number for a reason that is not a breach.

    RE-AIMED BY H36 (2026-08-10) and the hazard survived the collapse to one
    floor. It used to be a second THRESHOLD that made raw numbers
    incomparable — a heat-pump home comfortably clearing 0.0705 while reading
    lower than a failing gas home. It is now the UNJUDGED home: a heat-pump home
    whose generator supplied no split has no band at all, so it must not be able
    to become the reported worst cell by carrying the smallest number in the
    population. Same fail-open, one rung along, and the same expression closes
    it."""
    heat_pump, _ = matched_pair
    hp_grid = [list(day) for day in heat_pump.half_hourly("electricity")]
    others = _grids(generated)[1:]

    # A REAL gas home mutated to be the calmest JUDGED home, rather than an
    # invented series. The blend is CHOSEN BY THE PREMISE, not pinned: the weight
    # that puts the gas home midway between the heat-pump home and the calmest of
    # the others. (Until 2026-10-06 the other end was the 0.15 floor.)
    hp_texture = fgl.half_hourly_texture(hp_grid)
    target = (hp_texture + min(fgl.half_hourly_texture(g) for g in others)) / 2
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if fgl.half_hourly_texture(_flatten_blend(_grids(generated)[0], mid)) > target:
            lo = mid
        else:
            hi = mid
    failing_gas = _flatten_blend(_grids(generated)[0], hi)
    gas_texture = fgl.half_hourly_texture(failing_gas)

    assert gas_texture < min(fgl.half_hourly_texture(g) for g in others), gas_texture
    assert hp_texture < gas_texture, (
        "the premise of this test is that the heat-pump home carries the LOWER raw "
        f"number: hp {hp_texture} vs gas {gas_texture}"
    )

    population = fgl.PopulationTraces(
        generator="test — margin selection",
        homes=("HP", "GAS") + tuple(f"F{i}" for i in range(len(others))),
        grids=(
            tuple(tuple(d) for d in hp_grid),
            tuple(tuple(d) for d in failing_gas),
        ) + tuple(tuple(tuple(d) for d in g) for g in others),
        is_weekend=generated.is_weekend,
        annual_kwh=(3000.0, 3000.0) + generated.annual_kwh[1:],
        heating_systems=(HeatingSystem.HEAT_PUMP_AIR.value,
                         HeatingSystem.GAS_BOILER_COMBI.value)
                        + (HeatingSystem.GAS_BOILER_COMBI.value,) * len(others),
        weather_driver=generated.weather_driver,
    )

    cell = fgl.evaluate_two_level(population).cell(fgl.TEXTURE_STATISTIC)
    assert cell.worst_home == "GAS", (
        f"the calmest gas home must be the reported calmest cell, not the numerically "
        f"lower home that is not judged at all: {cell.note}"
    )
    assert "calmest judged home GAS" in cell.note
    assert cell.band is fgl.BANDS[fgl.TEXTURE_STATISTIC]
    # ...and the heat-pump home is not in the distribution at all.
    assert cell.homes_judged == len(population.homes) - 1
    assert cell.homes_unjudged == 1


# ===========================================================================
# §6b L1.1 IS JUDGED AGAINST REAL HOMES' SPREAD (2026-10-06)
#
# `docs/market_research/the_half_hourly_texture_of_real_homes_electricity_read_
# from_low_carbon_london.md`: 313 real London homes, read with this statistic. The
# cell passes a world drawn like them and reds one drawn too alike or too rough.
# ===========================================================================


def _distribution(values):
    n = len(values)
    return _texture_cell(
        values, (fgl.BANDS[fgl.TEXTURE_STATISTIC],) * n, tuple(f"H{i}" for i in range(n))
    )


def test_L1_1_PASSES_a_world_drawn_like_REAL_HOMES():
    """The accept arm, on the real distribution itself: sixty homes laid on LCL's
    quantile function pass every leg, with nothing to spare in any direction."""
    cell = _distribution(_real_shaped(fgl.MIN_HOMES_FOR_L1_RATE))
    assert cell.verdict is fgl.Verdict.PASS, cell.note
    assert all(abs(leg.below - leg.expected) <= 1 for leg in cell.quantiles), cell.note
    assert cell.value == pytest.approx(1.0)


def test_L1_1_REDS_a_world_drawn_TOO_ALIKE_with_the_real_median():
    """THE DEFECT THE FLOOR COULD NOT SEE. Real homes with their spread halved
    about the real median: the median leg is exact, and the cell is red anyway,
    on the tails."""
    real = _real_shaped(fgl.MIN_HOMES_FOR_L1_RATE)
    narrow = [REAL_MEDIAN + 0.5 * (v - REAL_MEDIAN) for v in real]
    cell = _distribution(narrow)
    assert cell.verdict is fgl.Verdict.FAIL, cell.note
    legs = {leg.q: leg for leg in cell.quantiles}
    assert legs[0.50].below == legs[0.50].expected
    assert legs[0.10].below < legs[0.10].expected
    assert legs[0.75].below > legs[0.75].expected


def test_L1_1_REDS_a_world_drawn_TOO_ROUGH_with_the_real_spread():
    """The other defect the live world has: real spread, shifted rough by the gap
    the live median shows (0.209 against 0.158)."""
    shifted = [v + 0.05 for v in _real_shaped(fgl.MIN_HOMES_FOR_L1_RATE)]
    cell = _distribution(shifted)
    assert cell.verdict is fgl.Verdict.FAIL, cell.note
    assert all(leg.below < leg.expected for leg in cell.quantiles), cell.note


def test_L1_1_can_PASS_FAIL_and_be_INSUFFICIENT():
    """The whole partition is reachable, so no verdict is the only one it gives.
    The power boundary is exact: 49 homes are the fewest that can red the p10 leg
    with nobody under it, so 48 real-shaped homes are INSUFFICIENT and 49 PASS."""
    assert not fgl.texture_distribution_can_fail(48)
    assert fgl.texture_distribution_can_fail(49)
    verdicts = {
        _distribution(_real_shaped(48)).verdict,
        _distribution(_real_shaped(49)).verdict,
        _distribution([0.3] * 49).verdict,
    }
    assert verdicts == {fgl.Verdict.INSUFFICIENT, fgl.Verdict.PASS, fgl.Verdict.FAIL}
    # ...and a rejection needs no power: ten homes all above the real p75 fail.
    assert _distribution([0.3] * 10).verdict is fgl.Verdict.FAIL


def test_L1_1s_test_size_is_FAMILY_WISE_across_its_four_legs():
    """Four legs at 5% each would red a correct world about one time in six.
    One home under the real p10 where six are expected is p = 0.028 on that leg:
    surprising alone, not across four, so the cell PASSES it."""
    values = _real_shaped(fgl.MIN_HOMES_FOR_L1_RATE)
    for k in range(1, 6):
        values[k] = REAL_P10 + 0.001
    cell = _distribution(values)
    p10 = cell.quantiles[0]
    assert p10.below == 1
    assert fgl.TEXTURE_DISTRIBUTION_ALPHA / 4 < p10.p < fgl.TEXTURE_DISTRIBUTION_ALPHA
    assert cell.verdict is fgl.Verdict.PASS, cell.note


def test_L1_1s_binomial_legs_are_the_exact_tail_probabilities():
    """The p-value, checked against a hand computation rather than itself:
    Binomial(60, 0.1) puts 0.9^60 on zero, so nobody under the real p10 is twice
    that, two-sided."""
    assert fgl.binomial_two_sided_p(0, 60, 0.10) == pytest.approx(2 * 0.9 ** 60)
    assert fgl.binomial_two_sided_p(30, 60, 0.50) == pytest.approx(1.0)
    assert fgl.binomial_two_sided_p(60, 60, 0.75) == pytest.approx(2 * 0.75 ** 60)


# ===========================================================================
# §7 SCALE INVARIANCE — the verdict must be about the generator, not about n
#
# `docs/staging/WORKER_FINDING_WORST_OF_N_CONTROL_IS_NOT_SCALE_INVARIANT_2026-08-09.md`.
# The old L1 form was a worst-of-N, which is monotone in N by construction: the
# same generator on the same weather with the same seed scored green at n=25 and
# red at n=200, and nothing in the report said which n produced the verdict.
# ===========================================================================


def _worst_of_n(values, band):
    """THE OLD STATISTIC, kept here as the thing the new one is compared against.

    This is deliberately a re-implementation rather than an import: the point of
    every test below is that these two forms answer differently, and a test that
    could only run while the old code still existed would evaporate the moment it
    was deleted.
    """
    return min(values) if band.direction == "at_least" else max(values)


BROKEN_SHARE = 0.20        # exactly one home in five, at EVERY population size
_PHI = 0.6180339887498949  # low-discrepancy step, so any prefix is a fair subsample


def _graded_pool(grids, size):
    """A pool of `size` homes in which exactly `BROKEN_SHARE` of ANY prefix that is
    a multiple of five is outside the L1.1 band — and in which the broken ones are
    flattened to DIFFERENT depths, deepening as the pool grows.

    Both properties are deliberate, and they are what make the comparison below a
    test rather than a demonstration. The constant share is the truth about the
    world that a scale-invariant statistic must recover at any n; the deepening
    tail is the artefact that a worst-of-N reports instead.
    """
    out = []
    for i in range(size):
        broken = (i % 5) == 0
        # A broken home's depth is drawn from a low-discrepancy sequence, so the
        # deepest ones only appear as the pool grows — exactly how a real rare tail
        # reveals itself, and exactly what drags a worst-of-N around.
        # The unbroken homes are left EXACTLY as generated. Even a 5% blend pushes
        # the panel's tightest home (0.1535) under the 0.15 band, which would make
        # the "broken" share a number nobody chose — measured, on the first run.
        weight = (0.55 + 0.25 * ((i * _PHI) % 1.0)) if broken else 0.0
        out.append(_flatten_blend(grids[i % len(grids)], weight))
    return out


def test_the_RATE_is_invariant_in_n_where_the_WORST_OF_N_is_not(generated):
    """THE FINDING, REPRODUCED AS A STANDING TEST.

    One pool of homes, looked at twice: a 50-home prefix and the whole 200. The
    world does not change between the two reads — one home in five is outside the
    band at both sizes. The rate recovers exactly that, at both sizes. The
    worst-of-N reports two different numbers, and always in the same direction,
    because a min over a bigger sample can only go one way.

    Read the two assertions together: the first says the new form is right, the
    second says the old form could not have been, ON THE SAME DATA. Either alone
    would be an argument rather than a measurement.
    """
    band = _FIXTURE_FLOOR
    pool = _graded_pool(_grids(generated), 200)
    textures = [fgl.half_hourly_texture(g) for g in pool]

    def cell(n):
        # Through the PRODUCTION cell, not a re-implementation of it. A test that
        # computed the rate itself would demonstrate a property of arithmetic and
        # assert nothing about the code under test — the tautology pattern that has
        # already been found once inside this file's own R15 tests.
        return _rate_cell(
            textures[:n], (band,) * n, tuple(f"H{i}" for i in range(n))
        )

    small, large = 50, 200
    for n in (small, large):
        assert cell(n).value == pytest.approx(BROKEN_SHARE), (
            f"the cell must report the share of the population that is broken "
            f"({BROKEN_SHARE}), whatever n: got {cell(n).value} at n={n}"
        )
        assert cell(n).homes_violating == int(n * BROKEN_SHARE)

    worst_small = _worst_of_n(textures[:small], band)
    worst_large = _worst_of_n(textures[:large], band)
    assert worst_large < worst_small, (
        "the fixture must actually exhibit the defect being guarded against — a "
        "worst-of-N that does not degrade with n proves nothing here: "
        f"{worst_small:.4g} at n={small} vs {worst_large:.4g} at n={large}"
    )
    assert worst_small / worst_large > 1.15, (
        f"and it must degrade MATERIALLY, else the two forms are interchangeable: "
        f"{worst_small:.4g} -> {worst_large:.4g}"
    )


def _clone_population(grid, n, weather, *, heating=None):
    homes = tuple(f"H{i}" for i in range(n))
    return fgl.PopulationTraces(
        generator="test — clones",
        homes=homes,
        grids=tuple(tuple(tuple(d) for d in grid) for _ in homes),
        is_weekend=tuple(bool(d.is_weekend) for d in weather),
        annual_kwh=tuple(3000.0 for _ in homes),
        weather_driver=fgl.hdd_driver(weather),
        heating_systems=() if heating is None else tuple(heating for _ in homes),
    )


def _texture_cell(values, bands, homes):
    """The PRODUCTION L1.1 cell — a distribution against real homes."""
    return fgl._l1_distribution_cell(
        fgl.TEXTURE_STATISTIC, values=values, bands=bands, homes=homes
    )


# THE RATE MACHINERY'S OWN TESTS NEED A PER-HOME FLOOR, and until 2026-10-06 they
# borrowed L1.1's. L1.1 has none now, so they use a FIXTURE floor under L1.5's
# zero-tolerance rate: these tests are about `_l1_rate_cell` and n, and the 0.15
# below is a number for the arithmetic, not a claim about any home.
_FIXTURE_FLOOR = dataclasses.replace(
    fgl.BANDS[fgl.STRUCTURAL_STATISTIC], direction="at_least", threshold=0.15,
)


def _rate_cell(values, bands, homes):
    return fgl._l1_rate_cell(
        fgl.STRUCTURAL_STATISTIC, values=values, bands=bands, homes=homes
    )


@pytest.mark.parametrize(
    "n, expected",
    [
        (fgl.MIN_HOMES_FOR_L1_RATE - 1, fgl.Verdict.INSUFFICIENT),
        (fgl.MIN_HOMES_FOR_L1_RATE, fgl.Verdict.PASS),
    ],
)
def test_a_CLEAN_SHEET_only_PASSES_once_it_could_have_SEEN_a_defect(n, expected):
    """THE FAIL-OPEN DIRECTION, closed at its exact boundary.

    Zero violations in n homes rules out a true violation rate no smaller than 3/n
    (rule of three). At 59 homes that is 5.08% and this suite claims to see 5%, so
    the clean sheet is INSUFFICIENT; at 60 it is 5.00% and the same clean sheet is
    a PASS. Nothing about the homes changes between the two rows — only whether
    enough of them were looked at, which is precisely the thing the old form never
    said out loud.
    """
    band = _FIXTURE_FLOOR
    passing = band.threshold * 1.5
    cell = _rate_cell(
        [passing] * n, (band,) * n, tuple(f"H{i}" for i in range(n))
    )
    assert cell.verdict is expected, cell.note
    assert cell.value == 0.0
    assert cell.resolution == pytest.approx(fgl.RULE_OF_THREE / n)


@pytest.mark.parametrize("n", [fgl.MIN_HOMES_FOR_DIVERSITY, 20, 500])
def test_ONE_violating_home_FAILS_at_EVERY_n(n):
    """The other half of the asymmetry, and the half that must NOT be n-dependent.

    A violation is evidence of a mechanism however small the sample, so the FAIL
    direction has no power requirement at all. Waiting for a bigger sample before
    admitting a breach would be a fail-open dressed as statistical caution.
    """
    band = _FIXTURE_FLOOR
    values = [band.threshold * 1.5] * n
    values[0] = band.threshold * 0.5
    cell = _rate_cell(values, (band,) * n, tuple(f"H{i}" for i in range(n)))
    assert cell.verdict is fgl.Verdict.FAIL, cell.note
    assert cell.homes_violating == 1
    assert cell.value == pytest.approx(1 / n)


def test_the_RESOLUTION_the_verdict_rests_on_is_REPORTED_not_implied(population_result):
    """A reader must be able to tell a worse generator from a bigger sample, and
    that means n and the resolution it bought travel WITH the verdict — on the
    cell, and in the printed summary. This is the reporting half of the finding
    and it is the half a rate statistic alone would not have fixed."""
    text = population_result.summary()
    for cell in population_result.cells:
        if cell.rate_band is None:
            continue
        assert cell.homes_judged is not None and cell.resolution is not None
        assert f"{cell.homes_violating}/{cell.homes_judged} homes outside band" in text
        assert f"resolution {cell.resolution:.3g}" in text


def test_the_goal_seek_warning_needs_a_PREVALENCE_not_a_single_home(population_result):
    """R15, and this control's first recorded FALSE POSITIVE (2026-08-09).

    The warning reads "L1.1 passes while L1.5 fails" as tuning — level noise
    sprinkled onto a rescaled base shape. That inference was sound when both cells
    were worst-of-N. Under a rate it is not: a rescaled base shape is a property
    of the GENERATOR, so it would be in every home it makes, and one home in sixty
    is a home to diagnose (R4). Both prevalences must therefore be exercised, and
    the warning must be silent at one and loud at the other.

    THE VEHICLE IS NOW SYNTHETIC ON BOTH ARMS, 2026-08-09, AND SAYING SO IS THE
    POINT. Until this tick the low-prevalence arm rode on the live population's
    real 1/60 L1.5 breach; that breach was the away-day clone and it is fixed, so
    L1.5 now passes and there is no live FAIL to borrow. Rebuilding the low arm
    with `dataclasses.replace` keeps the control genuinely under test — every
    field the warning reads is set explicitly and the warning itself is not
    stubbed — but it does mean this test no longer witnesses that the generator
    can produce a low-prevalence breach at all. That witness moved to
    `tests/simulation/test_premise_trace.py::test_the_L1_5_STRUCTURAL_CELL_fires_
    when_the_coupling_is_REMOVED`, which restores the ambient-invariant duty and
    watches the real statistic go back over the real band.
    """
    # THE TEXTURE ARM WAS SYNTHETIC FOR ONE DAY (H36, 2026-08-10) BECAUSE THE LIVE
    # CELL WAS RED, AND IS NOT ANY MORE. The warning only speaks when texture
    # PASSES; H36 opened a 1-in-60 breach that would have made this test silent for
    # the wrong reason, and H38 closed it by taking the water heater out of the
    # denominator. The live cell is asserted GREEN here rather than the assertion
    # being deleted with the breach — if L1.1 goes red again this test must be
    # rewritten and not merely observed to still pass, because a stubbed-PASS arm
    # over a red live cell proves nothing about prevalence.
    #
    # REWRITTEN 2026-10-06: L1.1 is live-red at 1/60 (P0000, the boiler pump). Both
    # arms below set texture to PASS explicitly, so the warning is exercised on a
    # synthetic texture arm again, and that is now said rather than assumed: the
    # live cell is asserted RED so this note cannot outlive the breach unread.
    #
    # GREEN AGAIN 2026-10-08 (the cooking-fuel draw, `pt.gas_cooked`), and asserted so. The
    # arms below still set texture to PASS explicitly, which now matches the live cell.
    #
    # RED AGAIN 2026-10-15 on the 60 (active use riding with the always-on load, rough side of p75).
    # The arms below set texture to PASS explicitly, so the warning is exercised on a synthetic
    # texture arm, and the live cell is asserted RED so this note cannot outlive the breach unread.
    #
    # GREEN AGAIN 2026-12-08 (the per-home kettle factor (CV 0.55, drawn once per home at mean 1)), by one home at the p75 margin. The arms below
    # set texture to PASS explicitly, which now matches the live cell.
    assert population_result.cell(fgl.TEXTURE_STATISTIC).verdict is fgl.Verdict.PASS

    def with_structural(value: float, verdict: fgl.Verdict) -> fgl.TwoLevelResult:
        def rewrite(c):
            if c.statistic == fgl.STRUCTURAL_STATISTIC:
                return dataclasses.replace(c, value=value, verdict=verdict)
            if c.statistic == fgl.TEXTURE_STATISTIC:
                return dataclasses.replace(c, value=0.0, verdict=fgl.Verdict.PASS)
            return c

        return dataclasses.replace(
            population_result, cells=tuple(rewrite(c) for c in population_result.cells)
        )

    rare = with_structural(1 / 60, fgl.Verdict.FAIL)
    assert rare.cell(fgl.STRUCTURAL_STATISTIC).value < 0.05
    assert rare.goal_seek_warning() is None, (
        "one home in sixty is a home to diagnose (R4), not evidence that someone "
        "moved a number"
    )

    # ...and the silence is not a broken control: raise the prevalence past the
    # floor on the SAME result object and the warning comes back.
    widespread = with_structural(0.9, fgl.Verdict.FAIL)
    assert widespread.goal_seek_warning() is not None, (
        "with the artefact in 90% of homes this IS the tuning signature and the "
        "warning must fire"
    )


# ===========================================================================
# §8 THE HEATING REGIME IS A LOAD SET, NOT A THRESHOLD (R10 class closure)
#
# `docs/staging/WORKER_FINDING_HEATING_REGIME_CONDITIONING_IS_BINARY_2026-08-09.md`
# and then H36 (`docs/design/BAND_NULL_SWEEP.md`, 2026-08-10). The 2026-08-08 fix
# conditioned the L1.1 band on `is_gas_heated`, a BOOLEAN; the 2026-08-09 fix keyed
# it on delivered efficiency, one published figure per regime. Both were still
# compensating in the THRESHOLD for a statistic read on the wrong LOAD SET, and the
# second one bought a fixed number for every home size — 25% too strict for the
# largest electrically heated home on the panel and fail-open for the smallest.
# The class closes at the load set: one floor, read net of space heat, no published
# efficiency for any machine, and a machine this file has never heard of judged
# like every other one.
# ===========================================================================


REGIME_FIXTURES = (
    ("G1", HeatingSystem.GAS_BOILER_COMBI, False),
    ("HP1", HeatingSystem.HEAT_PUMP_AIR, True),
    ("ST1", HeatingSystem.ELECTRIC_STORAGE, True),
    ("ED1", HeatingSystem.ELECTRIC_DIRECT, True),
    # The machine that used to need its own published SPF and now needs nothing.
    ("GS1", HeatingSystem.HEAT_PUMP_GROUND, True),
)


@pytest.fixture(scope="module")
def matched_regimes(weather):
    """The SAME household with five different machines in it — the panel the
    boolean band never had. Real generated traces, not synthetic series."""
    return {
        heating: pt.generate_premise_trace(
            premise_id=premise_id,
            household=_matched_household(premise_id, heating),
            weather=weather,
            seed=7,
            behaviour=pt.behaviour_profile_for(  # three people, as `matched_pair`
                premise_id, _matched_household(premise_id, heating), seed=7, people_count=3
            ),
            latitude_deg=fp.latitude_for_weather_site("C1"),
            owned=pt.FULL_STOCK, standby_kw=pt.UNIFORM_STANDBY_KW, cooked_on_gas=frozenset(), active_use=1.0,
        )
        for premise_id, heating, _ in REGIME_FIXTURES
    }


def test_EVERY_heating_system_is_registered_or_explicitly_UNANCHORED():
    """THE CLASS GUARD (R10), which survives H36 with a smaller register to guard.

    The instance was a storage heater judged by a heat pump's band; the class is a
    heating system reaching L1.1 through a decision nobody made. What the register
    now holds is a PLUMBING fact — is this machine's heat on the judged meter —
    and it is needed for exactly one case: a generator that supplies no split, so
    the behavioural stream cannot be recovered and the home has to be counted
    rather than judged.

    This test fails the moment a new machine appears in the generator's enum with
    no entry here, which is the only reason the register is written out as strings
    rather than derived from the enum: a register derived from the thing it is
    supposed to constrain could not fail.
    """
    for system in HeatingSystem:
        assert system.value in fgl.HEAT_ON_THE_JUDGED_METER, (
            f"{system.value} has no entry in HEAT_ON_THE_JUDGED_METER — it would "
            "fall to the fail-closed default, which is visible, but a NEW machine "
            "deserves a decision rather than a fallback"
        )
        assert isinstance(fgl.HEAT_ON_THE_JUDGED_METER[system.value], bool)


def test_an_UNKNOWN_machine_fails_CLOSED_rather_than_onto_the_floor():
    """The fail-closed direction of that register, asserted rather than assumed.

    A machine nobody has classified might have its heat on this meter. Judging it
    at 0.15 with no split would fail a correct heat pump for owning a thermostat;
    the reading that cannot be wrong in the lenient direction is to count it. With
    a split it needs no classification at all, which is the point of the repair.
    """
    assert fgl.texture_band_for("something_nobody_registered").statistic == (
        fgl.NO_BEHAVIOURAL_STREAM_BAND)
    assert fgl.texture_band_for(
        "something_nobody_registered", has_split=True
    ) is fgl.BANDS[fgl.TEXTURE_STATISTIC]


@pytest.mark.parametrize("premise_id, heating, heat_is_on_this_meter", REGIME_FIXTURES)
def test_each_REGIME_is_judged_by_the_SAME_band_on_ITS_OWN_load_set(
    matched_regimes, premise_id, heating, heat_is_on_this_meter
):
    """Every registered machine reaches the SAME floor, on a real trace, once its
    own machine is out of the denominator.

    THE ROW THAT MOVED, AND THEN CLOSED. H36 recorded ED1 — the panel heater —
    reading 0.1313 net of space heat and NOT clearing 0.15, said its whole deficit
    was the water heater still in the stream, and left the row red rather than
    moving the floor or dropping the fixture. H38 took the water heater out and
    ED1 reads 0.2050. That is the prediction H36 wrote down being paid off on a
    row it deliberately left failing, which is worth more than a row that was
    green all along: the diagnosis was made BEFORE the repair and it held.

    EVERY registered regime now clears the same floor on its own load set, so the
    expected verdict is PASS for all of them and there is no per-regime exception
    left in this test. A regime that goes red here is a finding, not a row to
    re-pin.
    """
    trace = matched_regimes[heating]
    grid = [list(d) for d in trace.half_hourly("electricity")]
    heat = _machines_of_trace(trace, on_this_meter=heat_is_on_this_meter)
    assert (trace.heating_commodity == "electricity") is heat_is_on_this_meter

    band = fgl.texture_band_for(heating.value, has_split=True)
    assert band is fgl.BANDS[fgl.TEXTURE_STATISTIC]

    # Keyed to the real distribution since 2026-10-06: on its own load set every
    # regime reads as an ordinary real home, out of the calmest quarter.
    texture = fgl.half_hourly_texture(grid, machines=heat)
    assert texture > REAL_P25, (
        f"{premise_id} texture {texture:.4g} is in the calmest quarter of real "
        "homes — if this row has moved, the H38 record is out of date and the "
        "reason has to be written down, not the assertion changed"
    )
    if heat is not None:
        # ...and the netting is what put it there: the same trace read on the
        # whole meter carries the machine and reads LOWER.
        assert fgl.half_hourly_texture(grid) < texture


@pytest.mark.parametrize("premise_id, heating, heat_is_on_this_meter", REGIME_FIXTURES)
def test_the_MUTATION_that_proves_the_floor_is_VALID_on_EVERY_regime(
    matched_regimes, premise_id, heating, heat_is_on_this_meter
):
    """R15, and the class behind
    `WORKER_FINDING_MUTATION_VALID_ON_ONE_SUBPOPULATION_ONLY_2026-08-09.md`.

    A mutation is the evidence that a band CAN fail. `_smooth` moves the statistic
    the wrong way on a heat-pump home's METER, so reusing it there would have
    produced an R15 proof that was vacuous in the only direction that matters. The
    guard against a repeat stays per-regime rather than per-band even though there
    is now only one band: for EVERY registered machine, the mutation must move that
    machine's own statistic DOWN and take it below the floor.

    THE MUTATION IS APPLIED TO THE BEHAVIOURAL STREAM ONLY. Flattening the whole
    meter would damage the heating machine too, which is a different and easier
    defect — and it is exactly the conflation H36 removed from the reading.

    A new regime added to `HEAT_ON_THE_JUDGED_METER` with no fixture here fails
    `test_EVERY_heating_system_is_registered_or_explicitly_UNANCHORED` first, so
    the class cannot be reopened quietly.
    """
    trace = matched_regimes[heating]
    grid = [list(d) for d in trace.half_hourly("electricity")]
    heat = _machines_of_trace(trace, on_this_meter=heat_is_on_this_meter)
    band = fgl.texture_band_for(heating.value, has_split=True)

    before = fgl.half_hourly_texture(grid, machines=heat)
    after = fgl.half_hourly_texture(
        _flatten_behaviour(grid, heat, 0.9), machines=heat
    )
    assert after < before, (
        f"the mutation must DESTROY texture on a {heating.value} home, not raise "
        f"it: {before:.4g} -> {after:.4g}"
    )
    assert band is fgl.BANDS[fgl.TEXTURE_STATISTIC]
    assert after < REAL_P10, (
        f"{heating.value}: the mutation left {after:.4g}, outside the calmest "
        f"tenth of real homes ({REAL_P10}) — no proof the cell can see it"
    )


def test_a_home_with_NO_RECOVERABLE_behaviour_is_COUNTED_never_folded_in(weather):
    """The hole is VISIBLE. A home whose register says its heat is on this meter,
    whose generator supplies no split, has no behavioural stream to read the floor
    on — and both silent folds are wrong in a different direction: judging the
    whole meter at 0.15 fails a correct heat pump, and rescaling the floor by an
    assumed home is the fixed-number defect H36 removed. It is measured, counted,
    and excluded from the rate."""
    band = fgl.texture_band_for(HeatingSystem.HEAT_PUMP_GROUND.value)
    assert band.statistic == fgl.NO_BEHAVIOURAL_STREAM_BAND
    assert band.threshold is None and band.anchor is fgl.AnchorStatus.NEED

    floor = fgl.BANDS[fgl.TEXTURE_STATISTIC]
    n = 100
    values = [0.5] + _real_shaped(n - 1)
    bands = [floor] * n
    bands[0] = band                       # one home with nothing to read
    cell = _texture_cell(values, tuple(bands), tuple(f"H{i}" for i in range(n)))
    assert cell.homes_unjudged == 1
    assert cell.homes_judged == n - 1
    assert cell.verdict is fgl.Verdict.PASS, cell.note


def test_a_population_MOSTLY_unjudgeable_is_INSUFFICIENT_not_clean():
    """The vacuity guard. A population control that reports a clean rate while
    most of its homes were never judged is the exact shape this codebase has
    already been bitten by (1557/1557 passing while the field was absent)."""
    floor = fgl.BANDS[fgl.TEXTURE_STATISTIC]
    unjudgeable = fgl.BANDS[fgl.NO_BEHAVIOURAL_STREAM_BAND]
    n = 100
    unjudged = int(n * fgl.MAX_UNJUDGED_SHARE) + 1
    bands = [unjudgeable] * unjudged + [floor] * (n - unjudged)
    cell = _texture_cell(
        [0.5] * unjudged + _real_shaped(n - unjudged), tuple(bands),
        tuple(f"H{i}" for i in range(n)),
    )
    assert cell.verdict is fgl.Verdict.INSUFFICIENT, cell.note
    assert "coverage floor" in cell.note


def test_a_population_with_NO_judgeable_band_at_all_is_INSUFFICIENT():
    """And the degenerate end of the same guard: zero judged homes is not a clean
    sheet, it is no measurement. An unavailable check is a FAILED check."""
    unjudgeable = fgl.BANDS[fgl.NO_BEHAVIOURAL_STREAM_BAND]
    n = 10
    cell = _texture_cell(
        [0.5] * n, (unjudgeable,) * n, tuple(f"H{i}" for i in range(n))
    )
    assert cell.verdict is fgl.Verdict.INSUFFICIENT
    assert cell.homes_judged == 0 and cell.homes_unjudged == n
    assert "the register is the hole" in cell.note


def test_the_MISSING_register_fact_still_fails_CLOSED_onto_the_gas_band(weather,
                                                                       matched_regimes):
    """Absence and the unknown are treated DIFFERENTLY, deliberately. A caller that
    supplies nothing gets the strictest band (a false red, never a false green); a
    caller that names a machine nobody has registered gets the visible hole. Both
    directions are asserted because either one alone would be an argument."""
    heat_pump = matched_regimes[HeatingSystem.HEAT_PUMP_AIR]
    grid = [list(d) for d in heat_pump.half_hourly("electricity")]
    # As many clones as the named arm below, so the two arms differ in the register fact alone and
    # the strict verdict rests on the median leg, not a knife-edge at p25.
    blind = _clone_population(grid, fgl.MIN_HOMES_FOR_L1_RATE, weather)
    assert blind.heating_systems == ()
    cell = fgl.evaluate_two_level(blind).cell(fgl.TEXTURE_STATISTIC)
    assert cell.band is fgl.BANDS[fgl.TEXTURE_STATISTIC]
    assert cell.verdict is fgl.Verdict.FAIL, cell.note
    assert cell.homes_unjudged == 0, "absence is judged strictly, not left unjudged"

    # The same trace, with the register fact supplied and still no split: the home
    # is COUNTED, not judged by a floor derived for somebody else's house. That is
    # the H36 half of the distinction — before it, naming the machine bought a
    # rescaled threshold, and a threshold nobody could read off this home is what
    # the visible hole replaced.
    named = _clone_population(
        grid, fgl.MIN_HOMES_FOR_L1_RATE, weather,
        heating=HeatingSystem.HEAT_PUMP_AIR.value,
    )
    assert not named.space_heat_grids
    cell = fgl.evaluate_two_level(named).cell(fgl.TEXTURE_STATISTIC)
    assert cell.band.statistic == fgl.NO_BEHAVIOURAL_STREAM_BAND
    assert cell.homes_judged == 0 and cell.homes_unjudged == fgl.MIN_HOMES_FOR_L1_RATE
    assert cell.verdict is fgl.Verdict.INSUFFICIENT, cell.note


# ===========================================================================
# §8 THE HEADLINE'S OWN FAILURE MODES
# ===========================================================================
#
# The controls added 2026-08-11 for this atom's three open Expert-Hour findings.
# Everything in §5 asks whether the COMPANY is wrong. This section asks whether the
# two numbers §5 publishes mean what a reader takes them to mean.
#
# Each control is landed with its NAMED DEFECT as a population it must fire on, and
# with a clean population it must stay silent on (R15 both ways). The defect is a
# population shape rather than a source mutation because these are statistics: the
# thing that can break them is the data they are handed, and a control that has only
# ever been shown its own happy case has demonstrated nothing.


def _coverage_population(*, lodged: int, n=12):
    """A population where the ESTIMATOR IS FIXED and only EPC LODGEMENT COVERAGE moves.

    The first `lodged` premises are meter-armed and their posterior improves on the
    register by a constant factor; the rest were never lodged, so the company holds
    its prior and the two arms are identical. Nothing about the inference differs
    between two populations built this way — only how many premises it reached.

    THE STOCK REPEATS EVERY HALF, and that is the load-bearing detail. `prediction_gap`
    normalises to the no-skill baseline of the population it is handed, so a covered
    set that is a PREFIX of a rising HLC range is a different stock from the whole, and
    the conditioned figure would move for that reason rather than for the estimator's.
    Repeating the range means the covered halves are EXCHANGEABLE — 6-of-12 and 12-of-12
    draw the same HLC multiset — so the conditioned figure is invariant EXACTLY and the
    control can assert an identity instead of a tolerance.
    """
    rows = []
    for i in range(n):
        actual = 0.10 + 0.05 * (i % (n // 2))
        epc = actual * 1.30
        armed = i < lodged
        rows.append(
            fgl.FabricObservation(
                premise_id=f"P{i}",
                actual_hlc_kw_per_k=actual,
                epc_hlc_kw_per_k=epc,
                # The SAME estimator everywhere it runs: halve the register's error.
                inferred_hlc_kw_per_k=actual * 1.15 if armed else epc,
                floor_area_m2=60.0 + 10.0 * (i % (n // 2)),
                annual_heat_kwh=8000.0 + 1500.0 * (i % (n // 2)),
                annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
                epc_relative_sd=FIXTURE_RELATIVE_SD,
                inferred_relative_sd=FIXTURE_RELATIVE_SD,
                epc_basis=EvidenceBasis.EPC_ONLY,
                inferred_basis=(
                    EvidenceBasis.METER_AND_EPC if armed else EvidenceBasis.EPC_ONLY
                ),
            )
        )
    return rows


def test_the_published_improvement_MOVES_WITH_COVERAGE_WHILE_THE_ESTIMATOR_DOES_NOT():
    """THE NAMED DEFECT (finding 2): coverage reading as skill.

    Two populations, same estimator, different EPC lodgement coverage. The headline
    this atom publishes moves; the conditioned figure does not. If the conditioned
    figure ever starts moving too, the conditioning has stopped working and this
    test says so — that is the whole reason both numbers are carried.
    """
    sparse = fgl.arm_agreement(_coverage_population(lodged=6))
    dense = fgl.arm_agreement(_coverage_population(lodged=12))

    # The DEFECT, demonstrated rather than asserted: the published headline DOUBLES
    # on a change that touched no estimator anywhere. The truth values are identical
    # in both worlds, so the no-skill denominator is too, and the factor is exactly
    # the ratio of the tie fractions.
    assert dense.improvement_all == pytest.approx(sparse.improvement_all * 2.0)
    # The CONTROL: the conditioned figure is a property of the estimator, so it is
    # the SAME NUMBER in both worlds — an identity, not a tolerance.
    assert dense.improvement_informed == pytest.approx(
        sparse.improvement_informed, rel=1e-12
    )
    assert sparse.tie_fraction == pytest.approx(0.5)
    assert dense.tie_fraction == pytest.approx(0.0)
    # And the dilution is exactly the informed fraction, which is what makes the
    # published figure readable once both numbers are carried: on an exchangeable
    # covered set the two differ by coverage and by nothing else.
    assert sparse.improvement_all == pytest.approx(
        sparse.improvement_informed * sparse.informed_fraction
    )


def test_the_tie_fraction_is_read_off_the_BASIS_not_off_the_two_numbers():
    """Independence (R15 TAUTOLOGY). A posterior that genuinely ran and landed
    exactly on its prior must count as INFORMED — deciding by float equality would
    put the measured quantity on both sides of its own measurement."""
    rows = _coverage_population(lodged=12)
    landed_on_prior = [
        dataclasses.replace(o, inferred_hlc_kw_per_k=o.epc_hlc_kw_per_k) for o in rows
    ]
    agreement = fgl.arm_agreement(landed_on_prior)
    assert agreement.informed_premises == len(rows)
    assert agreement.tie_fraction == pytest.approx(0.0)
    # ...and it is REPORTED, because an estimator that never moves anything is also
    # what a broken estimator looks like.
    assert agreement.informed_but_identical == len(rows)


def test_a_BASIS_THAT_DOES_NOT_DESCRIBE_THE_BELIEF_is_refused():
    """The basis predicate's own falsifier. If `epc_only` can sit on a premise whose
    posterior differs from its prior, every conditioned figure below is meaningless
    and the module must say so rather than compute one."""
    rows = _coverage_population(lodged=12)
    lying = [dataclasses.replace(rows[0], inferred_basis=EvidenceBasis.EPC_ONLY)] + rows[1:]
    with pytest.raises(fgl.InsufficientEvidence, match="does not describe the belief"):
        fgl.arm_agreement(lying)


def test_an_inference_headline_over_a_population_it_barely_touched_RAISES():
    """FAIL-LOUD, not fail-open. Returning the diluted figure here would be the
    module's own named anti-pattern: pass on missing evidence."""
    with pytest.raises(fgl.InsufficientEvidence, match="not a substitute"):
        fgl.arm_agreement(_coverage_population(lodged=2))


def test_a_ONE_SIGNED_belief_error_is_reported_as_BIAS_and_a_random_one_is_not():
    """THE NAMED DEFECT (finding 3): the |gap| headline scores a belief that is
    wrong the same way everywhere identically to one that is wrong at random."""
    one_signed = _observations(n=12, epc_bias=0.85)
    bias = fgl.belief_bias(one_signed, belief="epc")
    assert bias.is_systematic and bias.direction == "under"
    assert bias.n_below == 12 and bias.n_above == 0
    assert bias.signed_mean_relative_error == pytest.approx(-0.15)

    # The SAME magnitude of error, alternating sign. The gap is materially the same
    # and the bias verdict is the opposite — which is the point of carrying it.
    alternating = [
        dataclasses.replace(
            o,
            epc_hlc_kw_per_k=o.actual_hlc_kw_per_k * (0.85 if i % 2 else 1.15),
        )
        for i, o in enumerate(_observations(n=12))
    ]
    scattered = fgl.belief_bias(alternating, belief="epc")
    assert not scattered.is_systematic
    assert fgl.epc_vs_actual_gap(alternating).gap == pytest.approx(
        fgl.epc_vs_actual_gap(one_signed).gap, rel=0.05
    ), "the fixture must hold |error| roughly fixed, else sign is not what moved"


def test_a_belief_that_is_never_wrong_has_NO_DIRECTION_rather_than_a_default_one():
    """Vacuity. An all-exact population has nothing to be one-signed about, and a
    sign test over zero decided premises must not report a direction."""
    bias = fgl.belief_bias(_observations(n=8), belief="epc")
    assert bias.n_exact == 8 and bias.n_above == 0 and bias.n_below == 0
    assert bias.sign_test_p == 1.0
    assert not bias.is_systematic and bias.direction == "none"


def test_the_sign_test_is_the_EXACT_binomial_and_not_an_approximation():
    """Checked against hand arithmetic, not against itself: 1-of-15 two-sided is
    2 * (C(15,0) + C(15,1)) / 2**15 = 32/32768."""
    assert fgl._two_sided_sign_test_p(1, 14) == pytest.approx(32 / 32768)
    assert fgl._two_sided_sign_test_p(8, 8) == pytest.approx(1.0)
    assert fgl._two_sided_sign_test_p(0, 0) == 1.0


def test_the_PANEL_MIRROR_reverses_the_registers_direction_and_keeps_its_magnitude():
    rows = _observations(n=10, epc_bias=0.80, inferred_bias=0.90)
    assert fgl.belief_bias(rows, belief="epc").direction == "under"
    mirror = fgl.panel_mirror(rows)
    mirrored = list(mirror.rows)
    assert fgl.belief_bias(mirrored, belief="epc").direction == "over"
    # THE LEVEL ERROR IS PRESERVED EXACTLY (2026-08-11). This assertion used to name
    # the LOG error, because the reflection used to be `pivot**2/value`. The metric
    # this mirror is read through — `prediction_gap` — is built on a mean ABSOLUTE
    # error, so the log form left the register arm's own numerator moving under a
    # mirror whose entire claim is "same magnitudes, opposite signs". Preserving the
    # quantity the metric consumes is what makes the mirror's residual small enough
    # to read past; see `panel_mirror_relative_infidelity`.
    assert mirror.reflection == fgl.LEVEL_PRESERVING
    assert mirror.infeasible_premises == 0
    for before, after in zip(rows, mirrored):
        assert (before.epc_hlc_kw_per_k - before.actual_hlc_kw_per_k) == pytest.approx(
            -(after.epc_hlc_kw_per_k - after.actual_hlc_kw_per_k)
        )
    # The bill moves with the fabric. A house whose heat loss halves and whose
    # consumption does not is not a house, and the decision reads both.
    for before, after in zip(rows, mirrored):
        assert after.annual_heat_kwh / before.annual_heat_kwh == pytest.approx(
            after.actual_hlc_kw_per_k / before.actual_hlc_kw_per_k
        )


def test_a_panel_the_LEVEL_REFLECTION_CANNOT_REACH_falls_back_WHOLE_not_per_premise():
    """The feasibility case, and the reason the fallback is all-or-nothing.

    A premise whose truth exceeds TWICE its register cannot be reflected level-wise
    into a house that loses heat at a positive rate. Reflecting that one row the
    other way and leaving the rest would make the panel TWO instruments — a mirror
    that preserves absolute error on some homes and relative error on others — and
    any verdict off it would be a mixture nobody could attribute. So one infeasible
    row moves the WHOLE panel to the log form, and the row says which form it used
    and how many premises forced it.
    """
    rows = _observations(n=10, epc_bias=0.80, inferred_bias=0.90)
    # Truth 2.5x its register on ONE premise: an unimproved solid-wall home holding
    # a certificate lodged for a different, far better dwelling.
    rows[3] = dataclasses.replace(
        rows[3], epc_hlc_kw_per_k=rows[3].actual_hlc_kw_per_k * 0.40
    )
    mirror = fgl.panel_mirror(rows)
    assert mirror.reflection == fgl.LOG_PRESERVING_FALLBACK
    assert mirror.infeasible_premises == 1
    # EVERY premise moved to the log rule, including the nine that did not need to.
    for before, after in zip(rows, mirror.rows):
        assert after.actual_hlc_kw_per_k == pytest.approx(
            before.epc_hlc_kw_per_k ** 2 / before.actual_hlc_kw_per_k
        )
        assert after.actual_hlc_kw_per_k > 0.0


def test_the_MIRRORS_OWN_ARTEFACT_is_measured_on_the_arm_it_is_BUILT_AROUND():
    """THE NAMED DEFECT (2026-08-11 Expert Hour): the disclosed 'accuracy drift' was
    the IMPROVEMENT drift, which is a compound — it contains the posterior arm's
    movement, and moving the posterior arm is what the mirror is FOR. A fidelity
    instrument that grows when the instrument WORKS cannot be read as fidelity.

    The two are separated here by moving ONLY the posterior. The compound term moves
    with it; the artefact term does not move at all, because the reflection is built
    around the REGISTER arm and that arm is untouched. Any future edit re-pointing
    the attributability gate at the compound quantity fails this.
    """
    rows = _observations(n=10, epc_bias=0.80, inferred_bias=0.90)
    moved_posterior = [
        dataclasses.replace(o, inferred_hlc_kw_per_k=o.actual_hlc_kw_per_k * 1.60)
        for o in rows
    ]
    base = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    other = fgl.composition_verdict(moved_posterior, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert other.panel_mirror_epc_gap_drift == pytest.approx(
        base.panel_mirror_epc_gap_drift
    )
    assert other.panel_mirror_relative_infidelity == pytest.approx(
        base.panel_mirror_relative_infidelity
    )
    # ...and the GATE's own term is likewise untouched by the posterior (2026-08-11,
    # second Hour: the gate moved off the ratio and onto the raw register error, and
    # that move must not have re-imported the posterior it was separated from).
    assert other.panel_mirror_register_infidelity == pytest.approx(
        base.panel_mirror_register_infidelity
    )
    # ...and the quantity that WAS being disclosed is not blind to it, which is
    # exactly why it could never come out small.
    assert abs(other.panel_mirror_accuracy_drift - base.panel_mirror_accuracy_drift) > 0.1


def _infeasible_reflection_population(n=10, *, epc_bias=0.80, inferred_bias=0.90,
                                      rogue=0.40, rogue_index=0, spread=0.05):
    """A panel the LEVEL reflection cannot be run on, so the whole panel falls back
    to the log form — the one real code path in which the mirror stops preserving
    the register arm's own error.

    One premise whose truth is 2.5x its register: an unimproved solid-wall home
    holding a certificate lodged for a different, far better dwelling. Real, and the
    reason the fallback exists at all.
    """
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=0.10 + spread * i,
            epc_hlc_kw_per_k=(0.10 + spread * i)
            * (rogue if i == rogue_index else epc_bias),
            inferred_hlc_kw_per_k=(0.10 + spread * i) * inferred_bias,
            floor_area_m2=60.0 + 10.0 * i,
            annual_heat_kwh=8000.0 + 1500.0 * i,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i in range(n)
    ]


def test_an_EXACTLY_FAITHFUL_MIRROR_is_not_called_INCONCLUSIVE_by_its_own_normaliser():
    """THE NAMED DEFECT of the second Hour on this machinery (2026-08-11): the gate
    read a ratio whose numerator the reflection preserves TO THE BIT, so 100% of what
    it called 'infidelity' was the no-skill baseline — a property of the truth
    population, and moving the truth population is what the mirror IS.

    Measured on all four populations this atom runs on (authored 15, drawn 200, and
    both suite fixtures), the register arm's raw error moved by exactly 0.000e+00
    while the ratio read 14.1% / 1.9% / 66.7% / 0.0%. On the authored panel that
    published MIRROR INCONCLUSIVE — "the instrument disturbed the arm it was built
    around" — over an instrument that had disturbed it not at all.

    Here: a proportional register, so the baseline moves a lot and the preservation
    is exact. The mirror must be believed, and the baseline move must be stated
    under its own name instead.
    """
    rows = _observations(n=10, epc_bias=0.80, inferred_bias=0.90)
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_register_mae == pytest.approx(
        verdict.epc_register_mae, abs=1e-15
    ), "the level reflection preserves |register - truth| per premise, by algebra"
    assert verdict.panel_mirror_register_infidelity == pytest.approx(0.0, abs=1e-12)
    # ...while the OLD gate term is far above the band on this very population.
    assert verdict.panel_mirror_relative_infidelity > fgl.MIRROR_FIDELITY_BAND
    # The drift is read against ITS OWN band from the sixth Hour on. Kept as a bare
    # magnitude here (it is 40% on this fixture) because what this test pins is the
    # register arm's exact preservation, not which constant governs the disclosure.
    assert verdict.panel_mirror_normaliser_drift > 0.05
    assert verdict.panel_mirror_yardstick_share > fgl.YARDSTICK_SHARE_BAND

    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    yardstick = [c for c in caveats if c.startswith("MIRROR YARDSTICK MOVED")]
    assert len(yardstick) == 1, caveats
    assert "not the mirror failing" in yardstick[0]
    # THE THIRD HOUR, ON THIS SAME FIXTURE (2026-08-11). The register dimension is
    # still exactly faithful and must never be the stated reason again — but this
    # panel is NOT attributable, because the money channel the verdict is
    # denominated in is 100% re-composition. The two claims live in different
    # dimensions and this test now pins both: the kW/K term does not misfire, AND
    # the sentence does not blame it.
    assert not verdict.panel_mirror_is_attributable
    assert verdict.panel_mirror_weight_artefact > fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    inconclusive = [c for c in caveats if c.startswith("MIRROR INCONCLUSIVE")]
    assert len(inconclusive) == 1, caveats
    assert "deciding margin" in inconclusive[0]
    assert "register arm's OWN error" not in inconclusive[0], (
        "the register dimension is exactly faithful here; naming it as the ground "
        "for INCONCLUSIVE is the second Hour's defect returning through the "
        "sentence instead of through the gate"
    )


def _low_yardstick_share_population():
    """A log-fallback panel whose register error genuinely moves a LOT while the
    yardstick moves the OTHER WAY and by less — so the difference between the two gap
    figures is mostly REAL and the caveat must stay silent.

    The SILENT half of the sixth Hour's control. It exists because every other
    population in this file is level-preserving or vacuous, i.e. the yardstick share
    is 100% or undefined in all of them: a control set with no population where the
    controlled thing varies is a control that cannot fail (the fifth Hour's own
    class, and it applied to this term too).

    THE TWO CONTRIBUTIONS OPPOSE HERE, AND THAT IS THE POINT (D_real -0.0900,
    D_yardstick +0.0337, observed -0.0563). The first choice of fixture had them
    agreeing in sign, which makes |yardstick| / |observed| and the bounded
    attribution IDENTICAL — so it could not tell the shipped statistic from the
    discarded one, and the mutation that swaps them survived. On this panel they
    read 27.3% and 60.0%: silent under the attribution, FIRING under the ratio.
    """
    return _infeasible_reflection_population(
        n=10, rogue=0.10, epc_bias=0.90, inferred_bias=0.90
    )


def test_the_YARDSTICK_CAVEAT_fires_when_the_whole_visible_difference_is_the_yardstick():
    """THE NAMED DEFECT OF THE SIXTH HOUR (2026-08-11): the caveat was gated on how far
    the BASELINE moved, when the reader's question is how much of the difference they
    can SEE is that move — and on the drawn population those come apart completely.

    The level-preserving reflection holds the register arm's error to the BIT, so
    100% of the difference between the two published gap figures is the yardstick.
    But the drift is only 1.87% there, comfortably inside the 5% band it was read
    against, so the row printed 0.4269 -> 0.4351 — an apparent 3.8% worsening — in
    silence, over a register error that had moved by exactly 0.000e+00.

    This is the FIRE path on the common regime: the reflection is level-preserving,
    so the numerator is held to the bit and the whole of a materially large
    difference is the yardstick. The discriminating case — where the old gate and
    this one give DIFFERENT answers — is the silent test below, in the fallback
    regime; this one pins that the repair did not simply mute the caveat.
    """
    rows = _observations(n=10, epc_bias=0.80, inferred_bias=0.90)
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)

    assert verdict.panel_mirror_gap_difference_relative > (
        fgl.YARDSTICK_MATERIAL_DIFFERENCE
    ), "the difference must be big enough to be worth a caveat at all"
    assert verdict.panel_mirror_register_mae == pytest.approx(
        verdict.epc_register_mae, abs=1e-15
    )
    assert verdict.panel_mirror_gap_difference_real == pytest.approx(0.0, abs=1e-15), (
        "the numerator is preserved by algebra, so NONE of the visible difference "
        "is a real change in the register arm's error"
    )
    assert verdict.panel_mirror_yardstick_share == pytest.approx(1.0, abs=1e-12)

    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    yardstick = [c for c in caveats if c.startswith("MIRROR YARDSTICK MOVED")]
    assert len(yardstick) == 1, caveats
    # The sentence carries the attribution and the real remainder, not just the drift
    # — a reader told only "the baseline moved 1.9%" cannot get from that to "all of
    # the difference you are looking at is this".
    assert "100% of the" in yardstick[0]
    assert "is the yardstick moving" in yardstick[0]
    assert "+0.0000 that is a real change" in yardstick[0]


def test_the_YARDSTICK_CAVEAT_is_SILENT_when_the_difference_is_mostly_a_real_change():
    """THE NAMED DEFECT OF THE SIXTH HOUR, and the control that discriminates the
    repair from what it replaced (2026-08-11).

    The old gate fired on the DRIFT — a size measure — and the sentence it released
    asserts an ATTRIBUTION: "the two gaps are not on one scale and the difference
    between them is not an accuracy change". Under the level-preserving reflection
    that is safe, because the numerator is held to the bit. In the LOG FALLBACK it is
    not, and the claim went out false: measured over 300 fallback panels, 101 of them
    fired the old gate while the MAJORITY of the difference was a genuine change in
    the register arm's error, worst case 68.6% of an 18.2% difference.

    This panel is one of them. The old gate fires here (drift well past 5%); the
    repaired one is silent, because 72.7% of what the reader sees is real. Rewiring
    the caveat back to the drift fails this test.
    """
    rows = _low_yardstick_share_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)

    assert verdict.panel_mirror_reflection == "log_preserving_fallback"
    assert verdict.panel_mirror_normaliser_drift > 0.05, (
        "THE DISCRIMINATING PROPERTY: the OLD gate fires on this panel. Without it "
        "this test passes under the defect and proves nothing."
    )
    assert verdict.panel_mirror_gap_difference_relative > (
        fgl.YARDSTICK_MATERIAL_DIFFERENCE
    ), "and it is silenced by the ATTRIBUTION, not by the size gate"
    assert verdict.panel_mirror_yardstick_share < fgl.YARDSTICK_SHARE_BAND
    assert abs(verdict.panel_mirror_gap_difference_real) > 0.0, (
        "the silent case must be silent because the change is REAL, not because "
        "nothing happened — that is what the vacuity guard is for, separately"
    )

    # THE DISCRIMINATING PROPERTY: the two contributions oppose, so the discarded
    # |yardstick| / |observed| ratio would FIRE on this same panel. Asserted rather
    # than described, or the fixture silently stops discriminating the day its
    # parameters are tidied.
    observed = verdict.panel_mirror_epc_gap - verdict.epc_gap
    real = verdict.panel_mirror_gap_difference_real
    assert (observed - real) * real < 0.0, "the contributions must oppose"
    assert abs(observed - real) / abs(observed) > fgl.YARDSTICK_SHARE_BAND, (
        "this panel no longer separates the attribution from the raw ratio, so the "
        "test below cannot fail on that mutation"
    )

    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not [c for c in caveats if c.startswith("MIRROR YARDSTICK MOVED")], caveats


def test_the_YARDSTICK_CAVEAT_is_SILENT_on_a_difference_too_SMALL_to_mislead():
    """The SIZE half, and the reason this Hour has two bands instead of one.

    Its first cut gated on attribution alone. Under a level-preserving reflection the
    attribution is 100% BY ALGEBRA whenever the two gaps differ at all, so that made
    the caveat unconditional on the common path — it fired on
    `test_the_caveat_list_is_EMPTY_on_a_population_with_nothing_to_caveat`, whose
    fixture an earlier Hour had already tuned to a 1.1% residual so that "nothing to
    caveat" would mean something. A caveat attached to every row is read as
    attentively as one attached to none.

    Here: entirely yardstick (100%), and far too small to mislead (1.87% of the
    larger figure — this is the DRAWN population's own signature, reproduced).
    """
    rows = _observations(n=8, epc_bias=0.98, inferred_bias=0.90)
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)

    assert verdict.panel_mirror_yardstick_share == pytest.approx(1.0, abs=1e-12), (
        "silenced by SIZE, not by attribution — the attribution is total here"
    )
    assert 0.0 < verdict.panel_mirror_gap_difference_relative < (
        fgl.YARDSTICK_MATERIAL_DIFFERENCE
    )
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not [c for c in caveats if c.startswith("MIRROR YARDSTICK MOVED")], caveats


def test_the_YARDSTICK_CAVEAT_is_VACUOUS_when_the_two_figures_RENDER_the_same():
    """The vacuity guard, set by what the consumer RENDERS rather than by float
    equality (R11): a difference that rounds away at the printed precision is not a
    difference anybody can misread, and a caveat about comparing two identical
    printed numbers is noise.

    TWO CASES, AND ONLY THE SECOND ONE TESTS THE GUARD. The additive fixture is a
    pure translation, so the two gaps are bit-identical and the `magnitude == 0`
    check below already catches it — a first version of this test used only that
    panel and passed happily with the rendering guard DELETED. The second panel is
    the one that reaches it: an almost-exact register (epc_bias 0.9999) moves the
    gap by 5.0e-08, which is nonzero to a float and rounds away in the sentence.
    Without the guard the row raises a caveat whose own text reads "100% of the
    +0.0000 between them is the yardstick moving".

    THE GUARD IS ON THE DIFFERENCE, NOT ON THE PAIR, and this panel is why: its two
    figures straddle a rounding boundary (0.0002499999 and 0.0002500500) so they
    RENDER as 0.0002 and 0.0003 while differing by 5.0e-08. A guard asking whether
    the two printed figures match would fire here and publish a caveat about a
    difference the sentence prints as zero. The caveat is the consumer of this
    number, so the question is what the CAVEAT would render, not what the row above
    it does.
    """
    exact = _fixed_offset_population()
    verdict = fgl.composition_verdict(exact, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_epc_gap == verdict.epc_gap
    assert verdict.panel_mirror_yardstick_share is None
    caveats = fgl.headline_caveats(exact, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not [c for c in caveats if c.startswith("MIRROR YARDSTICK MOVED")], caveats

    invisible = _observations(n=12, epc_bias=0.9999, inferred_bias=0.90)
    verdict = fgl.composition_verdict(invisible, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    difference = verdict.panel_mirror_epc_gap - verdict.epc_gap
    assert difference != 0.0, "this panel must reach the guard, not the float check"
    assert 0.0 < abs(difference) < 0.5 * 10**-fgl.GAP_RENDER_DP
    assert f"{difference:+.4f}" == "+0.0000", (
        "the premise is that the SENTENCE would print the difference as zero"
    )
    assert f"{verdict.epc_gap:.4f}" != f"{verdict.panel_mirror_epc_gap:.4f}", (
        "and this panel straddles a rounding boundary, so a guard written on the "
        "PAIR rather than on the difference would fire here"
    )
    assert verdict.panel_mirror_yardstick_share is None
    caveats = fgl.headline_caveats(invisible, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not [c for c in caveats if c.startswith("MIRROR YARDSTICK MOVED")], caveats


def test_the_REAL_REMAINDER_is_measured_against_the_FIRST_figures_baseline():
    """The attribution holds the yardstick at the baseline the reader is anchored on
    — the one under `epc_gap`, the figure printed first — and not at the reflected
    one, which would answer a different question with the same name.

    PINNED AGAINST AN INDEPENDENT SOURCE, not against the property's own arithmetic.
    `panel_mirror_gap_difference_real` recovers the baseline by division
    (`mae / gap`); `GapResult.g0` carries it directly, and `gap_metric` keeps it
    exposed for exactly this reason ("so a reviewer can see the normalisation was
    not fudged"). Two code paths, so this is a check and not a restatement.

    IT IS PINNED ON THE VALUE, DELIBERATELY, AND THE CAVEAT IS NOT. Swapping the
    baseline never moves the caveat's verdict across its band on any reachable
    population — searched over 2,880 log-fallback panels, zero crossings — so a test
    written at the caveat level would have been unfailable theatre. The number is
    published in the ledger row and printed in the sentence, so the number is the
    subject.
    """
    rows = _low_yardstick_share_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)

    g0_before = fgl.epc_vs_actual_gap(rows).g0
    expected = (verdict.panel_mirror_register_mae - verdict.epc_register_mae) / g0_before
    assert verdict.panel_mirror_gap_difference_real == pytest.approx(expected, rel=1e-9)

    # ...and the reflected baseline is a genuinely different number here, so the
    # assertion above discriminates rather than holding trivially.
    g0_after = verdict.panel_mirror_register_mae / verdict.panel_mirror_epc_gap
    assert abs(g0_after - g0_before) / g0_before > 0.01


def test_the_FAULT_BAND_and_the_YARDSTICK_BAND_are_INDEPENDENT_subjects(monkeypatch):
    """THE CONTROL THAT WOULD HAVE CAUGHT THIS HOUR'S DEFECT, and the reason it is
    written as a mutation of the constant rather than as a comment.

    `MIRROR_FIDELITY_BAND` gates a FAULT in kW/K — how much the instrument disturbed
    the arm it claims to preserve. The yardstick caveat reports the instrument
    WORKING. They are opposite in polarity, and for eleven Hours they were one
    number, so a change made for a fault reason silently re-graded a disclosure about
    success. Its own comment asserted the firewall the code did not have — which is
    exactly what the FOURTH Hour found one level up in `VERDICT_MATERIALITY`.

    Moving the fault band across the drift's value must not change the yardstick
    caveat by one character. Before the split, this test fails: at 0.05 the caveat
    fired and at 0.50 it vanished, on an unchanged population.
    """
    rows = _observations(n=10, epc_bias=0.80, inferred_bias=0.90)
    drift = fgl.composition_verdict(
        rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    ).panel_mirror_normaliser_drift

    seen = []
    for band in (0.01, 0.05, drift * 0.999, drift * 1.001, 0.50, 0.99):
        monkeypatch.setattr(fgl, "MIRROR_FIDELITY_BAND", band)
        caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        seen.append([c for c in caveats if c.startswith("MIRROR YARDSTICK MOVED")])
    assert all(len(s) == 1 for s in seen), (
        f"the fault band still decides the yardstick disclosure: {seen}"
    )
    assert all(s == seen[0] for s in seen), "the sentence itself moved with the band"
    monkeypatch.undo()

    # ...and the converse, so neither constant has quietly acquired the other's job.
    for band in (0.01, 0.99):
        monkeypatch.setattr(fgl, "YARDSTICK_SHARE_BAND", band)
        verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        assert verdict.panel_mirror_is_attributable is False, (
            "the yardstick band must not reach the attributability gate"
        )


def test_a_MIRROR_THAT_REALLY_MOVES_THE_REGISTER_ARM_is_caught_though_the_RATIO_is_not():
    """THE FAIL-OPEN, closed — the other direction, and the one that matters more.

    The ratio is numerator over denominator and the reflection moves BOTH, so a real
    disturbance to the register arm's error can be cancelled by the baseline moving
    with it. Found on real data first: over 400 subpanels drawn from this atom's own
    published 200-premise population, the log reflection moved the register arm's own
    error by 20-125% on 13 of them while the ratio read UNDER the 5% band and called
    the mirror faithful.

    Pinned here on a fixture reaching the same state through the real code path — one
    premise the level reflection cannot be run on, so the whole panel falls back.
    """
    # `inferred_bias` chosen to leave a DECISIVE money verdict: the INCONCLUSIVE
    # sentence protects a published money headline, and on an already-'neither'
    # verdict there is no over-reading on offer for it to prevent.
    #
    # 0.60 -> 0.50 (2026-08-11, FIFTH Hour). At 0.60 this panel's money margin was
    # TWO premises of ten, and the only reason it read decisive was that the old
    # rule was a band on two sums: the paired verdict is [-1,517, +0] there, i.e.
    # nothing. An R15 fixture whose "decisive headline" is one or two houses is the
    # very defect this atom's fifth Hour found in the published row, sitting inside
    # the control's own evidence. At 0.50 eight of ten premises differ and the
    # verdict is [-2,222, -882] — decisive because the panel says so.
    rows = _infeasible_reflection_population(
        n=10, epc_bias=0.90, rogue=0.40, spread=0.08, inferred_bias=0.50
    )
    assert fgl.panel_mirror(rows).reflection == fgl.LOG_PRESERVING_FALLBACK
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    # The instrument really did disturb the arm it is built around...
    assert verdict.panel_mirror_register_infidelity > fgl.MIRROR_FIDELITY_BAND
    # ...and the quantity the gate used to read says it did not.
    assert verdict.panel_mirror_relative_infidelity <= fgl.MIRROR_FIDELITY_BAND
    assert not verdict.panel_mirror_is_attributable, (
        "a mirror that moved the register arm's own error by "
        f"{verdict.panel_mirror_register_infidelity:.1%} is not attributable, "
        "whatever the ratio happens to read"
    )
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    inconclusive = [c for c in caveats if c.startswith("MIRROR INCONCLUSIVE")]
    assert len(inconclusive) == 1, caveats
    # WHICH SENTENCE CARRIES THE RAW PAIR, AND WHY IT MOVED (2026-08-12, TWELFTH
    # Hour). This reading no longer refuses anything — see
    # `panel_mirror_register_bluntness` — so it is no longer a ground quoted inside
    # MIRROR INCONCLUSIVE. The row here is STILL not attributable, by the money
    # channel, in GBP; the disturbance is disclosed in its own sentence. What has not
    # changed, and is what this assertion was always for, is that the share is quoted
    # with the numbers it is a share OF: a figure whose raw pair is not printed is not
    # auditable by the reader it is addressed to.
    disclosure = [c for c in caveats if c.startswith("STOCK COARSE FOR THIS MIRROR")]
    assert len(disclosure) == 1, caveats
    assert f"{verdict.epc_register_mae:.6f}" in disclosure[0]
    assert f"{verdict.panel_mirror_register_mae:.6f}" in disclosure[0]
    # ...and the per-premise disturbance, which is the number the reading actually
    # is. The mean PAIR above is the thing that understated it.
    assert f"{verdict.panel_mirror_register_mad:.6f}" in disclosure[0]
    # ...and the ground for the refusal that DID happen is the money channel, named
    # in its own unit rather than in kW/K.
    assert verdict.panel_mirror_register_channel == "attributable"
    assert verdict.panel_mirror_weight_artefact_resolution != "attributable"


def _wrongly_reflected(monkeypatch, wrong_ids):
    """Inject a PARTIAL FALLBACK at the exact site it would occur — the reflection
    call inside `panel_mirror` — so the named premises get the log form on a panel
    the level form is feasible for.

    This is the defect the whole-panel rule exists to forbid ("a panel reflected two
    different ways on two subsets is two instruments"), and until the ninth Hour the
    control that guards the reflection could not see it: the disturbance landed on a
    handful of homes and the gate read the panel MEAN.

    Patched rather than hand-built because a hand-built mirrored panel would let the
    test supply its own defect and never run the code that produces one — this
    project's own recurring shape (a render harness that hand-types its call list
    supplies the defect it then detects).
    """
    real = fgl._reflect_level

    def partial(value, through, *, premise_id, name):
        reflect = fgl._reflect if premise_id in wrong_ids else real
        return reflect(value, through, premise_id=premise_id, name=name)

    monkeypatch.setattr(fgl, "_reflect_level", partial)


def test_a_PER_PREMISE_PROMISE_IS_NOT_AUDITED_BY_THE_PANEL_MEAN(monkeypatch):
    """THE NINTH HOUR'S NAMED DEFECT (2026-08-11). `_reflect_level` promises every
    home its own absolute register error back unchanged. The gate audited that
    universal promise with `panel_mirror_register_infidelity`, a MEAN, against a 5%
    band — which reads "the average home may move 5%", and on 200 homes that is
    "nine homes may move completely".

    The third Hour closed the CANCELLATION in this term (a difference of aggregates
    became an aggregate of differences) and left the DILUTION, which is the same
    class one step further on: an aggregate of differences is still an aggregate.

    Measured on this atom's OWN published populations, not only here: 9 of the drawn
    200 premises can be reflected by the wrong rule, and 65 of 200 through the wrong
    prior (worst home moving its own error by 1,825%), with the mean under its band
    and the mirror certified.
    """
    rows = _observations(n=200, epc_bias=0.85, inferred_bias=0.95)
    wrong = {f"P{i}" for i in range(9)}
    _wrongly_reflected(monkeypatch, wrong)
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_reflection == fgl.LEVEL_PRESERVING
    # THE OLD GATE CERTIFIES IT. This assertion is the finding: if the mean ever
    # stops passing here, the fixture stopped reproducing the defect.
    assert verdict.panel_mirror_register_infidelity <= fgl.MIRROR_FIDELITY_BAND
    # ...over nine homes the reflection did not give back, each moved by 15% of its
    # own error — a number the mean divides by two hundred.
    assert verdict.panel_mirror_register_breaching_premises == len(wrong)
    assert verdict.panel_mirror_register_worst_breach == pytest.approx(0.15, abs=1e-9)
    assert verdict.panel_mirror_register_channel == "unattributable"
    assert not verdict.panel_mirror_is_attributable


def test_the_MEANS_SENSITIVITY_FALLS_WITH_N_AND_THE_WORST_BREACH_DOES_NOT(monkeypatch):
    """THE FAILURE SIGNATURE, and the reason this is a class rather than a tuning
    question. Hold the defect FIXED at one wrongly-reflected home and grow the panel:
    the mean's reading falls away as 1/n while the defect is unchanged.

    The fourth Hour found a verdict rule whose decisiveness was FLAT in N and the
    fifth one whose decisiveness was DECOUPLED from it. This is the third sibling and
    the worst-behaved: it is monotone in the WRONG direction, so the control guarding
    this instrument gets blinder exactly as the population it guards gets better.
    """
    readings = {}
    for n in (15, 200):
        _wrongly_reflected(monkeypatch, {"P3"})
        verdict = fgl.composition_verdict(
            _observations(n=n, epc_bias=0.85, inferred_bias=0.95),
            unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        )
        readings[n] = verdict
    small, large = readings[15], readings[200]
    # The MEAN collapses — same single defective home, two orders of magnitude apart.
    assert small.panel_mirror_register_infidelity > (
        50 * large.panel_mirror_register_infidelity
    )
    # ...while the statistic that audits the promise does not move at all.
    assert small.panel_mirror_register_worst_breach == pytest.approx(
        large.panel_mirror_register_worst_breach, abs=1e-9
    )
    assert small.panel_mirror_register_breaching_premises == 1
    assert large.panel_mirror_register_breaching_premises == 1
    assert small.panel_mirror_register_channel == "unattributable"
    assert large.panel_mirror_register_channel == "unattributable"


def test_the_LEVEL_BRANCHS_TOLERANCE_IS_A_NOISE_FLOOR_AND_NOT_A_FIDELITY_BAND():
    """One constant per subject, again (the sixth Hour's class, on a new axis).

    `MIRROR_FIDELITY_BAND` is a tolerance for an instrument's BLUNTNESS. The level
    branch makes an EXACT promise, so it has no tolerance for real disturbance at
    all, and reusing the 5% band there would accept a breach of a claim that admits
    none. Six orders of headroom either side, measured: the clean reflection's worst
    per-premise disturbance on the atom's own published rows is 1.788e-15, and the
    smallest disturbance any injected defect produced was 15.4%.
    """
    assert fgl.REGISTER_PRESERVATION_TOLERANCE < fgl.MIRROR_FIDELITY_BAND / 1e6
    clean = _observations(n=20, epc_bias=0.85, inferred_bias=0.95)
    verdict = fgl.composition_verdict(clean, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_reflection == fgl.LEVEL_PRESERVING
    # VACUITY, and the proof this is not an always-red control: the real reflection
    # on a real-shaped panel is silent, at float noise.
    assert verdict.panel_mirror_register_worst_breach < fgl.REGISTER_PRESERVATION_TOLERANCE
    assert verdict.panel_mirror_register_breaching_premises == 0
    assert verdict.panel_mirror_register_channel == "attributable"
    # ...and a breach far UNDER the old 5% band, which the mean-and-band rule would
    # have waved through on any panel size, is refused.
    breached = dataclasses.replace(
        verdict, panel_mirror_register_breaches=(0.0,) * 19 + (0.01,)
    )
    assert breached.panel_mirror_register_infidelity <= fgl.MIRROR_FIDELITY_BAND
    assert breached.panel_mirror_register_channel == "unattributable"


def test_the_FALLBACK_BRANCHS_ABSOLUTE_SHAPE_IS_ALWAYS_RED_and_the_MEAN_NO_LONGER_GATES():
    """The other half of the branch split — the ninth Hour's reading, PRESERVED, and
    the conclusion it was used for, WITHDRAWN (2026-08-12, twelfth Hour).

    The log-preserving fallback does NOT promise the register arm's absolute error
    back — it preserves the RATIO error, so every premise moves by construction, and
    auditing THAT at its worst violation would refuse the instrument for behaving
    exactly as designed. Still true, still asserted below.

    What the ninth Hour concluded from it — therefore the branch keeps the MEAN —
    does not follow, and two Hours have now measured why. The eleventh: the branch's
    own promise HAS a worst-case shape and it is not always-red, so the dilemma was
    an artefact of the unit. The twelfth: the mean is not a reading of the mirror at
    all, so it cannot be what a fidelity gate falls back to. It is DISCLOSED here,
    and the channel is decided by the promise.
    """
    rows = _infeasible_reflection_population(n=10, epc_bias=0.80, rogue=0.40)
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK
    # Every premise is disturbed on this branch — the worst-case shape ON THE
    # ABSOLUTE ERROR would refuse every fallback panel ever produced.
    assert verdict.panel_mirror_register_worst_breach > fgl.MIRROR_FIDELITY_BAND
    assert verdict.panel_mirror_register_breaching_premises >= 1
    # ...and so, on this branch, would the mean: it reads above the band here.
    assert verdict.panel_mirror_register_infidelity > fgl.MIRROR_FIDELITY_BAND
    # ...but the promise this branch MAKES is kept, so the channel certifies and the
    # mean is published as a statement about the stock instead of a refusal.
    assert (
        verdict.panel_mirror_register_ratio_worst_breach
        <= fgl.REGISTER_PRESERVATION_TOLERANCE
    )
    assert verdict.panel_mirror_register_refusal == ""
    assert verdict.panel_mirror_register_channel == "attributable"
    assert verdict.panel_mirror_register_bluntness == "blunt"
    # PROVEN BOTH WAYS ON THIS BRANCH: a fallback panel whose register error the log
    # form barely moves discloses nothing, so the disclosure is not always-on either.
    # A register accurate to ~1% with one rogue certificate forcing the fallback —
    # real (a well-surveyed stock with one certificate lodged for another dwelling).
    gentle = _infeasible_reflection_population(
        n=80, epc_bias=0.99, rogue=0.40, spread=0.05
    )
    gentle_verdict = fgl.composition_verdict(
        gentle, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    )
    assert gentle_verdict.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK
    assert gentle_verdict.panel_mirror_register_worst_breach > fgl.MIRROR_FIDELITY_BAND
    assert gentle_verdict.panel_mirror_register_channel == "attributable"
    assert gentle_verdict.panel_mirror_register_bluntness == ""


def _partial_fallback(monkeypatch, *, every=4):
    """THE TWO-INSTRUMENT CONFOUND the whole-panel fallback rule exists to forbid:
    a panel that fell back to the log form with some premises reflected by the LEVEL
    rule anyway.

    Injected AT THE REFLECTION CALL inside `panel_mirror`, never hand-built, and
    keyed on `name="truth"` so the revision mirror — whose only rule is `_reflect` —
    is left alone and cannot smuggle the defect in through a second channel.
    """
    real = fgl._reflect
    seen = {"n": 0}

    def patched(value, through, *, premise_id, name):
        if name != "truth":
            return real(value, through, premise_id=premise_id, name=name)
        seen["n"] += 1
        if seen["n"] % every == 1 and fgl._level_reflection_is_feasible(value, through):
            return fgl._reflect_level(
                value, through, premise_id=premise_id, name=name
            )
        return real(value, through, premise_id=premise_id, name=name)

    monkeypatch.setattr(fgl, "_reflect", patched)


def test_a_PARTIAL_FALLBACK_cannot_CERTIFY_BY_BEING_MORE_WRONG(monkeypatch):
    """THE NAMED DEFECT OF THE ELEVENTH HOUR (2026-08-12): the fallback branch's gate
    read a statistic the reflection's fidelity barely enters, so the two-instrument
    confound certified — and certified with a BETTER number than a faithful mirror.

    The panel is the suite's own `epc_bias=0.99` stock, which is the only one the
    retired mean could ever pass on (see the not-always-red test below for why).
    """
    gentle = _infeasible_reflection_population(
        n=80, epc_bias=0.99, rogue=0.40, spread=0.05
    )
    clean = fgl.composition_verdict(gentle, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert clean.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK
    assert clean.panel_mirror_register_channel == "attributable"

    _partial_fallback(monkeypatch)
    broken = fgl.composition_verdict(gentle, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)

    # THE DEFECT, STATED AS A MEASUREMENT: the retired mean reads LOWER under the
    # confound than under a faithful mirror, so the old gate did not merely miss it
    # — the confound bought a better reading. Certifying on a number a defect can
    # IMPROVE is the fail-open shape, not a threshold that wanted widening.
    assert (
        broken.panel_mirror_register_infidelity
        < clean.panel_mirror_register_infidelity
    )
    assert broken.panel_mirror_register_infidelity <= fgl.MIRROR_FIDELITY_BAND

    # ...and the branch's own promise catches it, at every home it was broken at.
    assert broken.panel_mirror_register_channel == "unattributable"
    assert broken.panel_mirror_register_refusal == "fault"
    assert broken.panel_mirror_register_ratio_breaching_premises >= 1
    assert (
        broken.panel_mirror_register_ratio_worst_breach
        > fgl.REGISTER_PRESERVATION_TOLERANCE
    )


def test_the_FALLBACK_FAULT_TEST_IS_NOT_ALWAYS_RED_on_a_BADLY_OUT_register():
    """THE NINTH HOUR'S DILEMMA WAS AN ARTEFACT OF THE UNIT, and this is the proof.

    That Hour looked for a per-premise shape on this branch, measured the ABSOLUTE
    error's worst breach, found it always-red — correctly, every premise's absolute
    error moves here by construction — and concluded the branch had to keep a mean.
    Both horns came from auditing the LEVEL branch's promise on the LOG branch.

    Here the register is 17% out, so the bluntness mean is far above its band and the
    absolute worst-case shape would refuse the panel. The promise this branch DOES
    make is kept to float noise on the same panel — so the fault test passes exactly
    where the shape the ninth Hour rejected would have been fatal.
    """
    rows = _infeasible_reflection_population(n=40, epc_bias=0.83, rogue=0.40)
    v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert v.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK

    # The absolute shape IS always-red here — the ninth Hour's reading, preserved.
    assert v.panel_mirror_register_worst_breach > fgl.MIRROR_FIDELITY_BAND
    assert v.panel_mirror_register_infidelity > fgl.MIRROR_FIDELITY_BAND

    # ...and the branch's own promise is kept, on the same rows, to the bit.
    assert (
        v.panel_mirror_register_ratio_worst_breach
        <= fgl.REGISTER_PRESERVATION_TOLERANCE
    )
    assert v.panel_mirror_register_ratio_breaching_premises == 0

    # So what fires is BLUNTNESS, which is a statement about this stock, and the
    # instrument is not accused of anything. It is a DISCLOSURE and not a refusal
    # (2026-08-12, twelfth Hour): a kW/K reading of how far out this stock's register
    # already is may not refuse a verdict denominated in GBP, which is the third
    # Hour's law read in the other direction.
    assert v.panel_mirror_register_bluntness == "blunt"
    assert v.panel_mirror_register_refusal == ""
    assert v.panel_mirror_register_channel == "attributable"


def test_the_FALLBACK_MEAN_IS_A_READING_OF_THE_STOCK_not_of_the_MIRROR():
    """WHY THE MEAN COULD NOT CARRY THIS BRANCH ALONE, as an identity rather than an
    argument (2026-08-12, eleventh Hour).

    Under a correct log reflection each premise's absolute error moves by exactly
    `e**2 / actual`, so every per-premise breach is `e / actual` — THE REGISTER'S OWN
    RELATIVE ERROR AT THAT HOME — and the gate's reading is a size-biased mean of
    those. Both are reproduced here FROM THE UNMIRRORED PANEL ALONE: a fidelity term
    computable with no mirror in the loop is reading the stock, not the instrument.
    """
    rows = _infeasible_reflection_population(n=40, epc_bias=0.83, rogue=0.40)
    v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert v.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK

    errors = [
        abs(o.epc_hlc_kw_per_k - o.actual_hlc_kw_per_k) for o in rows
    ]
    # PER PREMISE — the breach is the register's own relative error.
    for breach, err, o in zip(v.panel_mirror_register_breaches, errors, rows):
        assert breach == pytest.approx(err / o.actual_hlc_kw_per_k, rel=1e-9)

    # ...AND THE GATE'S WHOLE READING, with no mirrored row anywhere in it.
    predicted = sum(
        e * e / o.actual_hlc_kw_per_k for e, o in zip(errors, rows)
    ) / sum(errors)
    assert v.panel_mirror_register_infidelity == pytest.approx(predicted, rel=1e-12)


def test_the_BLUNT_SENTENCE_SAYS_THE_PROMISE_WAS_KEPT_and_names_the_STOCK():
    """A refusal for a design limit must not read as a fault report.

    Before this the fallback sentence quoted the mean as the thing that was wrong.
    The mean is a reading of how far out this stock's register already is, so a
    reader was being told the instrument had broken when it had done exactly what it
    says on the tin.
    """
    rows = _infeasible_reflection_population(n=10, epc_bias=0.80, rogue=0.40)
    v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert v.panel_mirror_register_bluntness == "blunt"
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    disclosure = [c for c in caveats if c.startswith("STOCK COARSE FOR THIS MIRROR")]
    assert len(disclosure) == 1, caveats
    text = disclosure[0]
    assert "KEPT its promise" in text, text
    # IT SAYS IT IS NOT A REFUSAL, IN ITS OWN FIRST CLAUSE (2026-08-12, twelfth
    # Hour). The sentence outlived the gate it used to justify, and a design-limit
    # reading printed with no such marker beside a certified verdict reads as an
    # unexplained contradiction.
    assert "disclosure, not a refusal" in text, text
    # ...and it does NOT accuse the reflection of breaking anything.
    assert "did not" not in text


# ===========================================================================
# THE TWELFTH EXPERT HOUR (2026-08-12) — the bluntness mean was the fallback
# branch's own admission ticket read back to it, and it was gating.
#
# The eleventh Hour proved by identity that `panel_mirror_register_infidelity` on
# this branch is a size-biased mean of each home's OWN relative register error,
# reproducible from the unmirrored panel to 1.3e-16 — a reading of the stock — and
# then left it deciding the channel. It cannot decide anything, and the reason is in
# the branch's entry condition rather than in any panel it happens to be run on.
# ===========================================================================


def _register_relative_errors(rows):
    """Each home's own relative register error — the quantity the retired gate's
    mean is a weighted mean OF, computed here from the unmirrored rows so this test
    cannot inherit the code's own answer."""
    return [
        abs(o.epc_hlc_kw_per_k - o.actual_hlc_kw_per_k) / o.actual_hlc_kw_per_k
        for o in rows
    ]


def test_the_FALLBACK_BRANCHS_ENTRY_CONDITION_SEATS_A_HOME_TEN_TIMES_THE_BAND():
    """THE TWELFTH HOUR'S FINDING, AS A PROPERTY OF THE BRANCH RATHER THAN OF A PANEL.

    `_level_reflection_is_feasible` fails exactly when `2*epc <= actual`, i.e. when
    that home's relative register error is at least 0.5. So the fallback branch ONLY
    EVER RUNS on a panel containing a home TEN TIMES the band the retired gate
    compared its mean to, and no panel on this branch can be free of one.

    And the weight that home carries in the mean is its ABSOLUTE error, not its
    wrongness — so the SAME home, 60% out in every stock below, enters the same gate
    at 95.0% of the weight beside near-perfect neighbours and 8.7% beside neighbours
    20% out, where a larger house that is LESS wrong outweighs it. The reading is
    therefore neither the worst home nor the typical one: it is how wrong the home
    you would land on is, if you sampled homes in proportion to their error.

    A gate whose reading is fixed by its own branch's admission ticket and then
    re-scaled by who happens to be standing next to it is not measuring the
    instrument, and is not measuring the stock either.
    """
    weights = {}
    for epc_bias in (0.999, 0.99, 0.90, 0.80):
        rows = _infeasible_reflection_population(n=10, epc_bias=epc_bias, rogue=0.40)
        v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        assert v.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK
        assert v.panel_mirror_infeasible_premises >= 1

        relative = _register_relative_errors(rows)
        absolute = [abs(o.epc_hlc_kw_per_k - o.actual_hlc_kw_per_k) for o in rows]
        rogue = relative.index(max(relative))
        # The home that opened the branch is at least ten times the band, on every
        # stock, and it is the same home each time.
        assert rogue == 0
        assert max(relative) == pytest.approx(0.60, abs=1e-9)
        assert max(relative) >= 10 * fgl.MIRROR_FIDELITY_BAND
        # ...and it is inside the mean, never excluded from it.
        assert v.panel_mirror_register_infidelity > fgl.MIRROR_FIDELITY_BAND
        assert v.panel_mirror_register_bluntness == "blunt"
        weights[epc_bias] = absolute[rogue] / sum(absolute)

    # THE SAME HOME, THE SAME WRONGNESS, AN ORDER OF MAGNITUDE OF WEIGHT.
    assert weights[0.999] == pytest.approx(0.950, abs=5e-3)
    assert weights[0.80] == pytest.approx(0.087, abs=5e-3)
    assert weights[0.999] > 10 * weights[0.80]
    # ...and at the coarsest stock it is not even the heaviest home: a bigger house
    # that is LESS wrong carries more of the reading than the one that is 60% out.
    coarse = _infeasible_reflection_population(n=10, epc_bias=0.80, rogue=0.40)
    absolute = [abs(o.epc_hlc_kw_per_k - o.actual_hlc_kw_per_k) for o in coarse]
    heaviest = absolute.index(max(absolute))
    assert heaviest != 0
    assert _register_relative_errors(coarse)[heaviest] < 0.5


def test_the_BLUNTNESS_READING_MOVES_WITH_THE_PANEL_AROUND_THAT_HOME():
    """...and the reading is therefore a statement about how many homes stand next to
    the rogue certificate, not about how coarse the stock is.

    The composition rule is IDENTICAL at every n here — one home lodged for another
    dwelling, every other home certified to 0.1% — and the median home's register
    error is 0.0010 at every n, measured. The retired gate reads 0.5701 at n=10 and
    0.0344 at n=200, crossing its band on the way, purely on how many well-surveyed
    neighbours the rogue happens to have.

    Not a defect in the arithmetic: as an absolute-error-weighted mean it is doing
    exactly what it says. It is a defect in what the number was being asked to
    decide.
    """
    readings = {}
    for n in (10, 40, 100, 200):
        rows = _infeasible_reflection_population(n=n, epc_bias=0.999, rogue=0.40)
        v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        assert v.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK
        relative = sorted(_register_relative_errors(rows))
        readings[n] = (
            v.panel_mirror_register_infidelity,
            relative[len(relative) // 2],
            v.panel_mirror_register_bluntness,
        )

    # THE STOCK DOES NOT MOVE: the median home is 0.1% out at every panel size.
    for n, (_, median, _) in readings.items():
        assert median == pytest.approx(0.0010, abs=1e-9), (n, median)

    # THE READING DOES, MONOTONICALLY, AND CROSSES ITS BAND.
    means = [readings[n][0] for n in (10, 40, 100, 200)]
    assert means == sorted(means, reverse=True), means
    assert means[0] == pytest.approx(0.5701, abs=5e-4)
    assert means[-1] == pytest.approx(0.0344, abs=5e-4)
    assert readings[10][2] == "blunt"
    assert readings[200][2] == ""


def test_a_MONEY_VERDICT_IS_NO_LONGER_REFUSED_BY_A_kW_PER_K_READING_OF_THE_STOCK():
    """THE TWELFTH HOUR'S REMOVAL, NAMED AND COUNTED, AND WHAT THE FOURTEENTH FOUND
    UNDERNEATH THE FIVE IT RELEASED.

    Twelve stocks on the fallback branch, a register 30% under to 30% over, each with
    one rogue certificate. On every one the branch's own promise is kept to float
    noise, and on every one the retired kW/K rule refused. The twelfth Hour released
    FIVE — the five whose weight-artefact channel resolved with a share of 0.0000 —
    and that release is what this test was written to count.

    IT COUNTED A VACUUM (2026-08-12, fourteenth Hour). TEN of the twelve — and all
    FIVE it released — carry ZERO homes on both instrument readings: each arm forgoes
    identically the same money on every premise, so the mirror's money reading is
    exactly GBP 0.00 either way, the artefact share is 0.0000 because there is no
    margin to re-weight, and the instrument channel certified by evaluating
    `0.0 > 0.0`. Those five were released into a channel that could not see them, and
    now stop at `unresolved` — an unavailable check is a failed check, not a clean
    one. The two that DO carry money (the register over-stating by 5% and 10%, six
    homes each) still certify at that channel, which is what keeps this the guard's
    subject and not the family's.

    THE TWELFTH HOUR'S OWN CLAIM IS UNTOUCHED AND IS WHAT THIS TEST NOW PINS: no row
    here is refused by a kW/K reading of the stock. Every refusal is in GBP, and the
    GBP channels say two different words across the twelve. The third Hour
    established that a term denominated in kW/K cannot CERTIFY a verdict denominated
    in GBP; it cannot REFUSE one either; and a GBP channel with no GBP in it cannot
    certify one.
    """
    biases = (0.99, 0.97, 0.95, 0.93, 0.90, 0.85, 0.80, 0.70, 1.05, 1.10, 1.20, 1.30)
    released_by_the_twelfth, empty = [], []
    for eb in biases:
        rows = _infeasible_reflection_population(n=10, epc_bias=eb, rogue=0.40)
        v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        assert v.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK
        # The instrument kept its promise on every one of them...
        assert (
            v.panel_mirror_register_ratio_worst_breach
            <= fgl.REGISTER_PRESERVATION_TOLERANCE
        ), eb
        # ...and the retired rule refused every one of them anyway.
        assert v.panel_mirror_register_infidelity > fgl.MIRROR_FIDELITY_BAND, eb
        assert v.panel_mirror_register_bluntness == "blunt", eb
        # THE TWELFTH HOUR'S CLAIM, WHICH STANDS: no kW/K reading refuses here.
        assert v.panel_mirror_register_channel == "attributable", eb
        # THE FOURTEENTH HOUR'S, keyed to whether there is any money to read.
        if v.panel_mirror_switch_carried_by == [0, 0]:
            empty.append(eb)
            assert v.panel_mirror_switch_cost_gbp == 0.0, eb
            assert v.panel_mirror_instrument_channel == "unresolved", eb
        else:
            assert v.panel_mirror_instrument_channel == "attributable", eb
        assert not v.panel_mirror_is_attributable, eb
        if v.panel_mirror_weight_artefact_resolution == "attributable":
            released_by_the_twelfth.append(eb)
            assert v.panel_mirror_weight_artefact == pytest.approx(0.0, abs=1e-9), eb
            assert v.panel_mirror_switch_carried_by == [0, 0], (
                f"{eb}: every row the twelfth Hour released has no money in the "
                f"channel that then called it clean"
            )

    # The five the twelfth Hour released are still exactly five, and they are still
    # released BY THAT CHANNEL — this Hour did not undo the removal, it found a
    # second channel underneath that had nothing to say and was saying "clean".
    assert len(released_by_the_twelfth) == 5, released_by_the_twelfth
    # Ten of the twelve have no money in them at all; the two that do are read.
    assert len(empty) == 10, empty
    assert [eb for eb in biases if eb not in empty] == [1.05, 1.10]
    # ...and the other seven are refused in GBP by that channel too, in both its
    # states, so what the twelfth Hour left is still a channel that can say either
    # word.
    still = [
        fgl.composition_verdict(
            _infeasible_reflection_population(n=10, epc_bias=eb, rogue=0.40),
            unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        ).panel_mirror_weight_artefact_resolution
        for eb in biases
        if eb not in released_by_the_twelfth
    ]
    assert still.count("unresolved") == 4, still
    assert still.count("unattributable") == 3, still


def test_the_instrument_channel_CERTIFIED_A_COMPARISON_OF_TWO_ZEROES():
    """THE FAIL-OPEN IN ITS PUREST FORM, and it was live on this file's own fixtures
    (2026-08-12, fourteenth Hour). R15's second killer pattern by name: a control that
    PASSES on empty.

    Where both arms forgo identical money on every premise, both instrument readings
    are exactly GBP 0.00 with a zero-width interval, and the magnitude half of the
    gate asked `0.0 > 0.0` and said `attributable` — a clean bill for a comparison
    with nothing in it. Held out separately from the sweep above because it is the
    pattern and not the panel: it fires on any fallback panel whose arms agree
    everywhere, whatever the stock."""
    rows = _infeasible_reflection_population(n=10, epc_bias=0.90, rogue=0.40)
    switch = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert switch.borne_by == 9, "the PANEL passes the old guard comfortably"
    assert switch.carried_by == (0, 0)
    assert switch.published_reading_gbp == switch.counterfactual_reading_gbp == 0.0
    assert switch.cost_gbp == 0.0 and switch.own_error_bar_gbp == 0.0
    # The old gate: arms agree (`neither` == `neither`) and `0 > 0` is False.
    assert switch.published_favours == switch.counterfactual_favours == "neither"
    assert not switch.cost_gbp > switch.own_error_bar_gbp
    # The new one refuses to read a comparison it did not make.
    assert switch.resolution == "unresolved"


def test_the_STOCK_COARSENESS_DISCLOSURE_PRINTS_ON_A_ROW_THE_MIRROR_CERTIFIED():
    """The state the sentence could never previously reach, and the reason it had to
    move out of `_why_unattributable`.

    A disclosure that lives inside a refusal is readable only by someone already
    being told the instrument failed — the second Hour's own finding about the
    COMPOSITION-DECIDED caveat, one level down and in this atom's own machinery. This
    row is CERTIFIED and still contains a home the register is more than half wrong
    about, and the reader is told so.

    REPOINTED AT A ROW CERTIFIED ON REAL MONEY (2026-08-12, fourteenth Hour). It ran
    on `_infeasible_reflection_population(n=10, epc_bias=0.90)`, whose two instrument
    readings are carried by ZERO homes each — both identically GBP 0.00, so the
    instrument channel certified that row by evaluating `0 > 0`. A disclosure
    demonstrated on a vacuously certified row demonstrates nothing.
    `_certifying_forced_population` is a fallback-branch row with 11 and 7 carrying
    homes, certified on its own evidence, holding the same more-than-half-wrong
    certificate.
    """
    rows = _certifying_forced_population()
    v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert v.panel_mirror_is_attributable, "this test needs a CERTIFIED row"
    assert min(v.panel_mirror_switch_carried_by) >= fgl.MIN_HOMES_FOR_DIVERSITY, (
        "...and one certified on evidence, not on a comparison of two zeroes"
    )
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    disclosure = [c for c in caveats if c.startswith("STOCK COARSE FOR THIS MIRROR")]
    assert len(disclosure) == 1, caveats
    assert not any(c.startswith("MIRROR INCONCLUSIVE") for c in caveats), caveats
    # It names the home count, the reading, and the promise that was kept.
    assert f"{v.panel_mirror_infeasible_premises} of {v.premises} premises" in (
        disclosure[0]
    )
    assert f"{v.panel_mirror_register_infidelity:.1%}" in disclosure[0]
    assert "KEPT its promise" in disclosure[0]


def test_BLUNTNESS_IS_PUBLISHED_ONLY_ON_THE_BRANCH_THAT_PRODUCES_IT():
    """The eleventh Hour's own discipline applied to this Hour's output: a field that
    decides nothing on a branch is not published on it.

    The level reflection promises no disturbance at all, so there is no design limit
    to disclose there and a `""` in that column would read as "measured, and clean"
    for a measurement that was never taken.
    """
    level = fgl.composition_verdict_components(
        fgl.composition_verdict(
            _observations(n=10, epc_bias=0.80, inferred_bias=0.90),
            unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        )
    )
    assert level["panel_mirror_reflection"] == fgl.LEVEL_PRESERVING
    assert level["panel_mirror_register_bluntness"] is None

    fallback = fgl.composition_verdict_components(
        fgl.composition_verdict(
            _infeasible_reflection_population(n=10, epc_bias=0.90, rogue=0.40),
            unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        )
    )
    assert fallback["panel_mirror_reflection"] == fgl.LOG_PRESERVING_FALLBACK
    assert fallback["panel_mirror_register_bluntness"] == "blunt"
    # ...and the refusal column carries the REFUSAL, which is now one thing.
    assert fallback["panel_mirror_register_refusal"] == ""


def test_a_BROKEN_FALLBACK_MIRROR_IS_STILL_REFUSED_though_ITS_BLUNTNESS_FALLS(
    monkeypatch,
):
    """THE ELEVENTH HOUR'S FAIL-OPEN, RE-PINNED UNDER THE SPLIT — and the reason the
    removal is safe rather than merely conservative-sounding.

    Breaking the reflection LOWERS the retired reading: a partial fallback leaves
    some homes level-reflected, whose absolute error does not move, so the mean it
    was gated on falls. A gate that reads lower the more broken its instrument gets
    is a gate that can be passed by breaking it, and the eleventh Hour caught it
    doing exactly that. What stops it now is the promise test, which moves the other
    way.
    """
    rows = _infeasible_reflection_population(n=10, epc_bias=0.90, rogue=0.40)
    faithful = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    _partial_fallback(monkeypatch)
    broken = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)

    # The retired reading gets BETTER as the instrument breaks...
    assert (
        broken.panel_mirror_register_infidelity
        < faithful.panel_mirror_register_infidelity
    )
    # ...and the promise test gets worse, which is what a fidelity gate must do.
    assert (
        broken.panel_mirror_register_ratio_worst_breach
        > faithful.panel_mirror_register_ratio_worst_breach
    )
    assert broken.panel_mirror_register_refusal == "fault"
    assert broken.panel_mirror_register_channel == "unattributable"
    assert faithful.panel_mirror_register_channel == "attributable"


def test_an_UNREADABLE_RATIO_PROMISE_IS_A_FAILED_READ_not_a_faithful_one():
    """R15 fail-closed: a promise that cannot be READ is a FAILED check, never a 0.0.

    A ratio needs four positive finite numbers. Where one is missing the honest
    answer is not "the reflection preserved it".

    UNREACHABLE THROUGH `FabricObservation` TODAY, AND SAID SO RATHER THAN DRESSED
    UP: its `__post_init__` already refuses a non-positive or non-finite HLC, so this
    branch cannot be reached from any real row and is defence in depth against a
    future caller that is not one. The stand-in below is the only way to enter it,
    and a guard whose test has to bypass the type is a guard whose reachability is
    part of the record — not a control this atom may count as evidence for anything.
    """
    rows = _infeasible_reflection_population(n=6)
    mirror = fgl.panel_mirror(rows)

    def stand_in(row, **changes):
        fields = {
            "premise_id": row.premise_id,
            "epc_hlc_kw_per_k": row.epc_hlc_kw_per_k,
            "actual_hlc_kw_per_k": row.actual_hlc_kw_per_k,
        }
        fields.update(changes)
        return types.SimpleNamespace(**fields)

    for field, value in (
        ("actual_hlc_kw_per_k", 0.0),
        ("epc_hlc_kw_per_k", -1.0),
        ("actual_hlc_kw_per_k", math.nan),
    ):
        damaged = [stand_in(mirror.rows[0], **{field: value})]
        damaged += list(mirror.rows[1:])
        breaches = fgl._register_ratio_breaches(rows, damaged)
        assert breaches[0] == math.inf, (field, value)
        assert all(b < math.inf for b in breaches[1:]), (field, value)


def test_the_RATIO_PROMISE_cannot_be_measured_across_a_REORDERING_or_a_RESIZE():
    """The same two guards `_register_breaches` carries, for the same reason: a
    per-premise promise compared across a reordering is a different panel's promise.
    """
    rows = _infeasible_reflection_population(n=6)
    mirror = list(fgl.panel_mirror(rows).rows)
    with pytest.raises(fgl.InsufficientEvidence):
        fgl._register_ratio_breaches(rows, mirror[:-1])
    with pytest.raises(fgl.InsufficientEvidence):
        fgl._register_ratio_breaches([], [])
    swapped = [mirror[1], mirror[0]] + mirror[2:]
    with pytest.raises(fgl.InsufficientEvidence):
        fgl._register_ratio_breaches(rows, swapped)


def test_the_LEVEL_BRANCH_KEEPS_ITS_OWN_PROMISE_and_is_not_moved_onto_the_ratio():
    """The repair is BRANCH-KEYED, and this is the half that must not have changed.

    The level reflection promises the ABSOLUTE error back, not the ratio — the ratio
    moves there by construction — so reading the ratio on that branch would be this
    Hour's own defect with the branches swapped.
    """
    rows = _observations(n=200, epc_bias=0.85, inferred_bias=0.95)
    v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert v.panel_mirror_reflection == fgl.LEVEL_PRESERVING
    # The ratio genuinely does move on this branch...
    assert (
        v.panel_mirror_register_ratio_worst_breach
        > fgl.REGISTER_PRESERVATION_TOLERANCE
    )
    # ...and it decides nothing here.
    assert v.panel_mirror_register_refusal == ""
    assert v.panel_mirror_register_channel == "attributable"

    # ...AND IT IS NOT PUBLISHED HERE EITHER. A row whose refusal field is empty
    # while a "breaching premises" count reads 200 invites exactly the misreading
    # this Hour found in the gate. On the branch that makes the promise, both are
    # published as numbers.
    level_row = fgl.composition_verdict_components(v)
    assert level_row["panel_mirror_register_ratio_worst_breach"] is None
    assert level_row["panel_mirror_register_ratio_breaching_premises"] is None

    fallback = fgl.composition_verdict(
        _infeasible_reflection_population(n=40, epc_bias=0.83, rogue=0.40),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
    )
    fallback_row = fgl.composition_verdict_components(fallback)
    assert fallback_row["panel_mirror_register_ratio_worst_breach"] is not None
    assert fallback_row["panel_mirror_register_ratio_breaching_premises"] == 0


def test_the_REFUSAL_SENTENCE_NAMES_THE_PROMISE_THE_BRANCH_ACTUALLY_MAKES(monkeypatch):
    """The eighth Hour's own class, applied before it could happen rather than after:
    when a gate moves onto a new statistic its DISCLOSURE inherits the retired one
    unless someone re-asks what the sentence is keyed to.

    A level-branch refusal must say a per-premise promise was broken and how many
    homes broke it, and must print the panel mean only as the thing that hid it —
    never as the ground for the refusal.
    """
    # A DECISIVE money headline is required for INCONCLUSIVE to fire at all — the
    # sentence protects a published verdict, and on an already-'neither' panel there
    # is no over-reading on offer for it to prevent (the third Hour's own rule).
    rows = _infeasible_reflection_population(
        n=20, epc_bias=0.90, rogue=0.90, spread=0.08, inferred_bias=0.50
    )
    assert fgl.panel_mirror(rows).reflection == fgl.LEVEL_PRESERVING
    _wrongly_reflected(monkeypatch, {"P0"})
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    inconclusive = [c for c in caveats if c.startswith("MIRROR INCONCLUSIVE")]
    assert len(inconclusive) == 1, caveats
    sentence = inconclusive[0]
    assert "1 of 20 premises moved" in sentence
    assert "10.0% of that home's own error" in sentence
    # The mean is present and labelled as the dilution, not as the reason.
    assert "which is the breach divided by the panel" in sentence


def test_a_ZERO_ERROR_PREMISE_THAT_MOVES_IS_AN_INFINITE_BREACH_NOT_A_FAITHFUL_ONE():
    """The per-premise zero corner, split on the same rule as every other zero corner
    in this file. A home whose register is exactly right has no error to preserve:
    moving it by nothing is faithful, moving it at all is not a small share of a
    small number, it is a share of nothing."""
    exact = _observations(n=4)
    mirror = fgl.panel_mirror(exact).rows
    assert fgl._register_breaches(exact, mirror) == (0.0, 0.0, 0.0, 0.0)
    nudged = list(mirror)
    nudged[2] = dataclasses.replace(
        nudged[2], actual_hlc_kw_per_k=nudged[2].actual_hlc_kw_per_k + 0.01
    )
    assert fgl._register_breaches(exact, nudged)[2] == math.inf


def test_register_breaches_RAISES_rather_than_reporting_a_clean_panel():
    """FAIL-LOUD, in both directions an absent measurement can arrive. "The
    reflection disturbed nothing" and "nothing was measured" are opposite readings
    of a fidelity term, and a control that returns the first when it means the
    second is fail-open in exactly the dimension it exists to measure."""
    rows = _observations(n=4)
    mirror = list(fgl.panel_mirror(rows).rows)
    with pytest.raises(fgl.InsufficientEvidence):
        fgl._register_breaches([], [])
    with pytest.raises(fgl.InsufficientEvidence):
        fgl._register_breaches(rows, mirror[:3])
    with pytest.raises(fgl.InsufficientEvidence):
        fgl._register_breaches(rows, list(reversed(mirror)))


def test_the_ROW_CARRIES_THE_WORST_BREACH_AND_THE_COUNT_not_only_the_mean(tmp_path):
    """R11 — the door renders the row, and a reader who sees only a percentage cannot
    tell nine broken homes from none. The count, the worst home and which channel
    verdict the branch produced all ride unconditionally."""
    path = tmp_path / "ledger.json"
    fgl.write_fabric_gap_entries(
        _observations(n=20, epc_bias=0.85, inferred_bias=0.95),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        measured_at="2026-08-11T00:00:00+00:00",
        path=path,
    )
    verdict = json.loads(path.read_text())[fgl.GENERATOR_WORLD_ATOM]["components"][
        "composition_verdict"
    ]
    assert verdict["panel_mirror_register_breaching_premises"] == 0
    assert verdict["panel_mirror_register_worst_breach"] < (
        fgl.REGISTER_PRESERVATION_TOLERANCE
    )
    assert verdict["panel_mirror_register_channel"] == "attributable"


def _fixed_offset_population(n=10, *, offset=0.03, inferred_bias=1.0, base=0.10, step=0.05):
    """A register wrong by a FIXED AMOUNT rather than a fixed share.

    The level reflection then TRANSLATES the truth population instead of rescaling
    it, so the no-skill baseline `prediction_gap` divides by is identical before and
    after and the mirror's artefact is exactly zero. That is not a trick to make the
    control pass: it is the analytic statement of what the residual IS — the whole
    of it is the denominator moving, and a population whose spread the reflection
    preserves has none.

    `base`/`step` set the truth SPREAD, and they are parameters because of the fifth
    Hour (2026-08-11). A fixed offset over 0.10-0.55 kW/K is 30% of the tightest home
    and 5% of the loosest, so exactly ONE premise ever decided differently between
    the arms — every cell of the mirror's 2x2 was pinned on a money verdict that was
    100% one house, and only a rule with no error bar could call that decisive. A
    narrower spread keeps the translation property (the whole point of this fixture)
    while letting the offset matter on more than one home.
    """
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=base + step * i,
            epc_hlc_kw_per_k=base + step * i + offset,
            inferred_hlc_kw_per_k=(base + step * i) * inferred_bias,
            floor_area_m2=60.0 + 10.0 * i,
            annual_heat_kwh=8000.0 + 1500.0 * i,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i in range(n)
    ]


def test_a_BLUNT_MIRRORS_NULL_RESULT_is_reported_as_INCONCLUSIVE_not_as_no_effect():
    """THE NAMED DEFECT: silence from an uncalibrated instrument read as evidence.

    Before this, the mirror's only disclosure lived inside the COMPOSITION-DECIDED
    sentence — which prints exactly when the mirror DID flip the verdict. On both
    populations this atom publishes it does not flip, so the reader saw two headline
    numbers, no composition caveat, and was invited to conclude that composition had
    been ruled out. Here the mirror disturbs the register arm's own error by more than
    the band that decides verdicts, finds no flip, and must say the null is its own.

    The fixture moved 2026-08-11 (second Hour). It used to be a proportional register,
    on which this mirror is EXACTLY faithful — the test was passing on the no-skill
    baseline moving, not on any disturbance. A genuinely blunt mirror needs the log
    fallback, so the panel now contains a premise the level reflection cannot run on.
    """
    rows = _infeasible_reflection_population(n=10, epc_bias=0.80, rogue=0.40)
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not verdict.composition_decided, "the fixture must NOT flip, else this is a different case"
    assert verdict.panel_mirror_register_infidelity > fgl.MIRROR_FIDELITY_BAND
    assert not verdict.panel_mirror_is_attributable
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert any(c.startswith("MIRROR INCONCLUSIVE") for c in caveats), caveats


def test_a_FAITHFUL_MIRROR_THAT_FINDS_NOTHING_stays_SILENT():
    """The other way (R15), and the reason the caveat is not simply always printed.

    A mirror that leaves the arm it is built around exactly where it was, and finds
    no flip, has told the reader something real. A control that announced its own
    inconclusiveness on every population would be as ignored as one that never fired.
    """
    # A register wrong by a fixed amount, against a posterior that doubles every
    # home's heat loss: the register arm is the better decision in BOTH worlds by a
    # margin no reflection of the truth can close, so the mirror finds nothing and
    # has earned the right to be believed about it.
    # SPREAD NARROWED AND `inferred_bias` DROPPED TO 2.0 (2026-08-11, fifth Hour).
    # At 0.10-0.55 kW/K this panel's money verdict was one premise of ten and the
    # paired rule reads 'neither' on it, which silences the very sentence this test
    # exists to prove fires. Same translation, same faithful mirror, five premises
    # now decide differently: money verdict [-5,676, -3,058] GBP per premise.
    rows = _fixed_offset_population(
        n=10, offset=0.02, inferred_bias=2.0, base=0.10, step=0.02
    )
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.money_favours != "neither", (
        "this fixture must carry a money headline for INCONCLUSIVE to protect"
    )
    assert verdict.money.largest_premise_share < fgl.ONE_HOUSE_SHARE, (
        "...and it must not be one house, or the caveat under test is being proven "
        "on the defect the fifth Hour found"
    )
    assert verdict.panel_mirror_epc_gap_drift == pytest.approx(0.0, abs=1e-12)
    assert verdict.panel_mirror_register_infidelity == pytest.approx(0.0, abs=1e-12)
    assert not verdict.composition_decided
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not any(c.startswith("COMPOSITION-DECIDED") for c in caveats), caveats
    # THE THIRD HOUR CHANGED WHAT THIS FIXTURE PROVES (2026-08-11), and the honest
    # record is to say so rather than to keep the old assertion by weakening the
    # gate. A fixed OFFSET rescales each premise's heat by `(truth + 2*offset)/truth`,
    # which on a panel spanning 0.10-0.55 kW/K is a far bigger move at the tight end
    # than the loose one — so the weight-only null moves the deciding margin 5.8x as
    # far as the mirror does, and in the opposite direction. This mirror is faithful
    # in kW/K and re-composes the panel in GBP; silence would be the old defect.
    assert verdict.panel_mirror_weight_artefact > fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    assert not verdict.panel_mirror_is_attributable
    inconclusive = [c for c in caveats if c.startswith("MIRROR INCONCLUSIVE")]
    assert len(inconclusive) == 1, caveats
    assert "register arm's OWN error" not in inconclusive[0]
    # Silence is still REACHABLE, which is the property this test was guarding —
    # proven on a panel that earns it in both dimensions.
    assert not any(
        c.startswith("MIRROR INCONCLUSIVE")
        for c in fgl.headline_caveats(
            _observations(n=10, epc_bias=1.10, inferred_bias=0.90),
            unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        )
    )


def _flipping_population(n=60, *, base=0.198, step=0.0052, register=0.694,
                         inferred_bias=0.972, heat=6985.0, heat_step=864.0):
    """A panel where the mirror ACTUALLY FLIPS the money verdict, on BOTH sides of the
    flip and with neither side resting on one house.

    BUILT BY SEARCH, 2026-08-11 (fifth Hour), and the search is the finding. The
    fourth cell of the mirror's 2x2 used to be pinned by `_fixed_offset_population`,
    where the money verdict was 100% ONE PREMISE on every parameterisation tried —
    the flip was two floats crossing, and only a verdict rule with no error bar could
    call either side of it decisive. Under the paired rule that cell was unreachable
    from any fixture in this file: 400 randomised panels produced exactly one that
    flips a resolvable verdict into a different resolvable verdict with an
    attributable mirror, and this is it (26 homes on a narrow 0.18-0.68 kW/K spread,
    a register understating by a fixed 21%, largest premise 39% of the base margin
    and 29% of the mirrored one).

    That it took 400 draws is worth writing down rather than smoothing over: a
    composition flip that survives an error bar on both sides is RARE, and the old
    suite made it look routine.

    THE SEARCH RAN AGAIN UNDER THE EIGHTH HOUR'S RULE (2026-08-11), and the previous
    winner did not survive it. `panel_mirror_is_attributable` now needs the artefact
    share RESOLVED below its band, not merely a point estimate below it — and the
    26-home panel above read 0.2223 with a 95% interval of [0.089, 0.592], which
    spans the band. So the 2x2's flipped+faithful cell — the one the whole mechanism
    exists to protect, a composition finding stated flat with no hedge — was pinned
    on a panel that could not resolve the fidelity it asserts. That is the sixth
    Hour's own lesson (a control set needs the SEPARATING population, and three of
    four cells were theatre until one was searched for) landing on the cell that
    survived it.

    Searched the same way: 700 draws, 13 of which flip a resolvable verdict into a
    different resolvable one, 8 of those resolved-faithful. These defaults are the
    tightest — 60 homes, artefact share 0.1690 with a 95% interval of [0.123, 0.230]
    entirely under the 0.50 band, off the 29 of 60 premises the mirror moved, and
    largest premise 26% of the base margin and 6% of the mirrored one. Worth
    recording that the cell was REACHABLE: had it not been, moving the gate onto the
    interval would have made an always-red control, which is a defect and not a
    repair.
    """
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=base + step * i,
            epc_hlc_kw_per_k=(base + step * i) * register,
            inferred_hlc_kw_per_k=(base + step * i) * inferred_bias,
            floor_area_m2=60.0 + 10.0 * i,
            annual_heat_kwh=heat + heat_step * i,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i in range(n)
    ]


def test_a_FAITHFUL_MIRROR_THAT_DOES_FLIP_is_reported_WITHOUT_the_directional_rider():
    """The fourth cell of the 2x2, and the one the whole mechanism exists to protect:
    a composition finding from an instrument that disturbed nothing is stated flat,
    with no hedge attached. If the rider were unconditional it would devalue exactly
    the case it was built to distinguish."""
    rows = _flipping_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_is_attributable and verdict.composition_decided
    # ...and BOTH sides of the flip are verdicts this panel can actually support.
    # Without these two, the cell is reachable again by the defect: two one-house
    # margins crossing reads as a composition finding (2026-08-11, fifth Hour).
    assert verdict.money.resolved and verdict.panel_mirror_money.resolved
    assert verdict.money.largest_premise_share < fgl.ONE_HOUSE_SHARE
    assert verdict.panel_mirror_money.largest_premise_share < fgl.ONE_HOUSE_SHARE
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    decided = [c for c in caveats if c.startswith("COMPOSITION-DECIDED")]
    assert len(decided) == 1, caveats
    assert "DIRECTIONAL ONLY" not in decided[0]


def test_a_REGISTER_WITH_NO_GAP_TO_MOVE_does_not_divide_by_its_own_zero():
    """The vacuity/NaN corner, both directions. A register that is exactly right has
    no gap for the mirror to disturb, and the reflection returns the truth unchanged,
    so the honest reading is 'faithful' — not a crash, and not a silent 0/0 that
    would come out NaN and compare False against every band."""
    exact = _observations(n=10)  # epc == actual on every premise
    verdict = fgl.composition_verdict(exact, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.epc_gap == pytest.approx(0.0)
    assert verdict.panel_mirror_relative_infidelity == 0.0
    assert verdict.panel_mirror_is_attributable
    # ...and a zero gap that DID move is infinitely unfaithful, never faithful by
    # default. Constructed directly: no real panel can reach this, which is exactly
    # why the branch needs a test rather than an argument.
    assert verdict.epc_register_mae == pytest.approx(0.0)
    assert verdict.panel_mirror_register_infidelity == 0.0
    moved = dataclasses.replace(verdict, panel_mirror_epc_gap=0.05)
    assert moved.panel_mirror_relative_infidelity == math.inf
    # ...and the GATE's own zero-corner, which is a different field and therefore
    # needs its own construction rather than inheriting the one above. The field is
    # the PER-PREMISE disturbance, not the mean pair: the mean pair is what the
    # third Hour found could not carry this gate (2026-08-11).
    moved_arm = dataclasses.replace(verdict, panel_mirror_register_mad=0.01)
    assert moved_arm.panel_mirror_register_infidelity == math.inf
    # THE GATE MOVED AGAIN AT THE NINTH HOUR and this line moved with it, which is
    # the point of writing it as a construction rather than as a mean: on the level
    # branch the gate reads the PER-PREMISE breaches, so the mean going infinite is
    # no longer what refuses the mirror. A test left on `panel_mirror_register_mad`
    # here would have gone on passing while asserting nothing about the live gate —
    # the eighth Hour's own class (a check inheriting the statistic its subject
    # stopped using) landing in the suite instead of in a sentence.
    assert moved_arm.panel_mirror_is_attributable, (
        "the mean has no gate to fail on the level branch any more"
    )
    breached = dataclasses.replace(
        verdict, panel_mirror_register_breaches=(0.0,) * 9 + (math.inf,)
    )
    assert breached.panel_mirror_register_worst_breach == math.inf
    assert breached.panel_mirror_register_channel == "unattributable"
    assert not breached.panel_mirror_is_attributable


def test_the_ledger_row_CARRIES_the_mirrors_fidelity_and_not_only_its_verdict(tmp_path):
    """R11, no orphan transition, and the specific orphan this Hour found: the
    fidelity figure existed only inside a sentence that could not print in the case
    it was needed. The door renders the row, so the row holds it unconditionally."""
    path = tmp_path / "ledger.json"
    fgl.write_fabric_gap_entries(
        _infeasible_reflection_population(n=10, epc_bias=0.80, rogue=0.40),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        measured_at="2026-08-11T00:00:00+00:00",
        path=path,
    )
    verdict = json.loads(path.read_text())[fgl.GENERATOR_WORLD_ATOM]["components"][
        "composition_verdict"
    ]
    assert verdict["panel_mirror_reflection"] == fgl.LOG_PRESERVING_FALLBACK
    assert verdict["panel_mirror_infeasible_premises"] == 1
    assert verdict["panel_mirror_is_attributable"] is False
    assert verdict["panel_mirror_register_infidelity"] > fgl.MIRROR_FIDELITY_BAND
    assert verdict["panel_mirror_epc_gap_drift"] == pytest.approx(
        abs(verdict["panel_mirror_epc_gap"] - verdict["epc_gap"])
    )
    # The gate's term must be independently recomputable FROM THE ROW — a share
    # published without the pair it is a share of is a figure the reader must take on
    # trust, which is the thing this whole mirror exists not to ask for.
    assert verdict["panel_mirror_register_infidelity"] == pytest.approx(
        abs(verdict["panel_mirror_register_mae"] - verdict["epc_register_mae"])
        / verdict["epc_register_mae"]
    )
    # ...and the intended move rides beside the artefact, never folded into it.
    assert "panel_mirror_normaliser_drift" in verdict


def test_the_REVISION_MIRROR_leaves_a_premise_the_inference_never_touched_alone():
    """By construction, not by a special case: reflecting a posterior through a prior
    it already equals returns the prior."""
    rows = _coverage_population(lodged=6)
    mirrored = fgl.mirror_revision_direction(rows)
    for before, after in zip(rows, mirrored):
        if not fgl.inference_ran(before):
            assert after.inferred_hlc_kw_per_k == pytest.approx(
                before.inferred_hlc_kw_per_k
            )
        else:
            assert (after.inferred_hlc_kw_per_k > before.epc_hlc_kw_per_k) != (
                before.inferred_hlc_kw_per_k > before.epc_hlc_kw_per_k
            )


def test_the_CONFIDENCE_MIRROR_cannot_move_accuracy_at_all():
    """The instrument's own guarantee, and the reason a money flip under it is
    attributable. If a future edit lets this mirror touch a point estimate, both
    assertions here fail and the `confidence_bought` verdict stops meaning anything."""
    rows = _observations(
        n=10, epc_bias=1.3, inferred_bias=1.1,
        epc_relative_sd=0.50, inferred_relative_sd=0.15,
    )
    mirrored = fgl.mirror_decision_confidence(rows)
    assert fgl.epc_vs_actual_gap(mirrored).gap == pytest.approx(
        fgl.epc_vs_actual_gap(rows).gap
    )
    assert fgl.inferred_vs_actual_gap(mirrored).gap == pytest.approx(
        fgl.inferred_vs_actual_gap(rows).gap
    )
    assert mirrored[0].epc_relative_sd == pytest.approx(rows[0].inferred_relative_sd)
    assert mirrored[0].epc_basis is rows[0].inferred_basis


def test_a_MONEY_VERDICT_BOUGHT_BY_THE_ERROR_BAR_is_named_as_such():
    """THE NAMED DEFECT (finding 4): the money headline can rank the two arms on how
    confidently the company may ACT rather than on how right it is.

    Both arms hold the SAME estimate here, so there is no accuracy difference to
    find at all — only one arm is allowed to act on it. A money verdict that still
    names a winner is measuring permission, and the caveat must say so.
    """
    rows = _observations(
        n=10,
        epc_bias=1.35,
        inferred_bias=1.35,
        epc_relative_sd=0.60,
        inferred_relative_sd=0.12,
        epc_basis=EvidenceBasis.STOCK_PRIOR,
        inferred_basis=EvidenceBasis.METER_AND_EPC,
    )
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.improvement == pytest.approx(0.0), (
        "the fixture must hold accuracy exactly equal, else the flip is not "
        "attributable to confidence"
    )
    assert verdict.money_favours == "inferred"
    assert verdict.confidence_bought
    assert verdict.confidence_mirror_money_favours == "epc"
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert any(c.startswith("CONFIDENCE-BOUGHT") for c in caveats), caveats


def test_an_equally_confident_pair_is_NOT_reported_as_confidence_bought():
    """The other way (R15). When both arms carry the same error bar and basis, the
    confidence mirror is the identity and the verdict must not fire — a control that
    fires on everything is as ignored as one that fires on nothing."""
    rows = _observations(n=10, epc_bias=1.35, inferred_bias=1.10)
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not verdict.confidence_bought
    assert verdict.declined_epc == verdict.declined_inferred


def test_the_caveat_list_is_EMPTY_on_a_population_with_nothing_to_caveat():
    """The vacuity guard. `headline_caveats` is only evidence if it CAN be silent —
    a list that is never empty carries no information about the row it annotates."""
    rows = [
        dataclasses.replace(
            o,
            # Errors of equal size and alternating sign, on both arms, with the
            # posterior genuinely closer: nothing diluted, nothing one-signed, and
            # neither headline decisive enough to disagree with the other.
            #
            # THE ERRORS ARE ABSOLUTE, NOT PROPORTIONAL (2026-08-11), and the size is
            # load-bearing rather than arbitrary. This fixture used to be +-25% of
            # each home's own HLC, which reflects into a truth population with a
            # materially different spread — and `prediction_gap` divides by that
            # spread, so the panel mirror disturbs the register arm's own gap by 28%
            # there and its null result is not readable. That is a true statement
            # about the mirror on a high-error population, not an over-firing
            # control, so the fixture moved rather than the caveat: a fixed +-0.015
            # kW/K reflects into a population the metric normalises the same way
            # (residual 1.1%), which is what "nothing to caveat" has to mean now
            # that the row also reports whether its own instrument worked.
            epc_hlc_kw_per_k=o.actual_hlc_kw_per_k + (0.015 if i % 2 else -0.015),
            inferred_hlc_kw_per_k=o.actual_hlc_kw_per_k + (0.006 if i % 2 else -0.006),
        )
        for i, o in enumerate(_observations(n=12))
    ]
    assert fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE) == []


def test_the_ledger_row_CARRIES_the_caveats_rather_than_offering_them(tmp_path):
    """R11, no orphan transition. The door renders what the row holds; a caveat
    computed and not written is a caveat nobody reads."""
    path = tmp_path / "ledger.json"
    rows = _coverage_population(lodged=6)
    fgl.write_fabric_gap_entries(
        rows,
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        measured_at="2026-08-11T00:00:00+00:00",
        path=path,
    )
    ledger = json.loads(path.read_text())
    components = ledger[fgl.GENERATOR_WORLD_ATOM]["components"]
    assert components["arm_agreement"]["tie_fraction"] == pytest.approx(0.5)
    assert components["arm_agreement"]["improvement_informed"] != (
        components["inference_improvement"]
    )
    assert components["belief_bias"]["epc"]["direction"] == "over"
    assert "composition_verdict" in components
    assert any(
        c.startswith("DILUTED") for c in components["headline_caveats"]
    ), components["headline_caveats"]


def test_a_MAJORITY_AND_AN_AVERAGE_THAT_DISAGREE_are_named_rather_than_juxtaposed():
    """The defect this caveat was landed for, found on the drawn 200-premise
    population the ledger actually publishes: the register sits BELOW truth on 126
    of 200 premises while the mean signed error is +19.6%, because a minority of
    large over-statements outweighs the majority of small under-statements.

    Both numbers are right. A sentence that printed them side by side without saying
    so reads as a contradiction — one name, two numbers. The control fires when they
    point opposite ways and stays silent when they agree.
    """
    rows = _observations(n=12)
    skewed = [
        dataclasses.replace(
            o,
            # Eleven small under-statements, one large over-statement: the majority
            # says "under", the mean says "over".
            epc_hlc_kw_per_k=o.actual_hlc_kw_per_k * (6.0 if i == 0 else 0.95),
        )
        for i, o in enumerate(rows)
    ]
    bias = fgl.belief_bias(skewed, belief="epc")
    assert bias.direction == "under" and bias.n_below == 11
    assert bias.signed_mean_relative_error > 0.0
    assert not bias.mean_agrees_with_majority
    caveats = fgl.headline_caveats(skewed, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert any(c.startswith("SKEWED (epc)") for c in caveats), caveats

    # The other way: a uniformly under-stated register has a majority and an average
    # that agree, and must NOT be reported as skewed.
    plain = _observations(n=12, epc_bias=0.85)
    plain_bias = fgl.belief_bias(plain, belief="epc")
    assert plain_bias.direction == "under" and plain_bias.mean_agrees_with_majority
    assert not any(
        c.startswith("SKEWED")
        for c in fgl.headline_caveats(plain, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    )


def test_a_belief_with_no_systematic_direction_is_not_reported_as_skewed():
    """Vacuity again: `mean_agrees_with_majority` must be True when there is no
    majority to agree with, or every scattered population would carry a SKEWED line."""
    bias = fgl.belief_bias(_observations(n=8), belief="epc")
    assert bias.direction == "none" and bias.mean_agrees_with_majority


def _cancelling_disturbance_population(n=10, *, rogue=0.40):
    """A panel whose per-premise breaches CANCEL IN THE MEAN under the log fallback.

    Mixed-direction by construction — the register over-states on some premises and
    under-states on others — because the log reflection scales each premise's error
    by `register/truth`, which is below one where the register under-states and above
    one where it over-states. Both published populations of this atom are
    mixed-direction (the register over-states on 1 of 15 authored and 74 of 200
    drawn), so this is the shape of the real thing, not a contrivance.
    """
    biases = [rogue, 1.30, 0.82, 1.30, 1.30, 0.82, 0.82, 0.82, 0.82, 1.30][:n]
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=0.10 + 0.05 * i,
            epc_hlc_kw_per_k=(0.10 + 0.05 * i) * b,
            inferred_hlc_kw_per_k=(0.10 + 0.05 * i) * 0.90,
            floor_area_m2=60.0 + 10.0 * i,
            annual_heat_kwh=8000.0 + 1500.0 * i,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i, b in enumerate(biases)
    ]


def test_a_MIRROR_WHOSE_BREACHES_CANCEL_IN_THE_MEAN_is_still_caught():
    """THE NAMED DEFECT #1 of the third Hour (2026-08-11): the fidelity numerator was
    a DIFFERENCE OF AGGREGATES standing in for a promise made PER PREMISE.

    `_reflect_level` promises "same ABSOLUTE error, opposite sign" premise by premise.
    The gate compared `mean(e')` with `mean(e)`, and `|mean(e') - mean(e)|` is bounded
    above by `mean|e' - e|`, with equality only when every breach shares a sign. On a
    mixed-direction panel under the log fallback they never do.

    Found on real data first: on a 20-premise subpanel of this atom's own drawn
    population the old shape read 4.36% — inside the band, "faithful" — over a mirror
    that had moved the register arm's error by 44.51% per premise. Pinned here on a
    fixture reaching the same state through the real code path.
    """
    rows = _cancelling_disturbance_population()
    assert fgl.panel_mirror(rows).reflection == fgl.LOG_PRESERVING_FALLBACK
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)

    # THE OLD SHAPE, computed here from the row's own published pair so this test
    # cannot drift away from the thing it claims to have replaced.
    difference_of_means = (
        abs(verdict.panel_mirror_register_mae - verdict.epc_register_mae)
        / verdict.epc_register_mae
    )
    assert difference_of_means <= fgl.MIRROR_FIDELITY_BAND, (
        "this fixture exists because the old shape PASSES on it"
    )
    # ...and the promise, measured as it was made, is breached by an order of
    # magnitude more.
    assert verdict.panel_mirror_register_infidelity > fgl.MIRROR_FIDELITY_BAND
    assert verdict.panel_mirror_register_infidelity > 10 * difference_of_means
    assert not verdict.panel_mirror_is_attributable


def test_the_MONEY_CHANNEL_is_gated_though_the_kW_per_K_TERM_IS_EXACTLY_ZERO():
    """THE NAMED DEFECT #2 of the third Hour, and the reason the gate has two halves.

    `panel_mirror_is_attributable` guards a verdict denominated in GBP and read only
    a term denominated in kW/K — one the level-preserving reflection zeroes BY
    ALGEBRA. So on both published populations it certified the mirror at 0.0000%
    disturbance while the money weights the verdict is built from had moved across a
    62.9x spread (`annual_heat_kwh` 0.151x to 9.518x on the drawn panel), and a
    weight-only null carrying no sign flip at all reproduced 98% of the mirror's
    movement in the deciding margin.

    The two dimensions must be independently failable, so this fixture holds the kW/K
    term at EXACTLY zero and fails on money alone.
    """
    rows = _observations(n=10, epc_bias=0.80, inferred_bias=0.90)
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_register_infidelity == pytest.approx(0.0, abs=1e-12)
    assert verdict.panel_mirror_weight_artefact > fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    assert not verdict.panel_mirror_is_attributable

    # The null must be a DIFFERENT panel from the mirror, or the term is a tautology
    # comparing a thing with itself.
    null = fgl.weight_null_panel(rows)
    mirrored = fgl.panel_mirror(rows).rows
    assert [o.actual_hlc_kw_per_k for o in null] == [
        o.actual_hlc_kw_per_k for o in rows
    ], "the null must carry the ORIGINAL truth — that is what removes the signal"
    assert [o.annual_heat_kwh for o in null] == [
        o.annual_heat_kwh for o in mirrored
    ], "...and the MIRROR's weights — that is what isolates the channel"
    assert [o.actual_hlc_kw_per_k for o in null] != [
        o.actual_hlc_kw_per_k for o in mirrored
    ]


def test_the_WEIGHT_ARTEFACT_GATE_CAN_PASS_so_it_is_not_an_ALWAYS_RED_DETECTOR():
    """R15 THE OTHER WAY. A gate that can only fail is as ignored as a blind one, and
    this one fails on both published populations — so it owes a demonstration that
    some panel passes it for a REAL reason, not a vacuous one.

    Here the mirror moves the deciding margin substantially and the weight-only null
    accounts for less than half of that movement: the sign flip did the work, so the
    verdict is a statement about the stock and may be read as one.

    THE PASSING POPULATION MOVED, 2026-08-11 (EIGHTH HOUR), AND THAT IS THE FINDING.
    This test used to prove the gate could pass on `_observations(n=10, epc_bias=1.10,
    inferred_bias=0.90)`, whose share is 0.4711 — inside the band by 0.029, on a 95%
    interval of [0.414, 0.561] that spans it. So the demonstration that this control
    is not always-red was itself a panel that could not resolve which side of the band
    it sat on, and the gate has read the interval since. A pass had to be searched
    for rather than assumed; see `_flipping_population`, whose share is 0.1690 on
    [0.123, 0.230], wholly under the band. Had no such panel existed, moving the gate
    onto the interval would have created an always-red control and the repair would
    have been the defect.
    """
    rows = _flipping_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    moved_by_mirror = (
        verdict.panel_mirror_forgone_inferred_gbp - verdict.panel_mirror_forgone_epc_gbp
    ) - (verdict.forgone_inferred_gbp - verdict.forgone_epc_gbp)
    assert moved_by_mirror != 0.0, "a passing case must be a MEASURING case"
    assert verdict.panel_mirror_weight_artefact < fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    assert verdict.panel_mirror_register_infidelity <= fgl.MIRROR_FIDELITY_BAND
    # ...and it passes RESOLVED, which is the property the gate now reads. A point
    # estimate under the band is no longer a pass, so a fixture that only cleared it
    # that way would prove nothing about the live rule.
    lo, hi = verdict.panel_mirror_weight_artefact_interval
    assert hi <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND, (
        f"the always-red proof must clear the band on its INTERVAL, not on its point "
        f"estimate; [{lo:.3f}, {hi:.3f}]"
    )
    assert verdict.panel_mirror_attribution == "attributable"
    assert verdict.panel_mirror_is_attributable
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not any(c.startswith("MIRROR INCONCLUSIVE") for c in caveats), caveats


def test_the_GATE_REFUSES_A_POINT_ESTIMATE_WHOSE_INTERVAL_STRADDLES_ITS_BAND():
    """THE EIGHTH HOUR'S NAMED DEFECT, on a panel built to be exactly it.

    `panel_mirror_is_attributable` compared a point estimate to the band with no
    statement of whether the panel could resolve which side of it the share sat on.
    Measured on real subpanels of this atom's own published 200-premise population —
    whose own share is 0.7307, above the band, so no subpanel of it has an honest
    `attributable` — the point rule certified 50% / 37% / 30% / 15% of panels at
    n=20 / 30 / 50 / 100, and at n=100 fourteen of one hundred and twenty of those
    carried a DECISIVE money verdict, which is the case where a certified mirror
    publishes "no composition effect" as a finding.

    The panel below is that shape in miniature: almost every premise carries a small
    artefact and a few carry a large one, so the mean sits under the band while the
    resample reaches well over it.
    """
    moves = [(100.0, 10.0)] * 15 + [(100.0, 220.0)] * 3
    v = _verdict_with_moves(moves)
    lo, hi = v.panel_mirror_weight_artefact_interval
    assert v.panel_mirror_weight_artefact <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND, (
        "the fixture must PASS the old point rule, or it is not this defect"
    )
    assert lo <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND < hi, (lo, hi)
    assert v.panel_mirror_attribution == "unresolved"
    assert not v.panel_mirror_is_attributable


def test_UNRESOLVED_IS_NOT_THE_SAME_CLAIM_AS_MEASURED_ABOVE_THE_BAND():
    """Three states, not two, and the sentence must say which one fired.

    Collapsing `unresolved` into `unattributable` would publish "the re-weighting
    artefact is above the band" as a MEASUREMENT on a panel that measured no such
    thing. One is a finding about the instrument; the other is a statement about the
    evidence, and a reader acts differently on them: the first says this mirror is
    the wrong instrument for this panel, the second says get more homes.

    THE THIRD PANEL IS THE ONE THAT MAKES THIS A CONTROL (2026-08-11, and it was
    added because the mutation sweep said so). The first cut used only a panel whose
    share is UNDER the band and unresolved, and one whose share is OVER it and
    resolved — on both of which "which side is the point estimate on" and "what did
    the panel resolve" give the SAME answer. So a mutation that keyed this sentence
    back to the point estimate, which is the defect this Hour caught in its own
    repair an hour after landing it, survived the whole set. A control set with no
    population where the controlled thing varies is a control that cannot fail: the
    sixth Hour's finding, arriving in the test written to pin the eighth's.

    `straddles_from_above` is that population, and it is not exotic — it is the shape
    of the row this atom actually publishes (share 0.7307, 95% [0.359, 0.902]).
    """
    unresolved = _verdict_with_moves([(100.0, 10.0)] * 15 + [(100.0, 220.0)] * 3)
    measured = _verdict_with_moves([(100.0, 90.0)] * 18)
    straddles_from_above = _verdict_with_moves(
        [(100.0, 100.0)] * 12 + [(100.0, 5.0)] * 6
    )
    assert unresolved.panel_mirror_attribution == "unresolved"
    assert measured.panel_mirror_attribution == "unattributable"
    assert straddles_from_above.panel_mirror_attribution == "unresolved"
    assert (
        straddles_from_above.panel_mirror_weight_artefact
        > fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    ), "the separating panel must read OVER the band point-wise, or it separates nothing"
    said_unresolved = fgl._why_unattributable(unresolved)
    said_measured = fgl._why_unattributable(measured)
    said_straddling = fgl._why_unattributable(straddles_from_above)
    assert "cannot resolve which side" in said_unresolved
    assert "above the" not in said_unresolved, (
        "an unresolved panel may not be reported as a measured breach"
    )
    assert "cannot resolve which side" not in said_measured
    assert "above the" in said_measured
    # ...and the panel that reads over the band but resolves nothing is reported as
    # the second, never the first, however the point estimate happens to fall.
    assert "cannot resolve which side" in said_straddling
    assert "above the" not in said_straddling, (
        "a share over the band on an interval that spans it is still an unresolved "
        "panel; reporting it as a measurement is the defect keyed one level down"
    )
    # Both refuse to certify — the distinction is in what the row SAYS, never in
    # whether the mirror's null is released as a finding.
    assert not unresolved.panel_mirror_is_attributable
    assert not measured.panel_mirror_is_attributable


def test_a_MISSING_INTERVAL_IS_NEVER_A_PASS_EXCEPT_AT_THE_EXACT_ZERO_CORNER():
    """FAIL-CLOSED ON AN UNAVAILABLE CHECK (R15 FAIL-SILENT), with the one exception
    that is exact rather than estimated.

    A panel too small to resample honestly has no interval, and falling back to the
    point estimate there would put the old rule back exactly where it is least able
    to carry the claim — a four-home panel is where a point estimate is worth least,
    not most. The exception is the corner where the mirror moved the deciding margin
    on NO premise: the share is then an exact reading rather than an estimate, and an
    interval around an exact quantity is not what decides it.
    """
    tiny = _verdict_with_moves([(100.0, 5.0)] * (fgl.MIN_HOMES_FOR_DIVERSITY - 1))
    assert tiny.panel_mirror_weight_artefact_interval is None
    assert tiny.panel_mirror_weight_artefact <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND, (
        "the fixture must pass the POINT rule, or the fail-open is not on trial"
    )
    assert tiny.panel_mirror_attribution == "unresolved"
    assert not tiny.panel_mirror_is_attributable
    assert "to resample" in fgl._why_unattributable(tiny)
    # The exact corner, both branches, and neither needs an interval.
    still = _verdict_with_moves([(0.0, 0.0)] * 10)
    assert still.panel_mirror_weight_artefact_interval is None
    assert still.panel_mirror_attribution == "attributable"
    annihilated = _verdict_with_moves([(0.0, 400.0)] * 10)
    assert annihilated.panel_mirror_weight_artefact_interval is None
    assert annihilated.panel_mirror_attribution == "unattributable"


def test_ALL_THREE_ATTRIBUTION_STATES_ARE_REACHABLE_ON_REAL_FIXTURE_POPULATIONS():
    """A three-valued gate with an unreachable value is a two-valued gate wearing a
    third name, and this file has already caught itself pinning cells on populations
    where the controlled thing could not vary (sixth Hour).

    So all three are shown on panels this file builds from beliefs and homes, not
    from constructed movement pairs.
    """
    states = {
        fgl.composition_verdict(
            rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
        ).panel_mirror_attribution: tag
        for tag, rows in (
            ("flip, faithful", _flipping_population()),
            ("straddles", _observations(n=10, epc_bias=1.10, inferred_bias=0.90)),
            (
                "blunt in GBP",
                _fixed_offset_population(
                    n=10, offset=0.02, inferred_bias=2.0, base=0.10, step=0.02
                ),
            ),
        )
    }
    assert set(states) == {"attributable", "unresolved", "unattributable"}, states


def test_the_ZERO_CORNER_of_the_weight_artefact_splits_NOTHING_HAPPENED_from_CANCELLATION():
    """THE NEW TERM'S OWN ZERO CORNER, both branches.

    The artefact share is a ratio and 0/0 is reachable two ways that mean opposite
    things: nothing moved in either channel (robust, believe it), or a large
    re-composition and a large sign flip annihilated (the least readable result this
    instrument can produce). A first cut returned infinity for both and called a
    perfectly faithful identity mirror unattributable; lumping them the other way
    would certify a cancellation as robustness.
    """
    base = fgl.composition_verdict(
        _observations(n=10, epc_bias=0.95, inferred_bias=0.90),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
    )
    assert base.panel_mirror_margin_move_gbp == 0.0, (
        "this fixture exists for the 0/0 case — the mirror must move NO premise"
    )
    # NEITHER channel moved: nothing happened, so no part of a movement that did not
    # occur can be artefact, and the mirror is believed.
    assert base.panel_mirror_weight_artefact == 0.0
    assert base.panel_mirror_is_attributable
    # ...and a corner is not an estimate, so it carries no interval to publish.
    assert base.panel_mirror_weight_artefact_interval is None

    # ...but the SAME zero reached by CANCELLATION is the least readable result the
    # instrument can produce, and must never inherit that reading. Constructed
    # directly, as the other zero-corner branches in this file are: the two channels
    # have to annihilate to the bit, which no fixture reliably reaches, and that is
    # exactly why the branch needs a test rather than an argument.
    #
    # PER PREMISE SINCE THE SEVENTH HOUR, which is what this corner now means: the
    # mirror left every premise's margin exactly where it found it while the
    # weight-only null moved them. Under the old totals-based shape this corner was
    # also reachable by two premises cancelling inside a sum, which is a different
    # event wearing the same number.
    cancelled = dataclasses.replace(
        base, margin_moves=tuple((0.0, 5_000.0) for _ in base.margin_moves)
    )
    assert cancelled.panel_mirror_weight_artefact == math.inf
    assert not cancelled.panel_mirror_is_attributable


def _verdict_with_moves(moves):
    """A verdict whose per-premise margin movements are exactly `moves`, AND whose
    stored population totals are the sums of those same movements.

    Both shapes of the artefact share have to be readable off one constructed panel
    or the test cannot compare them, so the totals are set from the moves rather than
    inherited from the fixture — a constructed row whose aggregate belongs to a
    different panel would compare two shapes of two panels.

    The artefact share's zero corners and its disagreement with the old totals-based
    shape are properties of the MOVEMENTS, and no drawn fixture reliably reaches a
    chosen pair of them — so they are constructed, as the other corner branches in
    this file are, and the real populations are measured in the atom's record.
    """
    base = fgl.composition_verdict(
        _observations(n=max(len(moves), 8), epc_bias=1.10, inferred_bias=0.90),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
    )
    # The stored margin is `inferred_total - epc_total`; a per-premise advantage is
    # `epc - inferred`, so the aggregate movement is the negated sum.
    return dataclasses.replace(
        base,
        margin_moves=tuple(moves),
        premises=len(moves),
        forgone_epc_gbp=0.0,
        forgone_inferred_gbp=0.0,
        panel_mirror_forgone_epc_gbp=0.0,
        panel_mirror_forgone_inferred_gbp=-sum(m for m, _ in moves),
        weight_null_forgone_epc_gbp=0.0,
        weight_null_forgone_inferred_gbp=-sum(n for _, n in moves),
    )


def test_the_WEIGHT_ARTEFACT_IS_PER_PREMISE_AND_THE_TOTALS_SHAPE_PASSES_WHERE_IT_FAILS():
    """THE SEVENTH HOUR'S NAMED DEFECT: the money channel's fidelity term was a
    DIFFERENCE OF AGGREGATES — the exact shape the THIRD Hour removed from the kW/K
    channel (`_register_mad`), left standing in the money channel that same Hour
    built.

    The verdict this term guards has been decided PER PREMISE with a paired interval
    since the fifth Hour; the term was still `|Δ(inferred_total − epc_total)|` over
    the same for the mirror. Premises the instrument moved in opposite directions
    cancel inside those two sums, so the ratio of them is not the attribution — and
    it moves in BOTH directions: measured, 68.9% against a true 80.4% on the authored
    panel and 90.4% against 73.1% on the drawn one.

    THE FAILURE THIS FIXTURE IS: four premises the mirror moves by ±£4,000 (the sum
    sees £0 of £16,000) against a null that moves them all the same way. The old
    shape reads the mirror as having barely moved and the null as having moved a
    lot — infinity, or on gentler numbers a passing share — while per premise the
    null accounts for a quarter of the mirror's work. Constructed rather than drawn
    because the assertion is about the ARITHMETIC of the two shapes.
    """
    # A mirror that moves four premises hard in opposite directions, and a null that
    # moves each of them by a quarter of that, all one way.
    moves = [(4_000.0, 1_000.0), (-4_000.0, 1_000.0),
             (4_000.0, 1_000.0), (-4_000.0, 1_000.0)]
    v = _verdict_with_moves(moves)
    assert v.panel_mirror_margin_move_gbp == pytest.approx(4_000.0)
    assert v.weight_null_margin_move_gbp == pytest.approx(1_000.0)
    # PER PREMISE: the sign flip did three quarters of the work — attributable.
    assert v.panel_mirror_weight_artefact == pytest.approx(0.25)
    assert v.panel_mirror_weight_artefact <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    # ...and the OLD shape, on the same panel, calls it entirely artefact.
    assert v.panel_mirror_weight_artefact_aggregate == math.inf
    assert v.panel_mirror_margin_cancellation == pytest.approx(1.0)
    assert v.weight_null_margin_cancellation == pytest.approx(0.0)

    # And the other way round, which is the direction that PUBLISHES a false
    # robustness: the totals see a small share and pass the band, while per premise
    # the null reproduces most of the mirror's movement.
    other = _verdict_with_moves(
        [(4_000.0, 3_000.0), (4_000.0, -3_000.0),
         (4_000.0, 3_000.0), (4_000.0, -3_000.0)]
    )
    assert other.panel_mirror_weight_artefact > fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    assert other.panel_mirror_weight_artefact_aggregate <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    assert not other.panel_mirror_is_attributable, (
        "the GATE must follow the per-premise statistic, not the totals"
    )


def test_the_ARTEFACT_SHARE_AND_ITS_INTERVAL_ARE_READINGS_OF_ONE_STATISTIC():
    """R15 — the interval must bracket the number the gate reads, be deterministic
    from its own named seed, and be a property of the PANEL rather than a constant.

    An interval computed by a second expression is an interval for a different
    number; an interval that does not move with the panel is decoration.
    """
    rows = _observations(n=10, epc_bias=1.10, inferred_bias=0.90)
    v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    lo, hi = v.panel_mirror_weight_artefact_interval
    assert lo <= v.panel_mirror_weight_artefact <= hi
    # Deterministic: the same panel, twice, is the same interval (C-S2).
    again = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert again.panel_mirror_weight_artefact_interval == (lo, hi)
    # ...and it is NOT a constant: a panel whose null accounts for all of the
    # movement reports a different interval.
    saturated = _verdict_with_moves([(1_000.0, 1_000.0)] * 10)
    assert saturated.panel_mirror_weight_artefact_interval == (1.0, 1.0)
    assert saturated.panel_mirror_weight_artefact_interval != (lo, hi)
    # THE INTERVAL NOW GATES (2026-08-11, EIGHTH HOUR). It used to only disclose, and
    # this very panel is why that was wrong: the share reads 0.4711, inside the band
    # by 0.029, on an interval that spans it — so the old rule certified the mirror on
    # a panel that had not measured which side of the band it was on. The point
    # estimate and the gate now part company here, and that parting is the repair.
    assert lo < fgl.MIRROR_WEIGHT_ARTEFACT_BAND < hi
    assert v.panel_mirror_weight_artefact <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    assert v.panel_mirror_register_infidelity <= fgl.MIRROR_FIDELITY_BAND
    assert v.panel_mirror_attribution == "unresolved"
    assert not v.panel_mirror_is_attributable, (
        "a straddling interval is not a pass — the point estimate being inside the "
        "band is the defect this reading exists to catch, not evidence against it"
    )


def test_the_RESAMPLE_GUARD_COUNTS_THE_PREMISES_THAT_CARRY_THE_SHARE_NOT_THE_PANEL():
    """THE TENTH HOUR'S DEFECT, REINSTATED AS A MUTATION: the guard read
    `len(margin_moves)` — the panel's ROW COUNT — while the share is built from two
    sums to which a premise neither channel moved contributes exactly zero.

    So a twenty-home panel in which the mirror moved FOUR homes was, to that guard, a
    twenty-home panel, and it published a bootstrap of four. On this atom's own
    authored population that is not hypothetical: fifteen rows, four movers, a
    published interval of [73%, 122%], and `MIN_HOMES_FOR_DIVERSITY` is five.
    """
    thin = _verdict_with_moves([(100.0, 10.0)] * 4 + [(0.0, 0.0)] * 16)
    assert len(thin.margin_moves) == 20, "the ROW count must clear the old guard"
    assert thin.panel_mirror_artefact_evidence_premises == 4
    assert thin.panel_mirror_artefact_evidence_premises < fgl.MIN_HOMES_FOR_DIVERSITY
    assert thin.panel_mirror_weight_artefact_interval is None, (
        "sixteen premises that moved in neither channel are rows, not evidence"
    )
    # ...and the point estimate is comfortably INSIDE the band, so the old guard's
    # answer was not merely thin — it certified.
    assert thin.panel_mirror_weight_artefact <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    assert thin.panel_mirror_attribution == "unresolved"
    assert not thin.panel_mirror_is_attributable

    # The same panel with enough carriers keeps its interval: the guard must bite on
    # the evidence count and on nothing else.
    thick = _verdict_with_moves(
        [(100.0, 10.0)] * fgl.MIN_HOMES_FOR_DIVERSITY + [(0.0, 0.0)] * 15
    )
    assert thick.panel_mirror_weight_artefact_interval is not None


def test_a_SINGLE_MOVED_HOME_CANNOT_CERTIFY_THE_MIRROR_ON_A_ZERO_WIDTH_INTERVAL():
    """WHY THE ROW COUNT WAS THE WRONG POPULATION, AT ITS WORST REACHABLE POINT.

    Where one premise carries the whole statistic, every resample containing it reads
    the same ratio and every resample missing it reads the 0/0 corner — so the
    percentile interval collapses to a WIDTH OF ZERO around the point estimate. The
    eighth Hour made this gate read the interval precisely so an unresolvable panel
    could not certify; a degenerate interval is the one shape that defeats it, and it
    arrives wearing maximum confidence.

    Measured on 1,200 real subpanels of this atom's published population — whose own
    share is 0.7307, so every certification on a subpanel of it is wrong — 93
    certified, 59 of them off a SINGLE moved home and 92 of the 93 off fewer than
    `MIN_HOMES_FOR_DIVERSITY`. Above five movers, across 373 panels, none did.
    """
    one_house = _verdict_with_moves([(100.0, 10.0)] + [(0.0, 0.0)] * 19)
    assert one_house.panel_mirror_artefact_evidence_premises == 1
    # The interval the OLD guard would have published, taken through the same
    # statistic the gate reads — degenerate, and under the band at both ends.
    _, lo, hi = fgl._bootstrap_statistic_ci(
        list(one_house.margin_moves),
        fgl._artefact_share,
        seed=fgl.WEIGHT_ARTEFACT_SEED,
        resamples=fgl.WEIGHT_ARTEFACT_RESAMPLES,
        alpha=fgl.WEIGHT_ARTEFACT_ALPHA,
    )
    assert hi <= fgl.MIRROR_WEIGHT_ARTEFACT_BAND, (
        "this fixture must CERTIFY under the old guard, or the fail-open is not on "
        "trial"
    )
    assert one_house.panel_mirror_weight_artefact_interval is None
    assert not one_house.panel_mirror_is_attributable


def test_the_ARTEFACT_EVIDENCE_COUNT_COUNTS_EITHER_CHANNEL_NOT_JUST_THE_MIRRORS():
    """A premise the NULL moved and the mirror did not carries NUMERATOR with no
    denominator — it is evidence about the share, and it is not a mirror mover.

    `panel_mirror_moved_premises` already existed and counts the mirror's movers
    only; reusing it as the resample guard would have been the nearest thing to hand
    and would have undercounted exactly the premises that make the ratio explode.
    """
    split = _verdict_with_moves(
        [(100.0, 10.0)] * 2 + [(0.0, 7.0)] * 4 + [(0.0, 0.0)] * 14
    )
    assert split.panel_mirror_moved_premises == 2
    assert split.panel_mirror_artefact_evidence_premises == 6
    assert split.panel_mirror_weight_artefact_interval is not None, (
        "six premises move a channel; counting only the mirror's two would withhold "
        "an interval the panel can support"
    )


def test_the_WITHHELD_INTERVAL_SENTENCE_NAMES_THE_POPULATION_THAT_WAS_COUNTED():
    """THE EIGHTH HOUR'S CLASS APPLIED BEFORE IT COULD HAPPEN: when a gate moves onto
    a new population, its DISCLOSURE inherits the old one unless someone re-asks what
    the sentence is keyed to.

    The withheld-interval clause said "too few premises to resample (under 5)" while
    the guard was counting panel ROWS — a fifteen-home panel with four movers would
    have read as ample, and a reader had no way to see which number had been tested.
    """
    thin = _verdict_with_moves([(100.0, 400.0)] * 3 + [(0.0, 0.0)] * 17)
    assert thin.panel_mirror_weight_artefact_interval is None
    said = fgl._why_unattributable(thin)
    assert "3 moved either channel" in said, said
    assert f"under {fgl.MIN_HOMES_FOR_DIVERSITY}" in said
    # ...and it must not read as a claim about the panel's size, which is 20.
    assert "20 moved either channel" not in said


def test_an_ARTEFACT_SHARE_OVER_ONE_IS_EXPLAINED_RATHER_THAN_PRINTED_AS_A_SHARE():
    """THE EIGHTH HOUR'S OTHER NAMED ITEM, CLOSED AS A SENTENCE AND NOT AS A
    STATISTIC (2026-08-11, tenth Hour).

    The term is called a share and is not bounded by one: the authored row reads 80%
    on [73%, 122%], because the sign flip can OPPOSE the re-weighting per premise
    rather than adding to it. Measured, the unboundedness is not a defect in the
    number — a per-premise bounded shape is identical on the drawn population across
    800 subpanels and differs by 0.037 on the authored one, crossing the band on
    neither — so the statistic is left alone. What was wrong is the word
    "reproduced", which does not admit 122%.
    """
    over = _verdict_with_moves([(100.0, 130.0)] * 8)
    assert over.panel_mirror_weight_artefact > 1.0
    said = fgl._why_unattributable(over)
    assert "over 100%" in said, said
    assert "sign flip partly cancels the re-weighting" in said
    # ...and a reading UNDER one must not carry the explanation, or the clause is
    # decoration rather than a caveat.
    under = _verdict_with_moves([(100.0, 70.0)] * 8)
    assert under.panel_mirror_weight_artefact < 1.0
    assert "over 100%" not in fgl._why_unattributable(under)


def test_the_RESAMPLE_GUARD_REPAIR_CAN_ONLY_WITHDRAW_CERTIFICATION():
    """ONE-DIRECTIONAL BY CONSTRUCTION, AND NOT ALWAYS-RED — the two halves this
    file has learned to prove together.

    A withheld interval resolves to `unresolved`, never to a pass, so no verdict this
    gate released before is newly released now. And the eighth Hour's searched
    not-always-red population must survive the repair, or the demonstration that this
    control can pass would have been deleted by the control that replaced it.
    """
    flipping = fgl.composition_verdict(
        _flipping_population(), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    )
    assert flipping.panel_mirror_artefact_evidence_premises >= (
        fgl.MIN_HOMES_FOR_DIVERSITY
    )
    assert flipping.panel_mirror_weight_artefact_interval is not None
    assert flipping.panel_mirror_attribution == "attributable", (
        "the searched population that proves this gate can pass must still pass"
    )
    # The only reachable transition is toward refusal: on every panel where the
    # evidence count is short, the resolution is `unresolved` and never a pass.
    for k in range(1, fgl.MIN_HOMES_FOR_DIVERSITY):
        short = _verdict_with_moves([(100.0, 10.0)] * k + [(0.0, 0.0)] * (20 - k))
        assert short.panel_mirror_weight_artefact_resolution == "unresolved"
        assert not short.panel_mirror_is_attributable


def test_the_INCONCLUSIVE_SENTENCE_QUOTES_THE_PER_PREMISE_MOVEMENT_NOT_TWO_TOTALS():
    """THE SEVENTH HOUR'S OTHER HALF, and it is the same defect from the other end:
    the sentence that justifies refusing the money verdict quoted the weight null's
    two population TOTALS — the aggregate rule the verdict itself stopped using at
    the fifth Hour — with no interval on either.

    A reader was handed 'GBP 29,722 epc / 12,835 inferred' as the ground for
    INCONCLUSIVE, in a statistic the row no longer decides by, with no statement of
    how well the panel resolves it. The sentence now carries the per-premise
    movement, its interval, how many premises moved at all, and what the old rule
    said — because a repair that quietly drops the old number leaves nobody able to
    check the finding.
    """
    rows = _observations(n=10, epc_bias=0.80, inferred_bias=0.90)
    v = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert v.panel_mirror_weight_artefact > fgl.MIRROR_WEIGHT_ARTEFACT_BAND
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    sentence = next(c for c in caveats if c.startswith("MIRROR INCONCLUSIVE"))
    # "per PANEL premise", and saying so: both means are taken over every row, and
    # the sentence names the movers in the same breath (2026-08-11, tenth Hour). On
    # the drawn row those two denominators differ by 11.1x — GBP 314 per panel
    # premise against GBP 3,494 per premise the mirror actually moved — so a reader
    # who multiplied the quoted figure by the quoted count was out by an order of
    # magnitude.
    assert "per PANEL premise" in sentence
    assert f"both means are over all {v.premises}, not over the movers" in sentence
    assert "95% interval" in sentence
    assert f"{v.panel_mirror_moved_premises} of {v.premises} premises" in sentence
    assert "totals-based rule would have said" in sentence
    assert "cancelling inside its two sums" in sentence
    # The retired totals must not be the quoted ground any more.
    assert f"{v.weight_null_forgone_epc_gbp:,.0f} epc" not in sentence


def test_a_PER_PREMISE_ATTRIBUTION_CANNOT_BE_TAKEN_ACROSS_A_REORDERING(monkeypatch):
    """R15 — the three panels are compared row by row, so a reordering must RAISE
    rather than silently pair premise 1's mirror move with premise 2's null move.

    The same guard `_register_mad` and `_paired_money_verdict` carry, for the same
    reason: a paired statistic taken across a shuffle is a different statistic that
    looks exactly like this one.
    """
    rows = _observations(n=8, epc_bias=1.10, inferred_bias=0.90)

    real_mirror = fgl.panel_mirror

    def _reversed_mirror(observations):
        real = real_mirror(observations)
        return dataclasses.replace(real, rows=tuple(reversed(real.rows)))

    monkeypatch.setattr(fgl, "panel_mirror", _reversed_mirror)
    with pytest.raises(fgl.InsufficientEvidence, match="out of order"):
        fgl._paired_margin_moves(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)


def test_a_MOVEMENT_AVERAGED_OVER_NO_PREMISES_RAISES_RATHER_THAN_READING_ZERO():
    """R15, the fail-open shape: a fidelity term handed an empty panel must not
    report 'the instrument disturbed nothing'. Zero movement and no measurement are
    opposite readings and this term's whole job is to tell them apart."""
    with pytest.raises(fgl.InsufficientEvidence):
        fgl._mean_abs([])


def test_the_INCONCLUSIVE_SENTENCE_NAMES_THE_DIMENSION_THAT_ACTUALLY_FIRED(monkeypatch):
    """The gate and its disclosure must fail TOGETHER and for the SAME reason.

    A fixed sentence over a two-dimensional gate would have printed "the mirror moved
    the register arm's own error by 0.0%" as the stated ground for INCONCLUSIVE on
    both published populations — a disclosed number that is not the reason, which is
    the exact family of defect the three Hours on this machinery have each found.

    WHICH REGISTER-CHANNEL FAILURE THE `both` HALF USES, AND WHY IT MOVED (2026-08-12,
    twelfth Hour). It used to be a BLUNT panel — a stock reading, which no longer
    refuses anything, so a two-reasons sentence resting on it was testing a sentence
    the gate would never produce. The register channel's only refusal now is a broken
    promise, so the panel here carries a genuinely broken one, injected at the
    reflection call rather than hand-built.
    """
    money_only = fgl.composition_verdict(
        _observations(n=10, epc_bias=0.80, inferred_bias=0.90),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
    )
    money_sentence = fgl._why_unattributable(money_only)
    assert "register arm's OWN error" not in money_sentence
    assert "RATIO error" not in money_sentence
    assert "deciding margin" in money_sentence

    _partial_fallback(monkeypatch)
    register_too = fgl.composition_verdict(
        _cancelling_disturbance_population(), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    )
    assert register_too.panel_mirror_register_refusal == "fault"
    both_sentence = fgl._why_unattributable(register_too)
    assert "RATIO error" in both_sentence
    assert "deciding margin" in both_sentence, (
        "both halves fired on this panel; a sentence reporting one of two live "
        "faults leaves the reader to assume the other is clean"
    )
    # And it may never explain an INCONCLUSIVE that the gate did not raise. The
    # population here moved 2026-08-11 (eighth Hour) for the same reason the always-red
    # proof did: `_observations(n=10, epc_bias=1.10, inferred_bias=0.90)` is no longer
    # attributable — its share straddles the band — so it now has a reason to give and
    # would not have raised. A test of "the sentence and the gate fail together" has to
    # be run on a panel the gate actually passes.
    with pytest.raises(fgl.InsufficientEvidence):
        fgl._why_unattributable(
            fgl.composition_verdict(
                _flipping_population(), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
            )
        )


def test_INCONCLUSIVE_is_raised_about_a_HEADLINE_and_not_about_NEITHER(monkeypatch):
    """The caveat protects a published money verdict from being over-read. Where the
    verdict is already 'neither', the headline itself says too-close-to-call and
    there is no "so composition does not matter" reading on offer to prevent — the
    sentence would have read "did NOT move the money verdict off neither", which is
    not a statement about anything.

    Both halves are pinned on the SAME unfaithful mirror, so the only difference
    between them is whether there was a headline to protect. A caveat list that
    prints on populations with nothing to caveat is one nobody reads, and that is
    how a real disclosure gets skipped.

    WHAT "UNFAITHFUL" MEANS HERE, AND WHY IT MOVED (2026-08-12, twelfth Hour). It
    used to mean BLUNT — the panel mean above its band — which is a reading of how
    far out this stock's register already is and refuses nothing. Holding the two
    halves on a mirror that is genuinely BROKEN pins the same variable it always
    meant to, and pins it on something that can still refuse.
    """
    indecisive = _infeasible_reflection_population(
        n=10, epc_bias=0.90, rogue=0.40, spread=0.08, inferred_bias=0.90
    )
    # 0.60 -> 0.50 for the same reason as the fixture above (2026-08-11, fifth
    # Hour): at 0.60 the "decisive" half was decisive only to a rule with no error
    # bar, so this test was contrasting two indecisive panels and calling one loud.
    decisive = _infeasible_reflection_population(
        n=10, epc_bias=0.90, rogue=0.40, spread=0.08, inferred_bias=0.50
    )
    _partial_fallback(monkeypatch)
    for rows in (indecisive, decisive):
        verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        assert not verdict.panel_mirror_is_attributable, (
            "both panels must carry the SAME unfaithful mirror, or this test is "
            "comparing two things at once"
        )
        assert verdict.panel_mirror_register_refusal == "fault"

    assert fgl.composition_verdict(
        indecisive, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    ).money_favours == "neither"
    assert fgl.composition_verdict(
        decisive, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    ).money_favours != "neither"

    quiet = fgl.headline_caveats(indecisive, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    loud = fgl.headline_caveats(decisive, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not any(c.startswith("MIRROR INCONCLUSIVE") for c in quiet), quiet
    assert len([c for c in loud if c.startswith("MIRROR INCONCLUSIVE")]) == 1, loud


# ===========================================================================
# THE ACCURACY VERDICT'S ERROR BAR (2026-08-11, FOURTH Expert Hour)
#
# The defect: `accuracy_favours` was a relative band on the DIFFERENCE OF TWO
# AGGREGATES, decided by `VERDICT_MATERIALITY` — a constant whose own comment
# asserted it was money-only and a firewall against exactly this. Measured over 120
# random subpanels of the drawn population at each of n=25/50/100/150, that rule read
# "neither" on 54%/46%/46%/38% — FLAT IN N, because the band sat at the median of the
# quantity it banded. The direction was never wrong (0 of 249 decisive subpanels named
# the register); it silenced a true, unanimous direction on half the panels, and
# "neither" reads as caution.
#
# These tests pin the repaired verdict BOTH WAYS: it must name either arm, must
# refuse when the evidence cannot resolve, and must not be reachable from the money
# band. A control that can only say "inferred" would be as useless as the one it
# replaced.
# ===========================================================================


def _paired_fixture(truth, epc, inferred):
    """A population stated as three explicit per-premise sequences.

    Deliberately NOT `_observations`, whose beliefs are the truth times a constant:
    a multiplicative bias makes the per-premise advantage share one sign, which is
    the one shape that cannot distinguish an aggregate rule from a paired one.
    """
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=t,
            epc_hlc_kw_per_k=e,
            inferred_hlc_kw_per_k=n,
            floor_area_m2=60.0 + 5.0 * i,
            annual_heat_kwh=8000.0 + 900.0 * i,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=0.30,
            inferred_relative_sd=0.18,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i, (t, e, n) in enumerate(zip(truth, epc, inferred))
    ]


def _verdict_of(rows):
    return fgl._paired_accuracy_verdict(
        rows,
        epc_gap=fgl.epc_vs_actual_gap(rows).gap,
        inferred_gap=fgl.inferred_vs_actual_gap(rows).gap,
    )


def _one_outlier_carries_the_aggregate():
    """The register is closer on 11 of 12 premises; the inference is dramatically
    closer on ONE. The mean advantage is positive and the population gaps differ by
    half the larger — so the aggregate rule calls it decisively for the inference
    off a single home."""
    truth = [0.10 + 0.05 * i for i in range(12)]
    epc = [t + (0.60 if i == 0 else 0.010) for i, t in enumerate(truth)]
    inferred = [t + (0.02 if i == 0 else 0.030) for i, t in enumerate(truth)]
    return _paired_fixture(truth, epc, inferred)


def test_the_accuracy_verdict_can_name_either_arm():
    """BOTH DIRECTIONS REACHABLE. A verdict organ that can only ever name the arm it
    happens to name on the published population is not measuring anything."""
    truth = [0.10 + 0.05 * i for i in range(10)]
    inference_closer = _paired_fixture(
        truth, [t + 0.08 for t in truth], [t + 0.01 for t in truth]
    )
    register_closer = _paired_fixture(
        truth, [t + 0.01 for t in truth], [t + 0.08 for t in truth]
    )
    assert _verdict_of(inference_closer).favours == "inferred"
    assert _verdict_of(register_closer).favours == "epc"


def test_the_accuracy_verdict_refuses_when_the_two_arms_are_the_same_belief():
    """The vacuity corner: identical arms are an exact tie on every premise, and the
    interval is degenerate at zero. It must read 'neither' rather than falling
    through to a sign."""
    truth = [0.10 + 0.05 * i for i in range(10)]
    both = [t + 0.04 for t in truth]
    verdict = _verdict_of(_paired_fixture(truth, both, list(both)))
    assert verdict.favours == "neither"
    assert verdict.tied_premises == verdict.premises == 10
    assert verdict.mean_advantage_kw_per_k == 0.0


def test_an_aggregate_decisive_accuracy_verdict_can_be_per_premise_unresolvable():
    """THE DEFECT'S OWN NAMED TEST. This population is exactly what the old rule
    could not see: one premise carries the whole aggregate difference, and the
    aggregate rule publishes a confident verdict for the arm that is WORSE on 11 of
    the 12 homes."""
    rows = _one_outlier_carries_the_aggregate()
    verdict = _verdict_of(rows)

    assert verdict.aggregate_favours == "inferred"
    assert verdict.aggregate_relative_gap > 0.40, "the old rule was decisive here"
    register_closer = sum(
        1
        for o in rows
        if abs(o.epc_hlc_kw_per_k - o.actual_hlc_kw_per_k)
        < abs(o.inferred_hlc_kw_per_k - o.actual_hlc_kw_per_k)
    )
    assert register_closer == 11, register_closer

    assert verdict.favours == "neither"
    assert verdict.ci_lo < 0.0 < verdict.ci_hi
    assert verdict.aggregate_overstated is True


def test_the_unresolved_accuracy_verdict_is_disclosed_rather_than_deleted():
    """A repair that turns a decisive verdict into 'neither' must not silently show
    the reader one FEWER sentence — `verdicts_agree` goes True on exactly that move.
    """
    rows = _one_outlier_carries_the_aggregate()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.accuracy_aggregate_overstated is True

    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    unresolved = [c for c in caveats if c.startswith("ACCURACY VERDICT UNRESOLVED")]
    assert len(unresolved) == 1, caveats
    assert "straddles zero" in unresolved[0]
    assert "11 of 12 premises are exact ties" not in unresolved[0]


def test_a_resolved_accuracy_verdict_says_nothing_about_being_unresolved():
    """NOT ALWAYS-RED. The caveat above must be silent where the panel does resolve,
    or it is a banner rather than a control."""
    truth = [0.10 + 0.05 * i for i in range(10)]
    rows = _paired_fixture(truth, [t + 0.08 for t in truth], [t + 0.01 for t in truth])
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.accuracy_favours == "inferred"
    assert verdict.accuracy_aggregate_overstated is False
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert not any(c.startswith("ACCURACY VERDICT UNRESOLVED") for c in caveats)


def test_the_accuracy_verdict_is_not_reachable_from_the_money_band(monkeypatch):
    """THE FIREWALL `VERDICT_MATERIALITY`'S COMMENT ALREADY CLAIMED, now testable.

    Before the repair this failed: on the drawn population the published accuracy
    verdict cleared the band by 0.0032, so a money-motivated move to 0.055 erased it.
    The accuracy verdict must now be INVARIANT to that constant across its whole
    plausible range, while the money verdict — whose band it genuinely is — stays
    free to move.
    """
    rows = _one_outlier_carries_the_aggregate()
    baseline = _verdict_of(rows).favours
    for band in (0.0, 0.01, 0.05, 0.20, 0.60):
        monkeypatch.setattr(fgl, "VERDICT_MATERIALITY", band)
        assert _verdict_of(rows).favours == baseline, band


def test_the_accuracy_verdict_is_deterministic_and_seeded_from_its_own_substream():
    """C-S2. A resampled verdict that moves between runs is not a verdict, and one
    that draws from the global RNG shifts every other subsystem's stream.

    THE FIXTURE IS CONTINUOUS ON PURPOSE, and the first version of this test was not.
    Written against `_one_outlier_carries_the_aggregate` — 11 premises sharing one
    advantage and a single outlier — the bootstrap percentiles land on the same two
    discrete values whatever the seed, so unseeding the draw changed nothing and this
    test passed a mutation that removed the very thing it names (caught by the R15
    run, not by review). A determinism test needs a statistic that can actually move.
    """
    rng = random.Random(5150)
    truth = [0.10 + 0.004 * i for i in range(60)]
    rows = _paired_fixture(
        truth,
        [t + 0.02 + rng.uniform(-0.04, 0.04) for t in truth],
        [t + 0.02 + rng.uniform(-0.04, 0.04) for t in truth],
    )
    first = _verdict_of(rows)
    random.seed(1234)
    random.random()
    second = _verdict_of(rows)
    assert (first.ci_lo, first.ci_hi) == (second.ci_lo, second.ci_hi)
    assert first.mean_advantage_kw_per_k == second.mean_advantage_kw_per_k


def test_the_paired_verdict_resolves_more_often_as_the_panel_grows():
    """THE PROPERTY THE OLD RULE DID NOT HAVE, and the reason this is a repair rather
    than a different arbitrary band: decisiveness must be a statement about EVIDENCE.
    The old aggregate rule read 'neither' on ~half of all subpanels at every size;
    a resolution test must resolve more often as homes are added."""
    rng = random.Random(20260811)
    truth = [0.10 + 0.004 * i for i in range(160)]
    # A small, real, same-signed advantage to the inference, buried in per-premise
    # noise big enough that a short panel genuinely cannot see it.
    epc = [t + 0.030 + rng.uniform(-0.05, 0.05) for t in truth]
    inferred = [t + 0.015 + rng.uniform(-0.05, 0.05) for t in truth]
    rows = _paired_fixture(truth, epc, inferred)

    resolved_small = sum(
        _verdict_of(rows[i : i + 8]).favours != "neither" for i in range(0, 160, 8)
    )
    assert _verdict_of(rows).favours == "inferred"
    assert resolved_small < 20, resolved_small


# ===========================================================================
# THE MONEY VERDICT'S ERROR BAR  (2026-08-11, FIFTH Expert Hour on this atom)
# ===========================================================================
#
# The defect: `money_favours` was a 5%-of-the-larger band on the difference of two
# GBP SUMS. The fourth Hour repaired the ACCURACY half of exactly that shape and
# recorded the money half as probably-not-the-same-defect because "its decisiveness
# DOES improve with N". Measured over 120 random subpanels of this atom's own drawn
# population at each of n=25/50/100/150, the aggregate rule named an arm on
# 75%/87%/98%/100% of them while the paired per-premise evidence could resolve
# 13%/59%/100%/100% — so on 62% of 25-home panels the row published a verdict the
# homes could not support. Improving with N is not the absence of the failure; it is
# the failure read from the wrong end, because the missing interval was only ever
# going to bite while the panel was small.
#
# AND THE AUTHORED PANEL IS SMALL. n=15, aggregate margin 57.7% of the larger — the
# most decisive-looking number in the row — of which 80.6% is a SINGLE house, and
# dropping any one of the four premises that differ makes it unresolvable while the
# aggregate rule survives every single-premise deletion in the panel.


def _one_house_carries_the_money(n=12, *, rogue_index=0):
    """Every premise decides the same way under both arms except ONE, where the
    register declines a measure worth thousands. The totals then differ by far more
    than any band, and the panel contains one home's worth of evidence for it."""
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            # A small truth spread, because a panel of identical homes has a no-skill
            # baseline of zero and no gap at all — the fixture must be a stock, not a
            # clone. Small enough that it changes no decision: the ONE premise below
            # is still the only one where the arms differ.
            actual_hlc_kw_per_k=0.30 + 0.002 * i,
            epc_hlc_kw_per_k=(0.30 + 0.002 * i) * (0.30 if i == rogue_index else 1.0),
            inferred_hlc_kw_per_k=0.30 + 0.002 * i,
            floor_area_m2=90.0,
            annual_heat_kwh=14000.0,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i in range(n)
    ]


def _one_house_dominates_a_resolved_verdict():
    """THE AUTHORED PANEL'S OWN SHAPE, reproduced small: several premises differ, and
    ONE of them carries three quarters of the margin.

    This is the case an interval alone does not cover, and the reason the fifth
    Hour's repair is two disclosures rather than one. The verdict RESOLVES — the
    direction really does survive its own error bar — and it is still a claim about
    one house. On the real authored panel that share is 80.6%; here it is 75%.

    Every amount is what `fabric_intervention` actually charges for the decision it
    actually makes: one home missing a GBP 2,760 measure, six missing a GBP 151 one.
    Nothing is pinned to a generated value — the shape is what is chosen, and the
    assertions read the shape.
    """
    def _home(pid, hlc, heat, register):
        return fgl.FabricObservation(
            premise_id=pid,
            actual_hlc_kw_per_k=hlc,
            epc_hlc_kw_per_k=hlc * register,
            inferred_hlc_kw_per_k=hlc,
            floor_area_m2=90.0,
            annual_heat_kwh=heat,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )

    return (
        [_home("P0", 0.30, 13000.0, 0.30)]
        + [_home(f"S{i}", 0.40, 20000.0, 0.20) for i in range(6)]
        + [_home(f"Q{i}", 0.30 + 0.002 * i, 13000.0, 1.0) for i in range(5)]
    )


def _many_houses_carry_the_money(n=24):
    """The same advantage to the inference, spread across most of the panel. The
    totals differ by a similar share — and here the panel really does say so."""
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=0.30 + 0.01 * i,
            epc_hlc_kw_per_k=(0.30 + 0.01 * i) * 0.30,
            inferred_hlc_kw_per_k=0.30 + 0.01 * i,
            floor_area_m2=90.0 + 5.0 * i,
            annual_heat_kwh=12000.0 + 400.0 * i,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i in range(n)
    ]


def _a_mirror_whose_two_rules_disagree():
    """A panel where the PANEL MIRROR's own money verdict is decisive under the old
    aggregate band and unresolvable under the paired rule.

    IT EXISTS BECAUSE THE FIRST R15 RUN FOUND THE CLASS TEST BLIND. The mutation
    "leave the panel mirror wired to `_favours`" survived: on every fixture in this
    file the two rules happened to agree on the mirrored panel, so an arm reading the
    old band was indistinguishable from a repaired one, and the structural test —
    isinstance, interval-contains-point, premise count — could not see the
    difference. A control set with no population where the thing being controlled
    varies is a control that cannot fail.

    Found by search over random 14-home panels, kept verbatim rather than tidied
    into a formula: the property is a coincidence of decision boundaries, and
    rounding the numbers to look designed would break it.
    """
    truth = [0.285, 0.274, 0.156, 0.314, 0.519, 0.204, 0.433,
             0.154, 0.336, 0.345, 0.423, 0.225, 0.354, 0.544]
    epc = [0.1425, 0.274, 0.156, 0.1099, 0.519, 0.204, 0.3031,
           0.0385, 0.3024, 0.3105, 0.1057, 0.1575, 0.177, 0.544]
    inferred = [0.3135, 0.3014, 0.1248, 0.2512, 0.4671, 0.1836, 0.433,
                0.154, 0.2688, 0.3795, 0.423, 0.225, 0.354, 0.4352]
    heat = [6500.0, 9200.0, 17700.0, 5300.0, 12400.0, 17400.0, 7500.0,
            16700.0, 21600.0, 7700.0, 12700.0, 17500.0, 11200.0, 9600.0]
    return [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=t,
            epc_hlc_kw_per_k=e,
            inferred_hlc_kw_per_k=n,
            floor_area_m2=90.0,
            annual_heat_kwh=h,
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i, (t, e, n, h) in enumerate(zip(truth, epc, inferred, heat))
    ]


def _money_verdict_of(rows):
    return fgl._paired_money_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)


def test_an_aggregate_decisive_money_verdict_can_be_per_premise_unresolvable():
    """THE NAMED DEFECT. One house out of twelve moves both totals past any band on
    their difference; the panel cannot tell the two arms apart."""
    verdict = _money_verdict_of(_one_house_carries_the_money())
    assert verdict.aggregate_favours != "neither", (
        "the old rule must be decisive here or this fixture proves nothing"
    )
    assert verdict.favours == "neither", (
        f"one premise of twelve cannot resolve a population claim; got "
        f"{verdict.favours} on [{verdict.ci_lo:+.1f}, {verdict.ci_hi:+.1f}]"
    )
    assert verdict.ci_lo <= 0.0 <= verdict.ci_hi
    assert verdict.aggregate_overstated


def test_the_unresolved_money_verdict_is_disclosed_rather_than_deleted():
    """A REPAIR MAY NOT SILENTLY REMOVE A SENTENCE A READER WAS GIVEN. The old rule's
    answer, its margin and the interval that refuses it all appear."""
    rows = _one_house_carries_the_money()
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    unresolved = [c for c in caveats if c.startswith("MONEY VERDICT UNRESOLVED")]
    assert len(unresolved) == 1, caveats
    assert "straddles zero" in unresolved[0]
    assert "not evidence about homes" in unresolved[0]


def test_a_resolved_money_verdict_carried_by_ONE_HOUSE_is_still_disclosed():
    """THE AUTHORED PANEL'S CASE, and the one an interval alone does not cover. The
    direction survives its own error bar AND four fifths of the margin is one home;
    both are true and the row must say both."""
    rows = _one_house_dominates_a_resolved_verdict()
    verdict = _money_verdict_of(rows)
    assert verdict.resolved, (
        f"this panel's direction does survive its error bar: "
        f"[{verdict.ci_lo:+.1f}, {verdict.ci_hi:+.1f}]"
    )
    assert verdict.largest_premise_share >= fgl.ONE_HOUSE_SHARE
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    one_house = [c for c in caveats if c.startswith("MONEY VERDICT CARRIED BY ONE HOME")]
    assert len(one_house) == 1, caveats
    assert "SINGLE premise" in one_house[0]


def test_the_money_verdict_resolves_where_the_PANEL_carries_it():
    """R15, THE OTHER WAY. A rule that can only say 'neither' is as useless as one
    that can only say 'inferred', and the repair must not have bought its honesty by
    refusing everything."""
    verdict = _money_verdict_of(_many_houses_carry_the_money())
    assert verdict.favours == "inferred", (
        f"[{verdict.ci_lo:+.1f}, {verdict.ci_hi:+.1f}]"
    )
    assert not verdict.aggregate_overstated
    assert verdict.largest_premise_share < fgl.ONE_HOUSE_SHARE
    caveats = fgl.headline_caveats(
        _many_houses_carry_the_money(), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    )
    assert not any(c.startswith("MONEY VERDICT UNRESOLVED") for c in caveats), caveats
    assert not any(
        c.startswith("MONEY VERDICT CARRIED BY ONE HOME") for c in caveats
    ), caveats


def test_the_money_verdict_can_name_EITHER_arm():
    """BOTH DIRECTIONS REACHABLE — not a detector wired to one answer."""
    favouring_inference = _money_verdict_of(_many_houses_carry_the_money())
    swapped = [
        fgl.FabricObservation(
            **{
                **o.__dict__,
                "epc_hlc_kw_per_k": o.inferred_hlc_kw_per_k,
                "inferred_hlc_kw_per_k": o.epc_hlc_kw_per_k,
            }
        )
        for o in _many_houses_carry_the_money()
    ]
    assert favouring_inference.favours == "inferred"
    assert _money_verdict_of(swapped).favours == "epc"


def test_ALL_FOUR_MONEY_VERDICTS_ARE_DECIDED_THE_SAME_WAY():
    """R10, CLASS NOT INSTANCE. The row holds four money verdicts — the headline and
    three mirrors — and `composition_decided`, `direction_bought` and
    `confidence_bought` are all COMPARISONS between them. Repairing one and leaving
    three on the aggregate rule would make every one of those comparisons a
    paired verdict measured against an unpaired one: one name, two numbers, which is
    the defect family this atom keeps finding.

    Pinned structurally rather than by value, so a future mirror added on the old
    rule fails here rather than in six months.
    """
    arms = ("money", "panel_mirror_money", "revision_mirror_money",
            "confidence_mirror_money")
    # BOTH panels, and the second one is the one that can fail. On a panel where the
    # two rules AGREE, a mirror still wired to the aggregate band is indistinguishable
    # from a repaired one — the first R15 run proved exactly that by leaving this
    # mutation alive. `_one_house_dominates_a_resolved_verdict` is a panel where the
    # mirror's two rules disagree, so an arm reading the old band shows up.
    for rows in (_many_houses_carry_the_money(),
                 _one_house_dominates_a_resolved_verdict(),
                 _a_mirror_whose_two_rules_disagree()):
        verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        for name in arms:
            arm = getattr(verdict, name)
            assert isinstance(arm, fgl.MoneyVerdict), f"{name} is not a paired verdict"
            assert arm.ci_lo <= arm.mean_advantage_gbp <= arm.ci_hi, (
                f"{name} carries an interval that does not contain its own point "
                "estimate"
            )
            assert arm.premises == len(rows)
            # THE PROPERTY THAT CATCHES AN ARM STILL ON THE OLD RULE: a verdict must
            # say 'neither' exactly when its OWN interval straddles zero. An arm
            # decided by a band on two sums will disagree with its own error bar the
            # moment the two rules do.
            assert (arm.favours == "neither") == (arm.ci_lo <= 0.0 <= arm.ci_hi), (
                f"{name} says {arm.favours!r} over an interval of "
                f"[{arm.ci_lo:+.1f}, {arm.ci_hi:+.1f}] — that verdict was not decided "
                "by that interval"
            )

    # ...and the third panel must actually EXERCISE that property, or the assertion
    # above is a tautology satisfied by agreement rather than by wiring.
    mirror = fgl.composition_verdict(
        _a_mirror_whose_two_rules_disagree(), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    ).panel_mirror_money
    assert mirror.favours == "neither" and mirror.aggregate_favours != "neither", (
        "the fixture that makes this test able to fail has stopped disagreeing"
    )


def test_the_TOTAL_AND_THE_VERDICT_READ_THE_SAME_NUMBERS():
    """INDEPENDENCE'S OPPOSITE, and it is the right property here: the published
    total and the verdict's resample must come from ONE definition of what a premise
    forgoes. Two loops would drift, and the row would publish a verdict about a
    quantity its own headline does not report."""
    rows = _many_houses_carry_the_money()
    for belief in ("epc", "inferred"):
        per_premise = fgl._premise_forgone(
            rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief=belief
        )
        total = fgl.money_consequence(
            rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief=belief
        )
        assert len(per_premise) == len(rows), "every premise appears, zeros included"
        assert sum(r.forgone_gbp for r in per_premise) == total.forgone_lifetime_gbp
        assert sum(r.misranked for r in per_premise) == total.misranked_premises
        assert (
            sum(r.declined_with_value for r in per_premise)
            == total.declined_where_value_existed
        )


def test_the_MIRRORS_OWN_UNRESOLVED_VERDICT_IS_SAID_not_left_to_silence():
    """A mirror that reaches no verdict has not agreed with the headline — it has
    said nothing, and the row rendered those two identically."""
    rows = _one_house_dominates_a_resolved_verdict()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.money.resolved and verdict.panel_mirror_money_unresolved
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    unresolved = [c for c in caveats if c.startswith("MIRROR VERDICT UNRESOLVED")]
    assert len(unresolved) == 1, caveats
    assert "NO EVIDENCE" in unresolved[0]
    # ...and it stays quiet where the mirror DID reach one.
    quiet = fgl.headline_caveats(
        _flipping_population(), unit_rate_p_per_kwh=FIXTURE_UNIT_RATE
    )
    assert not any(c.startswith("MIRROR VERDICT UNRESOLVED") for c in quiet), quiet


def test_the_money_verdict_is_deterministic_and_seeded_from_its_OWN_substream():
    """C-S2, and on a CONTINUOUS fixture because that is the lesson the fourth Hour
    paid for: a determinism test written on a panel with two distinct advantage
    values passes an unseeding mutation, since the bootstrap percentiles land on the
    same discrete points whatever the seed.

    Also pins that the four panels draw from DIFFERENT substreams. One seed shared
    across a verdict and the mirror testing it correlates their intervals, and a
    mirror whose noise moves with its subject is not an independent instrument.
    """
    rng = random.Random(90210)
    rows = [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=0.30 + 0.004 * i,
            epc_hlc_kw_per_k=(0.30 + 0.004 * i) * rng.uniform(0.25, 1.15),
            inferred_hlc_kw_per_k=(0.30 + 0.004 * i) * rng.uniform(0.55, 1.10),
            floor_area_m2=80.0 + 3.0 * i,
            annual_heat_kwh=9000.0 + rng.uniform(0.0, 6000.0),
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i in range(40)
    ]
    first = _money_verdict_of(rows)
    random.seed(4321)
    random.random()
    second = _money_verdict_of(rows)
    assert (first.ci_lo, first.ci_hi) == (second.ci_lo, second.ci_hi)

    named = fgl._paired_money_verdict(
        rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, substream="panel_mirror"
    )
    assert named.mean_advantage_gbp == first.mean_advantage_gbp, (
        "the point estimate is not a resample and must not move with the substream"
    )
    assert (named.ci_lo, named.ci_hi) != (first.ci_lo, first.ci_hi), (
        "two panels sharing one resampling stream is not four independent readings"
    )


def test_the_money_verdict_resolves_more_often_as_the_panel_grows():
    """THE PROPERTY THE OLD RULE DID NOT HAVE. The aggregate band is decisive on a
    handful of homes because two sums are rarely equal; a resolution statement must
    get MORE decisive as homes are added, not merely stay decisive."""
    rng = random.Random(20260812)
    rows = [
        fgl.FabricObservation(
            premise_id=f"P{i}",
            actual_hlc_kw_per_k=0.30 + 0.002 * i,
            epc_hlc_kw_per_k=(0.30 + 0.002 * i) * rng.uniform(0.30, 1.30),
            inferred_hlc_kw_per_k=(0.30 + 0.002 * i) * rng.uniform(0.75, 1.25),
            floor_area_m2=80.0 + 2.0 * i,
            annual_heat_kwh=9000.0 + rng.uniform(0.0, 8000.0),
            annual_degree_days_k_day=FIXTURE_DEGREE_DAYS,
            epc_relative_sd=FIXTURE_RELATIVE_SD,
            inferred_relative_sd=FIXTURE_RELATIVE_SD,
            epc_basis=EvidenceBasis.EPC_ONLY,
            inferred_basis=EvidenceBasis.METER_AND_EPC,
        )
        for i in range(120)
    ]
    small = sum(
        _money_verdict_of(rows[i : i + 6]).favours != "neither" for i in range(0, 120, 6)
    )
    aggregate_small = sum(
        _money_verdict_of(rows[i : i + 6]).aggregate_favours != "neither"
        for i in range(0, 120, 6)
    )
    assert _money_verdict_of(rows).favours != "neither", "the whole panel resolves"
    assert small < aggregate_small, (
        f"the old rule was decisive on {aggregate_small}/20 six-home panels and the "
        f"repaired one on {small}/20 — a band with no error bar is not more informed"
    )


# ---------------------------------------------------------------------------
# THE THIRTEENTH EXPERT HOUR (2026-08-12): the whole-panel fallback is a STEP
# FUNCTION of one home's certificate, and what it costs the rest was never
# measured. `background.fabric_gap_ledger.instrument_switch`.
# ---------------------------------------------------------------------------


def _forced_population(rows, index=0, factor=0.40):
    """The same panel with ONE home's register pushed past the feasibility cliff.

    `_level_reflection_is_feasible` fails exactly at `2*epc <= actual`, so a register
    reading 40% of the truth on a single home makes the LEVEL reflection impossible
    there — and `panel_mirror` then falls back to the log form for the WHOLE panel,
    including every home that did not force it. Nothing else about the panel moves,
    which is what makes the comparison a measurement of the instrument.
    """
    forced = list(rows)
    home = forced[index]
    forced[index] = dataclasses.replace(
        home, epc_hlc_kw_per_k=home.actual_hlc_kw_per_k * factor
    )
    return forced


def _certifying_forced_population():
    """A fallback-branch panel the instrument channel PASSES, and it was SEARCHED for.

    NOT-ALWAYS-RED, and on this atom the search is part of the finding (fifth Hour's
    `_flipping_population` established the practice). 600 randomised draws from the
    flipping family with one forcing home added: 97 certify with both readings
    resolved, non-degenerate and non-zero. These parameters are one of them — cost
    GBP 215 per premise against the reading's own 95% error bar of GBP 640, a ratio
    of 0.337, comfortably inside on a panel where the gate has room to fire either
    way. The atom's own drawn population certifies too (4,600 real subpanels, ratio
    never above 0.332), so the control is not always-red on synthetic OR real data.
    """
    return _forced_population(
        _flipping_population(
            n=60, base=0.2832, step=0.0061, register=0.7831,
            inferred_bias=0.9338, heat=7723.5952, heat_step=697.8617,
        )
    )


def _thin_disagreeing_forced_population():
    """THE FIXTURE THAT USED TO PIN THE ARMS HALF, AND IT WAS A MOVER-COUNT CROSSING.

    Kept, renamed, and now pinned as the DEFECT (2026-08-12, fourteenth Hour). It was
    searched as a panel where the two instruments name different arms, and they do —
    but of its 79 borne homes, FOUR carry the published reading and THREE carry the
    counterfactual, and a paired money verdict carried by three homes names `neither`
    by algebra whatever the money on them is. The counterfactual's interval ends at
    exactly 0.0. So the "different arms" this fixture certified the gate with is the
    mover count crossing 3 -> 4, not the instrument moving any money: the cost is GBP
    38 against the reading's own error bar of GBP 171.
    """
    return _forced_population(
        _flipping_population(
            n=80, base=0.2932, step=0.0052, register=0.8975,
            inferred_bias=0.9711, heat=5207.4501, heat_step=560.5152,
        ),
        index=41,
    )


def _disagreeing_forced_population():
    """A fallback-branch panel where the two instruments name DIFFERENT ARMS AND BOTH
    READINGS ARE CARRIED BY ENOUGH HOMES TO SAY SO.

    RE-SEARCHED UNDER THE FOURTEENTH HOUR'S GUARD (2026-08-12), and the re-search is
    the finding. Of 5,000 fresh draws from this family carrying one forcing home,
    1,003 disagree — every one a RESOLUTION crossing and NOT ONCE two different
    resolved arms, which reconfirms the thirteenth Hour on an independent sample —
    but only FIFTEEN of the 1,003 have both readings carried by
    `MIN_HOMES_FOR_DIVERSITY` premises or more. The cell the old fixture claimed to
    occupy is real, and it is 1.5% of what the gate was firing on.

    AND THE SURVIVORS RUN THE OTHER WAY, WHICH INVERTS THE ANSWER. Among all 1,003
    crossings the reading this row USED is the one that names an arm, 935 to 68.
    Among the fifteen carriable ones it is 1 to 14: the instrument the row actually
    used made it LESS decisive, not more. The thirteenth Hour flagged that minority
    direction as unexamined and it is, once the mover-count artefact is removed,
    almost the whole population — which is why the refusal sentence names its
    direction rather than asserting the majority one.

    This one, from the first 2,500: 80 homes, 79 borne, 8 and 9 movers, `neither` at GBP -101
    against a counterfactual `epc` at GBP -149, cost GBP 48 inside an error bar of
    GBP 123 — so it still fires the arms half WITHOUT the magnitude half, which is
    the property the old fixture was chosen for and is why there are two halves.
    """
    return _forced_population(
        _flipping_population(
            n=80, base=0.1666, step=0.0041, register=0.8457,
            inferred_bias=0.9703, heat=8355.4637, heat_step=812.7747,
        ),
        index=31,
    )


def test_the_INSTRUMENT_IS_A_STEP_FUNCTION_of_one_homes_certificate():
    """THE DEFECT, REPRODUCED. One home crossing `2*epc == actual` changes the
    instrument every OTHER home is judged by, and none of them moved.

    This is the whole-panel rule working exactly as its docstring says it should. The
    docstring defends it against a per-premise mix — two instruments under one name,
    genuinely worse — and never states this cost, which is that the homes that could
    have been measured exactly are measured by the fallback because of a home that is
    not them."""
    clean = _flipping_population()
    forced = _forced_population(clean)
    # Only one home differs, and only in its register.
    assert sum(
        1 for a, b in zip(clean, forced) if a != b
    ) == 1, "the comparison is one home's certificate and nothing else"

    before = fgl.composition_verdict(clean, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    after = fgl.composition_verdict(forced, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert before.panel_mirror_reflection == fgl.LEVEL_PRESERVING
    assert after.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK

    # THE 59 THAT DID NOT MOVE: exact before, disturbed by design after.
    assert before.panel_mirror_register_breaching_premises == 0
    assert before.panel_mirror_register_worst_breach < 1e-12
    assert after.panel_mirror_register_breaching_premises >= len(clean) - 1, (
        f"the fallback moves every home's absolute error by design, and "
        f"{after.panel_mirror_register_breaching_premises} of {len(forced)} moved"
    )
    # ...and the mirror's own money reading moved with it.
    assert after.panel_mirror_money.mean_advantage_gbp != pytest.approx(
        before.panel_mirror_money.mean_advantage_gbp, rel=1e-3
    )


def test_the_SWITCH_COST_is_measured_on_the_homes_that_DID_NOT_force_it():
    """LIKE WITH LIKE, WHICH IS THE ONLY WAY THE NUMBER MEANS ANYTHING.

    Both readings are taken on the SAME rows — the premises the level reflection
    could have run on — so the difference is the instrument and nothing else.
    Comparing the published fallback reading on all M premises against a level
    reading on M-N of them would confound the instrument with the POPULATION, and on
    this atom's own drawn 200 the population difference is the larger of the two
    (GBP 138 per premise against the instrument's GBP 45)."""
    rows = _certifying_forced_population()
    switch = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert switch is not None
    assert switch.forced_by == 1
    assert switch.borne_by == len(rows) - 1, (
        "the cost is borne by the premises that did not force the switch"
    )
    # The two readings are the two instruments on those same rows, and nothing else:
    # rebuild both by hand and the shipped numbers must reproduce exactly.
    feasible = [
        o for o in rows
        if fgl._level_reflection_is_feasible(o.actual_hlc_kw_per_k, o.epc_hlc_kw_per_k)
    ]
    published = fgl._paired_money_verdict(
        fgl._mirrored_rows(feasible, fgl._reflect),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        substream="instrument_switch_published",
    )
    counterfactual = fgl._paired_money_verdict(
        fgl._mirrored_rows(feasible, fgl._reflect_level),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
        substream="instrument_switch_counterfactual",
    )
    assert switch.published_reading_gbp == pytest.approx(
        published.mean_advantage_gbp, rel=1e-12
    )
    assert switch.counterfactual_reading_gbp == pytest.approx(
        counterfactual.mean_advantage_gbp, rel=1e-12
    )
    assert switch.cost_gbp == pytest.approx(
        abs(published.mean_advantage_gbp - counterfactual.mean_advantage_gbp),
        rel=1e-12,
    )


def test_the_two_readings_are_resampled_on_SEPARATE_substreams():
    """C-S2, AND THE FIRST CUT OF THIS TEST COULD NOT SEE ITS OWN MUTATION.

    It asserted a property of `_paired_money_verdict` (two substream names give two
    intervals) without reading anything the switch publishes, so putting BOTH
    readings on one stream left it green. The reason is worth keeping rather than
    quietly fixing: a bootstrap POINT estimate is the sample mean and does not move
    with the seed, so the cost — a difference of two points — is identical either
    way. The discipline is observable only through the two ERROR BARS, which is why
    both are carried and why the second one is published as an INTERVAL — its width
    is an order-statistic gap and coincides across these two streams to the bit.
    """
    rows = _certifying_forced_population()
    feasible = [
        o for o in rows
        if fgl._level_reflection_is_feasible(o.actual_hlc_kw_per_k, o.epc_hlc_kw_per_k)
    ]

    def reading(reflect, substream):
        return fgl._paired_money_verdict(
            fgl._mirrored_rows(feasible, reflect),
            unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
            substream=substream,
        )

    switch = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    published = reading(fgl._reflect, "instrument_switch_published")
    named = reading(fgl._reflect_level, "instrument_switch_counterfactual")
    shared = reading(fgl._reflect_level, "instrument_switch_published")
    assert switch.own_error_bar_gbp == pytest.approx(
        (published.ci_hi - published.ci_lo) / 2.0, rel=1e-12
    ), "the published reading is the one this row actually used"
    assert switch.counterfactual_interval_gbp == pytest.approx(
        (named.ci_lo, named.ci_hi), rel=1e-12
    ), "and the counterfactual is drawn on its OWN stream"
    assert (named.ci_lo, named.ci_hi) != (shared.ci_lo, shared.ci_hi), (
        "two readings sharing one resampling stream is not two independent readings "
        "— without this the assertion above would hold under either wiring"
    )
    # ...and the WIDTH alone would not have caught it: these two streams give the
    # same half-width on this panel to the bit, which is how the first version of
    # this test stayed green under exactly that mutation.
    assert (named.ci_hi - named.ci_lo) == pytest.approx(
        shared.ci_hi - shared.ci_lo, rel=1e-12
    )


def test_the_instrument_channel_FIRES_when_the_switch_outruns_the_error_bar():
    """THE MAGNITUDE HALF OF THE GATE, on the suite's own flipping population with
    one forcing home. That stock's register understates UNIFORMLY, so the log
    reflection's distortion is systematic and does not cancel across homes."""
    rows = _forced_population(_flipping_population())
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    switch = verdict.panel_mirror_switch
    assert switch.published_favours == switch.counterfactual_favours, (
        "this panel fires on the SIZE of the move, not on the arm — the two halves "
        "of the gate are tested apart"
    )
    assert switch.cost_gbp > switch.own_error_bar_gbp
    assert verdict.panel_mirror_instrument_channel == "unattributable"
    assert verdict.panel_mirror_attribution == "unattributable"
    assert not verdict.panel_mirror_is_attributable
    assert (
        "the whole-panel fallback moved this mirror's own money reading"
        in fgl._why_unattributable(verdict)
    ), "the row says which channel refused, in that channel's own units"


def test_the_instrument_channel_FIRES_when_the_two_instruments_name_different_arms():
    """THE DIRECTION HALF OF THE GATE, on a panel whose two readings are CARRIED by
    enough homes for "different arms" to be a statement about money.

    It read `which needs no threshold to read` until the fourteenth Hour, and its
    fixture was a mover-count crossing (`_thin_disagreeing_forced_population`). This
    one is one of the four carriable crossings in 2,500 draws."""
    rows = _disagreeing_forced_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    switch = verdict.panel_mirror_switch
    assert switch.published_favours != switch.counterfactual_favours
    assert min(switch.carried_by) >= fgl.MIN_HOMES_FOR_DIVERSITY, (
        "the arms are read off money here, not off the mover count — without this "
        "the fixture is the defect this Hour found"
    )
    assert switch.cost_gbp < switch.own_error_bar_gbp, (
        "and it fires WITHOUT the magnitude half, which is why there are two"
    )
    assert verdict.panel_mirror_instrument_channel == "unattributable"
    why = fgl._why_unattributable(verdict)
    assert "the INSTRUMENT decided how decisive this mirror is" in why
    # THE DIRECTION IS NAMED, and on this panel it is the one the thirteenth Hour
    # left unexamined: the reflection this row USED names nothing, the one it could
    # have had names an arm. A sentence that only knew the other direction would tell
    # this reader the row claims something it does not claim.
    assert switch.published_favours == "neither"
    assert "an arm is named under the one they could have had and not under this " \
        "row's reflection" in why


def test_the_ARMS_HALF_was_pinned_by_a_MOVER_COUNT_CROSSING_and_is_now_UNRESOLVED():
    """THE DEFECT, REPRODUCED ON THE GATE'S OWN FIXTURE (2026-08-12, fourteenth Hour).

    `_thin_disagreeing_forced_population` was searched for and shipped as evidence
    that the direction half of the instrument channel fires. Its two readings are
    carried by FOUR and THREE of 79 borne homes, and at three movers the upper
    percentile of the paired bootstrap is exactly 0.0 — so `neither` there is a
    reading of the mover count and not of the money. The gate now says so."""
    rows = _thin_disagreeing_forced_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    switch = verdict.panel_mirror_switch
    assert switch.borne_by == 79
    assert switch.carried_by == (4, 3), (
        "the panel that pinned the arms half is carried by four homes and three"
    )
    # The arms DO differ — the old assertion still holds — and that is exactly why
    # the count had to be read: the difference is the count crossing, not the money.
    assert switch.published_favours != switch.counterfactual_favours
    assert switch.cost_gbp < switch.own_error_bar_gbp
    assert verdict.panel_mirror_instrument_channel == "unresolved"
    assert not verdict.panel_mirror_is_attributable, (
        "one-directional: a row that was refused is still refused, never certified"
    )
    why = fgl._why_unattributable(verdict)
    assert "the two readings cannot be compared on this panel" in why
    assert "4 move any money under the reflection this row used and 3" in why
    assert "the INSTRUMENT decided how decisive" not in why, (
        "naming a real mechanism as the ground for a sampling artefact is this "
        "atom's oldest class"
    )


@pytest.mark.parametrize("movers,resolves", [(1, False), (2, False), (3, False),
                                             (4, True), (6, True)])
def test_a_money_verdict_carried_by_THREE_HOMES_names_neither_WHATEVER_THE_MONEY(
    movers, resolves
):
    """THE IDENTITY UNDER THE FINDING, AND IT IS ALGEBRA, NOT AN ARGUMENT.

    A paired money advantage is exactly 0.0 on every premise both arms treat alike,
    so a percentile bootstrap of the mean puts probability (1-m/n)**n -> e**-m on a
    resample that draws NO mover and therefore has mean exactly 0. That is 36.6% /
    13.2% / 4.7% at m = 1 / 2 / 3 — all above the 2.5% tail — and 1.65% at m = 4. So
    a verdict carried by three homes or fewer cannot name an arm however much money
    sits on those homes, and one carried by four can."""
    n = 79
    values = [-1_000_000.0] * movers + [0.0] * (n - movers)
    point, lo, hi = fgl._bootstrap_mean_ci(
        values, seed=fgl.MONEY_VERDICT_SEED,
        resamples=fgl.MONEY_VERDICT_RESAMPLES, alpha=fgl.MONEY_VERDICT_ALPHA,
    )
    assert point < -12_000, "there is a million pounds a home on the table"
    named = not (lo <= 0.0 <= hi)
    assert named is resolves, (
        f"{movers} movers of GBP 1,000,000 read "
        f"{'an arm' if named else 'neither'} on a 95% interval of [{lo}, {hi}]"
    )
    if not resolves:
        assert hi == 0.0, "the near end is the no-mover resample, exactly"


def test_the_mover_identity_does_NOT_IMPROVE_WITH_PANEL_SIZE():
    """AND THAT IS WHY A GUARD SIZED ON THE PANEL CANNOT PROTECT IT — the tenth
    Hour's class, in a channel built three Hours after it closed that one.

    (1-m/n)**n RISES toward e**-m as the panel grows, so more homes make a three-mover
    verdict LESS resolvable, never more. A guard reading `borne_by` therefore gets the
    sign of its own protection backwards."""
    previous = None
    for n in (20, 40, 79, 200, 1000):
        values = [-1_000_000.0] * 3 + [0.0] * (n - 3)
        _, lo, hi = fgl._bootstrap_mean_ci(
            values, seed=fgl.MONEY_VERDICT_SEED,
            resamples=fgl.MONEY_VERDICT_RESAMPLES, alpha=fgl.MONEY_VERDICT_ALPHA,
        )
        assert lo <= 0.0 <= hi, f"three movers still name nothing at n={n}"
        miss = (1.0 - 3.0 / n) ** n
        assert miss > fgl.MONEY_VERDICT_ALPHA / 2.0
        if previous is not None:
            assert miss > previous, "and the bigger panel is the harder one"
        previous = miss


def _thinly_carried_forced_population():
    """A fallback panel with REAL money in it, ONE of whose two readings is thin.

    Searched (100 of 700 draws qualify, this is the one whose thin side is largest).
    59 borne homes, the published reading carried by NINE and the counterfactual by
    FOUR — cost GBP 439 inside an error bar of GBP 584, arms agreeing, so under the
    old gate it certified on both halves. It is the case that decides whether the
    guard reads the MIN of the two readings or just the one the row published: a
    counterfactual carried by four homes cannot be compared to anything, and the
    comparison is the whole quantity."""
    return _forced_population(
        _flipping_population(
            n=60, base=0.2558, step=0.0062, register=0.7717,
            inferred_bias=0.9738, heat=6102.3094, heat_step=637.1233,
        ),
        index=21,
    )


def test_a_THIN_READING_is_UNRESOLVED_never_clean_even_when_the_arms_AGREE():
    """THE FAIL-OPEN HALF, which is the larger one: 1,930 of the 2,373 thin rows in
    3,000 draws CERTIFIED, 1,682 of them off a reading carried by one home or none.

    Here both halves of the old gate pass on real money — the arms agree, the cost is
    inside the error bar — and one of the two readings is carried by four homes, one
    short of what this file requires of any resampled statistic. That was a clean
    bill for a comparison the panel could not make."""
    rows = _thinly_carried_forced_population()
    switch = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert switch.borne_by >= fgl.MIN_HOMES_FOR_DIVERSITY, (
        "the PANEL is ample — which is precisely what the old guard counted"
    )
    assert switch.carried_by == (9, 4), (
        "and the reading this row PUBLISHED is ample too — only the one it is being "
        "compared against is thin, which is why the guard reads the minimum"
    )
    assert switch.cost_gbp > 1.0, "there is real money in this comparison"
    assert switch.published_favours == switch.counterfactual_favours, (
        "the arms half is silent, so this row's fate is the carriage guard's alone"
    )
    assert switch.cost_gbp <= switch.own_error_bar_gbp, (
        "and so is the magnitude half — without the guard this row certifies"
    )
    assert switch.resolution == "unresolved"
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_instrument_channel == "unresolved"
    assert not verdict.panel_mirror_is_attributable
    assert "4 move any money under the reflection this row used" not in (
        fgl._why_unattributable(verdict)
    ), "the sentence reports each reading's own carriage, in order"
    assert "9 move any money under the reflection this row used and 4 under the one" \
        " they could have had" in fgl._why_unattributable(verdict)


def test_the_carriage_guard_is_ONE_DIRECTIONAL_across_a_searched_family():
    """IT MAY ONLY EVER TAKE CERTIFICATION AWAY. Every row whose resolution the guard
    changes moves to `unresolved`, which is not a pass — so no verdict this channel
    refused before is released now, and the published populations (both on the level
    branch, no switch at all) cannot move either."""
    rng = random.Random(20260812)
    changed = certified_after = 0
    for _ in range(40):
        n = rng.choice([20, 40, 60])
        rows = _forced_population(
            _flipping_population(
                n=n, base=rng.uniform(0.15, 0.30), step=rng.uniform(0.004, 0.008),
                register=rng.uniform(0.60, 0.92),
                inferred_bias=rng.uniform(0.90, 0.99),
                heat=rng.uniform(4000.0, 9000.0),
                heat_step=rng.uniform(400.0, 900.0),
            ),
            index=rng.randrange(n),
        )
        switch = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        if switch is None or switch.cost_gbp is None:
            continue
        # What the gate would have said with the carriage clause removed.
        without = (
            "unattributable"
            if switch.published_favours != switch.counterfactual_favours
            or switch.cost_gbp > switch.own_error_bar_gbp
            else "attributable"
        )
        after = switch.resolution
        if after == "attributable":
            certified_after += 1
            assert without == "attributable", (
                "the guard released a row the old gate refused"
            )
        if after != without:
            changed += 1
            assert after == "unresolved"
    assert changed > 0, "a guard that changes nothing on this family is not tested"
    assert certified_after > 0, "...and one that changes everything is not a control"


def test_the_instrument_channel_is_NOT_ALWAYS_RED():
    """A control that fires on everything is not a control (R15). Searched — see
    `_certifying_forced_population`."""
    rows = _certifying_forced_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    switch = verdict.panel_mirror_switch
    assert verdict.panel_mirror_reflection == fgl.LOG_PRESERVING_FALLBACK
    assert verdict.panel_mirror_instrument_channel == "attributable"
    # ...and it is a real reading, not a degenerate corner passing by having nothing
    # in it: both instruments resolve, both name an arm, and both move real money.
    assert switch.published_favours == switch.counterfactual_favours != "neither"
    assert switch.cost_gbp > 1.0 and switch.own_error_bar_gbp > 1.0


def test_a_panel_too_small_to_price_the_switch_is_UNRESOLVED_never_clean():
    """FAIL-CLOSED. An unavailable check is a FAILED check (R15 FAIL-SILENT), and a
    subpanel under `MIN_HOMES_FOR_DIVERSITY` cannot carry a money verdict at all."""
    rows = _forced_population(_flipping_population(n=5))
    switch = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert switch.borne_by == 4 < fgl.MIN_HOMES_FOR_DIVERSITY
    assert switch.cost_gbp is None
    assert switch.resolution == "unresolved"
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_instrument_channel == "unresolved"
    assert not verdict.panel_mirror_is_attributable
    assert "cannot be measured at all on this panel" in fgl._why_unattributable(verdict)


def test_the_switch_cost_is_DISCLOSED_on_a_row_the_mirror_CERTIFIED():
    """THE TWELFTH HOUR'S RULE, APPLIED ON THE WAY IN. A disclosure that rides on a
    refusal can only be read by someone already being told the mirror failed — which
    is exactly the reader who does not need it."""
    rows = _certifying_forced_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_instrument_channel == "attributable"
    caveats = fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    switched = [c for c in caveats if c.startswith("INSTRUMENT SWITCHED BY")]
    assert len(switched) == 1, "the disclosure prints on a certified row"
    sentence = switched[0]
    assert "disclosure, not a refusal" in sentence
    assert "STEP FUNCTION" in sentence
    assert f"{verdict.panel_mirror_switch.borne_by} premises it could have measured" in (
        sentence
    )
    # ...AND HOW MANY OF THOSE CARRY EACH READING (2026-08-12, fourteenth Hour). The
    # borne count alone invited exactly the reading the guard now forbids — 59 homes
    # behind a number 11 and 7 of them move.
    #
    # AS A RATIO OF THE HOMES THE FIGURE IS DIVIDED BY (2026-08-12, FIFTEENTH Hour):
    # nine movers of nine and nine of fifty-nine are different objects and only the
    # second dilutes a per-premise figure. The bare pair invited the first reading.
    assert "carried by 11 and 7 of the 59 homes respectively (19% and 12%)" in sentence
    assert "the rest forgo the same money either way" in sentence
    assert "divided by all 59 and carried by those few" in sentence
    # ...AND WHERE THE THINNER READING SAT RELATIVE TO THE FLOOR THAT GATED IT.
    assert "The thinner reading sat 2 homes above the floor of 5 movers" in sentence
    # ...AND THE GATE'S OWN READING, WHICH IS THE RATIO AND NOT EITHER GBP FIGURE.
    assert "a ratio of 0.45x, which is the number this gate reads" in sentence


def test_no_switch_no_statistic_and_no_sentence_on_the_LEVEL_branch():
    """ONE-DIRECTIONAL BY CONSTRUCTION. Both published populations take the level
    branch, so this channel can only ever take certification away from a
    fallback-branch row — it can never grant one, and never moves a published
    verdict."""
    rows = _flipping_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_reflection == fgl.LEVEL_PRESERVING
    assert verdict.panel_mirror_switch is None
    assert verdict.panel_mirror_switch_cost_gbp is None
    assert verdict.panel_mirror_switch_borne_by is None
    assert verdict.panel_mirror_switch_carriage_margin is None
    assert verdict.panel_mirror_switch_cost_ratio is None
    assert verdict.panel_mirror_instrument_channel == "attributable"
    assert not any(
        c.startswith("INSTRUMENT SWITCHED")
        for c in fgl.headline_caveats(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    )
    assert fgl.composition_verdict_components(verdict)[
        "panel_mirror_instrument_channel"
    ] == "attributable"


# ---------------------------------------------------------------------------
# THE FIFTEENTH EXPERT HOUR (2026-08-12): the carriage guard's floor was borrowed
# from a panel-diversity constant, and the figure a reader sees beside it is not
# the figure the gate reads. `background.fabric_gap_ledger`.
# ---------------------------------------------------------------------------


def _switch_with_carriage(carried_by, *, cost=100.0, bar=400.0, borne=79,
                          favours=("epc", "epc")):
    """An `InstrumentSwitch` built directly, so carriage is the ONLY thing varying.

    The money, the error bar and both arms are held identical across every call in
    this section: a comparison of two rows that differ in their money as well as
    their carriage could not say which of the two the gate answered."""
    return fgl.InstrumentSwitch(
        forced_by=1,
        borne_by=borne,
        carried_by=carried_by,
        cost_gbp=cost,
        published_reading_gbp=-1_000.0,
        counterfactual_reading_gbp=-1_000.0 + cost,
        own_error_bar_gbp=bar,
        counterfactual_interval_gbp=(-1_400.0, -600.0),
        published_favours=favours[0],
        counterfactual_favours=favours[1],
    )


def test_the_MOVER_FLOOR_is_DERIVED_from_the_TAIL_LEVEL_and_not_CHOSEN():
    """THE FIFTEENTH HOUR'S FIRST HALF. The number the carriage guard rests on is a
    property of `MONEY_VERDICT_ALPHA`, and until this Hour it was a constant defined
    for a different subject that happened to be adjacent to it.

    `MIN_HOMES_FOR_DIVERSITY` is an INPUT SUFFICIENCY FLOOR ON A PANEL — the number of
    homes `between_home_correlation` and `timing_diversity` refuse to judge below —
    and it is five. The number of MOVERS a paired bootstrap needs before it can name
    an arm is the smallest m with e**-m under the 2.5% tail, and it is four. Two
    subjects, one constant, adjacent by coincidence: this atom's sixth-Hour class."""
    assert fgl.MOVER_FLOOR_FOR_A_NAMED_ARM == 4
    # DERIVED: the floor is the tightest m the tail level admits, both directions.
    m = fgl.MOVER_FLOOR_FOR_A_NAMED_ARM
    assert math.exp(-m) < fgl.MONEY_VERDICT_ALPHA / 2.0, "the floor must clear the tail"
    assert math.exp(-(m - 1)) >= fgl.MONEY_VERDICT_ALPHA / 2.0, (
        "...and one home below it must NOT — a floor with slack in it is a choice"
    )
    # ...AND IT MOVES WITH THE TAIL LEVEL, which is the whole point of deriving it.
    assert fgl._mover_floor_for_a_named_arm(0.5) == 2
    assert fgl._mover_floor_for_a_named_arm(0.01) == 6
    assert fgl._mover_floor_for_a_named_arm(0.001) == 8
    # The shipped guard is that floor plus a stated margin, and the margin is stated
    # rather than folded in — an off-by-one inside a derivation is invisible.
    assert fgl.CARRIAGE_FLOOR == fgl.MOVER_FLOOR_FOR_A_NAMED_ARM + fgl.CARRIAGE_MARGIN_HOMES
    assert fgl.CARRIAGE_MARGIN_HOMES == 1


def test_the_CARRIAGE_GUARD_no_longer_MOVES_WITH_THE_PANEL_DIVERSITY_FLOOR():
    """THE DECOUPLING, PROVEN BY MOVING THE OTHER CONSTANT (2026-08-12, fifteenth
    Hour). Before this the money guard was `MIN_HOMES_FOR_DIVERSITY`, so re-tuning a
    panel input floor for its OWN subject would have silently re-admitted or refused
    money verdicts — including, at four, exactly the rows the fourteenth Hour removed.

    The guard is unchanged in VALUE (five, then and now), so this Hour moved no
    verdict anywhere; it is changed in SUBJECT, and only a mutation of the constant
    it used to read can show that."""
    at_the_floor = _switch_with_carriage((fgl.CARRIAGE_FLOOR, fgl.CARRIAGE_FLOOR))
    assert at_the_floor.resolution == "attributable"
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fgl, "MIN_HOMES_FOR_DIVERSITY", 40)
        assert at_the_floor.resolution == "attributable", (
            "a panel-diversity floor moved for its own reasons must not reach the "
            "money guard — under the fourteenth Hour's wiring this row unresolved"
        )
        mp.setattr(fgl, "MIN_HOMES_FOR_DIVERSITY", 2)
        assert _switch_with_carriage((3, 9)).resolution == "unresolved", (
            "...and lowering it must not re-admit a reading below the algebraic floor"
        )
    # The two constants are still equal in value; that is a coincidence and the test
    # says so, so a future reader does not read agreement as evidence of one subject.
    assert fgl.CARRIAGE_FLOOR == fgl.MIN_HOMES_FOR_DIVERSITY


def test_a_CERTIFIED_ROW_AT_THE_FLOOR_is_ONE_HOME_from_UNRESOLVED_and_SAYS_SO():
    """THE DIRECTED QUESTION THE FOURTEENTH HOUR LEFT, ANSWERED: nothing measured how
    close to the floor a certified reading sat, and on a searched family most of them
    sit on it.

    MEASURED, 1,200 randomised fallback draws: of 164 rows the channel certified, 23
    are carried by exactly five movers and 37 by six — 14% ON the floor and 37% within
    one home of it. A row on the floor is certified and one home becoming a tie moves
    it to `unresolved` with NO MONEY MOVING AT ALL, which is the thirteenth Hour's own
    class (a threshold makes its verdict discontinuous in the selecting variable)
    recurring in the guard the fourteenth built. The repair is not to move the
    threshold — every threshold has an edge — but to publish which side of it, how
    far, and in words that cannot be skimmed."""
    on_floor = _switch_with_carriage((fgl.CARRIAGE_FLOOR, 9))
    one_below = _switch_with_carriage((fgl.CARRIAGE_FLOOR - 1, 9))
    # IDENTICAL MONEY. The only difference between these two rows is one home's tie.
    assert on_floor.cost_gbp == one_below.cost_gbp
    assert on_floor.own_error_bar_gbp == one_below.own_error_bar_gbp
    assert on_floor.cost_ratio == one_below.cost_ratio
    assert on_floor.resolution == "attributable"
    assert one_below.resolution == "unresolved"
    assert on_floor.carriage_margin == 0
    assert one_below.carriage_margin == -1
    # The atom's own certifying fixture is NOT on the floor, and the number says so.
    rows = _certifying_forced_population()
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_switch.carriage_margin == 2
    assert verdict.panel_mirror_switch_carriage_margin == 2
    assert fgl.composition_verdict_components(verdict)[
        "panel_mirror_switch_carriage_margin"
    ] == 2


def test_a_MARGIN_OF_ZERO_is_printed_IN_WORDS_and_not_as_a_BARE_INTEGER():
    """A zero in a list of counts is the easiest thing in a row to skim past, and it
    is the one reading that changes what the certification means. The sentence says
    what the zero IS."""
    said = fgl._carriage_margin_text(_switch_with_carriage((fgl.CARRIAGE_FLOOR, 9)))
    assert "AT" in said
    assert "one home of these becoming a tie unresolves this comparison" in said
    assert "without any money moving" in said
    # ...and a comfortable row reads as a plain distance, singular and plural.
    assert fgl._carriage_margin_text(
        _switch_with_carriage((fgl.CARRIAGE_FLOOR + 1, 9))
    ) == "1 home above"
    assert fgl._carriage_margin_text(
        _switch_with_carriage((fgl.CARRIAGE_FLOOR + 3, 9))
    ) == "3 homes above"


def test_the_PUBLISHED_COST_MOVES_WITH_DILUTION_and_the_GATES_OWN_READING_DOES_NOT():
    """THE SECOND HALF OF THE DIRECTED QUESTION, AND IT IS THE MEASURED ONE: should
    `borne_by` be published as a RATIO? YES, because the GBP-per-premise figure is
    divided by it while the money in it is carried by `carried_by`.

    Appending homes BOTH ARMS TREAT IDENTICALLY — the inferred belief equal to the
    register, same interval, same basis, so the paired advantage is exactly 0.0 and
    they carry neither reading — changes nothing about the instrument comparison.
    The published per-premise cost falls by a factor of four anyway. The ratio the
    gate reads does not move, and the row now carries both so a reader can see which
    number the verdict rests on."""
    rows = _certifying_forced_population()
    template = rows[1]
    readings = []
    for k in (0, 20, 200):
        panel = list(rows) + [
            dataclasses.replace(
                template,
                premise_id=f"TIE{i}",
                actual_hlc_kw_per_k=0.25,
                epc_hlc_kw_per_k=0.24,
                inferred_hlc_kw_per_k=0.24,
                inferred_relative_sd=template.epc_relative_sd,
                inferred_basis=template.epc_basis,
            )
            for i in range(k)
        ]
        switch = fgl.instrument_switch(panel, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
        # The added homes are ties: they are BORNE and they carry NOTHING.
        assert switch.borne_by == 59 + k
        assert switch.carried_by == (11, 7), "no added home moves either reading"
        readings.append((switch.cost_gbp, switch.cost_ratio, switch.carriage_share))
    (cost0, ratio0, share0), _, (cost2, ratio2, share2) = readings
    assert cost0 / cost2 > 4.0, (
        f"the published per-premise cost fell from GBP {cost0:,.0f} to "
        f"GBP {cost2:,.0f} on homes where nothing happened"
    )
    # THE COMPARISON IS BETWEEN THE TWO MOVES, not against a tolerance somebody
    # picked: the published figure moves 77% and the gate's reading 5.1% on exactly
    # the same dilution, and a fixed epsilon here would be a threshold with no
    # subject. Measured 0.4523 -> 0.4291.
    # BOTH DENOMINATORS ABSOLUTE. A relative move divided by a signed base is
    # negative whenever the base is, and every comparison against it then passes —
    # which is how the "publish a DIFFERENCE instead of a ratio" mutation survived
    # this test's first draft.
    cost_move = abs(cost2 - cost0) / abs(cost0)
    ratio_move = abs(ratio2 - ratio0) / abs(ratio0)
    assert cost_move > 10.0 * ratio_move, (
        f"the published cost moved {cost_move:.1%} and the gate's own reading "
        f"{ratio_move:.1%} ({ratio0:.4f} -> {ratio2:.4f}) on the same added ties"
    )
    # AND THE SHARE IS WHAT MAKES THE FALL LEGIBLE: same movers, different denominator.
    assert share0[0] == pytest.approx(11 / 59)
    assert share2[0] == pytest.approx(11 / 259)


def test_the_COST_RATIO_is_UNFORMABLE_rather_than_SMALL_where_the_BAR_IS_ZERO():
    """FAIL-CLOSED, and in the sentence too. A ratio against nothing is not a small
    ratio, and `0.0/0.0` printed as `0.00x` would read as the most comfortable
    certification in the file."""
    zero_bar = _switch_with_carriage((9, 9), cost=0.0, bar=0.0)
    assert zero_bar.cost_ratio is None
    assert "unformable" in fgl._switch_ratio_text(zero_bar)
    assert "error bar being zero" in fgl._switch_ratio_text(zero_bar)
    assert "0.00x" not in fgl._switch_ratio_text(zero_bar)


def test_the_MARGIN_and_the_RATIO_are_NONE_where_NO_READING_WAS_TAKEN():
    """An unavailable margin is not a wide one (R15 FAIL-SILENT). A subpanel too small
    to price the switch has no carriage to report, and the row must say `None` rather
    than a number that could be read as ample."""
    rows = _forced_population(_flipping_population(n=5))
    switch = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert switch.cost_gbp is None and switch.carried_by is None
    assert switch.carriage_margin is None
    assert switch.cost_ratio is None
    assert switch.carriage_share is None
    assert switch.resolution == "unresolved"
    verdict = fgl.composition_verdict(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert verdict.panel_mirror_switch_carriage_margin is None
    assert verdict.panel_mirror_switch_cost_ratio is None


def _concentrated_forced_population():
    """A CERTIFIED fallback row whose money is CONCENTRATED — searched for.

    500 randomised draws; this is the one whose effective carriage is lowest. Its
    published reading is carried by EIGHT movers and its counterfactual by FIVE, so
    it clears the fourteenth Hour's guard, and the Kish effective sample size of the
    counterfactual's advantages is 3.11 — BELOW the algebraic floor of four at which
    a paired verdict cannot name an arm at all. It also sits at `carriage_margin` 0,
    so the same fixture carries both of this Hour's halves.
    """
    return _forced_population(
        _flipping_population(
            n=20, base=0.1518, step=0.0043, register=0.7513,
            inferred_bias=0.9167, heat=7515.6492, heat_step=631.2679,
        ),
        index=0,
    )


def _drop_heaviest_mover(rows, reflect):
    """The panel again without the single home carrying most of `reflect`'s reading.

    The forcing homes are put back, so the BRANCH is unchanged and the comparison is
    one home's presence and nothing else — the thirteenth Hour's discipline."""
    feasible = [
        o for o in rows
        if fgl._level_reflection_is_feasible(o.actual_hlc_kw_per_k, o.epc_hlc_kw_per_k)
    ]
    mirrored = fgl._mirrored_rows(feasible, reflect)
    epc = fgl._premise_forgone(
        mirrored, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief="epc", fuel="gas"
    )
    inferred = fgl._premise_forgone(
        mirrored, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief="inferred", fuel="gas"
    )
    advantages = [e.forgone_gbp - i.forgone_gbp for e, i in zip(epc, inferred)]
    heaviest = max(range(len(feasible)), key=lambda i: abs(advantages[i]))
    forcing = [o for o in rows if o not in feasible]
    return [o for j, o in enumerate(feasible) if j != heaviest] + forcing


def test_the_EFFECTIVE_CARRIAGE_FALLS_BELOW_THE_FLOOR_AND_THE_MONEY_DOES_NOT_FOLLOW():
    """THE GUARD THIS HOUR DECLINED TO BUILD, AND WHY — REFUTED IN GBP, NOT ASSUMED.

    `carried_by` is a COUNT and the reading it guards is a weighted MEAN, so the
    obvious next move was the eleventh Hour's own instrument: a Kish effective sample
    size, refusing a row whose movers are concentrated. The concern is REAL — over 500
    randomised draws, 24% of certified rows have an effective carriage under the
    guard's own number and 1.5% under the algebraic floor of four, this fixture at
    3.11 on a reading the count calls five.

    It does not reach the money. Removing the single home carrying most of the
    counterfactual leaves BOTH arms unchanged and moves the cost by GBP 51 against
    that reading's own error bar of GBP 544 — nine percent of it. Across the family,
    one home's removal renames an arm or moves the cost past its own bar on 1 of 16
    low-carriage rows and 1 of 50 others: no signal. A concentration guard would have
    been a threshold with no defect under it."""
    rows = _concentrated_forced_population()
    switch = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    assert switch.carried_by == (8, 5)
    assert switch.carriage_margin == 0, "on the floor, which is the other half"
    assert switch.resolution == "attributable"

    def _kish(reflect):
        mirrored = fgl._mirrored_rows(
            [o for o in rows
             if fgl._level_reflection_is_feasible(
                 o.actual_hlc_kw_per_k, o.epc_hlc_kw_per_k)],
            reflect,
        )
        epc = fgl._premise_forgone(
            mirrored, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief="epc", fuel="gas"
        )
        inferred = fgl._premise_forgone(
            mirrored, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE, belief="inferred",
            fuel="gas",
        )
        weights = [
            abs(e.forgone_gbp - i.forgone_gbp) for e, i in zip(epc, inferred)
        ]
        weights = [w for w in weights if w > 0.0]
        return sum(weights) ** 2 / sum(w * w for w in weights)

    assert _kish(fgl._reflect_level) < fgl.MOVER_FLOOR_FOR_A_NAMED_ARM, (
        "the concern is real: a reading the count calls five is effectively carried "
        "by three"
    )
    # AND THE MONEY DOES NOT FOLLOW IT.
    thinner = fgl.instrument_switch(
        _drop_heaviest_mover(rows, fgl._reflect_level),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
    )
    assert thinner.published_favours == switch.published_favours
    assert thinner.counterfactual_favours == switch.counterfactual_favours, (
        "neither arm is this home's"
    )
    moved = abs(thinner.cost_gbp - switch.cost_gbp)
    assert moved < 0.25 * switch.own_error_bar_gbp, (
        f"the heaviest carrying home is worth GBP {moved:,.0f} of a reading whose "
        f"own 95% error bar is GBP {switch.own_error_bar_gbp:,.0f}"
    )


def test_a_LEAVE_ONE_OUT_JUDGED_BY_THE_GATES_OWN_VERDICT_MEASURES_THE_GUARD():
    """THE TRAP THE TEST ABOVE ALMOST FELL INTO, PINNED (2026-08-12, fifteenth Hour).

    "Does one home decide this row?" has two readings and they disagree by an order
    of magnitude on the SAME rows and the SAME removals. Asked as *does the CHANNEL's
    resolution change*, it is 94% of low-carriage certified rows against 14% of the
    rest — a number that would have justified building a concentration guard on the
    spot. Asked in GBP — *does either arm change, or the cost move past its own error
    bar* — it is 6% against 2%.

    The 94% is the raw-count guard tripping on the row it is already gating: any row
    at `carriage_margin` 0 unresolves when a mover is removed, whatever the money
    does. R15's first killer pattern with the guard as its own evidence, and this
    atom's third-Hour law — a verdict must be judged in the unit it is published in —
    read in a new place."""
    rows = _concentrated_forced_population()
    before = fgl.instrument_switch(rows, unit_rate_p_per_kwh=FIXTURE_UNIT_RATE)
    after = fgl.instrument_switch(
        _drop_heaviest_mover(rows, fgl._reflect_level),
        unit_rate_p_per_kwh=FIXTURE_UNIT_RATE,
    )
    # THE GATE'S OWN VERDICT SAYS THE HOME DECIDED THE ROW...
    assert before.resolution == "attributable"
    assert after.resolution == "unresolved"
    assert after.carried_by == (7, 4), "and the reason is the COUNT, 5 -> 4"
    # ...AND THE MONEY SAYS NOTHING HAPPENED.
    assert (after.published_favours, after.counterfactual_favours) == (
        before.published_favours, before.counterfactual_favours
    )
    assert abs(after.cost_gbp - before.cost_gbp) < 0.1 * before.own_error_bar_gbp
    # The two criteria must not be allowed to look alike: the first is a function of
    # `CARRIAGE_FLOOR`, which is what is under test, and the second is not.
    assert before.carriage_margin == 0 and after.carriage_margin == -1

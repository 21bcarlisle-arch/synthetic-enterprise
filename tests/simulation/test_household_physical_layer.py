"""Controls for the physical/commercial layer cut (W2_31).

Each test names the defect it exists to catch. The defects are all live shapes
this project has paid for before, not hypotheticals:

  * the MERGE -- a physical attribute quietly reading a commercial one, so a
    household that was away and a household that could not afford it produce the
    same record with nothing to tell them apart;
  * the SILENT RE-MERGE -- a new attribute landing on `Household` with no layer,
    which is how the boundary would rot without anything going red;
  * the PICKED COEFFICIENT -- a correlation strength invented to fill a slot,
    which reads as established within a week;
  * the WRONG MARGINAL -- headcount drawn from bedrooms rather than from the
    census, which is the state this atom found and fixed;
  * the ASSUMED CORRELATION -- a between-layer association declared absent that
    the draw carries, or carried with nobody declaring it (build era -> income
    stress was exactly that until 2026-09-30).
"""

from __future__ import annotations

import dataclasses
import datetime as dt

import pytest

from simulation.household import IncomeStress
from simulation.household_physical_layer import (
    LAYER_CORRELATIONS,
    LAYER_OF,
    ComfortAttribution,
    Layer,
    LayerCorrelation,
    attribute_lost_comfort,
    measure_layer_associations,
    occupancy_band_for,
    people_count_for,
    physical_layer_for,
    unclassified_household_fields,
)
from simulation.household_segments import OCCUPANCY_POPULATION_SHARE
from simulation.population_draw import draw_population
from simulation.premise_trace import ComfortConstraint, behaviour_profile_for

# ONS Census 2021 TS017, England -- the same anchor `household_segments` cites for
# OCCUPANCY_POPULATION_SHARE, restated here as the target the draw must hit.
_CENSUS_MEAN_PEOPLE = 2.37


@pytest.fixture(scope="module")
def drawn_households():
    """Real premises off the live draw, not a hand-built fixture.

    A fixture invented here would be fitted to whatever this module already does;
    the population is what the world actually generates.
    """
    pop = draw_population(11, acquisitions_per_year_lambda=400.0)
    residential = [
        (c.premise.premise_id, c.premise.household)
        for c in pop
        if c.premise.household.is_residential
    ]
    assert len(residential) > 800, (
        f"the draw returned only {len(residential)} residential premises -- too few "
        "for a distributional control to say anything"
    )
    return residential


def test_the_physical_layer_does_not_move_when_only_the_commercial_layer_moves(
    drawn_households,
):
    """DEFECT: the merge. `income_stress` sits on the `Household` record beside the
    fabric, so any physical draw can read it without anything noticing. If it ever
    does, the layers are one again and the director's sentence is back."""
    moved = []
    for premise_id, household in drawn_households[:200]:
        base = physical_layer_for(premise_id, household)
        for stress in IncomeStress:
            if stress == household.income_stress:
                continue
            other = dataclasses.replace(household, income_stress=stress)
            if physical_layer_for(premise_id, other) != base:
                moved.append((premise_id, stress))
    assert not moved, (
        "the physical layer moved when only income_stress changed -- it is reading "
        f"the commercial layer: {moved[:5]}"
    )


def test_the_commercial_attribute_is_absent_from_the_assembled_physical_record(
    drawn_households,
):
    """DEFECT: the merge again, by the other door. Invariance above is satisfied by
    a layer that COPIES income_stress onto itself unchanged for every household --
    it would not move when income moved for one household, it would just carry it.
    This asserts the value is not on the record at all."""
    premise_id, household = drawn_households[0]
    layer = physical_layer_for(premise_id, household)
    flattened = repr(dataclasses.asdict(layer))
    for stress in IncomeStress:
        assert stress.value not in flattened, (
            f"the physical layer record carries the commercial value {stress.value!r}"
        )
    assert "income" not in {f.name for f in dataclasses.fields(layer)}


def test_every_drawn_household_attribute_is_assigned_to_exactly_one_layer():
    """DEFECT: the silent re-merge. A new attribute lands on `Household` and nobody
    says which layer it belongs to, so the boundary decays with nothing red. This
    is keyed to the PROPERTY (every field is placed), not to today's field list."""
    unplaced = unclassified_household_fields()
    assert unplaced == (), (
        "these Household attributes are in neither layer -- classify them in "
        f"LAYER_OF or name them as identity: {unplaced}"
    )
    assert set(LAYER_OF.values()) == {Layer.PHYSICAL, Layer.COMMERCIAL}, (
        "one of the two layers has no members, which makes the split decorative"
    )


def test_a_declared_correlation_is_either_sourced_or_openly_unestablished():
    """DEFECT: the picked coefficient. The canon asks for the between-layer
    correlations to be modelled as correlations; the failure mode is a strength
    invented because a number was needed. Keyed to the property: established
    REQUIRES a source, and unestablished REQUIRES a reason, whichever way a future
    row goes."""
    assert LAYER_CORRELATIONS, "the correlations between the layers are not declared at all"
    for row in LAYER_CORRELATIONS:
        if row.established:
            assert row.source, f"{row.physical} <-> {row.commercial} is established with no source"
        else:
            assert len(row.reason) > 80, (
                f"{row.physical} <-> {row.commercial} is unestablished with no usable "
                "reason -- an honest gap must say what would close it"
            )
    # The guard is real, not decorative: constructing a sourceless established row
    # is refused.
    with pytest.raises(ValueError):
        LayerCorrelation(
            physical="occupancy",
            commercial="income_stress",
            established=True,
            source=None,
            reason="a coefficient with nothing behind it",
            in_the_world=False,
            measured_as=("occupancy",),
        )


def test_the_headcount_reproduces_the_census_marginal_and_the_bedrooms_draw_does_not(
    drawn_households,
):
    """DEFECT: the wrong marginal. Occupancy had two sources that disagreed --
    `occupancy_for_customer` on ONS TS017, and `behaviour_profile_for` drawing
    people_count from BEDROOMS on its own substream because no caller ever passed
    the segmentation field. The bedroom-derived one was what the demand path saw.

    Both legs are asserted. The second is what stops this being vacuous: it proves
    the tolerance below is narrow enough to reject a real, plausible, wrong draw --
    the one that was live in this tree.

    THE MEAN'S TOLERANCE IS A SAMPLING BOUND NOW, NOT A FIXED 0.06 (2026-09-17). The old
    constant was keyed to today's answer, and it went red on a change that altered no
    distribution at all. When `people_count_for` was made to delegate -- so that one house has
    one headcount wherever in the world it is asked -- the draw moved to a different named
    substream. Same TS017 shares, same estimator, different ASSIGNMENT of the same population.
    Measured one-variable over these very premises:

        old substream   mean 2.3777   se 0.0308   z against the census 0.25
        new substream   mean 2.2953   se 0.0292   z against the census 2.56

    and over 20,000 generic ids the two agree to four decimals (2.3584 / 2.3580). The 0.06
    constant was calibrated on the old substream landing, by luck, almost exactly on 2.37 --
    a control pinned to one realisation of a random draw.

    So the bound is three standard errors of THIS sample's own mean. That keys it to the
    property -- "this population is drawn from TS017" -- rather than to which substream drew it,
    and it is still narrow enough to do its job: the truncated-tail table that capped the 5+ band
    at exactly five people reads 2.2605 here, which is 3.8 se out and red.
    """
    import math
    from collections import Counter

    census_band = dict(OCCUPANCY_POPULATION_SHARE)
    # Read off the ASSEMBLED layer, not off `people_count_for` directly. The first
    # draft called the function and passed even when `physical_layer_for` was put
    # back on the bedrooms draw -- it graded the estimator and was blind to the
    # wiring, which is the only thing the demand path sees.
    counts = Counter(
        physical_layer_for(pid, hh).people_count for pid, hh in drawn_households
    )
    total = sum(counts.values())
    bands = Counter(
        occupancy_band_for(pid, bedrooms=hh.bedrooms) for pid, hh in drawn_households
    )
    assert people_count_for(drawn_households[0][0], drawn_households[0][1].output_area,
                            bedrooms=drawn_households[0][1].bedrooms) == physical_layer_for(
        *drawn_households[0]
    ).people_count, "the assembled layer's headcount is not the census-anchored one"

    for band, target in census_band.items():
        got = bands[band] / total
        assert abs(got - target) < 0.025, (
            f"band {band.value} at {got:.3f} against the census {target:.3f}"
        )
    mean = sum(k * v for k, v in counts.items()) / total
    variance = sum(v * (k - mean) ** 2 for k, v in counts.items()) / total
    standard_error = math.sqrt(variance / total)
    assert standard_error > 0, "population floor: a zero-variance headcount is not a draw"
    z = abs(mean - _CENSUS_MEAN_PEOPLE) / standard_error
    assert z < 3.0, (
        f"mean headcount {mean:.4f} against the census {_CENSUS_MEAN_PEOPLE} is {z:.2f} standard "
        f"errors out (se {standard_error:.4f} over {total} premises). Beyond three, this is a "
        "different distribution rather than a different draw from the same one -- check the "
        "TS017 table's tail before anything else, because truncating the 5+ band reads exactly "
        "like this."
    )

    # The poison: the draw this replaced, run over the same premises. `premise_trace` deleted it
    # on 2026-10-09 (its profile-less fallback is the census draw now), so it is kept HERE, as the
    # defect's own fixture, and drawn on a per-premise stream: the bedrooms table that was live.
    import random

    bedrooms_poison = {
        1: (1, 1, 2), 2: (1, 2, 2, 3), 3: (2, 2, 3, 3, 4), 4: (2, 3, 4, 4, 5), 5: (3, 4, 5, 6),
    }
    legacy = Counter(
        random.Random(f"{pid}:bedrooms-poison").choice(
            bedrooms_poison[2 if hh.bedrooms is None else max(1, min(5, hh.bedrooms))]
        )
        for pid, hh in drawn_households
    )
    legacy_total = sum(legacy.values())
    legacy_one_person = legacy[1] / legacy_total
    legacy_mean = sum(k * v for k, v in legacy.items()) / legacy_total
    assert abs(legacy_one_person - census_band[list(census_band)[0]]) > 0.025, (
        "the bedrooms-derived draw now matches the census one-person share, so this "
        "control no longer discriminates -- re-derive the poison or delete the leg"
    )
    legacy_z = abs(legacy_mean - _CENSUS_MEAN_PEOPLE) / standard_error
    assert legacy_z >= 3.0, (
        f"the bedrooms-derived mean {legacy_mean:.4f} is only {legacy_z:.2f} se from the census, "
        "so the tolerance above cannot reject the draw this atom replaced"
    )


def test_the_household_that_was_away_and_the_one_that_could_not_afford_it_are_told_apart(
    drawn_households,
):
    """DEFECT: the director's own sentence -- 'we cannot tell a household that used
    less because nobody was home from one that could not afford it, and those
    demand the opposite response from a supplier.'

    ONE control over the WHOLE partition rather than a leg per branch: a
    discriminator that answers PHYSICAL for everything, or refuses for everything,
    passes any single-branch test. All four outcomes must be reachable over the
    real population, and the refusal must carry its reason and its recipe.

    The window is a BILLING MONTH, which is what a supplier actually attributes
    over. It also happens to be the window that makes the partition reachable at
    all: over a full year every household is away at some point, so the
    commercial-only and neither branches do not exist there. That is a property of
    the world rather than of the discriminator, and it is why this control
    asserts the partition rather than one branch -- the first draft used a year,
    and two of the four branches were unreachable.
    """
    dates = [dt.date(2023, 1, 1) + dt.timedelta(days=n) for n in range(31)]
    unconstrained = ComfortConstraint.unconstrained()
    rationing = ComfortConstraint(
        rationing_intensity=0.4, setpoint_reduction_c=1.2, comfort_hours_retained=0.8
    )

    seen: dict[str, ComfortAttribution] = {}
    for premise_id, household in drawn_households[:400]:
        layer = physical_layer_for(premise_id, household)
        for constraint in (unconstrained, rationing):
            att = attribute_lost_comfort(layer, constraint, dates)
            if att.presence_is_a_cause and att.affordability_is_a_cause:
                seen.setdefault("both", att)
            elif att.presence_is_a_cause:
                seen.setdefault("physical", att)
            elif att.affordability_is_a_cause:
                seen.setdefault("commercial", att)
            else:
                seen.setdefault("neither", att)

    assert set(seen) == {"both", "physical", "commercial", "neither"}, (
        "not every attribution outcome is reachable over the real population, so a "
        f"discriminator that always answered the same way would pass: got {sorted(seen)}"
    )

    assert seen["physical"].dominant_layer is Layer.PHYSICAL
    assert seen["commercial"].dominant_layer is Layer.COMMERCIAL
    assert seen["physical"].days_absent > 0
    assert seen["commercial"].days_absent == 0

    # The refusal fails CLOSED and says why, on the record, with what would settle it.
    both = seen["both"]
    assert both.dominant_layer is None
    assert both.why_not_ranked and "cannot yet tell" in both.why_not_ranked
    assert both.counterfactual_recipe and "unconstrained" in both.counterfactual_recipe

    # Nothing-to-attribute is a refusal too, and a different one: it names no
    # recipe, because there is no split to run.
    assert seen["neither"].dominant_layer is None
    assert seen["neither"].counterfactual_recipe is None

    # The away calendar is drawn over the whole year and intersected with the
    # window, never redistributed into it. Handing the month straight to
    # `away_day_calendar` puts a year of holidays inside January, which made every
    # household absent in every window and collapsed the partition to two branches.
    absent_in_month = sum(
        1
        for premise_id, household in drawn_households[:200]
        if attribute_lost_comfort(
            physical_layer_for(premise_id, household), unconstrained, dates
        ).days_absent
        > 0
    )
    assert 0 < absent_in_month < 150, (
        f"{absent_in_month} of 200 households are away in a single month -- the "
        "year's away days are being redistributed into the observation window"
    )


def test_the_two_causes_are_never_summed_into_one_number(drawn_households):
    """DEFECT: 'before dividing two numbers, say out loud what each one counts.'
    Days absent and degrees of setpoint reduction are not commensurable, and the
    tempting fix is a single 'lost comfort score' whose ratio counts nothing. The
    attribution record must expose both terms and no combined scalar."""
    premise_id, household = drawn_households[0]
    layer = physical_layer_for(premise_id, household)
    att = attribute_lost_comfort(
        layer,
        ComfortConstraint(
            rationing_intensity=0.4, setpoint_reduction_c=1.2, comfort_hours_retained=0.8
        ),
        [dt.date(2023, 1, 1) + dt.timedelta(days=n) for n in range(365)],
    )
    fields = {f.name for f in dataclasses.fields(att)}
    assert "days_absent" in fields and "setpoint_reduction_c" in fields
    for banned in ("total", "combined", "score", "lost_comfort_index"):
        assert not any(banned in name for name in fields), (
            f"the attribution carries a {banned!r} field -- the two causes have been "
            "summed into a quantity that counts nothing"
        )


# About twenty physical attributes are measured against income stress, so a per-pair 1e-3 would
# red a perfectly independent draw on roughly one seed in fifty. 1e-4 keeps the family's false
# alarm near one in five hundred and still finds the build-era path at p ~ 1e-11.
_FAMILY_ALPHA = 1e-4
_MEASURED_AT = "2025-12-31"


@pytest.fixture(scope="module")
def homes_at_the_end_of_the_record():
    """The book at the last day of the record, where the commercial layer has had ten years of
    life events to move. At the draw every home is income-stress LOW and nothing can associate.

    Twice the draw the other legs use (n about 4,000, not 2,000). The job-loss scar (B7 slice
    (d)) puts a MODERATE year in every era, and at n 1,954 the build-era path it dilutes reads
    p 1e-3, too weak for the family alpha, so the control could not tell it from gone."""
    from simulation.life_events import generate_life_events, household_at_date

    pop = draw_population(11, acquisitions_per_year_lambda=800.0)
    return [
        (c.premise.premise_id, c.premise.household,
         household_at_date(c.premise.household,
                           generate_life_events(c.premise.household, 2016, 2025), _MEASURED_AT))
        for c in pop
        if c.premise.household.is_residential
    ]


def _carried(associations):
    from scipy.stats import chi2 as chi2_dist

    return {
        (a.physical, a.commercial)
        for a in associations
        if a.chi2 is not None and chi2_dist.sf(a.chi2, a.dof) < _FAMILY_ALPHA
    }


def _disagreements(associations, declared):
    """What the draw carries that nobody declared, and what is declared absent that it carries."""
    carried = _carried(associations)
    declared_present = {(m, r.commercial) for r in declared if r.in_the_world for m in r.measured_as}
    declared_absent = {(m, r.commercial) for r in declared if not r.in_the_world
                       for m in r.measured_as}
    return sorted(carried - declared_present), sorted(carried & declared_absent)


def test_every_association_the_world_draws_between_the_layers_is_declared(
    homes_at_the_end_of_the_record,
):
    """DEFECT: the assumed correlation. The W2_31 exit asks for the correlation structure
    "stated and measured rather than assumed". Until 2026-09-30 it was only stated: occupancy
    and assets were declared independent of income stress and nobody had looked, and build era
    -> income stress was carried by the draw (through retirement keyed on the dwelling's age)
    with no declaration at all.

    Keyed to the property in both directions, so it goes red whether the draw gains an
    association or a declaration goes stale -- never on today's list of fields.
    """
    measured = measure_layer_associations(homes_at_the_end_of_the_record)
    by_pair = {(a.physical, a.commercial): a for a in measured}

    # BOTH BRANCHES ARE REACHABLE on the real draw: something is carried and something is not.
    # Without this, a threshold that finds everything (or nothing) passes every leg below.
    carried = _carried(measured)
    readable = {k for k, a in by_pair.items() if a.chi2 is not None}
    assert carried and readable - carried, (
        f"carried {sorted(carried)} of {len(readable)} readable pairs -- the partition has "
        "collapsed, so this control cannot tell a carried association from an absent one"
    )

    for row in LAYER_CORRELATIONS:
        read = [m for m in row.measured_as
                if by_pair.get((m, row.commercial)) and by_pair[(m, row.commercial)].chi2 is not None]
        assert read, (
            f"{row.physical} <-> {row.commercial}: none of {row.measured_as} could be measured "
            f"on this book ({[by_pair.get((m, row.commercial)) for m in row.measured_as]}), so "
            "the declaration is a claim nothing checks"
        )
        if row.in_the_world:
            assert any((m, row.commercial) in carried for m in row.measured_as), (
                f"{row.physical} <-> {row.commercial} is declared carried by the draw and "
                "measures absent -- the path it names has gone; set in_the_world=False"
            )

    undeclared, contradicted = _disagreements(measured, LAYER_CORRELATIONS)
    assert not undeclared, (
        f"the draw carries {undeclared} between the layers and no LayerCorrelation declares "
        "it -- find the path (a commercial transition keyed on a physical field, or the "
        "reverse) and declare it, or cut it"
    )
    assert not contradicted, (
        f"{contradicted} are declared absent from the draw and the draw carries them -- one "
        "layer is being derived from the other"
    )


def test_the_association_control_sees_a_merge_and_a_missing_declaration(
    homes_at_the_end_of_the_record,
):
    """The control above can fail, each way, at a strength close to the ones it found.

    MERGE: homes with no driveway that were LOW become HIGH one time in eight -- an asset field
    merged into the commercial layer at Cramer's V 0.137/0.149 (seeds 11/23), near the 0.105-0.114
    the draw's real paths carry, read at n~2,000; the fixture is now ~4,000, which only adds power. Thinner
    is not detectable on this pair at n~2,000 and alpha 1e-4
    (1-in-16 reads V 0.07-0.10 at p 1e-2 to 1e-4). It poisons a
    pair DECLARED ABSENT, so it is the contradiction leg that must see it. (It poisoned occupancy
    until 2026-10-03, when per-person births made occupancy a declared, carried path.)
    MISSING: the same real draw with a carried declaration deleted (build era until 2026-11-30,
    occupancy since).
    """
    merged = []
    for i, (pid, drawn, at_date) in enumerate(homes_at_the_end_of_the_record):
        if (i % 8 == 0 and at_date.income_stress is IncomeStress.LOW
                and not drawn.has_driveway):
            at_date = dataclasses.replace(at_date, income_stress=IncomeStress.HIGH)
        merged.append((pid, drawn, at_date))
    _, contradicted = _disagreements(measure_layer_associations(merged), LAYER_CORRELATIONS)
    assert ("has_driveway", "income_stress") in contradicted, (
        "an asset field was merged into income stress and the control did not see it"
    )

    # The build-era path it used to delete went on 2026-11-30 (retirement no longer moves income
    # stress), so it deletes the birth path's declaration, the one carried row left.
    real = measure_layer_associations(homes_at_the_end_of_the_record)
    without = tuple(r for r in LAYER_CORRELATIONS if r.physical != "occupancy")
    assert without != LAYER_CORRELATIONS, "the occupancy declaration this poison deletes is gone"
    undeclared, _ = _disagreements(real, without)
    assert {("occupancy", "income_stress"), ("bedrooms", "income_stress")} & set(undeclared)

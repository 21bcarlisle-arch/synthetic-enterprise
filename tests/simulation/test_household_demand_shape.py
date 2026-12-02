"""W2_30 gas half: each household's seasonal gas shape is its OWN, and it moves the
shape without moving the level.

Every test here names the defect it fires on. The defect being removed is that
`gas_settlement` hands every domestic customer the same 70/30 split, so two homes at the
same AQ have identical seasonal shapes to every decimal place.
"""

import math

import pytest

from simulation.gas_settlement import (
    _GAS_BOILER_HEATING_FRACTION,
    GAS_HDD_REFERENCE_ANNUAL,
    resi_daily_gas_kwh,
)
from simulation.household_demand_shape import (
    MIN_DAYS_FOR_FIT,
    MIN_HDD_SPREAD_FOR_IDENTIFIABILITY,
    NOT_VALIDATED_STATEMENT,
    SeasonalGasRefusal,
    SeasonalGasSplit,
    every_split_declares_it_is_not_validated,
    level_is_preserved,
    population_spread_is_material,
    seasonal_gas_split,
    seasonal_gas_splits_for_book,
)


#: A reference year of daily HDD that sums to the settlement reference, so
#: `level_is_preserved` is defined against it. Built by spreading each reference month's
#: HDD evenly across its days -- the same construction `sim.weather_hdd.get_hdd` falls
#: back to when a day has no recorded temperature.
def _reference_year_hdd() -> list[float]:
    from calendar import monthrange

    from sim.weather_hdd import REFERENCE_MONTHLY_HDD

    days = []
    for month in range(1, 13):
        n = monthrange(2021, month)[1]
        days.extend([REFERENCE_MONTHLY_HDD[month] / n] * n)
    # Rescale so the year sums to the reference exactly (month lengths are not 30).
    total = sum(days)
    return [d * GAS_HDD_REFERENCE_ANNUAL / total for d in days]


def _series_at(fraction: float, aq_kwh: float = 12000.0) -> tuple[list[float], list[float]]:
    """A household whose daily gas IS the two-term form at a known heating fraction.
    Recovering `fraction` from this is the fit's minimum obligation."""
    hdd = _reference_year_hdd()
    kwh = [resi_daily_gas_kwh(aq_kwh, h, heating_fraction=fraction) for h in hdd]
    return kwh, hdd


# ---------------------------------------------------------------------------
# The fit recovers what it should, and it is not pinned to today's answer
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("fraction", [0.35, 0.55, 0.70, 0.85])
def test_the_fit_recovers_the_fraction_the_series_was_built_at(fraction):
    """Keyed to the PROPERTY, not to a number: whatever split a household's own physics
    implies, the fit returns THAT one. A fit hard-wired to the population 0.70 passes a
    single-value test and fails this one at 0.35."""
    kwh, hdd = _series_at(fraction)
    split = seasonal_gas_split("C1g", kwh, hdd)
    assert isinstance(split, SeasonalGasSplit)
    assert split.heating_fraction == pytest.approx(fraction, abs=1e-6)


def test_two_households_at_the_same_aq_get_different_fractions():
    """THE SHIPPED DEFECT. Under the population constant these two are byte-identical;
    the whole atom is that they should not be."""
    lossy, hdd = _series_at(0.85)
    tight, _ = _series_at(0.40)
    a = seasonal_gas_split("lossy", lossy, hdd)
    b = seasonal_gas_split("tight", tight, hdd)
    assert abs(a.heating_fraction - b.heating_fraction) > 0.4


# ---------------------------------------------------------------------------
# The refusals are real, and they name their reason
# ---------------------------------------------------------------------------


def test_a_window_with_no_cold_days_is_refused_rather_than_fitted():
    """Fires on the fabrication this module exists not to do: with no HDD spread the two
    terms are collinear and any fraction fits, so a returned number would be set by
    rounding noise."""
    hdd = [0.5] * 200
    kwh = [resi_daily_gas_kwh(12000.0, h, heating_fraction=0.7) for h in hdd]
    out = seasonal_gas_split("flat", kwh, hdd)
    assert isinstance(out, SeasonalGasRefusal)
    assert "HDD" in out.reason and str(MIN_HDD_SPREAD_FOR_IDENTIFIABILITY) in out.reason


def test_a_short_window_is_refused():
    kwh, hdd = _series_at(0.7)
    out = seasonal_gas_split("short", kwh[: MIN_DAYS_FOR_FIT - 1], hdd[: MIN_DAYS_FOR_FIT - 1])
    assert isinstance(out, SeasonalGasRefusal)
    assert str(MIN_DAYS_FOR_FIT) in out.reason


def test_gas_that_does_not_rise_with_cold_is_refused_not_given_a_zero_fraction():
    """A household whose gas falls as it gets colder has no space-heating term to find.
    Returning 0.0 would publish 'this home does no heating' as a measurement; refusing
    says we cannot tell, which is the honest result."""
    hdd = _reference_year_hdd()
    kwh = [20.0 - 0.5 * h for h in hdd]
    out = seasonal_gas_split("inverted", kwh, hdd)
    assert isinstance(out, SeasonalGasRefusal)
    assert "does not rise with cold" in out.reason


def test_mismatched_series_lengths_raise():
    kwh, hdd = _series_at(0.7)
    with pytest.raises(ValueError):
        seasonal_gas_split("bad", kwh, hdd[:-1])


# ---------------------------------------------------------------------------
# The level is preserved -- the property that makes the switch safe
# ---------------------------------------------------------------------------


def test_the_per_household_fraction_does_not_move_the_annual_volume():
    """`run_phase2b` refused the gas switch because driving gas from fabric while the AQ
    belief stayed frozen would lock in a hedge mismatch. This control is the reason that
    objection does not apply: at reference HDD the annual total is the AQ whatever the
    fraction is, so the shape moves and the level does not."""
    hdd = _reference_year_hdd()
    kwh, _ = _series_at(0.85)
    split = seasonal_gas_split("C1g", kwh, hdd)
    assert level_is_preserved(split, 12000.0, hdd)


def test_level_preservation_fires_when_the_two_terms_stop_scaling_together():
    """The control CAN fail: a split whose flat term no longer scales with the AQ moves
    the annual volume, and that is exactly the AQ mismatch. Constructed by handing the
    control a reference year that is not a reference year -- the one input that makes the
    two totals genuinely differ -- and it raises rather than passing vacuously."""
    hdd = _reference_year_hdd()
    kwh, _ = _series_at(0.85)
    split = seasonal_gas_split("C1g", kwh, hdd)
    warm_year = [h * 0.5 for h in hdd]
    with pytest.raises(ValueError, match="reference-HDD year"):
        level_is_preserved(split, 12000.0, warm_year)


def test_a_fraction_outside_the_unit_interval_is_refused_by_settlement():
    with pytest.raises(ValueError):
        resi_daily_gas_kwh(12000.0, 5.0, heating_fraction=1.4)


def test_the_default_fraction_is_the_shipped_population_constant():
    """The seam is a pure forward extension: a caller that passes nothing settles exactly
    as it did before this module existed."""
    for hdd in (0.0, 3.0, 11.3):
        assert resi_daily_gas_kwh(12000.0, hdd) == resi_daily_gas_kwh(
            12000.0, hdd, heating_fraction=_GAS_BOILER_HEATING_FRACTION
        )


# ---------------------------------------------------------------------------
# The book-level controls
# ---------------------------------------------------------------------------


def _book_of(fractions):
    kwh_hdd = {f"H{i}": _series_at(f) for i, f in enumerate(fractions)}
    customers = [{"customer_id": cid} for cid in kwh_hdd]
    splits, refusals = seasonal_gas_splits_for_book(
        customers=customers, daily_gas_series_for=lambda c: kwh_hdd[c["customer_id"]]
    )
    return splits, refusals


def test_a_book_of_identical_fractions_fires_the_spread_control():
    """POISON ROUND FIRST. The control must be able to fail before its pass means
    anything: a book where every household got the same fraction is the shipped defect,
    and `population_spread_is_material` says so."""
    splits, _ = _book_of([0.70] * 8)
    assert not population_spread_is_material(list(splits.values()))


def test_a_book_of_real_fractions_passes_the_spread_control():
    splits, _ = _book_of([0.35, 0.45, 0.55, 0.62, 0.70, 0.78, 0.85, 0.90])
    assert population_spread_is_material(list(splits.values()))


def test_the_spread_control_refuses_a_book_too_small_to_judge():
    splits, _ = _book_of([0.4, 0.6, 0.8])
    with pytest.raises(ValueError):
        population_spread_is_material(list(splits.values()))


def test_every_customer_lands_in_exactly_one_of_splits_or_refusals():
    """No silent absence: a household keeping the population constant is in the record
    with its reason, not missing from it."""
    kwh, hdd = _series_at(0.7)
    customers = [{"customer_id": "has"}, {"customer_id": "none"}]
    splits, refusals = seasonal_gas_splits_for_book(
        customers=customers,
        daily_gas_series_for=lambda c: (kwh, hdd) if c["customer_id"] == "has" else None,
    )
    assert set(splits) == {"has"}
    assert [r.customer_id for r in refusals] == ["none"]
    assert "no fabric trace" in refusals[0].reason


# ---------------------------------------------------------------------------
# The director decision
# ---------------------------------------------------------------------------


def test_no_split_can_ever_claim_it_was_validated():
    """Canon section 6 is a director decision, not a gap. There is no argument that sets
    this and no code path that returns True."""
    splits, _ = _book_of([0.4, 0.6, 0.8, 0.5, 0.7])
    assert every_split_declares_it_is_not_validated(list(splits.values()))
    assert all(not s.validated for s in splits.values())


def test_the_validation_control_refuses_an_empty_set():
    """A vacuous pass over nothing is exactly the reading this control must not give."""
    with pytest.raises(ValueError):
        every_split_declares_it_is_not_validated([])


def test_the_not_validated_statement_names_both_sources_and_says_the_level_is_unchanged():
    """It is a statement for a reader, not a footnote marker: it must say what was
    modelled, why nothing checked it, and what it does NOT change."""
    assert "NOT been validated" in NOT_VALIDATED_STATEMENT
    assert "Profile Class 1" in NOT_VALIDATED_STATEMENT
    assert "SERL" in NOT_VALIDATED_STATEMENT
    assert "unchanged" in NOT_VALIDATED_STATEMENT


def test_the_not_validated_statement_reaches_the_house_energy_knowledge_page():
    """Exit criterion 2 of W2_30: the statement is on a reader-facing surface, not only in a
    run's stdout. The page record is compared against the constant itself, so rewording the
    statement here reds this until the page carries the new words. DEFECT IT FIRES ON: the
    statement deleted from, or paraphrased on, `what-a-house-does-to-its-energy`. That page's
    render of its own record is graded by
    `site/knowledge/test_the_consolidated_pages_render_their_own_record.py`."""
    import json
    from pathlib import Path

    record = Path(__file__).resolve().parents[2] / "site" / "data" / "knowledge_topics.json"
    page = json.loads(record.read_text())["pages"]["what-a-house-does-to-its-energy"]
    assert NOT_VALIDATED_STATEMENT in page["rungs"]["residuals"]["body"]


def test_the_fit_reports_its_own_quality_rather_than_filtering_on_it():
    """R12: the fit statistic is a diagnostic. A household whose physics the two-term form
    describes badly is still returned, with the poor r-squared visible, rather than
    dropped so the book looks tidier."""
    hdd = _reference_year_hdd()
    kwh, _ = _series_at(0.7)
    noisy = [k * (1.0 + 0.4 * math.sin(i)) for i, k in enumerate(kwh)]
    split = seasonal_gas_split("noisy", noisy, hdd)
    assert isinstance(split, SeasonalGasSplit)
    assert split.fit_r_squared < 0.99


# ---------------------------------------------------------------------------
# The summer base survives into settlement (2026-09-28)
# ---------------------------------------------------------------------------


def _hockey_stick_home(base_per_day: float = 4.0, heat_per_hdd: float = 8.0, balance_hdd: float = 3.0):
    """Real heating is ZERO above the home's balance point, not a line through zero HDD. This
    is the shape that drove SYN-2016-005's July bill to 42 kWh: the straight line puts its
    intercept under the base the home actually burns."""
    hdd = _reference_year_hdd()
    heat = [heat_per_hdd * max(0.0, h - balance_hdd) for h in hdd]
    return [base_per_day + x for x in heat], hdd, heat


def test_the_regressed_fit_loses_the_summer_base_and_the_read_split_keeps_it():
    """Fires on the fit going back to regressing a fraction the trace already knows. The
    first assertion is the defect existing -- without it the second passes on a home where
    the line happened to be right."""
    kwh, hdd, heat = _hockey_stick_home()
    regressed = seasonal_gas_split("h", kwh, hdd)
    read = seasonal_gas_split("h", kwh, hdd, daily_space_heating_kwh=heat)
    assert regressed.flat_kwh_per_year is None
    assert 1.0 - regressed.heating_fraction < 0.5 * (4.0 * len(kwh) / sum(kwh))
    assert read.flat_kwh_per_year == pytest.approx(4.0 * 365.0)
    assert read.heating_fraction == pytest.approx(sum(heat) / sum(kwh))


def test_the_base_is_kept_whole_in_kwh_whatever_the_aq():
    """Fires on the base being carried as a SHARE of a trace whose heating volume is not the
    AQ's: the settled year's flat term must be the kWh the people burn, at any AQ. Also
    asserts both other branches are reachable -- a regressed split falls back to its own
    fraction, and a base larger than the AQ leaves heating at zero, never below it."""
    kwh, hdd, heat = _hockey_stick_home()
    read = seasonal_gas_split("h", kwh, hdd, daily_space_heating_kwh=heat)
    for aq in (3000.0, 6000.0, 20000.0):
        f = read.heating_fraction_for(aq)
        flat_year = sum(resi_daily_gas_kwh(aq, 0.0, heating_fraction=f) for _ in range(365))
        assert flat_year == pytest.approx(4.0 * 365.0)
    regressed = seasonal_gas_split("h", kwh, hdd)
    assert regressed.heating_fraction_for(6000.0) == regressed.heating_fraction
    assert read.heating_fraction_for(1000.0) == 0.0


def test_the_book_reads_the_split_when_the_accessor_supplies_it():
    """Fires on `seasonal_gas_splits_for_book` dropping the third element the run passes."""
    kwh, hdd, heat = _hockey_stick_home()
    customers = [{"customer_id": "three"}, {"customer_id": "two"}]
    splits, refusals = seasonal_gas_splits_for_book(
        customers=customers,
        daily_gas_series_for=lambda c: (kwh, hdd, heat) if c["customer_id"] == "three" else (kwh, hdd),
    )
    assert not refusals
    assert splits["three"].flat_kwh_per_year == pytest.approx(4.0 * 365.0)
    assert splits["two"].flat_kwh_per_year is None


def test_a_resi_gas_leg_that_settled_with_no_split_and_no_refusal_is_in_the_record():
    """THE DEFECT (W2_30 finding, 2026-11-18): 74 incoming-occupier `OCC-` gas accounts (241
    account-years of the 8a300fa561 book) settled on the population 70/30 split and were absent
    from `gas_shape_provider_by_customer`, because the record was built from the fitted splits and
    refusals only -- and the occupier leg has neither. Mutation: build the provider map from
    `splits` and `refusals` alone (drop the `settled` leg) and the OCC row goes missing."""
    from simulation.household_demand_shape import (
        SETTLED_WITHOUT_A_SPLIT_OR_A_REFUSAL,
        SeasonalGasRefusal,
        gas_shape_record,
    )

    splits = {"C1": object()}
    refusals = [SeasonalGasRefusal("C2", "too few days")]
    provider, rows = gas_shape_record(splits, refusals, ["C1", "C2", "OCC-C1-g", "OCC-C1-g"])

    # The partition can be taken: each of the three states is reached.
    assert provider == {"C1": "fabric_seasonal_split", "C2": "population_70_30_split",
                        "OCC-C1-g": "population_70_30_split"}
    assert [(r.customer_id, r.reason) for r in rows] == [
        ("C2", "too few days"), ("OCC-C1-g", SETTLED_WITHOUT_A_SPLIT_OR_A_REFUSAL)]
    # Every leg that settled is in the record.
    assert {"C1", "C2", "OCC-C1-g"} <= set(provider)


def test_an_incoming_occupiers_gas_leg_carries_its_premises_split_or_a_named_refusal():
    """THE DEFECT (W2_30, 85-percent page s.8): `_admit_incoming_occupant` copied the premise's fabric
    series to the `OCC-` leg but not its split, so 113 occupier legs of book 67d454905c settled on
    0.70 whatever the store held. Mutations: drop the `splits[leg] = ...` line and the first leg
    stays absent; drop the premise-refusal branch and the refused premise's occupier is silent;
    drop the stale guard and the moved-but-not-refitted premise hands over its old home's fit."""
    from simulation.household_demand_shape import (
        SeasonalGasRefusal,
        SeasonalGasSplit,
        carry_premise_split_to_occupier,
        gas_shape_record,
    )

    fit = SeasonalGasSplit("P1", 0.81, 2000.0, 365, 12.0, 0.9)
    splits = {"P1": fit, "P4": fit}
    refusals = [SeasonalGasRefusal("P2", "does not rise with cold")]
    carry_premise_split_to_occupier("P1", "OCC-P1-g", splits, refusals)
    carry_premise_split_to_occupier("P2", "OCC-P2-g", splits, refusals)
    carry_premise_split_to_occupier("P3", "OCC-P3-g", splits, refusals)
    carry_premise_split_to_occupier("P4", "OCC-P4-g", splits, refusals, premise_split_is_stale=True)

    # The partition can be taken: carried, refused-with-the-premise's-reason, stale, and neither.
    assert splits["OCC-P1-g"] is fit
    by_leg = {r.customer_id: r.reason for r in refusals}
    assert by_leg["OCC-P2-g"].endswith("does not rise with cold")
    assert "previous home" in by_leg["OCC-P4-g"]
    assert "OCC-P4-g" not in splits
    assert "OCC-P3-g" not in splits and "OCC-P3-g" not in by_leg
    # Carrying twice is a no-op, so a re-admitted leg cannot be given a second answer.
    carry_premise_split_to_occupier("P2", "OCC-P1-g", splits, refusals)
    assert splits["OCC-P1-g"] is fit and "OCC-P1-g" not in by_leg
    # And the record reads the carried leg as fitted.
    provider, _ = gas_shape_record(splits, refusals, ["OCC-P1-g", "OCC-P2-g", "OCC-P3-g"])
    assert provider["OCC-P1-g"] == "fabric_seasonal_split"
    assert provider["OCC-P2-g"] == provider["OCC-P3-g"] == "population_70_30_split"


def test_the_incoming_occupier_path_carries_the_gas_split_through_the_rule():
    """Holds the one call site: `_admit_incoming_occupant` copies everything keyed by meter point,
    and this is the copy that was missing. Mutation: delete the call and this goes red."""
    import ast
    from pathlib import Path

    src = Path(__file__).resolve().parents[2] / "simulation" / "run_phase2b.py"
    tree = ast.parse(src.read_text())
    [admit] = [n for n in ast.walk(tree)
               if isinstance(n, ast.FunctionDef) and n.name == "_admit_incoming_occupant"]
    calls = [n for n in ast.walk(admit) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Name) and n.func.id == "carry_premise_split_to_occupier"]
    assert calls, "an incoming occupier's gas leg no longer carries its premise's split"


def test_the_traces_level_at_reference_hdd_settles_its_own_year():
    """THE DEFECT (2026-12-01): a gas home settled at a TDCV-band draw blind to its dwelling, and its
    trace only shaped it (docs/staging/SEAT_FINDING_THE_WORLDS_GAS_LEVEL_IS_A_TDCV_BAND_DRAW_AND_THE_
    FABRIC_TRACE_ONLY_SHAPES_IT_2026-12-01.md). The level the split now carries is the trace's year
    at REFERENCE weather: a trace read in a year 10% warmer than the reference, settled by the
    two-term form over the reference year, gives its 4 kWh/day base whole and its heating per
    degree-day times the reference HDD. A level that is the trace's raw year (the warm year's
    total) reds the first assert; one that normalises the base by HDD too reds the second. A
    regressed split carries no level."""
    ref = _reference_year_hdd()
    warm = [0.9 * h for h in ref]
    heat = [8.0 * h for h in warm]
    read = seasonal_gas_split("h", [4.0 + x for x in heat], warm, daily_space_heating_kwh=heat)
    level = read.annual_kwh_at_reference_hdd
    f = read.heating_fraction_for(level)
    assert sum(resi_daily_gas_kwh(level, h, heating_fraction=f) for h in ref) == pytest.approx(
        4.0 * len(ref) + 8.0 * GAS_HDD_REFERENCE_ANNUAL)
    assert sum(resi_daily_gas_kwh(level, 0.0, heating_fraction=f) for _ in range(365)) == (
        pytest.approx(4.0 * 365.0))
    assert seasonal_gas_split("h", [4.0 + x for x in heat], warm).annual_kwh_at_reference_hdd is None

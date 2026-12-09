"""The value-run reader for the hidden need weights: what it differences, and what it refuses to claim."""
from __future__ import annotations

from dataclasses import replace

from simulation import household_need_weights as H
from tools import need_weights_value_verdict as R


def _side(control: dict, value: dict, segments: dict) -> dict:
    return {
        "control_arm": {"household_paid_by_customer_year": control, "segment_by_customer": segments},
        "value_arm": {"household_paid_by_customer_year": value, "segment_by_customer": segments},
    }


def test_a_year_settled_over_different_days_is_excluded_not_differenced():
    """The defect: a household that left in March under one arm and stayed under the other 'saves'
    nine months of bills. Equal volume is the only evidence of the same days."""
    side = _side({"A": {"2020": [500.0, 3.1], "2021": [520.0, 3.0]}},
                 {"A": {"2020": [480.0, 3.1], "2021": [130.0, 0.75]}},
                 {"A": "resi"})
    deltas, excluded = R.paired_cost_deltas(side, "value_arm")
    assert deltas == {("A", 2020): -20.0}
    assert excluded["different_days"] == 1


def test_a_firm_and_an_unlabelled_account_are_not_scored_as_households():
    side = _side({"F": {"2020": [9e3, 80.0]}, "U": {"2020": [500.0, 3.0]}, "A": {"2020": [500.0, 3.0]}},
                 {"F": {"2020": [8e3, 80.0]}, "U": {"2020": [400.0, 3.0]}, "A": {"2020": [490.0, 3.0]}},
                 {"F": "SME", "A": "resi"})
    deltas, excluded = R.paired_cost_deltas(side, "value_arm")
    assert set(deltas) == {("A", 2020)}
    assert excluded["not_a_household"] == 1 and excluded["segment_not_on_the_book"] == 1


def test_an_artefact_without_the_column_is_unavailable_with_its_reason():
    out = R.verdict_for({"household_side": {"control_arm": {}, "value_arm": {}}}, "value_arm")
    assert out["available"] is False and "predates the column" in out["reason"]


def test_an_unmeasured_floor_never_reads_as_better_but_worse_stays_reachable():
    """Every household cheaper under the arm: with the floor and five needs unmeasured this must be
    'we cannot tell', never 'better'. Every household dearer must still be 'worse' -- a reader that
    refused every verdict would pass the first half alone."""
    ids = [f"SYN-RV-{i:04d}" for i in range(200)]
    paid = {c: {"2023": [1000.0, 3.0]} for c in ids}
    seg = {c: "resi" for c in ids}
    cheaper = {c: {"2023": [900.0, 3.0]} for c in ids}
    dearer = {c: {"2023": [1100.0, 3.0]} for c in ids}
    good = R.verdict_for({"household_side": _side(paid, cheaper, seg)}, "value_arm")
    bad = R.verdict_for({"household_side": _side(paid, dearer, seg)}, "value_arm")
    assert good["verdict"] == H.CANNOT_TELL and "floor" in good["reason"]
    assert bad["verdict"] == H.WORSE
    assert good["households_compared"] == 200 and good["cost_delta_gbp_sum"] == -20000.0


def test_a_measured_floor_and_full_vector_can_still_be_better():
    """The fail-closed change must not have closed the 'better' branch for a complete vector."""
    draws = H.draw_population([f"SYN-RV-{i:04d}" for i in range(200)])
    full = [H.HouseholdArmOutcome(draw=d, year=2023, new_floor_breach=False, cost_gbp=-100.0,
                                  cash_flow_gbp_months=0.0, downside_surprise_gbp=0.0, control_years=0.0,
                                  time_minutes=0.0, carbon_kg_saved=0.0, missed_dd_events=0.0,
                                  cost_transfer_gbp=0.0) for d in draws]
    assert H.verdict(full).verdict == H.BETTER
    assert H.verdict([replace(o, new_floor_breach=None) for o in full]).verdict == H.CANNOT_TELL

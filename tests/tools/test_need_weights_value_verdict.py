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


def _carbon_side(control_kg: dict, value_kg: dict) -> dict:
    paid = {"A": {"2020": [500.0, 3.0]}, "B": {"2020": [500.0, 3.0]}, "C": {"2020": [500.0, 3.0]}}
    side = _side(paid, {k: {"2020": [490.0, 3.0]} for k in paid}, {k: "resi" for k in paid})
    side["control_arm"]["household_kg_co2_by_customer_year"] = control_kg
    side["value_arm"]["household_kg_co2_by_customer_year"] = value_kg
    return side


def test_carbon_is_read_only_on_the_same_days_with_nothing_unpriced():
    """A: same volume and the same gap kWh in both arms, read. B: one arm left more kWh unpriced,
    refused, never a partial sum. C: different volume, refused. The measured leg must exist -- a
    reader that refused every year would pass the two refusals alone."""
    side = _carbon_side({"A": {"2020": [800.0, 3.5, 2.0]}, "B": {"2020": [700.0, 3.5, 0.0]},
                         "C": {"2020": [700.0, 3.5, 0.0]}},
                        {"A": {"2020": [790.0, 3.5, 2.0]}, "B": {"2020": [600.0, 3.5, 120.0]},
                         "C": {"2020": [650.0, 3.2, 0.0]}})
    deltas, _ = R.paired_cost_deltas(side, "value_arm")
    carbon, excluded = R.paired_carbon_saved(side, "value_arm", deltas)
    assert carbon == {("A", 2020): 10.0}
    assert excluded["unpriced_kwh_differs"] == 1 and excluded["different_days"] == 1
    out = R.verdict_for({"household_side": side}, "value_arm")
    assert out["carbon_household_years_measured"] == 1
    outcomes = R.outcomes_for(deltas, 0, carbon)
    assert sorted((o.carbon_kg_saved for o in outcomes), key=lambda v: v is None) == [10.0, None, None]


def test_an_artefact_without_the_carbon_column_leaves_carbon_unmeasured_not_zero():
    side = _side({"A": {"2020": [500.0, 3.0]}}, {"A": {"2020": [490.0, 3.0]}}, {"A": "resi"})
    deltas, _ = R.paired_cost_deltas(side, "value_arm")
    carbon, excluded = R.paired_carbon_saved(side, "value_arm", deltas)
    assert carbon == {} and excluded["column_absent"] == 1
    assert all(o.carbon_kg_saved is None for o in R.outcomes_for(deltas, 0, carbon))


def test_the_run_emits_kg_per_customer_year_and_names_the_kwh_no_factor_priced():
    from tools.run_price_ladder import _kg_co2_by_customer_year
    records = [
        {"customer_id": "A", "settlement_date": "2020-01-01", "settlement_period": 1,
         "commodity": "electricity", "consumption_kwh": 2.0},
        {"customer_id": "A", "settlement_date": "2020-01-01", "settlement_period": 2,
         "commodity": "electricity", "consumption_kwh": 1.0},
        {"customer_id": "A", "settlement_date": "2020-01-01", "settlement_period": 3,
         "commodity": "electricity", "consumption_kwh": 4.0},   # no intensity: unpriced
        {"customer_id": "A", "settlement_date": "2022-03-01", "settlement_period": 1,
         "commodity": "gas", "consumption_kwh": 10.0},          # no 2022 factor: unpriced
        {"customer_id": "A", "settlement_date": "2021-03-01", "settlement_period": 1,
         "commodity": "gas", "consumption_kwh": 10.0},
    ]
    g = {1: 200.0, 2: 100.0, 3: None}
    out = _kg_co2_by_customer_year(records, intensity_at=lambda d, p: g[p],
                                   gas_factor=lambda y: None if y == 2022 else 0.2)
    assert out["A"]["2020"] == [0.5, 0.007, 4.0]
    assert out["A"]["2022"] == [0.0, 0.01, 10.0]
    assert out["A"]["2021"] == [2.0, 0.01, 0.0]


def test_the_run_s_default_lookups_price_a_real_period_and_refuse_2022_gas():
    from tools.run_price_ladder import _kg_co2_by_customer_year
    out = _kg_co2_by_customer_year([
        {"customer_id": "A", "settlement_date": "2023-06-01", "settlement_period": 24,
         "commodity": "electricity", "consumption_kwh": 1.0},
        {"customer_id": "A", "settlement_date": "2022-06-01", "settlement_period": 24,
         "commodity": "gas", "consumption_kwh": 1.0}])
    kg, _mwh, unpriced = out["A"]["2023"]
    assert 0.0 < kg < 1.0 and unpriced == 0.0
    assert out["A"]["2022"][2] == 1.0


def test_the_run_s_own_rows_are_read_a_folded_day_at_its_mean_not_its_last_period():
    """DEFECT (20261211a): the run's rows are `RecordTable` Rows, a Mapping and not a dict, and the
    segment and carbon folds gated on `isinstance(record, dict)`, so both wrote `{}` and every
    household-year was excluded as `segment_not_on_the_book`. And a day-folded row carries the
    day's LAST period, so pricing its kWh at that one half-hour misstates the day."""
    from simulation.record_table import RecordTable
    from tools.run_price_ladder import _kg_co2_by_customer_year, _segment_by_customer
    table = RecordTable([
        {"customer_id": "A", "settlement_date": "2020-01-01", "settlement_period": 4,
         "settlement_periods_folded": 4, "commodity": "electricity", "consumption_kwh": 8.0,
         "segment": "resi"},
        {"customer_id": "B", "settlement_date": "2020-01-01", "settlement_period": 4,
         "settlement_periods_folded": 4, "commodity": "electricity", "consumption_kwh": 8.0,
         "segment": "SME"}])
    assert _segment_by_customer(table) == {"A": "resi", "B": "SME"}
    g = {1: 100.0, 2: 200.0, 3: None, 4: 300.0}
    out = _kg_co2_by_customer_year(table, intensity_at=lambda d, p: g[p], gas_factor=lambda y: 0.2)
    # Mean of the priced periods is 200 g; one period in four is unpriced, so 6 kWh at 200 g.
    assert out["A"]["2020"] == [1.2, 0.008, 2.0]


def _pay_rows(cid, months, method="direct_debit", level=True, asked=100.0, billed=80.0, paid=True,
              debt_meter=False):
    return [(cid, m, method, debt_meter, billed, asked, f"{m}-05", level, paid) for m in months]


def test_the_payment_fold_takes_every_branch_and_each_means_what_it_says():
    """One control over the whole partition: a whole-year level DD (certainty measured, a raise counted,
    an advance accrued), a year that mixes in a bill paid on receipt (certainty None), standard credit
    and a chosen meter counting as control while a debt meter does not, and a failed DD counted."""
    from tools.run_price_ladder import _payment_by_customer_year as fold
    rows = (_pay_rows("A", ["2020-01", "2020-02"], asked=100.0)
            + _pay_rows("A", ["2020-03"], asked=130.0)
            + _pay_rows("B", ["2020-01"]) + _pay_rows("B", ["2020-02"], method="standard_credit",
                                                       level=False, asked=80.0)
            + _pay_rows("C", ["2020-01"], method="prepayment", level=False, asked=80.0)
            + _pay_rows("C", ["2020-02"], method="prepayment", level=False, asked=80.0, debt_meter=True)
            + _pay_rows("D", ["2020-01"], paid=False))
    out = fold(rows)
    a, b, c, d = (out[k]["2020"] for k in "ABCD")
    assert a[0] == 0b111 and a[1] == 0 and a[2] == 30.0
    assert a[3] == 20.0 + 40.0 + 90.0          # balances 20, 40, 90 at each month end
    assert b[2] is None and b[1] == 1           # a receipt month: certainty unmeasured, one control month
    assert c[1] == 1 and c[2] is None           # chosen meter counts, the debt meter does not
    assert d[4] == 1 and d[3] == 0.0            # a returned DD is a miss, and arrears are no advance
    assert fold(None) is None and fold([]) == {}


def test_payment_needs_pair_only_on_the_same_bill_months_and_are_arm_minus_control():
    paid = {k: {"2020": [500.0, 3.0]} for k in "ABC"}
    side = _side(paid, {k: {"2020": [490.0, 3.0]} for k in paid}, {k: "resi" for k in paid})
    side["control_arm"]["household_payment_by_customer_year"] = {
        "A": {"2020": [0b11, 0, 10.0, 50.0, 0]}, "B": {"2020": [0b11, 0, None, 50.0, 0]},
        "C": {"2020": [0b11, 0, 0.0, 0.0, 0]}}
    side["value_arm"]["household_payment_by_customer_year"] = {
        "A": {"2020": [0b11, 12, 4.0, 20.0, 1]}, "B": {"2020": [0b11, 0, 0.0, 60.0, 0]},
        "C": {"2020": [0b01, 0, 0.0, 0.0, 0]}}
    deltas, _ = R.paired_cost_deltas(side, "value_arm")
    needs, excluded = R.paired_payment_needs(side, "value_arm", deltas)
    assert needs[("A", 2020)] == {"cash_flow_gbp_months": -30.0, "downside_surprise_gbp": -6.0,
                                  "control_years": 1.0, "missed_dd_events": 1.0}
    assert needs[("B", 2020)]["downside_surprise_gbp"] is None and needs[("B", 2020)]["cash_flow_gbp_months"] == 10.0
    assert ("C", 2020) not in needs and excluded["different_bill_months"] == 1
    assert excluded["certainty_not_whole_year_level"] == 1
    v = R.verdict_for({"household_side": side}, "value_arm")
    assert v["payment_household_years_measured"] == 2


def test_an_artefact_without_payment_rows_leaves_those_needs_unmeasured_not_zero():
    paid = {"A": {"2020": [500.0, 3.0]}}
    side = _side(paid, {"A": {"2020": [490.0, 3.0]}}, {"A": "resi"})
    deltas, _ = R.paired_cost_deltas(side, "value_arm")
    needs, excluded = R.paired_payment_needs(side, "value_arm", deltas)
    assert needs == {} and excluded["column_absent"] == 1
    (o,) = R.outcomes_for(deltas, 0, None, needs)
    assert o.cash_flow_gbp_months is None and o.control_years is None and o.downside_surprise_gbp is None


def test_the_floor_basket_leg_takes_every_branch_and_can_only_ever_say_breach():
    """One control over the whole partition: a new shortfall and a deepened one breach (the gas leg
    `Ag` reads household `A`'s record), a lifted and an unchanged one do not, and a year with no
    breach stays None, never False, because the heating and self-disconnection legs are unmeasured.
    Named mutations: drop the household_of lookup and `Ag` stops breaching; return False for
    no-breach and the None leg fires; credit a lift and the `lifted` leg fires."""
    ids = ["A", "Ag", "B", "C", "D"]
    paid = {k: {"2020": [500.0, 3.0]} for k in ids}
    side = _side(paid, {k: {"2020": [510.0, 3.0]} for k in ids}, {k: "resi" for k in ids})
    side["control_arm"]["household_basket_gone_without_by_household_year"] = {
        "B": {"2020": 40.0}, "C": {"2020": 60.0}, "D": {"2020": 25.0}}
    side["value_arm"]["household_basket_gone_without_by_household_year"] = {
        "A": {"2020": 12.0}, "B": {"2020": 55.0}, "C": {"2020": 20.0}, "D": {"2020": 25.0}}
    deltas, _ = R.paired_cost_deltas(side, "value_arm")
    floor, counts = R.paired_floor_breach(side, "value_arm", deltas)
    assert floor == {("A", 2020): True, ("Ag", 2020): True, ("B", 2020): True}
    assert counts == {"column_absent": 0, "new": 2, "deepened": 1, "lifted": 1, "unchanged": 1}
    outs = {o.draw.customer_id: o for o in R.outcomes_for(deltas, 0, None, None, floor)}
    assert outs["A"].new_floor_breach is True and outs["C"].new_floor_breach is None
    v = R.verdict_for({"household_side": side}, "value_arm")
    assert v["verdict"] == H.WORSE and v["breaches"] and v["floor_basket_household_years"] == counts


def test_without_a_basket_breach_the_floor_stays_unmeasured_and_an_old_run_is_counted_absent():
    paid = {"A": {"2020": [500.0, 3.0]}}
    side = _side(paid, {"A": {"2020": [490.0, 3.0]}}, {"A": "resi"})
    deltas, _ = R.paired_cost_deltas(side, "value_arm")
    floor, counts = R.paired_floor_breach(side, "value_arm", deltas)
    assert floor == {} and counts["column_absent"] == 1
    for arm in ("control_arm", "value_arm"):
        side[arm]["household_basket_gone_without_by_household_year"] = {}
    v = R.verdict_for({"household_side": side}, "value_arm")
    assert v["verdict"] == H.CANNOT_TELL and "floor" in v["reason"]
    assert v["floor_basket_household_years"]["unchanged"] == 1


def test_household_side_folds_the_run_s_floor_record_and_keeps_an_old_run_none():
    from tools.run_price_ladder import _basket_gone_without as fold
    rec = {"data_regime": "synthetic",
           "households": {"C1": {"2022": {"basket_gone_without_gbp": 184.2, "leg_months_short": 3}}}}
    assert fold(rec) == {"C1": {"2022": 184.2}}
    assert fold(None) is None and fold({"households": {}}) == {}

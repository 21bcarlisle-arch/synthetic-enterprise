"""EP5: the run keeps each month's BOOKED electricity cost, so S2-b is graded month by month.

Defect this catches: a month with records that the run's output carries no booked cost for. The
seat's 11 Dec grade could not read S2-b because it believed no booked-by-month figure was kept.
"""
import datetime

import pytest

from company.interfaces.sim_interface import SettlementRunFeed
from company.regulatory.settlement_reconciliation import settlement_position
from simulation.run_phase4c_on_phase2b import ep5_cost_by_month
from simulation.settlement_run_series import build_settlement_revision_log


def _records():
    out = []
    for month in ("2022-01", "2022-02", "2024-11", "2025-04"):
        for cid, cost in (("A1", 30.0), ("B2", 10.0)):
            out.append({"customer_id": cid, "settlement_date": f"{month}-15",
                        "consumption_kwh": 100.0, "wholesale_cost_gbp": cost})
    out.append({"customer_id": "A1", "settlement_date": "2025-04-20", "commodity": "gas",
                "consumption_kwh": 50.0, "wholesale_cost_gbp": 99.0})
    return out


def _kept(records=None):
    records = records or _records()
    elec = [r for r in records if r.get("commodity", "electricity") != "gas"]
    _, by_month, _ = build_settlement_revision_log(elec, [], value_field="wholesale_cost_gbp",
                                                   meter_type="non_HH")
    feed = SettlementRunFeed(by_month)
    position = settlement_position(records, settlement_runs=feed)
    return ep5_cost_by_month(position, feed, records), position


def test_every_month_with_records_keeps_its_booked_cost():
    kept, position = _kept()
    assert set(kept["booked_by_month"]) == {"2022-01", "2022-02", "2024-11", "2025-04"}
    for month, row in kept["booked_by_month"].items():
        assert row["booked_cost_gbp"] is not None, month
        assert row["run"], month
    total = sum(r["booked_cost_gbp"] for r in kept["booked_by_month"].values())
    assert total == pytest.approx(position["booked_cost_gbp"], abs=0.02)


def test_the_partition_is_reachable_an_rf_month_and_a_provisional_month_both_occur():
    kept, _ = _kept()
    runs = {r["run"] for r in kept["booked_by_month"].values()}
    assert "RF" in runs and runs - {"RF"}, runs


def test_the_runs_kept_are_only_those_published_by_the_close():
    kept, _ = _kept()
    close = datetime.date.fromisoformat(kept["as_at"])
    for month, runs in kept["runs_by_month"].items():
        assert runs, month
        assert all(datetime.date.fromisoformat(r["published_on"]) <= close for r in runs), month
    assert kept["runs_by_month"]["2022-01"][-1]["run"] == "RF"


def test_each_account_keeps_its_monthly_electricity_cost_and_gas_is_not_counted():
    kept, _ = _kept()
    assert kept["cost_by_account_month"]["A1"]["2022-01"] == pytest.approx(30.0)
    assert kept["cost_by_account_month"]["B2"]["2025-04"] == pytest.approx(10.0)
    assert kept["cost_by_account_month"]["A1"]["2025-04"] == pytest.approx(30.0)


def test_a_month_the_close_did_not_book_is_refused_by_name():
    _, position = _kept()
    gappy = dict(position, months=[m for m in position["months"] if m["month"] != "2022-02"])
    elec = [r for r in _records() if r.get("commodity", "electricity") != "gas"]
    _, by_month, _ = build_settlement_revision_log(elec, [], value_field="wholesale_cost_gbp",
                                                   meter_type="non_HH")
    with pytest.raises(ValueError, match="2022-02"):
        ep5_cost_by_month(gappy, SettlementRunFeed(by_month), _records())


def test_a_provisional_month_keeps_the_run_cost_not_the_records_cost():
    from types import SimpleNamespace as E
    records = [r for r in _records() if r.get("commodity", "electricity") != "gas"]
    d = datetime.date
    feed = SettlementRunFeed({
        "2022-01": [E(run="RF", publication_date=d(2023, 3, 1), value=40.0)],
        "2022-02": [E(run="RF", publication_date=d(2023, 4, 1), value=40.0)],
        "2024-11": [E(run="R1", publication_date=d(2024, 12, 20), value=43.0)],
        "2025-04": [E(run="initial", publication_date=d(2025, 4, 16), value=37.5)],
    })
    kept = ep5_cost_by_month(settlement_position(records, settlement_runs=feed), feed, records)
    assert kept["booked_by_month"]["2024-11"] == {
        "run": "R1", "booked_cost_gbp": 43.0, "records_cost_gbp": 40.0}
    assert kept["booked_by_month"]["2025-04"]["booked_cost_gbp"] == 37.5
    assert kept["booked_by_month"]["2022-01"]["booked_cost_gbp"] == 40.0

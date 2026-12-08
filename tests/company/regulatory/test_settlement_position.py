"""EP5 step 1: the close stamps each month's electricity cost with the Elexon run it stood on.

Each test names the defect it exists to catch.
"""

from __future__ import annotations

from datetime import date

from company.regulatory.settlement_reconciliation import (
    ELEXON_RUN_MONTHS,
    run_reached,
    settlement_position,
)


def _month_records(first: date, months: int, commodity: str = "electricity") -> list[dict]:
    out = []
    for i in range(months):
        idx = first.month - 1 + i
        out.append({
            "settlement_date": f"{first.year + idx // 12:04d}-{idx % 12 + 1:02d}-15",
            "wholesale_cost_gbp": 10.0,
            "commodity": commodity,
        })
    return out


def test_every_stage_of_the_partition_can_be_taken():
    """Defect: a position that stamps everything final (or everything provisional) passes any
    one-leg test. Over a span longer than RF, one close must show RF, an interim run and pre-SF."""
    span = ELEXON_RUN_MONTHS["RF"] + 4
    position = settlement_position(_month_records(date(2023, 1, 1), span))
    runs = {m["run"] for m in position["months"]}
    assert "RF" in runs and None in runs and runs & {"SF", "R1", "R2", "R3"}
    assert 0 < position["provisional_months"] < span
    interim = [m for m in position["months"] if m["run"] in {"SF", "R1", "R2", "R3"}]
    assert interim and all(m["provisional"] for m in interim)
    assert not any(m["provisional"] for m in position["months"] if m["run"] == "RF")


def test_a_decade_old_month_is_final_on_rf_not_waiting_on_a_dispute_run():
    """Defect: DF (28 months, disputes only) treated as a scheduled stage, so every ordinary
    month older than 28 months reads as a further, never-ending true-up."""
    position = settlement_position(_month_records(date(2016, 1, 1), 120))
    assert position["months"][0]["run"] == "RF"
    assert not position["months"][0]["provisional"]
    assert position["provisional_months"] < ELEXON_RUN_MONTHS["RF"] + 2


def test_a_month_is_final_exactly_when_its_last_day_has_reached_rf():
    """Defect: RF read as 28 (DF, the dispute run) or as 'within the year'. The boundary is
    the timetable's own RF, read from the one mapping."""
    rf = ELEXON_RUN_MONTHS["RF"]
    last_day = date(2024, 3, 31)
    on_time = date(2024 + (3 + rf - 1) // 12, (3 + rf - 1) % 12 + 1, 31)
    assert run_reached(last_day, on_time) == "RF"
    assert run_reached(last_day, date.fromordinal(on_time.toordinal() - 1)) == "R3"
    assert run_reached(last_day, last_day) is None


def test_gas_is_never_stamped_with_an_electricity_run():
    """Defect: gas cost carried on Elexon's timetable. It reconciles under the UNC and is
    counted apart, named as a gap."""
    position = settlement_position(
        _month_records(date(2024, 1, 1), 3, "gas") + _month_records(date(2024, 1, 1), 3)
    )
    assert position["gas_cost_gbp"] == 30.0
    assert position["total_cost_gbp"] == 30.0
    assert position["gas_position"].startswith("GAP")


def test_the_close_carries_the_position_beside_its_pnl():
    """Defect: the position computed and never reached by the live close."""
    from company.finance.accounting_close import close_the_books

    records = [{
        "customer_id": "C1", "settlement_date": "2024-01-15", "settlement_period": 1,
        "wholesale_cost_gbp": 1.0, "consumption_kwh": 1.0, "unit_rate_gbp_per_mwh": 100.0,
    }]
    books = close_the_books(records, [])
    position = books.meta["settlement_position"]
    assert position["months"] == [
        {"month": "2024-01", "run": None, "provisional": True, "wholesale_cost_gbp": 1.0}
    ]

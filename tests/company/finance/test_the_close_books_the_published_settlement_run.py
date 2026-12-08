"""EP5 step 2: the close books each month's electricity cost at the latest Elexon run published by
the close, and each revision lands on its publication day.

The defect these exist to catch: the close booking the world's final settled cost (RF) months
before any supplier could hold it.
"""
from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

from company.finance.accounting_close import close_the_books
from company.interfaces.sim_interface import SettlementRunFeed
from company.regulatory.settlement_reconciliation import settlement_true_ups


class _NoProvisionModel:
    @staticmethod
    def build_payment_behaviour(bills):
        return {}


def _ev(run, day, value):
    return SimpleNamespace(run=run, publication_date=dt.date.fromisoformat(day), value=value)


# The records carry the world's true cost: 100 for March 2024 (RF settles there).
RECORDS = [
    {"customer_id": "C1", "settlement_date": "2024-03-31", "settlement_period": 1,
     "consumption_kwh": 400.0, "wholesale_cost_gbp": 100.0, "unit_rate_gbp_per_mwh": 250.0,
     "commodity": "electricity"},
    {"customer_id": "C1g", "settlement_date": "2024-03-31", "settlement_period": 1,
     "consumption_kwh": 900.0, "wholesale_cost_gbp": 40.0, "unit_rate_gbp_per_mwh": 44.0,
     "commodity": "gas"},
]
FEED = SettlementRunFeed({"2024-03": [
    _ev("initial", "2024-03-31", 104.0), _ev("R1", "2024-05-31", 102.8),
    _ev("R2", "2024-07-31", 101.5), _ev("R3", "2024-10-31", 100.7), _ev("RF", "2025-05-31", 100.0),
]})


def _booked(as_at):
    return 100.0 + sum(t["amount_gbp"] for t in settlement_true_ups(RECORDS, FEED, as_at))


def test_the_booked_cost_moves_on_a_run_day_and_on_no_other_day():
    # Over the whole partition: initial, every interim run, RF, and the day before each.
    days = {"2024-03-31": 104.0, "2024-05-31": 102.8, "2024-07-31": 101.5,
            "2024-10-31": 100.7, "2025-05-31": 100.0}
    for text, cost in days.items():
        day = dt.date.fromisoformat(text)
        assert round(_booked(day), 6) == cost
        if text != "2024-03-31":
            before = round(_booked(day - dt.timedelta(days=1)), 6)
            assert before != cost and before in days.values()
    assert _booked(dt.date(2024, 3, 30)) == 100.0  # no run yet: nothing to book but the records


def test_the_close_books_the_published_run_and_leaves_gas_alone():
    books = close_the_books(RECORDS, [], payment_model=_NoProvisionModel, settlement_runs=FEED)
    # Close on 2024-04-01: only the initial run is published. Electricity at 104, gas at 40.
    assert round(books.pnl["wholesale_cost_gbp"], 6) == 144.0
    month = books.meta["settlement_position"]["months"][0]
    assert month["booked_run"] == "initial" and month["booked_cost_gbp"] == 104.0
    true_ups = [e for e in books.events if e.get("settlement_run")]
    assert [e["timestamp"] for e in true_ups] == ["2024-03-31"]


def test_without_a_feed_the_close_is_unchanged():
    books = close_the_books(RECORDS, [], payment_model=_NoProvisionModel)
    assert round(books.pnl["wholesale_cost_gbp"], 6) == 140.0
    assert "booked_cost_gbp" not in books.meta["settlement_position"]

"""EP5 step 3: the per-customer arm reads each month's electricity cost at the run the close books.

The defect these exist to catch: per-customer margins (and the CLV built on them) holding the
world's final settled (RF) cost while the close holds the run Elexon had published, which is
advantage by access. The book-level true-up is spread pro rata to each account's cost in the month.
"""
from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

import pytest

from company.interfaces.sim_interface import SettlementRunFeed, UnpublishedSettlementRun
from company.regulatory.settlement_reconciliation import (
    records_at_booked_cost,
    settlement_true_ups,
)
from saas.reporting.annual_report import apply_settlement_true_ups, extract_report_data


def _ev(run, day, value):
    return SimpleNamespace(run=run, publication_date=dt.date.fromisoformat(day), value=value)


def _rec(cid, day, cost, commodity="electricity"):
    return {"customer_id": cid, "settlement_date": day, "settlement_period": 1,
            "consumption_kwh": 100.0, "unit_rate_gbp_per_mwh": 200.0, "wholesale_cost_gbp": cost, "revenue_gbp": cost + 20.0,
            "margin_gbp": 20.0, "net_margin_gbp": 15.0, "capital_cost_gbp": 5.0,
            "commodity": commodity}


# March 2023 has reached RF by the 2024-06-01 close; May 2024 is on its initial run (+4%).
RECORDS = [
    _rec("A", "2023-03-15", 60.0), _rec("B", "2023-03-15", 40.0),
    _rec("A", "2024-05-15", 30.0), _rec("B", "2024-05-31", 70.0),
    _rec("Ag", "2024-05-15", 50.0, commodity="gas"),
]
FEED = SettlementRunFeed({
    "2023-03": [_ev("initial", "2023-03-31", 103.0), _ev("RF", "2024-05-31", 100.0)],
    "2024-05": [_ev("initial", "2024-05-31", 104.0)],
})


def test_the_accounts_carry_exactly_the_true_ups_the_close_books():
    booked = records_at_booked_cost(RECORDS, FEED)
    book_level = sum(t["amount_gbp"] for t in settlement_true_ups(RECORDS, FEED))
    moved = sum(b["wholesale_cost_gbp"] - r["wholesale_cost_gbp"] for r, b in zip(RECORDS, booked))
    assert book_level and round(moved, 9) == round(book_level, 9) == 4.0
    # Pro rata: A holds 30 of May's 100, so 30% of the +4.
    assert round(booked[2]["wholesale_cost_gbp"], 9) == 31.2
    assert round(booked[3]["margin_gbp"], 9) == 20.0 - 2.8
    assert round(booked[3]["net_margin_gbp"], 9) == 15.0 - 2.8


def test_rf_months_and_gas_are_the_same_objects_and_nothing_is_mutated():
    snapshot = [dict(r) for r in RECORDS]
    booked = records_at_booked_cost(RECORDS, FEED)
    # Over the partition: RF month untouched, provisional electricity copied, gas untouched.
    assert booked[0] is RECORDS[0] and booked[1] is RECORDS[1]
    assert booked[2] is not RECORDS[2] and booked[3] is not RECORDS[3]
    assert booked[4] is RECORDS[4]
    assert RECORDS == snapshot  # the close posts these and adds the true-ups itself


def test_the_customer_value_view_reads_the_booked_cost():
    from company.analytics.customer_value_view import build_customer_value_view
    customers = [{"customer_id": c, "commodity": "electricity", "segment": "resi",
                  "acquisition_date": "2023-01-01"}
                 for c in ("A", "B")] + [{"customer_id": "Ag", "commodity": "gas", "segment": "resi",
                                          "acquisition_date": "2023-01-01"}]
    with_feed = build_customer_value_view(RECORDS, customers, 0.0, settlement_runs=FEED)
    without = build_customer_value_view(RECORDS, customers, 0.0)
    assert without.settlement_true_up_by_customer == {}
    shares = with_feed.settlement_true_up_by_customer
    assert {k: round(v, 9) for k, v in shares.items()} == {"A": 1.2, "B": 2.8}
    gross = lambda view, cid: view.cost_to_serve["by_customer"][cid]["margin_gbp"]  # noqa: E731
    assert round(gross(without, "B") - gross(with_feed, "B"), 9) == 2.8


def test_the_report_per_customer_pnl_subtracts_the_account_share():
    import inspect
    pnl = {"B": {"gross": 40.0, "net": 30.0}, "A": {"gross": 40.0, "net": 30.0}}
    comm = {"B": {"electricity": {"gross": 40.0, "net": 30.0}, "gas": {"gross": 9.0, "net": 9.0}}}
    apply_settlement_true_ups(pnl, comm, {"B": 2.8, "Z": 1.0})
    assert round(pnl["B"]["gross"], 9) == 37.2 and round(pnl["B"]["net"], 9) == 27.2
    assert pnl["A"] == {"gross": 40.0, "net": 30.0}
    assert round(comm["B"]["electricity"]["gross"], 9) == 37.2 and comm["B"]["gas"]["gross"] == 9.0
    # The extractor is what builds the published per-customer P&L; it must apply the shares.
    assert "apply_settlement_true_ups(" in inspect.getsource(extract_report_data)


class _TripwireFeed(SettlementRunFeed):
    """A feed that refuses any ask dated after the close, as a supplier's inbox would."""

    def __init__(self, events_by_month, close):
        super().__init__(events_by_month)
        self._close = close

    def published(self, month, as_of):
        if as_of > self._close:
            raise UnpublishedSettlementRun(f"asked for {month} as of {as_of}, after the close {self._close}")
        return super().published(month, as_of)


def test_a_per_customer_read_past_its_close_is_refused():
    # The records run to 2024-05-31, so with no as_at the arm closes on 2024-06-01. A close
    # on 2024-05-30 must read only what was published by then: an arm that ignored as_at
    # (and so reached the RF for March 2023 and May's initial run) trips the wire.
    close = dt.date(2024, 5, 30)
    wire = _TripwireFeed({
        "2023-03": [_ev("initial", "2023-03-31", 103.0), _ev("RF", "2024-05-31", 100.0)],
        "2024-05": [_ev("initial", "2024-05-31", 104.0)],
    }, close)
    records_at_booked_cost(RECORDS, wire, as_at=close)  # within the close: answered
    with pytest.raises(UnpublishedSettlementRun):  # the refusal can fire
        records_at_booked_cost(RECORDS, wire)


def test_an_accounts_month_moves_on_the_publication_day_of_a_later_run():
    # March 2023: initial (+3%) published 2023-03-31, RF (back to the records) on 2024-05-31.
    day_before = records_at_booked_cost(RECORDS, FEED, as_at=dt.date(2024, 5, 30))
    on_the_day = records_at_booked_cost(RECORDS, FEED, as_at=dt.date(2024, 5, 31))
    assert round(day_before[0]["wholesale_cost_gbp"], 9) == 61.8  # A's 60 at the initial run
    assert round(day_before[0]["margin_gbp"], 9) == 20.0 - 1.8
    assert on_the_day[0]["wholesale_cost_gbp"] == 60.0  # RF published: the records' own cost
    # Before its first run a month carries the records' cost (no run to book; see the finding).
    assert day_before[2] is RECORDS[2]
    assert round(on_the_day[2]["wholesale_cost_gbp"], 9) == 31.2

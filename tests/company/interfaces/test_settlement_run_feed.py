"""The settlement seam answers only for runs Elexon had published by the date asked (EP5 step 2).

The defect each control names: a close that reads a run before its publication date books cost
truth no supplier could hold yet -- advantage by access.
"""
import datetime as dt
from types import SimpleNamespace

import pytest

from company.interfaces.sim_interface import (
    SettlementRunFeed,
    StubSimInterface,
    UnpublishedSettlementRun,
)


def _ev(run, day, value):
    return SimpleNamespace(run=run, publication_date=dt.date.fromisoformat(day), value=value)


FEED = SettlementRunFeed({"2024-03": [
    _ev("initial", "2024-03-31", 1000.0),
    _ev("R1", "2024-05-31", 990.0),
    _ev("R2", "2024-07-31", 980.0),
    _ev("R3", "2024-10-31", 973.0),
    _ev("RF", "2025-05-31", 967.0),
]})


def test_a_run_is_readable_from_its_publication_day_and_not_the_day_before():
    # The partition in one control: before any run, on a run's day, and the day before it.
    assert FEED.published("2024-03", dt.date(2024, 3, 30)) == []
    assert [r["run"] for r in FEED.published("2024-03", dt.date(2024, 5, 30))] == ["initial"]
    assert [r["run"] for r in FEED.published("2024-03", dt.date(2024, 5, 31))] == ["initial", "R1"]
    assert len(FEED.published("2024-03", dt.date(2025, 5, 31))) == 5


def test_a_read_of_an_unpublished_run_fails_naming_its_date():
    assert FEED.run_cost("2024-03", "R1", dt.date(2024, 5, 31)) == 990.0
    with pytest.raises(UnpublishedSettlementRun, match="2025-05-31"):
        FEED.run_cost("2024-03", "RF", dt.date(2025, 5, 30))


def test_the_seam_read_returns_the_latest_published_run_and_needs_a_date():
    iface = StubSimInterface(settlement_runs=FEED)
    at = iface.get_settlement_data("BOOK", "2024-03-15", as_of="2024-11-01")
    assert at["latest_run"] == "R3" and at["cost"] == 973.0 and at["available"]
    undated = iface.get_settlement_data("BOOK", "2024-03-15")
    assert undated["available"] is False and "as_of is required" in undated["reason"]

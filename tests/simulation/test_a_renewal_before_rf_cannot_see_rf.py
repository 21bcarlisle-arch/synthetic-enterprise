"""EP5 item 3: the prior-term margin a renewal is handed reads each month at the run published by then.

A 12-month term ends and is renewed the next day. No month of it has reached RF, which comes about
14 months after the month (`docs/market_research/elexon_settlement_run_timetable_verified.md`, "What
a supplier holds at a renewal"). `InLoopSettlementRuns` holds the book's estimate-to-true ratio per
month from the supplier's own bills, and answers with the run published by the date asked.
"""
from __future__ import annotations

import calendar
import datetime as dt

from simulation.settlement_run_series import InLoopSettlementRuns


def _term(ratio: float, year: int = 2022) -> tuple[list[dict], list[dict]]:
    """One account's 12 months: 100 kWh true per month, billed on an estimate at `ratio`."""
    rows, bills = [], []
    for m in range(1, 13):
        end = f"{year}-{m:02d}-{calendar.monthrange(year, m)[1]:02d}"
        rows.append({"settlement_date": end, "consumption_kwh": 100.0})
        bills.append({"period_end": end, "billing_basis": "estimated",
                      "estimated_consumption_kwh": 100.0 * ratio})
    return rows, bills


COST = {f"2022-{m:02d}": 60.0 for m in range(1, 13)}
RENEWAL = dt.date(2023, 1, 1)


def test_a_renewal_before_the_terms_rf_run_reads_no_rf_and_one_after_reads_rf():
    """DEFECT: the renewal is handed the term's final (RF) margin, which no supplier holds for 14
    months. MUTATION: `run_held` returning `runs[-1]` (the last run, RF, whatever the date) reds
    the first assertion; returning `runs[0]` (the initial, never revised) reds the last."""
    feed = InLoopSettlementRuns()
    feed.observe("C1", *_term(1.05))
    held = {m: str(feed.run_held(m, RENEWAL).run) for m in COST}
    assert "RF" not in held.values(), held
    # The whole partition is reachable at this one renewal, oldest months furthest on.
    assert {"initial", "R1", "R2", "R3"} <= set(held.values()), held
    assert feed.booked_margin(100.0, COST, RENEWAL) < 100.0
    after_rf = dt.date(2024, 3, 1)
    assert {str(feed.run_held(m, after_rf).run) for m in COST} == {"RF"}
    assert abs(feed.booked_margin(100.0, COST, after_rf) - 100.0) < 1e-9


def test_the_open_share_at_renewal_is_the_pages_045():
    """DEFECT: the fractions do not follow the timetable the page computes from. The page's figure
    is (2 x 1 + 2 x 0.691 + 3 x 0.382 + 5 x 0.175) / 12 = 0.45 of the initial-to-RF gap.
    MUTATION: reading each month's run at its own month end (the initial throughout) gives 1.0."""
    feed = InLoopSettlementRuns()
    feed.observe("C1", *_term(1.10))
    share = sum((feed.booked_fraction(m, RENEWAL) - 1.0) / 0.10 for m in COST) / 12
    assert abs(share - 0.45) < 0.005, share


def test_a_month_is_the_books_ratio_and_is_kept_from_its_first_read():
    """DEFECT: one account's estimate sets the month for the whole book, or a later account's term
    rewrites a figure a renewal already read. MUTATION: dropping the `_kept` cache moves the
    second reading; taking the last observer's ratio gives 1.10, not the pooled 1.05."""
    feed = InLoopSettlementRuns()
    feed.observe("C1", *_term(1.10))
    feed.observe("C2", *_term(1.00))
    first = feed.booked_fraction("2022-12", RENEWAL)
    assert abs(first - 1.05) < 1e-9
    feed.observe("C3", *_term(0.90))
    assert feed.booked_fraction("2022-12", RENEWAL) == first


def test_a_month_split_across_two_terms_is_held_once():
    """DEFECT: a month settled in two terms counts its first part twice. MUTATION: adding the
    second observation's estimate without removing the first's gives a ratio above 1.0 here."""
    feed = InLoopSettlementRuns()
    feed.observe("C1", [{"settlement_date": "2022-06-15", "consumption_kwh": 50.0}],
                 [{"period_end": "2022-06-15", "billing_basis": "estimated",
                   "estimated_consumption_kwh": 80.0}])
    feed.observe("C1", [{"settlement_date": "2022-06-30", "consumption_kwh": 50.0}],
                 [{"period_end": "2022-06-30", "billing_basis": "actual"}])
    assert feed.booked_fraction("2022-06", dt.date(2022, 7, 1)) == 1.0

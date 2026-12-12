"""The incoming occupier's bills do not estimate, or catch up, the owner's void days.

Defect this guards (B7/D48, `docs/staging/SEAT_FINDING_VOID_DAYS_ARE_ESTIMATED_ON_THE_INCOMING_OCCUPIERS_ACCOUNT_2026-12-12.md`):
`build_monthly_bills` partitions every row of an `OCC-` account from the move date. A void month with
no read was estimated at the registry EAC, a month straddling the void's end was estimated over the
void days too, and both joined the occupier's estimated run, so their first actual read netted the
owner's days against them. Law: void energy is the owner's, never the incoming tenant's
(home_moves.md s.8.9; back_billing_and_liability.md s.9.1).

`void_days_to_owner` (`DecisionPolicy.bill_void_days_to_the_owner`, default off). On, no estimate on
the occupier's bills covers a void day. Off, the bills are what they were.

The book: a void from 1 December 2022 to 10 January 2023 (December wholly void, January straddling
the void's end), the occupier from 11 January, February read. The opening estimate is a fixed rate a
day over the period it is asked for, so the period it was asked for can be read off the bill.
"""

from __future__ import annotations

import calendar
import json
from dataclasses import dataclass
from datetime import date

import pytest

from company.billing.monthly_bill_assembly import build_monthly_bills

KWH_PER_DAY = 10.0
RATE = 250.0
SC = 0.5
USED_PER_DAY = 9.0
OCCUPIED_FROM = date(2023, 1, 11)


@pytest.fixture(autouse=True)
def _a_fixed_daily_opening_estimate(monkeypatch):
    monkeypatch.setattr(
        "company.billing.monthly_bill_assembly.opening_estimate_kwh",
        lambda _c, _d, start, end: KWH_PER_DAY * ((end - start).days + 1))
    monkeypatch.setattr(
        "company.billing.monthly_bill_assembly.get_customer",
        lambda cid: {"segment": "resi", "commodity": "electricity"})


def _row(cid, day, void):
    if void:
        return {"customer_id": cid, "settlement_date": day.isoformat(), "settlement_period": 1,
                "consumption_kwh": 0.0, "unit_rate_gbp_per_mwh": RATE, "revenue_gbp": SC,
                "standing_charge_gbp": SC, "void_owner_charge_gbp": SC,
                "wholesale_cost_gbp": 0.0, "margin_gbp": SC}
    return {"customer_id": cid, "settlement_date": day.isoformat(), "settlement_period": 1,
            "consumption_kwh": USED_PER_DAY, "unit_rate_gbp_per_mwh": RATE,
            "revenue_gbp": USED_PER_DAY / 1000 * RATE + SC, "standing_charge_gbp": SC,
            "wholesale_cost_gbp": 0.0, "margin_gbp": 0.0}


def _records(void=True):
    out = []
    for year, month in ((2022, 12), (2023, 1), (2023, 2)):
        for d in range(1, calendar.monthrange(year, month)[1] + 1):
            day = date(year, month, d)
            out.append(_row("OCC-1", day, void and day < OCCUPIED_FROM))
    return out


@dataclass
class _Read:
    status: str
    estimated_consumption_kwh: float | None
    consecutive_estimated_count: int


class _Feed:
    def meter_type_for(self, customer):
        return "traditional"

    def read_for(self, customer_id, period_end, meter_type, true_kwh, consecutive):
        if period_end.startswith("2023-02"):
            return _Read("actual", None, 0)
        return _Read("estimated", None, consecutive + 1)

    def final_read_for(self, customer_id, period_end, meter_type, true_kwh, consecutive):
        return _Read("actual", None, 0)


def _bills(records, on):
    return sorted(build_monthly_bills(records, _Feed(), void_days_to_owner=on),
                  key=lambda b: b["period_end"])


def test_on_no_estimate_or_catch_up_on_the_occupiers_bills_covers_a_void_day():
    dec, jan, feb = _bills(_records(), on=True)
    # Every branch is taken: a wholly void month, a straddling one, and an occupied one.
    assert dec.get("void_billed_to_owner") and dec["void_owner_share"] == 1.0
    assert 0.0 < jan["void_owner_share"] < 1.0 and not jan.get("void_billed_to_owner")
    assert "void_owner_share" not in feb and feb["billing_basis"] == "actual"

    # December is the owner's settled standing charge: nothing estimated over the empty home.
    assert dec["total_consumption_kwh"] == 0.0
    assert dec["total_amount_gbp"] == pytest.approx(dec["true_total_amount_gbp"], abs=0.005)
    # January's estimate runs from the occupier's start: 21 days, not 31.
    occupied_days = 31 - OCCUPIED_FROM.day + 1
    assert jan["estimated_consumption_kwh"] == pytest.approx(KWH_PER_DAY * occupied_days)
    assert jan["total_consumption_kwh"] == pytest.approx(KWH_PER_DAY * occupied_days)
    # The read nets January alone, so the catch-up is the occupied days' error and nothing else.
    assert feb["read_true_up_periods"] == 1
    assert feb["read_true_up_kwh"] == pytest.approx((USED_PER_DAY - KWH_PER_DAY) * occupied_days)


def test_off_the_void_is_estimated_on_the_occupiers_account_as_before():
    dec, jan, feb = _bills(_records(), on=False)
    assert dec["total_consumption_kwh"] == pytest.approx(KWH_PER_DAY * 31)
    assert jan["total_consumption_kwh"] == pytest.approx(KWH_PER_DAY * 31)
    assert feb["read_true_up_periods"] == 2


def test_off_is_byte_identical_to_the_default_and_on_is_inert_without_a_void():
    void_book = _records()
    assert (json.dumps(_bills(void_book, on=False), sort_keys=True, default=str)
            == json.dumps(sorted(build_monthly_bills(void_book, _Feed()),
                                 key=lambda b: b["period_end"]), sort_keys=True, default=str))
    occupied_book = _records(void=False)
    assert (json.dumps(_bills(occupied_book, on=True), sort_keys=True, default=str)
            == json.dumps(_bills(occupied_book, on=False), sort_keys=True, default=str))


class _FeedReadInTheStraddle(_Feed):
    def read_for(self, customer_id, period_end, meter_type, true_kwh, consecutive):
        if period_end.startswith("2023-01"):
            return _Read("actual", None, 0)
        return _Read("estimated", None, consecutive + 1)


def test_on_the_occupiers_account_and_reads_open_on_their_start_date(monkeypatch):
    """A first actual read in the straddling month. The read's window, and the opening read that
    the annualised advance counts from, start at the occupier's start and not on the 1st. The EBSS
    holder date is the occupier's start too."""
    seen = {}

    def _window(commodity, periods, start, end):
        seen["window_from"] = periods[0][0]
        return KWH_PER_DAY * ((end - start).days + 1)

    def _advance(commodity, register_reads, min_advance_days):
        seen["opening_read"] = register_reads[0][0]
        return None

    monkeypatch.setattr("company.billing.monthly_bill_assembly.estimate_unread_kwh", _window)
    monkeypatch.setattr("company.billing.monthly_bill_assembly.annualised_advance_kwh", _advance)
    bills = sorted(build_monthly_bills(_records(), _FeedReadInTheStraddle(),
                                       annualised_advance_estimate=True, void_days_to_owner=True),
                   key=lambda b: b["period_end"])
    assert [b["billing_basis"] for b in bills] == ["estimated", "actual", "estimated"]
    assert seen == {"window_from": OCCUPIED_FROM, "opening_read": date(2023, 1, 10)}
    assert {b["account_held_from"] for b in bills} == {OCCUPIED_FROM.isoformat()}

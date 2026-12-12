"""The two annual DD pricers price a YEAR, so they read VAT by day, not on one date
(SEAT_FINDING_SIX_VAT_READERS_STILL_ASK_NO_DATE_AND_THE_WORLDS_OWN_IS_UNDATED_2026-10-25).

Keyed to the property: an electricity year loses exactly the reduced band on its in-window share
of days; a gas year and a 2016-2025 year are the undated answer, to the bit."""
from datetime import date, timedelta

import pytest

from company.billing.dd_review import (
    priced_annual_for_review,
    priced_annual_inc_vat_at_rates,
    priced_annual_inc_vat_blended,
)
from company.billing.dual_fuel_bill import DOMESTIC_FUEL_VAT_EXCEPTIONS, VAT_RATES

_START, _END = next((s, e) for f, s, e, _ in DOMESTIC_FUEL_VAT_EXCEPTIONS if f == "electricity")
_REDUCED = VAT_RATES["reduced"]
_YEAR = dict(annual_kwh=2700.0, days=365, unit_rate_per_mwh_ex_vat=240.0, standing_charge_per_day_ex_vat=0.5)
_EX_VAT = 2.7 * 240.0 + 365 * 0.5


def _in_window(start: date, days: int) -> int:
    return sum(_START <= start + timedelta(days=i) <= _END for i in range(days))


@pytest.mark.parametrize("start", [_START - timedelta(days=100), _START, _END - timedelta(days=30)])
def test_an_electricity_year_carries_vat_on_its_out_of_window_days_only(start):
    out_days = 365 - _in_window(start, 365)
    assert 0 < _in_window(start, 365)  # the dated branch is taken
    got = priced_annual_inc_vat_at_rates(**_YEAR, fuel="electricity", period_start=start)
    assert got == pytest.approx(_EX_VAT * (1.0 + _REDUCED * out_days / 365), rel=1e-12)


@pytest.mark.parametrize("fuel,start", [("gas", _START), ("electricity", date(2024, 6, 1)),
                                        ("electricity", _END + timedelta(days=1))])
def test_a_year_the_window_does_not_touch_is_the_undated_answer_to_the_bit(fuel, start):
    assert priced_annual_inc_vat_at_rates(**_YEAR, fuel=fuel, period_start=start) == \
        priced_annual_inc_vat_at_rates(**_YEAR)


def test_the_blended_pricer_grosses_each_days_own_rate():
    kw = dict(annual_kwh=3650.0, total_days=365, known_days=100, unit_rate_known_per_mwh_ex_vat=200.0,
              unit_rate_forward_per_mwh_ex_vat=300.0, standing_charge_per_day_ex_vat=0.5)
    start = _START - timedelta(days=50)
    days = [start + timedelta(days=i) for i in range(365)]
    want = sum((0.01 * (200.0 if i < 100 else 300.0) + 0.5) * (1.0 + (0.0 if _START <= d <= _END else _REDUCED))
               for i, d in enumerate(days))
    assert priced_annual_inc_vat_blended(**kw, fuel="electricity", period_start=start) == pytest.approx(want)


def test_half_a_date_is_refused():
    with pytest.raises(ValueError):
        priced_annual_inc_vat_at_rates(**_YEAR, fuel="electricity")


def test_the_review_dates_the_year_from_its_first_bill():
    completed = [{"total_amount_gbp": 70.0, "total_consumption_kwh": 225.0,
                  "period_start": f"2025-{m:02d}-01", "period_end": f"2025-{m:02d}-28"} for m in range(1, 13)]
    first = {"period_start": _START.isoformat(), "average_unit_rate_gbp_per_mwh": 240.0,
             "standing_charge_gbp_per_day": 0.5}
    undated, _ = priced_annual_for_review("consumption_at_rates_in_force", completed, first)
    elec, _ = priced_annual_for_review("consumption_at_rates_in_force", completed, {**first, "commodity": "electricity"})
    gas, _ = priced_annual_for_review("consumption_at_rates_in_force", completed, {**first, "commodity": "gas"})
    assert elec < undated == gas

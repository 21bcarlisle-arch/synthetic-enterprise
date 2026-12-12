"""Two readers that price ONE day grossed or netted VAT at the undated band, so a forward
electricity day in the commons' zero-rate window (2026-10-01..2027-06-30) was taxed at 5%
(SEAT_FINDING_SIX_VAT_READERS_STILL_ASK_NO_DATE_AND_THE_WORLDS_OWN_IS_UNDATED_2026-10-25).

Keyed to the property: inside the window the electricity figure moves by exactly the reduced
band and the gas figure does not; outside it, both are the undated answer."""
from datetime import timedelta

from company.billing.dual_fuel_bill import DOMESTIC_FUEL_VAT_EXCEPTIONS, VAT_RATES
from company.interfaces.dd_review_outcome import opening_monthly_amount
from company.pricing.renewal_rate_chain import _stayer_default_ex_vat

_ELEC_WINDOW = next((s, e) for f, s, e, _ in DOMESTIC_FUEL_VAT_EXCEPTIONS if f == "electricity")
# Both edges, so nothing but the VAT band differs between the compared days.
_INSIDE = _ELEC_WINDOW[1].isoformat()
_OUTSIDE = (_ELEC_WINDOW[1] + timedelta(days=1)).isoformat()
_REDUCED = VAT_RATES["reduced"]


def _dd(day, commodity):
    return opening_monthly_amount(
        as_of_iso=day, commodity=commodity, registry_eac_kwh=3000.0,
        contracted_unit_rate_per_mwh_ex_vat=240.0, contracted_standing_charge_per_day_ex_vat=0.5,
    )


def test_the_window_exists_so_the_dated_branch_can_be_taken():
    assert _ELEC_WINDOW[0] < _ELEC_WINDOW[1]


def test_the_opening_dd_on_a_zero_rated_day_carries_no_vat_on_electricity_only():
    ratio = _dd(_OUTSIDE, "electricity") / _dd(_INSIDE, "electricity")
    assert abs(ratio - (1.0 + _REDUCED)) < 1e-3  # the DD is rounded to the penny; undated gives 1.0
    assert _dd(_OUTSIDE, "gas") == _dd(_INSIDE, "gas")


def test_the_stayer_default_nets_the_vat_in_force_on_the_term_start():
    assert _stayer_default_ex_vat("electricity", _INSIDE, 252.0) == 252.0
    assert abs(_stayer_default_ex_vat("electricity", _OUTSIDE, 252.0) - 252.0 / (1.0 + _REDUCED)) < 1e-9
    assert abs(_stayer_default_ex_vat("gas", _INSIDE, 63.0) - 63.0 / (1.0 + _REDUCED)) < 1e-9

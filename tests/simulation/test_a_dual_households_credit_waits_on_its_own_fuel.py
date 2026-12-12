"""A dual-fuel household's mid-life credit on either fuel comes off that fuel's next bill, never the
other fuel's (SLC 27.16: a credit is net of one Domestic Supply Contract, and each fuel is its own).

Why constructed: the whole-run control in
`test_a_dual_fuel_household_is_one_account_across_both_fuels.py` took the electricity route on 1 to 2
of 323 dual households. Once production went back to 400 supply points (311939bb7e, 27 Nov) there
were about 200, and it took the route on none of them, so the electricity leg went unread. Each fuel
is built here, and the branch is asserted taken before what it does.
"""
from __future__ import annotations

import datetime as dt

import pytest

from simulation.arrears_engine import balance_settlement_from_outcomes

_LEG = {"electricity": "DUAL-01", "gas": "DUAL-01g"}


def _row(fuel: str, period_end: str, outcome: str, amount: float) -> dict:
    return {"customer_id": _LEG[fuel], "period_end": period_end, "commodity": fuel,
            "due_date": dt.date.fromisoformat(period_end) + dt.timedelta(days=14),
            "outcome": outcome, "amount_gbp": amount, "days_late": 0, "method": "cash_cheque"}


def _walk(credit_fuel: str) -> dict:
    """One household, both fuels billed in June and July. Only `credit_fuel`'s June bill is a credit."""
    rows = [_row(f, "2020-06-30", "credit" if f == credit_fuel else "success",
                 -15.0 if f == credit_fuel else 25.0) for f in _LEG]
    rows += [_row(f, "2020-07-31", "success", 40.0) for f in _LEG]
    _, credited = balance_settlement_from_outcomes(rows, set())
    return credited


@pytest.mark.parametrize("fuel", ["electricity", "gas"])
def test_the_credit_comes_off_its_own_fuels_next_bill(fuel):
    other = "gas" if fuel == "electricity" else "electricity"
    credited = _walk(fuel)
    taken = credited.get((_LEG[fuel], "2020-07-31", fuel), [])
    assert taken, f"the {fuel} credit was not taken off any bill: the route this file guards"
    assert [(c["amount_gbp"], c["kind"], c["credit_period_end"]) for c in taken] == [
        (15.0, "credit", "2020-06-30")]
    assert not [k for k in credited if k[2] == other], credited

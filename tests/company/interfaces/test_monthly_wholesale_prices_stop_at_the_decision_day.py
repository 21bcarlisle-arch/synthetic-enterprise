"""`monthly_wholesale_prices` returns no month the company could not yet have averaged.

The defect: with no as-of, it returned the whole history (stochastic-model page E.3, point 3). In a
generated world that history runs past the decision day. The control keys on the property, not on
today's record: a price the world sets on or after the as-of month must not move the answer, and
the months before it must still be there (else a method returning `{}` would pass).
"""
from company.interfaces.sim_interface import LiveSimInterface


def _sim_with(records):
    sim = LiveSimInterface.__new__(LiveSimInterface)
    sim._price_cache = {"electricity": records}
    return sim


def _rec(day, price):
    return {"settlementDate": day, "systemSellPrice": price}


def test_a_price_on_or_after_the_as_of_month_never_reaches_the_answer():
    past = [_rec("2030-01-10", 50.0), _rec("2030-01-20", 70.0), _rec("2030-02-05", 80.0)]
    future = [_rec("2030-03-01", 9999.0), _rec("2030-03-14", 9999.0), _rec("2030-04-02", 9999.0)]

    seen = _sim_with(past + future).monthly_wholesale_prices("electricity", as_of="2030-03-15")

    assert seen == {"2030-01": 60.0, "2030-02": 80.0}


def test_the_as_of_is_required():
    import pytest

    with pytest.raises(TypeError):
        _sim_with([_rec("2030-01-10", 50.0)]).monthly_wholesale_prices("electricity")

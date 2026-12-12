"""The EP4 L3 pair's runner moves EVERY payment-behaviour mechanism to the register's row, and only
inside the process that asked.

The defect each test names: a runner that sets the plan basis and forgets a mechanism grades a book
the prereg did not describe (the freeze's low/high books moved four mechanisms, not one); and a
journey count that reads an answered offer as unanswered would report B1 still failing; and a
`meter_accounts` writer that cannot run on a real triad (it called the `records` property, so every
book raised after run_output and wrote neither meter_accounts.json nor its counts artefact).
"""
from __future__ import annotations

import pytest

from simulation import contact_response as cr
from simulation import dd_shock_response as dsr
from simulation import payment_method_dynamics as pmd
from simulation import plan_offer_response as por
from tools import payment_behaviour_setting_book as book

_ATTRS = ((por, "BASIS"), (pmd, "STRENGTHS"), (dsr, "STRENGTHS"), (dsr, "DATE_CHANGE"),
          (cr, "EARLY_CONTACT_SHARE"))


@pytest.fixture
def restore():
    saved = [(m, a, getattr(m, a)) for m, a in _ATTRS]
    yield
    for m, a, v in saved:
        setattr(m, a, v)


@pytest.mark.parametrize("setting", book.SETTINGS)
def test_every_mechanism_is_moved_off_the_shipped_default(setting, restore):
    shipped = {(m.__name__, a): getattr(m, a) for m, a in _ATTRS}
    book.apply_setting(setting)
    unmoved = [k for (m, a) in _ATTRS for k in [(m.__name__, a)] if getattr(m, a) == shipped[k]]
    assert not unmoved, f"left at the shipped default under {setting}: {unmoved}"
    assert por.BASIS.take_up_rate == por.basis_at(setting).take_up_rate > 0


def test_low_and_high_are_different_worlds(restore):
    book.apply_setting("low")
    low = por.BASIS.take_up_rate, pmd.STRENGTHS, dsr.STRENGTHS
    book.apply_setting("high")
    assert (por.BASIS.take_up_rate, pmd.STRENGTHS, dsr.STRENGTHS) != low


def _journey(*stages, exit=None):
    return {"stages": [dict(s) for s in stages], "exit": exit}


def test_journey_counts_reads_answers_the_rungs_and_the_tail():
    offered = {"stage": "arrangement_offered", "days_overdue": 28}
    journeys = [
        _journey({"stage": "missed_payment", "days_overdue": 1},
                 {"stage": "repayment_plan_offer", "days_overdue": 28},
                 {**offered, "household_acceptance": True}, exit="arrangement"),
        _journey({"stage": "repayment_plan_offer", "days_overdue": 28},
                 {**offered, "household_acceptance": False},
                 {"stage": "repayment_plan_reoffer", "days_overdue": 40},
                 {**offered, "household_acceptance": None, "days_overdue": 40},
                 {"stage": "final_notice", "days_overdue": 56},
                 {"stage": "prepayment_or_debt_agency", "days_overdue": 70},
                 {"stage": "prepayment_withheld", "days_overdue": 70}),
    ]
    c = book.journey_counts(journeys)
    assert (c["offers_answered_yes"], c["offers_answered_no"], c["offers_unanswered"]) == (1, 1, 1)
    assert c["past_day_28"] == 1 and c["first_plan_offers"] == 2 and c["re_offers"] == 1
    assert c["exits"] == {"arrangement": 1, "open": 1}
    assert (c["prepayment_or_agency_rung"], c["prepayment_withheld"], c["prepayment_offered"]) == (1, 1, 0)


def test_meter_accounts_keeps_every_bill_of_a_moved_account_and_no_other():
    """The defect: a side file that drops the moved account's bills (or keeps an unmoved account's)
    cannot separate a post-move credit bill from a pre-move bill's late cash (EP4 B1, B1c)."""
    import datetime as dt
    from types import SimpleNamespace as NS

    from background.live_payment_triad import LivePaymentTriad
    plans = NS(_meters={"ACC-A": (dt.date(2017, 4, 16), 384.111)})
    rec = lambda leg, acc, due, res: NS(customer_id=leg, account_id=acc, due_date=due,  # noqa: E731
                                        payment_method="pay_on_receipt", result=res, days_late=0,
                                        settled_on=None)
    records = [rec("A", "ACC-A", dt.date(2017, 3, 28), "failed"),
               rec("A", "ACC-A", dt.date(2017, 5, 28), "success"),
               rec("B", "ACC-B", dt.date(2017, 5, 28), "failed")]
    months = [["A", "2017-04", "prepayment", True, 10.0, 10.0, "2017-05-28", False, True],
              ["B", "2017-04", "direct_debit", False, 9.0, 9.0, "2017-05-28", False, True]]
    # `records` is a PROPERTY on LivePaymentTriad. A lambda here mirrored the writer's wrong call and
    # passed while every real book would have raised.
    triad = NS(_household_plans=plans, records=records,
               household_payment_months=lambda: months,
               HOUSEHOLD_PAYMENT_MONTH_FIELDS=LivePaymentTriad.HOUSEHOLD_PAYMENT_MONTH_FIELDS)
    out = book.meter_accounts(triad)
    assert list(out) == ["ACC-A"]
    a = out["ACC-A"]
    assert (a["moved_on"], a["debt_gbp"]) == ("2017-04-16", 384.11)
    assert [b["due_date"] for b in a["bills"]] == ["2017-03-28", "2017-05-28"]
    assert [m["debt_meter"] for m in a["months"]] == [True]


def test_meter_accounts_runs_on_a_real_triad_and_carries_each_moved_accounts_bills(restore):
    """Two queued EP4 books (59f1bbda0, 481fe2191a) would have raised here after six hours."""
    from tests.background.test_a_debt_on_a_meter_is_recovered_by_weekly_deductions import _run
    triad = _run(1.0)
    out = book.meter_accounts(triad)
    assert out, "no account moved onto a meter: the writer was never asked anything"
    assert set(out) == set(triad._household_plans._meters)
    for account_id, row in out.items():
        assert row["bills"], f"{account_id} carries no bills"
        assert row["months"], f"{account_id} carries no household months"
        assert all(b["leg"] for b in row["bills"])

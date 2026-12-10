"""The EP4 L3 pair's runner moves EVERY payment-behaviour mechanism to the register's row, and only
inside the process that asked.

The defect each test names: a runner that sets the plan basis and forgets a mechanism grades a book
the prereg did not describe (the freeze's low/high books moved four mechanisms, not one); and a
journey count that reads an answered offer as unanswered would report B1 still failing.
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

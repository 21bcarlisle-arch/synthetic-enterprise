"""No repayment plan is offered against nothing, on either side of the seam.

Defect (10 Dec 2026): both EP4 L3 books died at their first agreed plan (plans 245 and 291). The
desk offered a plan with `undisputed_overdue_gbp` at 0 -- a level DD journey stays open on its
schedule shortfall while the view's overdue reads 0 -- and the world agreed min(own, 0) = GBP 0.00,
which `PaymentPlanBook.accept_offer` rightly refused, killing the run.
"""
from __future__ import annotations

import dataclasses
import datetime as dt

from company.billing.collections_journey import (
    ARRANGEMENT_OFFERED,
    NOTHING_TO_ARRANGE,
    PLAN_OFFER_STEP,
    CollectionsJourneyDesk,
    _Journey,
)
from company.billing.payment_plan import PaymentPlanStatus
from company.crm.account_hierarchy import Segment
from simulation.plan_offer_response import NOTHING_OWED, PUBLISHED_BASIS, answer_plan_offer

ON = dt.date(2024, 3, 1)
YES = dataclasses.replace(PUBLISHED_BASIS, take_up_rate=1.0, instalment_keep_rate=0.5,
                          monthly_instalment_gbp=None, weeks_to_recover=70.0)


class _AgreesAnything:
    """A household that agrees every offer, at the world's own instalment for the debt named."""

    def answer_plan_offer(self, account_id, offered_on, debt):
        a = answer_plan_offer(account_id, offered_on, debt, basis=YES)
        return {"accepted": a.accepted, "instalment": a.instalment, "reason": a.reason}


def _offer(overdue, level_owed=None):
    desk = CollectionsJourneyDesk(lambda *a: {}, lambda *a: None, plan_offers=_AgreesAnything(),
                                  post_cash=lambda *a: None)
    journey = _Journey("ACC-Z", Segment.RESIDENTIAL)
    view = {"undisputed_overdue_gbp": overdue, "max_days_overdue": 30}
    journey.enter(PLAN_OFFER_STEP, ON, "plan offer", view)
    desk._offer_arrangement(journey, ON, view, level_owed)
    return journey, desk.arrangements.plans_for_customer("ACC-Z")


def test_the_world_refuses_a_plan_against_no_debt_and_agrees_one_against_a_penny():
    assert answer_plan_offer("C1", ON, 0.01, basis=YES).accepted is True, "the yes must be reachable"
    for debt in (0.0, 0.004, -5.0, None):
        answer = answer_plan_offer("C1", ON, debt, basis=YES)
        assert (answer.accepted, answer.instalment, answer.reason) == (None, None, NOTHING_OWED), debt


def test_the_desk_offers_on_overdue_or_level_shortfall_and_never_against_nothing():
    owed, (plan,) = _offer(50.0)
    assert plan.status == PaymentPlanStatus.ACTIVE and plan.installment_gbp > 0
    assert owed.stages[-1]["stage"] != PLAN_OFFER_STEP, "an owed debt must reach an offer"
    (level_plan,) = _offer(0.0, level_owed=30.0)[1]
    assert level_plan.original_debt_gbp == 30.0 and level_plan.status == PaymentPlanStatus.ACTIVE
    for overdue, level_owed in ((0.0, None), (None, None), (0.0, 0.0), (0.004, None)):
        journey, plans = _offer(overdue, level_owed)
        assert plans == [], (overdue, level_owed)
        assert ARRANGEMENT_OFFERED not in [s["stage"] for s in journey.stages]
        assert journey.stages[-1]["arrangement_withheld"] == NOTHING_TO_ARRANGE

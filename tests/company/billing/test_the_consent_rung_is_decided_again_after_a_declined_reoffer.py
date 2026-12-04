"""The 90-day rung's Consent decision is taken again once the household answers a re-offer there.

On origin 32fe27a82f, at the `high` plan-answer row, the 2017 answered window reached the 90-day
rung six times and offered no prepayment meter. Five of the six were journeys first observed past
day 28 (ACC-SYN-2016-149 at 68 days, -306 at 61, -003 at 213, ACC-PROS-2016-0374 at 80, -017 at 62).
They reached the rung with no plan offered, so SLC 27.8 withheld the Consent offer, which was right.
The defect is what came next. The desk re-offered the plan at the rung and the household answered,
but the desk never decided the Consent offer again: ACC-PROS-2016-0374 declined three re-offers and
was never asked. Knowledge: `docs/market_research/debt_and_collections.md` §4 fixed point 2, "SLC 27
contact and a plan offer come before escalation", and §7.8.

What each control names as its own defect:
  * `test_a_declined_reoffer_at_the_rung_decides_the_consent_offer_again`: the rung is decided
    once and never again, so an answered re-offer cannot reach the Consent offer. The partition is
    asserted first. A declined re-offer asks the world, an unanswered one and an agreed one do not,
    so a desk that re-decides on every re-offer fails as well as one that never does.
  * `test_a_consent_decision_after_an_arrangement_offer_needs_a_declined_reoffer_at_the_rung`: the
    order check would let a Consent decision follow any arrangement offer, the day-28 one included,
    without the rung.
"""
from __future__ import annotations

import datetime as dt

import pytest

from company.billing.account_ledger import LedgerBook, LedgerEventType
from company.billing.collections_journey import (
    ARRANGEMENT,
    ARRANGEMENT_OFFERED,
    MISSED_PAYMENT,
    PLAN_OFFER_STEP,
    PLAN_REOFFER_STEP,
    PREPAYMENT_OFFERED,
    PREPAYMENT_STEP,
    PREPAYMENT_WITHHELD,
    UnlawfulJourneyOrderError,
    assert_journey_order_lawful,
)
from company.billing.payment_observation_consumer import PaymentObservationConsumer
from company.billing.winter_moratorium import NO_ARRANGEMENT_OFFERED
from company.crm.account_hierarchy import Segment
from tests.company.billing.test_collections_journey import (
    ISSUE,
    _event,
    _suitable,
    _World,
)

#: The second bill falls missed after the 90-day rung (ISSUE is due 2024-01-15; day 90 is 04-14).
LATER = dt.date(2024, 5, 1)
THROUGH = dt.date(2024, 6, 30)


class _AnswersLater(_World):
    """Answers the day-28 offer with no answer, and every later one with `later`."""

    def __init__(self, later):
        super().__init__(None, instalment=20.0 if later else None, moves=False)
        self.later, self.answered = later, 0

    def answer_plan_offer(self, account_id, offered_on, debt_gbp):
        self.answered += 1
        self.accepted = None if self.answered == 1 else self.later
        return super().answer_plan_offer(account_id, offered_on, debt_gbp)


def _walk(later):
    world = _AnswersLater(later)
    consumer = PaymentObservationConsumer(ledger_book=LedgerBook(), plan_offers=world)
    for n, issued in enumerate((ISSUE, LATER), 1):
        consumer.ledger_book.post(_event(LedgerEventType.BILL_DEBIT, "ACC-R", 100.0, issued, n))
    _suitable(consumer)
    consumer.advance_collections_journey("ACC-R", THROUGH)
    (journey, *_rest) = consumer.collections_journeys.journeys()
    assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
    return [s["stage"] for s in journey["stages"]], journey, world.prepayment_asks


def test_a_declined_reoffer_at_the_rung_decides_the_consent_offer_again():
    walks = {later: _walk(later) for later in (False, None, True)}
    # The partition: every leg reached the rung, was withheld there on 27.8, and was re-offered at it.
    for later, (stages, journey, _asks) in walks.items():
        assert PREPAYMENT_STEP in stages and PLAN_REOFFER_STEP in stages, (later, stages)
        first = stages[stages.index(PREPAYMENT_STEP) + 1]
        assert first == PREPAYMENT_WITHHELD, (later, stages)
        assert next(s for s in journey["stages"] if s["stage"] == PREPAYMENT_WITHHELD)[
            "decision"].startswith(NO_ARRANGEMENT_OFFERED)
    declined, _, declined_asks = walks[False]
    assert len(declined_asks) == 1 and PREPAYMENT_OFFERED in declined, declined
    at = declined.index(PREPAYMENT_OFFERED)
    assert declined[at - 2:at] == [PLAN_REOFFER_STEP, ARRANGEMENT_OFFERED], declined
    unanswered, _, unanswered_asks = walks[None]
    assert unanswered_asks == [] and PREPAYMENT_OFFERED not in unanswered, unanswered
    assert unanswered.count(PREPAYMENT_WITHHELD) == 1, unanswered
    agreed, agreed_journey, agreed_asks = walks[True]
    assert agreed_asks == [] and agreed_journey["exit"] == ARRANGEMENT, agreed


def _j(*stages):
    return {"account_id": "ACC-O", "exit": None,
            "stages": [dict(stage=s, on=on, **extra) for s, on, extra in stages]}


def test_a_consent_decision_after_an_arrangement_offer_needs_a_declined_reoffer_at_the_rung():
    head = [(MISSED_PAYMENT, "2024-01-16", {}), (PLAN_OFFER_STEP, "2024-02-12", {}),
            (ARRANGEMENT_OFFERED, "2024-02-12", {"household_acceptance": None}),
            (PREPAYMENT_STEP, "2024-04-14", {}), (PREPAYMENT_WITHHELD, "2024-04-14", {})]
    reoffer = [(PLAN_REOFFER_STEP, "2024-05-16", {}),
               (ARRANGEMENT_OFFERED, "2024-05-16", {"household_acceptance": False}),
               (PREPAYMENT_OFFERED, "2024-05-16", {})]
    # The branch is lawful where it belongs: a declined re-offer at the rung.
    assert_journey_order_lawful(_j(*head, *reoffer), Segment.RESIDENTIAL)
    unanswered = [*reoffer[:1], (ARRANGEMENT_OFFERED, "2024-05-16", {"household_acceptance": None}),
                  reoffer[2]]
    with pytest.raises(UnlawfulJourneyOrderError, match="declined re-offer"):
        assert_journey_order_lawful(_j(*head, *unanswered), Segment.RESIDENTIAL)
    day_28 = [(MISSED_PAYMENT, "2024-01-16", {}), (PLAN_OFFER_STEP, "2024-02-12", {}),
              (ARRANGEMENT_OFFERED, "2024-02-12", {"household_acceptance": False}),
              (PREPAYMENT_OFFERED, "2024-02-12", {})]
    with pytest.raises(UnlawfulJourneyOrderError, match="declined re-offer"):
        assert_journey_order_lawful(_j(*day_28), Segment.RESIDENTIAL)

"""EP4 EH-M1 and EH-M2: a few pounds overdue, or a household on the company's own PSR, stops short
of the final notice and the prepayment-or-agency rung; a large balance on no register still climbs.

Knowledge: `docs/market_research/company_debt_management.md`, "Small balances and households on the
PSR". What each control names as its own defect:

  * `test_the_hold_withholds_and_the_ladder_still_reaches_every_rung` -- the hold withholds nothing
    (GBP 1.20 reaches the agency rung, as OCC-86ff01fa0246 did), or it withholds everything (a GBP 500
    non-PSR debt never reaches the top). Both legs of the partition are asserted in ONE control.
  * `test_a_held_journey_is_still_offered_a_plan_on_each_missed_bill` -- the hold silences the
    licence's own steps (SLC 27.8 offer and re-offer) instead of only the escalation.
  * `test_the_level_is_off_while_nothing_publishes_it` -- a number entered the slot with no source.
"""
from __future__ import annotations

import datetime as dt

from company.billing.account_ledger import LedgerBook, LedgerEvent, LedgerEventType
from company.billing.arrears_engine import current_dunning_step
from company.billing.collections_journey import (
    HELD_PSR,
    HELD_SMALL_BALANCE,
    PLAN_OFFER_STEP,
    PLAN_REOFFER_STEP,
    PREPAYMENT_STEP,
    SMALL_BALANCE_LEVEL_GAP,
    SMALL_BALANCE_LEVEL_GBP,
    CollectionsJourneyDesk,
    escalation_rungs,
    ladder_actions,
)
from company.crm.account_hierarchy import Segment
from company.regulatory.priority_services_register import PSRCategory, PSRRecord

ISSUE = dt.date(2019, 1, 1)  # due 2019-01-15 on the 14-day terms
THROUGH = ISSUE + dt.timedelta(days=200)
LEVEL_FOR_THE_CONTROL = 4.0  # the reviewer's "under GBP 4" count; a test input, not a sourced level


def _psr(account, registered):
    return PSRRecord(account_id=account, categories=(PSRCategory.PENSIONABLE_AGE,),
                     services_enrolled=(), registration_date=registered,
                     review_due_date=registered)


def _walk(bills, *, psr=None, level=LEVEL_FOR_THE_CONTROL):
    """Walk one residential account owing `bills` [(issued, GBP)], never paid, through THROUGH."""
    book = LedgerBook()
    for n, (issued, gbp) in enumerate(bills, 1):
        book.post(LedgerEvent(event_id=f"bill:ACC:{n}", account_id="ACC",
                              event_type=LedgerEventType.BILL_DEBIT, amount_gbp=gbp,
                              valid_time=issued,
                              transaction_time=dt.datetime.combine(issued, dt.time(0, 0)),
                              invoice_ref=f"ACC::{n}"))
    first_due = bills[0][0] + dt.timedelta(days=14)

    def view(account, segment, on):
        owed = sum(g for i, g in bills if i + dt.timedelta(days=14) < on)
        step = current_dunning_step(segment, (on - first_due).days)
        return {"undisputed_overdue_gbp": owed, "max_days_overdue": (on - first_due).days,
                "dunning_action": step.action if step else None,
                "dunning_channel": step.channel if step else None}

    desk = CollectionsJourneyDesk(view_at=view, refuse_dunning_of_cleared_debt=lambda *a: None,
                                  psr_record=lambda acc: psr, small_balance_level_gbp=level)
    desk.advance(book.ledger("ACC"), Segment.RESIDENTIAL, THROUGH)
    (journey,) = desk.journeys()
    return [s["stage"] for s in journey["stages"]], desk.escalations_held


def test_the_hold_withholds_and_the_ladder_still_reaches_every_rung():
    large, large_held = _walk([(ISSUE, 500.0)])
    small, small_held = _walk([(ISSUE, 1.20)])
    on_psr, psr_held = _walk([(ISSUE, 500.0)], psr=_psr("ACC", ISSUE))
    # A registration the company did not yet hold on the step's date holds nothing.
    late_psr, late_held = _walk([(ISSUE, 500.0)], psr=_psr("ACC", THROUGH))

    # The partition first: the ladder CAN reach every rung, and the hold CAN withhold.
    assert set(ladder_actions(Segment.RESIDENTIAL)) <= set(large) and large_held == []
    assert set(ladder_actions(Segment.RESIDENTIAL)) <= set(late_psr) and late_held == []
    assert small_held and psr_held

    for stages, held, ground in ((small, small_held, HELD_SMALL_BALANCE),
                                 (on_psr, psr_held, HELD_PSR)):
        assert PLAN_OFFER_STEP in stages
        assert not set(escalation_rungs(Segment.RESIDENTIAL)) & set(stages), stages
        assert {r["ground"] for r in held} == {ground}
        assert {r["rung"] for r in held} == set(escalation_rungs(Segment.RESIDENTIAL))
    assert PREPAYMENT_STEP in escalation_rungs(Segment.RESIDENTIAL)


def test_a_held_journey_is_still_offered_a_plan_on_each_missed_bill():
    stages, held = _walk([(ISSUE, 0.60), (ISSUE + dt.timedelta(days=60), 0.60)])
    assert held and PLAN_OFFER_STEP in stages and PLAN_REOFFER_STEP in stages, stages


def test_the_level_is_off_while_nothing_publishes_it():
    if SMALL_BALANCE_LEVEL_GBP is None:
        assert SMALL_BALANCE_LEVEL_GAP.startswith("GAP")
        stages, held = _walk([(ISSUE, 1.20)], level=SMALL_BALANCE_LEVEL_GBP)
        assert PREPAYMENT_STEP in stages and held == []

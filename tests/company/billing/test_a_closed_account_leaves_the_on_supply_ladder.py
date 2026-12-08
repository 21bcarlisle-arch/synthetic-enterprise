"""EP4 EH-M5: a closed account leaves the on-supply ladder for the leaver's path.

Defect named: a household the company's own record held closed still climbed to the final notice and
the prepayment-or-agency rung after its last day supplied. On the published book before this
change, 37 closed accounts reached a final notice, and 38 the prepayment rung, dated after their
move-out (`docs/staging/SEAT_FINDING_A_CLOSED_ACCOUNT_CLIMBED_THE_ON_SUPPLY_LADDER_2026-12-08.md`).
The Consent gate already refused the meter itself (2026-11-23); the rungs were still issued.

Knowledge: `docs/market_research/company_debt_management.md`, "A leaver's debt leaves the on-supply
ladder (2026-12-08, EH-M5)".

One control over the whole partition: a supplied account CAN reach every rung, a closed one CAN be
held and written off, and a closed one never enters an escalation rung dated after it left.
"""
from __future__ import annotations

import datetime as dt

from company.billing.account_ledger import LedgerBook, LedgerEvent, LedgerEventType
from company.billing.arrears_engine import current_dunning_step
from company.billing.collections_journey import (
    HELD_SUPPLY_ENDED,
    PLAN_OFFER_STEP,
    WRITE_OFF,
    CollectionsJourneyDesk,
    escalation_rungs,
    ladder_actions,
)
from company.crm.account_hierarchy import Segment

FINAL_BILL = dt.date(2018, 11, 2)  # OCC-86ff01fa0246's final bill; moved out the next day
LAST_SUPPLIED = dt.date(2018, 11, 2)
THROUGH = FINAL_BILL + dt.timedelta(days=400)  # past the closed-account write-off (365 days)


def _walk(*, closed_on=None, gbp=300.0):
    book = LedgerBook()
    book.post(LedgerEvent(event_id="bill:ACC:1", account_id="ACC",
                          event_type=LedgerEventType.BILL_DEBIT, amount_gbp=gbp,
                          valid_time=FINAL_BILL,
                          transaction_time=dt.datetime.combine(FINAL_BILL, dt.time(0, 0)),
                          invoice_ref="ACC::1"))
    due = FINAL_BILL + dt.timedelta(days=14)

    def view(account, segment, on):
        step = current_dunning_step(segment, (on - due).days)
        return {"undisputed_overdue_gbp": gbp if on > due else 0.0,
                "max_days_overdue": (on - due).days,
                "dunning_action": step.action if step else None,
                "dunning_channel": step.channel if step else None}

    written = []
    desk = CollectionsJourneyDesk(view_at=view, refuse_dunning_of_cleared_debt=lambda *a: None,
                                  post_write_off=lambda *a, **k: written.append(a))
    if closed_on is not None:
        desk.note_supply_ended("ACC", closed_on)
    desk.advance(book.ledger("ACC"), Segment.RESIDENTIAL, THROUGH)
    (journey,) = desk.journeys()
    return journey, desk.escalations_held, written


def test_a_supplied_account_climbs_and_a_closed_one_takes_the_leavers_path():
    supplied, supplied_held, _ = _walk()
    closed, closed_held, written = _walk(closed_on=LAST_SUPPLIED)
    escalation = set(escalation_rungs(Segment.RESIDENTIAL))

    # The partition first: both paths CAN be taken.
    assert set(ladder_actions(Segment.RESIDENTIAL)) <= {s["stage"] for s in supplied["stages"]}
    assert supplied_held == []
    assert closed_held and {r["ground"] for r in closed_held} == {HELD_SUPPLY_ENDED}
    assert closed["exit"] == WRITE_OFF and written, closed["stages"]

    # The leaver's path: letters and the 27.8 offer, no escalation after the last day supplied.
    after = [s for s in closed["stages"] if dt.date.fromisoformat(s["on"]) > LAST_SUPPLIED]
    assert PLAN_OFFER_STEP in {s["stage"] for s in after}
    assert not escalation & {s["stage"] for s in after}, [s["stage"] for s in after]
    assert {r["rung"] for r in closed_held} == escalation


def test_a_closure_dated_after_the_rungs_does_not_reach_back():
    """The ground reads the date: the rungs entered while supplied stand."""
    journey, held, _ = _walk(closed_on=THROUGH)
    assert set(ladder_actions(Segment.RESIDENTIAL)) <= {s["stage"] for s in journey["stages"]}
    assert held == []
    # A rung issued ON the last day supplied is a supplied step; only the one after it is held.
    notice_day = next(dt.date.fromisoformat(s["on"]) for s in journey["stages"]
                      if s["stage"] == "final_notice")
    journey, held, _ = _walk(closed_on=notice_day)
    assert "final_notice" in {s["stage"] for s in journey["stages"]}
    assert {r["rung"] for r in held} == {"prepayment_or_debt_agency"}, held

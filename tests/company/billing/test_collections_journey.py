"""EP4 -- debt as a dated journey per account, and the R10 refusal to dun a cleared debt.

What each control names as its own defect:

  * `test_a_journey_walks_miss_to_ladder_to_cure_and_the_open_branch_is_reachable_too` -- the desk
    records nothing, records stages out of order, or can only ever end one way. Both exits of the
    partition (cured, still open) are asserted in ONE control before what either looks like.
  * `test_the_desk_refuses_a_step_issued_against_a_cleared_ledger` -- the R10 obligation is wired
    to nothing: a view that duns a household whose ledger reads zero goes through.
  * `test_the_obligation_*` -- the invariant refuses everything (lawful journey must pass) or
    nothing (a step on a cleared balance, a step after the cure).
  * `test_the_order_check_*` -- the lawful-order table accepts any walk.
  * `test_a_short_live_run_*` -- the journey is not reached by a production run, or a run decides
    steps after its own last day.
  * `test_a_live_run_publishes_what_became_of_the_later_lump_settlements` -- the run summary drops
    the lump counters, so arrears paid twice are visible only inside a triad test.
  * `test_the_household_s_answer_*` / `test_an_agreed_plan_*` -- the world's answer to a plan offer
    does not reach the journey, or reaches it only one way: agree, decline and no-answer are
    asserted reachable in ONE control, and a kept plan and a broken one in another.
  * `test_a_paid_instalment_posts_*` -- plan cash never reaches the ledger (a repaid debt is dunned
    again), a missed instalment posts cash, or the posting takes the instalment rather than what
    the plan book took on the final payment.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import pytest

from company.billing.account_ledger import LedgerBook, LedgerEvent, LedgerEventType
from company.billing.arrears_engine import dunning_path
from company.billing.collections_journey import (
    ARRANGEMENT,
    ARRANGEMENT_ACCEPTANCE_GAP,
    ARRANGEMENT_OFFERED,
    CURED,
    HELD_SUPPLY_ENDED,
    MISSED_PAYMENT,
    NO_SELF_DISCONNECTION_WATCH,
    NO_SUITABILITY_FINDING,
    NOT_SUITABLE,
    PLAN_OFFER_STEP,
    PLAN_REOFFER_STEP,
    PREPAYMENT,
    PREPAYMENT_OFFERED,
    PREPAYMENT_STEP,
    PREPAYMENT_WITHHELD,
    UNREACHED_EXITS,
    WRITE_OFF,
    CollectionsJourneyDesk,
    UnlawfulJourneyOrderError,
    assert_journey_order_lawful,
)
from company.billing.payment_observation_consumer import PaymentObservationConsumer
from company.billing.payment_plan import PaymentPlanBook, PaymentPlanStatus
from company.billing.prepayment_suitability import SuitabilityAnswers
from company.billing.winter_moratorium import NO_ARRANGEMENT_OFFERED, SELF_DISCONNECTION_WATCH
from company.compliance import obligations_register as orr
from company.compliance.domain_invariants import (
    ALL_INVARIANTS,
    DUNNING_REQUIRES_AN_UNCLEARED_DEBT,
    DunningOfAClearedDebtError,
    dunning_of_a_cleared_debt,
    refuse_dunning_of_a_cleared_debt,
)
from company.crm.account_hierarchy import Segment
from company.regulatory.priority_services_register import ProtectionRecord

ISSUE = dt.date(2024, 1, 1)  # due 2024-01-15 on the 14-day terms


def _event(kind, account, gbp, on, n):
    return LedgerEvent(event_id=f"{kind.value}:{account}:{n}", account_id=account,
                       event_type=kind, amount_gbp=gbp, valid_time=on,
                       transaction_time=dt.datetime.combine(on, dt.time(0, 0)),
                       invoice_ref=f"{account}::{n}")


def _consumer_with(account, *events):
    consumer = PaymentObservationConsumer(ledger_book=LedgerBook())
    for e in events:
        consumer.ledger_book.post(e)
    return consumer


def test_a_journey_walks_miss_to_ladder_to_cure_and_the_open_branch_is_reachable_too():
    paid_late = _consumer_with(
        "ACC-LATE",
        _event(LedgerEventType.BILL_DEBIT, "ACC-LATE", 100.0, ISSUE, 1),
        _event(LedgerEventType.PAYMENT_CREDIT, "ACC-LATE", 100.0, dt.date(2024, 2, 20), 1),
    )
    paid_late.advance_collections_journey("ACC-LATE", dt.date(2024, 3, 1))
    never_paid = _consumer_with(
        "ACC-NEVER", _event(LedgerEventType.BILL_DEBIT, "ACC-NEVER", 100.0, ISSUE, 1))
    never_paid.advance_collections_journey("ACC-NEVER", dt.date(2024, 3, 1))

    (cured,) = paid_late.collections_journeys.journeys()
    (still_open,) = never_paid.collections_journeys.journeys()
    assert cured["exit"] == CURED and still_open["exit"] is None
    assert [(s["stage"], s["on"]) for s in cured["stages"]] == [
        (MISSED_PAYMENT, "2024-01-16"), ("reminder", "2024-01-22"),
        ("reminder_2", "2024-01-29"), ("repayment_plan_offer", "2024-02-12"),
        (ARRANGEMENT_OFFERED, "2024-02-12"), (CURED, "2024-02-20"),
    ]
    for journey in (cured, still_open):
        assert_journey_order_lawful(journey, Segment.RESIDENTIAL)


def test_the_first_reminder_waits_for_day_seven_and_a_bill_paid_inside_it_is_never_dunned():
    """The partition in ONE control: a household paying six days late opens a journey and cures
    with no reminder; one paying eight days late is reminded on day 7 exactly. Defects: the old
    day-0 trigger (the first account gets reminded), or a trigger that never fires (the second
    is not)."""
    six_late = _consumer_with(
        "ACC-6",
        _event(LedgerEventType.BILL_DEBIT, "ACC-6", 100.0, ISSUE, 1),
        _event(LedgerEventType.PAYMENT_CREDIT, "ACC-6", 100.0, dt.date(2024, 1, 21), 1),
    )
    eight_late = _consumer_with(
        "ACC-8",
        _event(LedgerEventType.BILL_DEBIT, "ACC-8", 100.0, ISSUE, 1),
        _event(LedgerEventType.PAYMENT_CREDIT, "ACC-8", 100.0, dt.date(2024, 1, 23), 1),
    )
    for consumer, account in ((six_late, "ACC-6"), (eight_late, "ACC-8")):
        consumer.advance_collections_journey(account, dt.date(2024, 3, 1))
    (unreminded,) = six_late.collections_journeys.journeys()
    (reminded,) = eight_late.collections_journeys.journeys()
    assert [s["stage"] for s in unreminded["stages"]] == [MISSED_PAYMENT, CURED]
    assert [(s["stage"], s["days_overdue"]) for s in reminded["stages"]][:2] == [
        (MISSED_PAYMENT, 1), ("reminder", _cited_first_reminder_day())]
    assert reminded["exit"] == CURED


def _cited_first_reminder_day() -> int:
    """The lower bound of "Overdue / first reminder | T+7-14d post-due", read from the research
    file the constant cites -- so the controls below are keyed to the source, not to the constant
    they check (a control reading the constant passes a mutated constant: seen, day 6 survived)."""
    table = Path(__file__).resolve().parents[3] / "docs" / "market_research" / (
        "company_debt_management.md")
    row = next(line for line in table.read_text().splitlines()
               if line.startswith("| Overdue / first reminder"))
    return int(re.search(r"T\+(\d+)[–-]\d+d post-due", row).group(1))


def test_the_first_reminder_day_is_the_research_tables_lower_bound():
    assert dunning_path(Segment.RESIDENTIAL)[0].trigger_days_overdue == _cited_first_reminder_day()


def test_a_plan_offer_puts_an_OFFERED_plan_on_the_book_and_never_an_agreed_one():
    # The 02-20 part payment is an evaluation date INSIDE the plan-offer step (still 36 days
    # overdue), so the desk re-reads the same step there and must not take it for a new one.
    never_paid = _consumer_with(
        "ACC-P", _event(LedgerEventType.BILL_DEBIT, "ACC-P", 100.0, ISSUE, 1),
        _event(LedgerEventType.PAYMENT_CREDIT, "ACC-P", 10.0, dt.date(2024, 2, 20), 1))
    never_paid.advance_collections_journey("ACC-P", dt.date(2024, 3, 1))
    (journey,) = never_paid.collections_journeys.journeys()
    stages = [s["stage"] for s in journey["stages"]]
    offered = journey["stages"][stages.index(ARRANGEMENT_OFFERED)]
    assert stages[stages.index(ARRANGEMENT_OFFERED) - 1] == PLAN_OFFER_STEP
    assert stages.count(ARRANGEMENT_OFFERED) == 1, "the same step re-read must not re-offer"
    assert offered["household_acceptance"] is None and offered["instalment_gbp"] is None
    assert offered["acceptance_gap"] == ARRANGEMENT_ACCEPTANCE_GAP
    book = never_paid.collections_journeys.arrangements
    (plan,) = book.plans_for_customer("ACC-P")
    assert plan.plan_id == offered["plan_id"] and plan.original_debt_gbp == 100.0
    assert plan.status == PaymentPlanStatus.OFFERED and book.active_plans() == []
    assert "arrangement" in UNREACHED_EXITS


def test_a_bill_paid_on_its_due_date_opens_no_journey():
    on_time = _consumer_with(
        "ACC-OK",
        _event(LedgerEventType.BILL_DEBIT, "ACC-OK", 100.0, ISSUE, 1),
        _event(LedgerEventType.PAYMENT_CREDIT, "ACC-OK", 100.0, dt.date(2024, 1, 15), 1),
    )
    on_time.advance_collections_journey("ACC-OK", dt.date(2024, 3, 1))
    assert on_time.collections_journeys.journeys() == []


def _one_bill_behind(account, catch_up_on=None):
    """SYN-2016-550's shape on 209c3350ab: the first bill is missed, then every later bill is paid
    in full on its own due date and the missed one never is. `catch_up_on` pays it on that date."""
    events = []
    for n in range(1, 5):
        issued = dt.date(2024, n, 1)
        events.append(_event(LedgerEventType.BILL_DEBIT, account, 100.0, issued, n))
        if n > 1:
            events.append(_event(LedgerEventType.PAYMENT_CREDIT, account, 100.0,
                                 issued + dt.timedelta(days=14), n))
    if catch_up_on is not None:
        events.append(_event(LedgerEventType.PAYMENT_CREDIT, account, 100.0, catch_up_on, 99))
    consumer = _consumer_with(account, *events)
    consumer.advance_collections_journey(account, dt.date(2024, 5, 10))
    return consumer.collections_journeys.journeys()


def test_a_journey_does_not_cure_on_a_due_date_while_the_balance_it_opened_on_is_still_owed():
    """DEFECT (SYN-2016-550 on 209c3350ab, 2,510 of 3,413 cures on the book): a household one bill
    behind pays each new bill on its due date. FIFO puts the old 100 on the bill due that day, which
    reads 0 days overdue, and the desk closed the journey "cleared" and opened a new one the next day,
    every month, with the balance never lower. Can-cure beside it: the same household paying the
    arrears too on a due date does cure that day, so a desk that never cures cannot pass."""
    behind = _one_bill_behind("ACC-BEHIND")
    assert [j["exit"] for j in behind] == [None], [
        (j["exit"], [(s["stage"], s["on"]) for s in j["stages"]]) for j in behind]
    assert CURED not in [s["stage"] for s in behind[0]["stages"]]
    caught_up = _one_bill_behind("ACC-CAUGHT-UP", catch_up_on=dt.date(2024, 3, 15))
    assert [j["exit"] for j in caught_up] == [CURED]
    assert caught_up[0]["stages"][-1]["on"] == "2024-03-15"


def test_the_desk_refuses_a_step_issued_against_a_cleared_ledger():
    """A view that keeps escalating after the cash landed on 01-20 (it never re-reads the
    ledger): its next step, on the 01-29 trigger, must raise, not be recorded."""
    ledger = LedgerBook()
    for e in (_event(LedgerEventType.BILL_DEBIT, "ACC-X", 100.0, ISSUE, 1),
              _event(LedgerEventType.PAYMENT_CREDIT, "ACC-X", 100.0, dt.date(2024, 1, 20), 1)):
        ledger.post(e)

    def stale_view(account, segment, on):
        days = (on - dt.date(2024, 1, 15)).days
        return {"undisputed_overdue_gbp": 100.0, "max_days_overdue": days,
                "dunning_action": "reminder" if days < 14 else "final_notice",
                "dunning_channel": "letter"}

    desk = CollectionsJourneyDesk(
        view_at=stale_view,
        refuse_dunning_of_cleared_debt=lambda journey, account: refuse_dunning_of_a_cleared_debt(
            journey, lambda acc, on: ledger.ledger(acc).balance(on)),
    )
    with pytest.raises(DunningOfAClearedDebtError, match="final_notice"):
        desk.advance(ledger.ledger("ACC-X"), Segment.RESIDENTIAL, dt.date(2024, 3, 1))


def test_the_consumers_desk_is_wired_to_the_refusal():
    """The same stale view, put behind the consumer's own desk: the refusal the consumer wired
    (its ledger's balance) must fire. Guards the wiring, not only the invariant."""
    consumer = _consumer_with(
        "ACC-Y",
        _event(LedgerEventType.BILL_DEBIT, "ACC-Y", 100.0, ISSUE, 1),
        _event(LedgerEventType.PAYMENT_CREDIT, "ACC-Y", 100.0, dt.date(2024, 1, 20), 1),
    )

    def stale_view(account, segment, on):
        days = (on - dt.date(2024, 1, 15)).days
        return {"undisputed_overdue_gbp": 100.0, "max_days_overdue": days,
                "dunning_action": "reminder" if days < 14 else "final_notice",
                "dunning_channel": "letter"}

    consumer.collections_journeys._view_at = stale_view
    with pytest.raises(DunningOfAClearedDebtError):
        consumer.advance_collections_journey("ACC-Y", dt.date(2024, 3, 1))


def _journey(*stages, exit=None):
    return {"account_id": "ACC-J", "segment": "residential", "exit": exit,
            "stages": [{"stage": s, "on": on} for s, on in stages]}


def test_the_obligation_passes_a_lawful_journey_and_refuses_both_wrongful_shapes():
    owes = lambda acc, on: 100.0 if on < dt.date(2024, 2, 20) else 0.0  # noqa: E731
    lawful = _journey((MISSED_PAYMENT, "2024-01-16"), ("reminder", "2024-01-16"),
                      (CURED, "2024-02-20"), exit=CURED)
    assert dunning_of_a_cleared_debt(lawful, owes) == []
    on_a_cleared_balance = _journey((MISSED_PAYMENT, "2024-01-16"),
                                    ("final_notice", "2024-03-01"))
    after_its_cure = _journey((MISSED_PAYMENT, "2024-01-16"), (CURED, "2024-01-20"),
                              ("reminder_2", "2024-01-29"))
    assert [f["stage"] for f in dunning_of_a_cleared_debt(on_a_cleared_balance, owes)] == [
        "final_notice"]
    assert [f["stage"] for f in dunning_of_a_cleared_debt(after_its_cure, owes)] == ["reminder_2"]
    with pytest.raises(DunningOfAClearedDebtError):
        refuse_dunning_of_a_cleared_debt(on_a_cleared_balance, owes)


def test_a_lawful_offer_walk_passes_the_order_check_and_an_offer_after_the_cure_is_refused():
    """The order table must ACCEPT the shape the desk writes (else a table refusing every offer
    passes the refusal cases above), and R10 must still fire on a step after the cure -- the
    offered arrangement included, since an offer to a household that has paid is a demand for
    money not owed."""
    lawful = _journey((MISSED_PAYMENT, "2024-01-16"), (PLAN_OFFER_STEP, "2024-02-12"),
                      (ARRANGEMENT_OFFERED, "2024-02-12"), ("final_notice", "2024-03-11"),
                      (CURED, "2024-03-20"), exit=CURED)
    assert_journey_order_lawful(lawful, Segment.RESIDENTIAL)
    owes = lambda acc, on: 100.0 if on < dt.date(2024, 2, 20) else 0.0  # noqa: E731
    after_its_cure = _journey((MISSED_PAYMENT, "2024-01-16"), (PLAN_OFFER_STEP, "2024-02-12"),
                              (CURED, "2024-02-20"), (ARRANGEMENT_OFFERED, "2024-02-21"))
    assert [f["stage"] for f in dunning_of_a_cleared_debt(after_its_cure, owes)] == [
        ARRANGEMENT_OFFERED]
    after_cure_ladder = _journey((MISSED_PAYMENT, "2024-01-16"), ("reminder", "2024-01-22"),
                                 (CURED, "2024-02-20"), ("final_notice", "2024-03-11"))
    with pytest.raises(DunningOfAClearedDebtError, match="final_notice"):
        refuse_dunning_of_a_cleared_debt(after_cure_ladder, owes)


def test_the_obligation_is_registered_and_enforced_by_its_invariant():
    row = next(o for o in orr.REGISTER if o.id == "no_dunning_of_a_paid_debt")
    assert row.enforcing_invariant_key == DUNNING_REQUIRES_AN_UNCLEARED_DEBT.id
    assert DUNNING_REQUIRES_AN_UNCLEARED_DEBT in ALL_INVARIANTS
    assert "company/billing/collections_journey.py" in row.tracker_paths


@pytest.mark.parametrize("stages, exit, why", [
    ((("reminder", "2024-01-16"),), None, "a ladder step before any missed payment"),
    (((MISSED_PAYMENT, "2024-01-16"), ("reminder", "2024-01-10")), None, "dates backwards"),
    (((MISSED_PAYMENT, "2024-01-16"), (CURED, "2024-01-20"), ("reminder", "2024-01-29")),
     None, "a step after the cure"),
    (((MISSED_PAYMENT, "2024-01-16"), ("reminder", "2024-01-16")), CURED, "exit not last"),
    ((), None, "no stages"),
    (((MISSED_PAYMENT, "2024-01-16"), ("reminder_2", "2024-01-29"),
      (ARRANGEMENT_OFFERED, "2024-01-29")), None, "an arrangement offered off the plan step"),
    (((MISSED_PAYMENT, "2024-01-16"), (ARRANGEMENT_OFFERED, "2024-01-16")),
     None, "an arrangement offered before any ladder step"),
    (((MISSED_PAYMENT, "2024-01-16"), (PLAN_OFFER_STEP, "2024-02-12"),
      ("final_notice", "2024-03-11")), None, "a plan-offer step that offered no plan"),
    (((MISSED_PAYMENT, "2024-01-16"), (PLAN_OFFER_STEP, "2024-02-12"),
      (ARRANGEMENT_OFFERED, "2024-02-12"), (PLAN_OFFER_STEP, "2024-02-13"),
      (ARRANGEMENT_OFFERED, "2024-02-13")), None, "the same step re-entered to re-offer"),
    (((MISSED_PAYMENT, "2024-01-16"), (PLAN_OFFER_STEP, "2024-02-12"), (ARRANGEMENT, "2024-02-12")),
     ARRANGEMENT, "an arrangement agreed with no offer recorded"),
    (((MISSED_PAYMENT, "2024-01-16"), (PLAN_OFFER_STEP, "2024-02-12"),
      (ARRANGEMENT_OFFERED, "2024-02-12"), (ARRANGEMENT, "2024-02-12"),
      ("final_notice", "2024-03-11")), None, "dunning after the plan was agreed"),
])
def test_the_order_check_refuses_an_unlawful_walk(stages, exit, why):
    with pytest.raises(UnlawfulJourneyOrderError):
        assert_journey_order_lawful(_journey(*stages, exit=exit), Segment.RESIDENTIAL)


#: A window holding every branch the controls below need: February's first misses are observable
#: on 2016-02-29, so a cure, a day-7 reminder, a cure with no reminder and a day-28 plan offer all
#: fall inside it. Measured 2016-10-04 at this end: 12 journeys, 5 cured (4 with no reminder),
#: 5 reminded, 5 arrangements offered. The old end (03-02) predates any day-7 reminder. Moved to
#: 07-31 for W2_42 (2026-10-16): the first live 90-day prepayment offer falls on 2016-07-27, and
#: the 05-31 end reached no step past day 28. Moved to 12-31 when the book began drawing its fuel
#: from the home (2026-10-18): the 07-31 reach was ONE account, SYN-2016-016, which the redraw no
#: longer founds, and no end through 10-31 reaches day 90 on the new book. At 12-31 the first offer
#: falls on 2016-10-26 (SYN-2016-073g, again one account). The end also moves the campaign's quote
#: cutoff and so the book, which is why the reaching ends are not nested.
LIVE_WINDOW_END = "2016-12-31"

#: The answered run's window, apart from the shipped run's since 2026-11-23. 7527a2e36 collects a
#: leaving level household's schedule debit on its final bill, and the one 2016 offer
#: (ACC-SYN-2016-005, 2016-10-26) was to a household that had closed in June: once its debit was
#: collected, the 2016 window held no offer. 2017 holds three, ACC-SYN-2016-055, -099 and -390, and
#: each is dated three to four months after that household's final bill. So these controls are
#: non-vacuous here only because of a defect: the desk offers a prepayment meter to a household that
#: has left (SEAT_FINDING_THE_DESK_OFFERS_A_PREPAYMENT_METER_TO_A_HOUSEHOLD_THAT_HAS_LEFT_2026-11-23.md).
#: Fixed 2026-11-23 (the gate's `account_still_supplied` column): all three are now withheld, and the
#: two answered controls below were held strict-xfail until the window held an offer to a SUPPLIED
#: account. On 25 Nov (origin 95cec7822b plus the penny floor on a household's own instalment) both
#: XPASSed with the leaver guard green, so the marks are dropped. `made` asserts the offer exists, so
#: if the window empties again these go red rather than vacuous.
#:
#: It emptied again on 27 Nov, and the cause was the book, not the desk. A bisect from 95cec7822b
#: to ca45564141 named 311939bb7e, the 20 Oct stop rule: production went back to 400 supply points,
#: so a different population is drawn. On that book the `high` row offers no live Consent meter
#: through 2017 (6 rung decisions), 2018 (11), 2019 (21) or 2020 (26 decisions, 27 min of wall
#: clock). Each is withheld for one of three reasons: 14 had no arrangement answered on that debt,
#: 8 households had left, and 4 left the S&RP questions unanswered. No affordable window holds an
#: offer, and the world's answers are not ours to tune. So the two controls that need one are held
#: strict-xfail again, with both assertions whole. An offer in this window turns them XPASS, which
#: is red. The window stays 2017 because the leaver guard below still bites here
#: (ACC-SYN-2016-276). SEAT_FINDING_ORIGIN_IS_RED_ON_THE_ANSWERED_LIVE_CONSENT_RUN_..._2026-12-03.md.
#:
#: Correction, 4 Dec: the book was the trigger, not the cause. Five of 2017's six rung decisions
#: were journeys first observed past day 28 (e.g. ACC-PROS-2016-0374 at 80 days). They reached the
#: rung with no plan offered, so 27.8 withheld them, and the desk never decided the rung again
#: once the household answered a re-offer there: -0374 declined three and was never asked. With the
#: rung decided again after a declined re-offer, 2017 holds two live offers (ACC-SYN-2016-306 on
#: 2017-03-17, -003 on 2017-12-16) and withholds -0374 on S&RP unanswered. So the marks are
#: dropped. `made` asserts the offer exists, so an emptied window is red, not vacuous.
#: (test_the_consent_rung_is_decided_again_after_a_declined_reoffer.py.)
ANSWERED_WINDOW_END = "2017-12-31"


@pytest.fixture(scope="module")
def live_run(tmp_path_factory):
    from simulation.run_phase2b import main

    # A scratch ledger: with none, the run's payment triad aims at the live coupled gap ledger,
    # the guard refuses, and the run prints that refusal as a traceback beside any real failure.
    return main(report_end=LIVE_WINDOW_END,
                gap_ledger_path=tmp_path_factory.mktemp("gap") / "ledger.json")


@pytest.fixture(scope="module")
def live_journeys(live_run):
    return live_run["collections_journeys"]


@pytest.fixture(scope="module")
def answered_live_run(tmp_path_factory):
    """The same window with the world's plan answers switched on in-process at the register's
    `high` row (`plan_take_up_share` 0.53). The shipped curriculum value is unchanged: on it no
    plan offer is answered, so the Consent rung's 27.8 column refuses every live offer, and only a
    world that answers can show the gate permitting one (C32 tenth pass, items 1 and 5)."""
    import simulation.plan_offer_response as por
    from simulation.run_phase2b import main

    shipped = por.BASIS
    por.BASIS = por.basis_at("high")
    try:
        return main(report_end=ANSWERED_WINDOW_END,
                    gap_ledger_path=tmp_path_factory.mktemp("gap") / "ledger.json")
    finally:
        por.BASIS = shipped


def test_a_live_run_publishes_what_became_of_the_later_lump_settlements(live_run):
    """The run summary carries the lump counters, so a lump paid twice is seen on the surface and
    not only in a triad test. Published basis: no plan is agreed, so none can be paid twice."""
    lumps = live_run["later_settlements"]
    assert set(lumps) == {"delivered", "withdrawn", "crossed_despite_a_plan", "lost_at_close",
                          "already_cleared", "cut_to_balance", "crossed_after_close"}
    assert lumps["crossed_after_close"] == 0, "a gone household's lump crossed after its final bill"
    assert lumps["withdrawn"] == lumps["crossed_despite_a_plan"] == 0


def test_a_short_live_run_records_journeys_in_lawful_order_and_reaches_both_exits(live_journeys):
    assert live_journeys, "no account missed a payment -- the journey branch was never taken"
    assert any(len(j["stages"]) >= 2 for j in live_journeys)
    assert {j["exit"] for j in live_journeys} >= {CURED, None}
    for journey in live_journeys:
        assert_journey_order_lawful(journey, Segment(journey["segment"]))
        assert all(s["on"] <= LIVE_WINDOW_END for s in journey["stages"]), (
            f"{journey['account_id']} has a step decided after the run's last day")


def test_a_live_run_reminds_nobody_before_day_seven_and_takes_both_sides_of_that_wait(
        live_journeys):
    """On every live residential journey: no ladder step before the cited first-reminder day.
    And the partition first -- at least one journey cured inside the wait (the rare branch the
    old day-0 trigger made unreachable: 0 of 305 cures on the 2017 run) and at least one
    reminded, so a trigger that never fires cannot pass by reminding nobody."""
    residential = [j for j in live_journeys if j["segment"] == Segment.RESIDENTIAL.value]
    ladder = {s.action for s in dunning_path(Segment.RESIDENTIAL)}
    cured_unreminded = [j for j in residential if j["exit"] == CURED
                        and not any(s["stage"] in ladder for s in j["stages"])]
    reminded = [j for j in residential if any(s["stage"] == "reminder" for s in j["stages"])]
    assert cured_unreminded and reminded, (len(cured_unreminded), len(reminded))
    early = [(j["account_id"], s["stage"], s["days_overdue"]) for j in residential
             for s in j["stages"] if s["stage"] in ladder
             and s["days_overdue"] < _cited_first_reminder_day()]
    assert early == []


def test_a_live_run_offers_arrangements_only_straight_after_the_plan_offer_step(live_journeys):
    offered = [(j, i) for j in live_journeys for i, s in enumerate(j["stages"])
               if s["stage"] == ARRANGEMENT_OFFERED]
    assert offered, "no live journey reached the plan offer -- the arrangement stage is unreached"
    for journey, i in offered:
        assert journey["stages"][i - 1]["stage"] in (PLAN_OFFER_STEP, PLAN_REOFFER_STEP)
        assert journey["stages"][i]["household_acceptance"] is None
        # The live run asks the WORLD: the reason is the world's, not the desk's no-seam text.
        assert journey["stages"][i]["acceptance_gap"] not in (None, ARRANGEMENT_ACCEPTANCE_GAP)
    # A statute-barred write-off is the company's own act and needs no world answer.
    assert all(j["exit"] in (CURED, WRITE_OFF, None) for j in live_journeys), (
        "an exit other than cured/written-off/open was recorded with no world answer behind it")


def _consent_rung(journeys):
    return [s for j in journeys for s in j["stages"]
            if s["stage"] in (PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD)]


def test_a_live_run_withholds_the_prepayment_offer_at_the_ninety_day_rung(live_journeys):
    """W2_42's rung is reached by the run. On the shipped basis no plan offer is answered, so every
    live withhold names the 27.8 ground (C32 tenth pass, item 5: before, 5 of 6 were permitted on
    unanswered offers)."""
    shipped = _consent_rung(live_journeys)
    assert shipped, "no live journey reached the 90-day rung -- the prepayment route is unreached"
    assert all(s["stage"] == PREPAYMENT_WITHHELD and NO_ARRANGEMENT_OFFERED in s["decision"]
               for s in shipped), [s["decision"][:80] for s in shipped]


def test_an_answered_live_run_decides_the_consent_offer_both_ways(answered_live_run):
    """With the world's answers on, some household is offered, and no withhold says "never asked"
    or "no watch" (W2_43): the desk asks the S&RP questions and holds its own 27A watch."""
    answered = _consent_rung(answered_live_run["collections_journeys"])
    assert {s["stage"] for s in answered} == {PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD}, (
        "the gate does not decide the live Consent offer both ways")
    for s in answered:
        if s["stage"] == PREPAYMENT_WITHHELD:
            assert NO_SUITABILITY_FINDING not in s["decision"], s["decision"]
            assert NO_SELF_DISCONNECTION_WATCH not in s["decision"], s["decision"]


def test_the_world_counts_every_consent_offer_the_company_made(answered_live_run):
    """The world-side concealing count is over every offer the desk made, the end-of-run advance's
    included: taken before the journeys' last advance it counted 4 of 5 (C32 tenth pass). Defect:
    the count is read before the desk's last action, so a harm the company made goes uncounted."""
    made = sum(s["stage"] == PREPAYMENT_OFFERED
               for j in answered_live_run["collections_journeys"] for s in j["stages"])
    assert made, "no live Consent offer -- the count's agreement is untested"
    assert answered_live_run["consent_offers_to_concealing_households"]["offers"] == made


def _offers_after_the_household_left(run):
    """Every live Consent offer dated after the offered account's final bill month: the world's own
    record of each leaver's final month (`final_month_nets`, a harness reading; nothing here crosses
    the seam). A household that has left is supplied by someone else, and a prepayment meter is
    fitted at a supplied premise."""
    closed_through = {}
    for row in run["final_month_nets"]["rows"]:
        month = row["bill_month"]
        closed_through[row["account_id"]] = max(closed_through.get(row["account_id"], month), month)
    return [(j["account_id"], s["on"], closed_through[j["account_id"]])
            for j in run["collections_journeys"] for s in j["stages"]
            if s["stage"] == PREPAYMENT_OFFERED and j["account_id"] in closed_through
            and s["on"][:7] > closed_through[j["account_id"]]]


def test_every_live_consent_offer_goes_to_an_account_still_supplied(answered_live_run):
    """Defect: the desk asks a household that has left, by Consent, to take a prepayment meter at a
    premise the company no longer supplies (ACC-SYN-2016-005 on 2016-10-26, closed in June). The
    branch it guards is reached: some leaver's journey comes to the Consent rung in this window
    and is refused it -- by the Consent gate (PREPAYMENT_WITHHELD), or, since EH-M5 (24a3e1f222),
    earlier, by the hold that keeps a closed account off the on-supply ladder (ground
    supply_ended). EH-M5 moved every leaver to the second route, so a leg reading only the first
    went red while the property held. The hold lands at the final notice, the rung before Consent
    (1 of 70 leavers in the 2017 answered window, probed 10 Dec), so a leg reading it only at the
    Consent rung stayed red too."""
    assert answered_live_run["final_month_nets"]["rows"], "no leaver's final month -- untested"
    leavers = {r["account_id"] for r in answered_live_run["final_month_nets"]["rows"]}
    refused_at_the_gate = any(
        j["account_id"] in leavers and any(s["stage"] == PREPAYMENT_WITHHELD for s in j["stages"])
        for j in answered_live_run["collections_journeys"])
    held_off_the_ladder = any(
        r["account_id"] in leavers and r["rung"] in ("final_notice", PREPAYMENT_STEP)
        and r["ground"] == HELD_SUPPLY_ENDED
        for r in answered_live_run["collections_escalations_held"])
    assert refused_at_the_gate or held_off_the_ladder, (
        "no leaver came to the Consent rung -- the closed-account refusal is untested here")
    gone = _offers_after_the_household_left(answered_live_run)
    assert not gone, f"Consent offers to households that had left: {gone}"


class _World:
    """A stand-in household behind the seam: it answers every offer `accepted` at `instalment`,
    and pays (or misses) every instalment, one each 30 days after the plan was agreed. Asked for a
    prepayment meter by Consent, it has the meter changed when `moves`."""

    def __init__(self, accepted, instalment=None, paid=True, moves=False):
        self.accepted, self.instalment, self.paid, self.moves = accepted, instalment, paid, moves
        self.prepayment_asks = []

    def request_prepayment_move(self, account_id, requested_on, debt, months_outstanding):
        self.prepayment_asks.append((account_id, requested_on, debt, months_outstanding))
        return {"moved": self.moves, "reason": "household agreed" if self.moves else "declined"}

    def answer_plan_offer(self, account_id, offered_on, debt_gbp):
        reason = {True: "agreed", False: "declined", None: "the world cannot say"}[self.accepted]
        return {"accepted": self.accepted, "instalment": self.instalment, "reason": reason}

    def get_meter_recoveries(self, account_id, moved_on, debt, through):
        moved, out, n = dt.date.fromisoformat(moved_on), [], 1
        while (due := moved + dt.timedelta(days=7 * n)) <= dt.date.fromisoformat(through):
            out.append({"due": due.isoformat(), "amount_gbp": 5.0})
            n += 1
        return out

    def get_plan_instalments(self, account_id, agreed_on, through):
        out, n = [], 1
        while (due := agreed_on + dt.timedelta(days=30 * n)) <= through:
            out.append({"due": due.isoformat(), "paid": self.paid})
            n += 1
        return out


def _answered(account, world, *bills):
    """An account billed GBP 100 on each issue date and never paying, behind `world`."""
    consumer = PaymentObservationConsumer(ledger_book=LedgerBook(), plan_offers=world)
    for n, issued in enumerate(bills or (ISSUE,), 1):
        consumer.ledger_book.post(_event(LedgerEventType.BILL_DEBIT, account, 100.0, issued, n))
    return consumer


def test_the_household_s_answer_reaches_the_journey_and_every_answer_is_reachable():
    """Agree, decline and no-answer, in one control before what any of them does."""
    walks = {}
    for accepted in (True, False, None):
        consumer = _answered("ACC-A", _World(accepted, instalment=20.0 if accepted else None))
        consumer.advance_collections_journey("ACC-A", dt.date(2024, 4, 1))
        (journey,) = consumer.collections_journeys.journeys()
        (plan,) = consumer.collections_journeys.arrangements.plans_for_customer("ACC-A")
        walks[accepted] = journey, plan
        assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
    agreed, declined, unanswered = walks[True], walks[False], walks[None]
    assert agreed[0]["exit"] == ARRANGEMENT and agreed[0]["stages"][-1]["stage"] == ARRANGEMENT
    assert agreed[1].status == PaymentPlanStatus.ACTIVE and agreed[1].installment_gbp == 20.0
    offer = next(s for s in agreed[0]["stages"] if s["stage"] == ARRANGEMENT_OFFERED)
    assert offer["household_acceptance"] is True and offer["acceptance_gap"] is None
    for journey, plan in (declined, unanswered):
        assert journey["exit"] is None and ARRANGEMENT not in [s["stage"] for s in journey["stages"]]
        assert "final_notice" in [s["stage"] for s in journey["stages"]], "the ladder must resume"
    assert declined[1].status == PaymentPlanStatus.CANCELLED
    assert unanswered[1].status == PaymentPlanStatus.OFFERED
    gap = next(s for s in unanswered[0]["stages"] if s["stage"] == ARRANGEMENT_OFFERED)
    assert gap["household_acceptance"] is None and gap["acceptance_gap"] == "the world cannot say"


def test_a_plan_holds_only_the_debt_it_covers():
    """EP4 B2: a plan covers its debt AND ongoing use (`debt_and_collections.md`, "What a repayment
    plan covers"). Bills 01-01, 03-01 and 05-01 at GBP 100; the plan is agreed on the first's offer
    (02-12). One control over the partition:
      - kept, ongoing bills paid in their windows: the plan holds, one journey, the plan ACTIVE;
      - kept, ongoing bills unpaid: the 03-01 bill's miss (03-16) breaks the plan that day and a
        journey reopens on it, carrying the plan it broke -- the defect was this leg holding until
        the household reappeared at day 336;
      - instalments missed (03-13, 04-12), no March bill: the plan defaults on two misses, and the
        journey the 05-01 bill's miss opens (05-16) is not charged to ongoing use."""
    bills = (ISSUE, dt.date(2024, 3, 1), dt.date(2024, 5, 1))
    paid = _answered("ACC-P", _World(True, instalment=10.0, paid=True), *bills)
    for n, on in enumerate((dt.date(2024, 3, 10), dt.date(2024, 5, 10)), 90):
        paid.ledger_book.post(_event(LedgerEventType.PAYMENT_CREDIT, "ACC-P", 100.0, on, n))
    unpaid = _answered("ACC-U", _World(True, instalment=10.0, paid=True), *bills)
    missed = _answered("ACC-M", _World(True, instalment=10.0, paid=False), ISSUE, bills[2])
    walks = {}
    for consumer, account in ((paid, "ACC-P"), (unpaid, "ACC-U"), (missed, "ACC-M")):
        consumer.advance_collections_journey(account, dt.date(2024, 6, 30))
        desk = consumer.collections_journeys
        plan = desk.arrangements.plans_for_customer(account)[0]  # a reopened journey re-offers
        walks[account] = desk.journeys(), plan, desk.plans_broken_by_ongoing_use
        for journey in desk.journeys():
            assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
    # Every leg is reachable before any is judged.
    assert ([len(walks[a][0]) for a in ("ACC-P", "ACC-U", "ACC-M")] == [1, 2, 2]), walks
    journeys, plan, broken = walks["ACC-P"]
    assert [j["exit"] for j in journeys] == [ARRANGEMENT] and not broken
    assert plan.status == PaymentPlanStatus.ACTIVE and plan.missed_payments == 0
    journeys, plan, broken = walks["ACC-U"]
    assert plan.status == PaymentPlanStatus.DEFAULTED and plan.missed_payments == 0
    assert broken == [{"account_id": "ACC-U", "plan_id": plan.plan_id,
                       "agreed_on": plan.start_date.isoformat(), "on": "2024-03-16"}]
    assert journeys[1]["stages"][0]["stage"] == MISSED_PAYMENT
    assert journeys[1]["stages"][0]["on"] == "2024-03-16"
    assert journeys[1]["stages"][0]["plan_broken"] == [plan.plan_id]
    journeys, plan, broken = walks["ACC-M"]
    assert plan.status == PaymentPlanStatus.DEFAULTED and plan.missed_payments == 2 and not broken
    assert "plan_broken" not in journeys[1]["stages"][0]


def test_a_paid_instalment_posts_to_the_ledger_as_cash_and_a_repaid_plan_frees_the_account():
    """Two unpaid GBP 100 bills (01-01, 05-01). The plan agreed on the first at GBP 60 is paid
    (03-13 GBP 60, 04-12 GBP 40) or missed. Paid: exactly the plan's takings post as cash on the
    due dates, the plan completes, and the May miss opens a journey on GBP 100 -- the repaid debt
    is not dunned again. Missed: nothing posts and the May journey carries both bills. Both legs
    in one control."""
    walks = {}
    for paid in (True, False):
        consumer = _answered("ACC-R", _World(True, instalment=60.0, paid=paid),
                             ISSUE, dt.date(2024, 5, 1))
        consumer.advance_collections_journey("ACC-R", dt.date(2024, 6, 30))
        ledger = consumer.ledger_book.ledger("ACC-R")
        credits = [(e.valid_time, e.amount_gbp) for e in ledger.events()
                   if e.event_type == LedgerEventType.PAYMENT_CREDIT]
        first_plan = consumer.collections_journeys.arrangements.plans_for_customer("ACC-R")[0]
        journeys = consumer.collections_journeys.journeys()
        walks[paid] = credits, first_plan, journeys
        for journey in journeys:
            assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
    (paid_credits, paid_plan, paid_journeys) = walks[True]
    (missed_credits, missed_plan, missed_journeys) = walks[False]
    assert paid_plan.status == PaymentPlanStatus.COMPLETED
    assert paid_credits == [(dt.date(2024, 3, 13), 60.0), (dt.date(2024, 4, 12), 40.0)]
    assert sum(gbp for _, gbp in paid_credits) == paid_plan.original_debt_gbp
    assert paid_journeys[1]["stages"][0]["overdue_gbp"] == 100.0
    assert missed_plan.status == PaymentPlanStatus.DEFAULTED and missed_credits == []
    assert missed_journeys[1]["stages"][0]["overdue_gbp"] == 200.0


#: An S&RP conversation on which the household answered every question "no".
_CLEAR = {f: False for f in SuitabilityAnswers.__dataclass_fields__ if f != "asked_on"}


class _EveryAccount(dict):
    """The same conversation on record for every account."""
    def __init__(self, answers):
        super().__init__()
        self._answers = answers

    def get(self, _account, _default=None):
        return self._answers


def _suitable(consumer, finding=True):
    """finding True: a clear conversation; False: one naming a further-assessment ground
    (pregnancy); None: never asked. The consumer's own assessment reads it: the real S&RP path."""
    if finding is not None:
        consumer.suitability_answers = _EveryAccount(SuitabilityAnswers(
            dt.date(2024, 1, 2), **dict(_CLEAR, pregnancy_or_bereavement=not finding)))
    consumer.collections_journeys.self_disconnection_watch = lambda _account, on: ProtectionRecord(
        SELF_DISCONNECTION_WATCH, on, on + dt.timedelta(days=1))
    return consumer


def test_the_ninety_day_rung_asks_for_a_prepayment_meter_by_consent_and_takes_both_answers():
    """W2_42. An unpaid GBP 100 bill, no plan agreed, a positive S&RP finding held. At the 90-day
    rung the desk asks the world once and records the answer straight after the step. Both answers
    in one control before what either does: a changed meter ends the journey on `prepayment`; a
    refusal leaves it open."""
    walks = {}
    for moves in (True, False):
        world = _World(False, moves=moves)  # a declined plan: 27.8's offer answered
        consumer = _suitable(_answered("ACC-P", world))
        consumer.advance_collections_journey("ACC-P", dt.date(2024, 6, 30))
        (journey,) = consumer.collections_journeys.journeys()
        assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
        walks[moves] = journey, world.prepayment_asks
    (moved, moved_asks), (kept, kept_asks) = walks[True], walks[False]
    assert len(moved_asks) == len(kept_asks) == 1
    assert moved_asks[0][2] == 100.0 and moved_asks[0][3] >= 3
    stages = [s["stage"] for s in moved["stages"]]
    assert stages[-3:] == [PREPAYMENT_STEP, PREPAYMENT_OFFERED, PREPAYMENT]
    assert moved["exit"] == PREPAYMENT
    offer = next(s for s in kept["stages"] if s["stage"] == PREPAYMENT_OFFERED)
    assert offer["meter_moved"] is False and offer["move_reason"] == "declined"
    assert kept["exit"] is None and PREPAYMENT not in [s["stage"] for s in kept["stages"]]


def test_the_consent_offer_is_made_only_on_a_positive_suitability_finding():
    """C32's eighth blind Expert Hour, item 1: 27.6(a)(iii) offers a PPM only where safe and
    reasonably practicable, and Consent is not that finding. The whole partition in one control,
    before what any leg does: no finding and a negative one withhold and ask the world nothing; a
    positive one asks. A desk that withholds everything fails the True leg; one that ignores the
    finding fails the other two."""
    walks = {}
    for finding in (None, False, True):
        world = _World(False, moves=False)
        consumer = _suitable(_answered("ACC-S", world), finding)  # None: no finding held
        consumer.advance_collections_journey("ACC-S", dt.date(2024, 6, 30))
        (journey,) = consumer.collections_journeys.journeys()
        assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
        walks[finding] = [s["stage"] for s in journey["stages"]], journey, world.prepayment_asks
    assert all(PREPAYMENT_STEP in stages for stages, _, _ in walks.values())
    for finding, reason in ((None, NO_SUITABILITY_FINDING), (False, NOT_SUITABLE)):
        stages, journey, asks = walks[finding]
        assert asks == [] and PREPAYMENT_OFFERED not in stages
        assert stages[stages.index(PREPAYMENT_STEP) + 1] == PREPAYMENT_WITHHELD
        assert next(s for s in journey["stages"]
                    if s["stage"] == PREPAYMENT_WITHHELD)["decision"].startswith(reason), finding
    stages, _, asks = walks[True]
    assert len(asks) == 1 and PREPAYMENT_WITHHELD not in stages
    assert stages[stages.index(PREPAYMENT_STEP) + 1] == PREPAYMENT_OFFERED


def test_the_consent_offer_waits_on_an_arrangement_offer_the_household_answered():
    """C32 tenth pass, item 5: 27.6(a)(ii) instalments are "calculated in accordance with 27.8", so
    an arrangement offer nobody answered put no sum and is not one. The whole partition in one
    control, before what any leg does: a declined offer reaches the Consent offer; an unanswered
    offer, and a desk with no seam to ask, withhold it on the 27.8 ground and ask the
    world nothing. A gate that withholds everything fails the answered legs; the old boolean (any
    offer at all) fails the unanswered one."""
    walks = {}
    for label, world in (("declined", _World(False)), ("unanswered", _World(None))):
        consumer = _suitable(_answered("ACC-Q", world))
        consumer.advance_collections_journey("ACC-Q", dt.date(2024, 6, 30))
        (journey,) = consumer.collections_journeys.journeys()
        assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
        walks[label] = [s["stage"] for s in journey["stages"]], journey, world.prepayment_asks
    consumer = _suitable(PaymentObservationConsumer(ledger_book=LedgerBook()))
    consumer.ledger_book.post(_event(LedgerEventType.BILL_DEBIT, "ACC-Q", 100.0, ISSUE, 1))
    consumer.advance_collections_journey("ACC-Q", dt.date(2024, 6, 30))
    (journey,) = consumer.collections_journeys.journeys()
    walks["no seam"] = [s["stage"] for s in journey["stages"]], journey, []
    assert all(PREPAYMENT_STEP in stages for stages, _, _ in walks.values()), {
        k: v[0] for k, v in walks.items()}
    stages, _, asks = walks["declined"]
    assert len(asks) == 1 and PREPAYMENT_OFFERED in stages, stages
    for label in ("unanswered", "no seam"):
        stages, journey, asks = walks[label]
        assert asks == [] and PREPAYMENT_OFFERED not in stages, (label, stages)
        withheld = next(s for s in journey["stages"] if s["stage"] == PREPAYMENT_WITHHELD)
        assert withheld["decision"].startswith(NO_ARRANGEMENT_OFFERED), withheld["decision"]


def test_a_prepayment_step_with_no_offer_after_it_is_unlawful():
    with pytest.raises(UnlawfulJourneyOrderError, match=PREPAYMENT_OFFERED):
        assert_journey_order_lawful(_journey((MISSED_PAYMENT, "2024-02-01"),
                                             (PREPAYMENT_STEP, "2024-05-01")), Segment.RESIDENTIAL)


def test_a_desk_that_can_agree_plans_refuses_to_be_built_without_the_cash_seam():
    with pytest.raises(ValueError, match="cash seam"):
        CollectionsJourneyDesk(view_at=lambda *a: {}, refuse_dunning_of_cleared_debt=lambda *a: None,
                               plan_offers=_World(True, instalment=10.0))


def test_only_an_offered_plan_can_be_agreed_and_only_at_a_positive_instalment():
    book = PaymentPlanBook()
    plan = book.offer_plan("C", 100.0, ISSUE)
    for bad in (None, 0.0, -5.0):
        with pytest.raises(ValueError):
            book.accept_offer(plan.plan_id, bad)
    assert book.accept_offer(plan.plan_id, 25.0).status == PaymentPlanStatus.ACTIVE
    with pytest.raises(ValueError, match="active"):
        book.accept_offer(plan.plan_id, 25.0)


class _MeterWorld(_World):
    """`_World` whose meter stops deducting once the debt carried onto it is recovered, as a real
    debt-recovery rate does."""

    def get_meter_recoveries(self, account_id, moved_on, debt, through):
        rows, taken = [], 0.0
        for row in super().get_meter_recoveries(account_id, moved_on, debt, through):
            if taken >= debt - 0.005:
                break
            rows.append(dict(row, amount_gbp=min(row["amount_gbp"], round(debt - taken, 2))))
            taken += rows[-1]["amount_gbp"]
        return rows


def test_debt_on_a_meter_leaves_the_credit_ladder():
    """EP4 B1: debt moved onto a prepayment meter is recovered on the meter, so a meter's
    deductions posting as cash must not reopen a credit journey on the debt the meter carries (the
    defect: ACC-SYN-2016-012, low book, a journey reopened two days after the move at the same GBP
    384.11 and a plan was agreed on it while the meter deducted). One control over the partition,
    walked in two advances so the meter's cash dates are movers on the second:
      - meter: one journey, ending `prepayment`; no offer of any kind after the move;
      - meter, then a GBP 20 bill on 08-01 the meter does not carry: that excess opens a journey,
        though the whole balance is below the GBP 100 moved, because the meter has recovered more
        than 20 by then (a desk that never counts the meter's deductions holds it);
      - plan: held by the plan (one journey, `arrangement`);
      - neither: the journey stays open on the ladder."""
    later = dt.date(2024, 8, 1)
    legs = {"meter": (_MeterWorld(False, moves=True), False),
            "meter+excess": (_MeterWorld(False, moves=True), True),
            "plan": (_World(True, instalment=10.0, paid=True), False),
            "neither": (_World(False, moves=False), False)}
    walks = {}
    for leg, (world, extra) in legs.items():
        consumer = _suitable(_answered("ACC-B1", world, ISSUE))
        if extra:
            consumer.ledger_book.post(_event(LedgerEventType.BILL_DEBIT, "ACC-B1", 20.0, later, 52))
        # A GBP 20 ongoing bill after the move, paid in its window: its due day is a day the walk
        # steps on while the only balance overdue is the debt the meter carries.
        consumer.ledger_book.post(_event(LedgerEventType.BILL_DEBIT, "ACC-B1", 20.0,
                                         dt.date(2024, 5, 1), 50))
        consumer.ledger_book.post(_event(LedgerEventType.PAYMENT_CREDIT, "ACC-B1", 20.0,
                                         dt.date(2024, 5, 10), 51))
        for through in (dt.date(2024, 6, 30), dt.date(2024, 10, 31)):
            consumer.advance_collections_journey("ACC-B1", through)
        journeys = consumer.collections_journeys.journeys()
        for journey in journeys:
            assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
        walks[leg] = journeys, world.prepayment_asks
    # Every leg reaches its own end before any is judged.
    assert [j[0]["exit"] for j, _ in walks.values()] == [
        PREPAYMENT, PREPAYMENT, ARRANGEMENT, None], {k: [j["exit"] for j in v[0]]
                                                    for k, v in walks.items()}
    (moved,), asks = walks["meter"]
    assert len(asks) == 1
    moved_on = next(s["on"] for s in moved["stages"] if s["stage"] == PREPAYMENT)
    assert all(s["on"] <= moved_on for s in moved["stages"]), moved["stages"]
    journeys, _ = walks["meter+excess"]
    assert len(journeys) == 2 and journeys[1]["stages"][0]["on"] > later.isoformat()
    assert len(walks["plan"][0]) == 1
    assert len(walks["neither"][0]) == 1


def test_with_the_switch_on_the_ladder_sees_only_what_the_meter_does_not_carry(monkeypatch):
    """EP4 B1b, choice 1 (debt_and_collections.md, "Debt moved onto a prepayment meter"). A GBP 100
    debt moved onto a meter on 2024-04-14, recovered at GBP 5 a week; a GBP 60 bill on 06-01 (due
    06-15) left unpaid. Off, the journey that bill opens duns GBP 115 aged from January, day 153, and
    goes straight to the top rung: the meter's own debt is dunned again. One control over the
    partition, every leg walked before any is judged, the switch on:
      - meter: one journey, ending `prepayment` (the carried debt opens nothing);
      - meter+excess: a second journey opens on GBP 60 at day 1 and never asks for more than 60;
      - meter+excess, paid 07-20: that journey cures that day, though the meter still carries debt;
      - neither+excess: no meter, so the whole GBP 160 is dunned, aged from January;
      - plan: no meter, a kept plan, and a GBP 20 bill due 06-15 paid 06-10. That bill steps the walk
        while the plan's debt is still overdue, so the plan hold is asked and must still hold with the
        switch on (one journey, `arrangement`). Without the bill the closed journey is never stepped
        again and the hold is never asked: a switch that bypassed it passed this leg (mutation, 11 Dec).
    Defects each leg reds: the set-aside not reaching the view (60), the carried debt read at the
    walk's end rather than the step's day (a walk to 09-30 has read GBP 100 of deductions by then, so
    06-16 read nothing carried), and the cure still asking the ledger for the meter's debt."""
    import company.billing.collections_journey as desk_module
    monkeypatch.setattr(desk_module, "METER_DEBT_LEAVES_THE_LADDER", True)
    excess_on, paid_on = dt.date(2024, 6, 1), dt.date(2024, 7, 20)
    legs = {"meter": (_MeterWorld(False, moves=True), False, False),
            "meter+excess": (_MeterWorld(False, moves=True), True, False),
            "meter+excess paid": (_MeterWorld(False, moves=True), True, True),
            "neither+excess": (_World(False, moves=False), True, False),
            "plan": (_World(True, instalment=10.0, paid=True), False, False)}
    walks = {}
    for leg, (world, excess, paid) in legs.items():
        consumer = _suitable(_answered("ACC-B1B", world, ISSUE))
        if excess:
            consumer.ledger_book.post(
                _event(LedgerEventType.BILL_DEBIT, "ACC-B1B", 60.0, excess_on, 52))
        if paid:
            consumer.ledger_book.post(
                _event(LedgerEventType.PAYMENT_CREDIT, "ACC-B1B", 60.0, paid_on, 53))
        if leg == "plan":
            consumer.ledger_book.post(
                _event(LedgerEventType.BILL_DEBIT, "ACC-B1B", 20.0, excess_on, 54))
            consumer.ledger_book.post(
                _event(LedgerEventType.PAYMENT_CREDIT, "ACC-B1B", 20.0, dt.date(2024, 6, 10), 55))
        for through in (dt.date(2024, 5, 31), dt.date(2024, 9, 30)):
            consumer.advance_collections_journey("ACC-B1B", through)
        journeys = consumer.collections_journeys.journeys()
        for journey in journeys:
            assert_journey_order_lawful(journey, Segment.RESIDENTIAL)
        walks[leg] = journeys
    assert [len(j) for j in walks.values()] == [1, 2, 2, 1, 1], {k: len(v) for k, v in walks.items()}
    assert walks["meter"][0]["exit"] == PREPAYMENT
    assert walks["plan"][0]["exit"] == ARRANGEMENT, walks["plan"]
    after = walks["meter+excess"][1]["stages"]
    assert (after[0]["stage"], after[0]["overdue_gbp"], after[0]["days_overdue"]) == (
        MISSED_PAYMENT, 60.0, 1), after[0]
    assert max(s["overdue_gbp"] for s in after) == 60.0, after
    # Cured the day it was paid: asked of the whole ledger, the meter's own debt keeps it open until
    # the deductions have cleared that too, weeks later, and it still ends `cured`.
    cured = walks["meter+excess paid"][1]
    assert (cured["exit"], cured["stages"][-1]["on"]) == (CURED, paid_on.isoformat()), cured
    reoffer = [s for s in walks["neither+excess"][0]["stages"] if s["on"] >= "2024-06-16"]
    assert reoffer and reoffer[0]["overdue_gbp"] == 160.0 and reoffer[0]["days_overdue"] > 150

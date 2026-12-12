"""Prepayment debt (a): a credit account moved to a meter for debt repays through top-ups (2026-10-24).

Knowledge: `docs/market_research/debt_realism_three_world_fidelity_gaps.md` s.2, part (a).

What each control names as its own defect:

  * `test_meter_moves_happen_and_do_not_happen` -- a route that moves everyone or no-one passes every
    other test here; the control run (take-up off) must move nobody and the switched-on run somebody
    while some accounts stay on credit.
  * `test_the_company_ledger_receives_what_the_meter_collected` -- the move recorded but the
    deductions never posted: the account would sit overdue and be dunned for debt a meter is repaying.
  * `test_recovery_is_the_published_weekly_mean_per_fuel_and_never_exceeds_the_debt` -- the rate
    swapped between fuels, or a last deduction that overshoots the debt.
  * `test_bills_after_the_move_are_paid_before_use` -- the account moved but still billed as credit:
    it would fail a DD on a meter.
  * `test_a_lump_for_a_bill_before_the_move_is_withdrawn` -- the same arrears repaid twice, by lump and meter.
  * `test_a_write_off_never_takes_what_the_meter_already_recovered` -- a meter fitted inside a walk
    posts its deductions after every step of it, so a closed-account write-off later in that walk
    writes off debt the meter has taken (EP4 A: 7 of 8 moved accounts wrote off exactly that).
  * `test_the_meter_never_takes_the_account_into_credit` -- a pre-move bill paid late after the move
    pays the meter's debt as well, and the meter goes on taking all of it (EP4 B1c: RESI00012, GBP 360
    late, 43 deductions in credit, ending GBP 253.02 over). Its second leg reads the meter twice: on
    the harness every deduction is read at once, so a cap that forgot what was already taken passed.
"""
from __future__ import annotations

import datetime as dt
from datetime import date

import pytest

import simulation.payment_method_dynamics as pmd
import simulation.plan_offer_response as por
from background.live_payment_triad import LivePaymentTriad
from company.billing.winter_moratorium import SAFE_AND_PRACTICABLE, SELF_DISCONNECTION_WATCH
from company.regulatory.priority_services_register import ProtectionRecord
from simulation.plan_offer_response import HouseholdPlanBook


def _run(take_up: float) -> LivePaymentTriad:
    pmd.STRENGTHS = pmd.MethodStrengths(0.0, take_up)
    # Both runs answer plan offers (the register's `high` row, in-process): the Consent offer waits
    # on an arrangement offer the household answered (27.8; C32 tenth pass, item 5), and on the
    # shipped basis none is answered, so no meter could move whatever the take-up.
    por.BASIS = por.basis_at("high")
    triad = LivePaymentTriad()
    # Both runs hold a positive safe-and-reasonably-practicable finding, so take-up is the one
    # variable: without one the desk withholds every Consent offer (27.6(a)(iii), C32 eighth pass).
    triad._consumer.collections_journeys.prepayment_suitability = lambda _account, on: ProtectionRecord(
        SAFE_AND_PRACTICABLE, on, on + dt.timedelta(days=1))
    triad._consumer.collections_journeys.self_disconnection_watch = lambda _account, on: ProtectionRecord(
        SELF_DISCONNECTION_WATCH, on, on + dt.timedelta(days=1))
    for i in range(40):
        for m in range(1, 13):
            triad.record_period(customer_id=f"RESI{i:05d}", due_date=date(2020, m, 28),
                                amount_gbp=120.0, income_stress_value="high", segment="resi")
    triad.collections_journeys(date(2021, 12, 31))
    return triad


@pytest.fixture(autouse=True)
def _restore():
    saved, basis = pmd.STRENGTHS, por.BASIS
    yield
    pmd.STRENGTHS, por.BASIS = saved, basis


@pytest.fixture(scope="module")
def on_run():
    saved, basis = pmd.STRENGTHS, por.BASIS
    try:
        yield _run(1.0)
    finally:
        pmd.STRENGTHS, por.BASIS = saved, basis


def test_meter_moves_happen_and_do_not_happen(on_run):
    assert on_run._household_plans._meters, "no meter moved with take-up 1.0"
    assert len(on_run._household_plans._meters) < 40, "every account moved: the partition is one-sided"
    assert not _run(0.0)._household_plans._meters, "a meter moved with take-up off"


def test_the_company_ledger_receives_what_the_meter_collected(on_run):
    book = on_run._household_plans
    for account_id, (moved_on, debt) in book._meters.items():
        events = on_run._consumer.ledger_book.ledger(account_id).events()
        meter_cash = [e for e in events if ":meter:" in e.event_id]
        assert meter_cash, f"{account_id} moved on {moved_on} and no deduction reached its ledger"
        assert sum(e.amount_gbp for e in meter_cash) <= debt + 0.005


def test_recovery_is_the_published_weekly_mean_per_fuel_and_never_exceeds_the_debt():
    moved = date(2024, 1, 1)
    elec = pmd.meter_recoveries(100.0, moved, date(2024, 12, 31), "electricity")
    gas = pmd.meter_recoveries(100.0, moved, date(2024, 12, 31), "gas")
    assert elec[0] == {"due": "2024-01-08", "amount_gbp": 6.01}
    assert gas[0]["amount_gbp"] == 4.40
    for rows in (elec, gas):
        assert round(sum(r["amount_gbp"] for r in rows), 2) == 100.0
    assert len(elec) == 17 and elec[-1]["amount_gbp"] == pytest.approx(100 - 16 * 6.01)
    assert pmd.meter_recoveries(100.0, moved, moved + dt.timedelta(days=6)) == [], (
        "asking before the first top-up must see nothing")


def test_bills_after_the_move_are_paid_before_use():
    book = HouseholdPlanBook()
    book.record_meter("A", date(2020, 5, 1), 300.0)
    assert not book.on_meter("A", date(2020, 4, 30)) and book.on_meter("A", date(2020, 5, 28))
    assert not book.on_meter("B", date(2020, 5, 28))


def test_a_lump_for_a_bill_before_the_move_is_withdrawn():
    book = HouseholdPlanBook()
    book.record_meter("A", date(2020, 5, 1), 300.0)
    assert book.repays_through_plan("A", date(2020, 3, 28), date(2020, 7, 1))
    assert not book.repays_through_plan("A", date(2020, 5, 28), date(2020, 7, 1))
    assert not book.repays_through_plan("B", date(2020, 3, 28), date(2020, 7, 1))


def test_a_meter_takes_no_deduction_after_its_household_left():
    """EP4 B1d. Defect named: the meter kept taking the departed household's debt from top-ups at a
    premise it no longer lived at, with no end, and the desk posted it as cash. The partition is
    asserted together (left, stayed, paused before leaving), so a seam that stops every meter, or
    none, reds it."""
    from company.interfaces.sim_interface import LiveSimInterface
    book = HouseholdPlanBook()
    seam = LiveSimInterface(household_plans=book)
    moved, through = date(2024, 1, 1), date(2024, 12, 31)
    for acc in ("LEFT", "STAYED", "PAUSED"):
        book.record_meter(acc, moved, 300.0)
    book.record_supply_end("LEFT", date(2024, 2, 20))
    book.suspend_recovery("PAUSED", date(2024, 1, 20))
    book.record_supply_end("PAUSED", date(2024, 3, 1))
    dues = {acc: [r["due"] for r in seam.get_meter_recoveries(acc, moved.isoformat(), 300.0,
                                                               through.isoformat())]
            for acc in ("LEFT", "STAYED", "PAUSED")}
    assert dues["LEFT"] and max(dues["LEFT"]) <= "2024-02-20", dues["LEFT"]
    assert len(dues["LEFT"]) < len(dues["STAYED"]), "the household that stayed must go on paying"
    assert max(dues["STAYED"]) > "2024-02-20"
    assert dues["PAUSED"] and max(dues["PAUSED"]) <= "2024-01-20", "the earlier of pause and leaving"


def test_closing_an_account_tells_the_meter_the_last_day_supplied():
    """EP4 B1d. Defect named: the run closes the account but the world's meter is never told, so
    the seam's bound above is never reached in a book."""
    triad = LivePaymentTriad()
    triad.close_account("RESI00007", date(2024, 3, 14), last_supplied=date(2024, 2, 20))
    triad.close_account("RESI00008", date(2024, 3, 14))
    ends = triad._household_plans._supply_ended
    assert ends.get("ACC-RESI00007") == date(2024, 2, 20)
    assert "ACC-RESI00008" not in ends, "no last day supplied was told, so none may be assumed"


def test_a_write_off_never_takes_what_the_meter_already_recovered(on_run):
    # The harness bills 2020 only and walks to the end of 2021, so every account closes, and a meter
    # fitted after its last bill is fitted inside the walk that reaches the write-off date.
    written = {}
    for i in range(40):
        account_id = f"ACC-RESI{i:05d}"
        events = on_run._consumer.ledger_book.ledger(account_id).events()
        for wo in (e for e in events if "WRITE_OFF" in str(e.event_type)):
            balance = sum(e.amount_gbp if e.event_type.is_debit else -e.amount_gbp
                          for e in events if e.valid_time <= wo.valid_time)
            written.setdefault(account_id in on_run._household_plans._meters, []).append(
                (account_id, wo.valid_time, round(balance, 2)))
    # The guard can be taken: accounts that never moved are still written off.
    assert written.get(False), "nothing was written off: a desk that never writes off passes the rest"
    assert on_run._household_plans._meters, "no account moved, so the meter leg is never asked"
    in_credit = [w for rows in written.values() for w in rows if w[2] < -0.005]
    assert not in_credit, f"written off into credit on its own day (meter cash posted late): {in_credit}"


def test_the_meter_never_takes_the_account_into_credit(on_run):
    desk = on_run._consumer.collections_journeys
    book = on_run._consumer.ledger_book
    full, cut, into_credit = [], [], []
    for account_id, (_moved_on, debt) in on_run._household_plans._meters.items():
        ledger = book.ledger(account_id)
        taken = desk._meter_deductions.get(account_id, [])
        into_credit += [(account_id, d) for d, _gbp in taken if ledger.balance(d) < -0.005]
        (full if abs(sum(g for _d, g in taken) - debt) < 0.01 else cut).append(account_id)
    # Both legs are taken: a meter that recovers its whole debt, and one cut short by cash paid
    # another way. A cap that stops every meter early, or none, fails one of them.
    assert full, "no meter recovered its whole debt: the cap stops meters that are owed"
    assert cut, "no meter was cut short: the late-cash case (RESI00012) is not reached"
    assert not into_credit, f"deductions taken with the account in credit: {into_credit[:5]}"


class _Ledger:
    """GBP 40 owed at the move (under seven weeks of deductions, so the second read reaches the end of
    the debt), less every cash posting valued by the day asked."""

    def __init__(self, late):
        self.cash = list(late)

    def balance(self, as_of=None):
        return round(40.0 - sum(g for d, g in self.cash if as_of is None or d <= as_of), 2)


def test_a_meter_read_twice_still_takes_what_it_is_owed():
    from company.billing.collections_journey import CollectionsJourneyDesk

    class _Door:
        def get_meter_recoveries(self, account_id, moved_on, debt, through):
            return pmd.meter_recoveries(debt, date.fromisoformat(moved_on), date.fromisoformat(through))

    moved, reads = date(2024, 1, 1), (date(2024, 2, 1), date(2024, 3, 1))
    owed_in_full = sum(r["amount_gbp"] for r in pmd.meter_recoveries(40.0, moved, reads[-1]))
    taken = {}
    for name, late in (("none", []), ("late", [(date(2024, 1, 20), 20.0)])):
        ledger = _Ledger(late)
        desk = CollectionsJourneyDesk(view_at=lambda *a: {},
                                      refuse_dunning_of_cleared_debt=lambda *a: None,
                                      plan_offers=_Door(),
                                      post_cash=lambda _a, gbp, d, _r, cash=ledger.cash: cash.append((d, gbp)))
        desk._meters["C1"] = [moved, 40.0, 0, 0.0]
        for on in reads:
            desk._post_meter_deductions("C1", on, ledger)
        taken[name] = round(sum(g for _d, g in desk._meter_deductions.get("C1", [])), 2)
        assert ledger.balance() >= -0.005, f"{name}: the meter took the account into credit"
    assert taken["none"] == round(owed_in_full, 2), taken  # a cap forgetting what was taken stops here
    assert 0 < taken["late"] < taken["none"], taken

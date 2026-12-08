"""EP4 EH-M2, wired: the run's payment triad hands the company's OWN Priority Services Register to
the collections desk, so in a run a registered household is held below the final notice and the
agency rung, and an unregistered household with the same unpaid bills still reaches both.

Knowledge: `docs/market_research/company_debt_management.md`, "Small balances and households on the
PSR". What each control names as its own defect:

  * `test_in_a_run_a_registered_household_is_held_and_an_unregistered_one_climbs` -- the triad drops
    the register (no one is held: the 2026-12-08 state), or the hold reads it for every account (no
    one climbs). Both legs of the partition are asserted in ONE control, on the triad the run builds.
  * `test_the_run_builds_its_triad_with_the_register` -- run_phase2b builds the triad without the
    register, so the control above passes in a test and nothing is held in a book.
"""
from __future__ import annotations

import ast
import dataclasses
import datetime as dt
from pathlib import Path

import background.live_payment_triad as triad_mod
from background.live_payment_triad import LivePaymentTriad
from company.billing.collections_journey import HELD_PSR, escalation_rungs
from company.crm.account_hierarchy import Segment
from company.regulatory.priority_services_register import PriorityServicesRegister
from simulation.household import household_of
from simulation.vulnerability_state import (
    registration_notices,
    vulnerability_state,
    wire_registrations,
)

SEED = 42
FIRST_SUPPLIED = dt.date(2019, 1, 1)
RUN_END = dt.date(2019, 12, 31)


def _never_paid(monkeypatch):
    real = triad_mod.generate_payment_event

    def unpaid(*a, **k):
        return dataclasses.replace(real(*a, **k), result="failed", days_late=0, payment_date=None)

    monkeypatch.setattr(triad_mod, "generate_payment_event", unpaid)


def _one_of_each():
    """A household the world has disclose, and one it does not, by the world's own draw."""
    disclosing = undisclosing = None
    for i in range(1000):
        point = f"PSRW{i}"
        if vulnerability_state(household_of(point), SEED).discloses_psr:
            disclosing = disclosing or point
        else:
            undisclosing = undisclosing or point
        if disclosing and undisclosing:
            return disclosing, undisclosing
    raise AssertionError("the world drew no disclosing household in 1000")


def test_in_a_run_a_registered_household_is_held_and_an_unregistered_one_climbs(monkeypatch):
    _never_paid(monkeypatch)
    registered, unregistered = _one_of_each()
    register = PriorityServicesRegister(holds=lambda point: True)
    # The world sends both points' first supplied days; only the disclosing one crosses.
    for wire in wire_registrations(registration_notices(
            [(registered, FIRST_SUPPLIED), (unregistered, FIRST_SUPPLIED)], SEED)):
        register.receive_registration_wire(wire)
    assert [r.account_id for r in register.active_records] == [registered]

    triad = LivePaymentTriad(psr_register=register)
    for point in (registered, unregistered):
        for month in range(1, 5):
            triad.record_period(customer_id=point, due_date=dt.date(2019, month + 1, 14),
                                amount_gbp=300.0, income_stress_value="HIGH",
                                bill_month=f"2019-{month:02d}")
    journeys = triad.collections_journeys(RUN_END)
    stages = {a: [s["stage"] for j in journeys if j["account_id"] == a for s in j["stages"]]
              for a in (triad_mod.account_of(registered), triad_mod.account_of(unregistered))}
    held = triad.escalations_held()
    rungs = set(escalation_rungs(Segment.RESIDENTIAL))

    # The partition first: the unregistered balance reaches every escalation rung, held on none...
    assert rungs <= set(stages[triad_mod.account_of(unregistered)])
    assert not [r for r in held if r["account_id"] == triad_mod.account_of(unregistered)]
    # ...and the registered one is held on the register's ground (at whichever rungs its journey
    # reached before the world's settlement cured it), and takes neither.
    held_at = {r["rung"] for r in held if r["account_id"] == triad_mod.account_of(registered)
               and r["ground"] == HELD_PSR}
    assert held_at and held_at <= rungs
    assert not rungs & set(stages[triad_mod.account_of(registered)])


def test_the_run_builds_its_triad_with_the_register():
    tree = ast.parse(Path("simulation/run_phase2b.py").read_text())
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "LivePaymentTriad"]
    assert calls, "run_phase2b no longer builds a LivePaymentTriad"
    assert all(any(k.arg == "psr_register" for k in c.keywords) for c in calls), (
        "run_phase2b builds its payment triad without the company's PSR register")

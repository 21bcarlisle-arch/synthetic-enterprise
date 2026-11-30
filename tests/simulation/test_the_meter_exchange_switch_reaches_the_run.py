"""The run-level smart-meter-exchange switch reaches the bills the run publishes, and is stamped.

Defect this guards (2026-11-30, D48 flip prereg,
docs/staging/records/SEAT_PREREG_THE_SMART_METER_EXCHANGE_SWITCH_FOR_D48_2026-11-15.md, "The arms"):
`SimulatedReadFeed(smart_meter_exchange=...)` existed, and nothing on the run path passed it, so an
"on" arm could not be launched without editing the module default (which moves every lane's world).

The control goes through `run_phase4c_on_phase2b.build_monthly_bills`, the world's own wrapper that
`main()` calls with no switch argument, so the only route the switch has is the run's environment.
Premise X5 at base seed 42, acquired 2022-01-15, is exchanged on 2023-05-08 (the P0 test's account).

Mutations, run and reverted 2026-11-30: making `smart_meter_exchange_in_force` return the module
constant reds the first test; dropping `execution_mode.smart_meter_exchange` reds the stamp test.
"""

from __future__ import annotations

import json

import pytest

import company.billing.monthly_bill_assembly as assembly
import simulation.live_population as live_population
import simulation.meter_reads as mr
import simulation.run_phase4c_on_phase2b as p4c
from tests.company.billing.test_the_bill_prints_the_meter_in_force import EXCHANGED_ON, _records


@pytest.fixture
def traditional_account(monkeypatch):
    monkeypatch.setattr(assembly, "get_customer", lambda cid: {
        "customer_id": cid, "commodity": "electricity", "acquisition_date": "2022-01-15",
        "smart_meter": False, "contract_type": "fixed_1yr", "segment": "resi"})
    monkeypatch.setattr(live_population, "run_base_seed", lambda: 42)


def _run_bills(monkeypatch, value):
    if value is None:
        monkeypatch.delenv(mr.SMART_METER_EXCHANGE_ENV, raising=False)
    else:
        monkeypatch.setenv(mr.SMART_METER_EXCHANGE_ENV, value)
    events: list = []
    bills = p4c.build_monthly_bills(_records(), set(), read_events_out=events)
    return bills, events


def test_switched_on_for_the_run_an_account_bills_traditional_then_smart(
        traditional_account, monkeypatch):
    on, events = _run_bills(monkeypatch, "1")
    printed = {b["period_end"]: b["meter_type"] for b in on}
    # The partition is taken both ways, so a switch that never reaches the feed fails here.
    assert set(printed.values()) == {"traditional", "smart"}, printed
    assert printed == {pe: ("smart" if pe >= EXCHANGED_ON else "traditional") for pe in printed}
    assert printed == {e.period_end: e.meter_type for e in events}


def test_switched_off_the_run_is_byte_identical_and_unset_is_the_module_default(
        traditional_account, monkeypatch):
    dump = lambda b: json.dumps(b, sort_keys=True, default=str)  # noqa: E731
    unset, _ = _run_bills(monkeypatch, None)
    default, _ = _run_bills(monkeypatch, "1" if mr.SMART_METER_EXCHANGE else "0")
    off, _ = _run_bills(monkeypatch, "0")
    assert dump(unset) == dump(default)
    assert {b["meter_type"] for b in off} == {"traditional"}


def test_a_malformed_switch_refuses_by_name(monkeypatch):
    monkeypatch.setenv(mr.SMART_METER_EXCHANGE_ENV, "true")
    with pytest.raises(ValueError, match=mr.SMART_METER_EXCHANGE_ENV):
        mr.SimulatedReadFeed()


def test_the_run_output_stamps_which_switch_it_ran(monkeypatch, tmp_path):
    import tools.run_annual_report as rar
    from tests.tools.test_the_published_run_output_names_its_world_and_adds_up import (
        _adding_up,
        _run_main,
    )

    monkeypatch.setattr(rar, "run_phase4c_on_phase2b", lambda report_end=None: {"raw": True})
    monkeypatch.setattr(rar, "extract_report_data", lambda raw: _adding_up())
    monkeypatch.setattr(rar, "generate_annual_report", lambda data: "report")
    # `main()` writes the variable into os.environ itself; setting it here first is what makes
    # monkeypatch restore it afterwards (a delenv of an absent key records nothing to undo).
    monkeypatch.setenv(mr.SMART_METER_EXCHANGE_ENV, "")
    stamped = {}
    for flag in ("0", "1"):
        path = _run_main(monkeypatch, tmp_path / flag, "--smart-meter-exchange", flag)
        stamped[flag] = json.loads(path.read_text())
    assert stamped["0"]["execution_mode"]["smart_meter_exchange"] == "off"
    assert stamped["1"]["execution_mode"]["smart_meter_exchange"] == "on"
    for written in stamped.values():
        assert "execution_mode.smart_meter_exchange" in written["run_identity_fields"]

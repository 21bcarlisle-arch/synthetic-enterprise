"""A won switch is supplied on its own fuel's terms, by construction.

The whole-run control (`test_run_phase2b.py::test_a_win_from_a_gas_only_household_is_supplied_as_gas`)
needs the window to win a gas-only household, and which households a window wins moves with every
redraw of the book: after 857de9a4e7 the 2016-2018 window won none, and the control went red on
origin for a defect nobody made. This file builds the gas-only win itself, so the branch is taken
whatever the book draws.
"""
from __future__ import annotations

import simulation.run_phase2b as p2b
from simulation.household_demand_shape import SeasonalGasRefusal


def _calls(monkeypatch):
    seen = {"gas": [], "electricity": []}

    def gas(record, gas_records, **kw):
        seen["gas"].append((record["customer_id"], gas_records, kw))
        return [{"acquisition_date": record["acquisition_date"], "fuel": "gas"}]

    def elec(leg, start, end, elec_records, eac, **kw):
        seen["electricity"].append((leg, elec_records, eac, kw))
        return [{"acquisition_date": start, "fuel": "electricity"}]

    monkeypatch.setattr(p2b, "_build_gas_renewal_schedule", gas)
    monkeypatch.setattr(p2b, "build_renewal_schedule", elec)
    return seen


def _win(commodity: str) -> dict:
    return {"customer_id": "SYN-2017-042_3", "acquisition_date": "2017-03-01",
            "commodity": commodity, "segment": "resi", "tariff_type": "fixed"}


def _schedule(record, splits, refusals):
    return p2b.won_switch_schedule(
        record, "SYN-2017-042", gas_records=["GAS"], elec_records=["ELEC"],
        report_end="2018-12-31", eac_kwh=None if record["commodity"] == "gas" else 3100.0,
        lookback_temps_fn=None, gas_splits=splits, gas_refusals=refusals)


def test_both_fuels_of_a_won_switch_can_be_taken(monkeypatch):
    """The partition first: a guard that sent every win down one builder would pass a leg per
    branch. Defect named: a win's fuel ignored, so one builder strikes every win."""
    seen = _calls(monkeypatch)
    _schedule(_win("gas"), {}, [])
    _schedule(_win("electricity"), {}, [])
    assert len(seen["gas"]) == 1 and len(seen["electricity"]) == 1, seen


def test_a_win_from_a_gas_only_household_is_struck_by_the_gas_builder(monkeypatch):
    """Defect named: a gas win settled on the electricity branch (the 20 Nov run refused 2 of 16
    wins this way), or struck on the electricity tariff history."""
    seen = _calls(monkeypatch)
    terms = _schedule(_win("gas"), {}, [])
    assert seen["electricity"] == []
    (leg, records, kw), = seen["gas"]
    assert leg == "SYN-2017-042_3" and records == ["GAS"]
    assert kw["report_end"] == "2018-12-31"
    assert [t["fuel"] for t in terms] == ["gas"]


def test_a_gas_win_carries_its_premises_seasonal_split(monkeypatch):
    """The won leg reads its premise's fabric series, so its seasonal split is the premise's, as
    for an incoming occupant. Defect named: a gas win settling on the population constant."""
    _calls(monkeypatch)
    split = object()
    splits = {"SYN-2017-042": split}
    _schedule(_win("gas"), splits, [])
    assert splits["SYN-2017-042_3"] is split

    refused: list = [SeasonalGasRefusal("SYN-2017-042", "trace too short")]
    _schedule(_win("gas"), {}, refused)
    assert [r.customer_id for r in refused] == ["SYN-2017-042", "SYN-2017-042_3"]


def test_an_electricity_win_carries_no_gas_split(monkeypatch):
    """Defect named: the split carried onto an electricity leg, which would then read as a gas
    household's shape."""
    _calls(monkeypatch)
    splits = {"SYN-2017-042": object()}
    _schedule(_win("electricity"), splits, [])
    assert "SYN-2017-042_3" not in splits

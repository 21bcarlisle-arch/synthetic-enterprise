"""The company's electricity unit cost carries settlement losses read from the published record, and
never from the world's reading of it.

Defect this catches: the company's loss uplift taken from `simulation.hedged_settlement`'s
`SETTLEMENT_LOSSES_APPLIED`, from `simulation.policy_costs.get_electricity_loss_multiplier`, or from
any world module. That would hand the supplier the world's settlement as a pricing input (W6, the
epistemic wall). It also catches a switch that cannot be taken, and a gas term priced with
electricity's losses.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

import company.pricing.settlement_losses as losses
from company.interfaces.renewal_offer import term_cost_floor
from company.pricing.renewal_desk import pre_margin_unit_rate, strike_fixed_unit_rate

_MODULE = Path(losses.__file__)


def _floor(commodity: str) -> float:
    return pre_margin_unit_rate(80.0, "2022-04-01", 20.0, 30.0, commodity=commodity)


def _strike(commodity: str) -> float:
    return strike_fixed_unit_rate(
        tariff_type="fixed", company_forward_price_gbp_per_mwh=80.0, eac_kwh=2700,
        term_start="2022-04-01", published_policy_cost_per_mwh=20.0,
        published_network_cost_per_mwh=30.0, commodity=commodity,
    ).unit_rate_gbp_per_mwh


def test_the_switch_can_be_taken_and_moves_the_floor_and_the_strike_together(monkeypatch):
    """One control over the partition: off moves nothing, on lifts electricity's floor and strike
    by the same amount, and leaves gas alone."""
    monkeypatch.setattr(losses, "COMPANY_PRICES_SETTLEMENT_LOSSES", False)
    off = {c: (_floor(c), _strike(c)) for c in ("electricity", "gas")}
    assert off["electricity"] == off["gas"]

    monkeypatch.setattr(losses, "COMPANY_PRICES_SETTLEMENT_LOSSES", True)
    on = {c: (_floor(c), _strike(c)) for c in ("electricity", "gas")}
    assert on["gas"] == off["gas"]
    lift_floor = on["electricity"][0] - off["electricity"][0]
    lift_strike = on["electricity"][1] - off["electricity"][1]
    assert lift_floor > 0
    assert lift_floor == pytest.approx(lift_strike)
    # The term's cost floor that the save reads is the same number as writer 1's.
    assert term_cost_floor(80.0, "2022-04-01", 20.0, 30.0,
                           commodity="electricity") == on["electricity"][0]


def test_the_uplift_is_the_published_column_in_force_on_the_pricing_date(monkeypatch):
    """Apr-Sep 2022's published GB median, single rate, read from the commons artefact itself."""
    import json
    record = json.loads(losses._CAP_LOSS_COMMONS.read_text())
    column = next(p for p in record["periods"] if p["starts"] <= "2022-04-01" < p["ends_before"])
    monkeypatch.setattr(losses, "COMPANY_PRICES_SETTLEMENT_LOSSES", True)
    assert losses.energy_cost_per_metered_mwh(
        100.0, commodity="electricity", as_of="2022-04-01"
    ) == pytest.approx(100.0 * column["single_rate"]["gb_median"])


def test_switched_on_an_unnamed_fuel_is_refused_with_its_reason(monkeypatch):
    monkeypatch.setattr(losses, "COMPANY_PRICES_SETTLEMENT_LOSSES", True)
    with pytest.raises(ValueError, match="needs the commodity"):
        _floor(None)


def test_the_uplift_does_not_move_when_the_world_settles_differently(monkeypatch):
    """The wall, behaviourally: break the world's loss reading every way it can be reached, and the
    company's price does not move."""
    import simulation.hedged_settlement as world_settlement
    import simulation.policy_costs as world_costs

    monkeypatch.setattr(losses, "COMPANY_PRICES_SETTLEMENT_LOSSES", True)
    before = _floor("electricity")
    monkeypatch.setattr(world_settlement, "SETTLEMENT_LOSSES_APPLIED",
                        not world_settlement.SETTLEMENT_LOSSES_APPLIED)
    monkeypatch.setattr(world_costs, "get_electricity_loss_multiplier", lambda *a, **k: 7.0)
    monkeypatch.setattr(world_settlement, "get_electricity_loss_multiplier",
                        lambda *a, **k: 7.0)
    assert _floor("electricity") == before


def test_the_reading_names_no_world_module_or_world_symbol():
    """The wall, statically: the module imports nothing from the world and names none of the
    world's loss symbols, so a later edit cannot route the uplift through them."""
    tree = ast.parse(_MODULE.read_text())
    imported = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    imported += [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    assert not [m for m in imported if m.split(".")[0] in ("sim", "simulation")], imported
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    names |= {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not names & {"SETTLEMENT_LOSSES_APPLIED", "get_electricity_loss_multiplier",
                        "loss_cost_gbp", "_loss_multiplier"}

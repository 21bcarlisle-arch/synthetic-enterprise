"""An electric-heated home leaves part of the home unheated, and that zone floats.

Source: docs/market_research/how_electric_heated_homes_heat_by_main_fuel_efus_ehs_2026-12-01.md (E4, E5).
Arm and pre-registration: docs/staging/SEAT_FINDING_ELECTRIC_HEATED_HOMES_HEAT_PART_OF_THE_HOME_ARM_2026-12-02.md.

Defects each test names:
  * the draw never takes the rare branches (every home whole, or every home one room off), which
    would pass every test asking "what does a home with a room off do";
  * the draw leaks to gas homes, whose E4 rate is a separate arm;
  * the zone's heat loss is subtracted whole (u*H) rather than in series through the coupling;
  * the trace sizes or solves on the wrong vector, so the room that is off changes nothing.
"""
from __future__ import annotations

import dataclasses
import datetime as dt

import pytest

from simulation import fabric_physics as fp
from simulation import premise_trace as pt
from simulation.household import HeatingSystem
from tests.simulation.test_premise_trace import make_household


def _shares(system: HeatingSystem, bedrooms: int = 3, n: int = 3000) -> list[float]:
    home = make_household(heating_system=system, bedrooms=bedrooms)
    return [fp.partial_home_heating_for(f"P{i}", home).unheated_share for i in range(n)]


def test_every_branch_of_the_draw_is_taken_and_the_any_room_rate_is_e4s():
    shares = _shares(HeatingSystem.ELECTRIC_STORAGE)
    seen = {round(s, 4) for s in shares}
    # 3 bedrooms -> 6 rooms: none, one, two, three rooms off are all reachable.
    assert seen == {0.0, round(1 / 6, 4), round(2 / 6, 4), round(3 / 6, 4)}
    any_off = sum(s > 0 for s in shares) / len(shares)
    assert abs(any_off - fp.ELECTRIC_HOME_ANY_ROOM_OFF_SHARE) < 0.03


def test_direct_electric_draws_too_and_gas_and_heat_pump_homes_stay_whole():
    assert any(s > 0 for s in _shares(HeatingSystem.ELECTRIC_DIRECT, n=200))
    for system in (HeatingSystem.GAS_BOILER_COMBI, HeatingSystem.HEAT_PUMP_AIR):
        assert set(_shares(system, n=200)) == {0.0}


def test_the_cap_holds_in_a_one_bedroom_home():
    assert max(_shares(HeatingSystem.ELECTRIC_STORAGE, bedrooms=1)) <= 0.6


def test_the_floating_zone_loses_heat_in_series_not_whole():
    p = fp.PartialHomeHeating(unheated_share=0.3, coupling_ratio=2.0)
    # u*H/(1+r) = 0.3/3 = 0.1 off, not 0.3.
    assert p.heat_loss_factor == pytest.approx(0.9)
    assert p.unheated_zone_c(20.0, 5.0) == pytest.approx(15.0)
    assert fp.WHOLE_HOME_HEATED.heat_loss_factor == 1.0


def test_the_heated_zone_vector_keeps_its_wind_consistent():
    params = fp.fabric_parameters(make_household(heating_system=HeatingSystem.ELECTRIC_STORAGE))
    p = fp.PartialHomeHeating(unheated_share=1 / 3)
    zone = p.apply(params)
    assert zone.heat_loss_coefficient_kw_per_k == pytest.approx(params.heat_loss_coefficient_kw_per_k * p.heat_loss_factor)
    for wind in (0.0, 4.0, 9.0):
        assert zone.with_wind(wind).heat_loss_coefficient_kw_per_k == pytest.approx(
            params.with_wind(wind).heat_loss_coefficient_kw_per_k * p.heat_loss_factor)


def test_a_storage_home_with_a_room_off_uses_less_at_the_same_setpoint(monkeypatch):
    weather = pt.load_trace_weather("C1", start=dt.date(2022, 1, 1), end=dt.date(2022, 1, 31))
    home = make_household(heating_system=HeatingSystem.ELECTRIC_STORAGE)
    behaviour = pt.behaviour_profile_for("P-room", home, seed=7, people_count=2)

    def run(partial: fp.PartialHomeHeating) -> pt.PremiseTrace:
        monkeypatch.setattr(pt, "partial_home_heating_for", lambda *a, **k: partial)
        return pt.generate_premise_trace(premise_id="P-room", household=home, weather=weather, seed=7,
                                         latitude_deg=pt.DEFAULT_LATITUDE_DEG, behaviour=behaviour)

    whole, part = run(fp.WHOLE_HOME_HEATED), run(fp.PartialHomeHeating(unheated_share=1 / 3))
    assert part.partial_home.unheated_share == pytest.approx(1 / 3)
    # The source is the whole home's and the setpoint is untouched (E1, E7).
    assert part.source == whole.source
    assert part.base_schedule == whole.base_schedule
    heat_whole = sum(d.heat_total_kwh for d in whole.days)
    heat_part = sum(d.heat_total_kwh for d in part.days)
    factor = fp.PartialHomeHeating(unheated_share=1 / 3).heat_loss_factor
    # Gains are held whole on the heated zone, so the heat falls by at least the H factor's share.
    assert heat_part < heat_whole * (factor + 0.01)
    assert sum(d.electricity_total_kwh for d in part.days) < sum(d.electricity_total_kwh for d in whole.days)
    assert dataclasses.replace(part, partial_home=fp.WHOLE_HOME_HEATED).fabric == whole.fabric

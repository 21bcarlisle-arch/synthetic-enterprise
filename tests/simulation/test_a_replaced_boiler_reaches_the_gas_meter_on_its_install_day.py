"""A boiler replaced mid-supply lowers the gas level on its install day, by NEED's measured saving.

Knowledge: docs/market_research/heat_pumps_and_fabric_measures_2026-10-25.md, "A replaced boiler's
measured saving". Before 2026-12-08 `gas_eac_multiplier_for_date` never read the event, so the world
asserted a zero saving (docs/staging/SEAT_FINDING_A_REPLACED_BOILER_NEVER_REACHES_THE_GAS_METER_2026-12-08.md).
"""

import datetime as dt

import pytest

from saas.customers import CUSTOMERS
from simulation.household import HeatingSystem
from simulation.household_demand import (
    CONDENSING_BOILER_GAS_SAVING_RANGE,
    HouseholdDemandRegister,
)
from simulation.life_events import generate_life_events
from simulation.premise_population import draw_premise_population

_GAS_BOILERS = (HeatingSystem.GAS_BOILER_COMBI, HeatingSystem.GAS_BOILER_SYSTEM)


@pytest.fixture(scope="module")
def register():
    return HouseholdDemandRegister(CUSTOMERS, seed=42)


def test_a_replaced_boiler_steps_the_gas_level_down_on_its_install_day_within_the_published_range(register):
    lo, hi = CONDENSING_BOILER_GAS_SAVING_RANGE
    graded = []
    for cid in register.all_customer_ids():
        events = register._events.get(cid, [])
        for e in events:
            if e.event_type != "boiler_replaced":
                continue
            hh = register.household_at_date(cid, e.event_date)
            if not (hh.is_residential and hh.is_gas_heated):
                continue
            if any(o is not e and o.event_date == e.event_date for o in events):
                continue  # another measure the same day: the step is not the boiler's alone
            before = (dt.date.fromisoformat(e.event_date) - dt.timedelta(days=1)).isoformat()
            saving = 1.0 - (register.gas_eac_multiplier_for_date(cid, e.event_date)
                            / register.gas_eac_multiplier_for_date(cid, before))
            graded.append((cid, e.event_date, saving))
    # The branch is taken: at least one replacement on a gas-heated home is graded at all.
    assert graded, "no mid-supply boiler replacement on a gas-heated home to grade"
    flat_or_out = [g for g in graded if not (lo - 1e-9 <= g[2] <= hi + 1e-9)]
    assert not flat_or_out, f"a replaced boiler left gas flat or outside [{lo}, {hi}]: {flat_or_out}"


def test_a_home_eligible_for_a_heat_pump_still_replaces_its_boiler_when_it_fits_none():
    # As an `elif` of the heat-pump branch, an eligible home never replaced its boiler.
    pop = draw_premise_population(400, base_seed=42, as_of=dt.date(2016, 1, 1))
    eligible = [p.household for p in pop
                if p.household.heating_system in _GAS_BOILERS and p.household.hp_eligible]
    assert eligible, "no heat-pump-eligible gas home drawn"
    replacing = 0
    for i, hh in enumerate(eligible):
        kinds = [e.event_type for e in generate_life_events(hh, 2016, 2025, seed=i)]
        if "boiler_replaced" in kinds and "heat_pump_installed" not in kinds:
            replacing += 1
    assert replacing > 0

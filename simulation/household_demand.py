"""Phase C -- Household-Driven EAC Integration.

Knowledge: docs/market_research/HUMAN_SIMULATION_RESEARCH.md (Finding 8, the EPC multipliers) and
docs/market_research/ons_consumption_profiles.md (the 3,100 kWh base).

Wires the Phase A household physical model and Phase B life events engine
into the settlement loop so that EPC rating, EV ownership, and solar
installations actually affect per-customer consumption.

Each customer consumption shape is scaled by a composite multiplier:

  epc_multiplier * (1 + ev_fraction) * max(0, 1 - solar_fraction)

Where:
  epc_multiplier  = epc_consumption_multiplier() from Household (EPC-D=1.25, EPC-E=1.55)
  ev_fraction     = ev_annual_kwh / base_eac  (additive load from EV charging)
  solar_fraction  = solar_annual_generation_kwh / base_eac  (net import reduction)
  base_eac        = segment-average EAC (denominator for fractions)

The multiplier is date-aware: life events change the household state over
the simulation period, so a solar install in 2021 reduces consumption from
that date onwards; an EV acquisition in 2019 increases it from that date.

Epistemic constraint: SIM ground truth. Company layer cannot read these
multipliers directly -- it observes consequences via billing records.
"""

from __future__ import annotations

import hashlib

from simulation.household import Household, build_household_register, household_of
from simulation.life_events import generate_life_events
from simulation.life_events import household_at_date as _household_at_date

SIM_START_YEAR = 2016
SIM_END_YEAR = 2025

# Phase D: residual gas fraction after heat pump installation.
# With ASHP + heat pump hot water cylinder, gas boiler is decommissioned.
# Residual: cooking only (~1,500 kWh/yr for typical UK home).
# 0.12 * declared AQ gives 1,440 kWh for a 12,000 kWh home.
GAS_HEAT_PUMP_RESIDUAL_FRACTION = 0.12

# A REPLACED BOILER'S MEASURED GAS SAVING, as a fraction of the household's whole gas use, by
# install year (heat_pumps_and_fabric_measures, "A replaced boiler's measured saving"). NEED's
# England and Wales MEDIAN condensing-boiler saving for each install year, read 8 Dec from the
# "Impact of measures by year of installation: England and Wales" table of NEED 2026 (the 2025
# edition agrees within 0.05 points for 2016-2022). 2024-2025 hold 2023's value (unmeasured).
# NEED's percentage is of whole-household gas, so it is applied to the whole multiplier, not to a
# heating share. The median, not the mean: NEED's means run 1-1.5 points lower (2023: 0.9%), and
# the world applies one step to every home, so the aggregate leans toward a larger saving.
# Source: https://www.gov.uk/government/statistics/national-energy-efficiency-data-framework-need-impact-of-measures-data-tables-2026
CONDENSING_BOILER_GAS_SAVING_BY_INSTALL_YEAR: dict[int, float] = {
    2016: 0.0562, 2017: 0.0567, 2018: 0.0523, 2019: 0.0434, 2020: 0.0374,
    2021: 0.0294, 2022: 0.0348, 2023: 0.0228, 2024: 0.0228, 2025: 0.0228,
}
# EVIDENCE RANGE: the lowest and highest NEED medians for these install years, Scotland's 2% (2023
# installs, NEED 2026) to E&W's 5.71% (2017 installs, NEED 2025 edition),
# docs/market_research/heat_pumps_and_fabric_measures_2026-10-25.md
CONDENSING_BOILER_GAS_SAVING_RANGE: tuple[float, float] = (0.020, 0.0571)
# The saving fades: "around a tenth lower in the fifth year after installation, than in the first"
# (NEED 2024-2026) and "just over a fifth" lower by year 7 (NEED 2020). Linear between those points
# from the first year, held after the seventh.
# Source: docs/market_research/heat_pumps_and_fabric_measures_2026-10-25.md
_BOILER_SAVING_FADE_POINTS: tuple[tuple[float, float], ...] = ((1.0, 0.0), (5.0, 0.10), (7.0, 0.20))


def boiler_saving_fade(years_since_install: float) -> float:
    """Fraction of a replaced boiler's first-year saving lost by `years_since_install`."""
    pts = _BOILER_SAVING_FADE_POINTS
    if years_since_install <= pts[0][0]:
        return 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if years_since_install <= x1:
            return y0 + (y1 - y0) * (years_since_install - x0) / (x1 - x0)
    return pts[-1][1]


def boiler_replacement_gas_factor(install_dates: list[str], date_str: str) -> float:
    """Multiplier on gas use on `date_str` from every boiler replaced on or before it.

    Each replacement saves against the boiler it replaced, so the steps compound. The step falls on
    the install day, as NEED fits it (heat_pumps_and_fabric_measures, "When a measure reaches the
    meter").
    """
    from datetime import date as _date

    factor = 1.0
    on = _date.fromisoformat(date_str[:10])
    for installed in install_dates:
        if installed[:10] > date_str[:10]:
            continue
        year = int(installed[:4])
        saving = CONDENSING_BOILER_GAS_SAVING_BY_INSTALL_YEAR.get(
            min(max(year, 2016), 2025))
        years = (on - _date.fromisoformat(installed[:10])).days / 365.25
        factor *= 1.0 - saving * (1.0 - boiler_saving_fade(years))
    return factor


RESI_BASE_EAC_KWH = 3_100.0
SME_BASE_EAC_KWH = 25_000.0
IC_BASE_EAC_KWH = 100_000.0

_SEGMENT_BASE_EAC: dict[str, float] = {
    "resi": RESI_BASE_EAC_KWH,
    "SME": SME_BASE_EAC_KWH,
    "I&C": IC_BASE_EAC_KWH,
}


def _base_eac_for_customer(customer: dict) -> float:
    declared = customer.get("eac_kwh")
    if declared and declared > 0:
        return float(declared)
    return _SEGMENT_BASE_EAC.get(customer.get("segment", "resi"), RESI_BASE_EAC_KWH)


def _cid_hash(cid: str) -> int:
    # Deterministic customer_id hash — independent of PYTHONHASHSEED
    return int(hashlib.md5(cid.encode()).hexdigest()[:8], 16)


class HouseholdDemandRegister:
    """Manages time-varying household physical state for all simulation customers."""

    def __init__(
        self,
        customers: list[dict],
        seed: int = 42,
        drawn_households: "dict[str, Household] | None" = None,
    ) -> None:
        """`drawn_households` (B12): the world's stock-representative dwelling for
        each DRAWN home, from `simulation.live_population.live_drawn_households()`.
        Omit it and every drawn home falls back to the authored-roster archetype
        default (`suburban_semi`/`"D"`), which is the mirror B12 repairs — so the
        live callers pass it and `test_the_run_gives_the_world_its_own_dwelling`
        pins that they do."""
        self._base_eac: dict[str, float] = {
            c["customer_id"]: _base_eac_for_customer(c) for c in customers
        }
        self._households: dict[str, Household] = build_household_register(
            customers, drawn_households
        )
        self._events: dict[str, list] = {}
        # A household that moved with us lives at a new dwelling from its move date
        # (`relocate`). Empty unless the move-with-us lever supplies one, so every lookup below
        # is the original one otherwise.
        self._relocated: dict[str, list[tuple[str, Household]]] = {}
        # ONE HOME, ONE LIFE. `build_household_register` aliases a gas leg to its primary's
        # Household; the event stream must follow the same alias, or the gas leg draws its own
        # babies, job losses and heat pump against the shared dwelling (PROS-2019-0208g installed a
        # heat pump its electricity never did: gas at the 0.12 residual, no ASHP uplift anywhere).
        # Primaries draw first, under their own seed as before; an orphaned leg (its own Household)
        # keeps its own draw.
        legs: list[str] = []
        for cid, hh in self._households.items():
            primary = household_of(cid)
            if primary != cid and self._households.get(primary) is hh:
                legs.append(cid)
                continue
            cid_seed = seed ^ (_cid_hash(cid) & 0xFFFF)
            self._events[cid] = generate_life_events(
                hh, SIM_START_YEAR, SIM_END_YEAR, seed=cid_seed
            )
        for cid in legs:
            self._events[cid] = self._events[household_of(cid)]

    def _events_in_force(self, customer_id: str, date_str: str) -> list:
        """The life events that shape this account's dwelling on `date_str`: after a move, only
        those from the move on, as `household_at_date` reads them."""
        for moved_on, _home in reversed(self._relocated.get(customer_id, ())):
            if date_str >= moved_on:
                return [e for e in self._events.get(customer_id, []) if e.event_date >= moved_on]
        return self._events.get(customer_id, [])

    def household_at_date(self, customer_id: str, date_str: str):
        for moved_on, at_new_home in reversed(self._relocated.get(customer_id, ())):
            if date_str >= moved_on:
                # Only the life events from the move on: what happened at the old dwelling stayed
                # there (a boiler replaced, panels fitted), and the household's own state as at
                # the move is already on the new record (`move_destination`).
                later = [e for e in self._events.get(customer_id, []) if e.event_date >= moved_on]
                return _household_at_date(at_new_home, later, date_str)
        hh = self._households.get(customer_id)
        if hh is None:
            return None
        return _household_at_date(hh, self._events.get(customer_id, []), date_str)

    def relocate(self, customer_id: str, moved_on: str, at_new_home: Household) -> None:
        """From `moved_on` (YYYY-MM-DD) this account's household lives at `at_new_home`. An account
        the register drew no household for (an incoming occupant) gets one from that date only."""
        moves = self._relocated.setdefault(customer_id, [])
        if moves and moved_on <= moves[-1][0]:
            raise ValueError(f"{customer_id}: a move on {moved_on} is not after {moves[-1][0]}")
        moves.append((moved_on, at_new_home))

    def epc_multiplier(self, customer_id: str, date_str: str) -> float:
        hh = self.household_at_date(customer_id, date_str)
        if hh is None:
            return 1.0
        return hh.epc_consumption_multiplier()

    def income_stress_at_date(self, customer_id: str, date_str: str):
        """Return the customer's IncomeStress level at a given date."""
        hh = self.household_at_date(customer_id, date_str)
        if hh is None:
            return None
        return hh.income_stress

    def eac_multiplier_for_date(self, customer_id: str, date_str: str) -> float:
        """Composite EAC multiplier: EPC * (1 + EV fraction + ASHP fraction) * (1 - solar fraction).

        Phase F: ASHP fraction adds ~5,500 kWh/yr electricity uplift when heat pump installed.
        This is symmetric with Phase D gas reduction (GAS_HEAT_PUMP_RESIDUAL_FRACTION = 0.12).
        """
        hh = self.household_at_date(customer_id, date_str)
        if hh is None:
            return 1.0
        base_eac = self._base_eac.get(customer_id, RESI_BASE_EAC_KWH)
        epc = hh.epc_consumption_multiplier()
        ev_kwh = hh.ev_annual_kwh()
        ashp_kwh = hh.ashp_annual_kwh()
        solar_kwh = hh.solar_annual_generation_kwh()
        ev_fraction = ev_kwh / base_eac if base_eac > 0 else 0.0
        ashp_fraction = ashp_kwh / base_eac if base_eac > 0 else 0.0
        solar_fraction = solar_kwh / base_eac if base_eac > 0 else 0.0
        return epc * (1.0 + ev_fraction + ashp_fraction) * max(0.0, 1.0 - solar_fraction)

    def dynamic_assets(self, customer_id: str, date_str: str) -> dict:
        """Time-varying asset dict (ev/solar/smart_meter) for the demand model."""
        hh = self.household_at_date(customer_id, date_str)
        if hh is None:
            return {}
        return {
            "ev": hh.has_ev,
            "solar": hh.has_solar,
            "smart_meter": hh.has_smart_meter,
            "battery": hh.has_battery,
            "battery_kwh": hh.battery_kwh,
        }

    def gas_eac_multiplier_for_date(self, customer_id: str, date_str: str) -> float:
        """Phase D: EPC-based multiplier for gas annual quantity."""
        hh = self.household_at_date(customer_id, date_str)
        if hh is None:
            return 1.0
        if not hh.is_residential:
            return 1.0
        if hh.is_heat_pump:
            return GAS_HEAT_PUMP_RESIDUAL_FRACTION
        if not hh.is_gas_heated:
            return 1.0
        # A boiler replaced mid-supply burns less gas from its install day (K2: leaving it out
        # asserts a zero saving NEED measured at 2-7%).
        replaced_on = [e.event_date for e in self._events_in_force(customer_id, date_str)
                       if e.event_type == "boiler_replaced" and e.event_date <= date_str]
        boiler = boiler_replacement_gas_factor(replaced_on, date_str)
        return hh.epc_consumption_multiplier() * boiler

    def event_count(self, customer_id: str) -> int:
        return len(self._events.get(customer_id, []))

    def all_customer_ids(self) -> list[str]:
        return list(self._households.keys())

    def income_stress_trajectory(self, customer_id: str, years: list) -> list:
        out = []
        for yr in years:
            date_str = str(yr) + '-12-31'
            stress = self.income_stress_at_date(customer_id, date_str)
            out.append({'year': yr, 'stress': stress.value if stress else 'low'})
        return out

    def life_event_history(self, customer_id: str) -> list:
        return [
            {'date': e.event_date, 'event_type': e.event_type}
            for e in self._events.get(customer_id, [])
        ]

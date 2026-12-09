from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Optional

# ECO participation threshold in domestic customers, per scheme period. Cited:
# docs/market_research/supplier_financial_reporting.md "Gap 4 settled" (SI 2014/3219, SI 2017/490,
# SI 2018/1183 art 2-3, SI 2022/875 art 4). The customer test binds TOGETHER with a supply-volume
# test (GWh of domestic electricity or gas), so a count below the threshold is exempt for certain,
# and a count above it is only over the customer half. ECO3's four phases count customers at the
# end of qualification years 2017, 2018, 2019 and 2020. Each licence counts separately, so a
# dual-fuel household is two customers (SI 2018/1183 art 3(4)).
# Rows: (scheme, first day, last day, threshold). 1 Oct to 2 Dec 2018 is no scheme at all.
ECO_OBLIGATION_THRESHOLD_DOMESTIC_CUSTOMERS: tuple[tuple[str, date, date, int], ...] = (
    ("ECO2", date(2015, 4, 1), date(2017, 3, 31), 250_000),
    ("ECO2t", date(2017, 4, 1), date(2018, 9, 30), 250_000),
    ("ECO3 phase 1", date(2018, 12, 3), date(2019, 3, 31), 250_000),
    ("ECO3 phase 2", date(2019, 4, 1), date(2020, 3, 31), 200_000),
    ("ECO3 phase 3", date(2020, 4, 1), date(2021, 3, 31), 150_000),
    ("ECO3 phase 4", date(2021, 4, 1), date(2022, 3, 31), 150_000),
    ("ECO4", date(2022, 4, 1), date(2026, 3, 31), 150_000),
)


def eco_thresholds_in_year(year: int) -> list[tuple[str, int]]:
    """(scheme period, threshold) for every period in force on any day of `year`."""
    first, last = date(year, 1, 1), date(year, 12, 31)
    return [(s, t) for s, a, b, t in ECO_OBLIGATION_THRESHOLD_DOMESTIC_CUSTOMERS if a <= last and b >= first]


def eco_lowest_threshold_in_year(year: int) -> Optional[int]:
    """The lowest customer threshold in force during `year`, or None when no period covers it.

    The lowest, because a count under it is exempt from every period that touched the year;
    reading any higher one would call a supplier exempt for a phase it was in.
    """
    found = [t for _, t in eco_thresholds_in_year(year)]
    return min(found) if found else None

_ECO_OBLIGATION_COST_PER_MWH: dict[str, float] = {
    "ECO2": 3.20, "ECO3": 4.50, "ECO4": 6.80,
}
_ECO_PHASE_YEARS: dict[str, tuple[int, int]] = {
    "ECO2": (2015, 2018),
    "ECO3": (2018, 2022),
    "ECO4": (2022, 2026),
}


class ECOPhase(str, Enum):
    ECO2 = "ECO2"
    ECO3 = "ECO3"
    ECO4 = "ECO4"


class MeasureCategory(str, Enum):
    INSULATION = "insulation"
    HEATING = "heating"
    SMART_CONTROLS = "smart_controls"
    RENEWABLES = "renewables"


@dataclass(frozen=True)
class ECODelivery:
    delivery_id: str
    phase: ECOPhase
    delivery_year: int
    customer_id: str
    category: MeasureCategory
    co2_saved_tonnes: float
    cost_gbp: float
    is_fuel_poor: bool

    @property
    def cost_per_tonne_co2(self) -> float:
        return round(self.cost_gbp / self.co2_saved_tonnes, 2) if self.co2_saved_tonnes > 0 else 0.0


class ECOObligationBook:
    def __init__(self, annual_electricity_supplied_mwh: float = 50_000.0) -> None:
        self._deliveries: list[ECODelivery] = []
        self.annual_electricity_supplied_mwh = annual_electricity_supplied_mwh

    def record_delivery(self, delivery: ECODelivery) -> ECODelivery:
        self._deliveries.append(delivery)
        return delivery

    def deliveries_for_phase(self, phase: ECOPhase) -> list[ECODelivery]:
        return [d for d in self._deliveries if d.phase == phase]

    def deliveries_for_year(self, year: int) -> list[ECODelivery]:
        return [d for d in self._deliveries if d.delivery_year == year]

    def total_co2_saved_tonnes(self, phase: Optional[ECOPhase] = None) -> float:
        dels = self.deliveries_for_phase(phase) if phase else self._deliveries
        return round(sum(d.co2_saved_tonnes for d in dels), 2)

    def total_cost_gbp(self, phase: Optional[ECOPhase] = None) -> float:
        dels = self.deliveries_for_phase(phase) if phase else self._deliveries
        return round(sum(d.cost_gbp for d in dels), 2)

    def estimated_annual_obligation_gbp(self, phase: ECOPhase) -> float:
        rate = _ECO_OBLIGATION_COST_PER_MWH.get(phase.value, 5.0)
        return round(self.annual_electricity_supplied_mwh * rate, 2)

    def fuel_poor_delivery_pct(self) -> float:
        if not self._deliveries:
            return 0.0
        return round(sum(1 for d in self._deliveries if d.is_fuel_poor) / len(self._deliveries) * 100, 2)

    def eco_summary(self) -> dict:
        return {
            "total_deliveries": len(self._deliveries),
            "total_co2_saved_tonnes": self.total_co2_saved_tonnes(),
            "total_cost_gbp": self.total_cost_gbp(),
            "fuel_poor_delivery_pct": self.fuel_poor_delivery_pct(),
            "eco4_estimated_annual_gbp": self.estimated_annual_obligation_gbp(ECOPhase.ECO4),
        }

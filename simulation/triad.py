"""Triad risk tracking and I&C demand curtailment for TNUoS avoidance.

Phase 27d: Triad risk tracking for I&C electricity customers.
Phase MT: I&C demand curtailment -- wires Triad notifications to actual demand
          reduction in the settlement run.

TNUoS (Transmission Network Use of System) charges for large I&C sites are
determined by the customer's consumption during the 3 highest national demand
settlement periods ('Triads') each winter. Triads must be at least 10 days
apart and occur in the November-February window.

A Triad charge is applied by the supplier after the winter ends, based on
the customer's actual consumption at those 3 periods × the applicable
TNUoS Triad tariff (£/kW/year). Until March 2023 that was ~£50-64/kW in London,
so a large I&C site paid £50-£100k+ a year and Triad avoidance mattered. From
April 2023 (CMP343) only the locational element is charged on Triad demand,
£4-7/kW in London and zero in zones 1-7, and avoidance is worth about a tenth.

This module:
  - Identifies candidate Triad periods from national system prices (high SSP
    is a proxy for high demand — not perfect but observable without NESO data)
  - Computes the customer's consumption at those periods
  - Estimates TNUoS Triad exposure (in kW demand and £)

Note: actual UK Triad periods are published by National Grid ESO after the
winter. Suppliers and customers try to predict them from demand/price signals.
Using SSP as a proxy for high-demand periods is the observable-data approach
a real supplier would take.
"""

from __future__ import annotations

from datetime import date
from typing import Callable

# Final HH TNUoS demand tariff, GBP/kW of Triad demand, zone 12 (London), keyed by the year of
# the November that opens the winter (winter 2022-23 -> 2022, charging year 2022/23). Every row
# is NESO's own final figure: docs/domain_artefact_library/regulatory/
# neso_tnuos_hh_demand_tariff_zone12.json holds the document, table and hash for each, and
# tests/architecture/test_year_keyed_rate_table_census.py pins this table to it.
# The fall at 2023 is CMP343 (the Targeted Charging Review): from April 2023 the residual is a
# per-site daily charge and only the locational element is still charged on Triad demand.
# (Corrected 2026-12-10. The table this replaced ran one charging year behind before 2023 and
# carried the pre-TCR ~GBP 60/kW through 2024, roughly ten times what was charged.)
_TNUOS_TRIAD_TARIFF_BY_YEAR: dict[int, float] = {
    2015: 46.24,
    2016: 51.870233,
    2017: 54.97,
    2018: 54.906683,
    2019: 59.175788,
    2020: 59.267002,
    2021: 59.186350,
    2022: 63.687789,
    2023: 4.374542,
    2024: 5.732674,
    2025: 7.405345,
    2026: 6.453239,
}


# Phase MT: Triad alert threshold and demand curtailment constants.
# SSP threshold for issuing Triad risk alerts (GBP/MWh).
# Calibration: UK winter SSP typically 40-80 GBP/MWh; crisis 2021-22 >200.
# 80 GBP/MWh represents elevated demand signal used in practice.
_TRIAD_ALERT_SSP_THRESHOLD: float = 80.0
# Risk periods for Triad: 16:00-19:30 (SP 33-39, half-hourly, 1-indexed).
_TRIAD_RISK_PERIODS: frozenset[int] = frozenset(range(33, 40))
# I&C demand reduction during Triad risk windows (portfolio-average response).
# Real-world: 65-75% of enrolled I&C sites respond; 25% reduction is conservative.
_IC_TRIAD_RESPONSE_REDUCTION: float = 0.25


def build_triad_alert_set(elec_records: list[dict]) -> frozenset[tuple[str, int]]:
    """Return (date_str, settlement_period) pairs where Triad alerts would fire.

    Alert criteria (all must hold):
    - Date in Triad season (Nov-Feb)
    - Settlement period in risk window (33-39, i.e. 16:00-19:30)
    - SSP >= _TRIAD_ALERT_SSP_THRESHOLD (high-demand price signal)

    Uses only observable market data (SSP). No company layer imports.
    Point-in-time safe: SSP is published for each settlement period.
    """
    alert_set: set[tuple[str, int]] = set()
    for rec in elec_records:
        sp = rec.get("settlementPeriod", 0)
        ssp = rec.get("systemSellPrice", 0.0)
        d = date.fromisoformat(rec["settlementDate"])
        if (
            d.month in _TRIAD_WINDOW_MONTHS
            and sp in _TRIAD_RISK_PERIODS
            and ssp >= _TRIAD_ALERT_SSP_THRESHOLD
        ):
            alert_set.add((rec["settlementDate"], sp))
    return frozenset(alert_set)


def make_triad_aware_shape_fn(
    base_fn: Callable[[str], list[float]],
    alert_set: frozenset[tuple[str, int]],
    reduction: float = _IC_TRIAD_RESPONSE_REDUCTION,
) -> Callable[[str], list[float]]:
    """Wrap a settlement shape function with I&C Triad demand curtailment.

    For each half-hour where (date_str, period) is in alert_set, demand is
    reduced by `reduction` fraction (default 25%).  All other periods and all
    dates outside Triad season are unaffected.
    """
    keep = 1.0 - reduction

    def _shape_fn(date_str: str) -> list[float]:
        shape = list(base_fn(date_str))
        for i, v in enumerate(shape):
            sp = i + 1
            if (date_str, sp) in alert_set:
                shape[i] = v * keep
        return shape

    return _shape_fn

# Triad window: November through February (months 11, 12, 1, 2)
_TRIAD_WINDOW_MONTHS = {11, 12, 1, 2}
# Minimum separation between Triad periods (days)
_MIN_TRIAD_SEPARATION_DAYS = 10
# Number of Triad settlement periods per winter
_N_TRIADS = 3


def _triad_year(date_str: str) -> int:
    """Return the charging year (winter start year) for a settlement date.

    The Triad year runs Nov-Feb. Nov/Dec belongs to the year that Nov falls in;
    Jan/Feb belongs to the previous year. E.g. Jan 2022 is part of winter 2021-22
    → triad_year = 2021.
    """
    d = date.fromisoformat(date_str)
    return d.year if d.month >= 11 else d.year - 1


def get_tnuos_tariff(triad_year: int) -> float:
    """Final HH TNUoS tariff (GBP/kW) for the winter starting in `triad_year`.

    Refuses a winter NESO has not published a final tariff for, rather than carrying the
    nearest one: across 2023 the nearest year is wrong by an order of magnitude.
    """
    if triad_year not in _TNUOS_TRIAD_TARIFF_BY_YEAR:
        raise ValueError(
            f"no final NESO HH TNUoS tariff is held for the winter starting {triad_year}; the "
            f"table covers {min(_TNUOS_TRIAD_TARIFF_BY_YEAR)}-{max(_TNUOS_TRIAD_TARIFF_BY_YEAR)}. "
            "Add the year from NESO's final tariff report to the commons artefact "
            "neso_tnuos_hh_demand_tariff_zone12.json and this table together."
        )
    return _TNUOS_TRIAD_TARIFF_BY_YEAR[triad_year]


def identify_triad_candidates(
    price_records: list[dict],
    triad_year: int,
) -> list[dict]:
    """Identify the 3 Triad settlement periods for a given winter.

    Uses system sell price (SSP) as a proxy for high national demand.
    The 3 highest-SSP periods in the Triad window (Nov-Feb), each at least
    10 days apart, are the Triad candidates.

    Returns list of up to 3 dicts: {settlementDate, settlementPeriod, systemSellPrice}
    sorted by date (chronological).
    """
    # Filter to Triad window for this winter
    nov_start = date(triad_year, 11, 1).isoformat()
    feb_end = date(triad_year + 1, 2, 28).isoformat()

    window_records = [
        r for r in price_records
        if nov_start <= r["settlementDate"] <= feb_end
        and date.fromisoformat(r["settlementDate"]).month in _TRIAD_WINDOW_MONTHS
    ]

    if not window_records:
        return []

    # Sort by SSP descending to find highest demand periods
    sorted_by_price = sorted(window_records, key=lambda r: r["systemSellPrice"], reverse=True)

    triads = []
    for candidate in sorted_by_price:
        if len(triads) >= _N_TRIADS:
            break
        cand_date = date.fromisoformat(candidate["settlementDate"])
        # Check minimum separation from already-selected triads
        too_close = any(
            abs((cand_date - date.fromisoformat(t["settlementDate"])).days) < _MIN_TRIAD_SEPARATION_DAYS
            for t in triads
        )
        if not too_close:
            triads.append(candidate)

    return sorted(triads, key=lambda r: (r["settlementDate"], r["settlementPeriod"]))


def compute_triad_exposure(
    customer_id: str,
    triad_periods: list[dict],
    settlement_records: list[dict],
    triad_year: int,
) -> dict:
    """Compute a customer's TNUoS Triad exposure for one winter.

    Matches customer's consumption at each Triad settlement period and
    computes estimated TNUoS charge based on average demand (kW).

    Returns:
      customer_id, triad_year, triad_periods (list of date/period/ssp/consumption_kw),
      avg_triad_kw (mean of 3 Triad demands in kW),
      estimated_tnuos_gbp (avg_triad_kw × tariff)
    """
    # Build consumption lookup: (date, period) → kWh
    consumption_lookup: dict[tuple[str, int], float] = {}
    for rec in settlement_records:
        if rec.get("customer_id") == customer_id:
            consumption_lookup[(rec["settlement_date"], rec["settlement_period"])] = rec["consumption_kwh"]

    tnuos_tariff = get_tnuos_tariff(triad_year)

    period_details = []
    for t in triad_periods:
        kwh = consumption_lookup.get((t["settlementDate"], t["settlementPeriod"]), 0.0)
        # Convert kWh in 30-min period to kW average demand
        kw = kwh * 2.0  # 30-min period → ×2 to get kW
        period_details.append({
            "date": t["settlementDate"],
            "period": t["settlementPeriod"],
            "system_ssp": t["systemSellPrice"],
            "consumption_kwh": round(kwh, 3),
            "demand_kw": round(kw, 1),
        })

    avg_triad_kw = (
        sum(p["demand_kw"] for p in period_details) / len(period_details)
        if period_details else 0.0
    )
    estimated_tnuos_gbp = avg_triad_kw * tnuos_tariff

    return {
        "customer_id": customer_id,
        "triad_year": triad_year,
        "triad_periods": period_details,
        "avg_triad_kw": round(avg_triad_kw, 1),
        "tnuos_tariff_gbp_per_kw": tnuos_tariff,
        "estimated_tnuos_gbp": round(estimated_tnuos_gbp, 2),
    }

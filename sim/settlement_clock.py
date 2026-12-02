"""GB settlement time, in one place: a settlement day's periods and which local half hour each one is.

The declared convention is docs/market_research/gb_time_convention_and_clock_change_days_2026-12-02.md.
In short: a settlement day is a GB LOCAL calendar day; its periods are counted in elapsed real half
hours from local midnight, so it has 46 periods on the spring clock change, 50 on the autumn one and
48 otherwise; a period's instant is UTC.

WHY THIS MODULE EXISTS. The world's readers (`sim.neso_carbon_intensity.settlement_key`,
`sim.grid_carbon_history.settlement_periods_on`) already had this right. The settlement writers did
not: they walked `range(1, 49)` on every day and indexed a household's 48-slot LOCAL-clock demand
shape by the period number. On an autumn day that drops periods 49 and 50 (an hour of consumption,
cost and revenue the published price record has); on both days every period after 01:00 GMT is
paired with the wrong hour of demand. `local_slot` is the one mapping from a period to the demand
shape's slot.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

# Not imported from sim.neso_carbon_intensity, which carries a fetcher: company/ reaches this module
# through the settlement engine, and company/ may not reach a socket even transitively.
LONDON = ZoneInfo("Europe/London")

__all__ = ["LONDON", "periods_on", "period_start_utc", "local_slot"]


def _midnight_utc(day: date) -> datetime:
    return datetime.combine(day, time(0, 0), tzinfo=LONDON).astimezone(timezone.utc)


@lru_cache(maxsize=8192)
def periods_on(day: str) -> int:
    """46, 48 or 50: the half hours between this GB local midnight and the next."""
    d = date.fromisoformat(day)
    return int((_midnight_utc(d + timedelta(days=1)) - _midnight_utc(d)).total_seconds() // 1800)


def period_start_utc(day: str, period: int) -> datetime:
    """The UTC instant settlement period `period` of settlement day `day` begins."""
    n = periods_on(day)
    if not 1 <= period <= n:
        raise ValueError(f"{day} has {n} settlement periods; period {period} does not exist")
    return _midnight_utc(date.fromisoformat(day)) + timedelta(minutes=30 * (period - 1))


@lru_cache(maxsize=65536)
def local_slot(day: str, period: int) -> int:
    """0..47: the local-clock half hour (00:00 = 0) in which this settlement period falls.

    On a 48-period day it is `period - 1`. On the spring day slots 2 and 3 (01:00-02:00 local)
    never happen and are skipped; on the autumn day slots 2 and 3 happen twice.
    """
    if periods_on(day) == 48:
        if not 1 <= period <= 48:
            raise ValueError(f"{day} has 48 settlement periods; period {period} does not exist")
        return period - 1
    local = period_start_utc(day, period).astimezone(LONDON)
    return local.hour * 2 + local.minute // 30

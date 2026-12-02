"""UK ToU period classification -- public market convention.

A settlement period is an elapsed half hour from GB local midnight, so a day has 46 periods on the
spring clock change, 50 on the autumn one and 48 otherwise (the declared convention:
docs/market_research/gb_time_convention_and_clock_change_days_2026-12-02.md). A peak window is a
window on the WALL CLOCK, so a period is banded by the local half hour it falls in, not by its
number: on a clock-change day period 15 is not 07:00.

UK ToU structure (simplified Agile/smart-tariff convention):
  Peak    -- morning (07:00-11:00) + evening (16:00-20:00) on weekdays
             local half hours 14-21 and 32-39 (00:00 = 0) on Mon-Fri
  Off-peak -- everything else (nights, weekends, shoulder hours)

This is a public UK energy market convention, read from the published GB clock (Europe/London).
Not a SIM internal -- any UK supplier knows their own ToU period definitions and the clock.
The world keeps its own reading in simulation/tou_periods.py; the two are pinned equal by
tests/simulation/test_settlement_daily.py::test_the_two_peak_band_definitions_still_agree.
"""
import datetime
from zoneinfo import ZoneInfo

_LONDON = ZoneInfo("Europe/London")
_UTC = datetime.timezone.utc
_MORNING_PEAK_SLOTS = range(14, 22)  # 07:00-11:00 local
_EVENING_PEAK_SLOTS = range(32, 40)  # 16:00-20:00 local


def local_slot(date_str: str, period: int) -> int:
    """0..47: the local-clock half hour in which settlement period `period` of `date_str` falls."""
    day = datetime.date.fromisoformat(date_str)
    midnight = datetime.datetime.combine(day, datetime.time(0, 0), tzinfo=_LONDON).astimezone(_UTC)
    nxt = datetime.datetime.combine(day + datetime.timedelta(days=1), datetime.time(0, 0),
                                    tzinfo=_LONDON).astimezone(_UTC)
    n = int((nxt - midnight).total_seconds() // 1800)
    if not 1 <= period <= n:
        raise ValueError(f"{date_str} has {n} settlement periods; period {period} does not exist")
    local = (midnight + datetime.timedelta(minutes=30 * (period - 1))).astimezone(_LONDON)
    return local.hour * 2 + local.minute // 30


def is_peak_period(date_str: str, period: int) -> bool:
    """Return True if this settlement period falls in a peak ToU window on the local clock.

    Peak is morning (07:00-11:00) or evening (16:00-20:00) on weekdays.
    """
    if datetime.date.fromisoformat(date_str).weekday() >= 5:
        return False
    slot = local_slot(date_str, period)
    return slot in _MORNING_PEAK_SLOTS or slot in _EVENING_PEAK_SLOTS

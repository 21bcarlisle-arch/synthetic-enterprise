"""Time-of-Use period classification for UK half-hourly settlement.

A settlement period is an elapsed half hour from GB local midnight: 46 periods on the spring
clock change, 50 on the autumn one, 48 otherwise (sim/settlement_clock.py; the declared convention
is docs/market_research/gb_time_convention_and_clock_change_days_2026-12-02.md). A peak window is
on the WALL CLOCK, so a period is banded by the local half hour it falls in
(`sim.settlement_clock.local_slot`), never by its number.

UK ToU structure (simplified Agile/smart-tariff convention):
  Peak    — morning (07:00-11:00) + evening (16:00-20:00) on weekdays
             local half hours 14-21 and 32-39 (00:00 = 0) on Mon-Fri
  Off-peak — everything else (nights, weekends, shoulder hours)

Revenue-neutral design: with approx. 30% of residential consumption in
peak periods, peak_multiplier=1.5 and offpeak_multiplier~=0.79 keeps
expected revenue equal to a flat rate of the same forward price.
(Exact revenue impact emerges from real HH data — the multipliers are
deliberately modest to avoid large redistributions in the first phase.)
"""

import datetime

from sim.settlement_clock import local_slot

# Weekday LOCAL half hours classified as peak (00:00 = 0)
_MORNING_PEAK_SLOTS = range(14, 22)   # 07:00-11:00
_EVENING_PEAK_SLOTS = range(32, 40)   # 16:00-20:00


def is_peak_period(date_str: str, period: int) -> bool:
    """Return True if this settlement period falls in a peak ToU window.

    Peak is defined as morning (07:00-11:00) or evening (16:00-20:00)
    on a weekday (Mon-Fri). All other periods — nights, weekends, and
    shoulder hours — are off-peak.
    """
    dt = datetime.date.fromisoformat(date_str)
    if dt.weekday() >= 5:  # Saturday=5, Sunday=6
        return False
    slot = local_slot(date_str, period)
    return slot in _MORNING_PEAK_SLOTS or slot in _EVENING_PEAK_SLOTS


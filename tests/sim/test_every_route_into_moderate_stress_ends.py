"""Every route into MODERATE income stress ends on a date, so the tier cannot drift upward.

Finding: WORKER_FINDING_THE_WORLDS_MODERATE_STRESS_HAS_NO_EXIT_SO_STRESS_DRIFTS_FROM_8_TO_20_PERCENT
_2026-10-16.md. Evidence for each length:
docs/market_research/moderate_income_stress_duration_after_birth_separation_retirement_2026-11-30.md.
Defect each test names:
- a birth or a separation enters MODERATE and never leaves it (the stock climbs for ten years);
- a spell ends later than its stated length, or inside the year that began it;
- retirement is read as a strain again;
- the share keeps climbing once the five-year spells have filled from the all-LOW opening;
- a length set outside its published range.

Mutated 2026-11-30: no exit after a birth, no exit after a separation, retirement read as a strain,
an end allowed inside its own year, and a birth length out of range all go red. Green, and an
equivalence: an illness that does not clear the pending end. Every later route back into MODERATE
(birth, separation, re-employment) re-dates the end, so a stale one can never fire.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from simulation import life_events as le
from simulation.household import BuildEra, IncomeStress
from simulation.life_events import apply_events, generate_life_events
from tests.simulation.test_life_event_keeps_every_field_it_does_not_name import _base

_N = 1500
_ENTERS = {
    "new_baby": le._BIRTH_STRAIN_DAYS,
    "divorce": round(le._SEPARATION_SCAR_YEARS * 365.25),
    "reemployed": round(le._INCOME_SCAR_YEARS * 365.25),
}


@pytest.fixture(scope="module")
def timelines():
    out = []
    for era in ("post_2000", "1945_1964"):
        base = replace(_base(), build_era=BuildEra(era), income_stress=IncomeStress.LOW)
        for i in range(_N):
            h = replace(base, customer_id=f"M{era}{i}")
            out.append((h, generate_life_events(h, 2016, 2025)))
    return out


def _moderate_spells(events):
    """(cause, began, ended-or-None, interrupted) for each LOW -> MODERATE entry, in date order."""
    spells, open_ = [], None
    stress = IncomeStress.LOW
    for e in events:
        before = stress
        stress = apply_events(replace(_base(), income_stress=stress), [e]).income_stress
        if open_ is not None and stress != IncomeStress.MODERATE:
            spells.append((*open_, date.fromisoformat(e.event_date),
                           e.event_type != "income_scar_ended"))
            open_ = None
        if stress == IncomeStress.MODERATE and before != IncomeStress.MODERATE:
            open_ = (e.event_type, date.fromisoformat(e.event_date))
    if open_ is not None:
        spells.append((*open_, None, False))
    return spells


def test_every_cause_of_moderate_is_seen_to_end_by_its_own_date(timelines):
    ended = {c: 0 for c in _ENTERS}
    for _h, events in timelines:
        for cause, began, ended_on, interrupted in _moderate_spells(events):
            assert cause in _ENTERS, f"{cause} enters MODERATE with no stated length"
            limit = max(began.toordinal() + _ENTERS[cause], date(began.year + 1, 1, 1).toordinal())
            if ended_on is None:
                assert limit > date(2025, 12, 31).toordinal(), (cause, began)
                continue
            assert ended_on.year > began.year or interrupted, (cause, began, ended_on)
            if not interrupted:
                assert ended_on.toordinal() == limit, (cause, began, ended_on)
                ended[cause] += 1
    assert all(ended.values()), ended


def test_retirement_never_moves_the_tier(timelines):
    retired = 0
    for h, events in timelines:
        for i, e in enumerate(events):
            if e.event_type == "retirement_starts":
                retired += 1
                a = apply_events(h, events[:i]).income_stress
                assert apply_events(h, events[:i + 1]).income_stress == a
    assert retired


def test_the_stressed_share_is_flat_once_the_spells_have_filled(timelines):
    def share(year):
        cut = f"{year}-12-31"
        n = sum(apply_events(h, [e for e in ev if e.event_date <= cut]).income_stress
                != IncomeStress.LOW for h, ev in timelines)
        return n / len(timelines)
    # Before the fix: 28-49% by 2025 and climbing every year. After it: ~12%, within +-1.8 points
    # over 2021-25 at 2,000 per era. +-3 points leaves room for this smaller sample.
    assert abs(share(2025) - share(2021)) < 0.03, (share(2021), share(2025))


def test_each_length_sits_inside_its_published_range():
    # Birth: 39 paid weeks to 52 weeks of statutory leave. Separation: the low-income third
    # recovers in about 3 years; the high-income third has not recovered at year 4 or later.
    assert 39 * 7 <= le._BIRTH_STRAIN_DAYS <= 52 * 7
    assert 3 <= le._SEPARATION_SCAR_YEARS <= 10

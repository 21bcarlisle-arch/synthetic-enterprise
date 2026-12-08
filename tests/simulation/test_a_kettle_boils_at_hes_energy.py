"""A kettle owner's year of boils is HES's 167 kWh, and the boil, not the count, carries it.

HES (Intertek R66141, 2012) Table 14: 167 kWh/yr per owning household, n=243. Fig 450: 65% of boils
use under 0.1 kWh, 98% under 0.2. Until 2026-10-08 the boil was 0.14 kWh and the world gave 223.
Until 2026-10-09 the kettle scaled (n/2.4)^0.6 with headcount; HES Table 23 says its year does not.
Until 2026-12-08 it was flat; both HES cuts put a one-person home's year below the rest's (0.61-0.84).
Until 2026-12-08 every home of one size boiled alike (CV 0.06); HES owners spread at CV 0.55.
"""

import datetime as dt
import statistics

import pytest

import simulation.premise_trace as pt
from simulation.premise_population import draw_premise_from_joint

HES_KETTLE_KWH_PER_OWNER = 167.0
# HES Table 23 (p.326-327), kettle kWh/yr by household type. Cell n is not published.
HES_KETTLE_BY_HOUSEHOLD_TYPE = {
    "single pensioner": 141.0,
    "single non-pensioner": 153.0,
    "multiple pensioner": 185.0,
    "with children": 167.0,
    "multiple no-dependent": 178.0,
}


def _kettle() -> pt.ApplianceSpec:
    return next(s for s in pt.APPLIANCE_CATALOGUE if s.name == "kettle")


def _hes_household_type(p: pt.BehaviourProfile) -> str:
    # The world records only whether a pensioner is PRESENT, so a mixed-age couple reads as HES's
    # "multiple pensioner", which means every adult is one.
    if p.people_count == 1:
        return "single pensioner" if p.pensioner_present else "single non-pensioner"
    if p.children_count > 0:
        return "with children"
    return "multiple pensioner" if p.pensioner_present else "multiple no-dependent"


def _kettle_years(n: int = 200, *, net_of_home: bool = False) -> list[tuple[str, float]]:
    """The catalogue's expected kettle year per home over the first `n` drawn residential premises,
    with its HES household type: boil x rate x the home's intensity (if the kettle scales) x the
    weekend uplift x days at home. The season factor averages to 1 over a year by construction.
    `net_of_home` divides out the home's own factor, so a by-type leg reads the SHAPE and not the
    sampling noise of a CV 0.55 spread over a few hundred homes."""
    k = _kettle()
    out = []
    for i in range(n):
        pid = f"SYN-S{i:04d}"
        hh = draw_premise_from_joint(pid, base_seed=17, as_of=dt.date(2022, 1, 1)).household
        if not hh.is_residential:
            continue
        p = pt.behaviour_profile_for(pid, hh, seed=17)
        out.append((
            _hes_household_type(p),
            k.power_kw * k.duration_hours * pt.daily_event_rate(k, p)
            * (5 / 7 + 2 / 7 * 1.15) * (365 - p.away_days_per_year)
            / (p.home_rate_factor("kettle") if net_of_home else 1.0),
        ))
    return out


def _mean_kettle_kwh_per_owner(n: int = 200) -> float:
    return statistics.mean(kwh for _, kwh in _kettle_years(n))


def test_a_kettle_owners_year_is_hes_167_kwh():
    # Defect it catches: the boil drifting back to the 0.14 kWh nameplate guess (223 kWh/yr).
    assert _mean_kettle_kwh_per_owner() == pytest.approx(HES_KETTLE_KWH_PER_OWNER, rel=0.05)


def test_the_boil_sits_where_hes_measured_boils():
    # Defect it catches: hitting 167 by cutting the count and keeping a boil HES saw in under 1
    # in 3 cycles (Fig 450: 65% under 0.1 kWh, 98% under 0.2).
    # The one-person step (2026-12-08) rides on the count, so the count of a two-or-more home was
    # refitted upward to 4.40; it may not fall below four, which would be the defect above.
    k = _kettle()
    assert 0.08 <= k.power_kw * k.duration_hours <= 0.12
    assert 4.0 <= k.events_per_day <= 5.0


def _means_by_type(n: int = 1000) -> dict[str, float]:
    by_type: dict[str, list[float]] = {}
    for t, kwh in _kettle_years(n, net_of_home=True):
        by_type.setdefault(t, []).append(kwh)
    assert set(by_type) == set(HES_KETTLE_BY_HOUSEHOLD_TYPE), "every HES type must be drawn"
    return {t: statistics.mean(v) for t, v in by_type.items()}


SINGLE_TYPES = ("single pensioner", "single non-pensioner")


def test_above_one_person_no_hes_household_type_boils_more_than_another():
    # Defect it catches: the kettle scaling with headcount again. (n/2.4)^0.6 gave a home with children
    # (3.8 people) 200 kWh against a multiple-pensioner home's (2.45) 155 (2026-10-09, 3,000 homes).
    # Neither HES cut shows a headcount effect above two people (CAR p.87: 3 persons t 1.4, 4+ t 1.5).
    multi = [m for t, m in _means_by_type().items() if t not in SINGLE_TYPES]
    assert max(multi) / min(multi) <= 1.05, multi


def test_a_one_person_home_boils_inside_the_two_hes_cuts_of_the_rest():
    # Defect it catches: the one-person step lost (FLAT reads 1.0, above both cuts) or applied to the
    # wrong homes. HES's two cuts of the same 234 owners: CAR (2013) p.87 0.61, Table 23 0.84.
    means = _means_by_type()
    one = statistics.mean(means[t] for t in SINGLE_TYPES)
    rest = statistics.mean(m for t, m in means.items() if t not in SINGLE_TYPES)
    lo, hi = pt._KETTLE_ONE_PERSON_RATIO_RANGE
    assert lo <= pt._KETTLE_ONE_PERSON_RATIO <= hi
    assert lo <= one / rest <= hi, (one, rest)


def _years_by_size(n: int = 1000) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {}
    for i in range(n):
        pid = f"SYN-S{i:04d}"
        hh = draw_premise_from_joint(pid, base_seed=17, as_of=dt.date(2022, 1, 1)).household
        if not hh.is_residential:
            continue
        p = pt.behaviour_profile_for(pid, hh, seed=17)
        k = _kettle()
        size = "1" if p.people_count == 1 else "2" if p.people_count == 2 else "3+"
        out.setdefault(size, []).append(
            k.power_kw * k.duration_hours * pt.daily_event_rate(k, p)
            * (5 / 7 + 2 / 7 * 1.15) * (365 - p.away_days_per_year)
        )
    return out


def test_owners_of_one_size_spread_as_hes_owners_do():
    # Defect it catches: every home of one size boiling alike. Before 2026-12-08 the only spread was
    # day-to-day noise, CV 0.06 (seed 17, n 240). The SD behind CAR (2013) p.87's t-tests is 90-95
    # kWh/yr on every size row, a CV of 0.55 against HES's 167. Read within a size so the one-person
    # step does not pass as spread.
    for size, years in _years_by_size().items():
        cv = statistics.stdev(years) / statistics.mean(years)
        assert 0.45 <= cv <= 0.65, (size, cv)


def test_the_home_factor_keeps_hes_167():
    # Defect it catches: a spread drawn at mean exp(mu) rather than 1, which lifts every owner's year
    # by 1 + CV^2 / 2 (about 14% at 0.55) where the level test's 5% can only just see it.
    factors = [pt._home_rate_factor(pt._substream(i, "probe"), pt._KETTLE_BETWEEN_HOME_CV)
               for i in range(20000)]
    assert statistics.mean(factors) == pytest.approx(1.0, abs=0.015)
    assert statistics.stdev(factors) == pytest.approx(pt._KETTLE_BETWEEN_HOME_CV, abs=0.03)

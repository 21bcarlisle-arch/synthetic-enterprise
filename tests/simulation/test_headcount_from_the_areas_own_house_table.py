"""With the switch on, a home's headcount is read from its own area's RM136 column for its bedrooms.

The defect it would close (W2_19, 2026-12-12): the national P(bedrooms | size) assumes bedrooms are
independent of area given size, and RM136 by output area shows that costs 5.7 of 26.5 points. The
partition is tested first: the on-branch must be reachable and must differ from the off-branch in
the area where the two disagree most, and the fallback must be reachable where the census is empty.
"""
from __future__ import annotations

import pytest

from simulation import dwelling_records as dr
from tools.dwelling_size_joint import (
    committed_rm136_by_area,
    condition_sizes_on_bedrooms,
    sizes_given_bedrooms_in_area,
)
from tools.people_physical_layer import committed_size_distribution_by_area

N = 4000


def _single_share(dist: dict[int, float]) -> float:
    return dist.get(1, 0.0) / sum(dist.values())


@pytest.fixture(scope="module")
def tables():
    return committed_rm136_by_area(), committed_size_distribution_by_area()


@pytest.fixture(scope="module")
def most_disagreeing(tables):
    """The (area, 4+ bedrooms) column whose own single share is furthest from the national step."""
    rm, ts = tables
    best = None
    for area, cells in rm.items():
        own = sizes_given_bedrooms_in_area(cells, ts[area], 4)
        if own is None or sum(own.values()) < 30:
            continue
        gap = _single_share(own) - _single_share(condition_sizes_on_bedrooms(ts[area], 4))
        if best is None or gap > best[0]:
            best = (gap, area, _single_share(own))
    assert best and best[0] > 0.3, f"population floor: no column disagrees with the national step: {best}"
    return best


def _drawn_single_share(area: str, bedrooms: int) -> float:
    draws = [dr.people_count_for_area(f"HT{i:05d}", area, bedrooms=bedrooms) for i in range(N)]
    return sum(d == 1 for d in draws) / N


def test_on_reads_the_areas_own_column_and_off_does_not(monkeypatch, most_disagreeing):
    gap, area, own_single = most_disagreeing
    monkeypatch.setattr(dr, "HEADCOUNT_FROM_THE_AREAS_OWN_HOUSE_TABLE", True)
    on = _drawn_single_share(area, 4)
    monkeypatch.setattr(dr, "HEADCOUNT_FROM_THE_AREAS_OWN_HOUSE_TABLE", False)
    off = _drawn_single_share(area, 4)
    assert abs(on - own_single) < 0.03, (
        f"{area}: switch on, single share {on:.3f} against the area's own RM136 column {own_single:.3f}")
    assert abs(off - own_single) > gap / 2, (
        f"{area}: switch off drew {off:.3f}, as close to the area's own column as the on-branch; "
        "the two branches are not distinguishable, so the test above proves nothing")


def test_an_area_with_no_home_of_that_size_falls_back_to_the_national_step(monkeypatch, tables):
    rm, ts = tables
    area = next(a for a, c in rm.items() if sizes_given_bedrooms_in_area(c, ts[a], 1) is None)
    ids = [f"HF{i:04d}" for i in range(300)]
    monkeypatch.setattr(dr, "HEADCOUNT_FROM_THE_AREAS_OWN_HOUSE_TABLE", False)
    off = [dr.people_count_for_area(i, area, bedrooms=1) for i in ids]
    monkeypatch.setattr(dr, "HEADCOUNT_FROM_THE_AREAS_OWN_HOUSE_TABLE", True)
    on = [dr.people_count_for_area(i, area, bedrooms=1) for i in ids]
    assert on == off, f"{area} has no one-bed household, so the census has nothing to read there"


def test_the_published_cells_survive_the_four_plus_split(tables):
    rm, ts = tables
    checked = 0
    for area, cells in list(rm.items())[:2000]:
        for b in (1, 2, 3, 4):
            own = sizes_given_bedrooms_in_area(cells, ts[area], b)
            if own is None:
                continue
            checked += 1
            for s in (1, 2, 3):
                assert own[s] == cells[(s, b)], (area, b, s)
            assert sum(v for k, v in own.items() if k >= 4) == pytest.approx(cells[(4, b)]), (area, b)
    assert checked > 7000, f"population floor: {checked} columns"

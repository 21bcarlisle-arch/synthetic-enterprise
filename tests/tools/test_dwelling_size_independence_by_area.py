"""The by-area test of the world's Bayes step can tell an assumption that holds from one that fails.

Defect it names: `independence_test_by_area` scoring the world's model against itself (or against
any table it cannot lose to), so "the world's model earns X%" would read as a census fact. Two
synthetic censuses, built so the answer is known: in one, bedrooms are independent of area given
size, and the model must equal the census ceiling; in the other, two areas with the same size mix
put people in different houses, and the model must fall short of it.
"""
from tools.dwelling_size_joint import independence_test_by_area

SIZES = {1: 30, 2: 35, 3: 20, 4: 15}
BEDS_GIVEN = {1: {1: .6, 2: .3, 3: .1, 4: 0}, 2: {1: .2, 2: .4, 3: .3, 4: .1},
              3: {1: .05, 2: .25, 3: .5, 4: .2}, 4: {1: 0, 2: .1, 3: .5, 4: .4}}


def _likelihood_counts(cells):
    rm136: dict[str, dict[str, int]] = {}
    for c in cells.values():
        for (s, b), n in c.items():
            row = rm136.setdefault(str(s), {})
            row[str(b)] = row.get(str(b), 0) + n
    return {"rm136": rm136}


def _area(sizes, beds_given):
    return {(s, b): int(1000 * n * beds_given[s][b]) for s, n in sizes.items() for b in (1, 2, 3, 4)}


def test_the_model_reaches_the_census_when_the_assumption_holds_and_falls_short_when_it_fails():
    tilted = {1: {1: .6, 2: .3, 3: .1, 4: 0}, 2: {1: .2, 2: .4, 3: .3, 4: .1},
              3: {1: .05, 2: .25, 3: .5, 4: .2}, 4: {1: 0, 2: .1, 3: .5, 4: .4}}
    big_houses_small_families = {s: {b: tilted[s][5 - b] if s >= 3 else tilted[s][b]
                                     for b in (1, 2, 3, 4)} for s in tilted}
    holds = {"A": _area(SIZES, BEDS_GIVEN), "B": _area({1: 10, 2: 20, 3: 30, 4: 40}, BEDS_GIVEN)}
    fails = {"A": _area(SIZES, BEDS_GIVEN), "B": _area(SIZES, big_houses_small_families)}

    ok = independence_test_by_area(holds, _likelihood_counts(holds))
    bad = independence_test_by_area(fails, _likelihood_counts(fails))

    assert ok["census_area_and_bedrooms"] > ok["census_area_only"] > 0
    assert abs(ok["world_model"] - ok["census_area_and_bedrooms"]) < 1e-3
    assert bad["world_model"] < bad["census_area_and_bedrooms"] - 0.02

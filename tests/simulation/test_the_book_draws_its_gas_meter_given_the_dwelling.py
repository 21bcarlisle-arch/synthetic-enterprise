"""The book's own home draws its gas meter given the dwelling, at EHS's marginal (2026-12-08).

Defect it names: `draw_premise(meter_first=True)` drew the meter at 86.0% for every dwelling, so a
book's electric-heated homes were as often 4-bed detached houses as flats, and its storage homes
ran at twice SERL's level. NEED shows half of flats with no gas meter against 7% of semis.
Mutation: put the flat constant back (`< EHS_AT3_5_GAS_METER_SHARE`) and the ratio test goes red.
"""
import datetime as dt
from collections import Counter

from simulation.household import PropertyType
from simulation.premise_population import EHS_AT3_5_GAS_METER_SHARE, draw_premise

N = 3000


def _draws():
    total, off = Counter(), Counter()
    for i in range(N):
        h = draw_premise(f"METER-{i}", base_seed=20261208, as_of=dt.date(2020, 1, 1),
                         meter_first=True).household
        total[h.property_type] += 1
        off[h.property_type] += not h.has_mains_gas_supply
    return total, off


def test_a_flat_is_far_likelier_than_a_house_to_have_no_gas_meter_and_the_marginal_holds():
    total, off = _draws()
    share = {t: off[t] / total[t] for t in total}
    houses = [PropertyType.SEMI_DETACHED, PropertyType.TERRACED]
    # Both branches are taken in every dwelling class: some flats have a meter, some houses do not.
    assert all(0 < off[t] < total[t] for t in total), share
    # NEED's structure: flat 50.3% not-gas against semi 6.6% and terrace 6.7%, a ratio of ~7.5.
    assert all(share[PropertyType.FLAT] > 4 * share[t] for t in houses), share
    marginal = sum(off.values()) / N
    # EHS AT3.5's 14.0% no-meter level, within ~3 binomial SEs at n 3,000 (SE 0.63 pp).
    assert abs(marginal - (1 - EHS_AT3_5_GAS_METER_SHARE)) < 0.02, marginal

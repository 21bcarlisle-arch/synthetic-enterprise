"""Household utility step 1b(b, c): the three-type engagement mixture and the monthly time-pressure state.

K8: `docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md` §9.10. Each test is
named after the defect it catches.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import replace

import pytest

from simulation import household_need_weights as H
from simulation import household_segments as S
from simulation.live_population import run_base_seed

IDS = [f"SYN-ET-{i:05d}" for i in range(20_000)]


@pytest.fixture(scope="module")
def typed():
    return [(cid, S.engagement_propensity_for_customer(cid)) for cid in IDS]


def test_a_type_cannot_be_reached_or_the_shares_drift(typed):
    counts = Counter(H.engagement_type_for(p) for _cid, p in typed)
    # the partition first: every type is reachable, or a test of what one type does proves nothing
    assert set(counts) == set(H.ENGAGEMENT_TYPES)
    for t in H.ENGAGEMENT_TYPES:
        lo, hi = H.ENGAGEMENT_TYPE_SHARE_RANGE[t]
        assert lo - 0.01 <= counts[t] / len(typed) <= hi + 0.01, (t, counts[t] / len(typed))
    assert sum(H.ENGAGEMENT_TYPE_SHARE.values()) == pytest.approx(1.0)


def test_the_type_is_a_second_engagement_truth_that_contradicts_the_first(typed):
    """Keyed on the one latent: no captive household is more engaged than any multi-attribute one, and the
    captive are all DISENGAGED (their 17% sits inside the ratified 20%)."""
    by_type = {t: [p for _c, p in typed if H.engagement_type_for(p) == t] for t in H.ENGAGEMENT_TYPES}
    assert max(by_type["captive"]) < min(by_type["bill_driven_inert"])
    assert max(by_type["bill_driven_inert"]) < min(by_type["multi_attribute"])
    assert {S.engagement_level_from_propensity(p) for p in by_type["captive"]} == {S.EngagementLevel.DISENGAGED}


def test_the_type_is_keyed_on_the_uniform_roll_the_record_contradicts():
    """Design §9 row 2: older and C2DE households must be more often captive and less often multi-attribute.
    Read through `attributes_for_customer`, where the keying lives, and keyed to the survey's direction."""
    seed = run_base_seed()
    cell: dict = {}
    for cid in IDS[:6000]:
        a = H.attributes_for_customer(cid)
        cell.setdefault(S.engagement_covariates(cid, seed), Counter())[a.engagement_type] += 1

    def share(key, t):
        return cell[key][t] / sum(cell[key].values())

    assert share((True, True), "captive") > share((False, False), "captive") + 0.10
    assert share((True, True), "multi_attribute") < share((False, False), "multi_attribute") - 0.15


def test_a_propensity_outside_the_unit_interval_is_typed_silently():
    for bad in (-0.01, 1.0, 1.5):
        with pytest.raises(ValueError):
            H.engagement_type_for(bad)


def test_the_scorer_drops_engagement_type_or_folds_the_unmeasured_into_a_type():
    attrs = [H.attributes_for_customer(cid) for cid in IDS[:400]]
    assert all(a.engagement_propensity is not None for a in attrs)
    draws = [H.draw_need_weights(a) for a in attrs]
    draws[0] = replace(draws[0], attributes=replace(draws[0].attributes, engagement_propensity=None))

    def outcome(d):
        return H.HouseholdArmOutcome(draw=d, year=2024, new_floor_breach=False, cost_gbp=-10.0,
                                     cash_flow_gbp_months=0.0, downside_surprise_gbp=0.0, control_years=0.0,
                                     time_minutes=0.0, carbon_kg_saved=0.0, missed_dd_events=0.0,
                                     cost_transfer_gbp=0.0)

    r = H.score_world([outcome(d) for d in draws], H.CENTRE_WORLD)
    groups = r.by_segment["engagement_type"]
    assert set(H.ENGAGEMENT_TYPES) <= set(groups)
    assert groups[H.ENGAGEMENT_TYPE_UNMEASURED].n == 1
    assert sum(sh.n for sh in groups.values()) == r.scored


def test_the_default_share_is_derived_from_the_table_and_a_none_share_is_never_false():
    """GAP-T1 narrowed (§9.11): the default share is Table 2's pooled mean, inside the range its two outcome
    groups carry, so it cannot be retyped as a picked number without this failing. K2: a share passed as None
    still reads "we cannot tell", never False."""
    rows = H.TIME_PRESSURE_BUSY_SHARE_BY_OUTCOME.values()
    pooled = sum(s * n for s, n in rows) / sum(n for _, n in rows)
    assert H.TIME_PRESSURE_MONTHLY_SHARE == pytest.approx(pooled, abs=1e-4)
    lo, hi = H.TIME_PRESSURE_MONTHLY_SHARE_RANGE
    assert lo < H.TIME_PRESSURE_MONTHLY_SHARE < hi and H.TIME_PRESSURE_MONTHLY_SHARE_GAP
    assert H.time_pressured("SYN-ET-00001", 2022, 3) in (True, False)
    assert H.time_pressured("SYN-ET-00001", 2022, 3, share=None) is None


def test_the_logit_shift_reproduces_the_raw_contrast_it_was_read_from():
    """Table 2 by Bayes: switching among the busy and the not-busy. Their logit gap is the shift, and it sits
    inside the regression's agree / strongly-agree range."""
    (s_non, n_non), (s_sw, n_sw) = (H.TIME_PRESSURE_BUSY_SHARE_BY_OUTCOME[k] for k in ("non_switchers", "switchers"))
    busy = s_non * n_non + s_sw * n_sw
    p_busy, p_not = s_sw * n_sw / busy, (n_sw - s_sw * n_sw) / (n_non + n_sw - busy)
    assert math.log(p_not / (1 - p_not)) - math.log(p_busy / (1 - p_busy)) == pytest.approx(H.TIME_PRESSURE_LOGIT_SHIFT, abs=1e-3)
    lo, hi = H.TIME_PRESSURE_LOGIT_SHIFT_RANGE
    assert lo < H.TIME_PRESSURE_LOGIT_SHIFT < hi


def test_the_state_is_fixed_for_life_rather_than_monthly():
    """Design §9 row 4: a state on top of the fixed taste. One household must be in it some months and out of
    it in others, or a well-timed offer can never find what an earlier one missed. Both legs, then the rate."""
    months = [(y, m) for y in range(2016, 2026) for m in range(1, 13)]
    states = [H.time_pressured("SYN-ET-00007", y, m, share=0.3) for y, m in months]
    assert True in states and False in states
    over = [H.time_pressured(cid, 2020, 6, share=0.3) for cid in IDS[:5000]]
    assert sum(over) / len(over) == pytest.approx(0.3, abs=0.02)
    assert H.time_pressured("SYN-ET-00007", 2020, 6, share=0.3) == H.time_pressured("SYN-ET-00007", 2020, 6, share=0.3)


def test_the_state_rides_on_the_engagement_draw(typed):
    """The time-pressure draw is its own substream: being captive must not make a month busier."""
    busy = Counter()
    n = Counter()
    for cid, p in typed[:8000]:
        t = H.engagement_type_for(p)
        n[t] += 1
        busy[t] += H.time_pressured(cid, 2021, 1, share=0.3)
    rates = [busy[t] / n[t] for t in H.ENGAGEMENT_TYPES]
    assert max(rates) - min(rates) < 0.05


def test_a_bad_month_or_share_is_accepted():
    with pytest.raises(ValueError):
        H.time_pressure_draw("SYN-ET-00001", 2020, 13)
    with pytest.raises(ValueError):
        H.time_pressured("SYN-ET-00001", 2020, 1, share=1.2)

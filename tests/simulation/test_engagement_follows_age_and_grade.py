"""Who is engaged follows age and social grade, and how many are engaged does not move.

The defect this guards: `engagement_level_for_customer` was a uniform roll on the id, so a
pensioner-present C2DE household was ACTIVE as often as anyone. Ofgem's 2019 Consumer Engagement
Survey finds the unengaged older and more C2DE. K8: §9.9 of
docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md.
"""
from __future__ import annotations

import random

import pytest

from simulation import household_segments as hs

_IDS = [f"SYN-E{i:06d}" for i in range(20000)]
_SEED = 0


def _uncoupled_level(customer_id: str) -> hs.EngagementLevel:
    roll = random.Random(f"engagement_{customer_id}").random()
    cumulative = 0.0
    for level, share in hs.ENGAGEMENT_POPULATION_SHARE.items():
        cumulative += share
        if roll < cumulative:
            return level
    return hs.EngagementLevel.DISENGAGED


def _active_share(cell: tuple[bool, bool]) -> float:
    levels = [hs.engagement_level_from_propensity(hs._coupled_propensity_at(c, _SEED))
              for c in _IDS if hs.engagement_covariates(c, _SEED) == cell]
    return sum(level is hs.EngagementLevel.ACTIVE for level in levels) / len(levels)


def test_the_coupling_is_live_and_both_traits_lower_engagement():
    """The branch is taken at all before anything is asserted about what it does."""
    assert hs.ENGAGEMENT_COVARIATE_COUPLING
    b_pensioner, b_c2de = hs.engagement_covariate_shifts()
    assert b_pensioner < 0.0 and b_c2de < 0.0


def test_the_ratified_shares_hold_over_drawn_households():
    """The latent's population CDF uses the world's own trait shares. If those were wrong (a
    mis-banded C2DE, a stale pensioner share) the drawn households would miss the ratified 20/35/45."""
    levels = [hs.engagement_level_from_propensity(hs._coupled_propensity_at(c, _SEED)) for c in _IDS]
    for level, share in hs.ENGAGEMENT_POPULATION_SHARE.items():
        drawn = sum(x is level for x in levels) / len(levels)
        assert drawn == pytest.approx(share, abs=0.012), (level, drawn)


def test_the_world_reproduces_the_surveys_odds_ratios():
    """Keyed to the published figures, not to today's fitted shifts."""
    achieved = hs._marginal_odds_ratios(hs.engagement_covariate_shifts())
    for trait, ratio in zip(("pensioner", "c2de"), achieved):
        assert ratio == pytest.approx(hs._odds_ratio(hs.OFGEM_2019_ENGAGEMENT_PROFILE[trait]), rel=1e-6)


def test_an_older_c2de_household_is_less_often_active_than_one_with_neither():
    """Fails if the coupling is switched off or a shift loses its sign: the gap would be noise."""
    gap = _active_share((False, False)) - _active_share((True, True))
    assert gap > 0.15, gap


def test_with_no_shift_every_household_keeps_its_old_bin(monkeypatch):
    """The uncoupled world is the b = 0 case of this one, not a different model."""
    hs._coupled_propensity_at.cache_clear()
    monkeypatch.setattr(hs, "engagement_covariate_shifts", lambda: (0.0, 0.0))
    try:
        for c in _IDS[:5000]:
            assert hs.engagement_level_from_propensity(hs._coupled_propensity_at(c, _SEED)) is _uncoupled_level(c)
    finally:
        hs._coupled_propensity_at.cache_clear()

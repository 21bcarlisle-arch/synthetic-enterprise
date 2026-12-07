"""P1: behind a default-off switch, the renewal belief measures an offer against the market's
cheapest fix, default x (1 - Ofgem's published best-deal gap), not against the default.

Why: docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md
s.2. Against the default, every offer more than about 12% below it reads 0, so the belief has no
gradient across the prices competitors actually charged. The policy switch is witnessed end to end
in tests/company/policy/test_policy_field_consumption.py (`renewal_belief_against_cheapest_fix`).
"""
import dataclasses

from company.crm.churn_model import estimate_churn_probability
from company.crm.save_offer import _published_best_deal_gaps
from company.policy import decision_policy

DEFAULT = 200.0  # the belief is scale-free in the default


def _quarters_with_a_gap():
    """Every cap-era quarter whose published gap is a real alternative (over 5% below default)."""
    gaps = {q: g for q, g in _published_best_deal_gaps().items() if q >= "2019" and g > 0.05}
    assert len(gaps) >= 12, f"only {len(gaps)} cap-era quarters with a gap; nothing to witness"
    return gaps


def _belief(offer, gap):
    return estimate_churn_probability(offer, offer, 1.0, reference_rate_gbp_per_mwh=DEFAULT,
                                      best_deal_gap_share=gap)


def test_the_belief_has_a_gradient_across_the_competitive_range_in_every_quarter_with_a_gap():
    """The property P1 exists for. Measured against the cap (the mutation: drop the cheapest-fix
    scaling), an offer at the cheapest fix and one 5% above it both read 0 in most cap-era
    quarters, and this goes red naming them."""
    flat = []
    for quarter, gap in sorted(_quarters_with_a_gap().items()):
        cheapest = DEFAULT * (1.0 - gap)
        if not _belief(cheapest * 1.05, gap) > _belief(cheapest, gap) > 0.0:
            flat.append(quarter)
    assert not flat, f"no gradient between the cheapest fix and +5% in {flat}"


def test_with_no_gap_the_belief_is_the_default_referenced_one():
    """None (no reading) and a zero gap (2021-Q4 to 2023-Q2, when the two references coincide)
    both leave the belief exactly as it was."""
    for offer in (150.0, 190.0, 200.0, 230.0):
        before = estimate_churn_probability(offer, offer, 1.0, reference_rate_gbp_per_mwh=DEFAULT)
        assert _belief(offer, None) == before
        assert _belief(offer, 0.0) == before


def test_the_switch_is_off_by_default_and_on_no_named_policy():
    default = {f.name: f.default for f in dataclasses.fields(decision_policy.DecisionPolicy)}
    assert default["renewal_belief_against_cheapest_fix"] is False
    on = [name for name, v in vars(decision_policy).items()
          if isinstance(v, decision_policy.DecisionPolicy) and v.renewal_belief_against_cheapest_fix]
    assert not on, f"P1 is on in {on} before its probe pair is graded"

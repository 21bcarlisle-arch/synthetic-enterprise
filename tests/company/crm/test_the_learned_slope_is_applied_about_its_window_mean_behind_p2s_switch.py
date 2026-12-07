"""P2: behind a default-off switch, B8's learned slope is applied centred at its window's mean
exposure, delta x (x - x-bar), instead of through zero.

Why: docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md
s.3(a). `slope_reading` fits cov(residual, x) / var(x), a centred slope that says nothing about the
level at x = 0. Applied through zero, it also shifts every belief by delta x x-bar. The policy switch
is witnessed end to end in tests/company/policy/test_policy_field_consumption.py
(`renewal_belief_slope_centred`).
"""
import dataclasses

import pytest

from company.crm.competitive_pressure import CompetitivePressureLedger, pressure_ledger_scope
from company.crm.enriched_churn_estimate import enriched_churn_estimate
from company.policy import decision_policy
from company.policy.decision_policy import VALUE_ARM_LEARNED_POLICY, policy_scope
from company.pricing.discovered_price_sensitivity import applied_correction, learned_reading

CENTRED = dataclasses.replace(VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_centred",
                              renewal_belief_slope_centred=True)


def _ledger(moves=((0.4, True),) * 10 + ((-0.1, False),) * 10):
    """A window whose mean exposure is 0.15, far from zero, so the two applications disagree."""
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    for i, (move, left) in enumerate(moves):
        ledger.observe_price_response(2019, "direct_debit", "electricity", f"P{i}", move, 0.2)
        if left:
            ledger.observe_competitive_loss(2019, payment_method="direct_debit", account_id=f"P{i}")
    return ledger


def _correction(policy, exposure):
    with policy_scope(policy), pressure_ledger_scope(_ledger()):
        return applied_correction("direct_debit", "electricity", 2020, exposure)


def test_centred_the_slope_adds_nothing_at_the_window_mean_and_keeps_its_gradient():
    """The property P2 exists for. Through zero (the mutation: drop the centring), the correction at
    x-bar is delta x x-bar, not 0, and this goes red naming it. The slope itself must not change:
    the two applications differ by a constant."""
    with policy_scope(CENTRED), pressure_ledger_scope(_ledger()):
        reading = learned_reading("direct_debit", "electricity", 2020)
    assert reading is not None and reading.delta > 0.5, reading
    assert reading.mean_exposure == pytest.approx(0.15)
    assert _correction(CENTRED, reading.mean_exposure) == pytest.approx(0.0, abs=1e-12), (
        "centred, the slope still shifts the belief at its own window mean")
    for x in (-0.2, 0.0, 0.3):
        assert _correction(VALUE_ARM_LEARNED_POLICY, x) - _correction(CENTRED, x) == pytest.approx(
            reading.delta * reading.mean_exposure)


def test_the_belief_moves_only_where_a_slope_is_learned():
    """With no learned slope (the learning switch off, or no ledger), P2's switch moves nothing."""
    unlearned = dataclasses.replace(decision_policy.VALUE_ARM_POLICY, name="value_centred",
                                    renewal_belief_slope_centred=True)
    for policy in (decision_policy.VALUE_ARM_POLICY, unlearned):
        with policy_scope(policy), pressure_ledger_scope(_ledger()):
            assert applied_correction("direct_debit", "electricity", 2020, 0.3) == 0.0
    with policy_scope(CENTRED):
        assert applied_correction("direct_debit", "electricity", 2020, 0.3) == 0.0


def test_both_arms_book_the_same_uncorrected_belief():
    """The churn desk books the belief WITHOUT the correction, so the learner never trains on its
    own output. It subtracts `applied_correction`, the same definition the belief adds, so the
    booked belief is the same under either application."""
    booked = []
    for policy in (VALUE_ARM_LEARNED_POLICY, CENTRED):
        with policy_scope(policy), pressure_ledger_scope(_ledger()):
            estimate = enriched_churn_estimate(
                250.0, 300.0, 3.0, 2700.0, renewal_year=2020, payment_method="direct_debit",
                published_default_rate_gbp_per_mwh=260.0)
            move = (300.0 - 260.0) / 260.0 * _size_scale()
            booked.append(estimate - applied_correction("direct_debit", "electricity", 2020, move))
    assert booked[0] == pytest.approx(booked[1], abs=1e-9)


def _size_scale():
    from company.crm.churn_model import rate_response_size_scale
    return rate_response_size_scale(2700.0, "electricity", "resi")


def test_the_switch_is_off_by_default_and_on_no_named_policy():
    default = {f.name: f.default for f in dataclasses.fields(decision_policy.DecisionPolicy)}
    assert default["renewal_belief_slope_centred"] is False
    on = [name for name, v in vars(decision_policy).items()
          if isinstance(v, decision_policy.DecisionPolicy) and v.renewal_belief_slope_centred]
    assert not on, f"P2 is on in {on} before its probe pair is graded"

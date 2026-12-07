"""The probe's learned_delta is the slope the PRICE applied: pooled over every channel.

The renewal price reads the channel-blind belief (`value_based_renewal`, `channel_blind=True` ->
`EVERY_CHANNEL`). Until 2026-12-07 the probe read the slope at the household's own payment method,
so a prepayment household in a book that had learned a slope only on direct debit showed delta 0
although its price had moved by the pooled slope -- P2's pair flagged 8 riding gas legs as
'no-slope row moved' for that alone, and P3's -delta x x-bar read a slope the arm never used.
"""
from __future__ import annotations

from company.crm.competitive_pressure import CompetitivePressureLedger, pressure_ledger_scope
from company.policy.decision_policy import policy_scope
from company.pricing import discovered_price_sensitivity as dps
from tools import decision_probe as dp


def _ledger_that_learned_on_direct_debit_only():
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    moves = [(0.4, True)] * 6 + [(0.3, True)] * 4 + [(-0.1, False)] * 10
    for i, (move, left) in enumerate(moves):
        account = f"A{i}"
        ledger.observe_price_response(2019, "direct_debit", "electricity", account, move, 0.2)
        if left:
            ledger.observe_competitive_loss(2019, payment_method="direct_debit", account_id=account)
    return ledger


def test_a_household_whose_own_channel_learned_nothing_reports_the_pooled_slope():
    _reference, learned_policy, _capped = dp.learned_arm_policies()
    with pressure_ledger_scope(_ledger_that_learned_on_direct_debit_only()):
        with policy_scope(learned_policy):
            pooled = dps.learned_reading(dps.EVERY_CHANNEL, "electricity", 2020)
            own = dps.learned_reading("prepayment", "electricity", 2020)
            reported = dp.applied_slope("electricity", 2020)
    # The case is a real divergence: the household's own channel has no slope, the pool does.
    assert own is None or own.delta == 0.0
    assert pooled is not None and pooled.delta != 0.0
    assert reported == (pooled.delta, pooled.mean_exposure)


def test_outside_the_learned_arm_no_slope_is_reported():
    with pressure_ledger_scope(_ledger_that_learned_on_direct_debit_only()):
        assert dp.applied_slope("electricity", 2020) == (0.0, None)

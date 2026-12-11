"""The prior-term margin surcharge (writer 2) moves the contracted rate on the flat-rules arm, and on
a per-customer arm (value, level) only for a renewal the arm did not price. Where the arm prices, it
re-prices from the term's own cost (`arm_base_source == "term_cost"`), so whatever writer 2 added is
overwritten, though `margin_feedback_entries` still logs it.

Why: the EP5 after leg (docs/staging/records/SEAT_GRADE_THE_EP5_AFTER_LEG_2026-12-11.md) left the
value and level nets identical to the penny while their surcharge logs differed. This is the
one-variable run that grade named. Consequence: a change to the margin read or the surcharge
(EP5 routes 2-4) reaches the thesis measure through the control arm and through the arms' unpriced
renewals only.

Keyed to the property, not to today's answer: if an arm ever starts reading the surcharge, the
first test goes red, and that is a design change to record, not a regression to revert.
"""
from dataclasses import replace

import pytest

from company.policy.decision_policy import CURRENT_POLICY, VALUE_ARM_POLICY, policy_scope
from company.pricing.margin_feedback import FEEDBACK_LOSS_THRESHOLD
from company.pricing.renewal_rate_chain import decide_renewal_rate

LEVEL_ARM_POLICY = replace(CURRENT_POLICY, name="level_arm", renewal_margin_arm="flat_at_level",
                           renewal_margin_flat_level_gbp_per_mwh=8.0)
REVENUE = 1000.0
# Either side of the threshold: a 1% loss triggers nothing, a 15% loss a 10% surcharge.
UNDER, OVER = -0.01 * REVENUE, -(FEEDBACK_LOSS_THRESHOLD + 0.10) * REVENUE
CASES = [("2018-06-01", True, 55.0), ("2021-06-01", True, 70.0),
         ("2023-06-01", True, 140.0), ("2019-06-01", False, 50.0)]


def _settled(term_start):
    y = int(term_start[:4]) - 1
    return [{"customer_id": "C1", "commodity": "electricity", "settlement_date": f"{y}-{m:02d}-15",
             "term_start": f"{y}-01-01", "consumption_kwh": 250.0, "revenue_gbp": 45.0,
             "net_margin_gbp": 1.0, "margin_gbp": 5.0, "settlement_periods_folded": 48}
            for m in range(1, 13)]


def _renew(policy, prior_margin, term_start, domestic, forward, *, history=True):
    with policy_scope(policy):
        return decide_renewal_rate(
            customer_id="C1", billing_account="C1", commodity="electricity",
            term_start=term_start, tariff_type="fixed", term_index=2,
            struck_unit_rate_gbp_per_mwh=forward * 1.15, portfolio_margin_rates=[],
            prior_term_margin_gbp=prior_margin, prior_term_revenue_gbp=REVENUE,
            is_domestic=domestic, settled_records=_settled(term_start) if history else [],
            customer={"metering": "NHH", "smart_meter": False},
            company_forward_per_mwh=forward, locked_policy_cost_per_mwh=20.0,
            locked_network_cost_per_mwh=40.0, payment_method="direct_debit")


@pytest.mark.parametrize("policy", [VALUE_ARM_POLICY, LEVEL_ARM_POLICY], ids=lambda p: p.name)
@pytest.mark.parametrize("term_start,domestic,forward", CASES)
def test_where_an_arm_prices_the_surcharge_is_logged_and_does_not_reach_the_rate(
        policy, term_start, domestic, forward):
    under = _renew(policy, UNDER, term_start, domestic, forward)
    over = _renew(policy, OVER, term_start, domestic, forward)
    # Reachable first: the arm priced both, and writer 2 fired on one and not the other.
    assert [e["arm_base_source"] for e in under.value_arm_entries + over.value_arm_entries] == [
        "term_cost", "term_cost"]
    assert (len(under.margin_feedback_entries), len(over.margin_feedback_entries)) == (0, 1)
    assert over.unit_rate_gbp_per_mwh == pytest.approx(under.unit_rate_gbp_per_mwh, abs=1e-9)


@pytest.mark.parametrize("policy", [CURRENT_POLICY, VALUE_ARM_POLICY, LEVEL_ARM_POLICY],
                         ids=lambda p: p.name)
def test_where_no_arm_prices_the_surcharge_is_the_contracted_rate(policy):
    """The other side of the partition, which must be reachable or the test above proves nothing:
    on the control every renewal, and on an arm a renewal it did not price (no settled history)."""
    history = policy is CURRENT_POLICY
    under = _renew(policy, UNDER, "2021-06-01", True, 70.0, history=history)
    over = _renew(policy, OVER, "2021-06-01", True, 70.0, history=history)
    assert not under.value_arm_entries and not over.value_arm_entries
    assert over.unit_rate_gbp_per_mwh == pytest.approx(under.unit_rate_gbp_per_mwh * 1.10)

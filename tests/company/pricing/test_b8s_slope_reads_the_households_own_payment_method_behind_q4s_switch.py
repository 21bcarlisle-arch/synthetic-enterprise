"""Q4: behind its own default-off switch, B8's own move -- learned at the churn desk and applied at
the price -- is measured against the default THIS household's payment method is capped at, not the
published DD level for every channel.

Why: B8's third Expert Hour, Q4 (docs/staging/WORKER_FINDING_B8_THIRD_EXPERT_HOUR_THE_OFFER_
HOLDOUT_PASSES_AND_THE_RENEWAL_SLOPE_IT_SHARES_A_MODULE_WITH_DOES_NOT_2026-12-11.md). The defect
each test names is the switch-on path ignoring the method on one side, so learning and pricing
read two different quantities again (B8 step 2's original defect).
"""
import dataclasses

import pytest

from company.crm import churn_desk
from company.crm.competitive_pressure import CompetitivePressureLedger, pressure_ledger_scope
from company.policy import decision_policy
from company.policy.decision_policy import VALUE_ARM_LEARNED_POLICY, policy_scope
from company.pricing import discovered_price_sensitivity as dps
from company.pricing.renewal_rate_chain import cap_ceiling_ex_vat

ON = dataclasses.replace(VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_own_method",
                         renewal_belief_own_payment_method=True)
OFF = VALUE_ARM_LEARNED_POLICY
CAP_ERA = [f"{y}-{m:02d}-01" for y in range(2019, 2026) for m in (1, 4, 7, 10)]
METHODS = ("direct_debit", "standard_credit", "prepayment")


def _published(fuel, day):
    import datetime as dt
    return cap_ceiling_ex_vat(fuel, dt.date.fromisoformat(day), multi_register=False)


def test_the_switch_partitions_the_reference_and_both_sides_are_reached():
    """Off: every method reads the published level. On: prepayment reads its own lower column in
    most cap-era quarters, and DD never moves. Both legs asserted reachable before what they do."""
    moved, unmoved_dd = [], True
    for day in CAP_ERA:
        for fuel in ("electricity", "gas"):
            published = _published(fuel, day)
            with policy_scope(OFF):
                assert all(dps.slope_reference_rate(fuel, day, m) == published for m in METHODS)
            with policy_scope(ON):
                if dps.slope_reference_rate(fuel, day, "prepayment") != published:
                    moved.append((day, fuel))
                unmoved_dd &= dps.slope_reference_rate(fuel, day, "direct_debit") == published
                assert dps.slope_reference_rate(fuel, day, None) == published
    assert len(moved) >= 20, f"Q4's switch moved the prepayment reference in only {moved}"
    assert unmoved_dd


def _book_one(policy, method):
    ledger = CompetitivePressureLedger()
    obs = churn_desk.RenewalObservation(
        old_rate_gbp_per_mwh=170.0, new_rate_gbp_per_mwh=190.0, tenure_years=2.0,
        annual_consumption_kwh=2700.0, renewal_year=2021, payment_method=method,
        account_id="A1", term_start="2021-06-01", fuel="electricity")
    with policy_scope(policy), pressure_ledger_scope(ledger):
        churn_desk._book_price_response(ledger, obs, 0.2)
    (sums,) = ledger.slope_sums.values()
    return sums["sx"]


def test_the_desk_learns_a_prepayment_move_against_the_prepayment_default_when_on():
    """The mutation: `_book_price_response` drops `payment_method` from `own_move`. Then the
    prepayment household is booked against the DD level with the switch on, and this goes red."""
    assert _book_one(ON, "prepayment") > _book_one(OFF, "prepayment")
    assert _book_one(ON, "direct_debit") == _book_one(OFF, "direct_debit")


def test_the_price_applies_the_slope_against_the_same_reference_the_desk_learned_on(monkeypatch):
    """The chain hands the scorer `slope_reference_rate` for this household's method. The
    mutation: the chain passes no method (or drops the argument); then the reference handed on is
    the DD level, or None, and this goes red."""
    from company.pricing import value_based_renewal
    from company.pricing.renewal_rate_chain import decide_renewal_rate
    seen = []
    real = value_based_renewal.enriched_churn_estimate

    def spy(*a, **k):
        seen.append(k.get("slope_reference_rate_gbp_per_mwh"))
        return real(*a, **k)
    monkeypatch.setattr(value_based_renewal, "enriched_churn_estimate", spy)
    settled = [{"customer_id": "C0001", "commodity": "electricity",
                "settlement_date": f"2020-{m:02d}-15", "term_start": "2020-01-01",
                "consumption_kwh": 250.0, "revenue_gbp": 45.0, "net_margin_gbp": 1.0,
                "margin_gbp": 5.0, "settlement_periods_folded": 48} for m in range(1, 13)]

    def run(policy):
        seen.clear()
        with policy_scope(policy):
            decide_renewal_rate(
                customer_id="C0001", billing_account="C0001", commodity="electricity",
                term_start="2021-06-01", tariff_type="fixed", term_index=2,
                struck_unit_rate_gbp_per_mwh=170.0, portfolio_margin_rates=[],
                prior_term_margin_gbp=None, prior_term_revenue_gbp=0.0, is_domestic=True,
                settled_records=settled, customer={"metering": "NHH", "smart_meter": False},
                payment_method="prepayment")
        return set(seen)

    assert run(OFF) == {None}, "off, the chain must hand the scorer no slope reference"
    with policy_scope(ON):
        expected = dps.slope_reference_rate("electricity", "2021-06-01", "prepayment")
    assert expected != _published("electricity", "2021-06-01")
    assert run(ON) == {expected}


def test_the_switch_is_off_by_default_and_on_no_named_policy():
    default = {f.name: f.default for f in dataclasses.fields(decision_policy.DecisionPolicy)}
    assert default["renewal_belief_own_payment_method"] is False
    on = [name for name, v in vars(decision_policy).items()
          if isinstance(v, decision_policy.DecisionPolicy) and v.renewal_belief_own_payment_method]
    assert not on, f"Q4 is on in {on} before its pair is graded"


@pytest.mark.parametrize("method", [None, "direct_debit"])
def test_a_household_on_the_published_level_is_byte_identical_either_way(method):
    for day in ("2019-06-01", "2022-12-01", "2024-06-01"):
        with policy_scope(OFF):
            off = dps.own_move(250.0, 230.0, "electricity", 2020, on_date=day,
                               payment_method=method)
        with policy_scope(ON):
            on = dps.own_move(250.0, 230.0, "electricity", 2020, on_date=day,
                              payment_method=method)
        assert off == on


def test_the_belief_measures_the_learned_slope_against_the_reference_it_is_handed():
    """The mutation: `enriched_churn_estimate` reads the published default for B8's move and
    ignores `slope_reference_rate_gbp_per_mwh`. Then the two beliefs below agree and this goes red.
    The rate term keeps the published default either way, so only the correction can differ."""
    from company.crm.enriched_churn_estimate import enriched_churn_estimate
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    for i, (move, left) in enumerate([(0.4, True)] * 10 + [(-0.1, False)] * 10):
        ledger.observe_price_response(2019, "prepayment", "electricity", f"P{i}", move, 0.2)
        ledger.observe_price_response(2019, "direct_debit", "electricity", f"D{i}", move, 0.2)
        if left:
            for p in "PD":
                ledger.observe_competitive_loss(2019, payment_method=dict(
                    P="prepayment", D="direct_debit")[p], account_id=f"{p}{i}")

    def belief(ref):
        with policy_scope(ON), pressure_ledger_scope(ledger):
            return enriched_churn_estimate(
                250.0, 270.0, 3.0, 2700.0, fuel="electricity", renewal_year=2020,
                channel_blind=True, published_default_rate_gbp_per_mwh=260.0,
                slope_reference_rate_gbp_per_mwh=ref)
    assert belief(None) == belief(260.0)
    assert belief(250.0) > belief(260.0)


def test_the_probe_books_and_prices_q4_together_and_p1_to_p3_never_reach_the_book():
    """The probe's pair is graded only if the reference run BOOKS against the same reference the
    learned arms APPLY. The mutation: Q4 set on the arms alone; then the reference keeps the DD
    level and this goes red. P1-P3 act at read or apply time and must stay off the reference."""
    from tools import decision_probe as probe
    off = probe.probed_policies()
    on = probe.probed_policies(renewal_belief_own_payment_method=True)
    assert not any(p.renewal_belief_own_payment_method for p in off)
    assert all(p.renewal_belief_own_payment_method for p in on)
    assert not on[0].learn_price_response, "the reference run would then price on what it books"
    for a, b in zip(off, on):
        assert {f.name for f in dataclasses.fields(a)
                if getattr(a, f.name) != getattr(b, f.name)} == {"renewal_belief_own_payment_method"}
    p3 = probe.probed_policies(renewal_belief_regime_window=True)
    assert not p3[0].renewal_belief_regime_window and all(
        p.renewal_belief_regime_window for p in p3[1:])

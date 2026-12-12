"""B14: behind its own default-off switch, B8's own move -- learned at the churn desk and applied at
the price -- is the offer's gap to the market's published cheapest fix, default x (1 - best-deal
gap), the reference P1 gives the rate term, not the gap to the default.

Why: against the cap a market-parity offer reads -0.30 in 2019, 0 in 2022 and -0.09 in 2024, so the
slope is taught each year's published gap as if it were the household's response to this
supplier's price (docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_
the_renewal_belief_learns_its_level_2026-12-06.md s.4d). The defect each test names is the switch
reaching one side only, so learning and pricing read two different quantities (B8 step 2's shape).
"""
import dataclasses
import datetime as dt

from company.crm import churn_desk
from company.crm.competitive_pressure import CompetitivePressureLedger, pressure_ledger_scope
from company.crm.save_offer import published_best_deal_gap_share
from company.policy import decision_policy
from company.policy.decision_policy import VALUE_ARM_LEARNED_POLICY, policy_scope
from company.pricing import discovered_price_sensitivity as dps
from company.pricing.renewal_rate_chain import cap_ceiling_ex_vat

ON = dataclasses.replace(VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_slope_cheapest_fix",
                         renewal_belief_slope_against_cheapest_fix=True)
OFF = VALUE_ARM_LEARNED_POLICY
CAP_ERA = [f"{y}-{m:02d}-01" for y in range(2019, 2026) for m in (1, 4, 7, 10)]


def _published(fuel, day):
    return cap_ceiling_ex_vat(fuel, dt.date.fromisoformat(day), multi_register=False)


def test_the_switch_partitions_the_reference_and_every_leg_is_reached():
    """Off: every quarter reads the default. On: a quarter with a positive gap reads the cheapest
    fix, a zero-gap quarter (the crisis) reads the default, and a pre-cap day reads None either
    way. All three legs asserted reachable before what they do. The mutation: the gap is never
    applied (every quarter unmoved), or applied where there is no reading."""
    moved, zero_gap = [], []
    for day in CAP_ERA:
        for fuel in ("electricity", "gas"):
            published = _published(fuel, day)
            gap = published_best_deal_gap_share(day)
            with policy_scope(OFF):
                assert dps.slope_reference_rate(fuel, day) == published
            with policy_scope(ON):
                on = dps.slope_reference_rate(fuel, day)
            if gap is None or gap == 0.0:
                assert on == published
                zero_gap.append((day, fuel))
            else:
                assert on == published * (1.0 - gap)
                moved.append((day, fuel))
    assert len(moved) >= 30 and len(zero_gap) >= 6, (moved, zero_gap)
    with policy_scope(ON):
        assert dps.slope_reference_rate("electricity", "2018-06-01") is None


def test_a_market_parity_offer_reads_zero_in_every_gap_year():
    """The property the switch is for: at the published cheapest fix the own move is 0, whatever
    the year's gap. Against the default the same offer reads minus the gap."""
    for day in ("2019-06-15", "2020-06-15", "2024-06-15", "2025-06-15"):
        gap = published_best_deal_gap_share(day)
        parity = _published("electricity", day) * (1.0 - gap)
        with policy_scope(ON):
            assert abs(dps.own_move_against_default(parity, "electricity", day)) < 1e-12
        with policy_scope(OFF):
            assert abs(dps.own_move_against_default(parity, "electricity", day) + gap) < 1e-12


def _book_one(policy):
    ledger = CompetitivePressureLedger()
    obs = churn_desk.RenewalObservation(
        old_rate_gbp_per_mwh=170.0, new_rate_gbp_per_mwh=190.0, tenure_years=2.0,
        annual_consumption_kwh=2700.0, renewal_year=2021, payment_method="direct_debit",
        account_id="A1", term_start="2021-06-01", fuel="electricity")
    with policy_scope(policy), pressure_ledger_scope(ledger):
        churn_desk._book_price_response(ledger, obs, 0.2)
    (sums,) = ledger.slope_sums.values()
    return sums["sx"]


def test_the_desk_learns_the_move_against_the_cheapest_fix_when_on():
    """The mutation: the desk's booking keeps the default. Then the booked exposure is the same
    either way and this goes red (2021-Q2's gap is positive, so the move must rise)."""
    assert _book_one(ON) > _book_one(OFF)


def test_the_price_applies_the_slope_against_the_same_reference_the_desk_learned_on(monkeypatch):
    """The chain hands the scorer `slope_reference_rate` when the switch is on. The mutation: the
    chain's condition reads Q4's switch only; then it hands None and this goes red."""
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
                payment_method="direct_debit")
        return set(seen)

    assert run(OFF) == {None}, "off, the chain must hand the scorer no slope reference"
    with policy_scope(ON):
        expected = dps.slope_reference_rate("electricity", "2021-06-01", "direct_debit")
    assert expected < _published("electricity", "2021-06-01")
    assert run(ON) == {expected}


def test_it_composes_with_q4_as_the_methods_own_default_less_the_gap():
    both = dataclasses.replace(ON, renewal_belief_own_payment_method=True)
    q4 = dataclasses.replace(OFF, renewal_belief_own_payment_method=True)
    day = "2021-06-01"
    with policy_scope(q4):
        own = dps.slope_reference_rate("electricity", day, "prepayment")
    with policy_scope(both):
        assert dps.slope_reference_rate("electricity", day, "prepayment") == (
            own * (1.0 - published_best_deal_gap_share(day)))


def test_the_switch_is_off_by_default_and_on_no_named_policy():
    default = {f.name: f.default for f in dataclasses.fields(decision_policy.DecisionPolicy)}
    assert default["renewal_belief_slope_against_cheapest_fix"] is False
    on = [name for name, v in vars(decision_policy).items()
          if isinstance(v, decision_policy.DecisionPolicy)
          and v.renewal_belief_slope_against_cheapest_fix]
    assert not on, f"B14's slope reference is on in {on} before its pair is graded"


def test_the_probe_books_and_prices_the_switch_together():
    """The pair is graded only if the reference run BOOKS against the same reference the learned
    arms APPLY. The mutation: the switch set on the arms alone."""
    from tools import decision_probe as probe
    off = probe.probed_policies()
    on = probe.probed_policies(renewal_belief_slope_against_cheapest_fix=True)
    assert not any(p.renewal_belief_slope_against_cheapest_fix for p in off)
    assert all(p.renewal_belief_slope_against_cheapest_fix for p in on)
    assert not on[0].learn_price_response, "the reference run would then price on what it books"
    for a, b in zip(off, on):
        assert {f.name for f in dataclasses.fields(a) if getattr(a, f.name) != getattr(b, f.name)
                } == {"renewal_belief_slope_against_cheapest_fix"}

"""The save-odds guard can learn its save rate separately on each side of the published default.

Defect named: one save rate per ending-term type pools offers on renewals already priced below the
household's default, where a cut bought 0.013 P(stay), with offers at or above it, where it bought
0.069 (§9g). So the company could not see that most of its cuts were aimed where they bought
nothing, even though the default is published and its own rate is its own. Knowledge:
`docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md` §9h.
"""
from __future__ import annotations

import ast
import dataclasses
import inspect
from datetime import date

import pytest

import simulation.run_phase2b as run_phase2b
from company.crm.churn_desk import ENDING_TERM_FIXED
from company.crm.competitive_pressure import CompetitivePressureLedger, pressure_ledger_scope
from company.interfaces.growth_desk import (
    AT_OR_ABOVE_THE_PUBLISHED_DEFAULT,
    BELOW_THE_PUBLISHED_DEFAULT,
    retention_value_weighed_by_save_odds,
    save_odds_kind,
)
from company.policy.decision_policy import CURRENT_POLICY, DecisionPolicy
from company.pricing.renewal_rate_chain import cap_ceiling_ex_vat

FIELD = "retention_save_odds_split_by_side_of_the_published_default"
ON = "2021-06-01"
DEFAULT = cap_ceiling_ex_vat("electricity", date.fromisoformat(ON), multi_register=False)


def _kind(rate, *, split=True, on=ON, domestic=True, kind=ENDING_TERM_FIXED):
    return save_odds_kind(kind, split=split, renewal_rate=rate, commodity="electricity",
                          on=on, domestic=domestic)


def test_every_branch_of_the_key_can_be_taken():
    """One control over the whole partition: both sides are reachable, and each reason the side
    cannot be read leaves the bare type. A key that always split, or never did, reds here."""
    below = _kind(DEFAULT * 0.9)
    at = _kind(DEFAULT)
    above = _kind(DEFAULT * 1.1)
    assert below == f"{ENDING_TERM_FIXED}|{BELOW_THE_PUBLISHED_DEFAULT}"
    assert at == above == f"{ENDING_TERM_FIXED}|{AT_OR_ABOVE_THE_PUBLISHED_DEFAULT}"
    for bare in (_kind(DEFAULT * 0.9, split=False), _kind(None), _kind(DEFAULT * 0.9, domestic=False),
                 _kind(DEFAULT * 0.9, on="2018-06-01")):
        assert bare == ENDING_TERM_FIXED
    assert _kind(DEFAULT * 0.9, kind=None) is None


def test_the_default_is_compared_on_the_rates_own_ex_vat_basis():
    """A rate 3% under the published inc-VAT figure is above the ex-VAT default; read across bases
    it would sit below, which is the 4.8% error the VAT rule keeps recurring as."""
    from company.pricing.ofgem_price_cap import get_cap_unit_rate_for_date
    inc_vat = get_cap_unit_rate_for_date("electricity", date.fromisoformat(ON))
    assert _kind(inc_vat * 0.97).endswith(AT_OR_ABOVE_THE_PUBLISHED_DEFAULT)


def test_a_split_ledger_learns_a_rate_per_side_that_the_bare_type_would_pool():
    """Offers below the default all lost; offers above it all stayed. Split, the guard reads a zero
    rate below and a positive one above; pooled it would read one rate for both."""
    below, above = _kind(DEFAULT * 0.9), _kind(DEFAULT * 1.1)
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    for i in range(20):
        for kind, lost in ((below, True), (above, False)):
            acct = f"{kind}-{i}"
            ledger.observe_ending_term(2021, ENDING_TERM_FIXED, acct, 0.5)
            ledger.observe_retention_offer(2021, kind, acct, 0.5)
            if lost:
                ledger.observe_competitive_loss(2021, account_id=acct)
    with pressure_ledger_scope(ledger):
        _, rate_below, _ = retention_value_weighed_by_save_odds(
            100.0, belief=0.5, ending_term_type=below, renewal_year=2022)
        _, rate_above, _ = retention_value_weighed_by_save_odds(
            100.0, belief=0.5, ending_term_type=above, renewal_year=2022)
    assert rate_below == 0.0
    assert rate_above > 0.5


def test_the_run_loop_keys_every_save_odds_call_on_the_split_kind():
    """Every ledger call the save-odds guard makes in the run loop reads the same key, so an offer
    is never booked under one stratum and its rate read under another."""
    tree = ast.parse(inspect.getsource(run_phase2b))
    names = {"retention_considers_the_renewal", "retention_value_at_save_rate_lower_bound",
             "retention_value_weighed_by_save_odds", "book_retention_holdout",
             "book_retention_offer"}
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) in names]
    assert {c.func.id for c in calls} == names
    for call in calls:
        kw = {k.arg: k.value for k in call.keywords}["ending_term_type"]
        assert getattr(kw, "id", None) == "_save_odds_kind", call.func.id


def test_the_switch_is_off_on_the_standing_policy_and_refused_without_the_weighing():
    assert {f.name: f.default for f in dataclasses.fields(DecisionPolicy)}[FIELD] is False
    assert getattr(CURRENT_POLICY, FIELD) is False
    alone = dataclasses.replace(CURRENT_POLICY, renewal_belief_by_ending_term=True, **{FIELD: True})
    with pytest.raises(ValueError, match="retention_weighs_save_odds off"):
        run_phase2b._refuse_save_odds_with_no_ending_term(alone)
    run_phase2b._refuse_save_odds_with_no_ending_term(
        dataclasses.replace(alone, retention_weighs_save_odds=True))

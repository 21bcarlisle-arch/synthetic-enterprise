"""The `no_debt` bad-debt prior can be held at its sourced upper bound, and only that cell moves.

Source: `docs/market_research/should_the_retention_guard_spare_legs_its_bad_debt_belief_has_not_resolved_2026-12-10.md`
§5 -- the whole-book 2% sits above the `no_debt` state's bound (1.33%) on every year's evidence.

Defect each control names:
  * the per-state branch can never be taken (a flag that changes nothing passes every "off is
    unchanged" leg below);
  * the bound leaks into a state it does not bound (`worsening`, `in_arrears_steady`, `unknown`:
    the snapshot bias that makes §5 an upper bound does not hold for a balance already late);
  * the prior is swapped only on an empty cell, so a resolved cell still shrinks towards 2%;
  * the standing policy moves (the default is decided at the 14 Nov prereg's P5 bar, not here);
  * a read of the belief in the run loop does not carry the policy's choice, so the renewal price
    and the retention guard would price one household on two different beliefs, or a
    counterfactual run handed `policy=` would not switch it.
"""

import datetime as dt
import re
from pathlib import Path

from company.crm.churn_model import ARREARS_STATE_NO_DEBT, ARREARS_STATE_WORSENING
from company.policy.decision_policy import CURRENT_POLICY
from company.pricing.default_belief import (
    PRIOR_ACCOUNT_YEARS,
    PRIOR_LOSS_RATE,
    PRIOR_LOSS_RATE_NO_DEBT_UPPER_BOUND,
    AccountYear,
    default_belief,
)
from tools.python_code_text import code_text

REPO = Path(__file__).resolve().parents[3]
BEFORE, AFTER = dt.date(2017, 6, 1), dt.date(2018, 6, 1)


def _year(state: str, charge: float = 0.8) -> AccountYear:
    return AccountYear("A", "direct_debit", state, dt.date(2017, 1, 1), dt.date(2018, 1, 1),
                       800.0, False, charge)


def test_the_bound_is_below_the_whole_book_prior_it_replaces():
    assert 0.0 < PRIOR_LOSS_RATE_NO_DEBT_UPPER_BOUND < PRIOR_LOSS_RATE


def test_both_priors_are_reachable_and_only_no_debt_moves():
    obs = [_year(ARREARS_STATE_NO_DEBT), _year(ARREARS_STATE_WORSENING)]
    seen = {}
    for state in (ARREARS_STATE_NO_DEBT, ARREARS_STATE_WORSENING, "in_arrears_steady", "unknown"):
        for flag in (False, True):
            seen[(state, flag)] = default_belief(obs, decided_on=BEFORE, arrears_state=state,
                                                 prior_by_arrears_state=flag).rate
    # The partition: the branch is taken, and it is taken nowhere else.
    assert seen[(ARREARS_STATE_NO_DEBT, True)] == PRIOR_LOSS_RATE_NO_DEBT_UPPER_BOUND, seen
    assert all(v == PRIOR_LOSS_RATE for k, v in seen.items()
               if k != (ARREARS_STATE_NO_DEBT, True)), seen


def test_a_resolved_no_debt_cell_shrinks_towards_the_bound_not_the_whole_book():
    obs = [_year(ARREARS_STATE_NO_DEBT, charge=0.8)]
    observed = 0.8 / 800.0
    for flag, prior in ((False, PRIOR_LOSS_RATE), (True, PRIOR_LOSS_RATE_NO_DEBT_UPPER_BOUND)):
        b = default_belief(obs, decided_on=AFTER, arrears_state=ARREARS_STATE_NO_DEBT,
                           prior_by_arrears_state=flag)
        want = (PRIOR_ACCOUNT_YEARS * prior + observed) / (PRIOR_ACCOUNT_YEARS + 1)
        assert b.account_years == 1 and abs(b.rate - want) < 1e-12 and b.prior_rate == prior, b


def test_the_standing_policy_keeps_the_whole_book_prior():
    assert CURRENT_POLICY.bad_debt_prior_by_arrears_state is False


def test_every_read_of_the_belief_in_the_run_loop_carries_the_policys_prior():
    src = code_text((REPO / "simulation" / "run_phase2b.py").read_text())
    assert src is not None, "run_phase2b no longer parses; this control is pointed at nothing"
    calls = [m.start() for m in re.finditer(r"\.default_belief_rate\(", src)]
    assert calls, "the run loop no longer reads the belief; this control is pointed at nothing"
    for at in calls:
        call = src[at:at + 400]
        assert "prior_by_arrears_state=policy.bad_debt_prior_by_arrears_state" in call, call

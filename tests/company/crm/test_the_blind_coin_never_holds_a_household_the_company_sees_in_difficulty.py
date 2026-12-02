"""B8: the blind coin is never flipped on a renewal where the company sees payment difficulty, and
it still holds someone back.

The case (`docs/staging/SEAT_FINDING_B8_THE_BLIND_COIN_HOLDS_BACK_A_CUT_FROM_HOUSEHOLDS_ALREADY_
BELOW_THE_FLOOR_2026-12-01.md`): on book 3e91a1c323 the coin held PROS-2016-0092's 2020-03-27
renewal, which the desk would have approached with a cut of about £40. The company's own collections
journey had that account £598 overdue on 2020-03-16, up from £583 a month before: arrears getting
harder, on its own receivable. M3 puts comfort and health as a floor no gain justifies breaching,
and a held renewal's gain is only information. Knowledge page:
`docs/market_research/a_randomised_retention_holdout_and_customers_in_payment_difficulty_2026-12-01.md`.
"""

from __future__ import annotations

import ast
import inspect

from company.crm.churn_model import (
    ARREARS_STATE_IN_ARREARS_STEADY,
    ARREARS_STATE_NO_DEBT,
    ARREARS_STATE_UNKNOWN,
    ARREARS_STATE_WORSENING,
    ARREARS_STATES,
)
from company.interfaces.growth_desk import (
    BLIND_HOLDOUT_EXEMPTIONS,
    blind_holdout_exempt_by_year,
    retention_blind_holdout_draws,
    retention_blind_holdout_exemption,
    retention_holdout_by_desk,
)


def _exempt(arrears=ARREARS_STATE_NO_DEBT, moratorium=False, psr=False):
    return retention_blind_holdout_exemption(arrears_state=arrears, moratorium_active=moratorium,
                                             psr_registered=psr)


def test_the_2020_03_27_shape_observed_difficulty_cannot_be_held():
    """Defect: a renewal where the company's own receivable shows arrears (PROS-2016-0092 on
    2020-03-27: £598 overdue and rising), a Breathing Space moratorium or a PSR disclosure still
    reaches the coin, so a household already in difficulty can lose its cut for a reading."""
    assert _exempt(arrears=ARREARS_STATE_WORSENING) == "arrears_worsening"
    assert _exempt(arrears=ARREARS_STATE_IN_ARREARS_STEADY) == "arrears_steady"
    assert _exempt(moratorium=True) == "breathing_space"
    assert _exempt(psr=True) == "psr_registered"
    # In the run, the draw is reachable only where the exemption is None.
    from simulation import run_phase2b

    tree = ast.parse(inspect.getsource(run_phase2b))
    exempt_ifs = [n for n in ast.walk(tree) if isinstance(n, ast.If)
                  and isinstance(n.test, ast.Compare)
                  and getattr(n.test.left, "id", None) == "_blind_exempt"
                  and isinstance(n.test.ops[0], ast.IsNot)]
    assert len(exempt_ifs) == 1, "the exemption no longer guards the coin where this test looks"
    draws_in = lambda body: [c for s in body for c in ast.walk(s) if isinstance(c, ast.Call)  # noqa: E731
                             and getattr(c.func, "id", None) == "retention_blind_holdout_draws"]
    assert not draws_in(exempt_ifs[0].body), "an exempt renewal still flips the coin"
    assert len(draws_in(exempt_ifs[0].orelse)) == 1, "the coin is not drawn on the other branch"


def test_the_coin_still_holds_someone_back():
    """Defect: the exemption swallows everyone (unknown arrears, or no debt, read as difficulty), so
    the coin is never flipped and the holdout is gone while every refusal test above passes."""
    assert _exempt(arrears=ARREARS_STATE_NO_DEBT) is None
    assert _exempt(arrears=ARREARS_STATE_UNKNOWN) is None
    assert _exempt(arrears=None) is None
    # The whole partition: some state exempts and some does not, and a book of renewals with
    # neither flag puts households in the held arm.
    verdicts = {s: _exempt(arrears=s) for s in ARREARS_STATES}
    assert any(v is None for v in verdicts.values()) and any(v for v in verdicts.values())
    renewals = [(f"acct-{i}", f"{2018 + i % 4}-0{1 + i % 9}-01") for i in range(400)]
    held = [a for a, d in renewals if _exempt() is None and retention_blind_holdout_draws(a, d)]
    assert held, "no renewal without observed difficulty was held back"


def test_the_book_publishes_the_narrowed_population_beside_the_estimate():
    """Defect: exempt renewals vanish from the book, so the estimate reads as if it were on every
    considered renewal when the households in difficulty were never in either arm."""
    rows = [{"event_date": "2020-03-27", "arm": "holdout", "stayed_at_decision": True},
            {"event_date": "2020-04-01", "arm": "treated", "stayed_at_decision": True}]
    exempt = [{"event_date": "2020-03-27", "exempt": "arrears_worsening"},
              {"event_date": "2021-01-02", "exempt": "psr_registered"}]
    desk = retention_holdout_by_desk(renewal_offer_holdout=False, save_rate_holdout_on=False,
                                     blind_approach_rows=rows,
                                     blind_approach_exempt_rows=exempt)["blind_approach"]
    assert (desk["drawn"], desk["exempt"]) == (2, 2)
    assert desk["exempt_by_year"] == {"2020": {"arrears_worsening": 1},
                                      "2021": {"psr_registered": 1}}
    assert "payment difficulty" in desk["population"]
    assert set(blind_holdout_exempt_by_year(
        [{"event_date": "2020-01-01", "exempt": r} for r in BLIND_HOLDOUT_EXEMPTIONS])["2020"]) == (
        set(BLIND_HOLDOUT_EXEMPTIONS))

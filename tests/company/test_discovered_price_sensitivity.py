"""B8: the company learns its own customers' price response from its own renewals.

Five ways it can go wrong, one control each:
  1. it moves the belief on no evidence (a correction from nothing reads as a finding);
  2. it learns the wrong DIRECTION (departures rising with the price move must steepen it);
  3. a departure is booked against the wrong renewal (the move must be the account's own);
  4. a renewal the company cannot place is booked anyway;
  5. it reaches a policy that did not ask for it (the control and level arms must not move).
"""
from __future__ import annotations

import datetime as dt

import pytest

from company.crm.competitive_pressure import CompetitivePressureLedger, pressure_ledger_scope
from company.crm.enriched_churn_estimate import enriched_churn_estimate
from company.policy.decision_policy import (
    CURRENT_POLICY,
    VALUE_ARM_LEARNED_POLICY,
    VALUE_ARM_POLICY,
    policy_scope,
)
from company.pricing import discovered_price_sensitivity as dps


def _book(ledger, year, moves_and_left, method="direct_debit", believed=0.2):
    for i, (move, left) in enumerate(moves_and_left):
        account = f"A{year}-{i}"
        ledger.observe_price_response(year, method, "electricity", account, move, believed)
        if left:
            ledger.observe_competitive_loss(year, payment_method=method, account_id=account)


def test_no_evidence_moves_nothing():
    r = dps.slope_reading({}, "direct_debit", "electricity")
    assert r.delta == 0.0 and r.weight == 0.0 and not r.moved_from_prior
    flat = {"n": 10, "sx": 1.0, "sxx": 0.1, "sp": 2.0, "spx": 0.2, "losses": 3, "loss_x": 0.3}
    assert dps.slope_reading(flat, "direct_debit", "electricity").delta == 0.0  # no spread in move


def test_departures_that_rise_with_the_move_teach_a_steeper_response():
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    # Accounts priced well above the default left; those priced at or below it stayed.
    _book(ledger, 2019, [(0.4, True)] * 6 + [(0.3, True)] * 4 + [(-0.1, False)] * 10)
    sums = ledger.closed_slope_sums("direct_debit", "electricity", 2020)
    reading = dps.slope_reading(sums, "direct_debit", "electricity")
    assert reading.raw_delta > 0 and 0 < reading.weight < 1 and 0 < reading.delta < reading.raw_delta
    # Not yet closed: the same year's evidence cannot price that year (no look-ahead).
    assert ledger.closed_slope_sums("direct_debit", "electricity", 2019)["n"] == 0


def test_a_departure_is_booked_against_its_own_renewals_move():
    ledger = CompetitivePressureLedger()
    ledger.observe_price_response(2019, "direct_debit", "electricity", "X", 0.37, 0.2)
    ledger.observe_price_response(2019, "direct_debit", "electricity", "Y", -0.05, 0.2)
    ledger.observe_competitive_loss(2019, payment_method="direct_debit", account_id="X")
    sums = ledger.slope_sums[("direct_debit", "electricity", 2019)]
    assert sums["losses"] == 1 and abs(sums["loss_x"] - 0.37) < 1e-12


def test_a_renewal_the_company_cannot_place_books_nothing():
    ledger = CompetitivePressureLedger()
    ledger.observe_price_response(2019, "direct_debit", "electricity", None, 0.2, 0.2)
    ledger.observe_price_response(2019, "direct_debit", "electricity", "A", None, 0.2)
    assert ledger.slope_sums == {}


def test_only_the_learned_policy_prices_with_what_was_learned():
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    _book(ledger, 2019, [(0.4, True)] * 6 + [(0.3, True)] * 4 + [(-0.1, False)] * 10)
    args = dict(old_rate_gbp_per_mwh=250.0, new_rate_gbp_per_mwh=300.0, tenure_years=3.0,
                annual_consumption_kwh=2700.0, renewal_year=2020, payment_method="direct_debit",
                published_default_rate_gbp_per_mwh=260.0)
    with pressure_ledger_scope(ledger):
        with policy_scope(CURRENT_POLICY):
            control = enriched_churn_estimate(**args)
        with policy_scope(VALUE_ARM_POLICY):
            value = enriched_churn_estimate(**args)
        with policy_scope(VALUE_ARM_LEARNED_POLICY):
            learned = enriched_churn_estimate(**args)
    assert control == value, "a policy that did not ask for the learned response moved"
    assert learned > value, "the learned, steeper response did not raise P(leave) above the default"


# ---- step 2: one definition of the company's own move, at both ends (2026-10-03) ----------

def test_a_household_with_a_published_default_is_measured_against_it():
    assert dps.own_move(300.0, 250.0, "electricity", 2020, segment="resi",
                        published_default_rate_gbp_per_mwh=260.0) == (300.0 - 260.0) / 260.0


def test_a_business_account_never_uses_the_domestic_default_even_when_handed_one():
    """The desk used to measure every account against the domestic cap, while pricing measured a
    business account by the fallback: the learner was taught on one quantity and priced on another."""
    from company.crm.market_conditions import market_rate_move_pct
    expected = (300.0 - 250.0) / 250.0 - market_rate_move_pct(2020, fuel="electricity")
    got = dps.own_move(300.0, 250.0, "electricity", 2020, segment="SME",
                       published_default_rate_gbp_per_mwh=260.0, on_date="2020-04-01")
    assert got == expected


def test_a_renewal_before_the_cap_is_booked_so_learning_can_start_in_2017():
    from company.crm.churn_desk import RenewalObservation, estimate_renewal_churn
    ledger = CompetitivePressureLedger()
    obs = RenewalObservation(
        old_rate_gbp_per_mwh=120.0, new_rate_gbp_per_mwh=132.0, tenure_years=1.0,
        renewal_year=2017, payment_method="direct_debit", account_id="PRE", term_start="2017-03-01",
        fuel="electricity", segment="resi")
    with pressure_ledger_scope(ledger):
        estimate_renewal_churn(obs)
    sums = ledger.slope_sums.get(("direct_debit", "electricity", 2017))
    assert sums is not None and sums["n"] == 1, "a pre-cap renewal taught the company nothing"


# --- the offer's effect from the company's own holdout ----------------------------------------

def _holdout(treated_stayed, treated_n, held_stayed, held_n):
    return ([{"arm": "treated", "stayed": i < treated_stayed} for i in range(treated_n)]
            + [{"arm": "holdout", "stayed": i < held_stayed} for i in range(held_n)])


def test_the_offer_effect_interval_is_newcombes_published_one():
    """DEFECT: a home-made interval that reads plausibly and is wrong. Newcombe (1998), method 10,
    worked example 56/70 against 48/80: difference 0.2000, interval 0.0524 to 0.3339."""
    est = dps.estimate_offer_effect(_holdout(56, 70, 48, 80))
    assert round(est.effect, 4) == 0.2000
    assert (round(est.low, 4), round(est.high, 4)) == (0.0524, 0.3339)


def test_every_verdict_is_reachable_and_each_is_the_intervals():
    """DEFECT: a verdict read off the point estimate, or one branch that can never be taken. All
    four verdicts must be reachable, and a point above zero with an interval spanning it is
    undecided."""
    verdicts = {
        dps.estimate_offer_effect(_holdout(600, 1000, 500, 1000)).verdict,
        dps.estimate_offer_effect(_holdout(500, 1000, 600, 1000)).verdict,
        dps.estimate_offer_effect(_holdout(52, 100, 50, 100)).verdict,
        dps.estimate_offer_effect(_holdout(5, 10, 0, 0)).verdict,
    }
    assert verdicts == {"raises_staying", "lowers_staying", "undecided", "refused"}
    small = dps.estimate_offer_effect(_holdout(52, 100, 50, 100))
    assert small.effect > 0 and small.verdict == "undecided"


def test_an_empty_arm_is_refused_by_name_never_estimated():
    """DEFECT (fail-open): a difference against an empty arm returned as an effect."""
    est = dps.estimate_offer_effect(_holdout(0, 0, 40, 100))
    assert est.effect is None and est.low is None and est.verdict == "refused"
    assert "treated" in est.reason


# --- B8 L2: the company USES the estimate --------------------------------------------------------

def _household(method="direct_debit"):
    return {"payment_method": method, "monthly_bills": [80.0] * 12, "billed_kwh": 3000.0}


def _decide(pooled, *, margin_share, by_channel=None, method="direct_debit"):
    return dps.retention_cut_decision(_household(method), cut_gbp_per_mwh=7.5,
                                      margin_share=margin_share, by_channel=by_channel or {},
                                      pooled=pooled)


def test_the_decision_takes_every_branch_and_the_margin_is_what_flips_it():
    """DEFECT: a decision that refuses everything (or offers everything) passes every test of one
    branch. On one household and one +0.10 effect: the cut pays at the gross-margin end and not at
    the EBIT end, and an undecided holdout never cuts even where its point estimate would pay."""
    strong = dps.estimate_offer_effect(_holdout(700, 1000, 600, 1000))
    thin = dps.estimate_offer_effect(_holdout(7, 10, 5, 10))
    rich, lean, unsure = (_decide(strong, margin_share=0.14), _decide(strong, margin_share=0.019),
                          _decide(thin, margin_share=0.14))
    assert rich.offer_cut and not lean.offer_cut and not unsure.offer_cut
    assert rich.value_with_cut > rich.value_without_cut
    assert lean.value_with_cut < lean.value_without_cut
    assert unsure.value_with_cut is None and "undecided" in unsure.reason
    assert thin.effect >= strong.effect  # the undecided point is larger: only its interval refuses


def _book_of(**channels):
    """Per-channel estimates and the pooled one ON THE SAME ROWS, from (ts, tn, hs, hn) counts."""
    rows = [{**r, "payment_method": m} for m, c in channels.items() for r in _holdout(*c)]
    return dps.estimate_offer_effect_by_channel(rows), dps.estimate_offer_effect(rows)


def test_a_channel_is_read_on_its_own_only_when_it_is_powered_and_differs_from_the_rest():
    """One partition over the three reads. DEFECT: a channel read off a handful of decisions; a
    channel read because it is powered though it does not differ (12,096 of 16,788 decisions on
    2026-10-26, where the world's gap was 0.0001); or a channel never read at all. Every book pools
    to 700/1000 against 600/1000, so the decisions needed per arm are the same in all three."""
    books = {
        "short": _book_of(direct_debit=(210, 300, 180, 300), other=(490, 700, 420, 700)),
        "same": _book_of(direct_debit=(350, 500, 300, 500), other=(350, 500, 300, 500)),
        "differs": _book_of(direct_debit=(300, 500, 300, 500), other=(400, 500, 300, 500)),
    }
    need = dps.decisions_needed_per_arm(books["same"][1])
    assert 300 < need <= 500
    reads = {k: _decide(pooled, margin_share=0.14, by_channel=by) for k, (by, pooled) in books.items()}
    assert reads["short"].read.startswith("pooled") and "short of" in reads["short"].read
    assert reads["same"].read.startswith("pooled") and "inside" in reads["same"].read
    assert reads["differs"].read.startswith("direct_debit") and "beyond" in reads["differs"].read
    assert reads["same"].offer_cut and not reads["differs"].offer_cut  # its own nil effect decides


def test_a_channel_that_is_the_whole_book_reads_pooled_and_mismatched_rows_are_refused():
    """DEFECT: a gap computed against an empty rest, or against a pooled estimate on other rows."""
    by, pooled = _book_of(direct_debit=(700, 1000, 600, 1000))
    assert "whole book" in _decide(pooled, margin_share=0.14, by_channel=by).read
    smaller = dps.estimate_offer_effect(_holdout(70, 100, 60, 100))
    with pytest.raises(ValueError, match="same rows"):
        dps.channel_gap(by["direct_debit"], smaller)


# --- B8 L3: the run's own holdout ------------------------------------------------------------------

def _account_on(arm: str, day: str) -> str:
    return next(f"R{i}" for i in range(1000) if dps.holdout_arm(f"R{i}", day) == arm)


#: The old outcome definition, stayed at the decision itself: the decision tests below are about the
#: decision, so they plant rows that close on the decision's own day.
AT_THE_DECISION = 0


def _holdout_book() -> "dps.RetentionHoldout":
    return dps.RetentionHoldout(outcome_window_days=AT_THE_DECISION)


def _planted(holdout: "dps.RetentionHoldout", day: str, n: int = 400) -> None:
    """A holdout whose own interval says the offer raises staying: 0.95 treated against 0.75."""
    for i in range(n):
        holdout.record(account_id=f"T{i}", event_date=day, arm="treated", stayed=i < 0.95 * n,
                       payment_method="direct_debit", cut_gbp=_CUT_GBP)
        holdout.record(account_id=f"H{i}", event_date=day, arm="holdout", stayed=i < 0.75 * n,
                       payment_method="direct_debit")


#: The annual cut `_run_decide` prices: GBP 7.5/MWh on 3,000 kWh.
_CUT_GBP = 22.5


def _run_decide(holdout, account, day, margin, *, stay=0.75, billed=1000.0):
    return holdout.decide(account_id=account, event_date=day, payment_method="direct_debit",
                          term_margin_gbp=margin, term_billed_gbp=billed, billed_kwh=3000.0,
                          cut_gbp_per_mwh=7.5, stay_belief=stay)


def test_the_runs_holdout_takes_every_branch_and_reads_only_rows_closed_before_today():
    """One partition (B8 Q8, 2026-10-20). The run decides on expected value under the published
    prior its own closed rows update, never on significance: on the prior alone it cuts for a
    household it believes is leaving and not for one it believes is staying; its own rows, once
    they say the offer works, turn the ordinary household into a cut; a thin book barely moves it;
    a row dated today is not yet in the book; with nothing to value, the standing guard decides.
    Defect: a significance gate returned None at every one of these on the founders' book."""
    day = "2019-06-01"
    treated, held = _account_on("treated", day), _account_on("holdout", day)
    empty, learned, same_day, thin = (_holdout_book() for _ in range(4))
    _planted(learned, "2018-06-01", n=4000)
    _planted(thin, "2018-06-01", n=10)
    _planted(same_day, day)

    outcomes = {
        "held_out": _run_decide(learned, held, day, 1000.0),
        "prior_no_cut": _run_decide(empty, treated, day, 1000.0),
        "prior_cut": _run_decide(empty, treated, day, 1000.0, stay=0.001),
        "thin": _run_decide(thin, treated, day, 1000.0),
        "same_day": _run_decide(same_day, treated, day, 1000.0),
        "learned_cut": _run_decide(learned, treated, day, 1000.0),
        "learned_no_cut": _run_decide(learned, treated, day, 100.0),
        "nothing_to_value": _run_decide(learned, treated, day, 1000.0, billed=0.0),
    }
    # The held-out arm is decided too -- whether it is in the experiment cannot depend on the coin.
    assert outcomes["held_out"][0] == "holdout" and outcomes["held_out"][1].offer_cut
    assert outcomes["prior_cut"][1].offer_cut and not outcomes["prior_no_cut"][1].offer_cut, outcomes
    assert "published prior alone" in outcomes["prior_no_cut"][1].read
    assert outcomes["same_day"][1] == outcomes["prior_no_cut"][1]
    assert not outcomes["thin"][1].offer_cut and "own rows" in outcomes["thin"][1].read
    assert outcomes["learned_cut"][1].offer_cut and not outcomes["learned_no_cut"][1].offer_cut
    assert outcomes["nothing_to_value"] == ("treated", None)


def test_a_holdout_row_is_due_on_either_arm_exactly_where_the_company_would_offer():
    """The experiment is the renewals the company would offer. Defect: the coin flipped over every
    considered renewal, the held-out row kept where the guard would have declined and the treated
    twin dropped, so households nobody would offer sat in one arm only (blind Expert Hour 2026-10-11,
    Q11). Read through the run's own door: the decision on each arm, then `would_offer`."""
    day = "2019-06-01"
    treated, held = _account_on("treated", day), _account_on("holdout", day)
    learned = _holdout_book()
    _planted(learned, "2018-06-01", n=4000)
    due = {}
    for name, account in (("treated", treated), ("holdout", held)):
        for margin in (1000.0, 100.0):  # decided: cut, and decided: no cut
            arm, decision = _run_decide(learned, account, day, margin)
            due[(name, "decided", margin)] = (arm, learned.would_offer(decision, True))
        for guard in (True, False):  # nothing to value: the standing guard says
            arm, decision = _run_decide(_holdout_book(), account, day, 100.0, billed=0.0)
            due[(name, "guard", guard)] = (arm, learned.would_offer(decision, guard))
    # Every branch is taken: a row due, and a row not due -- and once decided, the decision and not
    # the standing guard (which says yes on every decided leg here) is what puts it in.
    assert {v[1] for v in due.values()} == {True, False}, due
    assert due[("treated", "decided", 1000.0)][1] and not due[("treated", "decided", 100.0)][1], due
    for (name, kind, k), (arm, is_due) in due.items():
        assert arm == name
        assert is_due == due[("holdout" if name == "treated" else "treated", kind, k)][1], due


def test_the_published_prior_is_updated_by_precision_and_never_replaced():
    """The belief lies strictly between the published prior and the book's own gradient, and moves
    towards the book as its rows grow. Defects: own rows ignored (mean stays the prior), own rows
    replacing the prior (mean equals the own gradient), and the weights swapped (a thin book
    outweighing published evidence)."""
    lo, hi = dps.PUBLISHED_STAY_PER_GBP_OF_SAVING
    assert lo < dps.PRIOR_STAY_PER_GBP_MEAN < hi and dps.PRIOR_STAY_PER_GBP_SD > 0
    day = "2019-06-01"
    beliefs = {}
    for n in (10, 400, 4000):
        book = _holdout_book()
        _planted(book, "2018-06-01", n=n)
        beliefs[n] = dps.stay_per_pound(book.closed_before(day))
    own = 0.20 / _CUT_GBP
    means = [beliefs[n].mean for n in (10, 400, 4000)]
    assert all(dps.PRIOR_STAY_PER_GBP_MEAN < m < own for m in means), means
    assert means == sorted(means) and beliefs[4000].sd < beliefs[10].sd
    # A thin book leaves the published evidence in charge.
    assert means[0] - dps.PRIOR_STAY_PER_GBP_MEAN < 0.1 * (own - dps.PRIOR_STAY_PER_GBP_MEAN)


def test_with_no_comparison_the_prior_stands_alone_and_says_why():
    """An empty arm, or treated rows that carry no cut, leave the prior as it is, and the reason
    names which: a gradient over a cut nobody recorded is not a gradient."""
    one_arm = [{"arm": "treated", "stayed": True, "cut_gbp": 20.0}]
    no_cut = [{"arm": "treated", "stayed": True}, {"arm": "holdout", "stayed": False}]
    for rows, why in ((one_arm, "holdout arm holds no decision"), (no_cut, "carries the cut")):
        b = dps.stay_per_pound(rows)
        assert (b.mean, b.sd) == (dps.PRIOR_STAY_PER_GBP_MEAN, dps.PRIOR_STAY_PER_GBP_SD)
        assert why in b.reason, b.reason

def test_a_save_on_the_loss_notice_is_carried_on_the_holdout_row():
    book = dps.RetentionHoldout()
    book.record(account_id="H1", event_date="2019-06-01", arm="holdout", stayed=True,
                payment_method="direct_debit", saved_on_loss_notice=True)
    book.record(account_id="T1", event_date="2019-06-01", arm="treated", stayed=True,
                payment_method="direct_debit")
    assert [r["saved_on_loss_notice"] for r in book.rows] == [True, False]


def _loss(point: str, effective: str, notified: str) -> dict:
    return {"supply_point_id": point, "registration_ref": "R", "supply_effective_from": effective,
            "notified_on": notified, "stage": "objection_cleared"}


def test_a_holdout_rows_outcome_is_read_at_its_window_from_the_companys_own_loss_notices():
    """Q10 (blind Expert Hour, 2026-10-11). Defect: a renewal counted as stayed whenever the decision
    itself was not a departure, so a household that took the renewal and left two months later was a
    stay, which biases the offer's effect upward. One partition over a row's states on one day: left
    on the decision; lost inside the window; lost after it (stayed); window passed with no loss
    (stayed); window still open (not closed); a loss inside the window not yet notified (not closed);
    and another account's loss never counts. Every state is taken."""
    book = dps.RetentionHoldout(outcome_window_days=90)
    rows = {"left": ("L", False), "lost_in": ("A", True), "lost_after": ("B", True),
            "quiet": ("C", True), "open": ("D", True), "unnotified": ("E", True)}
    for name, (acct, stayed) in rows.items():
        day = {"open": "2019-11-01", "unnotified": "2019-10-01"}.get(name, "2019-06-01")
        book.record(account_id=acct, event_date=day, arm="treated", stayed=stayed,
                    payment_method="direct_debit", supply_points=(f"{acct}-e",))
    losses = [_loss("A-e", "2019-08-01", "2019-07-25"),   # 61 days after: inside the window
              _loss("B-e", "2019-10-01", "2019-09-25"),   # 122 days after: outside it
              _loss("E-e", "2019-12-10", "2019-12-05"),   # inside, but the company not told by today
              _loss("Z-e", "2019-07-01", "2019-06-25")]   # another account's point
    closed = {r["account_id"]: r["stayed"] for r in book.closed_before("2019-12-01", losses)}
    assert closed == {"L": False, "A": False, "B": True, "C": True}, closed
    # The old definition calls the household that left at day 61 a stay.
    at_decision = dps.RetentionHoldout(outcome_window_days=AT_THE_DECISION)
    at_decision.rows = book.rows
    assert {r["account_id"]: r["stayed"] for r in at_decision.closed_before("2019-12-01", losses)
            }["A"] is True
    days = {r["account_id"]: r["days_to_later_loss"] for r in book.outcomes(losses)}
    assert days == {"L": None, "A": 61, "B": 122, "C": None, "D": None, "E": 70}, days


def test_an_offer_outcome_can_be_scored_inside_the_established_window_and_not_before_it_closes():
    """The defect: a window that never closes (the old `None`) or closes at once. Under the sourced
    window (SLC 14A, 35 days) a quiet stay is NOT scored the day before its window ends and IS scored
    the day after, a loss inside the window is scored as soon as its notice has reached the company,
    and a book planted long enough ago moves the decision off the published prior."""
    window = dps.RETENTION_OUTCOME_WINDOW_DAYS
    assert window is not None and 0 < window < 365
    book = dps.RetentionHoldout()
    assert book.outcome_window_days == window
    renewal = dt.date(2019, 6, 1)
    for acct in ("Q", "A"):
        book.record(account_id=acct, event_date=renewal.isoformat(), arm="treated", stayed=True,
                    payment_method="direct_debit", supply_points=(f"{acct}-e",))
    inside = (renewal + dt.timedelta(days=window - 5)).isoformat()
    losses = [_loss("A-e", inside, (renewal + dt.timedelta(days=window - 12)).isoformat())]

    def scored(day):
        return {r["account_id"]: r["stayed"] for r in book.closed_before(day.isoformat(), losses)}

    # Before the loss notice has arrived, nothing is scored; once it has, the loss is, inside the window.
    assert scored(renewal + dt.timedelta(days=window - 13)) == {}
    assert scored(renewal + dt.timedelta(days=window - 11)) == {"A": False}
    # The quiet stay is scored only once its whole window has passed: both sides reachable.
    assert "Q" not in scored(renewal + dt.timedelta(days=window))
    assert scored(renewal + dt.timedelta(days=window + 1)) == {"A": False, "Q": True}

    day = "2019-06-01"
    live, fresh = dps.RetentionHoldout(), dps.RetentionHoldout()
    _planted(live, "2018-06-01", n=4000)
    _planted(fresh, (dt.date(2019, 6, 1) - dt.timedelta(days=window - 1)).isoformat(), n=4000)
    treated = _account_on("treated", day)
    assert fresh.closed_before(day) == [r for r in fresh.closed_before(day) if not r["stayed"]]
    assert _run_decide(live, treated, day, 1000.0)[1].offer_cut
    assert not _run_decide(dps.RetentionHoldout(), treated, day, 1000.0)[1].offer_cut


def test_a_rollover_onto_the_default_is_carried_apart_from_a_re_fix():
    book = _holdout_book()
    for acct, stayed, kind in (("A", True, "re_fixed"), ("B", True, "declined_fix_on_default"),
                               ("C", False, "left_at_decision")):
        book.record(account_id=acct, event_date="2019-06-01", arm="holdout", stayed=stayed,
                    payment_method="direct_debit", renewal=kind)
    assert [r["renewal"] for r in book.rows] == list(dps.RENEWAL_KINDS[1:] + dps.RENEWAL_KINDS[:1])
    with pytest.raises(ValueError, match="cannot end"):
        book.record(account_id="D", event_date="2019-06-01", arm="holdout", stayed=False,
                    payment_method="direct_debit", renewal="declined_fix_on_default")


def test_the_companys_coin_holds_about_half_out_and_flips_the_same_way_on_a_rerun():
    arms = [dps.holdout_arm(f"A{i}", "2019-06-01") for i in range(4000)]
    assert 0.47 < arms.count("holdout") / len(arms) < 0.53
    assert arms == [dps.holdout_arm(f"A{i}", "2019-06-01") for i in range(4000)]
    assert dps.holdout_arm("A1", "2019-06-01") != dps.holdout_arm("A1", "2019-06-02") or any(
        dps.holdout_arm(f"A{i}", "2019-06-01") != dps.holdout_arm(f"A{i}", "2019-06-02")
        for i in range(50))


def test_no_standing_policy_runs_the_holdout():
    from company.policy import decision_policy as dp

    standing = [v for v in vars(dp).values() if isinstance(v, dp.DecisionPolicy)]
    assert standing and not any(p.retention_runs_holdout for p in standing)

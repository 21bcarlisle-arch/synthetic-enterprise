"""B11: the forward-value backtest fits only on the past, grades on the held-back years, and
puts the flat rule beside it on the same accounts."""

from __future__ import annotations

import dataclasses
import math
from pathlib import Path

import pytest

from company.analytics.forward_clv import (
    DEFAULT_CUT_YEAR,
    HELD_BACK_OUTCOMES,
    LIMITATION_DEPARTURE_CAUSE,
    LIMITATION_NO_MOVE_REGISTER,
    LIMITATION_SWITCH_LEVEL_IS_THE_REGIME,
    OBSERVABLE_PRIORS,
    RESCALE_POPULATIONS,
    AccountForecast,
    AccountHistory,
    SupplierView,
    _fit_hazards,
    _hazard_at,
    _month_index,
    _paired,
    _ranking,
    _ranking_within_segment,
    backtest_run_output,
    book_from_run_output,
    exit_cells,
    load_book,
    move_outs_from_run_output,
    move_term_clause,
    observable_level,
    observable_multipliers,
    pooled_ratio,
    ranking_between,
    regime_boundary_month,
    run_backtest,
    standardised_ratios,
    term_phase,
    term_phase_ratios,
)
from tools.run_output_store import as_plain_file, resolve_run_output

REPO = Path(__file__).resolve().parents[3]
TRACKED_RUN = REPO / "docs" / "reports" / "run_output_latest.json"


def _acct(aid, segment, start, end, value):
    """`value` is a constant or a function of the month index."""
    f = value if callable(value) else (lambda m, v=value: v)
    return AccountHistory(
        aid, segment, {m: f(m) for m in range(_month_index(start), _month_index(end) + 1)}
    )


def _book():
    """Two segments, spread in margin within each, departures before and after the cut."""
    return [
        _acct("A1", "resi electricity", "2016-01", "2025-06", 10.0),
        _acct("A2", "resi electricity", "2016-01", "2025-06", 30.0),
        _acct("A3", "resi electricity", "2016-01", "2022-05", lambda m: 18.0 + (m % 3)),
        _acct("A4", "resi electricity", "2016-01", "2019-08", 20.0),  # left before the cut
        _acct("A5", "resi electricity", "2017-04", "2023-09", lambda m: 25.0 + (m % 2)),
        _acct("B1", "resi dual", "2016-01", "2025-06", lambda m: 40.0 + (m % 4)),
        _acct("B2", "resi dual", "2018-01", "2021-03", lambda m: 5.0 + (m % 5)),
        _acct("B3", "resi dual", "2016-06", "2018-02", 12.0),  # left before the cut
        _acct("N1", "resi dual", "2022-01", "2025-06", 50.0),  # joined after the cut
    ]


def test_the_forecast_reads_nothing_after_the_cut():
    """The defect: a backtest that peeks at held-back months grades its own answer.

    Rewriting every month after the cut must leave every forecast unchanged and move
    only what it is graded against.
    """
    book = _book()
    end = max(a.last_month for a in book)
    cut_end = _month_index(f"{DEFAULT_CUT_YEAR}-12")
    altered = [
        AccountHistory(
            a.account_id,
            a.segment,
            {m: (v if m <= cut_end else v * 7 - 300) for m, v in a.monthly_net_gbp.items()},
        )
        for a in book
    ]
    before, after = run_backtest(book, end), run_backtest(altered, end)
    for f0, f1 in zip(before.forecasts, after.forecasts):
        assert f0.per_customer_margin_gbp == f1.per_customer_margin_gbp
        assert f0.flat_margin_gbp == f1.flat_margin_gbp
        assert f0.per_customer_departure_p == f1.per_customer_departure_p
    assert [f.realised_margin_gbp for f in before.forecasts] != [
        f.realised_margin_gbp for f in after.forecasts
    ]


def test_a_last_month_at_the_cut_is_censored_not_a_departure():
    """The defect: counting every account still on supply at the cut as having left."""
    cut_end = _month_index("2020-12")
    on_at_cut = [_acct(f"S{i}", "resi electricity", "2016-01", "2023-01", 1.0) for i in range(3)]
    by_cy, by_seg, _ = _fit_hazards(on_at_cut, cut_end)
    assert by_seg["resi electricity"] == 0.0
    left = on_at_cut + [_acct("L", "resi electricity", "2016-01", "2018-06", 1.0)]
    _, by_seg_left, _ = _fit_hazards(left, cut_end)
    assert by_seg_left["resi electricity"] > 0.0


def test_a_trailing_contract_year_with_no_exit_is_folded_not_read_as_nil():
    cut_end = _month_index("2020-12")
    book = [
        _acct("X1", "resi dual", "2016-01", "2016-08", 1.0),  # exits in contract year 0
        _acct("X2", "resi dual", "2016-01", "2020-12", 1.0),  # censored, reaches year 4
    ]
    by_cy, _, _ = _fit_hazards(book, cut_end)
    assert list(by_cy) == [0]
    assert by_cy[0] > 0.0


def test_the_graded_population_is_the_book_on_supply_at_the_cut():
    bt = run_backtest(_book(), _month_index("2025-06"))
    assert {f.account_id for f in bt.forecasts} == {"A1", "A2", "A3", "A5", "B1", "B2"}
    assert bt.accounts_excluded == {
        "joined after the cut (no fit history)": 1,
        "left before the cut": 2,
    }
    departed = {f.account_id for f in bt.forecasts if f.departed}
    assert departed == {"A3", "A5", "B2"}


def test_both_credibility_branches_are_reachable_and_pooling_equals_flat():
    """A spread segment shrinks partway; a segment with no between-account spread pools fully,
    and then the per-customer margin IS the flat margin — said in the limitations."""
    spread = run_backtest(_book(), _month_index("2025-06"))
    weights = {f.credibility_weight for f in spread.forecasts}
    assert any(0.0 < w < 1.0 for w in weights)
    same = [_acct(f"P{i}", "resi gas", "2016-01", "2025-06", lambda m: 9.0 + (m % 6)) for i in range(4)]
    pooled = run_backtest(same, _month_index("2025-06"))
    assert pooled.shrinkage_k_by_segment["resi gas"] is None
    assert all(f.credibility_weight == 0.0 for f in pooled.forecasts)
    assert all(
        f.per_customer_margin_gbp == pytest.approx(f.flat_margin_gbp) for f in pooled.forecasts
    )
    assert any("resi gas" in lim for lim in pooled.limitations)


def test_every_verdict_of_the_paired_comparison_is_reachable():
    """The rare branches are asserted reachable before anything leans on them."""
    verdicts = {
        _paired("m", [1.0, 1.1, 0.9, 1.0], [2.0, 2.1, 1.9, 2.0]).verdict,
        _paired("m", [2.0, 2.1, 1.9, 2.0], [1.0, 1.1, 0.9, 1.0]).verdict,
        _paired("m", [1.0, 2.0, 1.0, 2.0], [2.0, 1.0, 2.0, 1.0]).verdict,
        _paired("m", [1.0], [2.0]).verdict,
    }
    assert "per-customer better" in verdicts and "flat better" in verdicts
    assert sum(v.startswith("cannot tell") for v in verdicts) == 2


def test_a_cut_with_no_held_back_months_is_refused_with_its_reason():
    with pytest.raises(ValueError, match="no held-back months"):
        run_backtest(_book(), _month_index("2025-06"), cut_year=2025)


@pytest.fixture(scope="module")
def tracked_run(tmp_path_factory) -> Path:
    """The tracked run as a plain file; the committed form is gzipped (`tools.run_output_store`)
    and `company/` reads paths, so a gz-only checkout is decompressed to scratch here."""
    return as_plain_file(TRACKED_RUN, tmp_path_factory.mktemp("run"))


@pytest.mark.skipif(resolve_run_output(TRACKED_RUN) is None,
                    reason="no run output in this checkout")
def test_the_backtest_runs_on_a_real_book_and_carries_its_limitation(tracked_run):
    """Keyed to properties, not to today's verdict: the verdict is the finding, and it moves
    with the run."""
    accounts, book_end = load_book(tracked_run)
    bt = run_backtest(accounts, book_end)
    assert bt.cut_year == DEFAULT_CUT_YEAR
    assert bt.accounts_graded > 0
    assert LIMITATION_DEPARTURE_CAUSE in bt.limitations
    for comparison in (bt.margin_error, bt.departure_brier):
        assert comparison.n == bt.accounts_graded
        assert comparison.interval_95 is not None
    # What the grading counts as realised is exactly the ledger's held-back margin.
    cut_end = _month_index(f"{DEFAULT_CUT_YEAR}-12")
    graded = {f.account_id for f in bt.forecasts}
    ledger = sum(
        v for a in accounts if a.account_id in graded for m, v in a.monthly_net_gbp.items() if m > cut_end
    )
    assert bt.aggregate["realised_margin_gbp"] == pytest.approx(ledger)
    assert backtest_run_output(tracked_run).accounts_graded == bt.accounts_graded


def _reversing_pair():
    """Two accounts that swap places in 2021-22 and never leave, so every hazard is nil and a
    forecast is its monthly rate times the horizon."""
    crisis = (_month_index("2021-01"), _month_index("2022-12"))

    def path(early, during):
        return lambda m: (during if crisis[0] <= m <= crisis[1] else early) + (m % 2)

    return [
        _acct("R1", "resi electricity", "2016-01", "2025-06", path(10.0, 100.0)),
        _acct("R2", "resi electricity", "2016-01", "2025-06", path(30.0, -40.0)),
    ]


def test_the_margin_deviation_is_read_only_from_its_own_window():
    """The defect: a deviation window that still reads the crisis years tests nothing.

    Fitted through 2022, R1 sits above its segment. With the deviation taken from 2016-2020,
    R2 does, and the two forecasts still average to the flat rule's level, because only the
    deviation moved and the level is the one fitted through the cut.
    """
    book = _reversing_pair()
    end = max(a.last_month for a in book)
    shipped = {f.account_id: f for f in run_backtest(book, end, 2022).forecasts}
    early = run_backtest(book, end, 2022, margin_fit_end_year=2020)
    by_id = {f.account_id: f for f in early.forecasts}
    assert shipped["R1"].per_customer_margin_gbp > shipped["R2"].per_customer_margin_gbp
    assert by_id["R2"].per_customer_margin_gbp > by_id["R1"].per_customer_margin_gbp
    assert by_id["R1"].per_customer_margin_gbp + by_id["R2"].per_customer_margin_gbp == (
        pytest.approx(2 * by_id["R1"].flat_margin_gbp))
    assert early.margin_deviation_fit_months == ("2016-01", "2020-12")


def test_the_deviation_window_at_the_cut_is_the_rule_as_first_shipped():
    book = _book()
    end = max(a.last_month for a in book)
    default, explicit = run_backtest(book, end, 2020), run_backtest(book, end, 2020, 2020)
    assert default.forecasts == explicit.forecasts


def test_a_deviation_window_past_the_cut_is_refused_with_its_reason():
    book = _book()
    with pytest.raises(ValueError, match="after the cut"):
        run_backtest(book, max(a.last_month for a in book), 2020, margin_fit_end_year=2021)


def test_an_account_with_no_month_in_the_deviation_window_takes_its_segment():
    book = _reversing_pair() + [
        _acct("R3", "resi electricity", "2021-06", "2025-06", lambda m: 70.0 + (m % 2))]
    end = max(a.last_month for a in book)
    late = {f.account_id: f for f in run_backtest(book, end, 2022, 2020).forecasts}
    assert late["R3"].credibility_weight == 0.0
    assert late["R1"].credibility_weight > 0.0


def _gas(**at):
    """A flat wholesale record from 2016 with the named months set: `_gas(y2018_09=25.0)`."""
    series = {f"{y}-{m:02d}": 10.0 for y in range(2016, 2026) for m in range(1, 13)}
    series.update({k[1:].replace("_", "-"): v for k, v in at.items()})
    return series


def test_the_regime_boundary_is_the_first_all_time_high_on_or_after_the_anchor():
    """A high set BEFORE the anchor is the bar, not the boundary; a month that only beats the
    post-anchor months is not an all-time high; the cut never reads past itself."""
    gas = _gas(y2018_09=25.0, y2019_01=19.0, y2021_01=19.5, y2021_06=27.5)
    assert regime_boundary_month(gas, _month_index("2022-12")) == _month_index("2021-06")
    assert regime_boundary_month(gas, _month_index("2021-05")) is None
    with pytest.raises(ValueError, match="needs a record before the anchor"):
        regime_boundary_month({"2019-06": 1.0, "2020-01": 2.0}, _month_index("2022-12"))


def test_a_read_window_ends_the_month_before_the_boundary_and_both_branches_are_reachable():
    """Read at 2021-01 it is exactly the chosen 2016-2020 window; with no high by the cut it is
    exactly the rule as shipped. The two sources together are refused."""
    book = _reversing_pair()
    end = max(a.last_month for a in book)
    read = run_backtest(book, end, 2022, wholesale_gas_by_month=_gas(y2021_01=99.0))
    chosen = run_backtest(book, end, 2022, margin_fit_end_year=2020)
    assert read.forecasts == chosen.forecasts
    assert read.margin_deviation_fit_months == ("2016-01", "2020-12")
    assert "2021-01" in read.margin_deviation_window_reason
    unread = run_backtest(book, end, 2022, wholesale_gas_by_month=_gas(y2023_03=99.0))
    assert unread.forecasts == run_backtest(book, end, 2022).forecasts
    assert unread.margin_deviation_fit_months == ("2016-01", "2022-12")
    assert read.forecasts != unread.forecasts
    with pytest.raises(ValueError, match="give one"):
        run_backtest(book, end, 2022, 2020, wholesale_gas_by_month=_gas())


def _movers_book():
    """One stayer; a move and a switch on each side of the cut; a switch before a later move."""
    return [
        _acct("S1", "resi electricity", "2016-01", "2025-06", 10.0),
        _acct("M1", "resi electricity", "2016-01", "2019-03", 12.0),
        _acct("W1", "resi electricity", "2016-01", "2019-07", 11.0),
        _acct("W2", "resi electricity", "2016-01", "2018-05", 13.0),
        _acct("M2", "resi electricity", "2017-01", "2022-04", 14.0),
        _acct("W3", "resi electricity", "2017-01", "2023-02", 15.0),
    ]


_MOVE_REGISTER = {"home_move_outs": [
    {"household": "M1", "move_date": "2019-03-17", "journey_state": "content", "catchable": False},
    {"household": "W2", "move_date": "2020-02-10"},
    {"household": "M2", "move_date": "2022-05-01"},  # supply ends the day before: April
]}


def test_departures_split_by_cause_and_both_causes_are_reachable_in_both_windows():
    """The defect: a split that files every departure under one cause. W2 left by switching
    in 2018 and has a 2020 move date; only the month supply actually ended can make it a move."""
    book = _movers_book()
    bt = run_backtest(book, _month_index("2025-06"),
                      move_out_month_by_account=move_outs_from_run_output(_MOVE_REGISTER))
    assert bt.departures_by_cause == {
        "fit": {"switch": 2, "move": 1}, "held_back": {"switch": 1, "move": 1}}
    assert LIMITATION_DEPARTURE_CAUSE not in bt.limitations


def test_the_switch_hazard_censors_a_move_and_the_forecast_does_not_move():
    """A move is at risk to its date and is not a switch. Survival stays all-cause, because
    margin stops however the account leaves."""
    book = _movers_book()
    end = _month_index("2025-06")
    plain = run_backtest(book, end)
    split = run_backtest(book, end, move_out_month_by_account=move_outs_from_run_output(_MOVE_REGISTER))
    m1_year = (_month_index("2019-03") - _month_index("2016-01")) // 12
    assert split.switch_hazard_by_contract_year[m1_year] < plain.hazard_by_contract_year[m1_year]
    assert split.switch_hazard_by_contract_year == _fit_hazards(
        book, _month_index("2020-12"), frozenset({"M1", "M2"}))[0]
    assert [f.per_customer_departure_p for f in split.forecasts] == [
        f.per_customer_departure_p for f in plain.forecasts]


def test_no_register_is_none_with_its_reason_and_an_empty_one_is_zero_moves():
    """The defect: "the world has no moves" read as "nobody moved"."""
    assert move_outs_from_run_output({}) is None
    assert move_outs_from_run_output({"home_move_outs": []}) == {}
    book, end = _movers_book(), _month_index("2025-06")
    absent = run_backtest(book, end)
    assert absent.departures_by_cause is None and absent.switch_hazard_by_contract_year is None
    assert absent.error_by_outcome is None
    assert LIMITATION_NO_MOVE_REGISTER in absent.limitations
    empty = run_backtest(book, end, move_out_month_by_account={})
    assert empty.departures_by_cause["fit"]["move"] == 0
    assert empty.switch_hazard_by_contract_year == absent.hazard_by_contract_year
    assert LIMITATION_NO_MOVE_REGISTER not in empty.limitations


def test_every_held_back_outcome_is_reachable_and_each_is_graded_on_its_own_accounts():
    """The defect: a split whose mover leg is never taken grades the book as if moves were
    switches. W4 switched in 2023 with a 2024 move date: only the month supply ended decides."""
    book = _movers_book() + [_acct("W4", "resi electricity", "2016-01", "2023-08", 16.0)]
    register = {"home_move_outs": [*_MOVE_REGISTER["home_move_outs"],
                                   {"household": "W4", "move_date": "2024-03-01"}]}
    bt = run_backtest(book, _month_index("2025-06"),
                      move_out_month_by_account=move_outs_from_run_output(register))
    grades = bt.error_by_outcome
    assert grades["stayer"].accounts and grades["switcher"].accounts and grades["mover"].accounts
    assert {o: grades[o].accounts for o in HELD_BACK_OUTCOMES} == {
        "stayer": 1, "switcher": 2, "mover": 1}
    assert sum(g.accounts for g in grades.values()) == bt.accounts_graded
    f = {x.account_id: x for x in bt.forecasts}
    m2, s1 = f["M2"], f["S1"]
    assert grades["mover"].margin_error.per_customer == abs(
        m2.per_customer_margin_gbp - m2.realised_margin_gbp)
    assert grades["stayer"].ranking_against_stayers is None
    mover_rank = grades["mover"].ranking_against_stayers
    assert (mover_rank.departers, mover_rank.stayers) == (1, 1)
    assert mover_rank.verdict.startswith("cannot tell") and s1.departed is False
    assert grades["mover"].margin_bias["flat"][0] == m2.flat_margin_gbp - m2.realised_margin_gbp
    assert grades["switcher"].margin_error.interval_95 is not None


def test_the_run_output_door_passes_the_register_through(tracked_run):
    """The defect: the split built and the path from a run's report never handing it over."""
    import json
    import tempfile
    run = json.loads(tracked_run.read_text())
    accounts, _ = load_book(tracked_run)
    leaver = next(a for a in accounts if a.last_month < max(x.last_month for x in accounts))
    ym = leaver.last_month + 1
    run["home_move_outs"] = [{"household": leaver.account_id,
                              "move_date": f"{ym // 12:04d}-{ym % 12 + 1:02d}-01"}]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(run, fh)
    bt = backtest_run_output(fh.name)
    Path(fh.name).unlink()
    assert sum(w["move"] for w in bt.departures_by_cause.values()) == 1


def _fc(aid, pc, fl, departed):
    return AccountForecast(aid, "resi dual", 60, 0.0, 0.0, 0.0, 0.0, pc, fl, departed)


def test_the_ranking_is_a_hand_count_and_does_not_read_the_level():
    """The defect slice 5 shipped: a departure score inside one outcome that grades only the
    level. Adding a constant to every p must leave the AUC where it is and move only the
    calibration; ties count a half."""
    leavers = [_fc("D1", 0.6, 0.5, True), _fc("D2", 0.4, 0.5, True), _fc("D3", 0.7, 0.2, True)]
    stayers = [_fc("S1", 0.4, 0.5, False), _fc("S2", 0.3, 0.6, False)]
    r = _ranking(leavers, stayers)
    # per-customer: D1 beats both, D2 ties S1 and beats S2, D3 beats both -> 5.5 of 6.
    assert r.per_customer[0] == pytest.approx(5.5 / 6)
    # flat: D1 ties S1 and loses to S2, D2 likewise, D3 loses to both -> 1 of 6.
    assert r.flat[0] == pytest.approx(1 / 6)
    shifted = _ranking(*[[_fc(f.account_id, f.per_customer_departure_p + 0.2,
                              f.flat_departure_p + 0.2, f.departed) for f in g]
                         for g in (leavers, stayers)])
    assert shifted.per_customer[0] == pytest.approx(r.per_customer[0])
    assert shifted.difference[0] == pytest.approx(r.difference[0])


def test_every_ranking_verdict_is_reachable():
    """Both wins, a straddle, and too few to bound -- asserted over the whole partition."""
    def book(pc_gap, fl_gap, noise):
        leave = [_fc(f"D{i}", 0.5 + pc_gap + noise * (i % 3), 0.5 + fl_gap + noise * (i % 2), True)
                 for i in range(12)]
        stay = [_fc(f"S{i}", 0.5 + noise * (i % 4), 0.5 + noise * (i % 5), False) for i in range(12)]
        return leave, stay
    verdicts = {
        _ranking(*book(0.3, 0.0, 0.01)).verdict,
        _ranking(*book(0.0, 0.3, 0.01)).verdict,
        _ranking(*book(0.0, 0.0, 0.1)).verdict,
        _ranking(*[g[:1] for g in book(0.3, 0.0, 0.01)]).verdict,
    }
    assert "per-customer ranks better" in verdicts and "flat ranks better" in verdicts
    assert sum(v.startswith("cannot tell") for v in verdicts) == 2


def _seg_fc(aid, segment, pc, fl, departed):
    return AccountForecast(aid, segment, 60, 0.0, 0.0, 0.0, 0.0, pc, fl, departed)


def test_a_key_that_only_reorders_segments_clears_flat_on_the_whole_book_and_not_within():
    """The finding's control (WORKER_FINDING_THE_SWITCH_KEYS_WHOLE_BOOK_GAIN_..._2026-10-19): two
    segments, flat's order the reverse of their departure rates, and a key that is a constant
    multiplier of flat within each segment. The key knows nothing about any one customer, so the
    within-segment difference is 0 while the whole-book difference is above 0.
    Mutation `within-pairs-across-segments` (group every account into one segment in
    `_ranking_within_segment`) makes the within term equal the whole book's and reds this."""
    quiet = [_seg_fc(f"Q{i}", "resi gas", 0.30 * 0.3, 0.30, i < 2) for i in range(12)]
    leaky = [_seg_fc(f"L{i}", "resi electricity", 0.10 * 4.0, 0.10, i < 8) for i in range(12)]
    book = quiet + leaky
    leavers, stayers = [f for f in book if f.departed], [f for f in book if not f.departed]
    whole = _ranking(leavers, stayers)
    within = _ranking_within_segment(leavers, stayers)
    assert whole.flat[0] < 0.5 < whole.per_customer[0]
    assert whole.difference[0] > 0
    assert within.per_customer[0] == within.flat[0] == 0.5
    assert within.difference[0] == 0.0
    assert within.verdict.startswith("cannot tell")
    assert within.pairs == 2 * 10 + 8 * 4 and within.pairs_excluded == 0


def test_one_segment_makes_the_within_term_the_whole_book_and_a_thin_segment_is_counted_out():
    """With one segment the stratified DeLong must be the whole-book DeLong exactly (the weights
    and variances are not re-derived wrongly), and a segment under two departers is excluded with
    its pairs counted -- asserting the exclusion branch can be taken before what it does."""
    leave = [_seg_fc(f"D{i}", "resi dual", 0.5 + 0.02 * (i % 5), 0.5 + 0.01 * (i % 3), True)
             for i in range(9)]
    stay = [_seg_fc(f"S{i}", "resi dual", 0.48 + 0.015 * (i % 7), 0.5 + 0.01 * (i % 4), False)
            for i in range(14)]
    whole, within = _ranking(leave, stay), _ranking_within_segment(leave, stay)
    for attr in ("per_customer", "flat", "difference"):
        assert getattr(within, attr)[0] == pytest.approx(getattr(whole, attr)[0])
        assert getattr(within, attr)[1] == pytest.approx(getattr(whole, attr)[1])
    assert within.verdict == whole.verdict
    thin = [_seg_fc("T0", "sme electricity", 0.9, 0.2, True),
            _seg_fc("T1", "sme electricity", 0.1, 0.2, False),
            _seg_fc("T2", "sme electricity", 0.1, 0.2, False)]
    split = _ranking_within_segment(leave + thin[:1], stay + thin[1:])
    assert split.segments_excluded.keys() == {"sme electricity"}
    assert split.pairs_excluded == 1 * 2 and split.pairs == 9 * 14
    assert split.difference[0] == pytest.approx(whole.difference[0])
    empty = _ranking_within_segment(thin[:1], thin[1:])
    assert empty.pairs == 0 and empty.verdict.startswith("cannot tell: no segment")


def test_the_backtest_reports_the_within_segment_term_beside_the_whole_book():
    bt = run_backtest(_book(), _month_index("2025-06"))
    w, r = bt.departure_ranking_within_segment, bt.departure_ranking
    assert w is not None and r is not None
    assert w.pairs + w.pairs_excluded <= r.departers * r.stayers


def test_calibration_in_the_large_is_mean_p_minus_the_realised_rate():
    bt = run_backtest(_book(), _month_index("2025-06"))
    rate = sum(f.departed for f in bt.forecasts) / bt.accounts_graded
    for rule, attr in (("per_customer", "per_customer_departure_p"), ("flat", "flat_departure_p")):
        mean_p = sum(getattr(f, attr) for f in bt.forecasts) / bt.accounts_graded
        assert bt.departure_calibration[rule][0] == pytest.approx(mean_p - rate)
        assert bt.departure_calibration[rule][1] is not None
    assert bt.departure_ranking.departers + bt.departure_ranking.stayers == bt.accounts_graded


def test_a_left_truncated_hazard_window_drops_early_exits_and_keeps_tenure():
    """The defect: a recency window that still counts the early years' exits, or that restarts
    every account's tenure at the window's start."""
    cut_end = _month_index("2020-12")
    book = [
        _acct("E1", "resi dual", "2016-01", "2016-06", 1.0),  # exits before the window
        _acct("L1", "resi dual", "2016-01", "2020-06", 1.0),  # exits inside it, contract year 4
        _acct("C1", "resi dual", "2016-01", "2023-01", 1.0),
    ]
    whole, _, _ = _fit_hazards(book, cut_end)
    recent, _, _ = _fit_hazards(book, cut_end, fit_start=_month_index("2020-01"))
    assert whole[0] > 0.0
    assert list(recent) == [4] and recent[4] == pytest.approx(1 / (6 + 12))
    assert _hazard_at(recent, 0) == recent[4]
    with pytest.raises(ValueError, match="needs months at risk"):
        _fit_hazards(book[:1], cut_end, fit_start=_month_index("2020-01"))


def test_the_hazard_window_moves_only_the_departure_and_is_refused_past_the_cut():
    book = _book()
    end = _month_index("2025-06")
    default, from_start = run_backtest(book, end), run_backtest(book, end, hazard_fit_from_year=2016)
    assert default.forecasts == from_start.forecasts
    recent = run_backtest(book, end, hazard_fit_from_year=2019)
    assert recent.hazard_fit_months == ("2019-01", "2020-12")
    # The margin forecast is survival-weighted, so it moves with the hazard; its fit does not.
    assert [f.credibility_weight for f in recent.forecasts] == [
        f.credibility_weight for f in default.forecasts]
    assert [f.flat_departure_p for f in recent.forecasts] != [f.flat_departure_p for f in default.forecasts]
    with pytest.raises(ValueError, match="after the cut"):
        run_backtest(book, end, hazard_fit_from_year=2021)


def test_the_calendar_year_record_adds_up_to_the_book_and_splits_by_cause():
    book, end = _movers_book(), _month_index("2025-06")
    bt = run_backtest(book, end, move_out_month_by_account=move_outs_from_run_output(_MOVE_REGISTER))
    rows = bt.departures_by_calendar_year
    assert sum(r["months_at_risk"] for r in rows.values()) == sum(len(a.monthly_net_gbp) for a in book)
    assert sum(r["departures"] for r in rows.values()) == sum(a.last_month < end for a in book)
    assert all(r["switch"] + r["move"] == r["departures"] for r in rows.values())
    assert rows[2019] == {"months_at_risk": 12 + 3 + 7 + 12 + 12, "departures": 2, "switch": 1, "move": 1}
    assert "switch" not in run_backtest(book, end).departures_by_calendar_year[2019]


def test_the_level_split_by_cause_sums_to_the_flat_p_and_each_cause_reads_its_own_exits():
    """The defect: a cause split that re-fits the level instead of dividing it, or a move hazard
    that counts switches. In the fit window M1 moved and W1, W2 switched over 267 months at risk,
    so every account's switch incidence is exactly twice its move incidence. W4 makes the held-back
    switchers outnumber the movers, so a split that swaps the realised causes cannot pass."""
    book = _movers_book() + [_acct("W4", "resi electricity", "2016-01", "2023-08", 16.0)]
    register = {"home_move_outs": [*_MOVE_REGISTER["home_move_outs"],
                                   {"household": "W4", "move_date": "2024-03-01"}]}
    end = _month_index("2025-06")
    bt = run_backtest(book, end, move_out_month_by_account=move_outs_from_run_output(register))
    inc, cal = bt.departure_incidence_by_cause, bt.departure_calibration_by_cause
    assert inc["switch"][0] > 0.0 and inc["move"][0] > 0.0
    assert inc["switch"][0] == pytest.approx(2 * inc["move"][0])
    mean_flat_p = sum(f.flat_departure_p for f in bt.forecasts) / bt.accounts_graded
    assert inc["switch"][0] + inc["move"][0] == pytest.approx(mean_flat_p)
    grades = bt.error_by_outcome
    assert inc["switch"][1] == grades["switcher"].accounts / bt.accounts_graded
    assert inc["move"][1] == grades["mover"].accounts / bt.accounts_graded
    for cause in ("switch", "move"):
        assert cal[cause][0] == pytest.approx(inc[cause][0] - inc[cause][1])
    regime = [lim for lim in bt.limitations if lim.startswith(LIMITATION_SWITCH_LEVEL_IS_THE_REGIME)]
    assert regime == [LIMITATION_SWITCH_LEVEL_IS_THE_REGIME + move_term_clause(cal["move"])]
    absent = run_backtest(book, end)
    assert absent.departure_incidence_by_cause is None
    assert absent.departure_calibration_by_cause is None
    assert not any(LIMITATION_SWITCH_LEVEL_IS_THE_REGIME in lim for lim in absent.limitations)


def test_the_move_clause_says_held_only_when_this_books_interval_holds_zero():
    """DEFECT (Expert Hour F5, c43e7d34dc): the caveat said the move term held while that book's
    move miss was -0.060 [-0.119, -0.001]. Every branch is reachable first, then the boundary."""
    held = move_term_clause((-0.01, (-0.05, 0.03)))
    missed = move_term_clause((-0.060, (-0.119, -0.001)))
    untold = move_term_clause((float("nan"), None))
    assert "held across the cut" in held and "did not hold" not in held
    assert "did not hold" in missed and "-0.060 [-0.119, -0.001]" in missed
    assert "untold" in untold
    assert "did not hold" in move_term_clause((0.06, (0.001, 0.119)))
    assert "held across" in move_term_clause((0.0, (0.0, 0.1)))


def test_an_oldest_contract_year_fitted_on_one_calendar_year_is_named_and_both_branches_reach():
    """The defect: a per-customer level read as tenure when the oldest contract year, which
    holds for all later tenure, was fitted on the cut year alone -- the real book's shape at
    every cut. Opened in January with an exit in 2020, the fifth contract year is 2020 alone.
    Opened in July with the exit in 2019, the fifth year has none and folds into the fourth,
    which spans 2019-07..2020-06, so nothing is named."""
    end = _month_index("2025-06")

    def book(start, exit_at):
        return [
            _acct("J1", "resi dual", start, "2025-06", 10.0),
            _acct("J2", "resi dual", start, "2016-09", 10.0),
            _acct("J3", "resi dual", start, exit_at, 10.0),
            _acct("J4", "resi dual", start, "2023-02", 10.0),
        ]

    jan = run_backtest(book("2016-01", "2020-05"), end)
    named = [m for m in jan.limitations if "oldest contract year" in m]
    assert max(jan.hazard_by_contract_year) == 4
    assert len(named) == 1 and "(4) is fitted on 2020 alone" in named[0]
    july = run_backtest(book("2016-07", "2019-10"), end)
    assert max(july.hazard_by_contract_year) == 3
    assert not [m for m in july.limitations if "oldest contract year" in m]


def test_exit_cells_key_each_month_by_its_calendar_and_contract_year_and_only_exits_leave():
    """The defect: an exit counted in the wrong cell, or the book's edge (or a move) read as
    one, moves the ratio the tenure-against-calendar test reads."""
    end = _month_index("2025-06")
    book = [
        _acct("S", "resi dual", "2016-07", "2018-03", 1.0),  # exits 2018, contract year 1
        _acct("C", "resi dual", "2024-01", "2025-06", 1.0),  # on supply at the edge
        _acct("M", "resi dual", "2024-01", "2024-04", 1.0),  # moved, censored
    ]
    cells = exit_cells(book, end, censored=frozenset({"M"}))
    assert cells[(2016, 0)] == (6, 0)
    assert cells[(2017, 0)] == (6, 0) and cells[(2017, 1)] == (6, 0)
    assert cells[(2018, 1)] == (3, 1)
    assert cells[(2024, 0)] == (12 + 4, 0) and cells[(2025, 1)] == (6, 0)
    assert sum(e for _, e in cells.values()) == 1


def test_a_contract_year_ratio_is_one_when_only_the_calendar_moves_and_departs_when_tenure_does():
    """The defect: a ratio that reads 1 whatever the cells say cannot tell tenure from calendar
    time, which is the question it exists for. Both branches are asserted reachable: the
    calendar-only book reads 1 at every contract year, and doubling year 0's exits within the
    same calendar years moves year 0 above 1 with an interval that excludes it."""
    calendar_only = {(2017, 0): (1000, 20), (2017, 1): (500, 10),
                     (2018, 0): (1000, 5), (2018, 1): (2000, 10)}
    flat = standardised_ratios(calendar_only, calendar_only, "calendar_year", "contract_year")
    assert [r.key for r in flat] == [0, 1]
    assert all(abs(r.ratio - 1.0) < 1e-12 for r in flat)
    assert all(r.interval_95[0] < 1.0 < r.interval_95[1] for r in flat)

    tenure = {(2017, 0): (1000, 60), (2017, 1): (1000, 20),
              (2018, 0): (1000, 60), (2018, 1): (1000, 20)}
    first, second = standardised_ratios(tenure, tenure, "calendar_year", "contract_year")
    assert first.ratio == pytest.approx(1.5) and first.interval_95[0] > 1.0
    assert second.ratio == pytest.approx(0.5) and second.interval_95[1] < 1.0
    years = standardised_ratios(tenure, tenure, "contract_year", "calendar_year")
    assert all(abs(r.ratio - 1.0) < 1e-12 for r in years)


def test_a_subject_is_graded_only_in_years_its_reference_saw_and_pools_to_one_ratio():
    """The defect: a subject year the reference never observed given an expectation of zero (a
    ratio of infinity) or silently pooled. Such a year is left out, and that branch is taken."""
    reference = {(2018, 0): (1000, 10), (2019, 0): (1000, 20)}
    subject = {(2017, 5): (400, 9), (2018, 2): (100, 2), (2019, 3): (100, 1)}
    by_year = standardised_ratios(subject, reference, "calendar_year", "calendar_year")
    assert [r.key for r in by_year] == [2018, 2019]  # 2017 is not graded
    whole = pooled_ratio(by_year)
    assert (whole.observed, whole.expected) == (3, pytest.approx(3.0))
    assert whole.ratio == pytest.approx(1.0)
    with pytest.raises(ValueError, match="an axis must be one of"):
        standardised_ratios(subject, reference, "tenure", "calendar_year")


def test_the_term_end_month_is_the_first_of_each_contract_year_after_the_first():
    """The defect: a phase key that marks year 0's opening month, or the month after the
    anniversary, puts the term-end spike where no term ends. Both phases are reachable."""
    assert [term_phase(t) for t in (0, 1, 11, 12, 13, 23, 24, 36)] == [0, 0, 0, 1, 0, 0, 1, 1]


def _anniversary_book(leave_at):
    """Twenty accounts from 2016-01; ten leave in `leave_at`, ten stay to 2021-03."""
    return ([_acct(f"L{i}", "resi electricity", "2016-01", leave_at, 1.0) for i in range(10)]
            + [_acct(f"S{i}", "resi electricity", "2016-01", "2021-03", 1.0) for i in range(10)])


def test_term_phase_ratios_find_an_anniversary_spike_and_move_exits_without_adding_any():
    """The defect: a phase ratio that reads above one whatever the book says, or that changes
    the number of exits it expects. Exits at an anniversary read a term-end ratio above one
    with an interval that excludes it; exits mid-term read it at zero; the expected-weighted
    ratios sum back to the book's own exits either way. No exit anywhere is refused."""
    fit_end = _month_index("2019-12")
    for leave_at, spiked in (("2017-01", True), ("2017-07", False)):
        r = term_phase_ratios(_anniversary_book(leave_at), fit_end)
        assert sum(x.observed for x in r.values()) == 10
        assert sum(x.expected for x in r.values()) == pytest.approx(10.0)
        if spiked:
            assert r[1].interval_95[0] > 1.0 and r[0].ratio < 1.0
        else:
            assert r[1].ratio == 0.0 and r[0].ratio > 1.0
    with pytest.raises(ValueError, match="needs both phases at risk"):
        term_phase_ratios(_anniversary_book("2021-03"), fit_end)


def test_the_term_end_key_raises_p_only_for_an_account_whose_term_ends_in_the_horizon():
    """The defect: a tenure key that reaches the per-customer p without moving it, or moves the
    flat rule too. Over a three-month horizon the account whose anniversary falls in it is given
    the higher per-customer p; the flat p is the same for both; the default key is unchanged."""
    book = _anniversary_book("2017-01") + [
        _acct("X", "resi electricity", "2016-02", "2021-03", 1.0),  # term ends 2021-02
        _acct("Y", "resi electricity", "2016-06", "2021-03", 1.0),  # term ends 2021-06
    ]
    end = _month_index("2021-03")
    bt = run_backtest(book, end, 2020, tenure_key="term_end")
    by = {f.account_id: f for f in bt.forecasts}
    assert by["X"].per_customer_departure_p > by["Y"].per_customer_departure_p
    assert by["X"].flat_departure_p == by["Y"].flat_departure_p
    assert bt.tenure_key == "term_end" and set(bt.term_phase_ratio) == {0, 1}
    default = run_backtest(book, end, 2020)
    assert default.tenure_key == "contract_year" and default.term_phase_ratio is None
    with pytest.raises(ValueError, match="tenure_key must be one of"):
        run_backtest(book, end, 2020, tenure_key="calendar_year")


def test_the_supplier_view_is_read_from_the_companys_terms_and_bills_and_every_level_is_reachable():
    """The defect: a view that never marks a month fixed, never carries a channel, or never lets
    months on default pass the band edge, so the rare levels the hazard keys on cannot be taken.
    One book reaches all of them, and a fixed month restarts the count."""
    run = {
        "per_customer_lifetime": {"H1": {"commodity": "electricity", "segment": "resi"}},
        "years": {"2016": {"per_customer_monthly": {
            "H1": {f"{y}-{m:02d}": {"net_gbp": 1.0} for y in range(2016, 2021) for m in range(1, 13)}}}},
        "account_state_log": [
            {"billing_account": "H1", "tariff_type": "fixed", "term_start": "2016-01-01",
             "term_end": "2017-01-01"},
            {"billing_account": "H1", "tariff_type": "svt", "term_start": "2017-01-01",
             "term_end": "2021-01-01"},
        ],
        "bills": [{"customer_id": "H1", "period_start": "2016-03-01", "payment_channel": "prepayment"},
                  {"customer_id": "H1", "period_start": "2019-06-01",
                   "payment_channel": "standard_credit"}],
    }
    (acct,), _ = book_from_run_output(run)
    v = acct.observed
    assert v[_month_index("2016-12")] == SupplierView("fixed", "prepayment", 0)
    assert v[_month_index("2016-01")].payment == "prepayment"  # known from sign-up
    assert v[_month_index("2017-01")].months_on_default == 1
    assert v[_month_index("2019-12")] == SupplierView("default", "standard_credit", 36)
    levels = {(o, observable_level(o, x)) for x in v.values() for o in OBSERVABLE_PRIORS}
    for obs, (ref, priors) in OBSERVABLE_PRIORS.items():
        assert (obs, ref) in levels or obs == "payment"
    assert {("tariff", "fixed"), ("payment", "prepayment"), ("payment", "standard_credit"),
            ("months_on_default", "36_plus"), ("months_on_default", "under_36")} <= levels
    (bare,), _ = book_from_run_output({k: run[k] for k in ("per_customer_lifetime", "years")})
    assert bare.observed == {}


def _viewed(aid, start, end, tariff, payment, leave=False):
    lo, hi = _month_index(start), _month_index(end)
    return AccountHistory(aid, "resi electricity", {m: 1.0 for m in range(lo, hi + 1)},
                          {m: SupplierView(tariff, payment, 0 if tariff == "fixed" else m - lo + 1)
                           for m in range(lo, hi + 1)})


def _observed_book():
    """Six of ten prepayment accounts leave in the fit window, two of ten direct-debit ones, all
    past 36 months on the default."""
    return ([_viewed(f"P{i}", "2016-01", "2019-06" if i < 6 else "2021-03", "default",
                     "prepayment") for i in range(10)]
            + [_viewed(f"D{i}", "2016-01", "2019-06" if i < 2 else "2021-03", "default",
                       "direct_debit") for i in range(10)])


def test_a_multiplier_is_shrunk_from_the_book_toward_its_prior_by_a_weight_read_from_the_range():
    """The defect: a multiplier that is the prior whatever the book says, or the book whatever
    the evidence weighs. Prepayment leaving far above direct debit reads a book ratio above one;
    the multiplier lies strictly between it and the 0.55 prior, at n/(n+k) with k from the range."""
    m = observable_multipliers(_observed_book(), _month_index("2019-12"))["payment"]
    pp, dd = m["prepayment"], m["direct_debit"]
    prior, lo, hi = OBSERVABLE_PRIORS["payment"][1]["prepayment"]
    assert dd.multiplier == 1.0 and pp.prior == prior and pp.book_ratio > 1.0
    assert 0.0 < pp.weight < 1.0 and pp.weight == pytest.approx(pp.expected / (pp.expected + pp.k))
    assert pp.k == pytest.approx(1.0 / (prior * ((math.log(hi) - math.log(lo)) / 3.919928) ** 2),
                                 rel=1e-4)
    assert prior < pp.multiplier < pp.book_ratio
    # An exit is read at the level the account held when it left, not when it joined.
    band = observable_multipliers(_observed_book(), _month_index("2019-12"))["months_on_default"]
    assert band["36_plus"].observed == 8 and band["under_36"].observed == 0


def test_the_observables_key_moves_only_the_per_customer_p_and_is_refused_without_a_view():
    """The defect: a key that reaches the forecast without moving it, moves the flat rule too,
    or adds exits rather than placing them. Two accounts alike but for their channel get
    different per-customer p and one flat p; the default rule is untouched; a book without a
    view and a key given with a tenure key are each refused with their reason."""
    book = _observed_book()
    end = _month_index("2021-03")
    bt = run_backtest(book, end, 2020, observables=True)
    by = {f.account_id: f for f in bt.forecasts}
    assert by["P7"].per_customer_departure_p != by["D5"].per_customer_departure_p
    assert by["P7"].flat_departure_p == by["D5"].flat_departure_p
    assert set(bt.observable_multipliers) == set(OBSERVABLE_PRIORS)
    assert run_backtest(book, end, 2020).observable_multipliers is None
    with pytest.raises(ValueError, match="carries no supplier view"):
        run_backtest(_book(), _month_index("2025-06"), 2020, observables=True)
    with pytest.raises(ValueError, match="observables replace the tenure key"):
        run_backtest(book, end, 2020, tenure_key="term_end", observables=True)


def test_the_view_is_held_at_the_cut_so_months_on_default_do_not_cross_the_band_over_the_horizon():
    """The defect slice 10 shipped: months on default advanced over the horizon, so an account
    crossed into the 36+ band after the fit window was rescaled, and the level fell by 0.04-0.08.
    Two accounts alike at the cut but for 1 and 30 months on the default, both under 36, get one
    per-customer p over a 54-month horizon."""
    book = _observed_book() + [_viewed("J1", "2020-12", "2025-06", "default", "direct_debit"),
                               _viewed("J2", "2018-07", "2025-06", "default", "direct_debit")]
    bt = run_backtest(book, _month_index("2025-06"), 2020, observables=True)
    by = {f.account_id: f for f in bt.forecasts}
    cut = _month_index("2020-12")
    assert [a.observed[cut].months_on_default for a in book[-2:]] == [1, 30]
    assert by["J1"].per_customer_departure_p == pytest.approx(by["J2"].per_customer_departure_p)
    assert by["J1"].per_customer_departure_p != by["J1"].flat_departure_p


def _switch_book():
    """Fit window to 2020-12, held back to 2023-12. Switches leave in both bands in the fit
    window, moves leave past 36 months; held back there are switchers and movers past 36 months,
    switchers under 36, and stayers in both bands."""
    def acct(aid, start, end):
        return _viewed(aid, start, end, "default", "direct_debit")
    book = ([acct(f"W{i}", "2016-01", "2019-06") for i in range(4)]       # switch, 36+
            + [acct(f"U{i}", "2016-01", "2017-06") for i in range(4)]     # switch, under 36
            + [acct(f"M{i}", "2016-01", "2019-09") for i in range(6)]     # move, 36+
            + [acct(f"L{i}", "2016-01", "2022-03") for i in range(6)]     # 36+ at the cut
            + [acct(f"Y{i}", "2018-06", "2022-03" if i < 3 else "2023-12") for i in range(6)]
            + [acct(f"S{i}", "2016-01", "2023-12") for i in range(6)])
    moves = {f"M{i}": _month_index("2019-09") for i in range(6)}
    moves |= {f"L{i}": _month_index("2022-03") for i in range(3, 6)}
    return book, _month_index("2023-12"), moves


def test_the_switch_key_places_switch_exits_by_band_and_leaves_the_move_part_flat():
    """The defect: a key that reaches nothing, reads moves as switches, or is the prior whatever
    the book says. The multiplier counts the fit window's SWITCH exits past 36 months (4, the 6
    moves censored) and lies strictly between the book's ratio and the 0.54 prior; two accounts
    alike but for their band at the cut get different p and one flat p; a book whose every exit
    is a move keys nothing, so per-customer p IS flat p; both outcomes are reachable."""
    book, end, moves = _switch_book()
    bt = run_backtest(book, end, 2020, move_out_month_by_account=moves, switch_on_default=True)
    assert bt.switch_keyed_on_default and set(bt.observable_multipliers) == {"months_on_default"}
    band = bt.observable_multipliers["months_on_default"]["36_plus"]
    prior = OBSERVABLE_PRIORS["months_on_default"][1]["36_plus"][0]
    assert band.observed == 4 and band.book_ratio is not None and band.book_ratio != prior
    assert min(band.book_ratio, prior) < band.multiplier < max(band.book_ratio, prior)
    by = {f.account_id: f for f in bt.forecasts}
    assert by["S0"].flat_departure_p == by["Y4"].flat_departure_p
    assert by["S0"].per_customer_departure_p < by["Y4"].per_customer_departure_p
    assert {"switcher", "mover", "stayer"} <= set(bt.outcome_of.values())
    only_moves = {a.account_id: a.last_month for a in book if a.last_month < end}
    flat_only = run_backtest(book, end, 2020, move_out_month_by_account=only_moves,
                             switch_on_default=True)
    assert all(f.per_customer_departure_p == pytest.approx(f.flat_departure_p)
               for f in flat_only.forecasts)
    with pytest.raises(ValueError, match="without a move-out register"):
        run_backtest(book, end, 2020, switch_on_default=True)
    with pytest.raises(ValueError, match="two per-customer hazards"):
        run_backtest(book, end, 2020, move_out_month_by_account=moves, observables=True,
                     switch_on_default=True)


def test_two_rules_pair_on_one_partition_and_a_rule_against_itself_differs_by_exactly_nothing():
    """The defect: a pairing that drops the covariance, so a rule against itself still earns an
    interval, or that pairs two rules over different accounts. A rule against itself differs by
    0 with a zero-width interval; against the flat rule it reproduces the per-customer-vs-flat
    grade; different cuts are refused."""
    book, end, moves = _switch_book()
    a = run_backtest(book, end, 2020, move_out_month_by_account=moves, switch_on_default=True)
    same = ranking_between(a, a, "switcher")
    assert same.difference == (0.0, (0.0, 0.0)) and same.verdict.startswith("cannot tell")
    flat = dataclasses.replace(a, forecasts=tuple(
        dataclasses.replace(f, per_customer_departure_p=f.flat_departure_p) for f in a.forecasts))
    for outcome in ("switcher", "mover"):
        got = ranking_between(a, flat, outcome)
        want = a.error_by_outcome[outcome].ranking_against_stayers
        assert got.difference[0] == pytest.approx(want.difference[0])
        assert got.difference[1] == pytest.approx(want.difference[1])
    assert ranking_between(a, flat).difference[0] == pytest.approx(a.departure_ranking.difference[0])
    with pytest.raises(ValueError, match="same cut"):
        ranking_between(a, run_backtest(book, end, 2021, move_out_month_by_account=moves))


def test_a_key_rescaled_over_the_cut_averages_the_flat_hazard_there_and_over_the_window_does_not():
    """The defect slice 11 left: the key averaged one over the fit window's months, whose 36+ share
    is far below the cut's, so the cut's accounts were expected to leave less than the flat rule
    says. Over a one-month horizon p IS the month's hazard, so rescaled over the cut each key's
    mean p equals flat p on the cut's accounts; over the window it does not (the control that the
    two populations differ here). An unknown population, or a rescale with no key, is refused."""
    book, _, moves = _switch_book()
    end = _month_index("2021-01")
    for key in ({"observables": True}, {"switch_on_default": True}):
        mean_gap = {}
        for over in RESCALE_POPULATIONS:
            bt = run_backtest(book, end, 2020, move_out_month_by_account=moves, rescale_over=over,
                              **key)
            assert bt.key_rescaled_over == over
            mean_gap[over] = sum(f.per_customer_departure_p - f.flat_departure_p
                                 for f in bt.forecasts) / len(bt.forecasts)
        assert mean_gap["cut"] == pytest.approx(0.0, abs=1e-12)
        assert abs(mean_gap["fit_window"]) > 1e-4
    assert run_backtest(book, end, 2020).key_rescaled_over is None
    with pytest.raises(ValueError, match="rescale_over must be one of"):
        run_backtest(book, end, 2020, observables=True, rescale_over="book")
    with pytest.raises(ValueError, match="none is keyed"):
        run_backtest(book, end, 2020, rescale_over="cut")

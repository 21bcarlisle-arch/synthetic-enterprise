"""The run records writer 1's inputs per ended term, so its lookback can be graded on one book.

The defect: B12 L2 could not grade a6de6f977c's prediction (standing_charge_cost / volume_mwh by
period) because no run output keyed writer 1's per-term margin by account, fuel and term start
(`docs/staging/records/SEAT_RESULT_B12_L2_ON_372BEDA92F_2026-12-01.md`). Red on that code: the run
returned no `term_margin_log`, and `term_ended` returned nothing to say whether it admitted a term.
"""
from __future__ import annotations

import math
from datetime import date, timedelta

import pytest

from company.pricing.renewal_rate_chain import PortfolioMarginBook

WINDOW_END = "2017-12-31"
FIELDS = {"billing_account", "customer_id", "commodity", "term_start", "tariff_type", "net_margin",
          "revenue", "standing_charge_revenue", "standing_charge_cost", "volume_mwh", "admitted",
          "company_forward_price_gbp_per_mwh", "unit_rate_struck_gbp_per_mwh", "struck_by"}


def _end(book, tariff_type, account="A", held=False):
    return book.term_ended(billing_account=account, commodity="electricity",
                           last_settled_day="2024-01-31", net_margin=10.0, revenue=100.0,
                           standing_charge_revenue=0.0, standing_charge_cost=0.0, volume_mwh=1.0,
                           held_on_a_save=held, tariff_type=tariff_type)


def test_term_ended_says_whether_it_admitted_the_term():
    # Both sides in one control: a return pinned to True or to False fails one leg.
    book = PortfolioMarginBook()
    assert [_end(book, "fixed"), _end(book, "svt"), _end(book, "fixed", held=True)] == [
        True, False, False]


@pytest.fixture(scope="module")
def run():
    from simulation.run_phase2b import main as run_phase2b
    return run_phase2b(report_end=WINDOW_END)


def test_every_ended_term_has_one_row_and_both_sides_of_admission_are_reached(run):
    rows = run["term_margin_log"]
    assert rows and all(FIELDS <= set(r) for r in rows)
    assert {r["admitted"] for r in rows} == {True, False}
    keys = [(r["billing_account"], r["commodity"], r["term_start"]) for r in rows]
    assert len(keys) == len(set(keys))


def test_an_admitted_row_carries_the_rate_writer_one_learned(run):
    """An admitted term is a fixed term with unit revenue; its rate is finite off the row alone."""
    admitted = [r for r in run["term_margin_log"] if r["admitted"]]
    for r in admitted:
        unit = r["revenue"] - r["standing_charge_revenue"]
        assert r["tariff_type"] == "fixed" and unit > 0
        assert math.isfinite((r["net_margin"] - r["standing_charge_revenue"]
                              + r["standing_charge_cost"]) / unit)


def test_a_fixed_electricity_row_carries_the_forward_its_strike_was_built_from(run):
    """The losses pair's P1 could not be graded: no book logged the forward behind each strike
    (`docs/staging/records/SEAT_GRADE_THE_COMPANY_PRICES_ELECTRICITY_LOSSES_PAIR_2026-12-02.md`).
    Red on that code: the key was absent from every row."""
    fixed = [r for r in run["term_margin_log"]
             if r["commodity"] == "electricity" and r["tariff_type"] == "fixed"]
    assert fixed and all(r["company_forward_price_gbp_per_mwh"] > 0 for r in fixed)


def test_the_stamped_strike_is_the_forward_s_strike_read_before_the_chain(run):
    """P1 at book level failed on the rate AFTER `decide_renewal`: B12's prior put 161 terms at
    exactly 1.02x their strike (`SEAT_FINDING_P1_AT_BOOK_LEVEL_..._2026-12-02.md`). The property:
    every fixed electricity row not struck at a quote carries `strike_fixed_unit_rate` at its own
    forward. Red with the row reading `unit_rate` after the chain (C1's 2016 first term logs
    116.30, its strike 114.0209), and red on the code before this, where the key was absent.
    Both sides of the quote partition are reached, so a row filter that dropped either is red too.
    """
    from company.pricing.renewal_desk import strike_fixed_unit_rate
    from simulation.policy_costs import get_electricity_network_cost_per_mwh
    from simulation.renewals import (
        CONTRACT_LENGTH_DAYS,
        NOTICE_DAYS,
        published_electricity_policy_cost_over_term,
    )
    from simulation.run_phase2b import _SEGMENT_OF

    fixed = [r for r in run["term_margin_log"]
             if r["commodity"] == "electricity" and r["tariff_type"] == "fixed"]
    struck = [r for r in fixed if r["struck_by"] is None]
    quoted = [r for r in fixed if r["struck_by"] == "first_term_quote"]
    assert struck and quoted and len(struck) + len(quoted) == len(fixed)
    for r in struck:
        start = date.fromisoformat(r["term_start"][:10])
        expected = strike_fixed_unit_rate(
            tariff_type="fixed",
            company_forward_price_gbp_per_mwh=r["company_forward_price_gbp_per_mwh"],
            eac_kwh=3000, term_start=start.isoformat(),
            published_policy_cost_per_mwh=published_electricity_policy_cost_over_term(
                start, CONTRACT_LENGTH_DAYS, start - timedelta(days=NOTICE_DAYS)),
            published_network_cost_per_mwh=get_electricity_network_cost_per_mwh(
                start.isoformat(), _SEGMENT_OF.get(r["customer_id"], "resi")),
            commodity="electricity").unit_rate_gbp_per_mwh
        assert r["unit_rate_struck_gbp_per_mwh"] == pytest.approx(expected, abs=1e-6), r
    assert all(r["unit_rate_struck_gbp_per_mwh"] > 0 for r in quoted)

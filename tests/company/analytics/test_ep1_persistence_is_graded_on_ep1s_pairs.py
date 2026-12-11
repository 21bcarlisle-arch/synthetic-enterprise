"""EP1's held-back ranking carries a persistence baseline and a net-basis target, on EP1's own pairs.

The defect this guards (SEAT_FINDING_EP1_I1_GRADES_A_NET_VALUE_AGAINST_GROSS_MARGIN_AND_HAS_NO_
PERSISTENCE_BASELINE_2026-12-11, G2): a positive I1 was read as EP1 ordering customers, with nothing
to tell that from "past margin persists". A persistence C graded over a different population (every
backtest forecast, say, rather than the accounts EP1 valued) would print a paired difference whose
two halves count different pairs, so the fixture withholds one account from EP1 to make that bite.
"""

from __future__ import annotations

import pytest

import tools.seed_family as sf
from company.analytics import forward_clv as fc
from tests.tools.test_seed_family import _ep1_run


@pytest.fixture(scope="module")
def cells():
    run, cust = _ep1_run(future_bump=7.0)
    report = sf.b11_book(run, cust)
    withheld = {}

    def scores_at(*a):
        s = fc.ep1_scores(*a)
        first, second = sorted(s)[:2]
        withheld["account"] = first
        s.pop(first)
        s[second] = (s[second][0] + 1, s[second][1])  # a legs key, so EP1 != persistence
        return s

    out = fc.ep1_held_back_ranking(
        run["phase2b"]["all_records"], cust, fc.book_from_run_output(report),
        fc.move_outs_from_run_output(report), run["price_differential_pct"], sf.EP1_CUTS,
        scores_at=scores_at)
    return {k: v for k, v in out.items() if "refused" not in v}, withheld["account"]


def test_persistence_is_graded_on_exactly_ep1s_pairs(cells):
    live, withheld = cells
    assert live, "no cut graded: the control cannot fail"
    for cell in live.values():
        assert cell["ep1_unvalued"] >= 1, "nothing withheld: the wrong-population mutation is invisible"
        assert cell["persistence"]["within_pairs"] == cell["within_pairs"]
        assert cell["net_basis_persistence"]["within_pairs"] == cell["net_basis"]["within_pairs"]
        assert set(cell["net_realised"]) == {row[0] for row in cell["accounts"]}
        assert withheld not in cell["net_realised"]


def test_ep1_minus_persistence_can_be_nonzero(cells):
    """The partition first: a persistence that IS EP1's score passes the pairs control at 0."""
    live, _ = cells
    assert any(c["persistence"]["within"][0] != 0 for c in live.values())


def test_the_net_target_is_cost_to_serve_on_the_held_back_records_only():
    cust = [{"customer_id": "C1", "segment": "resi"}]
    rec = [{"customer_id": "C1", "settlement_date": d, "revenue_gbp": 100.0, "margin_gbp": 30.0,
            "net_margin_gbp": n} for d, n in (("2020-06-30", 1000.0), ("2021-01-31", 10.0))]
    net = fc.held_back_net_of_all_costs(rec, cust, 2020)
    assert len(net) == 1 and next(iter(net.values())) < 10.0  # the 2020 record never reaches it

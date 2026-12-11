"""EP1's value ranking (I1) reaches the annual report's held-back section, from the run's own book.

The defect this guards (EP1 Expert Hour F1, 2026-12-10): EP1's L3 claim is about ranking customers
by value, and the published report graded only who LEAVES (departure AUC), so a reader asking "how
well does the value estimate rank customers, by year, with intervals" found no answer anywhere on
the page. The grade lived only in staging.

The expected term is computed through `tools.seed_family.ep1_ranking`, the stamp the six books were
graded with, at ITS backtest key; the report computes it at the default key. They must agree,
because the key touches only the per-customer departure hazard, never the graded population.
"""

from __future__ import annotations

import pytest

import saas.reporting.annual_report as ar
import tools.seed_family as sf
from tests.saas.reporting.test_three_horizon_clv_section import _rendered
from tests.tools.test_seed_family import _ep1_run


@pytest.fixture
def run_and_report(monkeypatch):
    run, cust = _ep1_run(future_bump=7.0)
    monkeypatch.setattr(ar, "every_supplied_customer", lambda: cust)
    return run, cust, sf.b11_book(run, cust)


def test_the_report_grades_the_term_the_six_books_were_stamped_with(run_and_report):
    run, cust, report = run_and_report
    cells = ar._ep1_held_back_ranking(run, report)
    stamp = sf.ep1_ranking(run, cust, cuts=ar.EP1_REPORT_CUTS)
    assert ar.EP1_REPORT_CUTS == sf.EP1_CUTS
    live = [c for c in cells.values() if "refused" not in c]
    assert live, "no cut graded: the fixture cannot tell a right term from an absent one"
    for cut, cell in cells.items():
        assert "refused" in cell or (cell["within"], cell["graded"]) == (
            stamp[cut]["within"], stamp[cut]["graded"])


def test_the_section_prints_each_cuts_term_with_its_n_and_interval(run_and_report):
    run, _, report = run_and_report
    cells = ar._ep1_held_back_ranking(run, report)
    text = ar._section_held_back_grade({**report, "ep1_held_back_ranking": cells})
    assert "Value ranking (EP1, I1)" in text
    for cut, c in cells.items():
        if "refused" in c:
            assert f"| {cut} |" in text and c["refused"] in text
            continue
        w = c["within"]
        assert f"| {c['graded']} | {c['within_pairs']} | {w[0]:+.3f} [{w[1]:+.3f}, {w[2]:+.3f}] |" in text
    assert "ONE run" in text


def test_every_reading_is_reachable_and_a_refusal_names_its_reason():
    """The partition first: a renderer that could only say "cannot tell" passes every other leg."""
    def cell(w):
        return {"graded": 9, "ep1_unvalued": 0, "within": w, "within_pairs": 20,
                "held_back_months": ["2021-01", "2025-06"], "scope": "s"}
    text = "\n".join(ar._ep1_ranking_lines({"2020": cell([0.1, 0.05, 0.15]),
                                            "2022": cell([-0.1, -0.15, -0.05]),
                                            "2023": cell([0.0, -0.05, 0.05])}))
    assert "what they went on to earn" in text and "backwards" in text and "straddles" in text
    assert ar.NOT_AVAILABLE in "\n".join(ar._ep1_ranking_lines(None))
    refused = "\n".join(ar._ep1_ranking_lines({"refused": "the run carries no ledger"}))
    assert "the run carries no ledger" in refused


def test_a_cell_with_unvalued_accounts_prints_them_and_the_p5_scope():
    c = {"graded": 9, "ep1_unvalued": 2, "within": [0.1, 0.05, 0.15], "within_pairs": 20,
         "held_back_months": ["2021-01", "2025-06"], "scope": ar_scope(2)}
    text = "\n".join(ar._ep1_ranking_lines({"2020": c}))
    assert "9 (+2 unvalued)" in text and "not the book" in text


def ar_scope(unvalued: int) -> str:
    from company.analytics.forward_clv import ep1_ranking_scope
    return ep1_ranking_scope(unvalued)


def test_a_run_without_its_price_differential_is_refused_by_name(run_and_report):
    run, _, report = run_and_report
    out = ar._ep1_held_back_ranking({**run, "price_differential_pct": None}, report)
    assert "price_differential_pct" in out["refused"]


def test_every_clv_section_names_its_estimator_and_points_at_the_other():
    """DEFECT (Expert Hour F2): EP1 and the legacy `build_clv` series shared the page unbridged,
    so 2020 read as GBP754 in one section and GBP141.94 in another with no word that they differ.
    Each section is rendered with a value in it, so a section that renders nothing cannot pass."""
    legacy = {"clv_snapshots": {"2020": {"A": 100.0}, "2021": {"A": 120.0}}}
    trajectory = ar._clv_trajectory_section(legacy)
    evolution = ar._section_clv_evolution(legacy)
    ep1 = _rendered()
    for legacy_section in (trajectory, evolution):
        assert "£100" in legacy_section and ar.LEGACY_CLV_IS_NOT_EP1 in legacy_section
    assert ar.EP1_CLV_BRIDGE in ep1 and "CLV Trajectory" in ar.EP1_CLV_BRIDGE
    assert "Three Horizons (EP1)" in ar.LEGACY_CLV_IS_NOT_EP1


def test_the_section_prints_ep1_against_persistence_and_on_its_own_basis(run_and_report):
    """G1/G2 (12-11): both comparators reach the page, cut by cut, with their intervals."""
    run, _, report = run_and_report
    cells = ar._ep1_held_back_ranking(run, report)
    text = ar._section_held_back_grade({**report, "ep1_held_back_ranking": cells})
    assert "Against a baseline, and on EP1's own basis" in text
    for cut, c in cells.items():
        if "refused" not in c:
            assert (f"| {cut} | {ar._ep1_term(c['persistence'])} | {ar._ep1_term(c['net_basis'])} "
                    f"| {ar._ep1_term(c['net_basis_persistence'])} |") in text

"""The company's ledger is billed each month's issued bill, to the pound.

Defect it names: the run posted the FIRST settlement record of each customer-month as that month's
bill -- one half-hour, a median of GBP 0.023 across a decade -- so every absolute amount the company
reads from its own receivable (the renewal price's stock term on money owed) was near zero.
"""
from __future__ import annotations

from collections.abc import Mapping

import pytest

import background.live_payment_triad as triad_module
from simulation.run_phase2b import main as run_phase2b
from tests.simulation.test_a_vacated_home_stands_void_for_its_tenure import (
    _asked_on_the_published_bills,
)

#: Past the first renewals, so some months ARE split between two terms of one leg (19 of 850 at
#: this end, 2026-10-03). Before any renewal the split leg below would pass on an empty case.
REPORT_END = "2017-02-28"


@pytest.fixture(scope="module")
def _billed():
    posted: list[tuple[str, str, float, float]] = []
    real = triad_module.LivePaymentTriad.record_period

    def spy(self, **kw):
        # Keyed by the month BILLED, not the month the bill falls due: a leg's last monthly bill and
        # its closing bill can fall due in one month (9ad5af9a75), and that is two months billed.
        posted.append((kw["customer_id"], kw["bill_month"], float(kw["amount_gbp"]),
                       float(kw.get("credit_gbp") or 0.0)))
        return real(self, **kw)

    mp = pytest.MonkeyPatch()
    mp.setattr(triad_module.LivePaymentTriad, "record_period", spy)
    try:
        result = run_phase2b(report_end=REPORT_END)
        # Built here, on the run's own book: conftest resets the customer book between tests.
        asked, _window = _asked_on_the_published_bills(result)
    finally:
        mp.undo()
    return result, posted, asked


def test_the_ledger_is_billed_the_runs_own_bills_to_the_pound(_billed):
    """The ledger carries, for every leg-month, the whole bill the supplier issued, as the engine
    asks the named payer for it. Not the run's settled revenue: since ec079776de the desk is posted
    the issued bill (billed reads, VAT included), and revenue is true kWh before VAT, a sum no bill
    states. Against revenue this read 10.2% over on origin a3474d71aa, every pound of it that
    definition (median posted/revenue per leg-month 1.050), none of it a duplicated bill.

    The defect it still names: the first half-hour posted as the month (a median GBP 0.023), which
    misses the issued bills' total by almost all of it."""
    result, posted, asked = _billed
    assert posted and sum(asked.values()) > 100.0, "the window billed nothing; this proves nothing"
    on_ledger = sum(a for _, _, a, _ in posted)
    assert on_ledger == pytest.approx(sum(asked.get((c, m), 0.0) for c, m, _, _ in posted), abs=1.0)
    # Every issued bill with something to ask is on the ledger: none dropped, none posted twice.
    assert {k for k, v in asked.items() if v > 0.005} <= {(c, m) for c, m, _, _ in posted}


def test_a_customer_is_billed_once_a_month_even_when_a_renewal_splits_it(_billed):
    result, posted, _asked = _billed
    terms: dict[tuple, set] = {}
    for r in result["all_records"]:
        if isinstance(r, Mapping):
            terms.setdefault((r["customer_id"], r["settlement_date"][:7]), set()).add(
                r.get("term_start"))
    assert any(len(t) > 1 for t in terms.values()), "no month in the window is split by a renewal"
    keys = [(c, m) for c, m, _, _ in posted]
    assert len(keys) == len(set(keys)), [k for k in set(keys) if keys.count(k) > 1][:5]
    # And every settled customer-month is billed: a split month posted once, not dropped.
    assert set(keys) == set(terms)

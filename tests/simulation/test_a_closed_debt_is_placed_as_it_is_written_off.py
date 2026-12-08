"""A closed account's debt is one debt: what is written off is what is placed (EH-M3, 2026-12-08).

The desk writes off a leaver's one balance (`arrears_engine.owed_by_invoice`), and the world places
with the agency what its close leg wrote off. On the published book, 11 of 34 placed accounts
differed: the world capped the close at what each bill still owed, so a level leaver's shortfall,
which sits on no bill, was written off by the company and never placed (434.66 of
OCC-00909e50a521's 518.02). Defect this file exists to catch: the close writing off, and so
placing, less than the one balance the company writes off.
"""
from datetime import date, timedelta

from company.billing.collections_journey import closing_write_off_by_bill
from simulation.arrears_engine import (
    LEG_CLOSE,
    LEVEL_SHORTFALL_KEY,
    balance_settlement_from_outcomes,
)


def _row(cid, period_end, outcome, amount=50.0):
    return {"customer_id": cid, "period_end": period_end, "commodity": "electricity",
            "amount_gbp": amount, "due_date": date.fromisoformat(period_end) + timedelta(days=14),
            "method": "direct_debit", "outcome": outcome, "days_late": 0}


def _leg(cid, outcomes):
    return [_row(cid, f"2020-{m:02d}-28", o) for m, o in enumerate(outcomes, start=1)]


def _level(cid, amount, months=3):
    return {cid: [{"month": f"2020-{m:02d}", "collection_date": f"2020-{m:02d}-19",
                   "amount_gbp": amount} for m in range(1, months + 1)]}


#: HELD: the open bill holds the whole balance (one failed 50, two paid at 70 -> 10 owed).
#: SHORT: a 20 shortfall beyond the failed bill (paid 40 against two 50s, one failed -> 70 owed).
#: ONLY_SHORT: every bill paid, at 40 against 50 -> 30 owed and no bill open.
#: PLAIN: not on a level amount -> the failed bill.
_ROWS = (_leg("HELD", ["failed", "success", "success"]) + _leg("SHORT", ["success", "success", "failed"])
         + _leg("ONLY_SHORT", ["success"] * 3) + _leg("PLAIN", ["failed", "success"]))
_LEVEL = {**_level("HELD", 70.0), **_level("SHORT", 40.0), **_level("ONLY_SHORT", 40.0)}


def test_the_company_rule_writes_off_exactly_the_one_balance():
    cases = [([50.0], 10.0), ([50.0], 70.0), ([], 30.0), ([50.0, 20.0], 40.0), ([50.0], -5.0)]
    for outstanding, balance in cases:
        pieces = closing_write_off_by_bill(outstanding, balance)
        assert round(sum(g for _i, g in pieces), 2) == max(0.0, balance), (outstanding, balance, pieces)
    assert closing_write_off_by_bill([50.0, 20.0], None) == [(0, 50.0), (1, 20.0)]


def test_every_closing_debt_is_written_off_whole_on_the_close_leg_that_places_it():
    closing = {}
    written, _ = balance_settlement_from_outcomes(_ROWS, {"HELD", "SHORT", "ONLY_SHORT", "PLAIN"},
                                                  closing, level_dd_collections=_LEVEL)
    placed, shortfall_keys = {}, set()
    bill_keys = {(r["customer_id"], r["period_end"], r["commodity"]) for r in _ROWS}
    for key, wo in written.items():
        assert wo["leg"] == LEG_CLOSE
        placed[key[0]] = round(placed.get(key[0], 0.0) + wo["amount_gbp"], 2)
        if key[1].endswith(LEVEL_SHORTFALL_KEY):
            shortfall_keys.add(key[0])
            assert key not in bill_keys
    # One control over the partition: the balance held by a bill, a shortfall beside a bill, a
    # shortfall with no bill open, and a leg off level.
    assert shortfall_keys == {"SHORT", "ONLY_SHORT"}, shortfall_keys
    assert closing == {"HELD": 10.0, "SHORT": 70.0, "ONLY_SHORT": 30.0, "PLAIN": 50.0}, closing
    assert placed == closing, (placed, closing)


def test_the_page_writes_off_and_places_the_shortfall_that_sits_on_no_bill():
    """The page's per-invoice loop never reaches a case with no bill, so the shortfall printed with
    no placement; once the world placed it, the page's write-off fell short of the P&L's on 55
    accounts of the real book (ceiling 44 in test_the_ledger_and_the_pnl_write_off_agree)."""
    from tools.generate_payment_ledger_data import build_account_ledger
    cust = {"invoices": [{"invoice_number": 1, "issue_date": "2020-01-28", "due_date": "2020-02-11",
                          "total_amount_gbp": 50.0}],
            "payments": [], "arrears_history": [
                {"invoice_number": 0, "arrears_gbp": 20.0, "stages": [
                    {"stage": "WRITTEN_OFF", "date": "2021-01-28", "amount_gbp": 20.0, "note": "w"},
                    {"stage": "PLACED_WITH_DCA", "date": "2021-02-27", "note": "p"},
                    {"stage": "RECOVERED", "date": "2021-08-26", "amount_gbp": 2.4, "note": "r"}]}]}
    entries = build_account_ledger(cust, as_of="2025-01-01")["entries"]
    assert [e["amount_gbp"] for e in entries if e["type"] == "write_off"] == [-20.0]
    assert [e["info_amount_gbp"] for e in entries if e["type"] == "recovery_note"] == [2.4]

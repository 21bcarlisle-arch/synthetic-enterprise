"""The B7<->D48 runner grades move bills, and only move bills, as moves.

Defects these catch: a move bill that is never tagged (every move graded as `rest`, the row then
measures nothing), a fuel split read off the account id instead of the bill (an earlier draft of this
tool printed 1.11 for electricity that way; the bill's `commodity` gave 1.00), and a baseline that
replaces a read with the flat estimate (read bills must add 0 to both sides)."""
from tools.couple_b7_d48_home_moves import measure, move_bills


def _bill(cid, start, end, kwh, basis, fuel="electricity", **kw):
    return {"customer_id": cid, "period_start": start, "period_end": end,
            "total_consumption_kwh": kwh, "billing_basis": basis, "commodity": fuel,
            "registry_annual_kwh": 3650.0 if basis == "estimated" else None, **kw}


def _book():
    bills = [
        _bill("C1", "2020-01-01", "2020-01-31", 300.0, "actual"),
        _bill("C1", "2020-02-01", "2020-02-14", 200.0, "estimated", final_bill=True),
        _bill("OCC-a", "2020-02-15", "2020-02-29", 50.0, "estimated"),
        _bill("OCC-a", "2020-03-01", "2020-03-31", 310.0, "actual"),
        # gas leg whose id does NOT end in "g": the fuel must come from the bill
        _bill("OCC-b", "2020-02-15", "2020-02-29", 100.0, "estimated", fuel="gas"),
    ]
    true = {("C1", "2020-01-31"): 300.0, ("C1", "2020-02-14"): 140.0,
            ("OCC-a", "2020-02-29"): 150.0, ("OCC-a", "2020-03-31"): 310.0,
            ("OCC-b", "2020-02-29"): 120.0}
    return {"bills": bills,
            "meter_read_log": [{"customer_id": c, "period_end": e, "true_consumption_kwh": t}
                               for (c, e), t in true.items()],
            "home_move_outs": [{"customer_id": "C1", "move_date": "2020-02-15"}],
            "occupier_successions": [{"account_id": "OCC-a", "account_opened": "2020-02-15"},
                                     {"account_id": "OCC-b", "account_opened": "2020-02-15"}],
            "producing_commit": {"commit": "abc"}}


def test_both_ends_of_a_move_are_tagged_and_nothing_else_is():
    book = _book()
    tagged, left_out = move_bills(book)
    kinds = sorted(tagged.values())
    assert kinds == ["move_in", "move_in", "move_out"] and not left_out
    tagged_ids = set(tagged)
    assert [b["period_end"] for b in book["bills"] if id(b) in tagged_ids] == \
        ["2020-02-14", "2020-02-29", "2020-02-29"]


def test_the_gap_is_billed_error_over_flat_error_on_move_bills():
    res = measure(_book())
    c = res.components
    # billed errors 60, 100, 20; flat (10 kWh/day) 140-140=0, 150-150=0, 150-120=30
    assert c["moves"]["sum_abs_billed_minus_true_kwh"] == 180.0
    assert c["moves"]["sum_abs_flat_minus_true_kwh"] == 30.0
    assert res.gap == 6.0
    assert c["moves_gas"]["n_bills"] == 1 and c["moves_electricity"]["n_bills"] == 2
    # the read bills are rest and add nothing to either side, so the rest has no gap, and says why
    assert c["rest_of_book"]["n_bills"] == 2
    assert c["rest_of_book"]["gap"] is None and c["rest_of_book"]["why_no_gap"]

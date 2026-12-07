"""EP1's R1 (the shock months set aside) is built, published beside R0, and on (director, 7 Dec).

Design note: docs/design/EP1_A_CRISIS_ROBUST_RATE_DESIGN_NOTE_2026-12-02.md §4.
"""

from __future__ import annotations

import pytest

import company.analytics.customer_value_view as cvv
from tests.company.analytics.test_clv_snapshot_series import (
    PRICE_DIFFERENTIAL_PCT,
    _customers,
    _records,
)


def _with_shock_only_account() -> tuple[list[dict], list[dict]]:
    """The fixture to 2022, plus C4, whose every month falls inside the window: the fallback."""
    records = [r for r in _records(include_late=False) if r["settlement_date"] <= "2022-12-31"]
    c4 = [
        {**r, "customer_id": "C4"} for r in records
        if r["customer_id"] == "C2" and r["settlement_date"][:7] >= "2021-09"
    ]
    customers = _customers() + [{
        "customer_id": "C4", "segment": "SME", "acquisition_date": "2021-09-01",
        "contract_type": "fixed_1yr", "epc_rating": "D",
    }]
    return records + c4, customers


def _build_and_read_the_margins_ep1_was_handed(monkeypatch, records, customers):
    """The view, and the per-account margins it handed EP1's observables (the output keeps none)."""
    seen: list[dict] = []
    real = cvv._clv_observables

    def spy(*args, **kwargs):
        seen.append(dict(args[5]))
        return real(*args, **kwargs)

    monkeypatch.setattr(cvv, "_clv_observables", spy)
    view = cvv.build_customer_value_view(records, customers, PRICE_DIFFERENTIAL_PCT)
    monkeypatch.setattr(cvv, "_clv_observables", real)
    return view, seen[-1]


def test_the_switch_is_on_and_both_positions_can_be_taken(monkeypatch):
    """DEFECT: the switch is off against the director's 7 Dec yes, or one of its positions cannot
    be reached, so the published basis says nothing. Asked over the whole partition: off values on R0,
    on values on R1 where the account has a month outside the window and on R0 where it has none,
    and on that fixture the two positions disagree."""
    assert cvv.EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION is True
    records, customers = _with_shock_only_account()
    monkeypatch.setattr(cvv, "EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION", False)
    off, v_off = _build_and_read_the_margins_ep1_was_handed(monkeypatch, records, customers)
    monkeypatch.setattr(cvv, "EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION", True)
    on, v_on = _build_and_read_the_margins_ep1_was_handed(monkeypatch, records, customers)
    rates_off, rates_on = off.settled_year_margin_rates, on.settled_year_margin_rates
    assert (rates_off["in_use"], rates_on["in_use"]) == ("all_months", "outside_shock")
    assert v_off == pytest.approx(rates_off["all_months"])
    assert off.three_horizon_clv != on.three_horizon_clv
    outside, fallback = [a for a in v_on if a in rates_on["outside_shock"]], \
        [a for a in v_on if a not in rates_on["outside_shock"]]
    assert outside and fallback == ["C4"]
    assert {a: v_on[a] for a in outside} == pytest.approx(
        {a: rates_on["outside_shock"][a] for a in outside})
    assert v_on["C4"] == pytest.approx(rates_on["all_months"]["C4"])
    assert any(v_on[a] != pytest.approx(v_off[a]) for a in outside)


def test_r1_is_r0_on_the_history_with_the_window_deleted_and_reads_nothing_after_it():
    """DEFECT: R1 drops the wrong months, or none. By another route: R1 equals R0 computed on a
    book with the window's records removed, and an account's R1 at a cut before the window is
    its R0 exactly."""
    records, customers = _records(include_late=False), _customers()
    gone = [r for r in records if not "2021-09" <= r["settlement_date"][:7] <= "2023-03"]
    r1 = cvv.settled_year_margins_outside_shock(records, customers)
    r0_gone = cvv.settled_year_margins(cvv.build_cost_to_serve(gone, customers), gone)
    assert r1 and r1 == pytest.approx(r0_gone)
    to_2020 = [r for r in records if r["settlement_date"] <= "2020-12-31"]
    assert cvv.settled_year_margins_outside_shock(to_2020, customers) == cvv.settled_year_margins(
        cvv.build_cost_to_serve(to_2020, customers), to_2020)


def test_every_snapshot_publishes_r0_and_r1_beside_each_other_and_names_the_one_in_use():
    """DEFECT: R1 is computed and reaches no artefact (built and dark), or the snapshot does not
    say which rate it valued on. R1 must equal R0 at a pre-window year and differ at 2022."""
    series = cvv.build_three_horizon_clv_snapshots(
        _records(include_late=False), _customers(), PRICE_DIFFERENTIAL_PCT)
    for year in series["years"].values():
        assert year["margin_rate_in_use"] == "outside_shock"
        assert year["shock_window"] == list(cvv.EP1_SHOCK_MONTHS)
    def pair(y):
        return {a: v["margin_per_settled_year"] for a, v in series["years"][y]["accounts"].items()
                if v["margin_per_settled_year"]["all_months"] is not None}
    assert pair("2020") and all(p["outside_shock"] == pytest.approx(p["all_months"])
                                for p in pair("2020").values())
    assert any(p["outside_shock"] != pytest.approx(p["all_months"]) for p in pair("2022").values())

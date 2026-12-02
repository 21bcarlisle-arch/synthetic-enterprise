"""THE DEFECT: `run_output` published no settlement weights, so every one-variable pair that moved
the company's quote was read on the SETTLED sample, which this machine's customer-year ceiling
holds near one size (about 254 households) whatever the campaign wins. The losses pair read
+GBP 14.6k and +2% electricity accounts there; re-resolving each arm's campaign to get the weights
read +GBP 7.5k and -7% on the book the company won
(`docs/staging/records/SEAT_RESULT_THE_LOSSES_SWITCH_FLIPS_ON_THE_REPRESENTED_BOOK_2026-12-02.md`
sections 3 and 5).

Each leg names the mutation that must kill it.
"""
from __future__ import annotations

import pytest

import simulation.live_population as lp
import tools.run_annual_report as rar
from saas.reporting.annual_report import _represented_book_line


def _book() -> dict:
    """A founder, one campaign household with both legs and a later occupant, and an
    unsampled replacement-path win. Every electricity account is active at the end."""
    return {
        "total_net_gbp": 100.0,
        "per_customer_lifetime": {
            "SYN-2016-001": {"commodity": "electricity", "net_gbp": 60.0},
            "PROS-2017-0001": {"commodity": "electricity", "net_gbp": 20.0},
            "PROS-2017-0001g": {"commodity": "gas", "net_gbp": 10.0},
            "PROS-2017-0001_2": {"commodity": "electricity", "net_gbp": 5.0},
            "C1": {"commodity": "electricity", "net_gbp": 5.0},
        },
        "years": {
            "2024": {"active_customer_ids": ["SYN-2016-001"]},
            "2025": {"active_customer_ids": ["SYN-2016-001", "PROS-2017-0001",
                                             "PROS-2017-0001g", "PROS-2017-0001_2", "C1"]},
        },
    }


def _sample(weights):
    return {"weights": weights, "selection": "chosen_weighted", "sample_rate": 0.5, "reason": None}


def test_each_settled_household_counts_its_weight_and_every_other_account_once():
    """MUTATION: drop the `g` or `_n` suffix mapping, weight founders, count gas in the
    electricity figure, or read the first year's actives instead of the last -- and this fires."""
    out = rar.represented_book(_book(), _sample({"PROS-2017-0001": 3.0}))

    # 100 settled + (3 - 1) * (20 + 10 + 5) from the one weighted household's three accounts.
    assert out["represented_net_gbp"] == pytest.approx(170.0)
    # founder 1 + C1 1 + the household's electricity leg 3 + its later occupant 3.
    assert out["represented_electricity_accounts_at_end"] == pytest.approx(8.0)
    assert out["settled_electricity_accounts_at_end"] == 4
    assert out["settled_net_gbp"] == 100.0
    assert out["campaign_accounts_unmatched"] == []


def test_a_unit_weight_represents_exactly_the_settled_book():
    """The identity that makes the represented figure a re-weighting and not a re-count.
    MUTATION: add anything to the represented net beyond `(w - 1) * net`, and this fires."""
    out = rar.represented_book(_book(), _sample({"PROS-2017-0001": 1.0}))
    assert out["represented_net_gbp"] == pytest.approx(out["settled_net_gbp"])
    assert out["represented_electricity_accounts_at_end"] == out["settled_electricity_accounts_at_end"]


def test_a_campaign_account_with_no_weight_is_named_not_counted_once_in_silence():
    out = rar.represented_book(_book(), _sample({"PROS-2099-9999": 2.0}))
    assert "PROS-2017-0001" in out["campaign_accounts_unmatched"]


def test_no_weights_publishes_no_represented_figure_and_says_why():
    """MUTATION: fall back to the settled figure under the represented name -- and this fires."""
    out = rar.represented_book(_book(), {"weights": None, "reason": "no campaign resolved"})
    assert out["represented_net_gbp"] is None
    assert out["represented_electricity_accounts_at_end"] is None
    assert out["reason"] == "no campaign resolved"
    assert "cannot be read: no campaign resolved" in _represented_book_line(out)


def test_the_report_prints_both_books_side_by_side():
    line = _represented_book_line(rar.represented_book(_book(), _sample({"PROS-2017-0001": 3.0})))
    assert "settled sample: net £100.00, 4 electricity accounts at end 2025" in line
    assert "net £170.00, 8.0 electricity accounts at end" in line
    assert _represented_book_line(None) == ""


def test_the_weights_are_read_from_the_memo_and_never_resolve_a_campaign(monkeypatch):
    """ONE control over the partition: an unresolved seed refuses with its reason, a resolved one
    answers by household id, and the mandate off is the true empty map. MUTATION: call `_campaign`
    (which resolves) instead of reading `_CAMPAIGN_MEMO`, or zip weights against the wrong list."""
    class _P:
        def __init__(self, cid):
            self.customer_id = cid

    monkeypatch.setattr(lp, "growth_mandate_active", lambda: True)
    monkeypatch.setattr(lp, "_campaign_key", lambda seed: ("k", seed))
    monkeypatch.setattr(lp, "_resolve_campaign",
                        lambda *a, **k: pytest.fail("the stamp resolved a campaign"))
    monkeypatch.setattr(lp, "_CAMPAIGN_MEMO", {})

    unresolved = lp.settlement_weights_by_household(7)
    assert unresolved["weights"] is None and "seed 7" in unresolved["reason"]

    lp._CAMPAIGN_MEMO[("k", 7)] = {
        "winners": [(_P("PROS-A"), None), (_P("PROS-B"), None)],
        "settlement_weights": [1.5, 4.0],
        "settlement_selection": "chosen_weighted", "settlement_sample_rate": 0.4,
    }
    resolved = lp.settlement_weights_by_household(7)
    assert resolved["weights"] == {"PROS-A": 1.5, "PROS-B": 4.0}
    assert resolved["reason"] is None

    monkeypatch.setattr(lp, "growth_mandate_active", lambda: False)
    assert lp.settlement_weights_by_household(7)["weights"] == {}


def test_the_stamp_publishes_the_weights_and_the_represented_book(monkeypatch):
    """MUTATION: delete either key from `reconcile_and_stamp` -- and this fires."""
    monkeypatch.setattr(rar, "reconcile_published_run_output", lambda data: [])
    monkeypatch.setattr(rar, "world_level_identity", lambda: {"digest": "0" * 16})
    monkeypatch.setattr(rar, "settlement_weights_by_household",
                        lambda: _sample({"PROS-2017-0001": 3.0}))
    data = rar.reconcile_and_stamp(_book(), code_commit="a" * 9)
    assert data["settlement_weight_by_household"] == {"PROS-2017-0001": 3.0}
    assert data["represented_book"]["represented_net_gbp"] == pytest.approx(170.0)

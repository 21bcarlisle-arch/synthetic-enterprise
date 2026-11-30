"""The arrears like-for-like counts what Ofgem counts, over the denominator Ofgem uses, and can grade
either way.

Each test names the defect it reds on. The run-scale reproduction (50/1153 = 4.3% on the
400-founder capture) is recorded in docs/market_research/debt_and_collections.md §7; the capture
itself is not tracked.
"""
from datetime import date, timedelta
from types import SimpleNamespace

from tools.grade_world_debt_against_ofgem import (
    OFGEM_ARREARS_PLUS_DEBT_2019,
    account_clustered,
    grade,
    quarter_reading,
    spells_from_records,
    wilson,
)

Q4 = date(2019, 12, 31)
ALL_2019 = ["2019-03", "2019-06", "2019-09", "2019-12"]


def _rec(account, due, result, days_late=0, settled_on=None, method="direct_debit"):
    return SimpleNamespace(account_id=account, due_date=due, result=result, days_late=days_late,
                           settled_on=settled_on, payment_method=method)


def _book(n_accounts, n_behind, method="direct_debit"):
    """n_accounts electricity accounts billed every quarter-end month of 2019; the first n_behind
    hold a bill from 2018 that is never settled."""
    raw = {}
    for i in range(n_accounts):
        spells = [["2018-06-01", None]] if i < n_behind else []
        raw[f"ACC-{i}"] = {"months": list(ALL_2019), "method": method, "spells": spells}
    return raw


def test_a_bill_paid_inside_91_days_is_never_counted_and_one_paid_after_is():
    """Reds if the capture admits a bill paid inside 91 days into the unpaid spells."""
    due = Q4 - timedelta(days=200)
    recs = [_rec("ACC-early", due, "success", days_late=90),
            _rec("ACC-late", due, "success", days_late=250),
            _rec("ACC-early", Q4, "success"), _rec("ACC-late", Q4, "success")]
    raw = spells_from_records(recs)
    assert raw["ACC-early"]["spells"] == []
    behind, active = quarter_reading(raw, Q4)
    assert behind == ["ACC-late"] and sorted(active) == ["ACC-early", "ACC-late"]


def test_the_91_day_line_is_at_due_plus_91_and_a_settled_bill_leaves_the_stock():
    """Reds if the age line or the settled-on exit moves."""
    at = Q4 - timedelta(days=91)
    raw = {"ACC-at": {"months": ["2019-12"], "method": "card", "spells": [[at.isoformat(), None]]},
           "ACC-in": {"months": ["2019-12"], "method": "card",
                      "spells": [[(at + timedelta(days=1)).isoformat(), None]]},
           "ACC-cured": {"months": ["2019-12"], "method": "card",
                         "spells": [["2019-01-01", "2019-12-01"]]}}
    behind, _ = quarter_reading(raw, Q4)
    assert behind == ["ACC-at"]


def test_the_denominator_is_every_billed_account_not_only_the_ones_that_ever_failed():
    """Reds if the matched denominator is dropped: 5 behind of 100 is 5%, not 5 of 5."""
    g = grade([_book(100, 5)])
    assert (g["behind"], g["accounts"]) == (20, 400)
    assert g["share"] == 0.05


def test_gas_accounts_are_split_off_on_the_g_suffix():
    raw = _book(10, 0)
    raw["ACC-0g"] = {"months": list(ALL_2019), "method": "prepayment", "spells": [["2018-01-01", None]]}
    assert grade([raw])["behind"] == 0
    assert grade([raw], fuel="gas")["behind"] == 4


def test_met_high_and_low_are_each_reachable_and_seeds_pool():
    """The partition: a grader that always says MET (or never does) reds here."""
    verdicts = {grade([_book(1000, k)])["verdict"] for k in (10, 51, 150)}
    assert verdicts == {"NOT MET, LOW", "MET", "NOT MET, HIGH"}
    # two seeds pool counts, not shares: 51/1000 and 151/1000 is 202/2000, not the mean of verdicts.
    pooled = grade([_book(1000, 51), _book(1000, 151)])
    assert (pooled["behind"], pooled["accounts"]) == (808, 8000)
    assert pooled["verdict"] == "NOT MET, HIGH"
    assert grade([_book(1000, 51)])["wilson"][0] <= OFGEM_ARREARS_PLUS_DEBT_2019


def test_the_verdict_reads_the_account_clustered_interval_not_wilson_on_account_quarters():
    """60 of 1000 accounts behind in all four quarters: Wilson on 240/4000 excludes 5.1%, but only
    1000 accounts were drawn. Reds if the verdict reads Wilson, or if the bootstrap resamples
    account-quarters (its interval then matches Wilson's width and excludes 5.1% too)."""
    g = grade([_book(1000, 60)])
    assert g["wilson_verdict"] == "NOT MET, HIGH"
    assert g["verdict"] == "MET"
    (lo, hi), (wlo, whi) = g["clustered"], g["wilson"]
    assert lo <= OFGEM_ARREARS_PLUS_DEBT_2019 < wlo
    assert (hi - lo) > 1.6 * (whi - wlo)
    assert (g["distinct_accounts"], g["distinct_behind"]) == (1000, 60)


def test_a_household_in_several_dice_captures_is_one_cluster_not_several():
    """Dice seeds share a cast. Two identical captures add no households, so the pooled interval is
    no narrower than one capture's. Reds if each capture is resampled on its own (about 1/sqrt(2)
    the width, and 6.4% then reads NOT MET, HIGH)."""
    one = grade([_book(1000, 64)])
    two = grade([_book(1000, 64), _book(1000, 64)])
    w1 = one["clustered"][1] - one["clustered"][0]
    w2 = two["clustered"][1] - two["clustered"][0]
    assert w2 > 0.9 * w1
    assert two["verdict"] == "MET"


def test_a_spread_across_accounts_is_what_the_clustered_interval_measures():
    """When every account is behind in exactly one quarter, account and account-quarter carry the
    same information, and the two intervals agree to within the bootstrap's own noise. Reds if the
    clustered interval is Wilson widened by a fixed factor rather than measured from the accounts."""
    per_account = {f"A{i}": (1 if i < 240 else 0, 4) for i in range(1000)}
    lo, hi = account_clustered(per_account)
    wlo, whi = wilson(240, 4000)
    assert abs((hi - lo) - (whi - wlo)) < 0.5 * (whi - wlo)


def test_the_prepayment_share_of_the_accounts_behind_is_reported():
    raw = _book(100, 4)
    raw["ACC-0"]["method"] = "prepayment"
    g = grade([raw])
    assert g["prepayment_behind"] == 4 and g["prepayment_share_of_behind"] == 0.25


def _outcomes(pbs, n=300):
    return [pbs.generate_payment_event(f"C{i}", 3, date(2019, 3, 1), 80.0, "high", pbs.DIRECT_DEBIT).result
            for i in range(n)]


def test_a_dice_seed_moves_payment_outcomes_and_not_the_households_method():
    """Reds if the dice salt reaches no draw (a second 'seed' that is the default world), if it
    leaks onto the household's payment method (a different cast), or if it is not restored."""
    import simulation.payment_behaviour_source as pbs
    from tools.grade_world_debt_against_ofgem import dice_seeded

    before = _outcomes(pbs)
    methods = [pbs.generate_payment_method(f"C{i}", "electricity") for i in range(100)]
    with dice_seeded(7) as dice:
        salted = _outcomes(pbs)
        assert [pbs.generate_payment_method(f"C{i}", "electricity") for i in range(100)] == methods
    assert dice.calls > 0
    assert sum(a != b for a, b in zip(before, salted)) > 0
    assert _outcomes(pbs) == before


def test_the_age_reading_splits_the_91_day_stock_at_a_year_and_drops_settled_and_young_bills():
    """Reds if the 365-day line moves, a settled bill stays in the stock, or a bill under 91 days
    enters it: of the four bills here only two are behind, and one of them is a year old."""
    from tools.grade_world_debt_against_ofgem import age_reading
    aged = (Q4 - timedelta(days=365)).isoformat()
    young = (Q4 - timedelta(days=364)).isoformat()
    fresh = (Q4 - timedelta(days=90)).isoformat()
    raw = {"ACC-1": {"months": ["2019-12"], "method": "card",
                     "spells": [[aged, None], [young, None], [fresh, None], ["2018-01-01", "2019-11-30"]]}}
    amounts = {("ACC-1", aged): 100.0, ("ACC-1", young): 50.0, ("ACC-1", fresh): 10.0}
    assert age_reading(raw, Q4) == {"ACC-1": (1, 2, None, None)}
    assert age_reading(raw, Q4, amounts=amounts) == {"ACC-1": (1, 2, 100.0, 150.0)}


def test_the_aged_share_grades_met_high_and_low_against_energy_uk_and_only_where_it_publishes():
    """The partition over the graded year, and the refusal where Energy UK publishes nothing."""
    from tools.grade_world_debt_against_ofgem import ENERGY_UK_AGED_SHARE, age_grade
    q = date(2023, 12, 31)

    def book(n_aged, n_young):
        raw = {}
        for i in range(n_aged + n_young):
            due = "2022-06-01" if i < n_aged else "2023-08-01"
            raw[f"ACC-{i}"] = {"months": ["2023-12"], "method": "card", "spells": [[due, None]]}
        return raw

    target = ENERGY_UK_AGED_SHARE[2023]
    verdicts = {age_grade([book(a, 400 - a)], q)["verdict"] for a in (40, round(400 * target), 380)}
    assert verdicts == {"NOT MET, LOW", "MET", "NOT MET, HIGH"}
    assert age_grade([book(10, 10)], date(2022, 12, 31))["verdict"].startswith("NOT GRADED")
    assert age_grade([{}], q)["verdict"].startswith("CANNOT TELL")


def _shape_capture(n_accounts, n_behind, gbp_2019, gbp_2023, young_gbp=0.0):
    """Electricity accounts billed every December 2019-2023; the first n_behind hold one bill due
    2019-06 never settled (gbp_2019) and, in 2023, also one due 2023-06 (gbp_2023 - gbp_2019). Each
    behind account also holds a bill due 30 days before Q4 2023 (young_gbp), inside 91 days. The 2023
    bill is 0.5x or 1.5x its share on alternate accounts, so the mean is gbp_2023."""
    raw, bills = {}, {}
    young = (date(2023, 12, 31) - timedelta(days=30)).isoformat()
    for i in range(n_accounts):
        a = f"ACC-{i}"
        months = [f"{y}-12" for y in range(2019, 2024)]
        spells = [["2019-06-01", None], ["2023-06-01", None], [young, None]] if i < n_behind else []
        raw[a] = {"months": months, "method": "direct_debit", "spells": spells}
        if i < n_behind:
            spread = 0.5 if i % 2 else 1.5   # symmetric, so the mean is exact and the interval has width
            bills[a] = [["2019-06-01", gbp_2019], ["2023-06-01", (gbp_2023 - gbp_2019) * spread],
                        [young, young_gbp]]
    return {"end": "2023-12-31", "raw": raw, "bills": bills}


def test_the_shape_reads_the_whole_unpaid_balance_of_an_account_behind_including_young_bills():
    """Reds if the balance drops the bills under 91 days (Ofgem's balance is the whole amount owed),
    or counts an account with no 91-day bill as behind."""
    from tools.grade_world_debt_against_ofgem import shape_reading
    cap = _shape_capture(4, 1, 100.0, 300.0, young_gbp=50.0)   # ACC-0 is a 1.5x account
    from tools.grade_world_debt_against_ofgem import _amounts
    rows = shape_reading(cap["raw"], _amounts(cap), date(2023, 12, 31))
    assert rows["ACC-0"] == (1, 1, 100.0 + 200.0 * 1.5 + 50.0)
    assert rows["ACC-1"] == (1, 0, 0.0)
    assert shape_reading(cap["raw"], _amounts(cap), date(2019, 12, 31))["ACC-0"] == (1, 1, 100.0)


def test_the_shape_grades_the_pound_index_met_high_and_low_against_ofgem_and_refuses_without_pounds():
    """The partition over 2023's GBP index, keyed to Ofgem's own index (not to a number), and the
    refusal where a capture carries no pounds."""
    from tools.grade_world_debt_against_ofgem import ofgem_shape, shape_grade
    target = ofgem_shape(2023)["gbp_index"]
    verdicts = {shape_grade([_shape_capture(200, 40, 100.0, 100.0 * k)], [2019, 2023])["years"][2023]["verdict"]
                for k in (1.0, target, 5.0)}
    assert verdicts == {"NOT MET, LOW", "MET", "NOT MET, HIGH"}
    no_pounds = _shape_capture(10, 2, 100.0, 200.0)
    no_pounds.pop("bills")
    assert shape_grade([no_pounds], [2019, 2023])["verdict"].startswith("CANNOT TELL")


def test_ofgem_shape_is_arrears_plus_debt_weighted_by_accounts():
    """Reds if the comparator reverts to arrears-only (the world has no plans: THE COMPARATOR)."""
    from tools.grade_world_debt_against_ofgem import OFGEM_Q4_ELECTRICITY, ofgem_shape
    n_a, g_a, n_p, g_p = OFGEM_Q4_ELECTRICITY[2019]
    s = ofgem_shape(2019)
    assert s["accounts"] == n_a + n_p
    assert abs(s["gbp_per_account"] - (n_a * g_a + n_p * g_p) / (n_a + n_p)) < 1e-9
    assert s["gbp_index"] == 1.0 and g_a > s["gbp_per_account"] > g_p


def test_a_tracked_capture_writes_the_pounds_side_table_the_shape_grade_reads(tmp_path,
                                                                             monkeypatch):
    """Reds if `capture` writes spells without `bills`: `shape` then grades heads and never pounds,
    and the pounds lived only in an untracked /var/tmp script (2026-11-30 hand-on of W2_38)."""
    import json
    import sys
    import types

    import background.live_payment_triad as lpt
    from tools.grade_world_debt_against_ofgem import _amounts, capture

    monkeypatch.setattr(lpt, "generate_payment_event", lambda *a, **k: "event")

    def fake_main(report_end):
        lpt.LivePaymentTriad()
        event = lpt.generate_payment_event(7, 0, date(2019, 6, 1), 42.504, "HIGH", "direct_debit")
        assert event == "event"

    monkeypatch.setitem(sys.modules, "simulation.run_phase2b",
                        types.SimpleNamespace(main=fake_main))
    out = tmp_path / "cap.json"
    capture(str(out), "2019-12-31")
    written = json.loads(out.read_text())
    assert written["bills"] == {"ACC-7": [["2019-06-01", 42.5, "high", "direct_debit"]]}
    assert _amounts(written) == {("ACC-7", "2019-06-01"): 42.5}
    assert lpt.generate_payment_event(0, 0, None, 0, None, None) == "event"   # restored on exit

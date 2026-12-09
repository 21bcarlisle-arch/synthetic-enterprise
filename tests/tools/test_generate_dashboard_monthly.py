import pytest
from tools.generate_dashboard_data import extract_monthly_ops
import statistics


def _data(**overrides):
    base = {
        "years": {
            "2022": {
                # `bill_shock_population` became load-bearing 2026-09-01: `avg_shock_pct` is
                # a mean over the "bill" population only, so a fixture that does not say
                # which population its events are in is not describing the headline. These
                # are all "bill" so this file's subject -- the AGGREGATION -- is unchanged.
                "bill_shock_events": [
                    {"customer_id": "C1", "period_end": "2022-01-31", "bill_shock_pct": 0.8,
                     "bill_shock_population": "bill"},
                    {"customer_id": "C2", "period_end": "2022-01-31", "bill_shock_pct": 0.6,
                     "bill_shock_population": "bill"},
                    {"customer_id": "C3", "period_end": "2022-02-28", "bill_shock_pct": 1.1,
                     "bill_shock_population": "bill"},
                ],
                "committee_wake_ups": [
                    {"settlement_date": "2022-01-15", "treasury_gbp": 3000000},
                    {"settlement_date": "2022-02-15", "treasury_gbp": 3100000},
                ],
            },
            "2020": {
                "bill_shock_events": [],
                "committee_wake_ups": [],
            },
        },
        "retention_log": [
            {"customer_id": "C1", "event_date": "2022-03-01", "outcome": "retained"},
            {"customer_id": "C2", "event_date": "2022-03-01", "outcome": "churned"},
        ],
    }
    base.update(overrides)
    return base


def test_monthly_key_present():
    r = extract_monthly_ops(_data())
    assert "monthly" in r


def test_months_counted():
    r = extract_monthly_ops(_data())
    months = [m["month"] for m in r["monthly"]]
    assert "2022-01" in months
    assert "2022-02" in months
    assert "2022-03" in months


def test_shock_count():
    r = extract_monthly_ops(_data())
    jan = next(m for m in r["monthly"] if m["month"] == "2022-01")
    assert jan["shock_count"] == 2


def test_avg_shock_pct():
    r = extract_monthly_ops(_data())
    jan = next(m for m in r["monthly"] if m["month"] == "2022-01")
    assert abs(jan["avg_shock_pct"] - 70.0) < 0.1


def test_max_shock_pct():
    r = extract_monthly_ops(_data())
    jan = next(m for m in r["monthly"] if m["month"] == "2022-01")
    assert abs(jan["max_shock_pct"] - 80.0) < 0.1


def test_committee_interventions():
    r = extract_monthly_ops(_data())
    jan = next(m for m in r["monthly"] if m["month"] == "2022-01")
    assert jan["committee_interventions"] == 1


def test_retention_offers_and_retained():
    r = extract_monthly_ops(_data())
    mar = next(m for m in r["monthly"] if m["month"] == "2022-03")
    assert mar["retention_offers"] == 2
    assert mar["retained"] == 1


def test_is_crisis_flag():
    r = extract_monthly_ops(_data())
    jan = next(m for m in r["monthly"] if m["month"] == "2022-01")
    assert jan["is_crisis"] is True


def test_no_crisis_in_2020():
    # The base fixture's 2020 has no events, so it yields no months: give it one.
    data = _data()
    data["years"]["2020"]["bill_shock_events"] = [
        {"customer_id": "C9", "period_end": "2020-03-31", "bill_shock_pct": 0.4,
         "bill_shock_population": "bill"},
    ]
    r = extract_monthly_ops(data)
    months_2020 = [m for m in r["monthly"] if m["month"].startswith("2020")]
    assert months_2020, "no 2020 month reached the output, so the loop below asserts nothing"
    for m in months_2020:
        assert m["is_crisis"] is False


def test_empty_data():
    r = extract_monthly_ops({})
    assert r["monthly"] == []
    assert r["demand_estimation_annual"] == []
    assert r["likely_seasonal_shock_count"] == 0
    assert r["genuine_shock_count"] == 0
    # The population/bound descriptors are unconditional: a reader served an
    # EMPTY series still has to be told which bills it would have been over.
    # (Asserted by key rather than by whole-dict equality, which is what this
    # test used to do -- that shape makes every additive field a red.)
    assert r["avg_shock_pct_population"]
    assert r["avg_shock_pct_bound_note"]


def test_likely_seasonal_and_genuine_shock_counts_split():
    data = {
        "years": {
            "2020": {
                "bill_shock_events": [
                    {"period_end": "2020-07-31", "bill_shock_pct": 0.5, "bill_shock_likely_seasonal": True},
                    {"period_end": "2020-08-31", "bill_shock_pct": 0.6, "bill_shock_likely_seasonal": False},
                    {"period_end": "2020-09-30", "bill_shock_pct": 0.3, "bill_shock_likely_seasonal": False},
                ],
            },
        },
    }
    r = extract_monthly_ops(data)
    assert r["likely_seasonal_shock_count"] == 1
    assert r["genuine_shock_count"] == 2


def test_shock_count_zero_when_no_shocks():
    """2026-09-01: a month with no event publishes `None`, not `0.0`.

    This assertion used to read `== 0.0`. It was changed deliberately, not to make a red
    go green: `0.0` reads as "measured, and no shock", which turns an unobserved month
    into a published measured zero. The count is still 0 -- that IS observed.
    """
    r = extract_monthly_ops(_data())
    mar = next(m for m in r["monthly"] if m["month"] == "2022-03")
    assert mar["shock_count"] == 0
    assert mar["avg_shock_pct"] is None


def test_monthly_is_list():
    r = extract_monthly_ops(_data())
    assert isinstance(r["monthly"], list)


def test_monthly_row_has_month_key():
    r = extract_monthly_ops(_data())
    for row in r["monthly"]:
        assert "month" in row


def test_shock_count_is_int():
    r = extract_monthly_ops(_data())
    jan = next(m for m in r["monthly"] if m["month"] == "2022-01")
    assert isinstance(jan["shock_count"], int)


# -- demand_estimation_annual (Operations tab KPI expansion, 2026-07-10) --

def test_demand_estimation_annual_empty_when_no_log():
    r = extract_monthly_ops(_data())
    assert r["demand_estimation_annual"] == []


def test_demand_estimation_annual_aggregates_by_year():
    data = _data(demand_estimation_log=[
        {"term_start": "2022-03-01", "error_pct": 5.0, "source": "prior_billing"},
        {"term_start": "2022-06-01", "error_pct": -15.0, "source": "prior_billing"},
        {"term_start": "2023-01-01", "error_pct": 2.0, "source": "oracle_fallback"},
    ])
    r = extract_monthly_ops(data)
    y2022 = next(y for y in r["demand_estimation_annual"] if y["year"] == 2022)
    assert y2022["renewal_count"] == 2
    assert y2022["mean_abs_error_pct"] == pytest.approx((5.0 + 15.0) / 2, abs=0.05)
    assert y2022["max_abs_error_pct"] == 15.0
    assert y2022["prior_billing_count"] == 2
    assert y2022["oracle_fallback_count"] == 0

    y2023 = next(y for y in r["demand_estimation_annual"] if y["year"] == 2023)
    assert y2023["renewal_count"] == 1
    assert y2023["oracle_fallback_count"] == 1
    assert y2023["prior_billing_count"] == 0


def test_demand_estimation_annual_sorted_by_year():
    data = _data(demand_estimation_log=[
        {"term_start": "2023-01-01", "error_pct": 1.0, "source": "prior_billing"},
        {"term_start": "2020-01-01", "error_pct": 1.0, "source": "prior_billing"},
    ])
    r = extract_monthly_ops(data)
    years = [y["year"] for y in r["demand_estimation_annual"]]
    assert years == sorted(years)


def test_demand_estimation_annual_ignores_entries_without_term_start():
    data = _data(demand_estimation_log=[{"error_pct": 1.0, "source": "prior_billing"}])
    r = extract_monthly_ops(data)
    assert r["demand_estimation_annual"] == []

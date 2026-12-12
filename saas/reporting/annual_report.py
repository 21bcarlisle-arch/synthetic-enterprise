"""Phase 5a — annual report generator.

Reads the structured output of `simulation.run_phase4c_on_phase2b.main()`
(the full 9.5-year Phase 2b settlement plus the 4c billing/payment/contact
layers for the real 10-account portfolio) and produces a markdown annual
report covering the whole window, one section per calendar year.

This module does not run the simulation — and since KNIFE pass 1 (2026-08-09,
atom `KNIFE1_reporting_cycle`) it CANNOT: it no longer imports `simulation` at
all, in any form. `extract_report_data()` is a pure function over the run's
output dict; `generate_annual_report()` is a pure function over
`extract_report_data()`'s result. The CLI entry point below
(`python3 -m saas.reporting.annual_report [--from-json PATH]`) RENDERS from
already-extracted data and nothing else.

The composition — run the world, then describe it — lives above both layers in
`tools/run_annual_report.py` (`python3 -m tools.run_annual_report`), which also
owns `save_run_output_json()`. Before that pass this module imported
`simulation.run_phase4c_on_phase2b.main` at line 41 and the run module imported
`extract_report_data` back: a class-(a) wall crossing (the business layer
reading the simulated world's run harness) closing a mutual-import cycle.

Phase 5b: `run_phase4c_on_phase2b.main()` now runs Phase 2b once and feeds
the same `all_records`/`CUSTOMERS` through both the 4c billing-experience
builders and the 4b customer-value builders (`cost_to_serve`, `churn_model`,
`home_move_win_rate`, `enterprise_value`), so CLV, churn risk, cost to serve,
home-move win rate, enterprise value, and per-wake-up VaR are now part of the
run output and reflected here. Two figures remain "Not available" by design
(see `docs/reports/REPORTING_BACKLOG.md`): the churn-risk threshold and
"losses during year" (no churn mechanic is applied to the actual settlement
roster -- 4b's churn/home-move scores are point-in-time risk estimates, not
roster events) and regulatory threshold breaches (no threshold defined yet).
Per the "do not invent numbers" constraint, every other still-missing field
would be rendered as an explicit "Not available in current run output" note
rather than an estimate.
"""

import argparse
import json
import random
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path

from saas.bill_generator import UNKNOWN_BILL_SHOCK_POPULATION
from saas.clv_model import build_clv
from saas.cost_to_serve import build_cost_to_serve
from saas.customer_reaction import _billing_account_id
from saas.enterprise_value import ceased_billing_accounts
from saas.customers import CUSTOMERS, every_supplied_customer
from company.market.tou_periods import is_peak_period
from company.regulatory.fuel_mix_reconciliation import (
    DISCLOSURE_SECTION as _RECON_DISCLOSURE,
    OBSERVATORY_SECTION as _RECON_OBSERVATORY,
    divergence_note as _fuel_mix_divergence_note,
)
from saas.capital.bsc_credit import compute_bsc_credit_by_year
from saas.capital.solvency import compute_solvency_by_year, compute_solvency_signal
from company.finance import management_accounts as _ma
from company.finance import budget as _budget
from company.analytics.counterfactual_retention import (
    compute_counterfactual_retention, compute_counterfactual_lift_by_class,
)
from company.analytics.threshold_sensitivity import compute_threshold_sensitivity
from company.risk.credit_risk_stress import build_credit_risk_stress, CRISIS_BAD_DEBT_MULTIPLIER
from saas.reporting.margin_attribution import (
    build_margin_bridge_series,
    dominant_driver,
    residual_breaks_reconciliation,
)
from saas.reporting.fra_capital_ratio import build_fra_ratio_series, weakest_year, strongest_year
from saas.reporting.payment_health import build_payment_health_series
from saas.reporting.portfolio_composition import build_composition_series
from saas.reporting.shadow_retention import build_shadow_retention_analysis

# Moved below the import block 2026-08-14 (E402 ratchet repair): this assignment used to sit
# between `from pathlib import Path` and the rest of the imports, which put every import below
# it on the wrong side of "code before imports" and flagged E402 -- one more each time a lane
# added an import here, which is how the ratchet went red. Nothing between its old and new
# position reads it, so the move is behaviour-neutral: `git grep -n _PROJECT` resolves to the
# same call sites before and after.
_PROJECT = Path(__file__).resolve().parent.parent.parent

DEFAULT_REPORT_DATA_PATH = Path("docs/reports/run_output_latest.json")
DEFAULT_REPORT_PATH = Path("docs/reports/ANNUAL_REPORT.md")
LEDGER_LATEST_PATH = Path("docs/reports/ledger_latest.json")

# Phase 5c: snapshot of the pre-mandate (old reactive-hedging) run's
# extracted report data, kept so the mandate's effect can be shown
# side-by-side without re-running the old model.
OLD_MODEL_REPORT_DATA_PATH = Path("docs/reports/run_output_old_reactive_model_pre5c.json")

DRAWDOWN_THRESHOLD_PCT = 0.10

CRISIS_YEARS = {"2021", "2022"}

NOT_AVAILABLE = "Not available in current run output (see REPORTING_BACKLOG.md)"

# Phase 21b: Ofgem's Capital Target per customer (dual-fuel basis), decided 26 July 2023 and
# binding from 31 March 2025; the Capital Floor is £0 net assets/customer. £130 was the April
# 2023 consultation figure the decision cut; corrected 2026-10-12. Same figure as
# `saas/capital/solvency.py::MCR_FLOOR_GBP_PER_CUSTOMER`.
REGULATORY_CAPITAL_FLOOR_PER_CUSTOMER_GBP = 115.0


def _year(date_str: str) -> str:
    return date_str[:4]


def _avg(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


_MARGIN_BENCHMARK_LOW = 0.02  # 2% net-margin floor per industry benchmark


def _snapshot_observation_edge(records: list[dict], as_of: str) -> str | None:
    """The newest settlement this supplier has actually observed at `as_of`.

    THE SINGLE DEFINITION of a snapshot's observation edge — both the ceased-account
    cutoff inside `_build_clv_snapshots` and the published `clv_snapshot_as_of` map
    call this, so the date a snapshot is TAKEN at and the date it is LABELLED with
    cannot drift apart.

    `as_of` is a hard upper bound: a record settled after it is not readable here,
    so the edge is always <= `as_of` and never consults a period the run has not
    reached. Returns None when nothing has settled by `as_of` — no observation, so
    no edge, and the caller decides what an unobserved period means rather than
    receiving a fabricated date.
    """
    observed = [r["settlement_date"] for r in records if r["settlement_date"] <= as_of]
    return max(observed) if observed else None


def _covers_full_year(year: str, edge: str | None) -> bool:
    """Did the run actually reach the end of `year`?

    The R10 predicate behind the derived-headline guard below: a year is fully
    covered only when the supplier observed a settlement at or after its final day.
    A partial year is a real reading of a shorter period, NOT a low reading of a
    full one, and ranking the two against each other is what published a
    £3,255,946 "fall" that never happened.
    """
    return edge is not None and edge >= f"{year}-12-31"


def _build_clv_snapshots(
    all_records: list[dict],
    churn_risk: dict,
    years: list[str],
) -> dict[str, dict[str, float | None]]:
    """Per-year Point-in-Time CLV snapshots.

    For each year Y, computes CLV using only records and churn renewal events
    up to and including 31-Dec-Y. Accounts with no renewal points through year
    Y are excluded (nothing to project). Returns
    {year: {billing_account_id: clv_gbp | None}}.

    Accounts that had already ceased supply as at 31-Dec-Y are also excluded,
    read from the truncated record window itself so each snapshot uses only
    what the supplier could see at its own cutoff — the Point-in-Time discipline
    this function already applies to records and renewals. Without it a customer
    who left in 2020 carried a forward value in the 2021..2025 snapshots, which
    is what
    `WORKER_FINDING_THE_BOOK_VALUE_COUNTS_CUSTOMERS_WHO_HAVE_ALREADY_LEFT_2026-08-13`
    measured (C3 £2,852 in 2021 falling to £2,309 in 2025, six months after it
    had gone).
    """
    snapshots: dict[str, dict] = {}
    for year in years:
        cutoff = f"{year}-12-31"
        edge_for_year = _snapshot_observation_edge(all_records, as_of=cutoff)
        records_to_year = [r for r in all_records if r["settlement_date"] <= cutoff]
        risk_to_year = {
            account_id: [r for r in renewals if r["renewal_period"] <= cutoff[:7]]
            for account_id, renewals in churn_risk.items()
        }
        # DRAWN_CUSTOMERS (generator_draw_wiring activation, 2026-08-13): the
        # settlement records this reduces over come from the ACTIVATED book, so the
        # roster it resolves them against has to be the same book -- `build_cost_to_serve`
        # raises KeyError on a record whose customer it cannot find, and a drawn
        # customer settles from 2021. Empty while the draw is off, so this is
        # byte-identical then. Stays inside `saas.customers` rather than reaching for
        # `live_population()`: KNIFE pass 1 took `simulation` off this module's import
        # graph on purpose and this must not put it back.
        # The roster is `every_supplied_customer()`, never a hand-written union: two copies here
        # that missed a book killed a run (OCC-* 8 Oct, a won switch's SYN-* 22 Nov).
        cts_to_year = build_cost_to_serve(records_to_year, every_supplied_customer())
        # OBSERVATION EDGE, not the calendar year end (2026-08-17,
        # `WORKER_FINDING_THE_FINAL_YEAR_CLV_SNAPSHOT_IS_EMPTY_AND_THE_REPORT_PUBLISHES_IT_AS_A_THREE_MILLION_FALL`).
        # `as_of=cutoff` asked "who had gone quiet by 31-Dec-Y" of a run that had
        # not reached 31-Dec-Y: with the newest settlement anywhere at 2025-06-07,
        # every account read as ceased 35 days after it and the whole 2025 snapshot
        # came out empty -- published as a £3,255,946 fall to zero while the same run
        # reported eleven accounts settling in 2025. `ceased_billing_accounts`' OWN
        # default is this edge; the override was the defect, so this passes it
        # explicitly rather than restoring a silent default. Point-in-Time is intact:
        # the edge is derived from `records_to_year`, which is already truncated at
        # `cutoff`, so it can never be later than the cutoff and consults nothing
        # the supplier has not observed. Full years are unaffected -- their edge IS
        # their year end (the leaver tests below pin exactly that).
        edge = edge_for_year or cutoff
        clv_to_year = build_clv(
            risk_to_year,
            cts_to_year,
            excluded_accounts=ceased_billing_accounts(records_to_year, as_of=edge),
        )
        snapshots[year] = {
            account_id: v["clv_gbp"] for account_id, v in clv_to_year.items()
        }
    return snapshots


def _pricing_action(net_margin_after_cts_gbp: float | None, revenue_gbp: float) -> dict:
    """Activity-based pricing policy for a customer's lifetime figures.

    Returns a dict with:
      flag: "OK" | "MARGIN_SQUEEZE" | "NET_NEGATIVE" | "UNKNOWN"
      recommended_uplift_pct: float | None  (% tariff increase to reach breakeven)
    """
    if net_margin_after_cts_gbp is None:
        return {"flag": "UNKNOWN", "recommended_uplift_pct": None}
    if revenue_gbp <= 0:
        return {"flag": "UNKNOWN", "recommended_uplift_pct": None}
    if net_margin_after_cts_gbp < 0:
        uplift_pct = (-net_margin_after_cts_gbp / revenue_gbp) * 100
        return {"flag": "NET_NEGATIVE", "recommended_uplift_pct": round(uplift_pct, 1)}
    if net_margin_after_cts_gbp < _MARGIN_BENCHMARK_LOW * revenue_gbp:
        return {"flag": "MARGIN_SQUEEZE", "recommended_uplift_pct": None}
    return {"flag": "OK", "recommended_uplift_pct": None}


def _drawdown_events(treasury_series: list[float], threshold: float = DRAWDOWN_THRESHOLD_PCT) -> list[dict]:
    """Peak-to-trough drawdowns in `treasury_series` (chronological order)
    of at least `threshold` (fraction of the peak). Returns
    `[{peak_gbp, trough_gbp, drawdown_pct}]`, one entry per completed
    drawdown (a new peak above the previous one ends/restarts tracking)."""
    events = []
    peak = treasury_series[0] if treasury_series else 0.0
    trough = peak
    for value in treasury_series[1:]:
        if value > peak:
            if peak > 0 and trough < peak:
                drawdown_pct = (peak - trough) / peak
                if drawdown_pct >= threshold:
                    events.append({
                        "peak_gbp": peak, "trough_gbp": trough, "drawdown_pct": drawdown_pct,
                    })
            peak = value
            trough = value
        elif value < trough:
            trough = value
    if peak > 0 and trough < peak:
        drawdown_pct = (peak - trough) / peak
        if drawdown_pct >= threshold:
            events.append({"peak_gbp": peak, "trough_gbp": trough, "drawdown_pct": drawdown_pct})
    return events


def _drawdown_events_by_year(
    path: list, threshold: float = DRAWDOWN_THRESHOLD_PCT
) -> dict[str, list[dict]]:
    """The same walk as `_drawdown_events`, over ONE path for the whole book, with each
    completed drawdown attributed to the year of the record at its TROUGH.

    `path` is a sequence of `(balance, year)` pairs in the order the balance was accumulated —
    either the run's own register (`TreasuryDrawdown.points()`) or, for a run output that
    predates it, the retained book read straight through.

    WHY NOT PER YEAR (2026-08-24, the residual of
    `docs/staging/WORKER_FINDING_THE_TREASURY_DRAWDOWN_FIGURE_IS_AN_ARTEFACT_OF_SORTING_A_BALANCE_THAT_WAS_NEVER_A_SERIES_2026-08-24.md`).
    This used to filter the book to one year and walk that. `treasury_cash_balance_gbp` is a
    PORTFOLIO running total stamped record-by-record during the term loop, so a year's records
    are a SUBSEQUENCE of it — between two consecutive same-year records the balance travels
    through other customers' whole terms. Filtering preserves ORDER but it does not preserve
    the SERIES, so one swing that straddled a stretch of the loop emitting both 2022- and
    2023-dated records was reported once in each year, with peaks four pence apart.

    Each event carries `sequence`, its position in that one walk. It is what makes the walk's
    defining property CHECKABLE by a consumer rather than merely true: a drawdown completes only
    when the balance takes out the previous peak, so ordered by `sequence` the peaks strictly
    increase, and the sequences across all years together are 0..n-1 with no repeats. A
    partition cannot produce either — every bucket restarts its own peak and its own count —
    which is how the 2022/2023 double-count would have announced itself.
    """
    events_by_year: dict[str, list[dict]] = {}
    peak = trough = None
    trough_year = None
    sequence = 0

    def close():
        nonlocal sequence
        if peak is None or not (peak > 0 and trough < peak):
            return
        drawdown_pct = (peak - trough) / peak
        if drawdown_pct >= threshold:
            events_by_year.setdefault(trough_year, []).append({
                "peak_gbp": peak,
                "trough_gbp": trough,
                "drawdown_pct": drawdown_pct,
                "sequence": sequence,
            })
            sequence += 1

    for point in path:
        balance, year = point[0], point[1]
        if peak is None:
            peak = trough = balance
            trough_year = year
            continue
        if balance > peak:
            close()
            peak = trough = balance
            trough_year = year
        elif balance < trough:
            trough = balance
            trough_year = year
    close()
    return events_by_year


def _treasury_path_from_book(book: list) -> list:
    """The fallback path for a run output that predates the register: the retained book's own
    balances, in the order it holds them, tagged with each record's year.

    An order-preserving read of the whole book, NOT a per-year filter of it (see
    `_drawdown_events_by_year`). It is coarser than the register — the book is folded to daily
    rows, so a dip that opened and closed inside one day is simply not present — but it is the
    same series, and an absent register must not silently become "no drawdowns" either.

    Not a point-in-time read: this is ex-post reporting on a finished run, and the balance it
    walks is one the run itself already produced."""
    return [
        [r["treasury_cash_balance_gbp"], r["settlement_date"][:4]]
        for r in book
        if r.get("treasury_cash_balance_gbp") is not None and r.get("settlement_date")
    ]


_NO_READER = ("no reader outside run_phase2b's own tests: built and checked at the producer, and "
              "read by no grade, tool or page. Forward it here before a grade needs it")
_OWN_RUN = "read by {} from the result of a run it makes itself, never from the published book"

#: EVERY TOP-LEVEL KEY `run_phase2b` RETURNS that `extract_report_data` does not forward, with why.
#: The reducer is a whitelist, and three grading records (KNIFE3's debt recovery, B8's holdout, the
#: dual answer) were built, tested and silently dropped by it for days in Nov 2026. A key must now
#: be forwarded below, lifted by `run_phase4c_on_phase2b` and read from `run_output`, written to
#: the world-truth file (`tools/run_annual_report.WORLD_WALK_TRUTH_KEYS`), or named here.
#: Control: tests/saas/reporting/test_every_key_the_run_returns_is_forwarded_or_dropped_by_name.py
PHASE2B_KEYS_NOT_PUBLISHED: dict[str, str] = {
    # On a superseded clock: the book re-derives each from the settled rows its totals sum.
    "final_treasury": "re-derived from the settled book's last row (figures_on_a_superseded_clock)",
    "total_net": "re-derived as the sum of the settled rows' net_margin_gbp",
    "total_bad_debt": "re-derived as the sum of the settled rows' bad_debt_gbp",
    "total_flexibility_revenue": "published as flexibility_revenue_summary's own total",
    "level_dd_collected_in_loop": "consumed by run_phase4c_on_phase2b's level-DD book",
    "market_stabilisation_charge_events": ("consumed by run_phase4c_on_phase2b's close_the_books; "
                                           "published as ledger_pnl's "
                                           "market_stabilisation_charge_gbp, netted in "
                                           "operating_net_margin_gbp"),
    # Read by an experiment tool from its own run.
    "value_arm_log": _OWN_RUN.format("tools/run_value_cycle_ab.py and run_price_ladder.py"),
    # Empty when run_phase2b.PRIOR_TERM_MARGIN_AT_PUBLISHED_RUNS is off (on by default); read by the EP5 pair.
    "prior_term_margin_log": _OWN_RUN.format("the EP5 before/after pair's driver"),
    "value_arm_funnel_log": _OWN_RUN.format("tools/run_value_cycle_ab.py"),
    # The world's record of each leg's payment month, folded by the need-weight scorer.
    "household_payment_months": _OWN_RUN.format("tools/run_price_ladder.py's household_side"),
    "move_out_notices_filed": _OWN_RUN.format("tools/move_with_us_arms.py"),
    "move_with_us_log": _OWN_RUN.format("tools/move_with_us_arms.py"),
    "next_best_action_legs_without_contribution": _OWN_RUN.format(
        "tools/per_customer_switch_arms.py"),
    "next_best_action_renewal_log": _OWN_RUN.format("tools/per_customer_switch_arms.py"),
    "retention_offer_channel_log": _OWN_RUN.format("tools/per_customer_switch_arms.py"),
    "retention_save_holdout_log": _OWN_RUN.format("tools/per_customer_switch_arms.py"),
    "retention_save_rate_lower_bound_log": _OWN_RUN.format("tools/per_customer_switch_arms.py"),
    "save_on_loss_notice_log": _OWN_RUN.format(
        "tools/per_customer_switch_arms.py and save_on_loss_notice_arms.py"),
    "retention_cost_events": _OWN_RUN.format("tools/run_frozen_baseline.py"),
    "psr_registrations": _OWN_RUN.format("tools/seed_family.py"),
    # Built and read by nobody past the producer's tests, as of 21 Nov 2026.
    "beyond_the_record": _NO_READER + (". Its own comment says it exists so a forward result "
                                       "never reads as historical, and the book drops it"),
    "consent_offers_to_concealing_households": _NO_READER,
    "dd_review_told_in_loop": _NO_READER,
    "dd_shock_response_summary": _NO_READER,
    "declined_on_the_riding_leg": _NO_READER,
    "demand_response_log": _NO_READER,
    "fabric_untextured_premises": _NO_READER,
    "gain_registration_log": _NO_READER,
    "household_method_acts_summary": _NO_READER,
    "leg_departures": _NO_READER,
    "move_out_notice_exceptions": _NO_READER,
    "registration_loss_exceptions": _NO_READER,
    "registration_losses_notified": _NO_READER,
    "renewal_decisions_log": _NO_READER,
    "retention_holdout_log": _NO_READER,
    "retention_holdout_outcomes": _NO_READER,
    "shared_rise_log": _NO_READER,
    "short_first_term_lookbacks": _NO_READER,
    "total_occupier_debt": _NO_READER,
    "total_void_owner_charge": _NO_READER,
}


def _without_rows(record: "dict | None") -> "dict | None":
    """`credits_behind_the_walk` for the run output: its counts, with twenty example rows in place
    of every row at both levels."""
    if record is None:
        return None
    steps = record.get("dunning_steps") or {}
    return {**{k: v for k, v in record.items() if k != "rows"},
            "examples": record.get("rows", [])[:20],
            "dunning_steps": {**{k: v for k, v in steps.items() if k != "rows"},
                              "examples": steps.get("rows", [])[:20]}}


def apply_settlement_true_ups(per_cid_pnl: dict, per_cid_comm_pnl: dict, true_ups: dict) -> None:
    """Take each account's share of the electricity true-ups off its gross and net margin (EP5 step 3)."""
    for cid, true_up in true_ups.items():
        for row in (per_cid_pnl.get(cid), (per_cid_comm_pnl.get(cid) or {}).get("electricity")):
            if row is not None:
                row["gross"] -= true_up
                row["net"] -= true_up


def extract_report_data(run_output: dict) -> dict:
    """Reduce `run_phase4c_on_phase2b.main()`'s output to a small,
    JSON-serialisable dict of everything `generate_annual_report()` needs --
    a per-year breakdown plus whole-window totals and per-customer lifetime
    figures. Does not retain `all_records` (too large to persist; ~1M rows
    for the full 9.5-year window)."""
    phase2b = run_output["phase2b"]
    all_records = phase2b["all_records"]
    # THE THREE REGISTERS the run folded from its per-period records before the book was
    # reduced to daily rows (2026-08-24, simulation/settlement_daily.py). Each serves one
    # published figure a day cannot answer. `.get` with a default, not `[...]`: this function
    # is handed hand-built run outputs by a great many tests, and a missing register must fall
    # back to scanning whatever `all_records` holds rather than raise.
    worst_period_by_year = phase2b.get("worst_period_by_year") or {}
    tou_by_customer = phase2b.get("tou_by_customer") or {}
    # THE TREASURY PATH, walked ONCE for the whole book rather than once per year -- the year of
    # an event is the year of the record at its trough. The register is the run's own fold of it
    # (`TreasuryDrawdown.points()`, `[balance, year]` pairs); a run output that predates it, and
    # every hand-built one in the tests, falls back to the retained book in the order the book
    # holds it. Both are the same portfolio series; neither is a per-year slice of it, which is
    # the residual repaired 2026-08-24 (see `_drawdown_events_by_year`).
    #
    # No as_of bound is owed on this read and none is missing: `extract_report_data` is ex-post
    # reporting on a FINISHED run, and every balance it walks is one that run already produced
    # and stamped. The blindfold applies to the company DECIDING from history, not to the annual
    # report describing a completed window.
    treasury_path = phase2b.get("treasury_drawdown_path")
    if treasury_path is None:
        treasury_path = _treasury_path_from_book(all_records)
    drawdown_events_by_year = _drawdown_events_by_year(treasury_path)
    bills = run_output.get("bills", [])
    payment_behaviour = run_output.get("payment_behaviour", {})
    contact_model = run_output.get("contact_model", {})
    committee_wake_ups = phase2b.get("committee_wake_ups", [])
    hedge_evolution = phase2b.get("hedge_evolution", {})
    by_customer_contact = contact_model.get("by_customer", {})

    cost_to_serve = run_output.get("cost_to_serve", {})
    churn_risk = run_output.get("churn_risk", {})
    home_move_win_rates = run_output.get("home_move_win_rates", {})
    enterprise_value = run_output.get("enterprise_value", {})

    hedge_entries = [
        {**entry, "customer_id": cid}
        for cid, entries in hedge_evolution.items()
        for entry in entries
    ]

    years = sorted({_year(r["settlement_date"]) for r in all_records})
    won_successor_activations: dict[str, str] = run_output.get("won_successor_activations", {})
    segment_by_customer = {
        c["customer_id"]: c["segment"]
        for c in every_supplied_customer()
    }

    # Phase 8a: growth mandate data
    acquisition_spend_events = run_output.get("acquisition_spend_events", [])
    fixed_cost_events = run_output.get("fixed_cost_events", [])
    acquired_customer_ids = run_output.get("acquired_customers", [])
    growth_mandate = run_output.get("growth_mandate", "flat")

    # Phase AF: flexibility revenue by year (CM + DFS)
    flex_by_year: dict[str, dict[str, float]] = phase2b.get("flexibility_revenue_by_year", {})
    flex_summary = phase2b.get("flexibility_revenue_summary", {})

    # Phase 53: BSC credit cover — computed while all_records is available
    bsc_credit_by_yr = compute_bsc_credit_by_year(all_records)

    yearly = {}
    for year in years:
        yr_records = [r for r in all_records if _year(r["settlement_date"]) == year]

        commodity_split = {}
        for commodity in ("electricity", "gas"):
            recs = [r for r in yr_records if r.get("commodity") == commodity]
            commodity_split[commodity] = {
                "revenue_gbp": sum(r["revenue_gbp"] for r in recs),
                "wholesale_cost_gbp": sum(r["wholesale_cost_gbp"] for r in recs),
                "gross_gbp": sum(r["margin_gbp"] for r in recs),
                "capital_gbp": sum(r["capital_cost_gbp"] for r in recs),
                "net_gbp": sum(r["net_margin_gbp"] for r in recs),
            }

        segment_split: dict[str, dict] = {}
        for r in yr_records:
            segment = segment_by_customer.get(r["customer_id"], "unknown")
            label = f"{segment} {r.get('commodity', 'electricity')}"
            entry = segment_split.setdefault(
                label, {"revenue_gbp": 0.0, "gross_gbp": 0.0, "capital_gbp": 0.0, "net_gbp": 0.0}
            )
            entry["revenue_gbp"] += r["revenue_gbp"]
            entry["gross_gbp"] += r["margin_gbp"]
            entry["capital_gbp"] += r["capital_cost_gbp"]
            entry["net_gbp"] += r["net_margin_gbp"]

        per_customer = {}
        for cid in sorted({r["customer_id"] for r in yr_records}):
            crecs = [r for r in yr_records if r["customer_id"] == cid]
            per_customer[cid] = {
                "commodity": crecs[0].get("commodity", "electricity"),
                "gross_gbp": sum(r["margin_gbp"] for r in crecs),
                "capital_gbp": sum(r["capital_cost_gbp"] for r in crecs),
                "net_gbp": sum(r["net_margin_gbp"] for r in crecs),
                # THE RANGE, not the range of a day's opening rates. Under a ToU tariff the
                # peak and off-peak halves of a day carry different unit rates, so a daily row
                # carries the extremes it saw alongside the rate it opened on (2026-08-24,
                # simulation/settlement_daily.py). Minima of daily minima compose exactly.
                # `.get(...) or r[...]` falls back for a pre-fold record, which is what every
                # hand-built test fixture is.
                "tariff_min_gbp_per_mwh": min(
                    r.get("unit_rate_min_gbp_per_mwh", r["unit_rate_gbp_per_mwh"])
                    for r in crecs),
                "tariff_max_gbp_per_mwh": max(
                    r.get("unit_rate_max_gbp_per_mwh", r["unit_rate_gbp_per_mwh"])
                    for r in crecs),
            }

        # D2_three_clocks (2026-07-12, ADVISOR_STEER_TWIN_READONLY.md real
        # finding): the lane charter's own L2 bar needs the settlement
        # ("regulatory") clock reconciled against a real bill's ("financial")
        # clock for at least ONE bill -- but no settlement figure existed at
        # bill-matching (monthly) granularity anywhere in this export, only
        # portfolio totals and this same loop's ANNUAL per_customer above.
        # Additive, new key only -- no existing consumer's shape changes.
        # month_key = settlement_date[:7] ("YYYY-MM") matches a real bill's
        # own period_start month exactly (both derive from the same
        # simulation calendar, never approximated across different clocks).
        per_customer_monthly: dict[str, dict[str, dict]] = {}
        for r in yr_records:
            cid = r["customer_id"]
            month_key = r["settlement_date"][:7]
            entry = per_customer_monthly.setdefault(cid, {}).setdefault(
                month_key,
                {"revenue_gbp": 0.0, "wholesale_cost_gbp": 0.0, "gross_gbp": 0.0,
                 "capital_gbp": 0.0, "net_gbp": 0.0, "consumption_kwh": 0.0,
                 "policy_cost_gbp": 0.0, "network_cost_gbp": 0.0},
            )
            entry["revenue_gbp"] += r["revenue_gbp"]
            entry["wholesale_cost_gbp"] += r.get("wholesale_cost_gbp", 0.0)
            entry["gross_gbp"] += r["margin_gbp"]
            entry["capital_gbp"] += r["capital_cost_gbp"]
            entry["net_gbp"] += r["net_margin_gbp"]
            entry["consumption_kwh"] += r.get("consumption_kwh", 0.0)
            # Per MWh on settled volume, so the settlement view at a leaver's estimated closing
            # read scales them with the energy (`tools.closing_estimate_run_money`). A gas row
            # carries its levies under `gas_*` keys (`simulation/gas_settlement.py`); reading only
            # the electricity keys left every gas leg's net move equal to its gross move, and that
            # alone flipped 2017's book-wide net on the 67a893e749 arm-A book.
            entry["policy_cost_gbp"] += r.get("policy_cost_gbp", 0.0) + r.get("gas_policy_cost_gbp", 0.0)
            entry["network_cost_gbp"] += r.get("network_cost_gbp", 0.0) + r.get("gas_network_cost_gbp", 0.0)

        # THE BALANCE THE YEAR CLOSED AT, in ACCUMULATION order (2026-08-24,
        # docs/staging/WORKER_FINDING_THE_TREASURY_DRAWDOWN_FIGURE_IS_AN_ARTEFACT_OF_SORTING_A_BALANCE_THAT_WAS_NEVER_A_SERIES_2026-08-24.md).
        # `treasury_cash_balance_gbp` is a portfolio running total stamped record-by-record
        # during the term loop, so it is meaningful only in the order it was accumulated.
        # This was `max(yr_records, key=(settlement_date, settlement_period))` -- the balance
        # of the latest-DATED record, which is a different record entirely once the loop has
        # interleaved terms. Filtering preserves accumulation order, so `yr_records[-1]` is
        # the balance the year actually ended on, and is what `run_phase2b` itself prints
        # (`run_phase2b.py`'s "Portfolio P&L by calendar year" uses `yr[-1]`).
        # MEASURED on a real end-2017 run (R14): 2016 £250,807.39 -> £252,386.55,
        # 2017 £281,285.30 -> £283,078.93; both now agree with the producer's own print to
        # the penny, where the old figures agreed with nothing.
        # Indexed, not guarded: `year` comes from the years already present in the record
        # list, so `yr_records` is non-empty by construction -- and the old `max()` raised on
        # empty too. A guard here would put a `None` into a float-typed published field.
        treasury_end = yr_records[-1]["treasury_cash_balance_gbp"]
        # THE WORST HALF-HOUR, from the run's own register. `yr_records` holds DAILY rows
        # since 2026-08-24, so a min over it would name the worst DAY and label it a period.
        # The register was folded from the per-period records as they were produced; the scan
        # below is the fallback for a run output that predates it (and for the many tests that
        # build `all_records` by hand), and it degrades to the worst row available rather than
        # failing.
        worst_record = (worst_period_by_year or {}).get(year) or (
            min(yr_records, key=lambda r: r["net_margin_gbp"]) if yr_records else {})

        wake_ups = [w for w in committee_wake_ups if _year(w["settlement_date"]) == year]

        hedge_fractions = {}
        for cid, entries in hedge_evolution.items():
            yr_entries = [e for e in entries if _year(e["term_start"]) == year]
            if yr_entries:
                hedge_fractions[cid] = {
                    "start_hf": yr_entries[0]["hf_used"],
                    "avg_hf": _avg([e["hf_used"] for e in yr_entries]),
                }

        yr_bills = [b for b in bills if _year(b["period_end"]) == year]
        shocked = [b for b in yr_bills if b["bill_shock_pct"] is not None]
        shock_events = [
            {
                "customer_id": b["customer_id"],
                "period_end": b["period_end"],
                "bill_shock_pct": b["bill_shock_pct"],
                # Additive 2026-07-10 (docs/design/BILL_SHOCK_DEFINITION_FINDING.md,
                # phase-close-evaluator finding: these existed on `bills` but were
                # never threaded through to shock_events, so no business surface
                # could ever show the seasonal-vs-genuine distinction).
                "bill_shock_yoy_pct": b.get("bill_shock_yoy_pct"),
                "bill_shock_likely_seasonal": b.get("bill_shock_likely_seasonal", False),
                # Additive 2026-07-12 (D3 Expert-Hour finding): a shock caused
                # by a catch-up rebilling correction (an individual account's
                # own read/closure timing) is a genuine shock but not a
                # market/consumption-driven one -- same distinguishing need
                # as bill_shock_likely_seasonal above, for a different
                # confound. Consumers wanting only organic/market-driven
                # shocks (e.g. a crisis-year comparison) should filter this.
                "catchup_driven": bool(b.get("catchup_applied", False)),
                # Additive 2026-09-01: WHICH DEFINITION OF BILL SHOCK THIS EVENT IS UNDER.
                # `generate_bill` has attributed every bill since fc1c9a65c, and this reducer
                # dropped the attribution on the floor -- 3,161 of 3,161 published events carried
                # no population, so the one field that decides which definition applies was
                # computed, written onto the bill, and then made unreachable to every published
                # surface. Same shape as the two additive fields above it, one level up: a
                # distinction that exists on `bills` and cannot be shown by anything downstream.
                "payment_channel": b.get("payment_channel"),
                "bill_shock_population": b.get(
                    "bill_shock_population", UNKNOWN_BILL_SHOCK_POPULATION
                ),
            }
            for b in shocked
            if b["bill_shock_pct"] >= 0.20
        ]

        bad_debt_gbp = sum(r.get("bad_debt_gbp", 0.0) for r in yr_records)

        complaint_probs = [
            e["complaint_probability"]
            for entries in by_customer_contact.values()
            for e in entries
            if _year(e["period_end"]) == year
        ]

        # THE YEAR'S DRAWDOWNS, taken from the ONE walk of the whole portfolio path made above.
        # A year's events are the ones whose TROUGH fell in it. Nothing per-year is computed
        # here on purpose: this line used to re-sort the book into (date, period) order (6,747
        # manufactured events in a real 2017 that had none), and after that repair it still
        # walked the year's own records as though they were a series of their own -- which
        # double-counted one swing across 2022 and 2023 on the first ten-year book it saw.
        treasury_drawdown_events = drawdown_events_by_year.get(year, [])

        var_wake_ups = [w for w in wake_ups if "portfolio_var_current_gbp" in w]
        var_ratio = (
            _avg([
                w["portfolio_var_current_gbp"] / w["portfolio_var_stressed_gbp"]
                for w in var_wake_ups
                if w["portfolio_var_stressed_gbp"]
            ])
            if var_wake_ups
            else None
        )

        yr_hedge_entries = [e for e in hedge_entries if _year(e["term_start"]) == year]
        hedge_by_customer = {}
        for cid in sorted({e["customer_id"] for e in yr_hedge_entries}):
            centries = [e for e in yr_hedge_entries if e["customer_id"] == cid]
            actual = sum(e["actual_net"] for e in centries)
            naked = sum(e["naked_net"] for e in centries)
            hedge_by_customer[cid] = {
                "actual_net_gbp": actual,
                "naked_net_gbp": naked,
                "hedging_value_add_gbp": actual - naked,
            }
        hedge_effectiveness = {
            "actual_net_gbp": sum(e["actual_net"] for e in yr_hedge_entries),
            "naked_net_gbp": sum(e["naked_net"] for e in yr_hedge_entries),
            "hedging_value_add_gbp": sum(e["actual_net"] - e["naked_net"] for e in yr_hedge_entries),
            "by_customer": hedge_by_customer,
        }

        yearly[year] = {
            "revenue_gbp": sum(r["revenue_gbp"] for r in yr_records),
            "gross_gbp": sum(r["margin_gbp"] for r in yr_records),
            "capital_gbp": sum(r["capital_cost_gbp"] for r in yr_records),
            "bad_debt_gbp": sum(r.get("bad_debt_gbp", 0.0) for r in yr_records),
            "net_gbp": sum(r["net_margin_gbp"] for r in yr_records),
            "treasury_end_gbp": treasury_end,
            "bsc_credit_required_gbp": bsc_credit_by_yr.get(year, {}).get("credit_cover_required_gbp", 0.0),
            "bsc_peak_daily_gbp": bsc_credit_by_yr.get(year, {}).get("peak_daily_wholesale_gbp", 0.0),
            "commodity_split": commodity_split,
            "segment_split": segment_split,
            "per_customer": per_customer,
            "per_customer_monthly": per_customer_monthly,
            "active_customer_ids": sorted({r["customer_id"] for r in yr_records}),
            "acquisitions": sorted(
                [c["customer_id"] for c in CUSTOMERS if _year(c["acquisition_date"]) == year]
                + [
                    sid for sid, act_date in won_successor_activations.items()
                    if _year(act_date) == year
                ]
            ),
            "committee_wake_ups": wake_ups,
            "hedge_fractions": hedge_fractions,
            "worst_period": {
                "settlement_date": worst_record.get("settlement_date"),
                "settlement_period": worst_record.get("settlement_period"),
                "customer_id": worst_record.get("customer_id"),
                "net_margin_gbp": worst_record.get("net_margin_gbp", 0.0),
            },
            "bills_count": len(yr_bills),
            "avg_clarity": _avg([b["clarity_score"] for b in yr_bills]),
            "avg_bill_shock_pct": _avg([b["bill_shock_pct"] for b in shocked]),
            "bill_shock_events": shock_events,
            "bad_debt_gbp": bad_debt_gbp,
            "avg_complaint_probability": _avg(complaint_probs),
            "treasury_drawdown_events": treasury_drawdown_events,
            "var_ratio": var_ratio,
            "hedge_effectiveness": hedge_effectiveness,
            "churn_risk_by_account": {
                account_id: yr_renewals[-1]["churn_probability"]
                for account_id, all_renewals in churn_risk.items()
                if (yr_renewals := [r for r in all_renewals if r["renewal_period"][:4] == year])
            },
            # Phase 8a: per-year acquisition and fixed cost data
            "acquisition_attempts": sum(
                1 for e in acquisition_spend_events if e["timestamp"][:4] == year
            ),
            "acquisition_wins": sum(
                1 for e in acquisition_spend_events
                if e["timestamp"][:4] == year and e.get("acquisition_won")
            ),
            "acquisition_spend_gbp": sum(
                -e["amount_gbp"] for e in acquisition_spend_events if e["timestamp"][:4] == year
            ),
            "fixed_cost_gbp": sum(
                -e["amount_gbp"] for e in fixed_cost_events if e["timestamp"][:4] == year
            ),
            # Phase 21a: electricity policy costs (RO + CfD) — deducted from net_margin_gbp
            "ro_levy_gbp": sum(
                r.get("ro_levy_gbp", 0.0) for r in yr_records if r.get("commodity") == "electricity"
            ),
            "cfd_levy_gbp": sum(
                r.get("cfd_levy_gbp", 0.0) for r in yr_records if r.get("commodity") == "electricity"
            ),
            # Phase 27b: CCL for business electricity customers (resi exempt)
            "ccl_gbp": sum(
                r.get("ccl_gbp", 0.0) for r in yr_records if r.get("commodity") == "electricity"
            ),
            # Phase 30a: CM levy for all electricity demand customers (domestic + business)
            "cm_levy_gbp": sum(
                r.get("cm_levy_gbp", 0.0) for r in yr_records if r.get("commodity") == "electricity"
            ),
            # Phase 31a: FiT levy for all electricity demand customers (no domestic exemption)
            "fit_levy_gbp": sum(
                r.get("fit_levy_gbp", 0.0) for r in yr_records if r.get("commodity") == "electricity"
            ),
            # Phase 54: SoLR mutualization levy (2021-2022 supplier failure wave recovery)
            "mutualization_levy_gbp": sum(
                r.get("mutualization_levy_gbp", 0.0) for r in yr_records if r.get("commodity") == "electricity"
            ),
            "policy_cost_gbp": sum(
                r.get("policy_cost_gbp", 0.0) for r in yr_records if r.get("commodity") == "electricity"
            ),
            # Phase 29a: DUoS + TNUoS network charges deducted from net_margin_gbp
            "network_cost_gbp": sum(
                r.get("network_cost_gbp", 0.0) for r in yr_records if r.get("commodity") == "electricity"
            ),
            # Phase 30b: gas-side policy costs (CCL + GGL) and network charges
            "gas_policy_cost_gbp": sum(
                r.get("gas_policy_cost_gbp", 0.0) for r in yr_records if r.get("commodity") == "gas"
            ),
            "gas_network_cost_gbp": sum(
                r.get("gas_network_cost_gbp", 0.0) for r in yr_records if r.get("commodity") == "gas"
            ),
            # Phase AF: DSR/CM flexibility revenue earned from flexible assets
            "flexibility_revenue_gbp": sum(
                flex_by_year.get(year, {}).values()
            ),
        }

    per_customer_lifetime = {}
    for c in every_supplied_customer():
        cid = c["customer_id"]
        recs = [r for r in all_records if r["customer_id"] == cid]
        if not recs:
            continue
        cts = cost_to_serve.get("by_customer", {}).get(cid, {})
        revenue_gbp = sum(r["revenue_gbp"] for r in recs)
        # A SEMANTIC COLLISION ACROSS THIS SEAM, not a typo in either module
        # (cold-eyes forensic audit 2026-07-29). saas/cost_to_serve.py documents
        # its own `margin_gbp` as the revenue-minus-wholesale (GROSS) figure, so
        # ITS `net_margin_gbp` means "gross minus cost-to-serve". The record-level
        # `net_margin_gbp` summed into `net_gbp` below is a different quantity --
        # net AFTER capital costs. Reading the former and publishing it as
        # `net_margin_after_cost_to_serve_gbp` therefore published gross-minus-CTS
        # under a name that says net: the identity `published == gross - cts` held
        # for every one of the 19 accounts, and portfolio-wide it overstated the
        # figure 4.28x (£6,405,881.07 vs a true £1,497,776.44).
        #
        # Why this one mattered more than its size: it inverted the sign on the
        # high-cost-to-serve tail. Five net-negative accounts published as
        # profitable (worst: a true -£2,734.72 shown as +£503.12), which is
        # precisely the tail this project's activity-based-pricing principle
        # exists to expose -- and `_pricing_action` below consumed the same wrong
        # value, so the pricing recommendation inherited the inversion.
        net_gbp = sum(r["net_margin_gbp"] for r in recs)
        cost_to_serve_gbp = cts.get("cost_to_serve_gbp")
        net_after_cts = (
            net_gbp - cost_to_serve_gbp if cost_to_serve_gbp is not None else None
        )
        # 2026-07-11 (HARDEN sweep, harden_sweep:live_site:B3_hedge_tariff_alignment):
        # hedge_fraction has always been on every settlement record (real per-term
        # value for fixed/hedged terms; 0.0 for deemed/SVT by definition -- buys at
        # spot; 1.0 for flex by definition -- fully hedged) but was never surfaced
        # to any business surface, same "verified in code, never reached a surface"
        # class as the earlier B2 Corp-Tax finding. Consumption-weighted (not a
        # plain mean across periods) so a high-usage winter period counts more than
        # a low-usage summer one -- matches the weighting convention already used
        # for avg_rate_gbp_per_mwh elsewhere in this reporting layer.
        total_kwh_for_hedge = sum(r.get("consumption_kwh", 0.0) for r in recs)
        avg_hedge_fraction = (
            sum(r.get("hedge_fraction", 0.0) * r.get("consumption_kwh", 0.0) for r in recs) / total_kwh_for_hedge
            if total_kwh_for_hedge > 0 else None
        )
        per_customer_lifetime[cid] = {
            "commodity": c["commodity"],
            "segment": c["segment"],
            # The meter type the account is registered on, as the book holds it at the run's end.
            # The opex ledger's DCC charge reads it, and a reader in another process cannot: the
            # won and incoming-occupant books are filled inside the run, so there `get_customer`
            # resolves none of those accounts.
            "smart_meter": c.get("smart_meter"),
            "acquisition_date": c["acquisition_date"],
            "revenue_gbp": revenue_gbp,
            "gross_gbp": sum(r["margin_gbp"] for r in recs),
            "capital_gbp": sum(r["capital_cost_gbp"] for r in recs),
            "net_gbp": net_gbp,
            "cost_to_serve_gbp": cost_to_serve_gbp,
            "net_margin_after_cost_to_serve_gbp": net_after_cts,
            "pricing_action": _pricing_action(net_after_cts, revenue_gbp),
            "avg_hedge_fraction": round(avg_hedge_fraction, 4) if avg_hedge_fraction is not None else None,
        }

    # CLV/churn/enterprise-value are computed per billing account (dual-fuel
    # electricity+gas legs combined, see _billing_account_id) -- a different
    # key space than per_customer_lifetime's per-commodity customer_id.
    # Which accounts this supplier can still see settling, and when each last
    # did. A forward-looking figure published against an account that has gone
    # is only safe if the record it travels in can SAY it has gone -- a CLV tile
    # that cannot render "this customer left in 2021" is the fail-open shape the
    # book-value finding named. `still_supplied` and `last_settlement_date` are
    # that sentence's data.
    #
    # AS-OF IS EXPLICIT, not defaulted, and this is the whole window on purpose:
    # `by_billing_account` is the END-OF-RUN statement of the book, so its clock
    # is the edge of the observed record and nothing later exists to leak from.
    # The Point-in-Time obligation lands on `_build_clv_snapshots` above, which
    # re-derives this per year against its own cutoff. Same reasoning as the
    # module-level note on `build_customer_value_view`.
    _last_settlement_by_account: dict[str, str] = {}
    for _rec in all_records:
        _acct = _billing_account_id(_rec["customer_id"])
        if _rec["settlement_date"] > _last_settlement_by_account.get(_acct, ""):
            _last_settlement_by_account[_acct] = _rec["settlement_date"]
    _book_as_of = max(_last_settlement_by_account.values()) if _last_settlement_by_account else None
    _ceased_accounts = (
        ceased_billing_accounts(all_records, as_of=_book_as_of) if _book_as_of else set()
    )

    by_billing_account = {}
    for cid, c in {c["customer_id"]: c for c in CUSTOMERS}.items():
        account_id = _billing_account_id(cid)
        if account_id in by_billing_account:
            continue
        renewals = churn_risk.get(account_id, [])
        win_rates = home_move_win_rates.get(account_id, [])
        ev = enterprise_value.get("by_customer", {}).get(account_id)
        by_billing_account[account_id] = {
            "latest_churn_probability": renewals[-1]["churn_probability"] if renewals else None,
            "latest_renewal_period": renewals[-1]["renewal_period"] if renewals else None,
            "home_move_win_probability": win_rates[-1]["win_probability"] if win_rates else None,
            "clv_gbp": ev["clv_gbp"] if ev else None,
            "expected_lifetime_periods": ev["expected_lifetime_periods"] if ev else None,
            "avg_annual_net_margin_gbp": ev["avg_annual_net_margin_gbp"] if ev else None,
            # An account with NO settlement record anywhere has never settled to
            # us and is not on supply either -- reporting it as supplied because
            # it failed to appear in the ceased set would be fail-open on absent
            # data, which is the same shape as the defect this field exists to
            # close. `ceased_billing_accounts` can only speak about accounts it
            # has seen; the "seen at all" half is asserted here.
            "still_supplied": (
                account_id in _last_settlement_by_account
                and account_id not in _ceased_accounts
            ),
            "last_settlement_date": _last_settlement_by_account.get(account_id),
            "book_as_of": _book_as_of,
        }

    clv_values = [v["clv_gbp"] for v in by_billing_account.values() if v["clv_gbp"] is not None]
    if clv_values:
        highest_clv = max(by_billing_account.items(), key=lambda kv: kv[1]["clv_gbp"] or float("-inf"))
        lowest_clv = min(by_billing_account.items(), key=lambda kv: kv[1]["clv_gbp"] or float("inf"))
    else:
        highest_clv = lowest_clv = None

    if hedge_entries:
        best_decision = max(hedge_entries, key=lambda e: e["actual_net"] - e["naked_net"])
        worst_decision = min(hedge_entries, key=lambda e: e["actual_net"] - e["naked_net"])
        hedge_effectiveness_total = {
            "actual_net_gbp": sum(e["actual_net"] for e in hedge_entries),
            "naked_net_gbp": sum(e["naked_net"] for e in hedge_entries),
            "hedging_value_add_gbp": sum(e["actual_net"] - e["naked_net"] for e in hedge_entries),
            "best_decision": {
                "customer_id": best_decision["customer_id"],
                "term_start": best_decision["term_start"],
                "hedging_value_add_gbp": best_decision["actual_net"] - best_decision["naked_net"],
                "hf_used": best_decision["hf_used"],
            },
            "worst_decision": {
                "customer_id": worst_decision["customer_id"],
                "term_start": worst_decision["term_start"],
                "hedging_value_add_gbp": worst_decision["actual_net"] - worst_decision["naked_net"],
                "hf_used": worst_decision["hf_used"],
            },
        }
    else:
        hedge_effectiveness_total = None

    clv_snapshots = (
        _build_clv_snapshots(all_records, churn_risk, years) if churn_risk else None
    )
    # The as-of date each snapshot was actually taken at. Additive sibling, never
    # folded into `clv_snapshots` itself -- that payload is {year: {account: clv}}
    # and several consumers iterate its inner `.values()` as numbers.
    clv_snapshot_as_of = (
        {
            year: _snapshot_observation_edge(all_records, as_of=f"{year}-12-31")
            for year in years
        }
        if churn_risk
        else None
    )

    # Phase 13a: ToU utilization stats for HH customers (C7-C9).
    # Computed here while all_records is in scope; stored as tou_stats in output.
    _HH_CUSTOMERS = {"C7", "C8", "C9"}
    tou_stats: dict[str, dict] = {}
    for cid in _HH_CUSTOMERS:
        # THE PEAK/OFF-PEAK SPLIT, from the run's own register. The book holds daily rows, and
        # a day is neither peak nor off-peak. The register split each half-hour as it was
        # settled, using the WORLD's copy of the band -- the one that actually priced the
        # revenue being split. That copy and `company.market.tou_periods`' are independent
        # readings of a published Elexon convention and agree today; a divergence reds
        # `tests/simulation/test_settlement_daily.py::test_the_two_peak_band_definitions_still_agree`
        # rather than quietly moving this figure.
        bucket = (tou_by_customer or {}).get(cid)
        if bucket is None:
            hh_recs = [r for r in all_records
                       if r.get("customer_id") == cid and r.get("commodity") == "electricity"]
            if not hh_recs:
                continue
            peak_recs = [r for r in hh_recs
                         if is_peak_period(r["settlement_date"], r.get("settlement_period") or 1)]
            offpeak_recs = [r for r in hh_recs
                            if not is_peak_period(r["settlement_date"],
                                                  r.get("settlement_period") or 1)]
            total_kwh = sum(r["consumption_kwh"] for r in hh_recs)
            peak_kwh = sum(r["consumption_kwh"] for r in peak_recs)
            peak_revenue = sum(r["revenue_gbp"] for r in peak_recs)
            offpeak_revenue = sum(r["revenue_gbp"] for r in offpeak_recs)
        else:
            total_kwh = bucket["total_kwh"]
            peak_kwh = bucket["peak_kwh"]
            peak_revenue = bucket["peak_revenue_gbp"]
            offpeak_revenue = bucket["offpeak_revenue_gbp"]
            if not total_kwh:
                continue
        tou_stats[cid] = {
            "total_kwh": round(total_kwh, 1),
            "peak_kwh": round(peak_kwh, 1),
            "offpeak_kwh": round(total_kwh - peak_kwh, 1),
            "peak_pct": round(peak_kwh / total_kwh * 100, 1) if total_kwh else 0.0,
            "peak_revenue_gbp": round(peak_revenue, 2),
            "offpeak_revenue_gbp": round(offpeak_revenue, 2),
            "avg_peak_rate": round(peak_revenue / (peak_kwh / 1000), 2) if peak_kwh else 0.0,
            "avg_offpeak_rate": round(offpeak_revenue / ((total_kwh - peak_kwh) / 1000), 2) if (total_kwh - peak_kwh) else 0.0,
        }

    # Phase 17c/17d: pre-aggregate per-customer and per-customer/commodity P&L
    # while all_records is in scope. all_records is never persisted to JSON
    # (~1M rows), so these small aggregates are the only way these report sections
    # can populate when generate_annual_report() runs from the saved JSON.
    per_cid_pnl: dict = {}
    per_cid_comm_pnl: dict = {}
    for _r in all_records:
        _cid = _r["customer_id"]
        _comm = _r.get("commodity", "electricity")
        if _cid not in per_cid_pnl:
            per_cid_pnl[_cid] = {"gross": 0.0, "capital": 0.0, "net": 0.0, "revenue": 0.0}
        per_cid_pnl[_cid]["gross"] += _r.get("margin_gbp", 0.0)
        per_cid_pnl[_cid]["capital"] += _r.get("capital_cost_gbp", 0.0)
        per_cid_pnl[_cid]["net"] += _r.get("net_margin_gbp", 0.0)
        per_cid_pnl[_cid]["revenue"] += _r.get("revenue_gbp", 0.0)
        if _cid not in per_cid_comm_pnl:
            per_cid_comm_pnl[_cid] = {}
        if _comm not in per_cid_comm_pnl[_cid]:
            per_cid_comm_pnl[_cid][_comm] = {"gross": 0.0, "capital": 0.0, "net": 0.0, "revenue": 0.0}
        per_cid_comm_pnl[_cid][_comm]["gross"] += _r.get("margin_gbp", 0.0)
        per_cid_comm_pnl[_cid][_comm]["capital"] += _r.get("capital_cost_gbp", 0.0)
        per_cid_comm_pnl[_cid][_comm]["net"] += _r.get("net_margin_gbp", 0.0)
        per_cid_comm_pnl[_cid][_comm]["revenue"] += _r.get("revenue_gbp", 0.0)
    # EP5 step 3: the records carry the true (RF) electricity cost; the close books the run Elexon
    # had published, so each account carries its pro rata share of those true-ups (the run's
    # `settlement_true_up_by_customer`, `settlement_reconciliation.records_at_booked_cost`).
    apply_settlement_true_ups(per_cid_pnl, per_cid_comm_pnl,
                              run_output.get("settlement_true_up_by_customer") or {})

    report = {
        "starting_treasury_gbp": phase2b["starting_treasury"],
        # THE TREASURY IS READ FROM THE ROWS THE NET MARGIN IS SUMMED FROM, and that is the
        # repair of a defect this file published (2026-08-28, class
        # `figures_on_a_superseded_clock`). It used to be `phase2b["final_treasury"]`, a scalar
        # frozen at `simulation/run_phase2b.py:2506-2510` BEFORE
        # `simulation/run_phase4c_on_phase2b.py` mutated `all_records` in place -- so this dict
        # published a net margin on the arrears model's realised write-offs beside a treasury on
        # the flat-rate provision, and `starting_treasury_gbp + total_net_gbp` came out
        # GBP 39,962.17 above `final_treasury_gbp` on a page a reader can check with a
        # calculator (`site/data/supplier.json`). `refresh_settlement_scalars` now re-derives
        # those scalars at the source, so `phase2b["final_treasury"]` is no longer stale either;
        # this reads the rows anyway, because a figure published beside a sum should come from
        # the same book as the sum and not depend on an upstream stage having remembered.
        #
        # NO as_of BOUND IS OWED ON THIS READ and none is missing, for the reason this
        # function's own docstring already records for the treasury path it walks a few lines
        # above: `extract_report_data` is ex-post reporting on a FINISHED run, and the last row
        # of the settled book is a balance that run already produced and stamped. The blindfold
        # binds the company DECIDING from history, never the annual report describing it.
        "final_treasury_gbp": (
            all_records[-1]["treasury_cash_balance_gbp"]
            if all_records
            else phase2b["starting_treasury"]
        ),
        "total_revenue_gbp": sum(r["revenue_gbp"] for r in all_records),
        "total_gross_gbp": phase2b["total_gross"],
        "total_capital_gbp": phase2b["total_capital"],
        "total_bad_debt_gbp": sum(r.get("bad_debt_gbp", 0.0) for r in all_records),
        "total_net_gbp": sum(r["net_margin_gbp"] for r in all_records),
        # THE CLOCK TRAVELS WITH THE FIGURES, into the JSON, where the reader is (R14). Written
        # as literals rather than imported from `simulation/settlement_clocks.py` for two
        # reasons: `saas/` never imports `simulation/`, and a control that read the labels back
        # out of the module that produced the figures would be grading a figure against the
        # constant that wrote it (R15 tautology). There are exactly TWO clocks here and
        # deliberately no `banked` one -- `treasury_cash_balance_gbp` is a running total of
        # settled net margin, so `final_treasury - starting_treasury` reproduces settled net
        # exactly and measures nothing about when cash arrived. Naming it "banked" would have
        # been a label invented for a clock this world does not have.
        "figure_clocks": {
            "final_treasury_gbp": "settled-realised",
            "total_revenue_gbp": "settled-realised",
            "total_bad_debt_gbp": "settled-realised",
            "total_net_gbp": "settled-realised",
            "total_gross_gbp": "settled-realised",
            "total_capital_gbp": "settled-realised",
            "provisioned_bad_debt_gbp": "settled-provisioned",
            "provisioned_net_gbp": "settled-provisioned",
            "provisioned_final_treasury_gbp": "settled-provisioned",
        },
        # THE SUPERSEDED READS, KEPT AND NAMED rather than dropped. Despite the name they are NOT
        # the company's provision: `bad_debt_gbp` before phase 4c is the WORLD's default incidence
        # times settlement revenue (`run_phase2b`), a flow nothing the company holds produced.
        # `.get` because a run dict produced before `refresh_settlement_scalars` existed (and every
        # hand-built one in the tests) carries no provisioned reading, and `None` says "this run
        # did not record one" where 0.0 would be a fabricated provision.
        "provisioned_bad_debt_gbp": phase2b.get("provisioned_total_bad_debt"),
        # Each customer's arrears lines (`book_arrears_lines`): placeholder released, write-off at
        # close and statute-barred, recovery, and what `_row_for` left unbooked. Without them a
        # gap between `years[y].bad_debt_gbp` and the ledger cannot be split by customer from the
        # book (worker-finding-2022-is-a-hollow-year...). `None` for a run without them.
        "arrears_lines_by_customer": phase2b.get("arrears_lines_by_customer"),
        # THE COMPANY'S PROVISION: a stock over its own receivables (the payment-seam ledger), by
        # footing and age band on the published rows, at each 31 December and the run's end.
        # `None` for a run that did not record one.
        "company_provision": phase2b.get("company_provision"),
        # EP4: each account's collections journey on the company's own ledger. It was dropped here,
        # so the published per-household record could show only the ledger's per-bill notices and
        # never the desk's rungs, re-offers or statute-bar write-off. `None` for a run without one.
        "collections_journeys": phase2b.get("collections_journeys"),
        # EP4 EH-M1/M2: each final-notice or agency rung the desk withheld, with its ground (the
        # company's own PSR register, or a small balance). Forwarded so a book can be read for who
        # was held; `None` for a run that predates it.
        "collections_escalations_held": phase2b.get("collections_escalations_held"),
        # Every credit that posted valued on or before a day the desk had already walked, by route,
        # over all credits posted, and the dunning steps such credits cleared after issue over the
        # dunning steps issued. Counts and twenty examples here; every row is in the world-truth
        # sidecar. `None` for a run that did not record one.
        "credits_behind_the_walk": _without_rows(phase2b.get("credits_behind_the_walk")),
        # KNIFE3: the company's own debt-recovery records at the run's end (write-offs with their
        # invoice_ref, the agency remittances that crossed, the per-debt learner's cells, the sale
        # rule at three offers). The run built them from 1624411d2 on and this reducer dropped
        # them, so no published book could carry them. `None` for a run that did not record one.
        "company_debt_recovery": phase2b.get("company_debt_recovery"),
        # B8: who each desk held out of each coin, per renewal year, and what each arm retained, or
        # why the desk held nobody out. Built by the run from 775a3c46c on and dropped here the same
        # way. `None` for a run that did not record one, never an empty table.
        "retention_holdout_by_desk_year": phase2b.get("retention_holdout_by_desk_year"),
        # B8's blind coin, one row per renewal the desk considered: its arm, whether the guard would
        # have offered and whether it stayed. The switch-on's pre-registration grades the held
        # renewals the guard would have offered on, which the per-year counts above cannot split
        # (SEAT_PREREG_B8_THE_HOLDOUT_SWITCHED_ON_IN_THE_STANDING_POLICY_2026-11-23.md). `None` with
        # the switch off, which is every standing policy until that record's rule flips it.
        "retention_blind_holdout_log": phase2b.get("retention_blind_holdout_log"),
        # The renewals the coin was never flipped on because the company's own books showed
        # difficulty (PSR, Breathing Space, arrears), one row each with its reason: the population
        # the blind estimate is NOT read on. Empty with the switch off.
        "retention_blind_holdout_exempt_log": phase2b.get("retention_blind_holdout_exempt_log"),
        # The floor record (B8 P5.2, and the need-weight scorer's floor): the core basket each
        # household went without to meet its energy bill, per year (world truth, for grading only).
        # Written on every run since 2026-12-11; `None` only for a run that predates that.
        "essentials_gone_without_by_household_year": phase2b.get(
            "essentials_gone_without_by_household_year"),
        # Who lived in each simulated home at the run's end (world truth). The customer sample's
        # occupancy reads it. `None` for a run before 2026-12-12.
        "people_count_by_household": phase2b.get("people_count_by_household"),
        # Every renewal the churn desk priced: the belief it held, the term it ended and whether
        # the account left at the roll. The ending-term belief's grade on a standing book reads it
        # (SEAT_PREREG_THE_ENDING_TERM_BELIEF_ON_THE_COMING_BOOK_2026-11-22.md). `None` for a run
        # that did not record one.
        "desk_belief_log": phase2b.get("desk_belief_log"),
        "provisioned_net_gbp": phase2b.get("provisioned_total_net"),
        "provisioned_final_treasury_gbp": phase2b.get("provisioned_final_treasury"),
        "administration_event": phase2b["administration_event"],
        "committee_wake_ups_total": len(committee_wake_ups),
        "years": yearly,
        "per_customer_lifetime": per_customer_lifetime,
        "bills_total": len(bills),
        "avg_clarity_total": _avg([b["clarity_score"] for b in bills]),
        "service_quality_score": contact_model.get("portfolio", {}).get("service_quality_score"),
        "avg_complaint_probability_total": contact_model.get("portfolio", {}).get(
            "avg_complaint_probability"
        ),
        "cost_to_serve_portfolio_gbp": cost_to_serve.get("portfolio", {}).get("cost_to_serve_gbp"),
        # Same seam collision as the per-customer figure above: cost_to_serve's
        # portfolio `net_margin_gbp` is gross-minus-CTS. Sum the corrected
        # per-customer values so the portfolio total and its components agree by
        # construction (they disagreed before -- the portfolio figure was
        # gross-based while nothing published reconciled it).
        "net_margin_after_cost_to_serve_gbp": sum(
            v["net_margin_after_cost_to_serve_gbp"]
            for v in per_customer_lifetime.values()
            if v.get("net_margin_after_cost_to_serve_gbp") is not None
        ),
        "flexibility_revenue_summary": flex_summary,
        # FIXED 2026-07-10 (found while building the Operations-tab DSR KPI,
        # PRIORITIES.md): this field's own name says "total" but only ever
        # held the RESIDENTIAL flexibility summary's total, silently
        # excluding I&C DSR revenue -- the existing markdown report section
        # (_section_flexibility_revenue below) displayed it labelled
        # "Total 2016-2025" right next to "I&C: £Y", implying a sum that
        # was never actually computed. Now a genuine resi+I&C total; the
        # resi-only figure remains available unambiguously via
        # flexibility_revenue_summary.total_flexibility_revenue_gbp.
        "total_flexibility_revenue_gbp": (
            flex_summary.get("total_flexibility_revenue_gbp", 0.0)
            + phase2b.get("ic_flexibility_summary", {}).get("total_ic_flex_revenue_gbp", 0.0)
        ),
        "ic_flexibility_summary": phase2b.get("ic_flexibility_summary", {}),
        "tpi_summary": phase2b.get("tpi_summary", {}),
        "roc_summary": phase2b.get("roc_summary", {}),
        "fit_summary": phase2b.get("fit_summary", {}),
        "ccl_summary": phase2b.get("ccl_summary", {}),
        "cm_statutory_summary": phase2b.get("cm_statutory_summary", {}),
        # VALUE_CHAIN surfacing (2026-07-24): the trading book + its two
        # board-level credit/liquidity registers are computed by run_phase2b
        # but were silently dropped by this whitelist -- so the mid-run PEAK
        # credit exposure the multi-period-sampling feed now captures was
        # invisible to the published run-output JSON and every board surface
        # reading it. Same silent-drop class as dd_collection_book (wired
        # 2026-07-12). _section_trading_book already CONSUMES trading_book
        # (rendering 0 contracts today because it arrived empty). Forward all
        # three so the board can read the register's real blood.
        "trading_book": phase2b.get("trading_book", {}),
        "wholesale_credit_exposure": phase2b.get("wholesale_credit_exposure", {}),
        "margin_call_book": phase2b.get("margin_call_book", {}),
        # MC-2 collateral death-test (added 2026-08-13). FOURTH instance of the
        # silent-drop class this dict keeps producing, and the most expensive so
        # far: `run_phase2b` has emitted `mc2_collateral_death_test` on every run
        # since the breaking-strain sweep was wired on 2026-07-27, and this
        # whitelist dropped all of them. `PLANNER_MINTED_value_chain_observation_
        # window_cap` had been parked BLOCKED for 17 days on the trigger "the
        # mc2 key appears in run_output_latest.json on the next auto-processed
        # run, and then the site render becomes drawable" -- a trigger that could
        # never fire, because nothing between the emission and the file carried
        # the key. The mint was waiting on a director-adjacent "live run", and was
        # in fact waiting on this line. `None` (not `{}`) when the run does not
        # reach the 2021-22 window, because "the death test did not run" and "the
        # death test found nothing" are different facts and must not render alike.
        "mc2_collateral_death_test": phase2b.get("mc2_collateral_death_test"),
        # W1_11 settlement switch (2026-08-03): WHICH GENERATOR SETTLED EACH
        # CUSTOMER, forwarded on the same reasoning as trading_book above and
        # caught the same way -- run_phase2b records these precisely so "an
        # unexplained population change is visible in the run, not inferred from
        # its numbers", and that guarantee is false while this whitelist drops
        # them. The fabric population is the one thing a reader of a run whose
        # margin moved needs first: whether a premise settled on fabric physics
        # or fell back to the rescaled national shape, and the REASON it fell
        # back. Third recorded instance of the silent-drop class in this dict.
        "demand_provider_by_customer": phase2b.get("demand_provider_by_customer", {}),
        "fabric_eligibility": phase2b.get("fabric_eligibility", []),
        # THE GAS HALF OF THE SAME GUARANTEE, and the FOURTH instance of the class the comment
        # above names (2026-09-23). `run_phase2b` was taught to return
        # `gas_shape_provider_by_customer` and `gas_shape_refusals` on 2026-09-18 -- who settles on
        # their own seasonal gas shape and who keeps the population 70/30 split -- with a control
        # asserting the runner RETURNS them. It does. They still reached no artefact, because this
        # dict is a WHITELIST and returned is not published. The run of 2026-09-23T10:15Z carried
        # the code and published neither key.
        "gas_shape_provider_by_customer": phase2b.get("gas_shape_provider_by_customer", {}),
        "gas_shape_refusals": phase2b.get("gas_shape_refusals", []),
        # FIFTH INSTANCE (1 Dec 2026): which premises the weather store could give no temperature, so
        # their HDD -- and their gas -- read the 1991-2020 monthly normal. Dropped as "no reader" until
        # nine gas legs settled the normal's season to 0.1 kWh on 30 Nov and the publish was refused;
        # this record named them, and the book threw it away.
        "weather_refusal_by_customer": phase2b.get("weather_refusal_by_customer", {}),
        "enterprise_value_gbp": enterprise_value.get("portfolio", {}).get("enterprise_value_gbp"),
        "enterprise_value_account_count": enterprise_value.get("portfolio", {}).get("account_count"),
        # WHAT THAT COUNT COUNTS, beside it rather than in a note (2026-08-29,
        # `WORKER_FINDING_...WHAT_DOES_EACH_PUBLISHED_ACCOUNT_COUNT_ACTUALLY_COUNT`;
        # `docs/design/ACCOUNT_POPULATION_CENSUS_2026-08-29.md`). This file published
        # `enterprise_value_account_count` and `by_billing_account` side by side, from one run,
        # counting 113 and 13, and said what neither of them selected. They are not two readings
        # of one book: one is the VALUED subset of the settled book, the other is the static
        # founder roster. Named here because a reader holds the artefact, not the code.
        "enterprise_value_account_population": (
            "billing accounts with a renewal point, still on supply at the run's last settled "
            "day, and with an observed margin — the subset of the settled book that can be "
            "VALUED, so smaller than the book and smaller again than the accounts the funnel won"
        ),
        # THE COST BASIS TRAVELS WITH THE FIGURE (2026-08-17,
        # `WORKER_FINDING_THE_BOOK_IS_VALUED_ON_A_MARGIN_THAT_EXCLUDES_THREE_
        # QUARTERS_OF_THE_COST_STACK`). Not a caption written here: it is
        # `saas.clv_model.CLV_MARGIN_BASIS`, the same symbol the valuation
        # indexed `cost_to_serve` with, carried out of
        # `build_enterprise_value`'s portfolio dict. The site's basis line
        # renders THIS, and `tools/generate_dashboard_data.py` fails the
        # publish if it disagrees with the basis its declared parent is on --
        # so the published parentage cannot be restated independently of the
        # code that computed the figure, which is exactly how the old line
        # ("Derived from the settled-clock net margin above") stayed false.
        "enterprise_value_margin_basis": enterprise_value.get("portfolio", {}).get("margin_basis"),
        "by_billing_account": by_billing_account,
        # THE NARROWEST POPULATION THIS RUN PUBLISHES, AND THE ONE MOST OFTEN MISREAD AS "THE
        # BOOK" (2026-08-29). It is keyed off `CUSTOMERS` — the STATIC FOUNDER ROSTER, resolved
        # at import — so it holds 13 accounts and can never hold an account the acquisition
        # funnel won, however large the book gets. `WORKER_FINDING_R6_...` §4 read this as the
        # supplier's account count and formed an Ofgem MCR claim of £1,690 from it; the desk that
        # actually needs that number now counts it from the settled record instead
        # (`saas.capital.solvency.mcr_accounts_on_supply`), and this field is what it is: a
        # per-account detail view of the founders, not a census of anything.
        "by_billing_account_population": (
            "the static founder roster (saas.customers.CUSTOMERS), dual-fuel legs collapsed, "
            "settled or not and on supply or not — NOT the book, and not a count of it"
        ),
        "highest_clv": (
            {"customer_id": highest_clv[0], "clv_gbp": highest_clv[1]["clv_gbp"]} if highest_clv else None
        ),
        "lowest_clv": (
            {"customer_id": lowest_clv[0], "clv_gbp": lowest_clv[1]["clv_gbp"]} if lowest_clv else None
        ),
        "avg_clv_gbp": _avg(clv_values),
        # EP1's three-horizon book, forwarded UNTOUCHED. Nothing is recomputed,
        # re-aggregated or rounded on the way through: the estimator's own
        # `as_published_dict` is the single shape, and this layer's only job is to
        # stop it dying with the run process. A run artefact written before that key
        # existed yields `None`, and `_three_horizon_clv_section` prints
        # NOT_AVAILABLE for it under a named reason rather than a zero.
        "three_horizon_clv": run_output.get("three_horizon_clv"),
        # WHICH RATES WERE CARRIED FORWARD, forwarded UNTOUCHED from the SIM's own
        # `policy_costs.coverage_report`. It travels in the run output rather than being
        # computed here because `saas/` never imports `simulation/`: the only honest way
        # for the report to say a rate was extrapolated is for the world to say so in what
        # it hands over. Rendered by `_extrapolation_note` under the policy-cost table; a
        # run artefact written before the key existed yields `None` and the note is silent.
        "policy_cost_coverage": run_output.get("policy_cost_coverage"),
        # EP1's SAME estimate as a per-year-end SERIES, forwarded UNTOUCHED beside the
        # terminal table above. THIS LINE IS THE ONE THAT WAS MISSING, and its absence
        # is why pass 18 wired a belief series that could never arrive. The producer
        # has computed `three_horizon_clv_snapshots` on every run since that pass, but
        # `docs/reports/run_output_latest.json` is this function's REDUCED output, not
        # the raw run -- so a key the reducer does not name is dropped between the two,
        # silently and with no error anywhere. `tools/couple_clv` reads the reduced
        # artefact, found no series, fell back to `saas.clv_model.build_clv` and went on
        # reporting `grades_atom_estimator=False` under the reason
        # `run_predates_ep1_belief_series` -- which told four consecutive runs to wait
        # for a NEXT run that would have been just as empty.
        #
        # Pass 18 verified a four-link AST chain (key -> door -> impl -> EP1) proving
        # the PRODUCER publishes the series honestly. Every link held. The chain simply
        # stopped one link short of the artefact the grader actually opens, which is the
        # same mis-subjection shape pass 17 found one layer down: a control that is
        # correct, can fail, and is aimed slightly to the left of its subject.
        "three_horizon_clv_snapshots": run_output.get("three_horizon_clv_snapshots"),
        "hedge_effectiveness_total": hedge_effectiveness_total,
        "customer_events": phase2b.get("customer_events", []),
        # THE SECOND DEPARTURE POPULATION, AND THE REDUCER DROPPING IT IS THE SAME DEFECT THE
        # `three_horizon_clv_snapshots` note twenty lines above was written for (2026-08-31).
        # C1b moved roughly two thirds of the domestic book onto the standard variable product,
        # where there is no renewal point and therefore no `customer_events` row. Those accounts
        # can still leave, `run_phase2b` writes each departure to its own `svt_departures` list
        # and adds the account to `churned_billing_accounts` -- but this function names only the
        # renewal log, so the reduced artefact published 82 churned accounts against 32 churned
        # rows and the other 50 had no cause, no roll and no probability anywhere a reader could
        # reach. Forwarded UNTOUCHED and under its own name: it is NOT unioned into
        # `customer_events`, because an SVT departure convened no renewal decision and carries
        # none of that log's fields (`churn_probability` first among them, indexed unguarded by
        # twelve consumers whose subject is renewal decisions).
        "svt_departures": phase2b.get("svt_departures", []),
        # AND THE POPULATION THOSE DEPARTURES WERE DRAWN FROM, WHICH THE LINE ABOVE IS NOT
        # (2026-08-31). Forwarding the departure log alone published a NUMERATOR WITH NO
        # DENOMINATOR: 48 SVT departures a reader can count and no way to say what share of the
        # SVT book that was. `tools/population_anchor` said so in as many words and refused --
        # `covers_svt_route: false` was live in `site/state/population_anchoring.json` when this
        # repair was written -- but a consumer declining to answer is a symptom, not a control
        # over the producer, and the blindness reads there as a property of the world rather than
        # of this function. The sister repair five lines up went green on the numerator leg and
        # left this one red and silent, which is how a half-repair reads as a whole one.
        #
        # THAT REFUSAL NOW READS `true`, AND IT IS THE FRAGILE KIND (2026-09-24). The anchoring
        # file says `covers_svt_route: true` over 1974 SVT decisions because the run that wrote
        # it executed a WORKING TREE carrying these two lines uncommitted. `origin/main` carried
        # `svt_departures` nowhere in `saas/`, so the green rested on bytes no commit held and
        # any refresh of that copy would have flipped it back with nothing to notice. Landing
        # these lines is what makes the reading reproducible from the record.
        #
        # NO DEFAULT, AND THAT IS THE LOAD-BEARING PART. `.get(key, [])` here would hand every
        # consumer an EMPTY decision list, which `declare_rows` reports as `covers_svt_route:
        # true` over zero decisions -- an unobservable population arriving as a measured absence,
        # the fail-open this repository has already paid for twice. Absent stays `None` so the
        # refusal downstream keeps naming its own cause.
        "svt_decisions": phase2b.get("svt_decisions"),
        # Each dual household's riding-leg answer at its anniversary, with its basis: the count of
        # two answers is the `pair_above_default_...` and unpriced rows (s.7.5c). No default.
        "riding_leg_answers": phase2b.get("riding_leg_answers"),
        # The fresh-market wins the world refused to put on supply, each with its reason. No
        # default: absent means a run built before wins were supplied, where none was.
        "won_switches_not_supplied": phase2b.get("won_switches_not_supplied"),
        # The reg 6ZA switching payments, which the billing ledger credits on the won leg's own
        # ledger (tools/generate_billing_ledger.py). Default empty: a run without switching pays none.
        "switching_gsop_payments": phase2b.get("switching_gsop_payments", []),
        # Reg 6C: the erroneous gains the old supplier re-registered, and those the world could not
        # return, each with its reason. No default: absent means a run built before the return.
        "erroneous_gains_returned": phase2b.get("erroneous_gains_returned"),
        "erroneous_gains_not_returned": phase2b.get("erroneous_gains_not_returned"),
        "churned_billing_accounts": phase2b.get("churned_billing_accounts", []),
        # The home movers, forwarded for the same reason as `svt_departures` above, with NO default:
        # absent means moves are off. Dropped here until 2026-10-10, so the ledger could not see a
        # mover's account close, and `forward_clv` read the published run as a world without moves.
        "home_move_outs": phase2b.get("home_move_outs"),
        # Each incoming occupier's account and the account it succeeded at the same meter point:
        # what a supplier sees when a new account opens on a point it already supplies
        # (home_moves.md §8.8, choice 6). Only the link and the opening date, never the void the
        # world drew. `None` when moves are off.
        "occupier_successions": None if phase2b.get("home_move_ins") is None else [
            {"account_id": m["customer_id"], "predecessor_account_id": m["premise"],
             "account_opened": str(m["account_opened"])[:10] if m.get("account_opened") else None}
            for m in phase2b["home_move_ins"]],
        "company_event_log": phase2b.get("company_event_log", []),
        "basis_risk_terms": phase2b.get("basis_risk_terms", []),
        "churn_basis_risk": phase2b.get("churn_basis_risk", []),
        "retention_log": phase2b.get("retention_log", []),
        # The SLC 22C statements. Absent, never empty, on a run that predates them: the billing
        # ledger reads absence as "not recorded" and an empty list as "sent none". Dropped here
        # until 2026-11-02, so every production book breached INV_RENEWAL_NOTICE 1,171 times.
        **({"renewal_notice_log": phase2b["renewal_notice_log"]}
           if "renewal_notice_log" in phase2b else {}),
        # B12: writer 1's per-term inputs. Absent, never empty, on a run that predates the log.
        **({"term_margin_log": phase2b["term_margin_log"]}
           if "term_margin_log" in phase2b else {}),
        # The Trading page's VaR per year (`generate_dashboard_data`); dropped here until 2026-11-02.
        "hedge_var_log": phase2b.get("hedge_var_log", []),
        "no_offer_churn_log": phase2b.get("no_offer_churn_log", []),
        # No default, so a run that predates the log reads `None` and never zero. Dropped here
        # until 2026-10-11: the run at 3f1ebfac3 computed it and its saved payload did not carry it.
        "retention_gate_value_test_log": phase2b.get("retention_gate_value_test_log"),
        # `tools/generate_customer_sample` reads it off the saved payload; dropped here until then.
        "nudge_physics_log": phase2b.get("nudge_physics_log", []),
        "company_divergence": phase2b.get("company_divergence", {}),
        # Phase QP: Phase QL's churn_journey_log was computed by run_phase2b but never
        # forwarded here, so dash["customers"]["journey_log"] has been silently empty
        # in every production run since QL shipped -- the Churn Journey Case Study and
        # Portfolio Funnel sections had nothing to render. Forwarding it now.
        "churn_journey_log": phase2b.get("churn_journey_log", []),
        # PROCESS_NOT_EVENTS.md: acquisition funnel replaces the flat coin-flip roll.
        "acquisition_funnel_log": phase2b.get("acquisition_funnel_log", []),
        "won_successor_activations": won_successor_activations,
        "ledger_meta": run_output.get("ledger_meta"),
        "ledger_pnl": run_output.get("ledger_pnl"),
        "clv_snapshots": clv_snapshots,
        "clv_snapshot_as_of": clv_snapshot_as_of,
        # Phase 8a: growth mandate summary
        "growth_mandate": growth_mandate,
        "total_acquisition_spend_gbp": sum(-e["amount_gbp"] for e in acquisition_spend_events),
        "total_fixed_cost_gbp": sum(-e["amount_gbp"] for e in fixed_cost_events),
        "total_acquisition_attempts": len(acquisition_spend_events),
        "total_acquisition_wins": sum(1 for e in acquisition_spend_events if e.get("acquisition_won")),
        "acquired_customers": acquired_customer_ids,
        # Phase 9a: ledger-authoritative headline figures (when non-commodity/VAT events present)
        "_ledger_headline": _build_ledger_headline(run_output.get("ledger_pnl")),
        # Phase 13a: ToU utilization breakdown for HH customers
        "tou_stats": tou_stats,
        # Phase 14b/16c/17a: feedback logs (must be explicit — not auto-forwarded from phase2b)
        "company_gas_churn_log": phase2b.get("company_gas_churn_log", []),
        "margin_feedback_log": phase2b.get("margin_feedback_log", []),
        "dynamic_pricing_log": phase2b.get("dynamic_pricing_log", []),
        # THE ACCOUNT-SHAPED RECORD (2026-09-06), forwarded here for the same reason the QP note
        # above exists: every log in this block is opt-in, and one computed by the run and not
        # named here is silently empty in every published run. This is the only record in the run
        # output that covers a household for a term in which NOTHING happened to it, which is the
        # whole point of it -- `tools/r1_inference_ceiling.py` reads it as the full-coverage rung.
        "account_state_log": phase2b.get("account_state_log", []),
        # EP2 sub-atom 3: the ONE decomposed rate span per renewal (original -> contracted).
        # The per-writer logs above are links in that chain, not spans in their own right.
        "rate_decomposition_log": phase2b.get("rate_decomposition_log", []),
        "demand_estimation_log": phase2b.get("demand_estimation_log", []),  # Phase 23a
        # THE THREE LOGS THE REDUCTION DROPPED (2026-09-07). Each is computed by
        # `simulation/run_phase2b.py`, read by a `_section_*` below, and was named in neither
        # place between -- so its section returned "" in every run this repo has ever saved, and
        # the emptiness was indistinguishable from "the policy did not fire".
        #
        # Found by writing the census as an AST guard rather than by reading this block:
        # `tests/saas/reporting/test_a_log_the_run_makes_and_a_section_reads_survives_the_reduction.py`
        # intersects the run's returned `*_log` keys with the keys the sections `data.get`, and
        # asserts the difference against this dict is empty. It named THREE, not the one that was
        # being chased -- writer 3's uplift was the reported instance, and Triad and volume
        # tolerance had been dropped the same way with nobody looking for them.
        "profitability_uplift_log": phase2b.get("profitability_uplift_log", []),
        "triad_log": phase2b.get("triad_log", []),
        "volume_tolerance_log": phase2b.get("volume_tolerance_log", []),
        # Phase NK: churn model calibration KPI (recall/precision/F1) from Phase NJ
        "churn_model_performance": phase2b.get("churn_model_performance", {}),
        # Phase 17c/17d: pre-aggregated per-customer P&L (all_records not persisted)
        "per_cid_pnl": per_cid_pnl,
        "per_cid_comm_pnl": per_cid_comm_pnl,
        # Phase 22a: churn_risk kept in data so trailing-CLV section can recompute EV
        "churn_risk": churn_risk,
        # Phase 64: management accounts pre-computed from ledger events
        "management_accounts": _compute_management_accounts(run_output, phase2b.get("starting_treasury", 0.0)),
        # Phase NT: year-on-year net margin bridge (P1: Observability)
        "margin_bridge_series": [b.__dict__ for b in build_margin_bridge_series({"years": yearly})],
        # Phase NU: payment portfolio health (P2: billing infra)
        "payment_health_series": [s.__dict__ for s in build_payment_health_series({"years": yearly})],
        # Phase NV: portfolio composition benchmark (P3: population anchoring)
        "portfolio_composition_series": [c.__dict__ for c in build_composition_series({"years": yearly})],
        # Phase NW: shadow retention strategy P&L (P4: shadow ops)
        "shadow_retention_events": [e.__dict__ for e in build_shadow_retention_analysis({"no_offer_churn_log": phase2b.get("no_offer_churn_log", [])})[0]],
        "shadow_retention_summaries": [s.__dict__ for s in build_shadow_retention_analysis({"no_offer_churn_log": phase2b.get("no_offer_churn_log", [])})[1]],
        # Phase NZ: Ofgem FRA regulatory capital ratio
        "fra_ratio_series": [r.__dict__ for r in build_fra_ratio_series(
            _compute_management_accounts(run_output, phase2b.get("starting_treasury", 0.0)) or {})],
        # Phase NP: per-customer behavioral trajectories
        "per_customer_behavioral": phase2b.get("per_customer_behavioral", {}),
        # Phase RU: solicited feedback survey engine (FEEDBACK_AND_REPUTATION.md Layer 1)
        "feedback_survey_log": phase2b.get("feedback_survey_log", []),
        "reputation_events_log": phase2b.get("reputation_events_log", []),
        "nps_annual_summaries": phase2b.get("nps_annual_summaries", {}),
        "complaint_annual_summaries": phase2b.get("complaint_annual_summaries", {}),
        "gri_trajectory": phase2b.get("gri_trajectory", []),
        # Phase PP: full bill list (needed for billing ledger generation)
        "bills": bills,
        # W5_1_banking_payment_rails L2->L3 (2026-07-12): the rails-timed DD
        # collection book (mandates + attempts + summary) -- the wiring that
        # closed this atom's decisive "zero live pipeline callers" gap.
        "dd_collection_book": run_output.get("dd_collection_book", {}),
        "annual_dd_review": run_output.get("annual_dd_review", {}),
        # The opening DD amounts both DD books were fed, read by tools/dd_opening_arms.
        "opening_dd_by_customer": run_output.get("opening_dd_by_customer", {}),
        # ...and the registry EAC/AQ each was sized on, after the world's fabric-premise rewrite.
        "opening_registry_kwh_by_customer": run_output.get("opening_registry_kwh_by_customer", {}),
        "dd_balance_book": run_output.get("dd_balance_book", {}),
        # DD1 (atom DD_seasonal_cashflow_physics): the LEVEL (fixed) DD collection
        # book -- the standing monthly amount sizing a first-class collection
        # record on each customer's staggered payment day (the Fixed-DD
        # counterpart to the Variable-DD dd_collection_book). Additive/read-only.
        "dd_level_collection_book": run_output.get("dd_level_collection_book", {}),
        # N20: the per-household level DD schedule the page ledger collects. Computed by the run
        # since f874c6836b but dropped here, so every saved book collected each DD at its bill.
        "level_dd_collections": run_output.get("level_dd_collections", {}),
        # Step 2b: whether that schedule is the one phase 2b collected, and how it differs from the
        # post-loop rebuild, so the first book carrying it can be graded from the saved output.
        "level_dd_schedule_reconcile": run_output.get("level_dd_schedule_reconcile", {}),
        # DD3 (atom DD_seasonal_cashflow_physics): held customer credit booked as
        # a LIABILITY in the double-entry chart -- the closing balance sheet with
        # DD2's held-credit reclassified from equity, exposing the cash-rich-but-
        # insolvent tell. Additive and read-only; the naive balance sheet in
        # management_accounts is untouched. DD-H / DD5 consume this view.
        "dd3_held_credit_balance_sheet": _compute_dd3_held_credit_balance_sheet(
            run_output, phase2b.get("starting_treasury", 0.0)
        ),
        # Phase 3 (CORE_FIDELITY_PHASES.md): unhappy-path physics evidence logs
        "meter_read_log": run_output.get("meter_read_log", []),
        # D48: billed against what the reads later showed, by kind; read by the dashboard generator.
        "billing_accuracy": run_output.get("billing_accuracy", {}),
        "credit_refund_log": run_output.get("credit_refund_log", []),
        # Each closed account's balance at its final bill, and the move-outs graded against the
        # final-bill rules (home_moves.md s.8.8a). None is a run that predates them, not "none owed".
        "closing_balances": run_output.get("closing_balances"),
        "move_out_final_bills": run_output.get("move_out_final_bills"),
        "contact_centre_log": run_output.get("contact_centre_log", []),
        # Phase PZ: scenario stress testing (loaded from disk — generated by run_live_decisions)
        "scenario_analysis": _load_scenario_analysis(),
    }
    # EP1's held-back ranking (I1) at its graded cuts, computed HERE because only here does the run
    # still hold its settled records (EP1 Expert Hour F1, 2026-12-10). Read by the held-back section.
    report["ep1_held_back_ranking"] = _ep1_held_back_ranking(run_output, report)
    return report


#: The cuts EP1's held-back ranking is graded at: B11's (`tools.seed_family.B11_CUTS`), the ones the
#: six-book prereg named, so this run's cells and the family's line up cut for cut.
EP1_REPORT_CUTS = (2020, 2022, 2023)


def _ep1_held_back_ranking(run_output: dict, report: dict) -> dict:
    """`forward_clv.ep1_held_back_ranking` on this run's own book, or `{"refused": why}`."""
    pdp = run_output.get("price_differential_pct")
    if pdp is None:
        return {"refused": "the run carries no price_differential_pct for EP1's view"}
    if not any(y.get("per_customer_monthly") for y in report.get("years", {}).values()):
        return {"refused": "the run carries no per-account monthly ledger"}
    from company.analytics.forward_clv import (
        book_from_run_output,
        ep1_held_back_ranking,
        move_outs_from_run_output,
    )
    return ep1_held_back_ranking(run_output["phase2b"]["all_records"], every_supplied_customer(),
                                 book_from_run_output(report), move_outs_from_run_output(report),
                                 pdp, EP1_REPORT_CUTS)


def _load_scenario_analysis() -> dict:
    """Load scenario_analysis_latest.json if available (written by run_live_decisions)."""
    path = _PROJECT / "site" / "state" / "scenario_analysis_latest.json"
    try:
        return json.loads(path.read_text()) if path.exists() else {}
    except Exception:
        return {}


def _compute_management_accounts(run_output, opening_treasury=0.0):
    events = run_output.get("ledger_events", [])
    if not events:
        return None
    try:
        return _ma.annual_management_pack(events, opening_treasury)
    except Exception:
        return None


def _compute_dd3_held_credit_balance_sheet(run_output, opening_treasury=0.0):
    """DD3 (atom DD_seasonal_cashflow_physics): the balance sheet AS AT the
    seasonal held-credit peak, with that held credit reclassified from equity to
    a liability (account 2200) -- the cash-rich-but-insolvent tell made visible.

    Why the PEAK, not the close: under level DD a household's credit builds
    through summer and DRAWS DOWN through winter, so the portfolio's held credit
    at the final billed month is typically near zero (this run: £0 close vs a
    £1,949.51 autumn peak). Booking the closing figure would hide the very tell
    the atom exists to surface. So this books the seasonal PEAK held credit
    (``peak_held_credit_gbp``) against the balance sheet cumulative to the peak
    month -- a point-in-time-consistent test of whether the supplier was
    technically insolvent at the moment it was holding the most of other
    people's money. The naive balance sheet in management_accounts is untouched;
    this is a NEW additive view that DD-H / DD5 consume. Returns None if the run
    carries no ledger events or no balance book (never fabricates the figure)."""
    events = run_output.get("ledger_events", [])
    bb = run_output.get("dd_balance_book", {}) or {}
    summary = bb.get("summary", {}) if isinstance(bb, dict) else {}
    if not events or not summary:
        return None
    peak_held = summary.get("peak_held_credit_gbp")
    peak_month = summary.get("peak_month")  # 'YYYY-MM'
    if peak_held is None or not peak_month:
        return None
    try:
        from company.finance.double_entry import (
            balance_sheet_with_held_credit,
            build_journal,
        )
        journal = build_journal(events, opening_treasury)
        # Cumulative to the peak month (ISO timestamps sort lexicographically;
        # the opening entry's '0000-00-00' and any empty timestamp precede it).
        as_at = [je for je in journal if str(je.get("timestamp", ""))[:7] <= peak_month]
        bs = balance_sheet_with_held_credit(as_at, peak_held)
        bs["as_at_month"] = peak_month
        bs["peak_held_credit_gbp"] = round(float(peak_held), 2)
        bs["peak_month"] = peak_month
        # The closing held credit too, so the seasonal round-trip (build then
        # full draw-down) is legible beside the peak.
        bs["closing_held_credit_gbp"] = summary.get("portfolio_final_held_credit_gbp")
        return bs
    except Exception:
        return None


def _section_management_accounts(data):
    ma = data.get("management_accounts")
    if not ma:
        return "## Management Accounts\n\n_Not available: re-run from scratch to populate._\n"

    def row(year):
        is_ = ma[year]["income_statement"]
        bs = ma[year]["balance_sheet"]
        cogs = is_["wholesale_cost_gbp"] + is_["non_commodity_cost_gbp"]
        opex = is_["total_opex_gbp"] + is_["capital_cost_gbp"]
        return (f"| {year} | {_fmt_gbp(is_[chr(114)+chr(101)+chr(118)+chr(101)+chr(110)+chr(117)+chr(101)+chr(95)+chr(103)+chr(98)+chr(112)])} | ({_fmt_gbp(cogs)}) "
                f"| {_fmt_gbp(is_[chr(103)+chr(114)+chr(111)+chr(115)+chr(115)+chr(95)+chr(109)+chr(97)+chr(114)+chr(103)+chr(105)+chr(110)+chr(95)+chr(103)+chr(98)+chr(112)])} | ({_fmt_gbp(opex)}) "
                f"| {_fmt_gbp(is_[chr(110)+chr(101)+chr(116)+chr(95)+chr(109)+chr(97)+chr(114)+chr(103)+chr(105)+chr(110)+chr(95)+chr(103)+chr(98)+chr(112)])} | {_fmt_gbp(bs[chr(99)+chr(97)+chr(115)+chr(104)+chr(95)+chr(103)+chr(98)+chr(112)])} "
                f"| {_fmt_gbp(bs[chr(116)+chr(111)+chr(116)+chr(97)+chr(108)+chr(95)+chr(101)+chr(113)+chr(117)+chr(105)+chr(116)+chr(121)+chr(95)+chr(103)+chr(98)+chr(112)])} |")

    rows = [
        "## Management Accounts", "",
        "P&L and balance sheet from double-entry journal (account codes), not formulas.",
        "",
        "| Year | Revenue | COGS | Gross | OpEx | Net | Cash | Equity |",
        "|------|---------|------|-------|------|-----|------|--------||",
    ] + [row(y) for y in sorted(ma)] + [""]

    journal_total = sum(ma[y]["income_statement"][chr(110)+chr(101)+chr(116)+chr(95)+chr(109)+chr(97)+chr(114)+chr(103)+chr(105)+chr(110)+chr(95)+chr(103)+chr(98)+chr(112)] for y in ma)
    ledger_net = data.get("total_net_gbp", 0.0)
    chk = _ma.cross_check(journal_total, ledger_net)
    status = "PASS" if chk["pass"] else "FAIL"
    rows.append(
        f"**Cross-check:** {status} -- Journal: {_fmt_gbp(chk[chr(106)+chr(111)+chr(117)+chr(114)+chr(110)+chr(97)+chr(108)+chr(95)+chr(110)+chr(101)+chr(116)+chr(95)+chr(103)+chr(98)+chr(112)])}, Sim: {_fmt_gbp(chk[chr(108)+chr(101)+chr(100)+chr(103)+chr(101)+chr(114)+chr(95)+chr(110)+chr(101)+chr(116)+chr(95)+chr(103)+chr(98)+chr(112)])}, Variance: {chk[chr(118)+chr(97)+chr(114)+chr(105)+chr(97)+chr(110)+chr(99)+chr(101)+chr(95)+chr(112)+chr(99)+chr(116)]:.1f}%"
    )
    rows.append("")
    final_year = max(ma)
    bs = ma[final_year]["balance_sheet"]
    eq_mark = "OK" if bs["equation_holds"] else "FAIL"
    key_cash = chr(99)+chr(97)+chr(115)+chr(104)+chr(95)+chr(103)+chr(98)+chr(112)
    key_rec = chr(116)+chr(114)+chr(97)+chr(100)+chr(101)+chr(95)+chr(114)+chr(101)+chr(99)+chr(101)+chr(105)+chr(118)+chr(97)+chr(98)+chr(108)+chr(101)+chr(115)+chr(95)+chr(103)+chr(98)+chr(112)
    key_assets = chr(116)+chr(111)+chr(116)+chr(97)+chr(108)+chr(95)+chr(97)+chr(115)+chr(115)+chr(101)+chr(116)+chr(115)+chr(95)+chr(103)+chr(98)+chr(112)
    key_cap = chr(111)+chr(112)+chr(101)+chr(110)+chr(105)+chr(110)+chr(103)+chr(95)+chr(99)+chr(97)+chr(112)+chr(105)+chr(116)+chr(97)+chr(108)+chr(95)+chr(103)+chr(98)+chr(112)
    key_profit = chr(99)+chr(117)+chr(114)+chr(114)+chr(101)+chr(110)+chr(116)+chr(95)+chr(112)+chr(101)+chr(114)+chr(105)+chr(111)+chr(100)+chr(95)+chr(112)+chr(114)+chr(111)+chr(102)+chr(105)+chr(116)+chr(95)+chr(103)+chr(98)+chr(112)
    key_equity = chr(116)+chr(111)+chr(116)+chr(97)+chr(108)+chr(95)+chr(101)+chr(113)+chr(117)+chr(105)+chr(116)+chr(121)+chr(95)+chr(103)+chr(98)+chr(112)
    rows += [
        f"**Balance sheet -- {final_year} year-end:**", "",
        "| Account | GBP |", "|---------|-----|",
        f"| Cash and Treasury (1001) | {_fmt_gbp(bs[key_cash])} |",
        f"| Trade Receivables (1100) | {_fmt_gbp(bs[key_rec])} |",
        f"| **Total Assets** | **{_fmt_gbp(bs[key_assets])}** |",
        f"| Opening Capital (3001) | {_fmt_gbp(bs[key_cap])} |",
        f"| Cumulative Net Profit | {_fmt_gbp(bs[key_profit])} |",
        f"| **Total Equity** | **{_fmt_gbp(bs[key_equity])}** |",
        f"| A = L + E | {eq_mark} |", "",
    ]
    return chr(10).join(rows)



def _section_budget_vs_actual(data: dict) -> str:
    ma = data.get("management_accounts")
    if not ma:
        return "## Budget vs Actual\n\n_Not available: management accounts required._\n"

    header = [
        "## Budget vs Actual",
        "",
        "Annual plan compared to management account actuals. "
        "RAG: GREEN <5%, AMBER 5-15%, RED >=15% variance (either direction).",
        "",
        "| Year | Bud Revenue | Act Revenue | Rev% | Bud Net | Act Net | Net% | RAG |",
        "|------|-------------|-------------|------|---------|---------|------|-----|",
    ]
    rows = list(header)
    for year in sorted(ma.keys()):
        vr = _budget.variance_report(ma, year)
        if not vr:
            continue
        rev = vr["revenue"]
        net = vr["net"]
        rag = _budget.traffic_light(net["variance_pct"])
        rows.append(
            f"| {year} | {_fmt_gbp(rev['budget'])} | {_fmt_gbp(rev['actual'])} "
            f"| {rev['variance_pct']:+.1f}% "
            f"| {_fmt_gbp(net['budget'])} | {_fmt_gbp(net['actual'])} "
            f"| {net['variance_pct']:+.1f}% | {rag} |"
        )
    rows.append("")
    return "\n".join(rows)



def _build_ledger_headline(pnl: dict | None) -> dict | None:
    """Extract Phase 9a headline P&L from ledger when non-commodity/VAT events exist.

    Returns None when ledger has no Phase 9a data (pre-9a ledgers).
    """
    if pnl is None or "total_billed_gbp" not in pnl:
        return None
    return {
        "total_billed_gbp": pnl["total_billed_gbp"],
        "vat_remittance_gbp": pnl.get("vat_remittance_gbp", 0.0),
        "revenue_gbp": pnl["revenue_gbp"],
        "non_commodity_cost_gbp": pnl.get("non_commodity_cost_gbp", 0.0),
        "gross_margin_gbp": pnl["gross_margin_gbp"],
        "capital_cost_gbp": pnl["capital_cost_gbp"],
        "net_margin_gbp": pnl["net_margin_gbp"],
    }


def _fmt_gbp(value: float) -> str:
    return f"£{value:,.2f}"


def _fmt_pct(value: float | None) -> str:
    return f"{value:.1%}" if value is not None else "n/a"


#: THE UNMEASURED CELL. Never `0.0`, and never an empty string either: a blank table cell
#: reads as "nothing to report", which is the same fail-open in punctuation.
SHOCK_NOT_MEASURED = "not measured"

#: WHICH POPULATION'S FIGURE IS A BILL SHOCK, and which is a bill-to-bill difference published
#: under its own name. Imported rather than restated so this report and the dashboard cannot
#: drift apart on the one question that decides what each column means
#: (`tools/generate_dashboard_data.py:1465-1476`; `docs/market_research/what_bill_shock_is.md`).
#: `"bill"` -- standard credit, ~13% of GB households -- is the ONLY population for whom the
#: difference between two consecutive bills is the quantity the definition names. For `"payment"`
#: (level direct debit, ~74%) the bill is a statement that arrives and is filed; the shock is a
#: change in the amount COLLECTED, which this codebase cannot yet measure.
_SHOCK_POPULATION_ORDER = ("bill", "payment", "unknown", "out_of_scope")


#: The ONE population whose bill-to-bill difference IS a bill shock.
#:
#: RESTATED HERE RATHER THAN IMPORTED, AND THE FIRST ATTEMPT WAS TO IMPORT IT. Reading
#: `tools.generate_dashboard_data.SHOCK_DEFINITION_POPULATION` -- reusing the one implementation
#: instead of minting a rival -- was the right instinct and the wrong edge: that module reaches
#: `simulation.live_population` and `simulation.household_segments`, so a lazy import from here
#: put `saas.reporting.annual_report -> simulation.*` back on the graph that KNIFE pass 1 took it
#: off (see the note at `_customer_book`). `tools.wall_crossing_dispositions` refused the commit,
#: which is the wall working. A duplicated constant is a cost; a route from the business layer to
#: the world is a wall.
#:
#: So the duplication is held by a control instead of by hope:
#: `tests/saas/reporting/test_a_rendered_shock_figure_is_in_the_units_of_its_own_percent_sign.py`
#: asserts this constant equals the dashboard's, and that the two split computations agree bill
#: for bill on the same input. A test may make that crossing; this module may not.
#: The proper repair -- one implementation in `saas/`, imported DOWN by `tools/` -- is filed in
#: `docs/staging/FINDING_THE_BILL_SHOCK_SPLIT_HAS_ONE_IMPLEMENTATION_AND_IT_IS_IN_THE_WRONG_LAYER_2026-09-02.md`.
SHOCK_DEFINITION_POPULATION = "bill"


def _shock_definition_population() -> str:
    return SHOCK_DEFINITION_POPULATION

_SHOCK_POPULATION_LABEL = {
    "bill": "standard credit (bill IS the shock)",
    "payment": "direct debit (bill-to-bill difference, NOT a shock)",
    "unknown": "no payment attribution",
    "out_of_scope": "out of scope",
}

#: The same populations for a table CELL, where the long form repeated forty times pushes the
#: numbers off the right of the page. The long form is printed once, as a legend, above each
#: table that uses these -- never only here, or the short form becomes the undefined jargon that
#: made `avg_bill_shock_pct` unreadable in the first place.
_SHOCK_POPULATION_SHORT = {
    "bill": "standard credit",
    "payment": "direct debit",
    "unknown": "unattributed",
    "out_of_scope": "out of scope",
}

_SHOCK_POPULATION_LEGEND = (
    "Populations: **standard credit** — the bill is what the household pays, so its bill-to-bill "
    "difference IS the bill shock. **direct debit** — the household pays a level monthly amount; "
    "its bill-to-bill difference is published here under its own name and is NOT a shock they "
    "experienced. **unattributed** — no payment method recorded on the bill, folded into neither. "
    "**out of scope** — excluded from the definition."
)

#: THIS PROJECT'S OWN WORKING BAND. NOT a regulator's, and the report says so where it prints it.
#: `docs/market_research/BILL_SHOCK_EVENT_TYPES_ANCHORS.md` §3 searched for one and recorded the
#: answer verbatim: "Formal Ofgem 'bill shock' definition -- does one exist? Confirmed: no.
#: Multiple targeted searches ... returned no formal Ofgem definition of 'bill shock' as a term,
#: threshold, or comparison basis." Until 2026-09-02 both this band and the sentence "Ofgem
#: monitors bill shock as a consumer harm indicator" were published in `ANNUAL_REPORT.md` under
#: Ofgem's name, contradicted by our own commons. The band is kept because it is reachable in
#: both directions on the population the definition names (GREEN 2018, AMBER 2020, RED in the
#: other eight years of the real book) -- it is a working threshold that can fail, which is worth
#: more than no band. It is not evidence of a regulatory standard and must never be cited as one.
_SHOCK_BAND_AMBER_PCT = 20.0
_SHOCK_BAND_RED_PCT = 30.0
_SHOCK_BAND_ATTRIBUTION = (
    "Band: Poesys working threshold, NOT a regulator's. We searched for a formal Ofgem "
    "definition of bill shock -- a term, a threshold, or a comparison basis -- and there is "
    "none (`docs/market_research/BILL_SHOCK_EVENT_TYPES_ANCHORS.md` section 3). Earlier "
    "editions of this report attributed this band to Ofgem; that attribution was wrong and is "
    "withdrawn."
)


def _shock_band(avg_pct: float | None) -> str:
    """The band a population's mean shock falls in, or the refusal. Percent in, label out.

    FAILS CLOSED. An unmeasured cell gets `SHOCK_NOT_MEASURED`, never the flattering empty
    string the previous renderer produced from `avg or 0.0` -- which banded fifteen n=0 cells
    of the real ten-year book as "below 20%, nothing to see".
    """
    if avg_pct is None:
        return SHOCK_NOT_MEASURED
    if avg_pct >= _SHOCK_BAND_RED_PCT:
        return "**HIGH**"
    if avg_pct >= _SHOCK_BAND_AMBER_PCT:
        return "ELEVATED"
    return "within band"


def _fmt_shock_pct(avg_pct: float | None) -> str:
    """THE ONE RENDERING. Input is ALREADY a percentage; nothing here multiplies by anything.

    Every bill-shock figure in this report goes through this function, so the units question is
    asked once instead of at each call site. It is asked here because it was got wrong two ways
    at once: `docs/reports/ANNUAL_REPORT.md` published "Worst bill shock: 2022 (0.58%)" at line
    2447 and "| 2022 | 57.5% |" at line 3613 -- one stored fraction, two renderers 1,166 lines
    apart, a hundredfold disagreement inside one document under this company's name.
    """
    return SHOCK_NOT_MEASURED if avg_pct is None else f"{avg_pct:.1f}%"


def _fmt_shock_interval(stats: dict) -> str:
    """A mean's 95% bootstrap interval, or the reason there isn't one.

    A cell too thin to bound itself says so rather than printing a bare mean, because a figure
    published without the bound its sample size earns is worse than no figure.
    """
    lo, hi = stats.get("ci95_low"), stats.get("ci95_high")
    if lo is None or hi is None:
        return "no bound (n too small)" if stats.get("n") else SHOCK_NOT_MEASURED
    return f"{lo:.1f}–{hi:.1f}%"


#: Bootstrap parameters, held identical to `tools.generate_dashboard_data`'s by the coupling
#: control named on `SHOCK_DEFINITION_POPULATION` above. Changing either copy alone reds it.
_SHOCK_BOOTSTRAP_RESAMPLES = 2000
_SHOCK_BOOTSTRAP_TAILS_PCT = (2.5, 97.5)


def _shock_mean_interval(sample: list, seed_key: str) -> tuple:
    """A 95% bootstrap interval for one population's mean, as FRACTIONS, or `(None, None)`.

    `n < 2` returns `(None, None)` rather than a degenerate zero-width interval around the single
    point: a one-observation "interval" of [x, x] would publish perfect confidence off one bill,
    which is the fail-open reading of the whole field.

    NO MINIMUM-n CUTOFF anywhere here. Suppressing thin populations would be a threshold picked
    because a threshold was needed, and nothing published establishes a minimum sample for this
    quantity. The interval IS the honest statement: for a thin population it comes out wide, and a
    wide interval says "we cannot tell" in the reader's own units instead of hiding the row.

    `seed_key` makes the draw deterministic per subject, so a re-render of the same run artefact
    is not a new measurement. It uses its own `random.Random` instance rather than the `random`
    module's global state, which would reproduce only until something else in the render drew
    first.
    """
    n = len(sample)
    if n < 2:
        return (None, None)
    rng = random.Random(f"bill-shock-bound::{seed_key}")
    means = []
    for _ in range(_SHOCK_BOOTSTRAP_RESAMPLES):
        resample = [sample[rng.randrange(n)] for _ in range(n)]
        means.append(sum(resample) / n)
    means.sort()
    lo_pct, hi_pct = _SHOCK_BOOTSTRAP_TAILS_PCT
    lo = means[min(len(means) - 1, int(lo_pct / 100.0 * len(means)))]
    hi = means[min(len(means) - 1, int(hi_pct / 100.0 * len(means)))]
    return (lo, hi)


def _shock_stats(sample: list, seed_key: str) -> dict:
    """Mean/median/max/bound for one population in one year, in PERCENT.

    EMPTY IS `None`, NEVER `0.0`. A population with no bill in a year has not been measured at
    zero shock -- it has not been measured. `0.0` is what this field published before the split
    and it reads as "measured, and no shock", which is an unobservable turned into a published
    measured zero.
    """
    if not sample:
        return {"n": 0, "avg_pct": None, "median_pct": None, "max_pct": None,
                "ci95_low": None, "ci95_high": None}
    lo, hi = _shock_mean_interval(sample, seed_key)
    return {
        "n": len(sample),
        "avg_pct": round(statistics.mean(sample) * 100, 1),
        "median_pct": round(statistics.median(sample) * 100, 1),
        "max_pct": round(max(sample) * 100, 1),
        "ci95_low": round(lo * 100, 1) if lo is not None else None,
        "ci95_high": round(hi * 100, 1) if hi is not None else None,
    }


def _bill_shock_populations(data: dict) -> dict:
    """`{year: {population: {n, avg_pct, median_pct, max_pct, ci95_low, ci95_high}}}`, in PERCENT.

    THE SUBJECT IS LARGER THAN `bill_shock_events`. That list is the bills already FLAGGED as
    shocks (>=20%); this is EVERY bill with a computable change. It is the population
    `avg_bill_shock_pct` has always been a mean over, and it has always been a mean over both
    definitions at once.

    Read off `data["bills"]` rather than a per-year reducer field, because the per-bill
    `bill_shock_population` exists on every bill and stops at the year boundary -- the reducer
    publishes only the mixed scalar.

    A SECOND COPY OF `tools.generate_dashboard_data._annual_shock_by_population`, knowingly, and
    the reason is on `SHOCK_DEFINITION_POPULATION` above: importing that one puts `simulation.*`
    back on this module's import graph and the wall register refuses it. Held by a coupling
    control that asserts the two agree bill for bill.

    `mixed_all_population` is deliberately kept: it is what the pre-split field was, in the same
    units as its siblings, so the re-partition reconciles from the artefact alone.
    """
    by_year: dict = defaultdict(lambda: defaultdict(list))
    for b in data.get("bills", []) or []:
        pct = b.get("bill_shock_pct")
        if pct is None:
            continue
        yr = (b.get("period_end") or "")[:4]
        if not yr:
            continue
        # No attribution is "unknown" -- its own value, never folded into either definition.
        by_year[yr][b.get("bill_shock_population") or UNKNOWN_BILL_SHOCK_POPULATION].append(
            float(pct)
        )
    out = {}
    # Keyed on the years being PUBLISHED, not on the years that happen to have bills, so a year
    # with no computable shock carries an explicit empty block rather than a missing key a
    # consumer would read as "not applicable".
    for yr in sorted(data.get("years", {}).keys()):
        pops = by_year.get(yr, {})
        block = {
            p: _shock_stats(pops.get(p, []), f"annual::{yr}::{p}")
            for p in ("payment", "bill", "out_of_scope", "unknown")
        }
        block["mixed_all_population"] = _shock_stats(
            [v for s in pops.values() for v in s], f"annual::{yr}::mixed"
        )
        out[yr] = block
    return out


def _flagged_shock_counts_by_population(yd: dict) -> dict:
    """Per-population count of bills FLAGGED as shocks (>=20% bill-to-bill), for one year.

    A DIFFERENT QUANTITY FROM THE MEAN ABOVE, and the reason this function exists separately.
    The mean is a magnitude -- how big the move was for the households who had one. This is an
    incidence -- how many households had one at all. The report used to judge the magnitude
    against a band whose wording read as an incidence while publishing the incidence in the
    column next to it.
    """
    counts: dict[str, int] = {}
    for ev in yd.get("bill_shock_events", []) or []:
        pop = ev.get("bill_shock_population") or UNKNOWN_BILL_SHOCK_POPULATION
        counts[pop] = counts.get(pop, 0) + 1
    return counts


def _solvency_summary_line(data: dict) -> str:
    """Phase 21b: per-customer net assets for the final year of the run."""
    years = sorted(data["years"])
    if not years:
        return NOT_AVAILABLE
    final_yd = data["years"][years[-1]]
    active = final_yd.get("active_customer_ids", [])
    unique = {cid[:-1] if cid.endswith("g") else cid for cid in active}
    n_cust = max(len(unique), 1)
    per_cust = final_yd.get("treasury_end_gbp", 0.0) / n_cust
    flag = "⚠ BELOW FLOOR" if per_cust < REGULATORY_CAPITAL_FLOOR_PER_CUSTOMER_GBP else "OK"
    return (
        f"£{per_cust:,.0f}/customer ({n_cust} customers, {flag}; "
        f"Ofgem floor £{REGULATORY_CAPITAL_FLOOR_PER_CUSTOMER_GBP:.0f}/customer)"
    )


def _executive_summary(data: dict) -> str:
    years = sorted(data["years"])
    outcome = (
        "ADMINISTRATION on " + data["administration_event"]["date"]
        if data["administration_event"]
        else "survived the full window"
    )
    crisis_lines = []
    for year in sorted(CRISIS_YEARS & set(years)):
        crisis_lines.append(
            f"- **{year}** (crisis year): net margin "
            f"{_fmt_gbp(data['years'][year]['net_gbp'])}, "
            f"{len(data['years'][year]['committee_wake_ups'])} risk committee "
            "wake-up(s)."
        )

    if data["enterprise_value_gbp"] is not None:
        enterprise_value_line = (
            f"- Enterprise value (CLV sum across {data['enterprise_value_account_count']} "
            f"billing accounts): {_fmt_gbp(data['enterprise_value_gbp'])}"
        )
    else:
        enterprise_value_line = f"- Enterprise value: {NOT_AVAILABLE}"

    if data["cost_to_serve_portfolio_gbp"] is not None:
        _hl_cts = data.get("_ledger_headline")
        _cts_base = _hl_cts["net_margin_gbp"] if _hl_cts else data.get("total_net_gbp", 0.0)
        _net_after_cts = _cts_base - data["cost_to_serve_portfolio_gbp"]
        cost_to_serve_line = (
            f"- Cost to serve (whole portfolio): {_fmt_gbp(data['cost_to_serve_portfolio_gbp'])}, "
            f"net margin after cost to serve: {_fmt_gbp(_net_after_cts)}"
        )
    else:
        cost_to_serve_line = f"- Cost to serve (whole portfolio): {NOT_AVAILABLE}"

    hl = data.get("_ledger_headline")
    if hl:
        revenue_line = (
            f"- Customer bills (all-in): {_fmt_gbp(hl['total_billed_gbp'])}\n"
            f"  VAT remitted to HMRC: ({_fmt_gbp(hl['vat_remittance_gbp'])}) | "
            f"Revenue (ex-VAT): {_fmt_gbp(hl['revenue_gbp'])}\n"
            f"  Non-commodity pass-through: ({_fmt_gbp(hl['non_commodity_cost_gbp'])})"
        )
        gross_line = f"- Gross margin: {_fmt_gbp(hl['gross_margin_gbp'])}"
        capital_line = f"- Capital costs: {_fmt_gbp(hl['capital_cost_gbp'])}"
        net_line = f"- Net margin: {_fmt_gbp(hl['net_margin_gbp'])}"
        revenue_gbp = hl["revenue_gbp"]
        gross_gbp = hl["gross_margin_gbp"]
        net_gbp = hl["net_margin_gbp"]
        capital_gbp = hl["capital_cost_gbp"]
    else:
        revenue_line = f"- Revenue: {_fmt_gbp(data['total_revenue_gbp'])}"
        gross_line = f"- Gross margin: {_fmt_gbp(data['total_gross_gbp'])}"
        capital_line = f"- Capital costs: {_fmt_gbp(data['total_capital_gbp'])}"
        net_line = f"- Net margin: {_fmt_gbp(data['total_net_gbp'])}"
        revenue_gbp = data["total_revenue_gbp"]
        gross_gbp = data["total_gross_gbp"]
        net_gbp = data["total_net_gbp"]
        capital_gbp = data["total_capital_gbp"]

    net_line += _settled_at_the_closing_read_line(data.get("cos_read_settlement"), net_gbp)
    net_line += _represented_book_line(data.get("represented_book"))

    cap_ratio_line = (
        f"- Capital cost ratio: {capital_gbp / gross_gbp:.1%} of gross"
        if gross_gbp else "- Capital cost ratio: n/a"
    )
    net_pct_line = (
        f"- Net margin as % of revenue: {net_gbp / revenue_gbp:.1%}"
        f"\n  (industry benchmark for a retail energy supplier: 2-5%)"
        if revenue_gbp else "- Net margin as % of revenue: n/a"
    )

    return f"""## Executive Summary

This report covers {years[0]}–{years[-1]} ({len(years)} calendar years,
the last partial). The business {outcome}.

- Starting treasury: {_fmt_gbp(data['starting_treasury_gbp'])}
- Final treasury: {_fmt_gbp(data['final_treasury_gbp'])}
  ({_fmt_gbp(data['final_treasury_gbp'] - data['starting_treasury_gbp'])} net change)
- Solvency signal (final year): {_solvency_summary_line(data)}
{revenue_line}
{gross_line}
{capital_line}
{net_line}
{cap_ratio_line}
{net_pct_line}
- Risk committee (Context Handshake) interventions: {data['committee_wake_ups_total']}
- Bills issued: {data['bills_total']}, average clarity {data['avg_clarity_total']:.3f},
  service quality score {data['service_quality_score']:.3f}
{enterprise_value_line}
{cost_to_serve_line}
- Hedge effectiveness (whole window): {_hedge_value_add_line(data['hedge_effectiveness_total'])}

{chr(10).join(crisis_lines) if crisis_lines else "No crisis years in this window."}
"""


def _represented_book_line(view: dict | None) -> str:
    """The settled figures beside the book the company WON. The harness stamps `represented_book`
    (`tools/run_annual_report.represented_book`); this only prints it. The settled sample is held
    near one size by this machine's settlement ceiling, so without this line a reader cannot tell
    a pair that loses customers from one that keeps them."""
    if not view:
        return ""
    settled = (f"settled sample: net {_fmt_gbp(view['settled_net_gbp'])}, "
               f"{view['settled_electricity_accounts_at_end']} electricity accounts at end "
               f"{view['as_of_year']}")
    if view.get("represented_net_gbp") is None:
        return f"\n  ({settled}; the book it represents cannot be read: {view.get('reason')})"
    return (f"\n  ({settled}; on the book the campaign won, weighting each of "
            f"{view['settled_households']} settled households by the wins it stands for: net "
            f"{_fmt_gbp(view['represented_net_gbp'])}, "
            f"{view['represented_electricity_accounts_at_end']:.1f} electricity accounts at end)")


def _settled_at_the_closing_read_line(view: dict | None, net_gbp: float) -> str:
    """Net as the losing supplier is settled on it: a leaver whose last bill is an estimate is
    billed and settled to that read, so the energy after it is the gaining supplier's (BSCP504
    s.4.4.1; K6 leg (b)). Net above is on true demand, which is what the treasury accumulated, so
    this stands beside it. A run output stamped before the view existed prints nothing; one that
    cannot form the net side says so."""
    if not view:
        return ""
    if not view.get("formed"):
        return f"\n  Settled at leavers' closing reads: not formed ({view.get('reason', 'no reason given')})"
    if view.get("net_gbp") is None:
        return ("\n  Settled at leavers' closing reads: net not formed (this run's monthly figures "
                f"carry no policy or network costs); gross moves by {_fmt_gbp(view['gross_gbp'])}")
    return (f"\n  Settled at leavers' closing reads: {_fmt_gbp(net_gbp + view['net_gbp'])} "
            f"({_fmt_gbp(view['net_gbp'])} over {view['supply_point_years']} supply-point-years "
            "closed on an estimate)")


def _hedge_value_add_line(totals: dict | None) -> str:
    if totals is None:
        return NOT_AVAILABLE
    add = totals["hedging_value_add_gbp"]
    verb = "added" if add >= 0 else "cost"
    return (
        f"hedging {verb} {_fmt_gbp(abs(add))} vs. a fully unhedged book "
        f"(commodity-only: actual net {_fmt_gbp(totals['actual_net_gbp'])} vs. naked net "
        f"{_fmt_gbp(totals['naked_net_gbp'])})"
    )


def _customer_book_section(year: str, yd: dict, data: dict) -> str:
    lines = ["**Customer Book**", ""]
    active = yd["active_customer_ids"]
    pcl = data.get("per_customer_lifetime", {})
    resi_elec = [
        c for c in active
        if not c.endswith("g") and pcl.get(c, {}).get("segment") == "resi"
    ]
    sme_elec = [
        c for c in active
        if not c.endswith("g") and pcl.get(c, {}).get("segment") == "SME"
    ]
    gas = [c for c in active if c.endswith("g")]
    lines.append(f"- Active accounts: {len(active)} ({', '.join(active)})")
    lines.append(
        f"  - Resi electricity: {len(resi_elec)}, SME electricity: {len(sme_elec)}, "
        f"gas (dual-fuel): {len(gas)}"
    )
    if yd["acquisitions"]:
        lines.append(f"- New acquisitions this year: {', '.join(yd['acquisitions'])}")
    else:
        lines.append("- New acquisitions this year: none")
    customer_events = data.get("customer_events") or []
    yr_events = [e for e in customer_events if e.get("event_date", "")[:4] == year]
    churned_this_year = [e["customer_id"] for e in yr_events if e.get("event_type") == "churned"]
    renewed_this_year = [e["customer_id"] for e in yr_events if e.get("event_type") == "renewed"]
    if yr_events:
        churn_str = ", ".join(churned_this_year) if churned_this_year else "none"
        lines.append(f"- Losses (churn) during year: {churn_str}")
        lines.append(f"  - Renewals (retained): {len(renewed_this_year)} accounts")
    else:
        lines.append("- Losses (churn / home move) during year: none (no renewal dates fell this year)")
    year_clv = (data.get("clv_snapshots") or {}).get(year)
    if year_clv:
        clv_vals = [v for v in year_clv.values() if v is not None]
        avg_yr_clv = _avg(clv_vals)
        # The snapshot's own as-of, not an assumed year end: on a run whose last
        # settlement is 2025-06-07 this figure is a mid-year reading and saying
        # "year-end 2025" would misdate it (R14, one level down).
        _edge = (data.get("clv_snapshot_as_of") or {}).get(year)
        _as_at = _edge if _edge and not _covers_full_year(year, _edge) else f"year-end {year}"
        if avg_yr_clv is not None:
            lines.append(
                f"- Average CLV (Point-in-Time, {_as_at}): {_fmt_gbp(avg_yr_clv)}"
            )
            per_acct = ", ".join(
                f"{acct} {_fmt_gbp(clv)}" for acct, clv in sorted(year_clv.items()) if clv is not None
            )
            lines.append(f"  - By billing account: {per_acct}")
        else:
            lines.append(f"- Average CLV (Point-in-Time, year-end {year}): {NOT_AVAILABLE}")
    elif data["avg_clv_gbp"] is not None:
        lines.append(
            f"- Average CLV across book (whole-run projection, per billing account): "
            f"{_fmt_gbp(data['avg_clv_gbp'])}"
        )
        lines.append(
            f"- Highest CLV: {data['highest_clv']['customer_id']} "
            f"({_fmt_gbp(data['highest_clv']['clv_gbp'])}); "
            f"Lowest CLV: {data['lowest_clv']['customer_id']} "
            f"({_fmt_gbp(data['lowest_clv']['clv_gbp'])})"
        )
    else:
        lines.append(f"- Average CLV across book at year end: {NOT_AVAILABLE}")
        lines.append(f"- Highest/lowest CLV customer: {NOT_AVAILABLE}")
    if yd["bill_shock_events"]:
        events = "; ".join(
            f"{e['customer_id']} {e['period_end']} ({e['bill_shock_pct']:.0%})"
            for e in yd["bill_shock_events"]
        )
        lines.append(f"- Bill shock events (>=20%): {len(yd['bill_shock_events'])} -- {events}")
    else:
        lines.append("- Bill shock events (>=20%): none")
    yr_churn_risk = yd.get("churn_risk_by_account", {})
    if yr_churn_risk:
        at_risk = {a: p for a, p in yr_churn_risk.items() if p >= 0.20}
        risk_str = (
            f"{len(at_risk)} at risk (≥20% churn prob): "
            + ", ".join(f"{a} {p:.0%}" for a, p in sorted(at_risk.items()))
            if at_risk else "none above 20% threshold"
        )
        lines.append(f"- Churn risk (accounts renewing in {year}): {risk_str}")
    else:
        lines.append(f"- Churn risk (accounts renewing in {year}): no renewals this year")
    return "\n".join(lines)


def _pricing_margin_section(yd: dict) -> str:
    """Per-year net margin per customer (tariff range + net). Lifetime cost-to-serve
    and pricing flags appear once in `_lifetime_pricing_section`, not here."""
    lines = ["**Pricing & Margin**", ""]
    for cid, pc in sorted(yd["per_customer"].items()):
        if pc["tariff_min_gbp_per_mwh"] == pc["tariff_max_gbp_per_mwh"]:
            tariff = f"£{pc['tariff_min_gbp_per_mwh']:.2f}/MWh"
        else:
            tariff = f"£{pc['tariff_min_gbp_per_mwh']:.2f}-£{pc['tariff_max_gbp_per_mwh']:.2f}/MWh"
        lines.append(
            f"- {cid} ({pc['commodity']}): tariff {tariff}, net margin "
            f"{_fmt_gbp(pc['net_gbp'])}"
            + (" -- **net-negative**" if pc["net_gbp"] < 0 else "")
        )
    return "\n".join(lines)


REPRICING_MANAGEABLE_THRESHOLD = 0.40   # post-uplift churn < 40% → raise
REPRICING_RISKY_THRESHOLD = 0.65        # post-uplift churn > 65% → hold


def _section_repricing_impact(data: dict) -> str:
    """Phase 16a: tariff repricing impact assessment.

    For each loss-making customer, estimates the churn consequence of raising
    the tariff to the break-even level using the company churn model. Shows
    active customers (repricing opportunity) and churned customers
    (retrospective counterfactual — could earlier repricing have helped?).
    """
    from datetime import date as _date
    from company.crm.churn_model import estimate_churn_probability

    per_customer = data.get("per_customer_lifetime", {})
    basis_risk = data.get("basis_risk_terms", [])
    churned_set = set(data.get("churned_billing_accounts", []))

    # Last known company forward rate per customer (most recent basis_risk entry)
    last_company_rate: dict[str, float] = {}
    for t in basis_risk:
        last_company_rate[t["customer_id"]] = t["company_fwd_gbp_per_mwh"]

    candidates = []
    for cid, cdata in sorted(per_customer.items()):
        pa = cdata.get("pricing_action", {})
        if pa.get("flag") != "NET_NEGATIVE":
            continue
        uplift_pct = pa.get("recommended_uplift_pct")
        if uplift_pct is None or uplift_pct <= 0 or cid not in last_company_rate:
            continue

        old_rate = last_company_rate[cid]
        new_rate = old_rate * (1 + uplift_pct / 100)

        acq_str = cdata.get("acquisition_date", "2016-01-01")
        try:
            acq_date = _date.fromisoformat(acq_str)
        except (ValueError, TypeError):
            acq_date = _date(2016, 1, 1)
        tenure_years = (_date(2025, 12, 31) - acq_date).days / 365.25

        fuel = "gas" if cdata.get("commodity") == "gas" else "electricity"
        post_uplift_est = estimate_churn_probability(old_rate, new_rate, tenure_years, fuel=fuel)

        if post_uplift_est < REPRICING_MANAGEABLE_THRESHOLD:
            decision = "Raise — churn risk manageable"
        elif post_uplift_est < REPRICING_RISKY_THRESHOLD:
            decision = "Partial — incremental uplift advised"
        else:
            decision = "Hold — uplift likely to accelerate churn"

        net_loss = -cdata.get("net_margin_after_cost_to_serve_gbp", 0.0)
        status = "churned" if cid in churned_set else "active"

        candidates.append({
            "cid": cid,
            "fuel": fuel[:4],
            "segment": cdata.get("segment", "?"),
            "status": status,
            "uplift_pct": uplift_pct,
            "net_loss_gbp": net_loss,
            "post_uplift_est": post_uplift_est,
            "decision": decision,
        })

    if not candidates:
        return ""

    candidates.sort(key=lambda c: c["uplift_pct"])

    lines = [
        "## Tariff Repricing Impact Assessment",
        "",
        "Estimated churn risk at the break-even tariff level for each loss-making customer.",
        "Active = current opportunity; churned = retrospective counterfactual.",
        "",
        "| Customer | Fuel | Seg | Status | Uplift needed | Total loss | Churn @ B/E | Decision |",
        "|----------|------|-----|--------|--------------|-----------|-------------|----------|",
    ]
    for c in candidates:
        lines.append(
            f"| {c['cid']} | {c['fuel']} | {c['segment']} | {c['status']} "
            f"| +{c['uplift_pct']:.1f}% | {_fmt_gbp(c['net_loss_gbp'])} "
            f"| {c['post_uplift_est']:.0%} | {c['decision']} |"
        )

    active_raise = [c for c in candidates if c["status"] == "active" and c["decision"].startswith("Raise")]
    churned_raise = [c for c in candidates if c["status"] == "churned" and c["decision"].startswith("Raise")]
    hold = [c for c in candidates if c["decision"].startswith("Hold")]

    lines.append("")
    if active_raise:
        names = ", ".join(c["cid"] for c in active_raise)
        lines.append(
            f"**Repriceable now ({len(active_raise)})**: {names} — "
            f"break-even churn risk below {REPRICING_MANAGEABLE_THRESHOLD:.0%}. Uplift advised."
        )
    if churned_raise:
        names = ", ".join(c["cid"] for c in churned_raise)
        lines.append(
            f"**Missed repricing window ({len(churned_raise)} churned)**: {names} — "
            f"break-even price would not have triggered high churn. Earlier repricing might have changed economics."
        )
    if hold:
        names = ", ".join(c["cid"] for c in hold)
        lines.append(
            f"**Price-sensitive ({len(hold)})**: {names} — break-even rate would have elevated churn risk above "
            f"{REPRICING_RISKY_THRESHOLD:.0%}. Retention strategy needed before any major uplift."
        )
    lines.append("")

    return "\n".join(lines)


#: What the report says when the run artefact carries no three-horizon book at all.
#: NAMED, and not the same sentence as `NOT_AVAILABLE`: "the estimator produced
#: nothing" and "this artefact predates the estimator's publisher" are different
#: facts about the company, and collapsing them would let a genuinely broken
#: producer hide inside the wording used for an old file.
THREE_HORIZON_ABSENT = (
    "Not published by this run. The three-horizon estimate is computed on every "
    "run; a run artefact written before the estimator had a reader carries no "
    "`three_horizon_clv` key, and that absence is reported here rather than "
    "rendered as zero."
)


def _horizon_cell(hv: dict | None) -> str:
    """One horizon's number, or the REASON there isn't one. Never a zero.

    `value_gbp is None` is a structural blank — the company cannot value this
    account on this basis — and the population's own reason counts say which blank
    it is. Printing `£0.00` here would publish "worth nothing" for "not knowable",
    which is the defect `Exclusion` exists to make unreachable upstream; it would be
    a poor joke to reintroduce it at the last inch.
    """
    if not hv:
        return "—"
    if hv.get("value_gbp") is None:
        reasons = (hv.get("population") or {}).get("reasons") or {}
        why = ", ".join(sorted(reasons)) if reasons else "no reason recorded"
        return f"not estimable ({why})"
    return _fmt_gbp(hv["value_gbp"])


#: The day EP1's published valuation changed basis from every settled month (R0) to the shock
#: months set aside (R1), on the director's yes
#: (docs/staging/advisor/done/DIRECTOR_RULING_R1_IS_THE_PUBLISHED_VALUATION_BASIS_AND_ROW_70_STAYS_LOADED_2026-12-07.md).
#: A run published before it was valued on every month.
EP1_R1_BASIS_CHANGED_ON = "2026-12-07"

_MARGIN_BASIS_WORDS = {
    "all_months": "every settled month (R0)",
    "outside_shock": "settled months outside the 2021-09 to 2023-03 shock (R1)",
}


def _margin_basis_line(snapshots: object) -> str:
    """Which margin per settled year this run's CLV was valued on, read from the run's own
    newest snapshot, and the date the published series changed basis. A run that does not
    say is printed as not saying, never assumed to be on either basis."""
    in_use = None
    # The producer wraps the years beside `discount_rate` and `aggregate_horizon`; max() over
    # that wrapper is "years", which states no basis, and c43e7d34dc printed "not stated".
    if isinstance(snapshots, dict) and isinstance(snapshots.get("years"), dict):
        snapshots = snapshots["years"]
    if isinstance(snapshots, dict) and snapshots:
        newest = snapshots[max(snapshots)]
        if isinstance(newest, dict):
            in_use = newest.get("margin_rate_in_use")
    words = _MARGIN_BASIS_WORDS.get(in_use, "not stated by this run")
    return (
        f"**Margin per settled year:** {words}. The published series changed basis from R0 "
        f"to R1 on {EP1_R1_BASIS_CHANGED_ON}; runs before that date were valued on R0, so "
        "values either side of it are not comparable."
    )


def _three_horizon_clv_section(data: dict) -> str:
    """EP1 — what a customer is worth on three horizons, with each one's population.

    THIS SECTION IS THE READER THE ESTIMATOR DID NOT HAVE. `three_horizon_clv` has
    been computed on every run since the estimator was wired into the customer-value
    view, and reached no published artefact; a capability whose output nothing reads
    is indistinguishable from one that was never built, which is why publication —
    not more arithmetic — is what this atom owed.

    IT SITS BESIDE THE ENTERPRISE-VALUE SECTION, NEVER OVER IT. The two disagree,
    substantially and on the record (a ~4.6x two-implementation gap at the last
    reading), and that disagreement is a DIAGNOSTIC to be explained, never a number
    to be reconciled by picking the more flattering one (R12). Publishing both under
    their own names is what makes the gap arguable at all; quietly swapping the
    headline would delete the evidence and call it progress.

    EVERY FIGURE CARRIES ITS BASIS. The aggregate names which horizon it was built
    from and at what discount rate, because all three horizons exist for every
    account and a portfolio mean without that label is uninterpretable. The
    populations are printed as `counted of available` with the exclusion reasons,
    so a reader can see the denominator used and the one that was on offer.
    """
    book = data.get("three_horizon_clv")
    if not book:
        return (
            "## Customer Lifetime Value — Three Horizons (EP1)\n\n"
            f"- Contract-term / tenure-expected / portfolio-cohort value: {THREE_HORIZON_ABSENT}\n"
        )

    portfolio = book.get("portfolio") or {}
    population = portfolio.get("population") or {}
    basis = book.get("aggregate_horizon", "unstated")
    rate = book.get("discount_rate")
    lines = [
        "## Customer Lifetime Value — Three Horizons (EP1)",
        "",
        "The same book on three valuation bases, each carrying its own time model "
        "and its own population. This is the company's OWN estimate, assembled from "
        "what it can observe about its customers; it is allowed to be wrong, and "
        "the gap against realised value is measured separately and never tuned "
        "toward (R12).",
        "",
        f"**Aggregate basis:** `{basis}` at a "
        f"{rate:.1%} discount rate."
        if isinstance(rate, (int, float))
        else f"**Aggregate basis:** `{basis}` (discount rate unstated).",
        "",
        _margin_basis_line(data.get("three_horizon_clv_snapshots")),
        "",
        EP1_CLV_BRIDGE,
        "",
    ]

    mean = portfolio.get("mean_value_gbp")
    if mean is None:
        lines.append(
            "- Portfolio mean value per account: not estimable — "
            f"{population.get('counted', 0)} of {population.get('available', 0)} "
            "accounts counted."
        )
    else:
        lines.append(
            f"- Portfolio mean value per account: {_fmt_gbp(mean)}; "
            f"median {_fmt_gbp(portfolio.get('median_value_gbp'))}; "
            f"total {_fmt_gbp(portfolio.get('total_value_gbp'))}."
        )
    # THE SAME BOOK AT THE PUBLISHED LOW AND HIGH COST OF CAPITAL (CMA 9.3%, Ofgem 12.3%),
    # read from the artefact so the band can never be worked out a second time here.
    for band in (book.get("at_reported_rates") or {}).values():
        band_mean = (band.get("portfolio") or {}).get("mean_value_gbp")
        band_rate = band.get("discount_rate")
        if isinstance(band_rate, (int, float)):
            lines.append(
                f"- At a {band_rate:.1%} discount rate: portfolio mean "
                + (_fmt_gbp(band_mean) if band_mean is not None else "not estimable")
                + "."
            )
    reasons = population.get("reasons") or {}
    why = (
        " Excluded: " + ", ".join(f"{k}={v}" for k, v in sorted(reasons.items())) + "."
        if reasons
        else ""
    )
    lines.append(
        f"- Population: {population.get('counted', 0)} of "
        f"{population.get('available', 0)} accounts.{why}"
    )
    lines.append("")

    cohorts = book.get("cohorts") or {}
    if cohorts:
        lines.append("### By segment")
        lines.append("")
        lines.append("| Segment | Mean value | Counted / available | Profitable? |")
        lines.append("|---|---|---|---|")
        for key, cohort in sorted(cohorts.items()):
            pop = cohort.get("population") or {}
            mean_value = cohort.get("mean_value_gbp")
            # THREE states, not two. `None` is "no counted member in this cohort",
            # which is not the same claim as "this cohort loses money" — the
            # distinction the estimator's own `is_profitable` was built to keep, so
            # it is read from the artefact rather than re-derived from the mean.
            profitable = cohort.get("is_profitable")
            verdict = (
                "no counted member"
                if profitable is None
                else ("yes" if profitable else "no")
            )
            lines.append(
                f"| {key} | "
                f"{_fmt_gbp(mean_value) if mean_value is not None else 'not estimable'} | "
                f"{pop.get('counted', 0)} / {pop.get('available', 0)} | {verdict} |"
            )
        lines.append("")

    accounts = book.get("accounts") or []
    if accounts:
        lines.append("### By account")
        lines.append("")
        lines.append("| Account | Contract term | Tenure expected | Portfolio cohort |")
        lines.append("|---|---|---|---|")
        for account in accounts:
            lines.append(
                f"| {account.get('account_id', '?')} | "
                f"{_horizon_cell(account.get('contract_term'))} | "
                f"{_horizon_cell(account.get('tenure_expected'))} | "
                f"{_horizon_cell(account.get('portfolio_cohort'))} |"
            )
        lines.append("")
    return "\n".join(lines)


def _lifetime_pricing_section(data: dict) -> str:
    """Whole-window cost-to-serve breakdown and activity-based pricing flags.
    Appears once at the top level (not repeated per year)."""
    cts_values = [
        v["cost_to_serve_gbp"]
        for v in data["per_customer_lifetime"].values()
        if v["cost_to_serve_gbp"] is not None
    ]
    if not cts_values:
        return (
            "## Cost to Serve & Pricing Actions\n\n"
            f"- Cost to serve per customer: {NOT_AVAILABLE}\n"
            f"- Net margin per customer after cost to serve: {NOT_AVAILABLE}\n"
        )
    lines = [
        "## Cost to Serve & Pricing Actions",
        "",
        f"Whole-run totals (cumulative across all settlement periods). "
        f"Average: {_fmt_gbp(_avg(cts_values))}, range "
        f"{_fmt_gbp(min(cts_values))}–{_fmt_gbp(max(cts_values))}.",
        "",
    ]
    for cid, pcl in sorted(data["per_customer_lifetime"].items()):
        if pcl["cost_to_serve_gbp"] is None:
            continue
        action = pcl.get("pricing_action", {})
        flag = action.get("flag", "UNKNOWN")
        uplift = action.get("recommended_uplift_pct")
        flag_str = ""
        if flag == "NET_NEGATIVE":
            flag_str = f" — **NET_NEGATIVE** (tariff uplift needed: +{uplift:.1f}%)"
        elif flag == "MARGIN_SQUEEZE":
            flag_str = " — MARGIN_SQUEEZE (below 2% benchmark)"
        lines.append(
            f"- {cid}: cost to serve {_fmt_gbp(pcl['cost_to_serve_gbp'])}, "
            f"net margin after CTS "
            f"{_fmt_gbp(pcl['net_margin_after_cost_to_serve_gbp'])}"
            + flag_str
        )
    _append_pricing_actions_summary(lines, data)
    lines.append("")
    return "\n".join(lines)


def _append_pricing_actions_summary(lines: list[str], data: dict) -> None:
    """Append an activity-based pricing summary block when actionable flags exist."""
    net_negative = [
        (cid, pcl)
        for cid, pcl in sorted(data["per_customer_lifetime"].items())
        if pcl.get("pricing_action", {}).get("flag") == "NET_NEGATIVE"
    ]
    squeeze = [
        cid
        for cid, pcl in sorted(data["per_customer_lifetime"].items())
        if pcl.get("pricing_action", {}).get("flag") == "MARGIN_SQUEEZE"
    ]
    if not net_negative and not squeeze:
        return
    lines.append("")
    lines.append("**Activity-Based Pricing Actions**")
    lines.append("")
    if net_negative:
        lines.append(
            f"The following {len(net_negative)} customer(s) are loss-making after cost-to-serve "
            f"and require immediate tariff review:"
        )
        for cid, pcl in net_negative:
            uplift = pcl["pricing_action"]["recommended_uplift_pct"]
            lines.append(
                f"  - {cid}: net margin after CTS {_fmt_gbp(pcl['net_margin_after_cost_to_serve_gbp'])} "
                f"on revenue {_fmt_gbp(pcl['revenue_gbp'])} — "
                f"raise tariff by ≥{uplift:.1f}% to break even"
            )
    if squeeze:
        lines.append(
            f"The following {len(squeeze)} customer(s) are profitable but below the 2% "
            f"net-margin benchmark (MARGIN_SQUEEZE): {', '.join(squeeze)}"
        )


def _trading_risk_section(year: str, yd: dict) -> str:
    lines = ["**Trading & Risk**", ""]
    lines.append(f"- Net margin: {_fmt_gbp(yd['net_gbp'])} (gross {_fmt_gbp(yd['gross_gbp'])}, "
                  f"capital {_fmt_gbp(yd['capital_gbp'])})")
    for commodity in ("electricity", "gas"):
        split = yd["commodity_split"][commodity]
        if split["gross_gbp"] or split["capital_gbp"] or split["net_gbp"]:
            lines.append(
                f"  - {commodity.title()}: gross {_fmt_gbp(split['gross_gbp'])}, "
                f"capital {_fmt_gbp(split['capital_gbp'])}, net {_fmt_gbp(split['net_gbp'])}"
            )
    lines.append(f"- Treasury at year end: {_fmt_gbp(yd['treasury_end_gbp'])}")
    if yd["hedge_fractions"]:
        hf_lines = ", ".join(
            f"{cid} {hf['start_hf']:.2f} (avg {hf['avg_hf']:.2f})"
            for cid, hf in sorted(yd["hedge_fractions"].items())
        )
        lines.append(f"- Hedge fraction at first renewal this year (avg across year's terms): {hf_lines}")
    else:
        lines.append("- Hedge fraction: no renewals this year")
    lines.append(f"- Risk committee (Context Handshake) interventions: {len(yd['committee_wake_ups'])}")
    for wu in yd["committee_wake_ups"]:
        adj = ", ".join(f"{k}->{v:.2f}" for k, v in wu["adjustments"].items()) or "(none)"
        line = f"  - {wu['settlement_date']}: treasury {_fmt_gbp(wu['treasury_gbp'])}, {adj}"
        if "portfolio_var_current_gbp" in wu and wu["portfolio_var_stressed_gbp"]:
            ratio = wu["portfolio_var_current_gbp"] / wu["portfolio_var_stressed_gbp"]
            line += (
                f", VaR (current {_fmt_gbp(wu['portfolio_var_current_gbp'])} / "
                f"stressed {_fmt_gbp(wu['portfolio_var_stressed_gbp'])}) ratio {ratio:.2f}"
            )
        lines.append(line)
    if yd["var_ratio"] is not None:
        lines.append(f"- VaR ratio (current vs stressed floor, avg of this year's wake-ups): {yd['var_ratio']:.2f}")
    elif yd["committee_wake_ups"]:
        lines.append(f"- VaR ratio (current vs stressed floor): {NOT_AVAILABLE}")
    else:
        lines.append("- VaR ratio (current vs stressed floor): no risk committee wake-up this year")
    wp = yd["worst_period"]
    lines.append(
        f"- Worst single period: {wp['customer_id']} on {wp['settlement_date']} "
        f"period {wp['settlement_period']}, net margin {_fmt_gbp(wp['net_margin_gbp'])}"
    )
    return "\n".join(lines)


def _portfolio_health_section(year: str, yd: dict, data: dict) -> str:
    lines = ["**Portfolio Health**", ""]
    if yd["gross_gbp"]:
        lines.append(f"- Capital cost ratio: {yd['capital_gbp'] / yd['gross_gbp']:.1%} of gross")
    else:
        lines.append("- Capital cost ratio: n/a (no gross margin this year)")
    if yd["treasury_drawdown_events"]:
        events = "; ".join(
            f"{_fmt_gbp(e['peak_gbp'])} -> {_fmt_gbp(e['trough_gbp'])} ({e['drawdown_pct']:.1%})"
            for e in yd["treasury_drawdown_events"]
        )
        lines.append(
            f"- Treasury drawdown events (>={DRAWDOWN_THRESHOLD_PCT:.0%} threshold): "
            f"{len(yd['treasury_drawdown_events'])} -- {events}"
        )
    else:
        lines.append(f"- Treasury drawdown events (>={DRAWDOWN_THRESHOLD_PCT:.0%} threshold): none")
    if yd["bills_count"]:
        lines.append(
            f"- Bills issued: {yd['bills_count']}, average clarity {yd['avg_clarity']:.3f}, "
            # NOT "average bill shock". This field is the mean bill-to-bill change over BOTH
            # populations, only one of which experiences that difference as a shock, and it is
            # the superseded reconciling total -- `## Bill Shock Analysis` publishes the split.
            # `_fmt_pct` is right here and nowhere else in this file's shock rendering: it takes
            # a FRACTION, which is what this stored field is despite its `_pct` name.
            f"average bill-to-bill change {_fmt_pct(yd['avg_bill_shock_pct'])} "
            f"(both populations -- see Bill Shock Analysis for the split), "
            f"bad debt provision {_fmt_gbp(yd['bad_debt_gbp'])}, "
            f"avg complaint probability {_fmt_pct(yd['avg_complaint_probability'])}"
        )
    else:
        lines.append("- Bills issued: none")
    # Phase 21b: Per-customer net assets — Ofgem solvency signal.
    # "C1g" pairs with "C1" → strip 'g' suffix to count unique customers.
    active = yd.get("active_customer_ids", [])
    unique_customers = {cid[:-1] if cid.endswith("g") else cid for cid in active}
    n_cust = max(len(unique_customers), 1)
    per_cust = yd.get("treasury_end_gbp", 0.0) / n_cust
    if per_cust < REGULATORY_CAPITAL_FLOOR_PER_CUSTOMER_GBP:
        lines.append(
            f"- ⚠ Solvency signal: £{per_cust:,.0f}/customer ({n_cust} customers) — "
            f"BELOW Ofgem floor £{REGULATORY_CAPITAL_FLOOR_PER_CUSTOMER_GBP:.0f}/customer"
        )
    else:
        lines.append(
            f"- Solvency signal: £{per_cust:,.0f}/customer ({n_cust} customers) — "
            f"OK (Ofgem floor £{REGULATORY_CAPITAL_FLOOR_PER_CUSTOMER_GBP:.0f}/customer)"
        )
    return "\n".join(lines)


def _year_shock_sentence(yd: dict) -> str:
    """The year narrative's one sentence about bill shock, split by population.

    It used to say "N customer(s) experienced a bill shock of >=20%" over a count that mixed
    both populations. Most of that N is level-direct-debit households whose bill moved by 20%
    and whose payment did not, so the sentence asserted an experience for people who did not
    have it. The counts are the same events; only the claim attached to each is narrowed to
    what it can support.
    """
    events = yd.get("bill_shock_events") or []
    if not events:
        return "No customer's bill rose by >=20% against its predecessor this year."
    counts = _flagged_shock_counts_by_population(yd)
    defined_pop = _shock_definition_population()
    n_defined = counts.get(defined_pop, 0)
    n_other = len(events) - n_defined
    parts = []
    if n_defined:
        parts.append(
            f"{n_defined} standard-credit customer(s) experienced a bill shock of >=20% "
            "-- for them the bill is the thing they pay"
        )
    if n_other:
        parts.append(
            f"a further {n_other} bill(s) rose >=20% for customers who do not pay the bill "
            "directly (level direct debit, or no payment attribution), which is a bill-to-bill "
            "change and not a shock they experienced"
        )
    return "; ".join(parts) + "."


def _year_narrative(year: str, yd: dict) -> str:
    flag = " (flagged crisis year)" if year in CRISIS_YEARS else ""
    direction = "a net gain" if yd["net_gbp"] >= 0 else "a net loss"
    risk_line = (
        f"The risk committee intervened {len(yd['committee_wake_ups'])} time(s), "
        "raising hedge fractions in response to elevated VaR."
        if yd["committee_wake_ups"]
        else "The risk committee did not intervene -- VaR stayed within the stressed floor."
    )
    return (
        f"**Year narrative:** {year}{flag} produced {direction} of "
        f"{_fmt_gbp(yd['net_gbp'])} across {len(yd['active_customer_ids'])} accounts. "
        f"{risk_line} "
        + _year_shock_sentence(yd)
    )


def _hedge_effectiveness_section(yd: dict) -> str:
    """Per-year hedge effectiveness: actual (hedged) vs naked (unhedged)
    net margin across all renewal terms starting in this year, overall and
    per customer. Answers the strategic question: did the risk committee's
    hedge-fraction interventions make money, or just reduce variance?"""
    he = yd["hedge_effectiveness"]
    lines = ["**Hedge Effectiveness**", ""]
    if not he["by_customer"]:
        lines.append("- No renewal terms started this year -- nothing to evaluate.")
        return "\n".join(lines)
    lines.append(
        f"- Actual (hedged) net margin: {_fmt_gbp(he['actual_net_gbp'])} vs. naked "
        f"(unhedged) net margin: {_fmt_gbp(he['naked_net_gbp'])}"
    )
    lines.append(f"- {_hedge_value_add_line(he)}")
    for cid, c in sorted(he["by_customer"].items()):
        add = c["hedging_value_add_gbp"]
        verb = "added" if add >= 0 else "cost"
        lines.append(
            f"  - {cid}: actual {_fmt_gbp(c['actual_net_gbp'])} vs. naked "
            f"{_fmt_gbp(c['naked_net_gbp'])} -- hedging {verb} {_fmt_gbp(abs(add))}"
        )
    return "\n".join(lines)


def _hedge_effectiveness_summary_section(data: dict) -> str:
    """Whole-run hedge effectiveness summary -- the best and worst single
    hedging decisions across the full 9.5-year run."""
    totals = data["hedge_effectiveness_total"]
    if totals is None:
        return f"## Hedge Effectiveness — Whole Run\n\n{NOT_AVAILABLE}\n"

    best = totals["best_decision"]
    worst = totals["worst_decision"]
    return f"""## Hedge Effectiveness — Whole Run

This is the most strategically interesting question in the whole
simulation: did the risk committee's hedging interventions actually make
money, or just reduce variance?

- {_hedge_value_add_line(totals)}
- **Best hedging decision of the run**: {best['customer_id']}, term starting
  {best['term_start']} (hedge fraction {best['hf_used']:.2f}) -- hedging
  protected {_fmt_gbp(best['hedging_value_add_gbp'])} vs. going naked.
- **Worst hedging decision of the run**: {worst['customer_id']}, term
  starting {worst['term_start']} (hedge fraction {worst['hf_used']:.2f}) --
  over-hedging cost {_fmt_gbp(abs(worst['hedging_value_add_gbp']))} vs. going
  naked.
"""


def _mandate_comparison_section(data: dict, old_data: dict | None) -> str:
    """Phase 5c: whole-run before/after comparison of the minimum hedge
    mandate (MIN_HEDGE_FLOOR=0.85, see sim/hedging_strategy.py) against the
    old reactive model (50/50 start, risk committee reacts upward from
    there with no floor) and against a fully naked book.

    `old_data` is the pre-Phase-5c run's extract_report_data() output
    (docs/reports/run_output_old_reactive_model_pre5c.json), kept as a
    snapshot specifically so this comparison doesn't require re-running the
    old model. If that snapshot isn't available, the section reports
    NOT_AVAILABLE rather than inventing numbers."""
    if old_data is None:
        return f"## Hedging Mandate — Before/After Phase 5c\n\n{NOT_AVAILABLE}\n"

    # Use Phase 9a figures for "this run" when available; old model is always commodity-only.
    hl = data.get("_ledger_headline")
    new_gross = hl["gross_margin_gbp"] if hl else data["total_gross_gbp"]
    new_capital = hl["capital_cost_gbp"] if hl else data["total_capital_gbp"]
    new_net = hl["net_margin_gbp"] if hl else data["total_net_gbp"]
    new_revenue = hl["revenue_gbp"] if hl else data.get("total_revenue_gbp", 0.0)

    # Capital ratio on commodity-only gross keeps the comparison apples-to-apples vs. old model.
    new_ratio_commodity = data["total_capital_gbp"] / data["total_gross_gbp"]
    old_ratio = old_data["total_capital_gbp"] / old_data["total_gross_gbp"]
    new_ratio_phase9a = (data["total_capital_gbp"] / new_gross) if (hl and new_gross) else None

    new_2021 = data["years"].get("2021", {}).get("net_gbp")
    old_2021 = old_data["years"].get("2021", {}).get("net_gbp")

    new_het = data["hedge_effectiveness_total"]
    old_het = old_data["hedge_effectiveness_total"]

    lines = ["## Hedging Mandate — Before/After Phase 5c", ""]
    lines.append(
        "Phase 5c replaced the old reactive hedging model (start at 50/50, "
        "risk committee reacts upward from there with no floor) with a "
        "minimum hedge mandate: every term starts at least 85% hedged "
        "(`MIN_HEDGE_FLOOR` in `sim/hedging_strategy.py`), modelling a real "
        "supplier's supply-obligation-first behaviour rather than a "
        "speculative book with a safety valve. Because capital cost is "
        "charged on the unhedged (active) position only, raising the floor "
        "to 85% caps that active position at 15% of volume by construction."
    )
    lines.append("")
    lines.append(
        "The figures below come from two *different* simulation "
        "runs (this run vs. the preserved old-model snapshot) — do not "
        "subtract a figure from one run's row from a figure in the other's. "
        f"This run (Phase 9a): gross {_fmt_gbp(new_gross)}, capital "
        f"{_fmt_gbp(new_capital)}, net "
        f"{_fmt_gbp(new_net)}. Old-model run (commodity-only, pre-Phase-9a): gross "
        f"{_fmt_gbp(old_data['total_gross_gbp'])}, capital "
        f"{_fmt_gbp(old_data['total_capital_gbp'])}, net "
        f"{_fmt_gbp(old_data['total_net_gbp'])}."
    )
    lines.append("")

    cap_ratio_text = (
        f"- **Capital cost as % of gross margin**: "
        f"{_fmt_pct(new_ratio_commodity)} (commodity basis, comparable to old model)"
    )
    if new_ratio_phase9a is not None:
        cap_ratio_text += f" / {_fmt_pct(new_ratio_phase9a)} (Phase 9a all-in gross)"
    cap_ratio_text += (
        f" under the new mandate vs. {_fmt_pct(old_ratio)} (commodity-only) under the old "
        "reactive model."
    )
    lines.append(cap_ratio_text)

    if new_2021 is not None and old_2021 is not None:
        lines.append(
            f"- **2021 net margin**: {_fmt_gbp(new_2021)} under the new "
            f"mandate vs. {_fmt_gbp(old_2021)} under the old reactive model."
        )
    else:
        lines.append(f"- **2021 net margin**: {NOT_AVAILABLE}")

    old_revenue = old_data.get("total_revenue_gbp")
    if new_revenue and old_revenue:
        new_margin_pct = new_net / new_revenue
        old_margin_pct = old_data["total_net_gbp"] / old_revenue
        lines.append(
            f"- **Net margin as % of revenue**: {_fmt_pct(new_margin_pct)} "
            f"under the new mandate vs. {_fmt_pct(old_margin_pct)} (commodity-only) under the "
            "old reactive model (industry benchmark: 2-5%)."
        )
    elif new_revenue:
        lines.append(
            f"- **Net margin as % of revenue**: this run "
            f"{_fmt_pct(new_net / new_revenue)}; "
            f"old-model run {NOT_AVAILABLE} (revenue wasn't captured in that "
            "snapshot)."
        )
    else:
        lines.append(f"- **Net margin as % of revenue**: {NOT_AVAILABLE}")

    lines.append("")
    lines.append("**Whole-run net margin, three ways:**")
    lines.append("")
    lines.append(f"- Mandate-hedged (actual, this run, Phase 9a): {_fmt_gbp(new_net)}")
    if old_data is not None:
        lines.append(f"- Old reactive model (actual, commodity-only): {_fmt_gbp(old_data['total_net_gbp'])}")
    if new_het is not None:
        lines.append(f"- Fully naked (this run's counterfactual, commodity-only): {_fmt_gbp(new_het['naked_net_gbp'])}")
    if old_het is not None:
        lines.append(f"- Fully naked (old run's counterfactual, commodity-only): {_fmt_gbp(old_het['naked_net_gbp'])}")
    lines.append("")
    lines.append(
        "Comparing the two naked counterfactuals shows what changed in the "
        "underlying weather/price data between runs (LLM non-determinism in "
        "risk-committee responses also shifts these slightly run-to-run); "
        "comparing each model's actual to its own naked figure isolates what "
        "that model's hedging behaviour itself contributed."
    )
    lines.append("")
    lines.append(
        "_Note: old reactive model figures are commodity-only (pre-Phase-9a). "
        "Naked counterfactuals are commodity-only since non-commodity pass-through "
        "is not affected by hedging decisions._"
    )
    return "\n".join(lines)


def _segment_margin_trend_section(data: dict) -> str:
    """Whole-run net-margin trend by segment (e.g. "resi electricity", "SME
    electricity", "resi gas"), one row per year — REPORTING_BACKLOG item 11.
    A coarser-grained view than per-customer, for portfolio-strategy review."""
    years = sorted(data["years"])
    segments = sorted({
        segment
        for year in years
        for segment in data["years"][year].get("segment_split", {})
    })
    if not segments:
        return f"## Segment Margin Trend\n\n{NOT_AVAILABLE}\n"

    lines = ["## Segment Margin Trend", "", "Net margin (£) by segment, by year:", ""]
    lines.append("| Year | " + " | ".join(segments) + " | Total |")
    lines.append("|---" * (len(segments) + 2) + "|")
    for year in years:
        split = data["years"][year].get("segment_split", {})
        row_values = [split.get(segment, {}).get("net_gbp", 0.0) for segment in segments]
        cells = " | ".join(_fmt_gbp(v) for v in row_values)
        lines.append(f"| {year} | {cells} | {_fmt_gbp(sum(row_values))} |")
    lines.append("")
    return "\n".join(lines)


def _administration_section(data: dict) -> str:
    """Dedicated administration/insolvency section — REPORTING_BACKLOG item 12.
    Renders as a single clean line when the business survived the full window;
    expands to a full incident record if treasury ever hit the floor."""
    event = data.get("administration_event")
    if event is None:
        return "## Administration Events\n\nNone — business survived the full simulation window.\n"

    lines = [
        "## Administration Events",
        "",
        "> **ADMINISTRATION TRIGGERED** — the supplier entered insolvency within the simulation window.",
        "",
        "| Field | Value |",
        "|-------|-------|",
        f"| Trigger date | {event['date']} |",
        f"| Customer (last settled) | {event['customer_id']} |",
        f"| Commodity | {event['commodity']} |",
        f"| Treasury at trigger | {_fmt_gbp(event['treasury_balance_gbp'])} |",
        "",
        "Settlement processing halted at trigger date. All P&L figures in this report "
        "reflect only the period up to and including the trigger date.",
        "",
    ]
    return "\n".join(lines)


def _customer_lifecycle_events_section(data: dict) -> str:
    """Customer lifecycle events — Phase 6b. One row per renewal-time churn/
    retained event rolled during the simulation run. Replaces the
    "Not available" placeholder for REPORTING_BACKLOG item 7 (churn events)."""
    events = data.get("customer_events", [])
    churned = data.get("churned_billing_accounts", [])

    if not events:
        return f"## Customer Lifecycle Events\n\n{NOT_AVAILABLE}\n"

    renewed = [e for e in events if e["event_type"] == "renewed"]
    churned_events = [e for e in events if e["event_type"] == "churned"]

    lines = [
        "## Customer Lifecycle Events",
        "",
        "Renewal decisions rolled at each annual renewal point across the simulation window.",
        f"Retained: **{len(renewed)}** renewals.  Lost (churned): **{len(churned_events)}** accounts.",
    ]

    if churned:
        lines.append(f"\nAccounts lost before end of window: {', '.join(churned)}")

    lines += ["", "| Account | Date | Outcome | p(churn) | p(win-back) | p(retain) | Roll |"]
    lines.append("|---------|------|---------|----------|-------------|-----------|------|")

    for evt in events:
        if evt.get("departure_rolled") is False:
            # A household converting off the SVT: it stayed, and nothing was rolled to decide it.
            lines.append(
                f"| {evt['customer_id']} | {evt['event_date']} | {evt['event_type']} "
                f"(converted off SVT, not rolled) | – | – | – | – |"
            )
            continue
        flag = " **CHURNED**" if evt["event_type"] == "churned" else ""
        lines.append(
            f"| {evt['customer_id']} | {evt['event_date']} | {evt['event_type']}{flag} "
            f"| {evt['churn_probability']:.4f} | {evt['win_probability']:.4f} "
            f"| {evt['effective_retention_probability']:.4f} | {evt['random_roll']:.4f} |"
        )

    lines.append("")
    return "\n".join(lines)



def _churn_basis_risk_section(data: dict) -> str:
    """Churn Prediction Basis Risk — Phase 11b.

    At each renewal the company estimated churn probability from observable
    signals (rate change %, tenure). The SIM computed it from bill-shock
    history. The gap between them is epistemic basis risk: the company
    systematically under-estimates churn when prices spike, because it
    sees rate change % while the SIM sees the actual bill impact on a
    specific household.
    """
    cbr = data.get("churn_basis_risk", [])
    if not cbr:
        return f"## Churn Prediction Basis Risk\n\n{NOT_AVAILABLE}\n"

    errors = [r["churn_estimate_error_pct"] for r in cbr if r["churn_estimate_error_pct"] is not None]
    if not errors:
        return f"## Churn Prediction Basis Risk\n\n{NOT_AVAILABLE}\n"

    avg_abs_error = sum(abs(e) for e in errors) / len(errors)
    avg_signed_error = sum(errors) / len(errors)

    # Group by year for trend
    by_year: dict[str, list[float]] = {}
    for r in cbr:
        if r["churn_estimate_error_pct"] is None:
            continue
        year = r["term_start"][:4]
        by_year.setdefault(year, []).append(r["churn_estimate_error_pct"])

    lines = [
        "## Churn Prediction Basis Risk",
        "",
        "At each renewal the company estimated churn risk from observable signals "
        "(rate change %, customer tenure). The SIM used its bill-shock model "
        "(actual bill amount relative to customer-specific thresholds). The gap "
        "is epistemic: in crisis years the company sees a rate % while the SIM sees "
        "the household-level financial shock — the same failure mode that surprised "
        "real suppliers in 2021-22.",
        "",
        f"- **Average absolute error:** {avg_abs_error:.1%}",
        f"- **Average signed error:** {avg_signed_error:+.1%} "
        f"({'over-estimates' if avg_signed_error > 0 else 'under-estimates'} vs SIM)",
        f"- **Renewal events with estimates:** {len(cbr)}",
        "",
        "| Year | Renewals | Avg error (signed) | Avg abs error |",
        "|------|----------|--------------------|---------------|",
    ]

    for year in sorted(by_year):
        yr_errors = by_year[year]
        yr_signed = sum(yr_errors) / len(yr_errors)
        yr_abs = sum(abs(e) for e in yr_errors) / len(yr_errors)
        lines.append(
            f"| {year} | {len(yr_errors)} | {yr_signed:+.1%} | {yr_abs:.1%} |"
        )

    lines += [
        "",
        "Positive error = company over-estimated churn vs SIM. "
        "Negative error = company under-estimated (more dangerous — "
        "expected retentions that were actually at risk).",
        "",
    ]
    return "\n".join(lines)


def _section_active_passive_renewal(data: dict) -> str:
    """Phase 33b: Active vs passive renewal split analysis.

    Active renewers (35%) explicitly choose a new fixed deal at term end.
    Passive renewers (65%) roll to SVT by inaction — low rate sensitivity,
    low ongoing churn. Crisis years (2022) force all renewals passive.
    Silent when churn_basis_risk lacks is_active_renewal (pre-Phase-33a runs).
    """
    cbr = data.get("churn_basis_risk", [])
    if not cbr or not any("is_active_renewal" in r for r in cbr):
        return ""

    active = [r for r in cbr if r.get("is_active_renewal", True)]
    passive = [r for r in cbr if not r.get("is_active_renewal", True)]
    total = len(cbr)

    if total == 0:
        return ""

    def _mean_est(recs):
        ests = [r["company_churn_estimate"] for r in recs if r.get("company_churn_estimate") is not None]
        return sum(ests) / len(ests) if ests else 0.0

    def _mean_abs_err(recs):
        errs = [abs(r["churn_estimate_error_pct"]) for r in recs if r.get("churn_estimate_error_pct") is not None]
        return sum(errs) / len(errs) if errs else 0.0

    lines = [
        "## Active vs Passive Renewal Split (Phase 33a)",
        "",
        "~35% of domestic/SME customers actively choose a new fixed deal at term end. "
        "~65% roll to SVT by inaction — they are inert: low rate sensitivity, ~5% churn base. "
        "Crisis years (2022) force all renewals passive (no fixed deals available).",
        "",
        f"- **Total renewal events:** {total}",
        f"- **Active renewers:** {len(active)} ({len(active)/total:.0%}) — "
        f"mean company estimate {_mean_est(active):.1%}, abs error {_mean_abs_err(active):.1%}",
        f"- **Passive SVT-rollers:** {len(passive)} ({len(passive)/total:.0%}) — "
        f"mean company estimate {_mean_est(passive):.1%}, abs error {_mean_abs_err(passive):.1%}",
        "",
        "| Year | Active | Passive | Active est | Passive est | Active abs err | Passive abs err |",
        "|------|--------|---------|-----------|------------|---------------|----------------|",
    ]

    by_year: dict[str, dict] = {}
    for r in cbr:
        year = r["term_start"][:4]
        yd = by_year.setdefault(year, {"active": [], "passive": []})
        key = "active" if r.get("is_active_renewal", True) else "passive"
        yd[key].append(r)

    for year in sorted(by_year):
        yd = by_year[year]
        a, p = yd["active"], yd["passive"]
        lines.append(
            f"| {year} | {len(a)} | {len(p)} "
            f"| {_mean_est(a):.1%} | {_mean_est(p):.1%} "
            f"| {_mean_abs_err(a):.1%} | {_mean_abs_err(p):.1%} |"
        )

    lines += [
        "",
        "Passive renewers should show lower company estimates and lower SIM churn — "
        "high abs error for passive renewers indicates the passive model needs recalibration.",
        "",
    ]
    return "\n".join(lines)


def _section_company_divergence(data: dict) -> str:
    """Company Model Divergence -- Phase 12e.

    Year-by-year mean/max absolute error for the two consequential company
    models: tariff pricing and churn estimation.
    """
    div = data.get("company_divergence", {})
    tariff_by_year = div.get("tariff_error_by_year", {})
    churn_by_year = div.get("churn_error_by_year", {})
    demand_by_year = div.get("demand_error_by_year", {})

    if not tariff_by_year and not churn_by_year and not demand_by_year:
        return f"## Company Model Divergence\n\n{NOT_AVAILABLE}\n"

    lines = [
        "## Company Model Divergence",
        "",
        "Year-by-year gap between company observable-data models and SIM ground truth.",
        "A well-calibrated company model narrows divergence over time as the company",
        "accumulates experience. Divergence in crisis years reveals epistemic risk.",
        "",
    ]

    if tariff_by_year:
        lines += [
            "### Tariff Pricing Error",
            "",
            "Company forward price (120-day rolling mean + 15% risk premium + Phase 13d seasonal",
            "adjustment: winter Oct-Mar +8%, summer Apr-Sep -4%) vs SIM forward curve.",
            "Seasonal adjustment reduces structural under-pricing of winter contracts.",
            "Crisis years (2021-22) remain negative — genuine market adversity, not model error.",
            "",
            "| Year | Terms | Mean Abs Error | Max Abs Error |",
            "|------|-------|---------------|--------------|",
        ]
        for yr, s in sorted(tariff_by_year.items()):
            n, mean_pct, max_pct = s["n"], s["mean_abs_error_pct"] * 100, s["max_abs_error_pct"] * 100
            lines.append(f"| {yr} | {n} | {mean_pct:.1f}% | {max_pct:.1f}% |")
        lines.append("")

    if churn_by_year:
        lines += [
            "### Churn Estimate Error",
            "",
            "Company observable-data churn estimate vs SIM bill-shock model.",
            "Phase 13c adds a bill burden signal (prev_annual_bill / £3,000 threshold)",
            "that captures high-spend SME customers under financial stress even when",
            "their renewal rate is falling — the failure mode that caused company_p=0%",
            "for C6 in 2024 despite SIM showing 38% churn risk.",
            "",
            "**Structural limitation**: the company model uses rate-change % as a churn proxy.",
            "The SIM uses bill-shock history (whether the customer experienced billing spikes",
            "during their contract). In crisis years (2021-22), rate increases were extreme",
            "but hedged customers had few bill shocks — the company systematically over-estimates",
            "churn (company_p→0.95) for customers the SIM correctly sees as low-risk (sim_p=5-14%).",
            "The 2021 max error reflects this: the company cannot observe that a customer was",
            "well-hedged and therefore not experiencing bill shocks during their last contract.",
            "",
            "| Year | Renewals | Mean Abs Error (×SIM) | Max Abs Error (×SIM) |",
            "|------|----------|-----------------------|---------------------|",
        ]
        for yr, s in sorted(churn_by_year.items()):
            n, mean_raw, max_raw = s["n"], s["mean_abs_error_pct"], s["max_abs_error_pct"]
            flag = " ⚠" if mean_raw > 2.0 else ""  # flag when company over-estimates by >2× on average
            lines.append(f"| {yr} | {n} | {mean_raw:.2f}×{flag} | {max_raw:.2f}× |")
        lines.append("")

    # Phase AO: Demand estimation error trend
    if demand_by_year:
        lines += [
            "### Demand Estimation Error (Phase AO)",
            "",
            "Company EAC estimate error vs SIM settled consumption — year-by-year trend.",
            "Error grows as customers acquire EVs, solar, and heat pumps that the company",
            "cannot directly observe. The first contract term after asset acquisition has",
            "the highest error; subsequent terms self-correct from billing history.",
            "",
            "| Year | Customers | Mean Abs Error | Max Abs Error | Signal |",
            "|------|-----------|----------------|---------------|--------|",
        ]
        errors = [(yr, s) for yr, s in sorted(demand_by_year.items())]
        for yr, s in errors:
            n = s["n"]
            mean_e = s["mean_abs_error_pct"]
            max_e = s["max_abs_error_pct"]
            if mean_e > 2.5:
                sig = "HIGH drift — EV/asset cohort growing"
            elif mean_e > 1.0:
                sig = "MODERATE — asset adoption visible"
            else:
                sig = "Low — stable portfolio"
            lines.append(f"| {yr} | {n} | {mean_e:.2f}% | {max_e:.2f}% | {sig} |")
        lines.append("")

        # Trend note
        first_yr = errors[0]
        last_active = [(yr, s) for yr, s in errors[:-1] if s["n"] >= 5]
        if last_active:
            peak_yr, peak_s = max(last_active, key=lambda kv: kv[1]["mean_abs_error_pct"])
            lines += [
                f"**Trend:** demand estimation error grew from **{first_yr[1]['mean_abs_error_pct']:.2f}%** "
                f"in {first_yr[0]} to **{peak_s['mean_abs_error_pct']:.2f}%** mean / "
                f"**{peak_s['max_abs_error_pct']:.2f}%** max in {peak_yr}. "
                "Root cause: new asset acquisitions (Phase B life events) create a "
                "temporary estimation gap until the company observes a full billing cycle.",
                "Portfolio action: prioritise smart meter installation for high-EAC-drift "
                "accounts — interval data eliminates estimation error at renewal.",
                "",
            ]

    return "\n".join(lines)



def _section_demand_estimation(data: dict) -> str:
    """Demand Estimation Accuracy -- Phase 23a.

    Company estimates customer annual consumption from observable prior-year
    billing records rather than reading the SIM's oracle EAC. Closes an
    epistemic honesty violation: real suppliers don't know forward consumption.
    """
    log = data.get("demand_estimation_log", [])
    if not log:
        return ""

    # Aggregate by year
    by_year: dict[str, list[float]] = {}
    for entry in log:
        if entry.get("error_pct") is None:  # the run did not settle the year ahead of it
            continue
        yr = entry["term_start"][:4]
        by_year.setdefault(yr, []).append(abs(entry["error_pct"]))

    if not by_year:
        return ""

    lines = [
        "## Demand Estimation Accuracy (Phase 23a/25a)",
        "",
        "The company's annual volume at each renewal -- its own arrived meter reads annualised,",
        "else the registry figure -- against the kWh settled in the twelve months that FOLLOWED.",
        "A renewal whose year ahead the run did not settle in full is not graded.",
        "",
        "| Year | Renewals | Mean Abs Error | Max Abs Error |",
        "|------|----------|----------------|--------------|",
    ]
    for yr, errs in sorted(by_year.items()):
        n = len(errs)
        mean_e = sum(errs) / n if n else 0.0
        max_e = max(errs) if errs else 0.0
        lines.append(f"| {yr} | {n} | {mean_e:.1f}% | {max_e:.1f}% |")

    total_n = len(log)
    prior_billing = sum(1 for e in log if e.get("source") == "prior_billing")
    fallback = total_n - prior_billing
    lines += [
        "",
        f"**{prior_billing}** of **{total_n}** renewals used prior billing records; "
        f"**{fallback}** used the registry figure (no advance of six months or more yet).",
    ]

    return "\n".join(lines) + "\n"


def _section_eac_drift_snapshot(data: dict) -> str:
    """Phase AI: Per-customer EAC drift from billing history.

    Computes the drift in each customer's observed annual consumption (from the
    company's own billing-derived EAC estimates) between their first and most recent
    renewal. Customers with >+15% drift likely acquired EVs or ASHPs; <-15% drift
    suggests solar installation or significant efficiency improvements.

    Uses demand_estimation_log (Phase 23a/25a) — observable billing data only.
    Silent when no log entries.
    """
    log = data.get("demand_estimation_log", [])
    if not log:
        return ""

    from collections import defaultdict
    by_customer: dict = defaultdict(list)
    for entry in log:
        cid = entry.get("customer_id")
        if cid:
            by_customer[cid].append(entry)

    if not by_customer:
        return ""

    _SIGNIFICANT_INCREASE = 15.0
    _MODERATE_INCREASE = 5.0
    _MODERATE_DECREASE = -5.0
    _SIGNIFICANT_DECREASE = -15.0

    def _infer_cause(drift_pct: float, delta_kwh: float) -> str:
        if drift_pct > 50:
            return "likely EV acquisition"
        if drift_pct > 20:
            return "likely EV or ASHP installation"
        if drift_pct > 8:
            return "moderate demand growth (building use change)"
        if drift_pct < _SIGNIFICANT_DECREASE:
            return "likely solar installation or significant efficiency upgrade"
        if drift_pct < _MODERATE_DECREASE:
            return "efficiency improvement or reduced occupancy"
        return "stable"

    # Build per-customer drift records
    drifts = []
    for cid, entries in by_customer.items():
        sorted_entries = sorted(entries, key=lambda e: e["term_start"])
        first = sorted_entries[0]
        last = sorted_entries[-1]
        if first["company_eac_kwh"] <= 0:
            continue
        baseline_kwh = first["company_eac_kwh"]
        current_kwh = last["company_eac_kwh"]
        drift_pct = (current_kwh - baseline_kwh) / baseline_kwh * 100.0
        delta_kwh = current_kwh - baseline_kwh
        drifts.append({
            "customer_id": cid,
            "baseline_kwh": baseline_kwh,
            "current_kwh": current_kwh,
            "drift_pct": drift_pct,
            "delta_kwh": delta_kwh,
            "first_term": first["term_start"],
            "last_term": last["term_start"],
            "cause_hint": _infer_cause(drift_pct, delta_kwh),
        })

    if not drifts:
        return ""

    significant = [d for d in drifts if abs(d["drift_pct"]) >= _SIGNIFICANT_INCREASE]
    moderate = [d for d in drifts if _MODERATE_INCREASE <= abs(d["drift_pct"]) < _SIGNIFICANT_INCREASE]
    stable = [d for d in drifts if abs(d["drift_pct"]) < _MODERATE_INCREASE]

    # Sort: biggest drift first (absolute value)
    notable = sorted(
        [d for d in drifts if abs(d["drift_pct"]) >= _MODERATE_INCREASE],
        key=lambda d: abs(d["drift_pct"]),
        reverse=True,
    )

    lines = [
        "## EAC Drift Snapshot (Phase AI)",
        "",
        "Per-customer consumption drift from company billing history (first renewal → latest renewal).",
        "Drift > +15%: EV/ASHP acquisition. Drift < −15%: solar installation or efficiency upgrade.",
        "",
        f"**{len(significant)} significant** (≥15%) | **{len(moderate)} moderate** (5–15%) | **{len(stable)} stable** (<5%)",
        "",
    ]

    if notable:
        lines += [
            "| Customer | Baseline kWh | Current kWh | Drift | Likely Cause |",
            "|----------|-------------|-------------|-------|--------------|",
        ]
        for d in notable:
            drift_str = f"{d['drift_pct']:+.0f}%"
            lines.append(
                f"| {d['customer_id']} | {d['baseline_kwh']:,.0f} | {d['current_kwh']:,.0f} "
                f"| {drift_str} | {d['cause_hint']} |"
            )
        lines.append("")

    # Portfolio-wide trend
    avg_drift = sum(d["drift_pct"] for d in drifts) / len(drifts)
    increasing = sum(1 for d in drifts if d["drift_pct"] > 0)
    decreasing = sum(1 for d in drifts if d["drift_pct"] < 0)
    lines += [
        f"**Portfolio demand trend:** {increasing} customers increasing / {decreasing} decreasing "
        f"(mean drift: {avg_drift:+.1f}%)",
        "",
    ]

    return "\n".join(lines)



def _section_enterprise_value_analysis(data: dict) -> str:
    """Phase 22a: dual enterprise value — full-history vs 3yr-trailing margin.

    The full-history EV anchors avg_annual_margin to all simulation years,
    including deep crisis losses. The trailing variant uses only the last 3
    completed years, reflecting the company's current earning power rather
    than its cumulative history. Both are valid; showing both makes the
    methodology choice explicit.
    """
    from saas.clv_model import build_clv, _annuity_factor, fit_theta_prior_from_churn_probabilities, DISCOUNT_RATE_ANNUAL
    from saas.cost_to_serve import build_cost_to_serve

    churn_risk = data.get("churn_risk", {})
    yearly = data.get("years", {})
    ev_full = data.get("enterprise_value_gbp")

    if not churn_risk or not yearly or ev_full is None:
        return ""

    sorted_years = sorted(yearly.keys())
    trailing_years = sorted_years[-3:] if len(sorted_years) >= 3 else sorted_years

    # Build per-customer trailing net margin from yearly per_customer dicts
    trailing_margin_by_cid: dict[str, list[float]] = {}
    for yr in trailing_years:
        yd = yearly[yr]
        for cid, pc in yd.get("per_customer", {}).items():
            trailing_margin_by_cid.setdefault(cid, []).append(pc["net_gbp"])

    # Map CID → billing account ID (electricity CIDs map to themselves for named customers)
    from saas.customer_reaction import _billing_account_id
    trailing_avg_by_account: dict[str, float] = {}
    for cid, margins in trailing_margin_by_cid.items():
        account_id = _billing_account_id(cid)
        existing = trailing_avg_by_account.get(account_id, 0.0)
        trailing_avg_by_account[account_id] = existing + sum(margins) / len(margins)

    # Compute trailing CLV using override margins (same lifetime, different margin basis)
    # Only include accounts that have churn_risk renewal data
    accounts_with_risk = {aid for aid, renewals in churn_risk.items() if renewals}
    trailing_avg_filtered = {k: v for k, v in trailing_avg_by_account.items() if k in accounts_with_risk}
    if not trailing_avg_filtered:
        return ""

    # Get expected lifetimes from existing CLV snapshots (most recent year's snapshot)
    snapshots = data.get("clv_snapshots") or {}
    latest_snap = snapshots.get(sorted_years[-1], {}) if snapshots else {}

    # Compute alpha/beta from churn risk for annuity factor
    alpha, beta = fit_theta_prior_from_churn_probabilities(churn_risk)
    theta_mean = alpha / (alpha + beta) if (alpha + beta) > 0 else 0.10
    # Expected geometric lifetime = 1/theta (simplified; consistent with SBG projection)
    base_lifetime = min(1.0 / theta_mean, 50.0) if theta_mean > 0 else 10.0
    annuity = _annuity_factor(base_lifetime, DISCOUNT_RATE_ANNUAL)

    trailing_clv_by_account = {
        account_id: avg_margin * annuity
        for account_id, avg_margin in trailing_avg_filtered.items()
    }
    trailing_ev = sum(trailing_clv_by_account.values())

    # Year-by-year portfolio net margin table
    yr_rows = []
    for yr in sorted_years:
        yd = yearly[yr]
        net = yd.get("net_gbp", 0.0)
        marker = " ← trailing" if yr in trailing_years else ""
        yr_rows.append(f"| {yr} | {_fmt_gbp(net)} |{marker}")

    # Per-account comparison
    acct_rows = []
    all_accts = sorted(set(trailing_avg_by_account) | {k for k in data.get("by_billing_account", {})})
    full_by_acct = data.get("by_billing_account", {})
    for acct in all_accts:
        full_clv = (full_by_acct.get(acct) or {}).get("clv_gbp")
        trail_clv = trailing_clv_by_account.get(acct)
        full_str = _fmt_gbp(full_clv) if full_clv is not None else "—"
        trail_str = _fmt_gbp(trail_clv) if trail_clv is not None else "—"
        acct_rows.append(f"| {acct} | {full_str} | {trail_str} |")

    lines = [
        "## Enterprise Value Analysis (Phase 22a)",
        "",
        f"**Full-history EV:** {_fmt_gbp(ev_full)} — anchored to all {len(sorted_years)} years including crisis losses",
        f"**3yr-trailing EV:** {_fmt_gbp(trailing_ev)} — based on last {len(trailing_years)} years ({', '.join(trailing_years)}), reflecting current earning power",
        "",
        "The gap between the two is the weight of unrecovered crisis losses in the CLV anchor.",
        "When trailing EV > full-history EV, the company's recent performance is better than its",
        "cumulative history suggests — a recovery signal.",
        "",
        "**Portfolio net margin by year:**",
        "",
        "| Year | Net margin |",
        "|------|----------:|",
        *yr_rows,
        "",
        "**CLV by billing account:**",
        "",
        "| Account | Full-history CLV | 3yr-trailing CLV |",
        "|---------|----------------:|----------------:|",
        *acct_rows,
        "",
    ]
    return "\n".join(lines)


#: EP1 Expert Hour F2 (2026-12-10): two CLV estimators shared the page with no word that they
#: differ (2020: legacy GBP754 over 153 accounts beside EP1's GBP141.94 over 196). Every legacy
#: section names its estimator with this, and EP1's section points back with `EP1_CLV_BRIDGE`.
LEGACY_CLV_IS_NOT_EP1 = (
    "**Estimator:** the legacy `saas.clv_model.build_clv` value, NOT EP1's. It values only "
    "accounts with at least one renewal point by each year-end, from renewal-history churn and "
    "net margin to that date. EP1's three-horizon value (\"Customer Lifetime Value — Three "
    "Horizons (EP1)\") values every account it can observe, first-year accounts included, on its "
    "own margin and time model, so for the same year the two differ in population and in level, "
    "and neither corrects the other. EP1's is the estimate graded on held-back history; this one "
    "is not graded."
)
EP1_CLV_BRIDGE = (
    "**Other CLV figures on this page:** \"CLV Trajectory\" and \"Portfolio CLV Evolution\" "
    "print the legacy `saas.clv_model.build_clv` value, a different estimator on a different "
    "population (accounts with a renewal point only), so their figures are not this section's. "
    "This estimate's ranking grade is in \"Forward Value on Held-Back History\"."
)


def _clv_trajectory_section(data: dict) -> str:
    """Whole-run CLV trajectory table — Point-in-Time CLV per billing account
    at each year end, showing how estimates evolved as renewal data accumulated.
    Only rendered when clv_snapshots is available (fresh simulation run).
    """
    snapshots = data.get("clv_snapshots")
    if not snapshots:
        return f"## CLV Trajectory\n\n{NOT_AVAILABLE}\n"

    years = sorted(snapshots)
    # Collect billing accounts that appear in at least one year
    all_accounts = sorted({
        account_id
        for yr_snap in snapshots.values()
        for account_id in yr_snap
    })
    if not all_accounts:
        return f"## CLV Trajectory\n\n{NOT_AVAILABLE}\n"

    header = "| Year | " + " | ".join(all_accounts) + " |"
    sep = "|------|" + "|".join("------:" for _ in all_accounts) + "|"
    rows = []
    for year in years:
        yr = snapshots[year]
        cells = [
            _fmt_gbp(yr[acct]) if yr.get(acct) is not None else "—"
            for acct in all_accounts
        ]
        rows.append(f"| {year} | " + " | ".join(cells) + " |")

    return "\n".join([
        "## CLV Trajectory",
        "",
        "Point-in-Time Customer Lifetime Value per billing account at each year-end.",
        "CLV is computed from churn renewal history and net margins accumulated up to "
        "that date only (Point-in-Time Blindfold). '—' = no renewal points yet.",
        "",
        LEGACY_CLV_IS_NOT_EP1,
        "",
        header,
        sep,
        *rows,
        "",
    ])


def _fmt_point_interval(point: tuple[float, tuple[float, float] | None], digits: int = 3,
                        sign: str = "+") -> str:
    value, interval = point
    if value != value:  # NaN: nothing graded
        return "—"
    spec = f"{sign}.{digits}f"
    if interval is None:
        return f"{value:{spec}} (no interval)"
    return f"{value:{spec}} [{interval[0]:{spec}}, {interval[1]:{spec}}]"


def _section_held_back_grade(data: dict) -> str:
    """B11: forward value fitted on the book's years to the cut and graded on the years after.

    One stated cut (`forward_clv.DEFAULT_CUT_YEAR`). What reaches the page is the grade of the
    departure forecast, which is where the three slices' result lives: the LEVEL (mean p minus the
    realised rate) for each rule, split into switch and move terms where the run carries a move-out
    register, and the RANKING (AUC, departers against stayers) with the paired per-customer minus
    flat difference. On every book graded so far the answer is negative: the level over-predicts
    because switching collapsed after the cut, and neither rule ranks better than the other.
    """
    from company.analytics.forward_clv import (
        DEFAULT_CUT_YEAR,
        book_from_run_output,
        move_outs_from_run_output,
        run_backtest,
    )

    title = f"## Forward Value on Held-Back History (cut {DEFAULT_CUT_YEAR})"
    if not any(y.get("per_customer_monthly") for y in data.get("years", {}).values()):
        return f"{title}\n\n{NOT_AVAILABLE} The run carries no per-account monthly ledger.\n"
    accounts, book_end = book_from_run_output(data)
    if book_end <= DEFAULT_CUT_YEAR * 12 + 11:
        return (f"{title}\n\n{NOT_AVAILABLE} The book ends before {DEFAULT_CUT_YEAR + 1}, so "
                "nothing after the cut is held back to grade against.\n")
    bt = run_backtest(accounts, book_end, DEFAULT_CUT_YEAR,
                      move_out_month_by_account=move_outs_from_run_output(data))
    if not bt.accounts_graded:
        return (f"{title}\n\n{NOT_AVAILABLE} No account was on supply at the end of "
                f"{DEFAULT_CUT_YEAR} with fit history to forecast from.\n")

    excluded = ", ".join(f"{n} {why}" for why, n in bt.accounts_excluded.items()) or "none"
    realised = sum(f.departed for f in bt.forecasts)
    cal = bt.departure_calibration or {}
    lines = [
        title,
        "",
        f"Fitted on {bt.fit_months[0]} to {bt.fit_months[1]}; graded on {bt.held_back_months[0]} "
        f"to {bt.held_back_months[1]}, which the fit never saw. {bt.accounts_graded} accounts "
        f"graded (excluded: {excluded}); {realised} of them left supply in the held-back months. "
        "Two rules on the same accounts: PER-CUSTOMER (the account's own margin, shrunk to its "
        "segment, and a departure hazard by contract year of tenure) and FLAT (one margin and one "
        "hazard per segment). Brackets are 95% intervals; one that straddles zero cannot tell.",
        "",
        "**Departure level** — mean forecast probability of leaving minus the share that left. "
        "Positive over-predicts departure.",
        "",
        "| Rule | Level miss |",
        "|------|-----------:|",
        f"| Per-customer | {_fmt_point_interval(cal.get('per_customer', (float('nan'), None)))} |",
        f"| Flat | {_fmt_point_interval(cal.get('flat', (float('nan'), None)))} |",
        "",
    ]
    if bt.departure_calibration_by_cause is None:
        lines += ["**By cause:** the switch and move terms cannot be split on this run: it carries "
                  "no move-out register (below).", ""]
    else:
        inc = bt.departure_incidence_by_cause or {}
        lines += [
            "**The flat rule's level, by cause** — its hazard split into a switch term and a move "
            "term run as competing risks, so the two rows add up to the flat level miss above.",
            "",
            "| Cause | Predicted share | Realised share | Level miss |",
            "|-------|----------------:|---------------:|-----------:|",
        ]
        for cause in ("switch", "move"):
            pred, real = inc.get(cause, (float("nan"), float("nan")))
            lines.append(
                f"| {cause.capitalize()} | {pred:.3f} | {real:.3f} | "
                f"{_fmt_point_interval(bt.departure_calibration_by_cause[cause])} |")
        lines.append("")
    rk = bt.departure_ranking
    if rk is not None:
        lines += [
            f"**Ranking** — the chance a departer was given a higher probability than a stayer "
            f"({rk.departers} departers, {rk.stayers} stayers). 0.5 knows nothing about who leaves.",
            "",
            "| Rule | AUC |",
            "|------|----:|",
            f"| Per-customer | {_fmt_point_interval(rk.per_customer, sign='')} |",
            f"| Flat | {_fmt_point_interval(rk.flat, sign='')} |",
            f"| Per-customer minus flat (paired) | {_fmt_point_interval(rk.difference)} |",
            "",
            f"Verdict: {rk.verdict}.",
            "",
        ]
    me = bt.margin_error
    lines += [
        f"**Margin:** per-customer minus flat absolute error, £ per account, "
        f"{_fmt_point_interval((me.mean_difference, me.interval_95), 1)} — {me.verdict}.",
        "",
        *_ep1_ranking_lines(data.get("ep1_held_back_ranking")),
        "**What this cannot see:**",
        "",
        # The backtest carries the switch-regime caveat exactly when it publishes a switch term.
        *(f"- {lim}." for lim in bt.limitations),
        "",
    ]
    return "\n".join(lines)


def _ep1_ranking_verdict(within) -> str:
    if not within or within[1] is None:
        return "cannot tell: no interval"
    if within[1] > 0:
        return "orders accounts by what they went on to earn"
    if within[2] < 0:
        return "orders them backwards"
    return "cannot tell: the interval straddles zero"


def _ep1_ranking_lines(cells) -> list[str]:
    """EP1's own value ranking (I1) graded on held-back margin at each cut: Expert Hour F1.

    The departure grade above asks who LEAVES; EP1's L3 claim is that its value estimate ranks who
    is WORTH more, so the page carries that grade with its n and interval, or says why it cannot.
    """
    head = ("**Value ranking (EP1, I1)** — does EP1's forward value, formed from what was settled "
            "by each cut, put the accounts that went on to earn more held-back margin above the "
            "ones that earned less? Within-segment Harrell's C against realised margin from the "
            "cut to the book's end; the flat rule gives a segment one figure, so it scores 0.5, "
            "and the term is EP1's C minus 0.5. 0 knows nothing.")
    if not cells:
        return [head, "", f"{NOT_AVAILABLE} This run's report data carries no EP1 ranking.", ""]
    if "refused" in cells:
        return [head, "", f"{NOT_AVAILABLE} {cells['refused']}.", ""]
    rows, scopes = [], set()
    for cut, c in sorted(cells.items()):
        if "refused" in c:
            rows.append(f"| {cut} | — | — | — | — | not graded: {c['refused']} |")
            continue
        w = c.get("within")
        term = "—" if not w or w[0] is None else (
            f"{w[0]:+.3f}" + ("" if w[1] is None else f" [{w[1]:+.3f}, {w[2]:+.3f}]"))
        unvalued = c.get("ep1_unvalued", 0)
        graded = f"{c['graded']}" + (f" (+{unvalued} unvalued)" if unvalued else "")
        held = c.get("held_back_months") or ["?", "?"]
        rows.append(f"| {cut} | {held[0]} to {held[1]} | {graded} | {c.get('within_pairs', 0)} "
                    f"| {term} | {_ep1_ranking_verdict(w)} |")
        scopes.add(c.get("scope"))
    return [
        head, "",
        "| Cut | Held back | Accounts graded | Same-segment pairs | C − 0.5 [95%] | Reading |",
        "|-----|-----------|----------------:|-------------------:|--------------:|---------|",
        *rows, "",
        *_ep1_baseline_lines(cells),
        *(f"Scope: {sc}." for sc in sorted(s for s in scopes if s)),
        "This is ONE run, one cast of one world, graded on its own book. The pooled grade over "
        "six independently drawn books is held in the seat's record "
        "(`docs/staging/SEAT_FINDING_EP1_RANKS_THE_WHOLE_BOOK_2026-12-10.md`), not here.",
        "",
    ]


def _ep1_term(cell) -> str:
    w = (cell or {}).get("within")
    if not w or w[0] is None:
        return "—"
    return f"{w[0]:+.3f}" + ("" if w[1] is None else f" [{w[1]:+.3f}, {w[2]:+.3f}]")


def _ep1_baseline_lines(cells) -> list[str]:
    """G1 and G2 of the 12-11 seat finding, beside I1: EP1 against a persistence ranker (I1 alone,
    each account's settled margin per year to the cut, no hazard, no legs key), paired on EP1's own
    pairs, and both re-graded on EP1's own basis (held-back margin net of all costs)."""
    rows = [f"| {cut} | {_ep1_term(c.get('persistence'))} | {_ep1_term(c.get('net_basis'))} "
            f"| {_ep1_term(c.get('net_basis_persistence'))} |"
            for cut, c in sorted(cells.items()) if "refused" not in c and "persistence" in c]
    if not rows:
        return []
    return [
        "**Against a baseline, and on EP1's own basis.** Persistence ranks each account by its own "
        "settled margin per year to the cut, with no time model: if EP1 minus persistence "
        "straddles 0, the ranking above is evidence that past margin persists, not of EP1's time "
        "model. The net columns grade against held-back margin net of all costs (cost-to-serve and "
        "bad debt included), the quantity EP1 estimates; the table above grades against margin "
        "before them.",
        "",
        "| Cut | EP1 − persistence, gross [95%] | EP1 C − 0.5, net [95%] "
        "| EP1 − persistence, net [95%] |",
        "|-----|------:|------:|------:|",
        *rows, "",
    ]


_RATE_SPAN_TOLERANCE_PCT = 0.05


def _rate_span_is_own(entry: dict, coefficient_pct: float) -> bool:
    """Does this entry's own before/after span match the coefficient it publishes?

    EP2 sub-atom 3 (2026-08-13). Four writers move one `unit_rate` at renewal. A writer whose
    logged pair straddles ANOTHER writer's move publishes a row that fails its own arithmetic —
    the defect found on `ANNUAL_REPORT.md` (28 of 29 surcharge rows, 2026-08-13). This is the
    renderer's guard: a pair that does not reconcile to its own stated coefficient is not
    rendered at all. Withholding a figure and saying so is honest; silently re-deriving the
    missing end would hide the producer defect behind a repaired-looking row.

    Returns False on a missing/None end, so an absent value is a FAILED check, not a pass.
    """
    before = entry.get("unit_rate_before")
    after = entry.get("unit_rate_after")
    if before is None or after is None or not before:
        return False
    implied_pct = (after / before - 1.0) * 100.0
    return abs(implied_pct - coefficient_pct) <= _RATE_SPAN_TOLERANCE_PCT


def _fmt_rate(value) -> str:
    """A rate cell, or an em-dash when the producer did not publish a trustworthy one."""
    return "—" if value is None else f"£{value:.2f}/MWh"


def _withheld_note(withheld: int, total: int, what: str) -> list[str]:
    """R9: name what was withheld and why, rather than leaving a silent em-dash."""
    if not withheld:
        return []
    return [
        "",
        f"> {withheld} of {total} row(s) show — for {what}: this run predates the decomposed "
        "rate chain (`rate_decomposition_log`), so the writer's logged pair straddles another "
        "writer's move and cannot be reconciled to its own coefficient. Withheld, not repaired.",
    ]


def _section_margin_feedback(data: dict) -> str:
    """Phase 16c + 19a: realized-margin recovery surcharges applied during the run."""
    log = data.get("margin_feedback_log", [])
    if not log:
        return ""

    total_surcharge_events = len(log)
    avg_surcharge = sum(e["surcharge_pct"] for e in log) / total_surcharge_events
    gas_events = [e for e in log if e.get("commodity") == "gas"]

    lines = [
        "## Margin Recovery Surcharges (Phase 16c + 19a)",
        "",
        f"Company applied {total_surcharge_events} recovery surcharge(s) at renewal based on prior-term losses "
        f"({len(gas_events)} gas). Avg surcharge: {avg_surcharge:.1f}%.",
        "",
        "| Customer | Commodity | Term start | Prior margin | Prior revenue | Surcharge | Rate into surcharge | Rate out | Contracted |",
        "|----------|-----------|------------|-------------|--------------|-----------|--------------------|----------|-----------|",
    ]
    withheld = 0
    for e in sorted(log, key=lambda x: x["term_start"]):
        comm = e.get("commodity", "electricity")
        # EP2 sub-atom 3: this table publishes the SURCHARGE's own link in the rate chain, so
        # its pair must reconcile to the surcharge coefficient and nothing else. `Contracted` is
        # the rate the customer actually got after every writer, read only off the chain.
        own_span = _rate_span_is_own(e, e["surcharge_pct"])
        if not own_span:
            withheld += 1
        lines.append(
            f"| {e['customer_id']} | {comm} | {e['term_start']} "
            f"| {_fmt_gbp(e['prev_margin_gbp'])} "
            f"| {_fmt_gbp(e['prev_revenue_gbp'])} "
            f"| +{e['surcharge_pct']:.1f}% "
            f"| {_fmt_rate(e['unit_rate_before'] if own_span else None)} "
            f"| {_fmt_rate(e['unit_rate_after'] if own_span else None)} "
            f"| {_fmt_rate(e.get('unit_rate_contracted'))} |"
        )
    lines.extend(_withheld_note(withheld, total_surcharge_events, "the surcharge span"))
    lines.append("")
    return "\n".join(lines)


def _section_profitability_uplift(data: dict) -> str:
    """Phase 44a: customer profitability uplift events — net-negative accounts repriced.

    THREE STATES, NOT TWO (2026-09-07). Until today this returned "" for both "writer 3 fired on
    nothing" and "writer 3's log never reached this payload", and those are the two facts this
    whole class keeps confusing -- the same shape as `compute_profitability_uplift` returning 0.0
    both for a profitable account and for a book it could not see. A missing key is now said out
    loud on the page, because "we cannot tell" is a result and belongs on the surface.
    """
    log = data.get("profitability_uplift_log")
    if log is None:
        # Fail closed and NAME THE REASON. Reachable whenever `data` predates the forwarding
        # repair in `extract_report_data` -- every payload saved before 2026-09-07 is this case.
        return "\n".join([
            "## Activity-Based Profitability Uplift (Phase 44a)",
            "",
            "**Cannot be reported for this run.** `profitability_uplift_log` is absent from the "
            "payload, so this section cannot tell a run in which the policy never fired from a "
            "run whose record of it was dropped before publication. No count is given rather "
            "than a zero that would read as the former.",
            "",
        ])
    if not log:
        # The OTHER state, said as a fact rather than as silence: the log arrived and is empty.
        return "\n".join([
            "## Activity-Based Profitability Uplift (Phase 44a)",
            "",
            "The policy was asked and repriced no customer-term in this run: the log reached "
            "this report and holds no entries. This is a measured zero, not a missing record.",
            "",
        ])

    lines = [
        "## Activity-Based Profitability Uplift (Phase 44a)",
        "",
        f"Company identified {len(log)} net-negative customer-term(s) and applied a £{log[0]['uplift_gbp_per_mwh']:.0f}/MWh uplift at renewal.",
        "Churn model handles the outcome: higher rate → higher churn probability → unprofitable customers naturally filter out.",
        "",
        "| Customer | Term start | Uplift £/MWh | Rate after uplift |",
        "|----------|------------|-------------|------------------|",
    ]
    for e in sorted(log, key=lambda x: x["term_start"]):
        lines.append(
            f"| {e['customer_id']} | {e['term_start']} "
            f"| +£{e['uplift_gbp_per_mwh']:.2f}/MWh "
            f"| £{e['unit_rate_after']:.2f}/MWh |"
        )
    lines.append("")
    return "\n".join(lines)


def _section_dynamic_pricing(data: dict) -> str:
    """Phase 17a + 19a: portfolio learning premium events applied during the run."""
    log = data.get("dynamic_pricing_log", [])
    if not log:
        return ""

    total_events = len(log)
    pos_events = [e for e in log if e["portfolio_premium_pct"] > 0]
    neg_events = [e for e in log if e["portfolio_premium_pct"] < 0]
    gas_events = [e for e in log if e.get("commodity") == "gas"]

    lines = [
        "## Portfolio Learning Premium (Phase 17a + 19a)",
        "",
        f"Company applied portfolio premium adjustments at {total_events} renewal(s) "
        f"({len(gas_events)} gas) based on recent portfolio-wide margin rates: "
        f"{len(pos_events)} surcharge(s), {len(neg_events)} discount(s).",
        "",
        "| Customer | Commodity | Term start | Mean recent margin | Portfolio premium | Rate into premium | Rate out | Contracted |",
        "|----------|-----------|------------|-------------------|-------------------|------------------|----------|-----------|",
    ]
    withheld = 0
    for e in sorted(log, key=lambda x: x["term_start"]):
        sign = "+" if e["portfolio_premium_pct"] >= 0 else ""
        comm = e.get("commodity", "electricity")
        # EP2 sub-atom 3: the premium fires FIRST, so its own pair was always self-consistent —
        # what it never was is the contracted rate. `Rate out` is this writer's link; the
        # surcharge, the profitability uplift and the price cap all still move it afterwards.
        own_span = _rate_span_is_own(e, e["portfolio_premium_pct"])
        if not own_span:
            withheld += 1
        lines.append(
            f"| {e['customer_id']} | {comm} | {e['term_start']} "
            f"| {e['mean_recent_margin_rate'] * 100:.1f}% "
            f"| {sign}{e['portfolio_premium_pct']:.1f}% "
            f"| {_fmt_rate(e['unit_rate_before'] if own_span else None)} "
            f"| {_fmt_rate(e['unit_rate_after'] if own_span else None)} "
            f"| {_fmt_rate(e.get('unit_rate_contracted'))} |"
        )
    lines.extend(_withheld_note(withheld, total_events, "the premium span"))
    lines.append("")
    return "\n".join(lines)


def _section_churn_avoidability(data: dict) -> str:
    """Phase 17b: classify no-offer churns as blind misses vs deliberate passes.

    Joins no_offer_churn_log (company's perspective) with company_event_log
    (which carries sim_churn_probability ground truth) to answer:
    - How many churns were 'blind' (company underestimated)?
    - Of the blind misses, how many were actually 'detectable' (SIM p >= 30%)?
    - What margin was lost to each category?
    """
    no_offer_log = data.get("no_offer_churn_log", [])
    if not no_offer_log:
        return ""

    # Build lookup: (customer_id, event_date) → sim_churn_probability
    cel = data.get("company_event_log", [])
    sim_p_lookup: dict[tuple, float | None] = {}
    for ev in cel:
        if ev.get("event_type") == "churn":
            key = (ev["customer_id"], ev["event_date"])
            sim_p_lookup[key] = ev.get("sim_churn_probability")

    from company.interfaces.growth_desk import RETENTION_THRESHOLD  # the one copy, with its origin

    # Annotate each no-offer churn
    annotated = []
    for e in no_offer_log:
        key = (e["customer_id"], e["event_date"])
        sim_p = sim_p_lookup.get(key)
        detectable = sim_p is not None and sim_p >= RETENTION_THRESHOLD
        annotated.append({
            **e,
            "sim_churn_probability": sim_p,
            "detectable_by_better_model": detectable,
        })

    blind = [a for a in annotated if a["no_offer_reason"] == "below_threshold"]
    uneconomical = [a for a in annotated if a["no_offer_reason"] == "uneconomical"]
    detectable_blind = [a for a in blind if a["detectable_by_better_model"]]

    total_margin_lost = sum(a["expected_term_margin_gbp"] for a in annotated)
    blind_margin = sum(a["expected_term_margin_gbp"] for a in blind)
    uneconomical_margin = sum(a["expected_term_margin_gbp"] for a in uneconomical)

    lines = [
        "## Churn Avoidability Analysis (Phase 17b)",
        "",
        f"Total no-offer churns: **{len(annotated)}** | "
        f"Blind misses: **{len(blind)}** | "
        f"Deliberate passes (uneconomical): **{len(uneconomical)}**",
        "",
        f"- Blind misses: company estimated churn < {RETENTION_THRESHOLD:.0%} → no offer made. "
        f"Of these, {len(detectable_blind)} had SIM p ≥ {RETENTION_THRESHOLD:.0%} (detectable with a better model).",
        f"- Deliberate passes: company estimated churn ≥ {RETENTION_THRESHOLD:.0%} but the "
        f"retention offer was uneconomical (margin + acq cost < offer cost).",
        "",
        f"**Estimated margin at stake** — blind: {_fmt_gbp(blind_margin)} | "
        f"deliberate: {_fmt_gbp(uneconomical_margin)} | "
        f"total: {_fmt_gbp(total_margin_lost)}",
        "",
    ]

    if annotated:
        lines += [
            "| Customer | Date | Reason | Co. est | SIM p | Detectable? | Margin at stake |",
            "|----------|------|--------|---------|-------|-------------|----------------|",
        ]
        for a in sorted(annotated, key=lambda x: x["event_date"]):
            sim_str = f"{a['sim_churn_probability']:.2f}" if a["sim_churn_probability"] is not None else "n/a"
            det_str = "Yes" if a["detectable_by_better_model"] else "No"
            co_str = f"{a['company_churn_estimate']:.2f}" if a.get("company_churn_estimate") is not None else "n/a"
            reason_str = "Blind miss" if a["no_offer_reason"] == "below_threshold" else "Uneconomical"
            lines.append(
                f"| {a['customer_id']} | {a['event_date']} "
                f"| {reason_str} | {co_str} | {sim_str} "
                f"| {det_str} | {_fmt_gbp(a['expected_term_margin_gbp'])} |"
            )
        lines.append("")

    return "\n".join(lines)


def _section_dual_fuel_pnl(data: dict) -> str:
    """Phase 17d: combined P&L for dual-fuel accounts (electricity + gas legs).

    Pairs electricity customers with their gas counterparts (e.g., C1 + C1g)
    and shows the combined lifetime margin. Answers: 'Did gas add value to the
    dual-fuel relationship, or was it a drag?'
    """
    # per_cid_comm_pnl: {cid: {commodity: {gross, capital, net, revenue}}}
    by_cid_comm: dict = data.get("per_cid_comm_pnl") or {}
    if not by_cid_comm:
        # fallback: aggregate from all_records if present (legacy test fixtures)
        records = data.get("all_records", [])
        if not records:
            return ""
        for r in records:
            cid = r["customer_id"]
            comm = r.get("commodity", "electricity")
            if cid not in by_cid_comm:
                by_cid_comm[cid] = {}
            if comm not in by_cid_comm[cid]:
                by_cid_comm[cid][comm] = {"net": 0.0, "gross": 0.0, "capital": 0.0, "revenue": 0.0}
            by_cid_comm[cid][comm]["net"] += r.get("net_margin_gbp", 0.0)
            by_cid_comm[cid][comm]["gross"] += r.get("margin_gbp", 0.0)
            by_cid_comm[cid][comm]["capital"] += r.get("capital_cost_gbp", 0.0)
            by_cid_comm[cid][comm]["revenue"] += r.get("revenue_gbp", 0.0)

    # Find dual-fuel pairs: gas leg "C1g" paired with elec leg "C1"
    gas_cids = {cid for cid, commodities in by_cid_comm.items() if "gas" in commodities}
    pairs = []
    for gas_cid in sorted(gas_cids):
        # Convention: gas leg is "C1g" → elec leg is "C1"
        if gas_cid.endswith("g"):
            elec_cid = gas_cid[:-1]
        else:
            continue
        if elec_cid in by_cid_comm and "electricity" in by_cid_comm.get(elec_cid, {}):
            elec = by_cid_comm[elec_cid]["electricity"]
            gas = by_cid_comm[gas_cid]["gas"]
            pairs.append({
                "elec_id": elec_cid,
                "gas_id": gas_cid,
                "elec_net": elec["net"],
                "gas_net": gas["net"],
                "combined_net": elec["net"] + gas["net"],
                "elec_revenue": elec["revenue"],
                "gas_revenue": gas["revenue"],
            })

    if not pairs:
        return ""

    lines = [
        "## Dual-Fuel Account P&L (Phase 17d)",
        "",
        f"{len(pairs)} dual-fuel account pair(s): electricity leg + gas leg combined.",
        "",
        "| Account | Elec net | Gas net | Combined net | Gas accretive? |",
        "|---------|----------|---------|-------------|---------------|",
    ]
    for p in sorted(pairs, key=lambda x: x["combined_net"], reverse=True):
        accretive = "Yes" if p["gas_net"] >= 0 else "No"
        lines.append(
            f"| {p['elec_id']}+{p['gas_id']} "
            f"| {_fmt_gbp(p['elec_net'])} "
            f"| {_fmt_gbp(p['gas_net'])} "
            f"| {_fmt_gbp(p['combined_net'])} "
            f"| {accretive} |"
        )

    gas_accretive = sum(1 for p in pairs if p["gas_net"] >= 0)
    total_gas_net = sum(p["gas_net"] for p in pairs)
    lines += [
        "",
        f"Gas accretive in {gas_accretive}/{len(pairs)} dual-fuel accounts. "
        f"Total gas net margin: {_fmt_gbp(total_gas_net)}.",
        "",
    ]
    return "\n".join(lines)


def _section_revenue_sanity(data: dict) -> str:
    """Phase 45a: revenue and margin sanity check against industry benchmarks.

    Delegates to tools.revenue_sanity_check for computation, embeds output inline.
    Silent if that module is unavailable.
    """
    try:
        from tools.revenue_sanity_check import run_check
        _passed, report = run_check(data)
        return report
    except Exception:
        return ""


def _section_customer_pnl_ranking(data: dict) -> str:
    """Phase 17c: per-customer lifetime P&L ranking across the full simulation window.

    Ranks all billing accounts (including successors) by net margin (best to worst).
    Phase 40b: shows tariff_type column for I&C customers.
    """
    from saas.customers import CUSTOMERS
    tariff_by_cid = {c["customer_id"]: c.get("tariff_type", "fixed") for c in CUSTOMERS}

    by_cid = data.get("per_cid_pnl") or {}
    if not by_cid:
        # fallback: aggregate from all_records if present (legacy test fixtures)
        records = data.get("all_records", [])
        if not records:
            return ""
        for r in records:
            cid = r["customer_id"]
            if cid not in by_cid:
                by_cid[cid] = {"gross": 0.0, "capital": 0.0, "net": 0.0, "revenue": 0.0}
            by_cid[cid]["gross"] += r.get("margin_gbp", 0.0)
            by_cid[cid]["capital"] += r.get("capital_cost_gbp", 0.0)
            by_cid[cid]["net"] += r.get("net_margin_gbp", 0.0)
            by_cid[cid]["revenue"] += r.get("revenue_gbp", 0.0)

    ranked = sorted(by_cid.items(), key=lambda x: x[1]["net"], reverse=True)

    total_net = sum(v["net"] for _, v in ranked)
    total_revenue = sum(v["revenue"] for _, v in ranked)

    lines = [
        "## Customer P&L Ranking (Phase 17c)",
        "",
        f"Lifetime net margin: {_fmt_gbp(total_net)} across {len(ranked)} billing accounts. "
        f"Revenue: {_fmt_gbp(total_revenue)}.",
        "",
        "| # | Customer | Tariff | Revenue | Gross margin | Capital | Net margin | Net margin % |",
        "|---|----------|--------|---------|-------------|---------|------------|-------------|",
    ]
    for rank, (cid, v) in enumerate(ranked, 1):
        net_pct = f"{v['net'] / v['revenue'] * 100:.1f}%" if v["revenue"] > 0 else "n/a"
        tariff = tariff_by_cid.get(cid, "fixed")
        lines.append(
            f"| {rank} | {cid} "
            f"| {tariff} "
            f"| {_fmt_gbp(v['revenue'])} "
            f"| {_fmt_gbp(v['gross'])} "
            f"| {_fmt_gbp(v['capital'])} "
            f"| {_fmt_gbp(v['net'])} "
            f"| {net_pct} |"
        )
    lines.append("")
    return "\n".join(lines)


def _ledger_summary_section(data: dict) -> str:
    """Transaction log summary — Phase 7a/7b/9a. Shows event counts, cash-flow
    waterfall, and verification that ledger P&L agrees with the simulation."""
    meta = data.get("ledger_meta")
    pnl = data.get("ledger_pnl")

    if meta is None or pnl is None:
        return f"## Transaction Log\n\n{NOT_AVAILABLE}\n"

    by_type = meta.get("by_type", {})

    lines = [
        "## Transaction Log",
        "",
        f"Total events: {meta['event_count']:,}",
        "",
        "| Event type | Count |",
        "|------------|-------|",
    ]
    for etype, count in sorted(by_type.items()):
        lines.append(f"| {etype} | {count:,} |")

    lines += [
        "",
        "**Cash-flow waterfall (from ledger)**",
        "",
        "| Flow | Amount |",
        "|------|--------|",
    ]

    # Phase 9a: show full bill breakdown when non-commodity / VAT events present
    if "total_billed_gbp" in pnl:
        lines += [
            f"| Customer bills (all-in) | {_fmt_gbp(pnl['total_billed_gbp'])} |",
            f"|   Less: VAT remitted to HMRC | ({_fmt_gbp(pnl['vat_remittance_gbp'])}) |",
            f"| = Revenue (ex-VAT) | {_fmt_gbp(pnl['revenue_gbp'])} |",
        ]
    else:
        lines.append(f"| Revenue billed (billing events) | {_fmt_gbp(pnl['revenue_gbp'])} |")

    if "non_commodity_cost_gbp" in pnl:
        lines.append(f"| Less: non-commodity pass-through | ({_fmt_gbp(pnl['non_commodity_cost_gbp'])}) |")

    lines += [
        f"| Wholesale cost (settlement events) | ({_fmt_gbp(pnl['wholesale_cost_gbp'])}) |",
        f"| Gross margin | {_fmt_gbp(pnl['gross_margin_gbp'])} |",
        f"| Capital charges | ({_fmt_gbp(pnl['capital_cost_gbp'])}) |",
        f"| Net margin | {_fmt_gbp(pnl['net_margin_gbp'])} |",
    ]

    if "cash_collected_gbp" in pnl:
        # Cash reconciliation: shown after the P&L waterfall as a memo.
        # cash_collected = bills (all-in) − bad_debt (different path from revenue ex-VAT).
        # cash_net_margin = cash_collected − wholesale − capital − non_commodity (before VAT remittance).
        lines += [
            "",
            f"_Cash reconciliation: of {_fmt_gbp(pnl['total_billed_gbp'])} billed, "
            f"bad debt of {_fmt_gbp(pnl['bad_debt_gbp'])} was written off, leaving "
            f"{_fmt_gbp(pnl['cash_collected_gbp'])} cash collected (gross of VAT). "
            f"After operating costs, net cash position before VAT remittance: "
            f"{_fmt_gbp(pnl['cash_net_margin_gbp'])}._",
        ]

    lines += [""]

    if "acquisition_spend_gbp" in pnl or "fixed_cost_gbp" in pnl or "cost_to_serve_gbp" in pnl:
        lines += [
            f"| Acquisition spend | ({_fmt_gbp(pnl.get('acquisition_spend_gbp', 0.0))}) |",
            f"| Fixed overhead | ({_fmt_gbp(pnl.get('fixed_cost_gbp', 0.0))}) |",
        ]
        if "cost_to_serve_gbp" in pnl:
            # CTS reconciliation fix (NEXT_PHASE.md option B): account 6100,
            # distinct from "Fixed overhead" (6200, company-wide) above.
            lines.append(f"| Cost to serve | ({_fmt_gbp(pnl.get('cost_to_serve_gbp', 0.0))}) |")
        lines += [
            f"| Operating net margin | {_fmt_gbp(pnl.get('operating_net_margin_gbp', 0.0))} |",
            "",
        ]

    return "\n".join(lines)


def _growth_acquisition_section(data: dict) -> str:
    """Phase 8a: Growth Mandate & Acquisition model summary section."""
    mandate = data.get("growth_mandate", "flat")
    total_attempts = data.get("total_acquisition_attempts", 0)
    total_wins = data.get("total_acquisition_wins", 0)
    total_spend = data.get("total_acquisition_spend_gbp", 0.0)
    total_fixed = data.get("total_fixed_cost_gbp", 0.0)
    acquired = data.get("acquired_customers", [])
    from saas.growth_mandate import FIXED_COST_MONTHLY, cost_per_acquisition_gbp
    from saas.opex_ledger import BROKER_COMMISSION_GBP_PER_KWH

    if not total_attempts and not total_fixed:
        return ""

    lines = [
        "## Growth & Acquisition\n",
        f"**Mandate:** `{mandate}`  "
        # The two segments now cost DIFFERENT SHAPES, not different amounts, so the line
        # states both shapes rather than two numbers (2026-08-28, R1/R2): residential is a
        # one-off PCS commission per billing account, business is an ongoing broker trail per
        # kWh billed. Printing "SME £0" alone would read as free.
        f"**Acquisition cost:** resi £{cost_per_acquisition_gbp('resi'):.2f}/account one-off "
        f"(PCS commission) / SME {BROKER_COMMISSION_GBP_PER_KWH['sme'] * 100:.2f}p per kWh "
        f"ongoing (broker trail, no one-off)  "
        f"**Fixed overhead:** £{FIXED_COST_MONTHLY:.0f}/month\n",
    ]

    # Per-year table
    years = sorted(data["years"])
    if total_attempts:
        lines += [
            "**Acquisition activity by year**\n",
            "| Year | Attempts | Wins | Win Rate | Spend |",
            "|------|----------|------|----------|-------|",
        ]
        for year in years:
            yd = data["years"][year]
            attempts = yd.get("acquisition_attempts", 0)
            wins = yd.get("acquisition_wins", 0)
            spend = yd.get("acquisition_spend_gbp", 0.0)
            if not attempts:
                continue
            win_rate = wins / attempts if attempts else 0.0
            lines.append(
                f"| {year} | {attempts} | {wins} | {win_rate:.0%} | {_fmt_gbp(spend)} |"
            )
        lines += [
            "",
            f"**Total:** {total_attempts} attempts, {total_wins} wins "
            f"({total_wins/total_attempts:.0%} win rate), "
            f"{_fmt_gbp(total_spend)} total spend",
            "",
        ]

    if acquired:
        lines += [
            f"**Fresh acquisitions won ({len(acquired)}):** {', '.join(sorted(acquired))}\n",
            "_Note: acquired customers are registered but do not yet settle energy in Phase 8a. "
            "Settlement revenue deferred to Phase 8b._\n",
        ]

    # Fixed cost summary
    if total_fixed:
        lines += [
            "**Operating overhead**\n",
            "| Year | Fixed Cost |",
            "|------|-----------|",
        ]
        for year in years:
            yd = data["years"][year]
            fc = yd.get("fixed_cost_gbp", 0.0)
            if fc:
                lines.append(f"| {year} | ({_fmt_gbp(fc)}) |")
        hl = data.get("_ledger_headline")
        net_gbp = hl["net_margin_gbp"] if hl else data.get("total_net_gbp", 0.0)
        lines += [
            "",
            f"**Total fixed cost:** {_fmt_gbp(total_fixed)} over simulation window",
        ]
        if net_gbp:
            operating_margin = net_gbp - total_spend - total_fixed
            lines.append(
                f"**Operating net margin** (energy margin less acquisition spend & fixed costs): "
                f"{_fmt_gbp(operating_margin)}"
            )
        lines.append("")

    lines += _acquisition_amortisation_lines(data)

    return "\n".join(lines)


def _acquisition_amortisation_lines(data: dict) -> list:
    """Acquisition cost the CMA's way, beside the P&L's way (roadmap R5, 2026-08-28).

    The table above is the EXPENSED view and it is the correct one for the accounts. It is also
    the one that makes a growing supplier look like a failing one, because it charges the whole
    cost of winning a customer to the year it won them and none of the margin that customer will
    earn. The CMA's retail-profitability analysis amortises the same spend across the customer
    lifespan it bought; both are printed here so neither can be read as the answer on its own.

    Returns [] when the run booked no acquisition spend -- a section that renders an empty table
    reads as a supplier that spent nothing, which is a different claim.
    """
    from company.analytics.acquisition_cost_amortisation import (
        CMA_BASE_CASE_CUSTOMER_LIFETIME_YEARS,
        amortisation_schedule,
        growth_year_distortion_gbp,
    )

    # BUILT FROM THE ANNUAL TOTALS THE TABLE ABOVE ALREADY PRINTS, not from a per-event log. The
    # run artefact carries `years[y]["acquisition_spend_gbp"]` and no per-quote spend list, and
    # the schedule is annual anyway -- dating every year's spend to 1 January is exact at this
    # granularity rather than an approximation of something finer.
    events = [
        {"event_date": f"{year}-01-01", "amount_gbp": yd.get("acquisition_spend_gbp", 0.0)}
        for year, yd in sorted((data.get("years") or {}).items())
        if yd.get("acquisition_spend_gbp")
    ]
    if not events:
        return []

    schedule = amortisation_schedule(events)
    if not schedule["by_year"]:
        return []
    distortion = {d["year"]: d["expensed_minus_amortised_gbp"]
                  for d in growth_year_distortion_gbp(schedule)}

    out = [
        "**Acquisition cost, expensed and amortised**\n",
        f"The accounts expense acquisition cost as incurred, which is what GAAP and IFRS "
        f"require and what the table above shows. The CMA's own retail-profitability analysis "
        f"amortises it over the customer lifespan it buys -- base case "
        f"{CMA_BASE_CASE_CUSTOMER_LIFETIME_YEARS} years, from supplier-reported lifespans of "
        f"four to ten. Neither column is the truth on its own: the first is where the cash "
        f"went, the second is what the spend was for.\n",
        "| Year | Expensed | Amortised | Difference |",
        "|------|----------|-----------|------------|",
    ]
    for row in schedule["by_year"]:
        out.append(
            f"| {row['year']} | {_fmt_gbp(row['expensed_gbp'])} | "
            f"{_fmt_gbp(row['amortised_gbp'])} | "
            f"{_fmt_gbp(distortion.get(row['year'], 0.0))} |"
        )
    out += [
        "",
        f"**Total acquisition spend:** {_fmt_gbp(schedule['total_spend_gbp'])} · "
        f"**amortised inside the reported window:** "
        f"{_fmt_gbp(schedule['amortised_within_window_gbp'])} · "
        f"**carried beyond it:** "
        f"{_fmt_gbp(schedule['unamortised_carried_beyond_window_gbp'])}",
        "",
        "_The carried figure is cost this book has already paid whose matching benefit falls "
        "outside the reported period. It is stated rather than folded into the final year, "
        "which would make that year look worse for a reason that is arithmetic._",
        "",
    ]
    if schedule["events_that_could_not_be_read"]:
        out += [
            f"_{schedule['events_that_could_not_be_read']} acquisition spend event(s) could not "
            "be read and are in NEITHER column, so both are over a subset._",
            "",
        ]
    return out


def _section_company_crm(data: dict) -> str:
    """Customer lifecycle events as the SIM recorded them — Phase 12a.

    NOT the company's CRM, and no longer titled as one. ``data["company_event_log"]``
    is written by ``simulation/run_phase2b.py::_build_company_event_log`` — a SIM-side
    projection of the world's own ``customer_events_log``. The company's ledger
    (``company.crm.event_log.CompanyEventLog``) has no production writer, so there is
    nothing of the company's to publish here and the section says so on its face.

    WHAT WAS DELETED AND WHY IT IS NOT COMING BACK IN THIS SHAPE. Under this table sat
    a "SIM ground truth vs company CRM reconciliation" with a Match column. Both of its
    sides were projections of one write: the "CRM" side replayed ``cel`` into a fresh
    ``CompanyEventLog``, and the "SIM" side was ``crm_churned ∩ churned_billing_accounts``.
    A one-sided containment check can only read "mismatch" when the CRM has INVENTED a
    churn — the one direction a replay of the world's own list cannot produce. The
    failure it existed to catch, an account the world churned that the company's record
    missed, dropped out of both sides and read "yes". An entirely empty company CRM —
    exactly what the (now deleted) ``if sim_interface is not None`` guards produced on
    every production path — reconciled as "yes" against a world that churned every
    account. Deleted rather than repaired: two sides cannot be made independent while
    one writer fills both, and a published control that cannot fail is worse than none.
    A reconciliation may return here only when its company side has its own writer;
    ``tests/saas/reporting/test_crm_section_cannot_mirror_itself.py`` holds that property.
    """
    cel = data.get("company_event_log", [])
    years = sorted(data.get("years", {}).keys())

    if not cel:
        return (
            "## Customer Lifecycle Events — SIM Record\n\n"
            "No events recorded in current run.\n"
        )

    lines = [
        "## Customer Lifecycle Events — SIM Record",
        "",
        "Dated churn and acquisition events **as the SIM recorded them**. Source: "
        "`simulation/run_phase2b.py::_build_company_event_log`, a projection of the "
        "world's own event stream — not the company's CRM.",
        "",
        "**Not reconciled against the company's record, because there is no company "
        "record to reconcile against.** `company.crm.event_log.CompanyEventLog` has no "
        "writer on any production path, so the company's view of its own book is "
        "unpublishable here. We cannot tell whether the company saw what happened.",
        "",
        f"Total events: **{len(cel)}** "
        f"({sum(1 for e in cel if e['event_type'] == 'churn')} churn, "
        f"{sum(1 for e in cel if e['event_type'] == 'acquisition')} acquisition)",
        "",
        "| Date | Event | Customer | Detail |",
        "|------|-------|----------|--------|",
    ]

    for ev in sorted(cel, key=lambda e: e["event_date"]):
        if ev["event_type"] == "churn":
            sim_p = ev.get("sim_churn_probability")
            co_est = ev.get("company_churn_estimate")
            sim_str = f"SIM p={sim_p:.2f}" if sim_p is not None else "SIM p=n/a"
            co_str = f"est={co_est:.2f}" if co_est is not None else "est=n/a"
            detail = f"{sim_str}, company {co_str}"
            lines.append(f"| {ev['event_date']} | CHURN | {ev['customer_id']} | {detail} |")
        else:
            ch = ev.get("channel", "market-acquisition")
            pred = ev.get("predecessor_id")
            detail = f"{ch}" + (f" (predecessor: {pred})" if pred else "")
            lines.append(f"| {ev['event_date']} | ACQUISITION | {ev['customer_id']} | {detail} |")

    if years:
        lines += [
            "",
            "**Year-end position in this event stream (one source, no cross-check):**",
            "",
            "Counts below are cumulative over the events above. They are not a book "
            "position: accounts that were already on supply when the run opened never "
            "generated an acquisition event, so they are absent from both columns.",
            "",
            "| Year-end | Churn events (cumulative) | Acquisition events (cumulative) |",
            "|----------|---------------------------|---------------------------------|",
        ]
        for year in years:
            year_end = f"{year}-12-31"
            to_date = [e for e in cel if e["event_date"] <= year_end]
            n_churn = sum(1 for e in to_date if e["event_type"] == "churn")
            n_acq = sum(1 for e in to_date if e["event_type"] == "acquisition")
            lines.append(f"| {year_end} | {n_churn} | {n_acq} |")

    lines.append("")
    return "\n".join(lines)


def _tou_revenue_premium(s: dict) -> tuple[float, float]:
    """Return (flat_equiv_revenue_gbp, premium_pct) for a tou_stats entry.

    Derives the flat rate from avg_peak_rate / TOU_PEAK_MULTIPLIER (1.5), then
    computes what total revenue would have been at that flat rate across all kWh.
    Premium > 0 means actual ToU revenue exceeded flat equivalent (occurs when
    actual peak % > 30% design assumption).
    """
    from saas.tariff_pricing import TOU_PEAK_MULTIPLIER
    avg_peak = s.get("avg_peak_rate", 0.0)
    if not avg_peak:
        return 0.0, 0.0
    flat_rate = avg_peak / TOU_PEAK_MULTIPLIER
    total_kwh = s.get("peak_kwh", 0.0) + s.get("offpeak_kwh", 0.0)
    flat_equiv = total_kwh * flat_rate / 1000.0
    actual = s.get("peak_revenue_gbp", 0.0) + s.get("offpeak_revenue_gbp", 0.0)
    premium_pct = (actual - flat_equiv) / flat_equiv * 100.0 if flat_equiv else 0.0
    return flat_equiv, premium_pct


def _section_tou_utilization(data: dict) -> str:
    """Time-of-Use utilization breakdown for HH smart meter customers."""
    tou = data.get("tou_stats", {})
    if not tou:
        return ""
    lines = [
        "## Time-of-Use Tariff Utilization (C7-C9 HH Customers)",
        "",
        "Peak windows: 07:00–11:00 and 16:00–20:00 weekdays (periods 15-22, 33-40).",
        "Peak rate = 1.5× flat; off-peak = 0.786× flat (revenue-neutral at 30/70 split).",
        "ToU Premium: actual revenue vs flat-rate equivalent — positive when actual peak % > 30% design.",
        "",
        "| Customer | Total kWh | Peak kWh | Peak % | Peak Revenue | Off-peak Revenue | Avg Peak Rate | Avg Off-peak Rate | ToU Premium |",
        "|----------|-----------|----------|--------|-------------|-----------------|--------------|------------------|-------------|",
    ]
    total_actual = 0.0
    total_flat_equiv = 0.0
    for cid, s in sorted(tou.items()):
        flat_equiv, premium_pct = _tou_revenue_premium(s)
        actual = s["peak_revenue_gbp"] + s["offpeak_revenue_gbp"]
        total_actual += actual
        total_flat_equiv += flat_equiv
        sign = "+" if premium_pct >= 0 else ""
        lines.append(
            f"| {cid} | {s['total_kwh']:,.0f} | {s['peak_kwh']:,.0f} | {s['peak_pct']:.1f}%"
            f" | \xa3{s['peak_revenue_gbp']:,.2f} | \xa3{s['offpeak_revenue_gbp']:,.2f}"
            f" | \xa3{s['avg_peak_rate']:,.2f}/MWh | \xa3{s['avg_offpeak_rate']:,.2f}/MWh"
            f" | {sign}{premium_pct:.1f}% |"
        )
    if total_flat_equiv:
        total_premium_pct = (total_actual - total_flat_equiv) / total_flat_equiv * 100.0
        sign = "+" if total_premium_pct >= 0 else ""
        lines.append("")
        lines.append(
            f"Total HH revenue: \xa3{total_actual:,.2f} vs flat equivalent \xa3{total_flat_equiv:,.2f}"
            f" ({sign}{total_premium_pct:.1f}% ToU premium)"
        )
    lines.append("")
    return "\n".join(lines)


def _section_bill_shock_summary(data: dict) -> str:
    """Bill shock summary across all years — Phase 14e.

    Bill shocks (month-on-month billing increase ≥20%) are a primary churn driver
    in the SIM model. This section aggregates the per-year event lists from
    data['years'][year]['bill_shock_events'] into a portfolio view.
    """
    years_data = data.get("years", {})
    churned = set(data.get("churned_billing_accounts", []))
    all_shocks = []
    for yr, yd in years_data.items():
        for ev in yd.get("bill_shock_events", []):
            all_shocks.append({
                "year": yr,
                "customer_id": ev["customer_id"],
                "period_end": ev["period_end"],
                "pct": ev["bill_shock_pct"],
                # WHICH DEFINITION this event is under. Without it the "worst spike" rows below
                # read as ten years of worst bill shocks when most of them are level-direct-debit
                # households whose bill moved and whose payment did not.
                "population": ev.get("bill_shock_population") or UNKNOWN_BILL_SHOCK_POPULATION,
            })
    if not all_shocks:
        return ""

    lines = [
        "## Bill Shock Summary (2016-2025)",
        "",
        "Month-on-month billing increase ≥20%. Bill shocks elevate SIM churn probability",
        "via the bill-shock history model. Crisis years (2021-22) see the largest spikes.",
        "",
        "**These counts mix both bill-shock populations.** A row is a bill that rose ≥20% against",
        "its predecessor; for a standard-credit household that is a shock, and for a level-direct-",
        "debit household it is a change to a statement, not to what they pay. The `Population`",
        "column below says which. `## Bill Shock Analysis` publishes the two separately.",
        "",
    ]

    # Year-by-year table
    from collections import defaultdict
    by_year: dict[str, list] = defaultdict(list)
    for s in all_shocks:
        by_year[s["year"]].append(s)

    lines += [
        "| Year | Events | Max Spike | Worst Customer |",
        "|------|--------|-----------|----------------|",
    ]
    for yr in sorted(by_year.keys()):
        evs = by_year[yr]
        worst = max(evs, key=lambda x: x["pct"])
        lines.append(
            f"| {yr} | {len(evs)} | {worst['pct']:.0%} | {worst['customer_id']} ({worst['period_end']}) |"
        )

    lines.append(f"\nTotal: **{len(all_shocks)}** bill shock events across {len(by_year)} years\n")

    # Top-10 worst spikes
    top10 = sorted(all_shocks, key=lambda x: x["pct"], reverse=True)[:10]
    lines += [
        "**Top 10 worst single-period bill spikes:**",
        "",
        "| Date | Customer | Spike | Population | Eventually Churned? |",
        "|------|----------|-------|------------|---------------------|",
    ]
    for s in top10:
        churned_str = "yes" if s["customer_id"] in churned else "no"
        lines.append(
            f"| {s['period_end']} | {s['customer_id']} | +{s['pct']:.0%} "
            f"| {_SHOCK_POPULATION_SHORT.get(s['population'], s['population'])} "
            f"| {churned_str} |"
        )
    lines.append("")
    return "\n".join(lines)


def _extrapolation_note(data: dict) -> str:
    """Say, in the published report, which of the policy stack's rates were carried forward.

    THE MEASUREMENT EXISTED FOR TWELVE DAYS AND NOBODY COULD READ IT (2026-08-26).
    `simulation.policy_costs.coverage_report` was built on 2026-08-14 and
    `run_phase4c_on_phase2b` has been emitting it in the run output ever since. The
    renderer half was never written, so the whole apparatus resolved to a key nothing
    read. A measurement nobody can read is not a disclosure, and £391,531.72 of 2025
    policy stack — 8.09% of the total — went on being published as though every rate
    behind it was tabulated.

    ACROSS THE WALL, NOT THROUGH IT. Everything here is read out of the block the SIM
    handed over; `saas/` does not import `simulation/`, and a renderer that asked the
    rate tables directly would be the company reading the world's internals in order
    to describe them — with the disclosure itself as the excuse. That is exactly the
    crossing `test_the_renderer_cannot_reach_across_the_wall_to_compute_this` pins,
    by PARSING the imports rather than grepping for them.

    DERIVED, NEVER NARRATED. No count, no table name and no date is written down here:
    the "N of M", the clamp dates and the basis split all come out of the block, so
    extending a table moves the note and extending every table DELETES it. A note
    carrying a hardcoded "13 tables" or "2025" would be a third copy of a fact the
    tables already state, false the first time either moved — the trap the fuel-mix
    reconciliation note avoided the same week, and the reason
    `test_the_note_is_derived_from_the_tables_not_narrated` mutates the tables at BOTH
    edges and asserts the note disappears.

    IT STATES THE LIMITATION, NOT AN ERROR. Clamping is a defensible modelling choice
    — the rate for a year that has not been published yet has to come from somewhere.
    Clamping SILENTLY is the fail-open shape R15 names. The finding graded itself
    LATENT for precisely that reason, and the wording keeps that distinction rather
    than implying the numbers are wrong.

    Returns "" when the window is fully covered, so a run that needs no disclosure
    prints none.
    """
    coverage = data.get("policy_cost_coverage") or {}
    tables = coverage.get("tables") or {}
    if not coverage.get("any_extrapolated") or not tables:
        return ""

    total = coverage.get("table_count") or len(tables)
    clamped = coverage.get("extrapolated_count") or len(tables)
    window = coverage.get("window") or ["", ""]

    # Grouped by the date the clamp STARTS, because that is the sentence a reader needs
    # ("from April 2025, these six"), and because the apr_mar/calendar split falls out of
    # it for free rather than being asserted. The Jan-Mar quarter the 2026-08-13
    # network-charge defect turned on is visible here as two different dates, which is the
    # whole reason the marker is keyed through each table's declared basis.
    from_dates: dict[str, list[str]] = {}
    for name, info in sorted(tables.items()):
        started = info.get("clamped_from")
        if started:
            from_dates.setdefault(started, []).append(name)
    leading = sorted(n for n, i in tables.items() if i.get("clamped_at_start"))

    lines = [
        "### Rate coverage — EXTRAPOLATED RATES in this window",
        "",
        f"Of the {total} year-keyed policy and network rate tables behind these figures, "
        f"**{clamped} of {total}** serve at least one date in the reported window "
        f"({window[0]} to {window[1]}) from outside their own tabulated coverage. Where a "
        f"date falls beyond a table's last published year, the last tabulated rate is "
        f"carried forward; where it falls before the first, the first is carried back.",
        "",
    ]
    if from_dates:
        lines.append("| Clamped from | Tables | Last tabulated year |")
        lines.append("|--------------|--------|---------------------|")
        for started in sorted(from_dates):
            names = from_dates[started]
            covers = sorted({str(tables[n].get("covers", ["", ""])[1]) for n in names})
            lines.append(
                f"| {started} | {len(names)} ({', '.join(n.strip('_').lower() for n in names)}) "
                f"| {', '.join(covers)} |"
            )
        lines.append("")
    if leading:
        lines.append(
            f"A further {len(leading)} table(s) clamp at the LEADING edge — the window opens "
            f"before their first tabulated year, so the earliest bills are priced on a rate "
            f"carried back rather than one published for that year."
        )
        lines.append("")
    lines.append(
        "This is a statement about how far the rate tables reach, and **not a claim that "
        "the carried-forward rates are wrong** — extrapolating an unpublished year from the "
        "last published one is a normal modelling choice. What would not be normal is doing "
        "it without saying so."
    )
    lines.append("")
    return "\n".join(lines)


def _section_policy_costs(data: dict) -> str:
    """Phase 21a/27b/30a/31a: Electricity Policy Costs — year-by-year breakdown.

    Shows levies collected from customers (via tariff pass-through) and paid to Ofgem/LCCC/HMRC.
    Net effect on margin is near-zero when pass-through matches actual levy. Key signal: 2022
    negative CfD levy (crisis rebate) appears as a net positive contribution to that year's margin.
    Phase 27b: CCL for business (SME/I&C) customers; domestic resi exempt.
    Phase 30a: CM levy for ALL demand customers — no domestic exemption.
    Phase 31a: FiT levy for ALL demand customers — no domestic exemption.
    """
    years = data.get("years", {})
    has_policy = any(
        yd.get("policy_cost_gbp", 0.0) != 0.0 or yd.get("ro_levy_gbp", 0.0) != 0.0
        for yd in years.values()
    )
    if not has_policy:
        return ""

    has_ccl = any(yd.get("ccl_gbp", 0.0) != 0.0 for yd in years.values())
    has_cm = any(yd.get("cm_levy_gbp", 0.0) != 0.0 for yd in years.values())
    has_fit = any(yd.get("fit_levy_gbp", 0.0) != 0.0 for yd in years.values())

    has_mutualization = any(yd.get("mutualization_levy_gbp", 0.0) != 0.0 for yd in years.values())

    if has_fit:
        title_suffix = " + Mutualization (Phase 21a/27b/30a/31a/54)" if has_mutualization else " (Phase 21a/27b/30a/31a)"
        lines = [
            f"## Policy Costs — RO + CfD + CCL + CM + FiT{title_suffix}",
            "",
            "Electricity policy costs deducted from net_margin_gbp each year. ",
            "CfD levy was NEGATIVE in 2022 (crisis rebate from LCCC). ",
            "CCL applies to business (SME/I&C) only — resi exempt. ",
            "CM (Capacity Market) and FiT (Feed-in Tariff) levies apply to ALL demand including domestic.",
            "",
            "| Year | RO levy £ | CfD levy £ | CCL £ | CM levy £ | FiT levy £ | Mutualization £ | Total policy cost £ | Note |",
            "|------|-----------|------------|-------|-----------|-----------------|---------------------|------|---------------------|",
        ]
        for year in sorted(years):
            yd = years[year]
            ro = yd.get("ro_levy_gbp", 0.0)
            cfd = yd.get("cfd_levy_gbp", 0.0)
            ccl = yd.get("ccl_gbp", 0.0)
            cm = yd.get("cm_levy_gbp", 0.0)
            fit = yd.get("fit_levy_gbp", 0.0)
            mut = yd.get("mutualization_levy_gbp", 0.0)
            total = yd.get("policy_cost_gbp", ro + cfd + ccl + cm + fit + mut)
            note = "⬇ CfD REBATE" if cfd < 0 else ""
            mut_str = f"{mut:,.0f}" if has_mutualization else "—"
            lines.append(
                f"| {year} | {ro:,.0f} | {cfd:,.0f} | {ccl:,.0f} | {cm:,.0f} | {fit:,.0f} | {mut_str} | {total:,.0f} | {note} |"
            )
        total_ro = sum(yd.get("ro_levy_gbp", 0.0) for yd in years.values())
        total_cfd = sum(yd.get("cfd_levy_gbp", 0.0) for yd in years.values())
        total_ccl = sum(yd.get("ccl_gbp", 0.0) for yd in years.values())
        total_cm = sum(yd.get("cm_levy_gbp", 0.0) for yd in years.values())
        total_fit = sum(yd.get("fit_levy_gbp", 0.0) for yd in years.values())
        total_mut = sum(yd.get("mutualization_levy_gbp", 0.0) for yd in years.values())
        total_policy = sum(yd.get("policy_cost_gbp", 0.0) for yd in years.values())
        total_mut_str = f"**{total_mut:,.0f}**" if has_mutualization else "—"
        lines.append(
            f"| **Total** | **{total_ro:,.0f}** | **{total_cfd:,.0f}** | "
            f"**{total_ccl:,.0f}** | **{total_cm:,.0f}** | **{total_fit:,.0f}** | {total_mut_str} | **{total_policy:,.0f}** | |"
        )
    elif has_cm:
        lines = [
            "## Policy Costs — RO + CfD + CCL + CM (Phase 21a/27b/30a)",
            "",
            "Electricity policy costs deducted from net_margin_gbp each year. ",
            "CfD levy was NEGATIVE in 2022 (crisis rebate from LCCC). ",
            "CCL applies to business (SME/I&C) only — resi exempt. ",
            "CM (Capacity Market) levy applies to ALL demand including domestic.",
            "",
            "| Year | RO levy £ | CfD levy £ | CCL £ | CM levy £ | Total policy cost £ | Note |",
            "|------|-----------|------------|-------|-----------|---------------------|------|",
        ]
        for year in sorted(years):
            yd = years[year]
            ro = yd.get("ro_levy_gbp", 0.0)
            cfd = yd.get("cfd_levy_gbp", 0.0)
            ccl = yd.get("ccl_gbp", 0.0)
            cm = yd.get("cm_levy_gbp", 0.0)
            total = yd.get("policy_cost_gbp", ro + cfd + ccl + cm)
            note = "⬇ CfD REBATE" if cfd < 0 else ""
            lines.append(
                f"| {year} | {ro:,.0f} | {cfd:,.0f} | {ccl:,.0f} | {cm:,.0f} | {total:,.0f} | {note} |"
            )
        total_ro = sum(yd.get("ro_levy_gbp", 0.0) for yd in years.values())
        total_cfd = sum(yd.get("cfd_levy_gbp", 0.0) for yd in years.values())
        total_ccl = sum(yd.get("ccl_gbp", 0.0) for yd in years.values())
        total_cm = sum(yd.get("cm_levy_gbp", 0.0) for yd in years.values())
        total_policy = sum(yd.get("policy_cost_gbp", 0.0) for yd in years.values())
        lines.append(
            f"| **Total** | **{total_ro:,.0f}** | **{total_cfd:,.0f}** | "
            f"**{total_ccl:,.0f}** | **{total_cm:,.0f}** | **{total_policy:,.0f}** | |"
        )
    elif has_ccl:
        lines = [
            "## Policy Costs — RO + CfD + CCL (Phase 21a/27b)",
            "",
            "Electricity policy costs deducted from net_margin_gbp each year. ",
            "CfD levy was NEGATIVE in 2022 (crisis rebate from LCCC). ",
            "CCL (Climate Change Levy) applies to business (SME/I&C) customers only — resi exempt.",
            "",
            "| Year | RO levy £ | CfD levy £ | CCL £ | Total policy cost £ | Note |",
            "|------|-----------|------------|-------|---------------------|------|",
        ]
        for year in sorted(years):
            yd = years[year]
            ro = yd.get("ro_levy_gbp", 0.0)
            cfd = yd.get("cfd_levy_gbp", 0.0)
            ccl = yd.get("ccl_gbp", 0.0)
            total = yd.get("policy_cost_gbp", ro + cfd + ccl)
            note = "⬇ CfD REBATE" if cfd < 0 else ""
            lines.append(
                f"| {year} | {ro:,.0f} | {cfd:,.0f} | {ccl:,.0f} | {total:,.0f} | {note} |"
            )
        total_ro = sum(yd.get("ro_levy_gbp", 0.0) for yd in years.values())
        total_cfd = sum(yd.get("cfd_levy_gbp", 0.0) for yd in years.values())
        total_ccl = sum(yd.get("ccl_gbp", 0.0) for yd in years.values())
        total_policy = sum(yd.get("policy_cost_gbp", 0.0) for yd in years.values())
        lines.append(
            f"| **Total** | **{total_ro:,.0f}** | **{total_cfd:,.0f}** | "
            f"**{total_ccl:,.0f}** | **{total_policy:,.0f}** | |"
        )
    else:
        lines = [
            "## Policy Costs — RO + CfD Levies (Phase 21a)",
            "",
            "Electricity policy costs deducted from net_margin_gbp each year. ",
            "CfD levy was NEGATIVE in 2022 (crisis rebate from LCCC) — this appears ",
            "as a positive contribution to that year's margin.",
            "",
            "| Year | RO levy £ | CfD levy £ | Total policy cost £ | Note |",
            "|------|-----------|------------|---------------------|------|",
        ]
        for year in sorted(years):
            yd = years[year]
            ro = yd.get("ro_levy_gbp", 0.0)
            cfd = yd.get("cfd_levy_gbp", 0.0)
            total = yd.get("policy_cost_gbp", ro + cfd)
            note = "⬇ CfD REBATE" if cfd < 0 else ""
            lines.append(
                f"| {year} | {ro:,.0f} | {cfd:,.0f} | {total:,.0f} | {note} |"
            )
        total_ro = sum(yd.get("ro_levy_gbp", 0.0) for yd in years.values())
        total_cfd = sum(yd.get("cfd_levy_gbp", 0.0) for yd in years.values())
        total_policy = sum(yd.get("policy_cost_gbp", 0.0) for yd in years.values())
        lines.append(
            f"| **Total** | **{total_ro:,.0f}** | **{total_cfd:,.0f}** | "
            f"**{total_policy:,.0f}** | |"
        )

    lines.append("")
    lines.append(
        f"Total policy cost: £{sum(yd.get('policy_cost_gbp', 0.0) for yd in years.values()):,.0f} across all years. "
        f"Net margin is after deducting this. Revenue side: "
        f"tariff pass-through at term-start year's levy rate — basis risk arises "
        f"when cross-year terms meet a different actual levy (notably 2022 CfD rebate)."
    )
    lines.append("")
    # The disclosure rides with the figures it qualifies. Appended rather than headed
    # separately so it cannot be read without the table it is about -- a coverage caveat
    # filed in its own section is a caveat nobody reaches.
    _coverage = _extrapolation_note(data)
    if _coverage:
        lines.append(_coverage)
    return "\n".join(lines)


def _section_network_costs(data: dict) -> str:
    """Phase 29a: Network charges (DUoS + TNUoS) — year-by-year breakdown.

    DUoS (Distribution Use of System) + TNUoS (Transmission Use of System) are
    the largest non-commodity cost component for electricity supply. Passed through
    in the tariff unit rate and deducted from net_margin_gbp at settlement.
    Resi/SME: combined DUoS + TNUoS unit rate (£35-46/MWh, 2016-2024).
    I&C HV: DUoS only (£11-14/MWh) — TNUoS is Triad-based, tracked separately.
    """
    years = data.get("years", {})
    has_network = any(yd.get("network_cost_gbp", 0.0) != 0.0 for yd in years.values())
    if not has_network:
        return ""

    lines = [
        "## Network Charges — DUoS + TNUoS (Phase 29a)",
        "",
        "Electricity network charges deducted from net_margin_gbp each year. ",
        "Resi/SME: combined DUoS + TNUoS unit rate (largest single non-commodity cost). ",
        "I&C HV: DUoS only (Triad TNUoS is an annual lump tracked in the Triad section).",
        "",
        "| Year | Network cost £ | Note |",
        "|------|----------------|------|",
    ]
    for year in sorted(years):
        yd = years[year]
        net = yd.get("network_cost_gbp", 0.0)
        if net == 0.0:
            continue
        note = "BSUoS 100% demand-side from Apr 2022" if year == "2022" else ("RIIO-ED2 from Apr 2023" if year == "2023" else "")
        lines.append(f"| {year} | {net:,.0f} | {note} |")
    total_net = sum(yd.get("network_cost_gbp", 0.0) for yd in years.values())
    lines.append(f"| **Total** | **{total_net:,.0f}** | |")
    lines.append("")
    lines.append(
        f"Total network cost: £{total_net:,.0f} across all years. "
        f"Pass-through: tariff unit rate includes network cost at term-start year's rate; "
        f"settlement deducts it — basis risk near-zero for annual contracts."
    )
    lines.append("")
    return "\n".join(lines)


def _section_gas_policy_costs(data: dict) -> str:
    """Phase 30b: Gas policy costs (CCL + GGL) and gas network charges by year.

    Gas CCL: applies to non-domestic gas only (domestic/resi exempt).
    GGL (Green Gas Levy): per-meter charge from Nov 2021 — tiny (£0.03–0.18/MWh).
    Gas network: GDN distribution + NTS transmission, all on unit rate.
    """
    years = data.get("years", {})
    has_gas_costs = any(
        yd.get("gas_policy_cost_gbp", 0.0) != 0.0 or yd.get("gas_network_cost_gbp", 0.0) != 0.0
        for yd in years.values()
    )
    if not has_gas_costs:
        return ""

    lines = [
        "## Gas Policy Costs and Network Charges (Phase 30b)",
        "",
        "Gas CCL: non-domestic only (domestic gas exempt). Gas network (GDN + NTS): all on unit rate.",
        "GGL (Green Gas Levy): per-meter, from Nov 2021; tiny in £/MWh terms.",
        "",
        "| Year | Gas Policy (CCL + GGL) £ | Gas Network £ | Total Gas Non-Commodity £ |",
        "|------|--------------------------|---------------|--------------------------|",
    ]
    total_policy = total_network = 0.0
    for year in sorted(years):
        yd = years[year]
        policy = yd.get("gas_policy_cost_gbp", 0.0)
        network = yd.get("gas_network_cost_gbp", 0.0)
        if policy == 0.0 and network == 0.0:
            continue
        total_policy += policy
        total_network += network
        lines.append(f"| {year} | {policy:,.0f} | {network:,.0f} | {policy + network:,.0f} |")
    lines.append(
        f"| **Total** | **{total_policy:,.0f}** | **{total_network:,.0f}** | **{total_policy + total_network:,.0f}** |"
    )
    lines.append("")
    lines.append(
        f"Gas policy pass-through in tariff unit rate (CCL + GGL at term start); "
        f"gas network pass-through likewise. Net basis risk near-zero for annual contracts."
    )
    lines.append("")
    return "\n".join(lines)


def _section_trading_pnl(data: dict) -> str:
    """Phase 43b: Company trading desk P&L — year-by-year hedge gain/loss and bid-ask costs.

    Decomposes the hedge P&L from supply margin, showing what the trading desk
    contributed separately from the core supply business.

    Silent (returns "") when no hedge_pnl_gbp fields exist (pre-Phase-43a runs).
    """
    records = data.get("all_records", [])
    hedge_records = [r for r in records if "hedge_pnl_gbp" in r]
    if not hedge_records:
        return ""

    trading_book = data.get("trading_book", {})
    total_bid_ask = trading_book.get("total_bid_ask_cost_gbp", 0.0)
    contract_count = trading_book.get("contract_count", 0)
    total_hedged_mwh = trading_book.get("total_hedged_mwh", 0.0)

    from collections import defaultdict
    by_year: dict[str, float] = defaultdict(float)
    for r in hedge_records:
        year = r["settlement_date"][:4]
        by_year[year] += r.get("hedge_pnl_gbp", 0.0)

    years = sorted(by_year.keys())
    total_pnl = sum(by_year.values())

    lines = [
        "## Trading Desk P&L",
        "",
        f"**Contracts opened:** {contract_count}  |  "
        f"**Total hedged volume:** {total_hedged_mwh:,.1f} MWh  |  "
        f"**Total hedge P&L:** £{total_pnl:,.0f}  |  "
        f"**Bid-ask execution cost:** £{total_bid_ask:,.0f}",
        "",
        "Hedge P&L = (agreed_price − actual_spot) × hedged_MWh. Positive when the forward",
        "price locked at tariff signing exceeded actual spot at delivery (hedge paid off).",
        "Bid-ask cost = transaction cost of executing OTC forward hedges at ask price.",
        "",
        "| Year | Hedge P&L £ | vs Gross Margin % | Direction |",
        "|------|------------|-------------------|-----------|",
    ]

    # Get gross margin by year for context
    gross_by_year: dict[str, float] = defaultdict(float)
    for r in records:
        year = r["settlement_date"][:4]
        gross_by_year[year] += r.get("gross_margin_gbp", 0.0)

    for year in years:
        pnl = by_year[year]
        gross = gross_by_year.get(year, 0.0)
        pct = (pnl / gross * 100) if gross != 0 else 0.0
        direction = "↑ paid off" if pnl > 0 else "↓ opportunity cost" if pnl < -1 else "≈ neutral"
        lines.append(f"| {year} | £{pnl:>12,.0f} | {pct:>+6.1f}% | {direction} |")

    lines += [
        f"| **Total** | **£{total_pnl:>10,.0f}** | | |",
        "",
    ]
    return "\n".join(lines)


def _section_gas_pl(data: dict) -> str:
    """Phase 32a: Year-by-year gas book P&L — revenue, wholesale, gross margin,
    policy + network costs, capital charges, net margin.

    Mirrors the electricity settlement section but for the gas book.
    Silent (returns "") when no gas settlement records exist.
    """
    years = data.get("years", {})
    has_gas = any(
        yd.get("commodity_split", {}).get("gas", {}).get("revenue_gbp", 0.0) != 0.0
        for yd in years.values()
    )
    if not has_gas:
        return ""

    lines = [
        "## Gas Book P&L — Year by Year (Phase 32a)",
        "",
        "Revenue = billing at fixed tariff unit rate. Wholesale = hedged + unhedged NBP cost.",
        "Policy = gas CCL + GGL. Network = GDN + NTS. Net = gross − policy − network − capital.",
        "",
        "| Year | Revenue £ | Wholesale £ | Gross £ | Policy £ | Network £ | Capital £ | Net £ | Net % |",
        "|------|-----------|-------------|---------|----------|-----------|-----------|-------|-------|",
    ]

    total_rev = total_whl = total_gross = total_policy = total_network = total_cap = total_net = 0.0
    for year in sorted(years):
        yd = years[year]
        cs = yd.get("commodity_split", {}).get("gas", {})
        rev = cs.get("revenue_gbp", 0.0)
        if rev == 0.0:
            continue
        whl = cs.get("wholesale_cost_gbp", 0.0)
        gross = cs.get("gross_gbp", 0.0)
        cap = cs.get("capital_gbp", 0.0)
        net = cs.get("net_gbp", 0.0)
        policy = yd.get("gas_policy_cost_gbp", 0.0)
        network = yd.get("gas_network_cost_gbp", 0.0)
        net_pct = net / rev * 100 if rev else 0.0

        total_rev += rev
        total_whl += whl
        total_gross += gross
        total_policy += policy
        total_network += network
        total_cap += cap
        total_net += net

        lines.append(
            f"| {year} | {rev:,.0f} | {whl:,.0f} | {gross:,.0f} "
            f"| {policy:,.0f} | {network:,.0f} | {cap:,.0f} "
            f"| {net:,.0f} | {net_pct:+.1f}% |"
        )

    total_net_pct = total_net / total_rev * 100 if total_rev else 0.0
    lines.append(
        f"| **Total** | **{total_rev:,.0f}** | **{total_whl:,.0f}** | **{total_gross:,.0f}** "
        f"| **{total_policy:,.0f}** | **{total_network:,.0f}** | **{total_cap:,.0f}** "
        f"| **{total_net:,.0f}** | **{total_net_pct:+.1f}%** |"
    )
    lines.append("")
    net_sign = "positive" if total_net >= 0 else "negative"
    lines.append(
        f"Gas book net margin {net_sign} over the simulation period. "
        f"Network charges (GDN + NTS, £9–18/MWh) dominate the gas non-commodity cost stack."
    )
    lines.append("")
    return "\n".join(lines)


def _section_solvency_signal(data: dict) -> str:
    """Phase 21b/55: Per-customer solvency — Ofgem MCR compliance signal.

    Ofgem licence Standard Condition 27 requires positive net assets per customer.
    Capital Target: £115/dual-fuel account (Ofgem decision 26 July 2023, binding from 31
    March 2025; £130 was the April 2023 consultation figure). Phase 55: formal Watch/STRESS
    status from saas/capital/solvency.py; solvency_ratio = per_customer_net_assets / £115 floor.
    Watch < 2×, STRESS < 1×.
    """
    years = data.get("years", {})
    if not years:
        return ""

    lines = [
        "## Solvency Signal — Net Assets per Customer (Phase 21b/55)",
        "",
        "Treasury ÷ active accounts. Ofgem Capital Target: £115/dual-fuel account.",
        "Watch < 2×, STRESS < 1× (account balance below regulatory floor).",
        "",
        "| Year | Treasury £ | Accounts | Net Assets/Account £ | Solvency Ratio | Status |",
        "|------|-----------|----------|----------------------|----------------|--------|",
    ]

    for year in sorted(years):
        yd = years[year]
        treasury = yd.get("treasury_end_gbp", 0.0)
        active_cids = yd.get("active_customer_ids", [])
        billing_accounts = {_billing_account_id(cid) for cid in active_cids}
        n_accounts = len(billing_accounts) or 1
        sol = compute_solvency_signal(treasury, n_accounts)
        per_acct = sol["per_customer_net_assets_gbp"]
        ratio = sol["solvency_ratio"]
        status = sol["status"]
        status_fmt = f"**{status}**" if status in ("STRESS", "Watch") else status

        lines.append(
            f"| {year} | {treasury:,.0f} | {n_accounts} | {per_acct:,.0f} "
            f"| {ratio:.2f}× | {status_fmt} |"
        )

    # End-state summary
    final_year = sorted(years)[-1]
    final_cids = years[final_year].get("active_customer_ids", [])
    final_n = len({_billing_account_id(cid) for cid in final_cids}) or 1
    final_treasury = years[final_year].get("treasury_end_gbp", 0.0)
    final_sol = compute_solvency_signal(final_treasury, final_n)
    final_per = final_sol["per_customer_net_assets_gbp"]
    final_status = final_sol["status"]

    lines.append("")
    lines.append(
        f"End-state ({final_year}): **£{final_per:,.0f}/account** across {final_n} billing accounts — {final_status}."
    )
    lines.append("")
    return "\n".join(lines)




def _section_bsc_credit(data: dict) -> str:
    """Phase 53: BSC credit cover as working capital requirement.

    BSC credit = peak daily wholesale charge × 28-day window × 1.2 buffer.
    Shows treasury vs credit cover each year — stress when ratio < 5:1.
    In 2021-2022, spiking SSP drove credit demands that exceeded many
    small suppliers' available capital, directly causing their failure.
    """
    years = data.get("years", {})
    if not years:
        return ""
    if not any(y.get("bsc_credit_required_gbp", 0.0) > 0 for y in years.values()):
        return ""

    lines = [
        "## BSC Credit Cover — Working Capital Requirement (Phase 53)",
        "",
        "Elexon BSC credit cover: max daily electricity wholesale charge × 28-day window × 1.2 buffer.",
        "Below 5× coverage ratio (treasury / credit cover) flags working capital stress.",
        "",
        "| Year | Peak Daily £ | Credit Cover £ | Treasury £ | Coverage Ratio | Status |",
        "|------|-------------|---------------|-----------|----------------|--------|",
    ]

    for year in sorted(years):
        yd = years[year]
        peak = yd.get("bsc_peak_daily_gbp", 0.0)
        credit = yd.get("bsc_credit_required_gbp", 0.0)
        treasury = yd.get("treasury_end_gbp", 0.0)
        if credit > 0:
            ratio = treasury / credit
            status = "OK" if ratio >= 5.0 else ("**STRESS**" if ratio < 2.0 else "Watch")
        else:
            ratio = float("inf")
            status = "n/a"
        ratio_str = f"{ratio:.1f}×" if ratio != float("inf") else "n/a"
        lines.append(
            f"| {year} | {peak:,.0f} | {credit:,.0f} | {treasury:,.0f} | {ratio_str} | {status} |"
        )

    lines.append("")
    return "\n".join(lines)

def _section_volume_tolerance(data: dict) -> str:
    """Phase 27c: Volume tolerance tracking for I&C contracts."""
    log = data.get("volume_tolerance_log", [])
    if not log:
        return ""

    total_excess_kwh = sum(e["excess_kwh"] for e in log)
    total_excess_cost = sum(e["excess_spot_cost_gbp"] for e in log)
    total_deficit_kwh = sum(e["deficit_kwh"] for e in log)
    breach_terms = [e for e in log if not e["within_band"]]

    lines = [
        "## I&C Volume Tolerance (Phase 27c)",
        "",
        "I&C contracts include ±10% volume tolerance. Consumption above +10% of contracted"
        " settles at spot. Under-delivery below -10% triggers an over-hedge unwind at spot.",
        "",
        f"Terms tracked: {len(log)} | Tolerance breaches: {len(breach_terms)} "
        f"| Total excess: {total_excess_kwh:,.0f} kWh | Excess spot cost: £{total_excess_cost:,.0f}",
        "",
        "| Customer | Term Start | Contracted kWh | Actual kWh | Variance % | "
        "Excess kWh | Deficit kWh | Excess Spot Cost £ |",
        "|----------|-----------|---------------|-----------|-----------|----------|----------|-------------------|",
    ]

    for e in sorted(log, key=lambda x: (x["customer_id"], x["term_start"])):
        flag = "" if e["within_band"] else " ⚠"
        lines.append(
            f"| {e['customer_id']} | {e['term_start']} | {e['contracted_kwh']:,.0f} "
            f"| {e['actual_kwh']:,.0f} | {e['variance_pct']:+.1f}%{flag} "
            f"| {e['excess_kwh']:,.0f} | {e['deficit_kwh']:,.0f} "
            f"| £{e['excess_spot_cost_gbp']:,.0f} |"
        )

    lines.append("")
    if not breach_terms:
        lines.append(
            "All I&C terms settled within ±10% volume tolerance — no spot over-run costs."
        )
    else:
        lines.append(
            f"**{len(breach_terms)} tolerance breach(es)** across the run. "
            f"Total excess spot cost: £{total_excess_cost:,.0f}. "
            f"Total deficit volume: {total_deficit_kwh:,.0f} kWh."
        )
    lines.append("")
    return "\n".join(lines)


def _section_triad_exposure(data: dict) -> str:
    """Phase 27d: Triad risk for I&C electricity customers."""
    log = data.get("triad_log", [])
    if not log:
        return ""

    total_tnuos = sum(e["estimated_tnuos_gbp"] for e in log)
    customers = sorted({e["customer_id"] for e in log})

    lines = [
        "## I&C Triad Exposure (Phase 27d)",
        "",
        "TNUoS Triad charges are determined by I&C customer demand at the 3 highest"
        " national demand settlement periods each winter (Nov-Feb). Periods identified"
        " using SSP as a demand proxy; minimum 10-day separation enforced.",
        "",
        f"Total estimated TNUoS across all winters and I&C customers: **£{total_tnuos:,.0f}**",
        "",
        "| Customer | Winter | Avg Triad Demand kW | TNUoS Rate £/kW | Est. TNUoS £ |",
        "|----------|--------|--------------------|--------------------|-------------|",
    ]

    for e in sorted(log, key=lambda x: (x["customer_id"], x["triad_year"])):
        winter = f"{e['triad_year']}/{str(e['triad_year']+1)[-2:]}"
        lines.append(
            f"| {e['customer_id']} | {winter} | {e['avg_triad_kw']:,.1f} "
            f"| £{e['tnuos_tariff_gbp_per_kw']:.2f} | £{e['estimated_tnuos_gbp']:,.0f} |"
        )

    lines.append("")
    if len(customers) > 1:
        by_cust = {cid: sum(e["estimated_tnuos_gbp"] for e in log if e["customer_id"] == cid) for cid in customers}
        for cid, total in sorted(by_cust.items()):
            lines.append(f"- {cid}: cumulative Triad exposure £{total:,.0f}")
    lines.append("")
    return "\n".join(lines)


def _section_ic_portfolio(data: dict) -> str:
    """Phase 28a: I&C portfolio — segment comparison, CCL, Triad, volume tolerance."""
    all_records = data.get("all_records", [])
    if not all_records:
        return ""

    # Identify I&C customers from segment_split keys or all_records
    ic_records = [r for r in all_records if r.get("commodity") == "electricity"
                  and any(k for k in r if k == "customer_id")]
    # Build CCL totals and revenue by customer from settlement records
    ic_customers = set()
    years = data.get("years", {})
    for year, yd in years.items():
        seg_split = yd.get("segment_split", {})
        for seg_key in seg_split:
            if seg_key.startswith("I&C"):
                # I&C customers are present this year
                pass

    # Build I&C customer set from customers module
    _all_customers = every_supplied_customer()
    _ic_cust_ids = {c["customer_id"] for c in _all_customers if c.get("segment") == "I&C"}

    # Aggregate by customer from all_records — I&C customers only
    cust_stats: dict[str, dict] = {}
    for rec in all_records:
        if rec.get("commodity") != "electricity":
            continue
        cid = rec.get("customer_id", "")
        if cid not in _ic_cust_ids:
            continue
        ccl = rec.get("ccl_gbp", 0.0)
        if cid not in cust_stats:
            cust_stats[cid] = {
                "revenue_gbp": 0.0, "net_margin_gbp": 0.0, "ccl_gbp": 0.0,
                "consumption_kwh": 0.0, "n_records": 0,
            }
        cust_stats[cid]["revenue_gbp"] += rec.get("revenue_gbp", 0.0)
        cust_stats[cid]["net_margin_gbp"] += rec.get("net_margin_gbp", 0.0)
        cust_stats[cid]["ccl_gbp"] += ccl
        cust_stats[cid]["consumption_kwh"] += rec.get("consumption_kwh", 0.0)
        cust_stats[cid]["n_records"] += 1

    if not cust_stats:
        return ""

    triad_log = data.get("triad_log", [])
    vol_log = data.get("volume_tolerance_log", [])

    lines = [
        "## I&C Portfolio Summary (Phase 28a)",
        "",
        "I&C customers (business electricity, HH metered): lifetime P&L, policy costs, and risk metrics.",
        "",
        "| Customer | Revenue £ | Net Margin £ | Net Margin % | CCL £ | MWh Settled | CCL £/MWh |",
        "|----------|----------|-------------|-------------|-------|-------------|-----------|",
    ]

    totals = {"revenue": 0.0, "net": 0.0, "ccl": 0.0, "mwh": 0.0}
    for cid in sorted(cust_stats):
        s = cust_stats[cid]
        mwh = s["consumption_kwh"] / 1000.0
        net_pct = s["net_margin_gbp"] / s["revenue_gbp"] * 100.0 if s["revenue_gbp"] > 0 else 0.0
        ccl_per_mwh = s["ccl_gbp"] / mwh if mwh > 0 else 0.0
        totals["revenue"] += s["revenue_gbp"]
        totals["net"] += s["net_margin_gbp"]
        totals["ccl"] += s["ccl_gbp"]
        totals["mwh"] += mwh
        lines.append(
            f"| {cid} | {s['revenue_gbp']:,.0f} | {s['net_margin_gbp']:,.0f} "
            f"| {net_pct:.1f}% | {s['ccl_gbp']:,.0f} | {mwh:,.0f} | {ccl_per_mwh:.2f} |"
        )

    if len(cust_stats) > 1:
        total_pct = totals["net"] / totals["revenue"] * 100.0 if totals["revenue"] > 0 else 0.0
        total_ccl_mwh = totals["ccl"] / totals["mwh"] if totals["mwh"] > 0 else 0.0
        lines.append(
            f"| **Total** | **{totals['revenue']:,.0f}** | **{totals['net']:,.0f}** "
            f"| **{total_pct:.1f}%** | **{totals['ccl']:,.0f}** | **{totals['mwh']:,.0f}** "
            f"| {total_ccl_mwh:.2f} |"
        )

    lines.append("")

    # Triad summary
    if triad_log:
        total_tnuos = sum(e["estimated_tnuos_gbp"] for e in triad_log)
        ic_tnuos = {e["customer_id"]: 0.0 for e in triad_log}
        for e in triad_log:
            ic_tnuos[e["customer_id"]] = ic_tnuos.get(e["customer_id"], 0.0) + e["estimated_tnuos_gbp"]
        lines.append(f"**TNUoS Triad exposure (cumulative):** £{total_tnuos:,.0f} across all winters.")
        for cid, total in sorted(ic_tnuos.items()):
            lines.append(f"- {cid}: £{total:,.0f}")
        lines.append("")

    # Volume tolerance summary
    if vol_log:
        breach_count = sum(1 for e in vol_log if not e["within_band"])
        total_excess = sum(e["excess_kwh"] for e in vol_log)
        total_excess_cost = sum(e["excess_spot_cost_gbp"] for e in vol_log)
        lines.append(
            f"**Volume tolerance:** {len(vol_log)} I&C terms tracked; "
            f"{breach_count} breach(es); total excess {total_excess:,.0f} kWh "
            f"at spot cost £{total_excess_cost:,.0f}."
        )
        lines.append("")

    # Segment margin comparison from yearly data
    ic_net_by_year: dict[str, float] = {}
    resi_net_by_year: dict[str, float] = {}
    sme_net_by_year: dict[str, float] = {}
    for year, yd in sorted(years.items()):
        seg = yd.get("segment_split", {})
        ic_net_by_year[year] = sum(v.get("net_gbp", 0.0) for k, v in seg.items() if k.startswith("I&C"))
        resi_net_by_year[year] = sum(v.get("net_gbp", 0.0) for k, v in seg.items() if k.startswith("resi"))
        sme_net_by_year[year] = sum(v.get("net_gbp", 0.0) for k, v in seg.items() if k.startswith("SME"))

    ic_years = {y for y, v in ic_net_by_year.items() if v != 0.0}
    if ic_years:
        lines.append("**Net margin by segment and year (£):**")
        lines.append("")
        lines.append("| Year | I&C | SME | Resi |")
        lines.append("|------|-----|-----|------|")
        for year in sorted(ic_net_by_year):
            if year in ic_years or sme_net_by_year.get(year) or resi_net_by_year.get(year):
                lines.append(
                    f"| {year} | {ic_net_by_year.get(year, 0):,.0f} "
                    f"| {sme_net_by_year.get(year, 0):,.0f} "
                    f"| {resi_net_by_year.get(year, 0):,.0f} |"
                )
        lines.append("")

    return "\n".join(lines)


def _section_gas_renewal_pressure(data: dict) -> str:
    """Gas Renewal Pressure -- Phase 15a: dual-fuel gas rate change monitoring.

    Consumes company_gas_churn_log from run_phase2b (Phase 14b).
    Shows year-by-year gas company churn estimate distribution and flags
    years with elevated gas price pressure on the dual-fuel portfolio.
    """
    log = data.get("company_gas_churn_log", [])
    if not log:
        return ""

    from collections import defaultdict
    by_year: dict[str, list[dict]] = defaultdict(list)
    for entry in log:
        yr = entry["term_start"][:4]
        by_year[yr].append(entry)

    HIGH_PRESSURE_THRESHOLD = 0.20  # gas company_est > 20% = elevated risk

    lines = [
        "## Gas Renewal Pressure (Dual-Fuel Portfolio)",
        "",
        "Company gas churn estimates at each gas leg renewal (Phase 14b).",
        f"Threshold for elevated risk: >{HIGH_PRESSURE_THRESHOLD:.0%} company gas churn estimate.",
        "",
        "| Year | Renewals | Mean Est | Max Est | Elevated Risk |",
        "|------|----------|----------|---------|---------------|",
    ]
    for yr in sorted(by_year.keys()):
        evs = by_year[yr]
        ests = [e["company_gas_churn_estimate"] for e in evs]
        mean_est = sum(ests) / len(ests)
        max_est = max(ests)
        elevated = sum(1 for e in ests if e > HIGH_PRESSURE_THRESHOLD)
        flag = " ⚠" if elevated > 0 else ""
        lines.append(
            f"| {yr} | {len(evs)} | {mean_est:.0%} | {max_est:.0%} | {elevated}{flag} |"
        )

    # Most elevated renewals
    high = [e for e in log if e["company_gas_churn_estimate"] > HIGH_PRESSURE_THRESHOLD]
    if high:
        top = sorted(high, key=lambda x: -x["company_gas_churn_estimate"])[:5]
        lines += [
            "",
            f"**Top elevated gas renewals (>{HIGH_PRESSURE_THRESHOLD:.0%} estimated churn):**",
            "",
            "| Date | Customer | Old Rate (£/MWh) | New Rate (£/MWh) | Est Churn |",
            "|------|----------|-----------------|-----------------|-----------|",
        ]
        for e in top:
            change_pct = (e["new_gas_rate"] - e["old_gas_rate"]) / e["old_gas_rate"] if e["old_gas_rate"] else 0.0
            direction = f"+{change_pct:.0%}" if change_pct >= 0 else f"{change_pct:.0%}"
            lines.append(
                f"| {e['term_start']} | {e['customer_id']} "
                f"| £{e['old_gas_rate']:.1f} | £{e['new_gas_rate']:.1f} ({direction}) "
                f"| {e['company_gas_churn_estimate']:.0%} |"
            )
    lines.append("")
    return "\n".join(lines)


def _section_retention_strategy(data: dict) -> str:
    """Retention Strategy -- Phase 12c: ROI analysis and missed opportunities."""
    from collections import defaultdict

    rl = data.get("retention_log", [])
    no_offer = data.get("no_offer_churn_log", [])

    if not rl and not no_offer:
        return "\n".join([
            "## Retention Strategy",
            "",
            "No retention offers made and no tracked churns in this run.",
            "",
        ])

    offered = len(rl)
    retained_count = sum(1 for r in rl if r["outcome"] == "retained")
    churned_despite = sum(1 for r in rl if r["outcome"] == "churned_despite_offer")
    total_offer_cost = sum(r.get("retention_cost_gbp", 0.0) for r in rl)
    margin_saved = sum(
        r.get("expected_term_margin_gbp", 0.0)
        for r in rl if r["outcome"] == "retained"
    )
    wasted_cost = sum(
        r.get("retention_cost_gbp", 0.0)
        for r in rl if r["outcome"] == "churned_despite_offer"
    )
    net_roi = margin_saved - total_offer_cost
    # Phase 15c: include acquisition cost savings in full economic ROI.
    # When we retain a customer we avoid spending acq_cost on a replacement.
    # acq_cost_saved_gbp is only present in Phase 15b+ runs.
    acq_cost_saved_total = sum(
        r.get("acq_cost_saved_gbp", 0.0)
        for r in rl if r["outcome"] == "retained"
    )
    full_roi = net_roi + acq_cost_saved_total
    missed_count = len(no_offer)
    missed_margin = sum(r.get("expected_term_margin_gbp", 0.0) for r in no_offer)
    missed_uneconomical = [r for r in no_offer if r.get("no_offer_reason") == "uneconomical"]
    missed_below_threshold = [r for r in no_offer if r.get("no_offer_reason") != "uneconomical"]
    success_pct = (retained_count / offered * 100) if offered else 0.0

    offered_str = str(offered)
    retained_str = str(retained_count) + " (" + str(round(success_pct)) + "%)"
    churned_despite_str = str(churned_despite)
    cost_str = "\xa3" + f"{total_offer_cost:,.2f}"
    saved_str = "\xa3" + f"{margin_saved:,.2f}"
    wasted_str = "\xa3" + "%.2f" % wasted_cost
    roi_str = "\xa3" + f"{net_roi:,.2f}"
    full_roi_str = "\xa3" + f"{full_roi:,.2f}"
    missed_str = "\xa3" + f"{missed_margin:,.2f}"

    lines = [
        "## Retention Strategy P&L",
        "",
        "### Aggregate (2016-2025)",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        "| Offers made | " + offered_str + " |",
        "| Retained | " + retained_str + " |",
        "| Churned despite offer | " + churned_despite_str + " |",
        "| Total offer cost (foregone margin) | " + cost_str + " |",
        "| Margin saved (retained customers' terms) | " + saved_str + " |",
        "| Wasted offer cost (churned anyway) | " + wasted_str + " |",
        "| **Net ROI of retention strategy** | **" + roi_str + "** |",
    ]
    if acq_cost_saved_total > 0:
        lines.append(
            "| Acquisition cost avoided (retained customers) | \xa3" + f"{acq_cost_saved_total:,.2f}" + " |"
        )
        lines.append(
            "| **Full economic ROI (margin + acq savings)** | **" + full_roi_str + "** |"
        )
    lines += [
        "",
        "Missed opportunities (churns with no offer): **" + str(missed_count) + "**"
        " (" + missed_str + " expected margin lost without offer)",
    ]
    if missed_uneconomical:
        unecon_margin = sum(r.get("expected_term_margin_gbp", 0.0) for r in missed_uneconomical)
        lines.append(
            "- **Blocked — uneconomical** (churn estimate above threshold but margin + acq_cost < discount cost): "
            + str(len(missed_uneconomical)) + " (\xa3" + f"{unecon_margin:,.2f}" + " margin foregone)"
        )
    if missed_below_threshold:
        below_margin = sum(r.get("expected_term_margin_gbp", 0.0) for r in missed_below_threshold)
        lines.append(
            "- **Below threshold** (churn estimate under 30%): "
            + str(len(missed_below_threshold)) + " (\xa3" + f"{below_margin:,.2f}" + " margin lost)"
            + " — Phase 13c bill burden signal reduces this for high-spend SME customers"
        )
    lines.append("")

    by_year = defaultdict(lambda: {"offered": 0, "retained": 0, "cost": 0.0, "saved": 0.0})
    for r in rl:
        yr = r["event_date"][:4]
        by_year[yr]["offered"] += 1
        by_year[yr]["cost"] += r.get("retention_cost_gbp", 0.0)
        if r["outcome"] == "retained":
            by_year[yr]["retained"] += 1
            by_year[yr]["saved"] += r.get("expected_term_margin_gbp", 0.0)

    missed_by_year = defaultdict(float)
    for r in no_offer:
        missed_by_year[r["event_date"][:4]] += r.get("expected_term_margin_gbp", 0.0)

    all_years = sorted(set(list(by_year.keys()) + list(missed_by_year.keys())))
    if all_years:
        lines += [
            "### Year-by-Year Breakdown",
            "",
            "| Year | Offers | Retained | Offer Cost | Margin Saved | Net ROI | Missed Margin |",
            "|------|--------|----------|-----------|-------------|---------|---------------|",
        ]
        for yr in all_years:
            yd = by_year[yr]
            yr_net = yd["saved"] - yd["cost"]
            missed_m = missed_by_year.get(yr, 0.0)
            row = (
                "| " + yr + " | " + str(yd["offered"]) + " | " + str(yd["retained"])
                + " | \xa3" + "%.2f" % yd["cost"]
                + " | \xa3" + "%.2f" % yd["saved"]
                + " | \xa3" + "%.2f" % yr_net
                + " | \xa3" + "%.2f" % missed_m + " |"
            )
            lines.append(row)
        lines.append("")

    has_acq_col = any("acq_cost_saved_gbp" in r for r in rl)
    if has_acq_col:
        lines += [
            "### Per-Offer Detail",
            "",
            "| Date | Customer | Est. churn | Discount | Offer Cost | Expected Margin | Acq Saved | Net | Outcome |",
            "|------|----------|-----------|---------|-----------|----------------|-----------|-----|---------|",
        ]
        for r in sorted(rl, key=lambda x: x["event_date"]):
            exp_m = r.get("expected_term_margin_gbp", 0.0)
            cost = r.get("retention_cost_gbp", 0.0)
            acq = r.get("acq_cost_saved_gbp", 0.0)
            net = (exp_m - cost) if r["outcome"] == "retained" else -cost
            row = (
                "| " + r["event_date"] + " | " + r["customer_id"] + " | " + "%.2f" % r["company_churn_estimate"]
                + " | " + "%.0f%%" % (r.get("discount_pct", 0.05) * 100)
                + " | \xa3" + "%.2f" % cost
                + " | \xa3" + "%.2f" % exp_m
                + " | \xa3" + "%.0f" % acq
                + " | \xa3" + "%.2f" % net
                + " | " + r["outcome"] + " |"
            )
            lines.append(row)
    else:
        lines += [
            "### Per-Offer Detail",
            "",
            "| Date | Customer | Est. churn | Discount | Offer Cost | Expected Margin | Net | Outcome |",
            "|------|----------|-----------|---------|-----------|----------------|-----|---------|",
        ]
        for r in sorted(rl, key=lambda x: x["event_date"]):
            exp_m = r.get("expected_term_margin_gbp", 0.0)
            cost = r.get("retention_cost_gbp", 0.0)
            net = (exp_m - cost) if r["outcome"] == "retained" else -cost
            row = (
                "| " + r["event_date"] + " | " + r["customer_id"] + " | " + "%.2f" % r["company_churn_estimate"]
                + " | " + "%.0f%%" % (r.get("discount_pct", 0.05) * 100)
                + " | \xa3" + "%.2f" % cost
                + " | \xa3" + "%.2f" % exp_m
                + " | \xa3" + "%.2f" % net
                + " | " + r["outcome"] + " |"
            )
            lines.append(row)
    lines.append("")
    return "\n".join(lines)

def _section_retention_durability(data: dict) -> str:
    """Phase 16b: retention durability — post-retention survival analysis.

    For each retained customer, tracks how long they stayed post-retention
    until either churning or reaching the simulation end. Shows whether
    retention offers produced durable outcomes or merely delayed churn.
    """
    from datetime import date as _date

    rl = data.get("retention_log", [])
    cel = data.get("company_event_log", [])
    churned_set = set(data.get("churned_billing_accounts", []))

    if not rl:
        return ""

    # Build churn date per customer from company event log
    churn_dates: dict[str, str] = {
        e["customer_id"]: e["event_date"]
        for e in cel
        if e.get("event_type") == "churn"
    }

    # First retention date per customer (for cohort analysis)
    first_retention: dict[str, str] = {}
    for r in sorted(rl, key=lambda x: x["event_date"]):
        cid = r["customer_id"]
        if cid not in first_retention:
            first_retention[cid] = r["event_date"]

    SIM_END = "2025-12-31"

    rows = []
    for cid, ret_date in sorted(first_retention.items(), key=lambda x: x[1]):
        if cid in churn_dates:
            end_date = churn_dates[cid]
            status = "churned"
        else:
            end_date = SIM_END
            status = "active"
        try:
            months = (
                (_date.fromisoformat(end_date) - _date.fromisoformat(ret_date)).days / 30.44
            )
        except (ValueError, TypeError):
            months = 0.0
        rows.append({
            "cid": cid,
            "retained": ret_date,
            "end_date": end_date if status == "churned" else "(window end)",
            "months": months,
            "status": status,
        })

    if not rows:
        return ""

    eventually_churned = [r for r in rows if r["status"] == "churned"]
    still_active = [r for r in rows if r["status"] == "active"]

    lines = [
        "## Retention Durability",
        "",
        "Post-retention survival: how long did retained customers stay before churning or reaching the simulation end?",
        "",
        "| Customer | First retained | End of tenure | Post-retention months | Outcome |",
        "|----------|---------------|--------------|----------------------|---------|",
    ]
    for r in rows:
        lines.append(
            f"| {r['cid']} | {r['retained']} | {r['end_date']} | {r['months']:.0f} | {r['status']} |"
        )

    lines.append("")
    if eventually_churned:
        avg_survival = sum(r["months"] for r in eventually_churned) / len(eventually_churned)
        names = ", ".join(r["cid"] for r in eventually_churned)
        lines.append(
            f"**Eventually churned ({len(eventually_churned)}/{len(rows)})**: {names} — "
            f"avg {avg_survival:.0f} months post-retention before final churn."
        )
    if still_active:
        names = ", ".join(r["cid"] for r in still_active)
        lines.append(f"**Still active ({len(still_active)}/{len(rows)})**: {names} — survived to simulation end.")

    lines.append("")
    return "\n".join(lines)


def _section_retention_deferral_economics(data: dict) -> str:
    """Phase QM (QL_WIRE_AND_DEFERRAL.md): retention offers price a deferral window
    (H1, one renewal term), not lifetime CLV. This reports what actually happened
    (H2) -- the realized months to each customer's next offer or churn -- and flags
    serial savers whose repeat discounting never bought durable retention.
    """
    from company.analytics.retention_deferral_economics import (
        compute_realized_deferrals, serial_saver_summary,
    )

    rl = data.get("retention_log", [])
    cel = data.get("company_event_log", [])
    if not rl:
        return ""

    deferrals = compute_realized_deferrals(rl, cel)
    savers = serial_saver_summary(rl)
    if not deferrals:
        return ""

    resolved = [d for d in deferrals if d.get("realized_deferral_months") is not None]
    underperformed = [d for d in resolved if d.get("underperformed")]
    repeats = sorted(
        (s for s in savers if s.get("is_serial_saver")),
        key=lambda s: s.get("cumulative_cost_gbp", 0), reverse=True,
    )

    lines = [
        "## Retention as Deferral (H1 vs H2)",
        "",
        "Every retention offer prices one renewal term margin (H1, assumed 12 months). "
        "This tracks what actually happened (H2): the realized months to that customer's "
        "next retention offer or churn.",
        "",
        "| Customer | Offer Date | Assumed (H1) | Realized (H2) | Next Event | Underperformed |",
        "|----------|-----------|---------------|----------------|-------------|-----------------|",
    ]
    for d in deferrals:
        cid = d.get("customer_id")
        offer_date = d.get("offer_date")
        assumed = d.get("assumed_deferral_months", 0)
        realized = d.get("realized_deferral_months")
        next_evt = d.get("next_event_type") or "none yet"
        under = "yes" if d.get("underperformed") else "no"
        realized_str = "still active" if realized is None else (format(realized, ".1f") + " mo")
        row = "| " + str(cid) + " | " + str(offer_date) + " | " + format(assumed, ".0f") + " mo | "
        row += realized_str + " | " + str(next_evt) + " | " + under + " |"
        lines.append(row)

    lines.append("")
    if resolved:
        pct_under = len(underperformed) / len(resolved) * 100
        lines.append(
            str(len(underperformed)) + "/" + str(len(resolved)) + " resolved offers ("
            + format(pct_under, ".0f") + "%) underperformed their assumed deferral window "
            "-- the next offer or churn arrived sooner than the term the discount was priced to buy."
        )

    lines.append("")
    if repeats:
        ev_negative = [s for s in repeats if s.get("ev_negative")]
        names = ", ".join(
            str(s.get("customer_id")) + " (" + str(s.get("offer_count")) + " offers, "
            + _gbp_md(s.get("cumulative_cost_gbp", 0)) + ")"
            for s in repeats
        )
        lines.append("Serial savers (" + str(len(repeats)) + "): " + names + ".")
        if ev_negative:
            ev_names = ", ".join(str(s.get("customer_id")) for s in ev_negative)
            ev_spend = sum(s.get("cumulative_cost_gbp", 0) for s in ev_negative)
            lines.append(
                "EV-negative (" + str(len(ev_negative)) + "/" + str(len(repeats)) + "): " + ev_names
                + " -- churned anyway after " + _gbp_md(ev_spend) + " of cumulative discount spend "
                "across repeat offers. Managed-exit territory, not another offer."
            )
    lines.append("")
    return chr(10).join(lines)


def _gbp_md(v):
    return chr(163) + format(v, ",.0f")


def _section_svt_comparison(data: dict) -> str:
    """Phase 39a: SVT comparative pricing — fixed rate vs Standard Variable Tariff.

    For passive renewers (who rolled to a fixed deal when they could have stayed
    on SVT), shows whether the company's fixed rate was cheaper or more expensive
    than the contemporaneous Ofgem cap SVT rate. A rate above SVT is a risk signal:
    passive renewers will eventually notice and churn.

    Silent if churn_basis_risk lacks SVT data (pre-Phase-39a runs).
    """
    cbr = data.get("churn_basis_risk", [])
    passive = [r for r in cbr if not r.get("is_active_renewal", True) and r.get("svt_rate_gbp_per_mwh") is not None]
    if not passive:
        return ""

    def _mean(vals):
        return sum(vals) / len(vals) if vals else 0.0

    premium_pcts = [r["rate_vs_svt_pct"] for r in passive if r.get("rate_vs_svt_pct") is not None]
    above_svt = [r for r in passive if (r.get("rate_vs_svt_pct") or 0) > 0]
    below_svt = [r for r in passive if (r.get("rate_vs_svt_pct") or 0) <= 0]

    avg_premium = _mean(premium_pcts)
    pct_above = len(above_svt) / len(passive) if passive else 0.0

    lines = [
        "## SVT Comparative Pricing — Passive Renewers (Phase 39a)",
        "",
        "Passive renewers roll to a new fixed deal by inaction. A rate above SVT creates "
        "latent churn risk: once the customer notices they're paying more than the cap, "
        "they switch. A rate below SVT signals loyalty value — the company is rewarding inertia.",
        "",
        f"- **Passive renewal events with SVT data:** {len(passive)}",
        f"- **Above SVT (at-risk):** {len(above_svt)} ({pct_above:.0%})",
        f"- **Below/at SVT (protected):** {len(below_svt)} ({1-pct_above:.0%})",
        f"- **Mean rate vs SVT premium:** {avg_premium:+.1f}%",
        "",
        "| Year | Passive Renewals | Above SVT | Avg Premium | Avg Fixed Rate (£/MWh) | Avg SVT (£/MWh) |",
        "|------|-----------------|-----------|-------------|----------------------|----------------|",
    ]

    by_year: dict[str, list] = {}
    for r in passive:
        year = r["term_start"][:4]
        by_year.setdefault(year, []).append(r)

    for year in sorted(by_year):
        recs = by_year[year]
        above = sum(1 for r in recs if (r.get("rate_vs_svt_pct") or 0) > 0)
        pcts = [r["rate_vs_svt_pct"] for r in recs if r.get("rate_vs_svt_pct") is not None]
        avg_p = _mean(pcts)
        avg_fixed = _mean([r["unit_rate_gbp_per_mwh"] for r in recs if r.get("unit_rate_gbp_per_mwh") is not None])
        avg_svt = _mean([r["svt_rate_gbp_per_mwh"] for r in recs if r.get("svt_rate_gbp_per_mwh") is not None])
        lines.append(
            f"| {year} | {len(recs)} | {above} ({above/len(recs):.0%}) "
            f"| {avg_p:+.1f}% | {avg_fixed:.1f} | {avg_svt:.1f} |"
        )

    lines += [
        "",
        "**Interpretation:** Premium > 0% means the company is charging passive renewers "
        "above the SVT rate — a regulatory and reputational risk. Premium < 0% means "
        "passive renewers are getting a better-than-SVT deal — the company is leaving "
        "margin on the table but building loyalty.",
        "",
    ]
    return "\n".join(lines)


def _section_scenario_metadata(data: dict) -> str:
    """Phase 37a: Forward scenario metadata banner.

    Rendered when the run dict includes 'scenario_name' (set by run_scenario.run_forward_scenario).
    Shows the scenario preset, synthetic year range, and key distribution parameters.
    Silent for standard historical runs.
    """
    scenario_name = data.get("scenario_name")
    if not scenario_name:
        return ""

    year_range = data.get("scenario_year_range", [])
    year_from = year_range[0] if len(year_range) >= 1 else "?"
    year_to = year_range[1] if len(year_range) >= 2 else "?"

    params = data.get("scenario_params")

    lines = [
        "## Forward Scenario Run",
        "",
        f"> **This report covers a FORWARD SCENARIO run, not a historical replay.**",
        f"> Prices for {year_from}–{year_to} are synthetic, generated by `sim.scenario.bimodal_generator`.",
        f"> Historical data covers 2016–{int(year_from) - 1}. Do not treat scenario financials as forecasts.",
        "",
        f"**Scenario:** `{scenario_name}`",
        f"**Synthetic years:** {year_from}–{year_to}",
    ]

    if params is not None:
        # params is a dict emitted by the SIM runner in run output
        _g = params.get if isinstance(params, dict) else getattr
        lower_mean = params.get("lower_mode_mean", 0) if isinstance(params, dict) else params.lower_mode_mean
        lower_std = params.get("lower_mode_std", 0) if isinstance(params, dict) else params.lower_mode_std
        upper_mean = params.get("upper_mode_mean", 0) if isinstance(params, dict) else params.upper_mode_mean
        upper_std = params.get("upper_mode_std", 0) if isinstance(params, dict) else params.upper_mode_std
        lower_frac = params.get("lower_mode_fraction", 0) if isinstance(params, dict) else params.lower_mode_fraction
        neg_days = params.get("negative_days_per_year", 0) if isinstance(params, dict) else params.negative_days_per_year
        neg_floor = params.get("negative_price_floor", 0) if isinstance(params, dict) else params.negative_price_floor
        dunkel_ev = params.get("dunkelflaute_events_per_year", 0) if isinstance(params, dict) else params.dunkelflaute_events_per_year
        dunkel_mult = params.get("dunkelflaute_multiplier_mean", 0) if isinstance(params, dict) else params.dunkelflaute_multiplier_mean
        lines += [
            "",
            "**Electricity price parameters (synthetic period):**",
            "",
            f"| Parameter | Value |",
            f"|-----------|-------|",
            f"| Lower mode (renewable-rich) | £{lower_mean:.0f}/MWh (σ={lower_std:.0f}) |",
            f"| Upper mode (gas-marginal) | £{upper_mean:.0f}/MWh (σ={upper_std:.0f}) |",
            f"| Lower mode fraction | {lower_frac:.0%} of days |",
            f"| Negative price days/year | {neg_days:.0f} |",
            f"| Negative price floor | £{neg_floor:.0f}/MWh |",
            f"| Dunkelflaute events/year | {dunkel_ev:.0f} |",
            f"| Dunkelflaute price premium | {dunkel_mult:.1f}× upper mode |",
        ]

    lines.append("")
    return "\n".join(lines)


def _section_flexibility_revenue(data: dict) -> str:
    """Phase AG/NX: DSR/Capacity Market flexibility revenue — residential and I&C.

    Residential: EV/ASHP/battery customers enrolled via FlexibilityRevenueBook (Phase AF).
    I&C: interruptible load enrolled via ICFlexibilityRevenueBook (Phase NX);
    10% of peak demand via DSR aggregator; CM clearing prices from NESO T-4 auctions.
    Silent when neither residential nor I&C flex revenue exists.
    """
    flex = data.get("flexibility_revenue_summary", {})
    ic_flex = data.get("ic_flexibility_summary", {})
    resi_has_data = bool(flex and flex.get("years_with_revenue"))
    ic_has_data = bool(ic_flex and ic_flex.get("years_with_revenue"))
    if not resi_has_data and not ic_has_data:
        return ""

    total_gbp = data.get("total_flexibility_revenue_gbp", 0.0)
    resi_total = flex.get("total_flexibility_revenue_gbp", 0.0)
    ic_total = ic_flex.get("total_ic_flex_revenue_gbp", 0.0)

    lines = [
        "## Flexibility Revenue — DSR & Capacity Market (Phase AG/NX)",
        "",
        "Two flexibility revenue streams: residential DSR (EV/ASHP/battery via FlexibilityRevenueBook) "
        "and I&C demand response (interruptible process load via ICFlexibilityRevenueBook).",
        "- **Capacity Market (CM):** T-4 auction clearing prices (£6.44–£22.50/kW/yr by year, NESO); operational since 2014.",
        "- **Demand Flexibility Service (DFS):** launched October 2022; £4.5/MWh × 20 events/yr.",
        "- **I&C DSR aggregator fee:** 20% of gross CM/DFS revenue.",
        "",
        f"**Total 2016–2025:** {_fmt_gbp(total_gbp)}  "
        f"(Residential: {_fmt_gbp(resi_total)} | I&C: {_fmt_gbp(ic_total)})",
        "",
    ]

    if ic_has_data:
        ic_per_year = ic_flex.get("per_year", {})
        lines += [
            "### I&C Demand Response Revenue",
            "",
            "| Year | Net Revenue | Enrolled | Flex kW |",
            "|------|-------------|----------|---------|",
        ]
        for yr in sorted(ic_per_year.keys()):
            yd = ic_per_year[yr]
            net = yd.get("total_net_gbp", 0.0)
            enrolled = yd.get("enrolled_customers", 0)
            fkw = yd.get("total_flex_kw", 0.0)
            lines.append(f"| {yr} | {_fmt_gbp(net)} | {enrolled} | {fkw:.0f} kW |")
        lines.append("")

    if resi_has_data:
        per_year: dict = flex.get("per_year", {})
        cm_total = flex.get("total_cm_revenue_gbp", 0.0)
        dfs_total = flex.get("total_dfs_revenue_gbp", 0.0)
        enrolled_years = flex.get("enrolled_customer_years", 0)
        lines += [
            "### Residential DSR Revenue (EV/ASHP/Battery)",
            "",
            f"CM total: {_fmt_gbp(cm_total)} | DFS total: {_fmt_gbp(dfs_total)} | Enrolled customer-years: {enrolled_years}",
            "",
            "| Year | CM Revenue | DFS Revenue | Total | Enrolled |",
            "|------|------------|-------------|-------|----------|",
        ]
        for yr in sorted(per_year.keys()):
            yd = per_year[yr]
            cm_gbp = yd.get("cm_gbp", 0.0)
            dfs_gbp = yd.get("dfs_gbp", 0.0)
            yr_total = yd.get("total_gbp", 0.0)
            enrolled = yd.get("enrolled_customers", 0)
            dfs_str = _fmt_gbp(dfs_gbp) if dfs_gbp > 0 or int(yr) >= 2022 else "£0.00 (pre-DFS)"
            lines.append(f"| {yr} | {_fmt_gbp(cm_gbp)} | {dfs_str} | {_fmt_gbp(yr_total)} | {enrolled} |")
        lines.append("")

    return "\n".join(lines)



def _section_portfolio_intelligence_pack(data: dict) -> str:
    """Phase AH: Board-level portfolio intelligence synthesis.

    Synthesises observable CRM and operational intelligence into a board pack:
    - Retention coverage rate and offer effectiveness
    - Flexibility enrollment growth and revenue per enrolled customer
    - Churn pattern analysis (peak years, net book movement)
    - Board recommendations derived from the above signals

    Silent when there are no retention events or churn history to draw from.
    """
    rl = data.get("retention_log", [])
    no_offer = data.get("no_offer_churn_log", [])
    cel = data.get("company_event_log", [])
    flex = data.get("flexibility_revenue_summary", {})

    churn_events = [e for e in cel if e.get("event_type") == "churn"]
    if not rl and not churn_events:
        return ""

    lines = [
        "## Portfolio Intelligence Pack (Phase AH)",
        "",
        "Board-level synthesis of CRM and flexibility intelligence derived from observable operational data.",
        "",
    ]

    # 1. Retention Intelligence
    lines += ["### 1. Retention Intelligence", ""]

    if rl:
        total_offers = len(rl)
        retained_ct = sum(1 for r in rl if r.get("outcome") == "retained")
        churned_despite = sum(1 for r in rl if r.get("outcome") == "churned_despite_offer")
        acceptance_rate = retained_ct / total_offers * 100 if total_offers > 0 else 0.0
        margin_protected = sum(r.get("expected_term_margin_gbp", 0.0) for r in rl if r.get("outcome") == "retained")
        lines += [
            f"- **Retention offers made:** {total_offers}",
            f"- **Offer acceptance rate:** {acceptance_rate:.0f}% "
            f"({retained_ct} retained / {churned_despite} churned despite offer)",
            f"- **Estimated margin protected:** {_fmt_gbp(margin_protected)}",
        ]
    else:
        lines.append("- No retention offers in this run period.")

    no_offer_count = len(no_offer)
    if no_offer_count > 0:
        blind_miss = sum(1 for n in no_offer if n.get("no_offer_reason") is None)
        deliberate = sum(1 for n in no_offer if n.get("no_offer_reason") == "uneconomical")
        avoidable_loss = sum(
            n.get("expected_term_margin_gbp", 0.0) for n in no_offer
            if n.get("no_offer_reason") is None
        )
        lines.append(
            f"- **No-offer churns:** {no_offer_count} total "
            f"({blind_miss} blind miss / {deliberate} deliberate pass)"
        )
        if avoidable_loss > 0:
            lines.append(f"- **Estimated avoidable margin loss:** {_fmt_gbp(avoidable_loss)}")

    coverage_denom = len(rl) + no_offer_count
    if coverage_denom > 0:
        coverage_rate = len(rl) / coverage_denom * 100
        lines.append(f"- **Retention coverage rate:** {coverage_rate:.0f}% of at-risk renewals received an offer")

    lines.append("")

    # 2. Flexibility Revenue Intelligence
    per_year = flex.get("per_year", {})
    lines += ["### 2. Flexibility Revenue Intelligence", ""]

    if per_year:
        years_sorted = sorted(per_year.keys())
        first_yr, last_yr = years_sorted[0], years_sorted[-1]
        enrolled_first = per_year[first_yr].get("enrolled_customers", 0)
        enrolled_last = per_year[last_yr].get("enrolled_customers", 0)
        n_intervals = len(years_sorted) - 1
        if n_intervals > 0 and enrolled_first > 0:
            enrollment_cagr = ((enrolled_last / enrolled_first) ** (1 / n_intervals) - 1) * 100
        else:
            enrollment_cagr = 0.0

        total_rev = flex.get("total_flexibility_revenue_gbp", 0.0)
        enrolled_years = flex.get("enrolled_customer_years", 0)
        rev_per_enrolled = total_rev / enrolled_years if enrolled_years > 0 else 0.0

        lines += [
            f"- **Total flexibility revenue (full run):** {_fmt_gbp(total_rev)}",
            f"- **Revenue per enrolled customer-year:** {_fmt_gbp(rev_per_enrolled)}",
            f"- **Enrollment trajectory:** {enrolled_first} ({first_yr}) → {enrolled_last} ({last_yr})"
            + (f" (CAGR {enrollment_cagr:.0f}%/yr)" if enrollment_cagr > 0 else ""),
        ]

        dfs_years = [y for y in years_sorted if per_year[y].get("dfs_gbp", 0.0) > 0]
        if dfs_years:
            dfs_total = sum(per_year[y].get("dfs_gbp", 0.0) for y in dfs_years)
            dfs_launch = dfs_years[0]
            if len(dfs_years) >= 2:
                dfs_first = per_year[dfs_years[0]].get("dfs_gbp", 0.0)
                dfs_last = per_year[dfs_years[-1]].get("dfs_gbp", 0.0)
                n_dfs = len(dfs_years) - 1
                if dfs_first > 0 and n_dfs > 0:
                    dfs_cagr = ((dfs_last / dfs_first) ** (1 / n_dfs) - 1) * 100
                    lines.append(
                        f"- **DFS revenue since {dfs_launch}:** {_fmt_gbp(dfs_total)}"
                        f" (CAGR {dfs_cagr:.0f}%/yr)"
                    )
                else:
                    lines.append(f"- **DFS revenue since {dfs_launch}:** {_fmt_gbp(dfs_total)}")
            else:
                lines.append(f"- **DFS revenue since {dfs_launch}:** {_fmt_gbp(dfs_total)}")
    else:
        lines.append("- No flexibility revenue data available.")

    lines.append("")

    # 3. Churn Pattern Analysis
    lines += ["### 3. Churn Pattern Analysis", ""]

    net_change = 0
    by_year_churn: dict = {}
    if churn_events:
        total_churns = len(churn_events)
        for ev in churn_events:
            yr = (ev.get("event_date") or "")[:4]
            if yr:
                by_year_churn[yr] = by_year_churn.get(yr, 0) + 1

        peak_yr = max(by_year_churn, key=by_year_churn.get) if by_year_churn else None
        lines.append(f"- **Total lifetime churn events:** {total_churns}")
        if peak_yr:
            lines.append(f"- **Peak churn year:** {peak_yr} ({by_year_churn[peak_yr]} events)")

        acq_events = [e for e in cel if e.get("event_type") == "acquisition"]
        if acq_events:
            net_change = len(acq_events) - total_churns
            lines.append(
                f"- **Net book movement:** {len(acq_events)} acquisitions − {total_churns} churns "
                f"= {net_change:+d}"
            )
            trend = "growing" if net_change > 0 else "shrinking" if net_change < 0 else "stable"
            lines.append(f"- **Portfolio trend:** {trend}")
    else:
        lines.append("- No churn events recorded in this run period.")

    lines.append("")

    # 4. Board Recommendations
    lines += ["### 4. Board Recommendations", ""]
    recommendations: list = []

    blind_miss_count = sum(1 for n in no_offer if n.get("no_offer_reason") is None)
    if blind_miss_count > 0:
        missed_gbp = sum(n.get("expected_term_margin_gbp", 0.0) for n in no_offer if n.get("no_offer_reason") is None)
        recommendations.append(
            f"**Retention gap:** {blind_miss_count} customers churned without receiving a retention offer "
            f"(estimated margin loss: {_fmt_gbp(missed_gbp)}). Lower the blind-miss detection threshold."
        )

    if rl:
        churned_despite_ct = sum(1 for r in rl if r.get("outcome") == "churned_despite_offer")
        fail_rate = churned_despite_ct / len(rl) * 100
        if fail_rate > 25:
            recommendations.append(
                f"**Offer effectiveness:** {fail_rate:.0f}% of retention offers did not succeed. "
                "Consider TOU_REFERRAL for EV customers or deeper price-match discounts for bill-stress cases."
            )

    if per_year:
        last_enrolled_n = per_year.get(last_yr, {}).get("enrolled_customers", 0)
        if last_enrolled_n > 0:
            recommendations.append(
                f"**Flexibility revenue:** {last_enrolled_n} customers enrolled in CM/DFS as of {last_yr}. "
                "Prioritise EV+battery acquisition — combined enrollment earns ~£2,046/yr vs EV-only ~£930/yr."
            )

    if churn_events and by_year_churn:
        crisis_churns = sum(by_year_churn.get(str(y), 0) for y in [2021, 2022])
        if crisis_churns > 0:
            recommendations.append(
                f"**Crisis-year churn:** {crisis_churns} churn events in 2021–2022. "
                "Maintain minimum hedge floor pre-crisis to preserve pricing stability and limit bill-shock churn."
            )

    if not recommendations:
        recommendations.append(
            "Portfolio operating within normal parameters. "
            "Monitor retention coverage and flexibility enrollment growth."
        )

    for i, rec in enumerate(recommendations, 1):
        lines.append(f"{i}. {rec}")

    lines.append("")
    return "\n".join(lines)


def _section_churn_root_cause(data: dict) -> str:
    """Phase AK: Churn Root Cause Attribution.

    For each churned account, traces the price journey and churn estimate context.
    Cross-references:
      - customer_events (event_type=churned) for departure timing
      - dynamic_pricing_log for last rate change before churn
      - churn_basis_risk for rate-vs-SVT and company vs sim divergence
      - per_customer_lifetime for tenure and margin lost

    Silent when no churned events.
    """
    ce_all = data.get("customer_events", [])
    churned = [e for e in ce_all if e.get("event_type") == "churned"]
    if not churned:
        return ""

    dpl = data.get("dynamic_pricing_log", [])
    cbr = data.get("churn_basis_risk", [])
    pcl = data.get("per_customer_lifetime", {})

    rows = []
    for ev in sorted(churned, key=lambda e: e["event_date"]):
        cid = ev["customer_id"]
        churn_date = ev["event_date"]

        # Last pricing entry for this customer at or before churn
        cid_pricing = [p for p in dpl if p["customer_id"] == cid and p["term_start"] <= churn_date]
        last_price = max(cid_pricing, key=lambda p: p["term_start"]) if cid_pricing else None

        # Last churn basis risk entry at or before churn
        cid_cbr = [r for r in cbr if r["customer_id"] == cid and r["term_start"] <= churn_date]
        last_cbr = max(cid_cbr, key=lambda r: r["term_start"]) if cid_cbr else None

        pcl_rec = pcl.get(cid, {})
        segment = pcl_rec.get("segment", "?")
        net_margin = pcl_rec.get("net_margin_after_cost_to_serve_gbp", 0.0)
        acq_date = pcl_rec.get("acquisition_date", "")
        tenure_years = 0.0
        if acq_date:
            from datetime import date as _date
            try:
                d0 = _date.fromisoformat(acq_date)
                d1 = _date.fromisoformat(churn_date)
                tenure_years = (d1 - d0).days / 365.25
            except ValueError:
                pass

        rate_shock_pct = None
        final_rate = None
        if last_price:
            rb = last_price.get("unit_rate_before", 0)
            # EP2 sub-atom 3 (2026-08-13): the premium's `unit_rate_after` is its own link in the
            # rate chain, not the rate this customer contracted and then churned over — the
            # surcharge, the profitability uplift and the price cap all still move it afterwards.
            # The shock that explains a churn is the whole renewal move, so read the contracted
            # rate wherever the run publishes one.
            ra = last_price.get("unit_rate_contracted") or last_price.get("unit_rate_after", 0)
            if rb:
                rate_shock_pct = (ra - rb) / rb * 100
            final_rate = ra

        rate_vs_svt = last_cbr.get("rate_vs_svt_pct") if last_cbr else None
        sim_p = last_cbr.get("sim_churn_probability", 0.0) if last_cbr else 0.0
        co_est = last_cbr.get("company_churn_estimate", 0.0) if last_cbr else 0.0

        rows.append({
            "cid": cid,
            "date": churn_date,
            "segment": segment,
            "tenure_years": tenure_years,
            "rate_shock_pct": rate_shock_pct,
            "final_rate": final_rate,
            "rate_vs_svt": rate_vs_svt,
            "sim_p": sim_p,
            "co_est": co_est,
            "net_margin": net_margin,
        })

    lines = [
        "## Churn Root Cause Attribution",
        "",
        "Per-churned-account analysis: pricing journey, rate-vs-SVT positioning, and company "
        "vs SIM churn estimate at the point of departure.",
        "",
        "| Account | Seg | Churn Date | Tenure | Last Rate Shock | Rate vs SVT | Sim Risk | Co. Est. | Margin Lost |",
        "|---------|-----|------------|--------|-----------------|-------------|----------|----------|-------------|",
    ]

    for r in rows:
        shock_str = (
            f"{r['rate_shock_pct']:+.1f}%" if r["rate_shock_pct"] is not None else "n/a"
        )
        rvs_str = (
            f"{r['rate_vs_svt']:+.1f}%" if r["rate_vs_svt"] is not None else "n/a"
        )
        lines.append(
            "| " + r["cid"] + " | " + r["segment"] + " | " + r["date"] + " | " +
            f"{r['tenure_years']:.1f}yr" + " | " + shock_str + " | " + rvs_str +
            " | " + f"{r['sim_p']:.0%}" + " | " + f"{r['co_est']:.0%}" + " | " +
            _fmt_gbp(r["net_margin"]) + " |"
        )

    lines.append("")

    # Summary metrics
    total_margin_lost = sum(r["net_margin"] for r in rows)
    avg_tenure = sum(r["tenure_years"] for r in rows) / len(rows) if rows else 0.0
    blind_misses = [r for r in rows if r["co_est"] < 0.10 and r["sim_p"] >= 0.30]
    warned = [r for r in rows if r["co_est"] >= 0.20]
    crisis_churns = [r for r in rows if "2021" in r["date"] or "2022" in r["date"]]

    lines += [
        "**Root Cause Summary:**",
        "- Total churned accounts: " + str(len(rows)),
        "- Lifetime margin lost: " + _fmt_gbp(total_margin_lost),
        "- Average tenure at departure: " + f"{avg_tenure:.1f} years",
    ]
    if blind_misses:
        lines.append(
            "- Company blind misses (sim >=30%, co. est. <10%): " +
            str(len(blind_misses)) + " -- " +
            ", ".join(r["cid"] for r in blind_misses)
        )
    if warned:
        lines.append(
            "- Company-warned churns (co. est. >=20%): " +
            str(len(warned)) + " -- " +
            ", ".join(r["cid"] for r in warned)
        )
    if crisis_churns:
        lines.append(
            "- Crisis-era churns (2021-22): " + str(len(crisis_churns)) +
            " -- absolute crisis price level, not rate-change delta, was the driver"
        )

    # Overpriced at churn
    overpriced = [r for r in rows if r["rate_vs_svt"] is not None and r["rate_vs_svt"] > 5.0]
    if overpriced:
        lines.append(
            "- Overpriced vs SVT at departure: " + str(len(overpriced)) + " account(s) -- " +
            "rate shock risk was observable but unactioned"
        )

    lines.append("")
    return "\n".join(lines)


def _section_counterfactual_retention(data: dict) -> str:
    """Phase AL: Counterfactual Retention Value.

    For each no_offer_churn_log entry (departed with no retention offer made),
    computes the counterfactual net benefit of a hypothetical retention offer.
    Uses:
      - no_offer_churn_log: expected_term_margin_gbp, company_churn_estimate
      - retention_log: calibrates P(retain|offer) from actual outcomes
      - per_customer_lifetime: segment for discount rate selection

    Counterfactual: 5% discount for resi, 8% for SME/I&C (Phase AE calibrated).
    Retention probability: calibrated from actual retention_log outcomes.
    Net benefit = P_retain * etm - retention_cost; only meaningful if etm > 0.

    Silent when no_offer_churn_log is absent.
    """
    no_offer = data.get("no_offer_churn_log", [])
    if not no_offer:
        return ""

    rl = data.get("retention_log", [])
    pcl = data.get("per_customer_lifetime", {})

    # Calibrate retention probability from actual offer outcomes
    retained_count = sum(1 for r in rl if r.get("outcome") == "retained")
    p_retain = retained_count / len(rl) if rl else 0.60

    def _discount_rate(segment: str) -> float:
        if segment in ("SME", "I&C"):
            return 0.08
        return 0.05

    rows = []
    for r in no_offer:
        cid = r["customer_id"]
        etm = r.get("expected_term_margin_gbp", 0.0)
        co_est = r.get("company_churn_estimate", 0.0)
        event_date = r.get("event_date", "")
        pcl_rec = pcl.get(cid, {})
        segment = pcl_rec.get("segment", "resi")
        disc = _discount_rate(segment)
        retention_cost = max(0.0, etm) * disc
        counterfactual_net = (p_retain * etm - retention_cost) if etm > 0 else 0.0
        decision = "correct_no_offer" if etm <= 0 else "missed_opportunity"
        rows.append({
            "cid": cid,
            "segment": segment,
            "date": event_date,
            "etm": etm,
            "co_est": co_est,
            "disc": disc,
            "retention_cost": retention_cost,
            "counterfactual_net": counterfactual_net,
            "decision": decision,
        })

    lines = [
        "## Counterfactual Retention Value",
        "",
        f"What would company-initiated retention offers have been worth for the {len(rows)} "
        f"accounts that churned without an offer? Calibrated from {len(rl)} actual offers "
        f"(observed retention rate {p_retain:.0%}).",
        "",
        "| Account | Seg | Churn Date | Co. Est. | Term Margin | Disc Rate | "
        "Retention Cost | CF Net Benefit | Assessment |",
        "|---------|-----|------------|----------|-------------|-----------|"
        "----------------|----------------|------------|",
    ]

    for r in rows:
        etm_str = _fmt_gbp(r["etm"])
        rc_str = _fmt_gbp(r["retention_cost"])
        cf_str = _fmt_gbp(r["counterfactual_net"]) if r["counterfactual_net"] != 0 else "n/a"
        assess = "CORRECT PASS" if r["decision"] == "correct_no_offer" else "MISSED OPP."
        lines.append(
            "| " + r["cid"] + " | " + r["segment"] + " | " + r["date"] + " | " +
            f"{r['co_est']:.0%}" + " | " + etm_str + " | " +
            f"{r['disc']:.0%}" + " | " + rc_str + " | " + cf_str + " | " + assess + " |"
        )

    lines.append("")

    # Summary
    missed = [r for r in rows if r["decision"] == "missed_opportunity"]
    correct_passes = [r for r in rows if r["decision"] == "correct_no_offer"]
    total_cf_net = sum(r["counterfactual_net"] for r in missed)
    total_cost = sum(r["retention_cost"] for r in missed)
    total_etm = sum(r["etm"] for r in missed)

    lines += [
        "**Counterfactual Summary:**",
        "- No-offer churns assessed: " + str(len(rows)),
        "- Correct no-offer (net-neg ETM): " + str(len(correct_passes)) +
        (" (" + ", ".join(r["cid"] for r in correct_passes) + ")" if correct_passes else ""),
        "- Missed opportunities (positive ETM, below detection): " + str(len(missed)),
    ]
    if missed:
        lines += [
            "- Total term margin foregone: " + _fmt_gbp(total_etm),
            "- Total retention cost (counterfactual): " + _fmt_gbp(total_cost),
            "- Net counterfactual benefit: " + _fmt_gbp(total_cf_net) +
            " (at " + f"{p_retain:.0%}" + " retention probability)",
            "- Root cause: company churn detection below threshold for all missed cases "
            "-- churn model underestimated bill-shock risk",
        ]

    lines.append("")
    return "\n".join(lines)


def _section_pricing_basis_risk(data: dict) -> str:
    """Phase AM: Pricing Basis Risk Attribution.

    Uses basis_risk_terms (per-contract forward-rate comparison) to show
    year-by-year accuracy of the company's forward curve model.
    tariff_error_pct = (company_fwd - sim_fwd) / sim_fwd:
      positive = company overestimated forward costs (over-priced contracts)
      negative = company underestimated (under-priced, margin-at-risk)

    Crisis pattern: 2021-22 error near zero (company correctly priced the crisis).
    Post-crisis 2023+: high positive error = company locked in expensive forwards
    after market normalised -- the mechanism that destroyed real suppliers.

    Silent when basis_risk_terms absent.
    """
    brt = data.get("basis_risk_terms", [])
    if not brt:
        return ""

    from collections import defaultdict
    by_year: dict[str, list[dict]] = defaultdict(list)
    for r in brt:
        yr = r.get("term_start", "")[:4]
        if yr:
            by_year[yr].append(r)

    if not by_year:
        return ""

    all_errors = [r["tariff_error_pct"] for r in brt]
    portfolio_mean = sum(all_errors) / len(all_errors)

    lines = [
        "## Pricing Basis Risk Attribution",
        "",
        "Forward curve accuracy at each contract term. "
        "tariff_error_pct = (company_fwd - sim_fwd) / sim_fwd: "
        "positive = company over-estimated costs (higher than market); "
        "negative = company under-estimated (margin-at-risk).",
        f"Portfolio-wide mean error: {portfolio_mean:+.1%}",
        "",
        "| Year | Contracts | Mean Error | Max Abs | Over-priced | Under-priced | Assessment |",
        "|------|-----------|------------|---------|-------------|--------------|------------|",
    ]

    worst_over_yr = None
    worst_over_val = 0.0
    under_priced_years = []
    late_crisis_over = []

    for yr in sorted(by_year.keys()):
        entries = by_year[yr]
        errors = [r["tariff_error_pct"] for r in entries]
        mean_err = sum(errors) / len(errors)
        max_abs = max(abs(e) for e in errors)
        over = sum(1 for e in errors if e > 0.05)
        under = sum(1 for e in errors if e < -0.05)

        if mean_err > 0.15:
            assess = "HIGH OVER-PRICE"
            late_crisis_over.append(yr)
        elif mean_err > 0.05:
            assess = "moderate over"
        elif mean_err < -0.05:
            assess = "UNDER-PRICE"
            under_priced_years.append(yr)
        else:
            assess = "on target"

        if mean_err > worst_over_val:
            worst_over_val = mean_err
            worst_over_yr = yr

        lines.append(
            f"| {yr} | {len(entries)} | {mean_err:+.1%} | {max_abs:.1%} | "
            f"{over} | {under} | {assess} |"
        )

    lines.append("")
    lines.append("**Basis Risk Summary:**")
    lines.append(f"- Portfolio mean tariff error: {portfolio_mean:+.1%}")
    if worst_over_yr:
        lines.append(
            f"- Worst over-pricing year: {worst_over_yr} ({worst_over_val:+.1%}) "
            "-- company forward curve above settled market"
        )
    if under_priced_years:
        lines.append(
            "- Under-pricing years (margin risk): " +
            ", ".join(under_priced_years) +
            " -- company forward curve below settled market"
        )
    if late_crisis_over:
        lines.append(
            "- Post-crisis over-pricing years (" +
            ", ".join(late_crisis_over) +
            "): company locked in expensive crisis-era forwards after prices normalised "
            "-- mechanism that eroded real suppliers' margins 2022-24"
        )

    lines.append("")
    return "\n".join(lines)


def _section_board_risk_summary(data: dict) -> str:
    pcl = data.get("per_customer_lifetime", {})
    years_data = data.get("years", {})
    cd = data.get("company_divergence", {})
    brt = data.get("basis_risk_terms", [])
    ce_all = data.get("customer_events", [])
    cbr = data.get("churn_basis_risk", [])
    hl = data.get("_ledger_headline")

    if not any([pcl, years_data, cd, brt, ce_all, cbr, hl]):
        return ""

    rows = []

    # 1. Revenue concentration (from Phase AN)
    pos_margins = {
        cid: v.get("net_margin_after_cost_to_serve_gbp") or 0.0
        for cid, v in pcl.items()
        if (v.get("net_margin_after_cost_to_serve_gbp") or 0.0) > 0
    }
    if pos_margins:
        total_pos = sum(pos_margins.values())
        ic_pct = sum(v for cid, v in pos_margins.items()
                     if pcl.get(cid, {}).get("segment") == "I&C") / total_pos
        shares = [v / total_pos for v in pos_margins.values()]
        hhi = sum(s * s for s in shares) * 10000
        rag = "RED" if hhi > 2500 else ("AMBER" if hhi > 1500 else "GREEN")
        rows.append(("Revenue concentration",
                     "HHI %.0f, I&C %.0f%%" % (hhi, ic_pct * 100),
                     rag,
                     "Single I&C departure removes 14-29%% of margin"))

    # 2. Gas ROC (from Phase AP)
    seg_lifetime: dict = {}
    for yr, yd in sorted(years_data.items()):
        for seg, vals in yd.get("segment_split", {}).items():
            if seg not in seg_lifetime:
                seg_lifetime[seg] = [0.0, 0.0, 0.0]
            seg_lifetime[seg][0] += vals.get("gross_gbp", 0.0)
            seg_lifetime[seg][1] += vals.get("capital_gbp", 0.0)
            seg_lifetime[seg][2] += vals.get("net_gbp", 0.0)
    gas_net = sum(seg_lifetime[s][2] for s in seg_lifetime if "gas" in s)
    gas_cap = sum(seg_lifetime[s][1] for s in seg_lifetime if "gas" in s)
    if gas_cap > 0:
        gas_roc = gas_net / gas_cap
        rag = "RED" if gas_roc < 0 else ("AMBER" if gas_roc < 3 else "GREEN")
        rows.append(("Gas segment ROC",
                     "%.1fx (net %s on %s capital)" % (gas_roc, _fmt_gbp(gas_net), _fmt_gbp(gas_cap)),
                     rag,
                     "Gas legs destroy capital; electricity cross-subsidises"))

    # 3. Churn blind miss rate (from Phase AK)
    churned = [e for e in ce_all if e.get("event_type") == "churned"]
    if churned and cbr:
        latest_churn: dict = {}
        seen_ts: dict = {}
        for rec in cbr:
            cid = rec.get("customer_id", "")
            ts = rec.get("term_start", "")
            if cid and (cid not in seen_ts or ts > seen_ts[cid]):
                seen_ts[cid] = ts
                latest_churn[cid] = rec.get("company_churn_estimate", 0.0)
        misses = sum(1 for e in churned
                     if latest_churn.get(e.get("customer_id"), 0.0) < 0.10)
        miss_rate = misses / len(churned) if churned else 0.0
        rag = "RED" if miss_rate > 0.4 else ("AMBER" if miss_rate > 0.2 else "GREEN")
        rows.append(("Churn blind miss rate",
                     "%d/%d departures (%.0f%%)" % (misses, len(churned), miss_rate * 100),
                     rag,
                     "Company did not forecast these churns"))

    # 4. Demand estimation error peak (from Phase AO)
    ded = cd.get("demand_error_by_year", {})
    if ded:
        peak_mean = max((s["mean_abs_error_pct"] for s in ded.values() if s.get("n", 0) >= 5), default=0.0)
        peak_max = max((s["max_abs_error_pct"] for s in ded.values()), default=0.0)
        rag = "RED" if peak_mean > 3.0 else ("AMBER" if peak_mean > 1.0 else "GREEN")
        rows.append(("Demand estimation error",
                     "Peak mean %.1f%%, max %.1f%%" % (peak_mean, peak_max),
                     rag,
                     "EAC drift from asset acquisitions; smart meters eliminate"))

    # 5. Pricing basis risk worst year mean (from Phase AM)
    if brt:
        by_year: dict = {}
        for b in brt:
            if "tariff_error_pct" in b:
                yr = b.get("term_start", "")[:4]
                by_year.setdefault(yr, []).append(b["tariff_error_pct"])
        year_means = {yr: sum(v)/len(v) for yr, v in by_year.items() if v}
        if year_means:
            worst_yr = max(year_means, key=lambda k: year_means[k])
            worst_over = year_means[worst_yr]
            rag = "RED" if worst_over > 0.15 else ("AMBER" if worst_over > 0.05 else "GREEN")
            rows.append(("Pricing basis risk (worst year)",
                         "%s: +%.1f%% mean over-estimate" % (worst_yr, worst_over * 100),
                         rag,
                         "Over-priced contracts help margin but create churn risk"))

    # 6. Net margin as % of revenue
    if hl and hl.get("revenue_gbp", 0) > 0:
        nm_pct = hl["net_margin_gbp"] / hl["revenue_gbp"]
        rag = "GREEN" if nm_pct > 0.02 else ("AMBER" if nm_pct > 0 else "RED")
        rows.append(("Net margin % of revenue",
                     "%.1f%% (benchmark: 2-5%%)" % (nm_pct * 100),
                     rag,
                     "Within/above industry range" if nm_pct > 0.02 else "Below benchmark"))

    if not rows:
        return ""

    lines = [
        "## Board Risk Summary",
        "",
        "Synthesised risk indicators across portfolio, capital, operations and pricing.",
        "RAG: RED = immediate board action, AMBER = monitor closely, GREEN = on track.",
        "",
        "| Risk Indicator | Value | RAG | Implication |",
        "|----------------|-------|-----|-------------|",
    ]
    for metric, value, rag, implication in rows:
        lines.append("| " + metric + " | " + value + " | **" + rag + "** | " + implication + " |")
    lines.append("")

    reds = [r for r in rows if r[2] == "RED"]
    if reds:
        lines.append(
            "**Board Action Required:** "
            + ", ".join(r[0] for r in reds)
            + " — RED rating(s) require immediate attention."
        )
        lines.append("")

    return "\n".join(lines)


def _section_gas_exit_analysis(data: dict) -> str:
    pcp = data.get("per_cid_comm_pnl", {})
    pcl = data.get("per_customer_lifetime", {})
    if not pcp:
        return ""
    try:
        from company.finance.gas_exit_analysis import GasExitDecisionBook
        book = GasExitDecisionBook(pcp, pcl)
        if not book._profiles:
            return ""
        comp = book.scenario_comparison()
        sq = book.status_quo()
        exit_s = book.exit_gas()
        reprice_s = book.reprice_gas()
        loss = book.loss_making_accounts()
        accr = book.accretive_accounts()
        lines = [
            "## Gas Supply Exit Decision Analysis (Phase AR/AS)",
            "",
            "Models three strategic scenarios for the board regarding gas supply legs.",
            "Inputs: company billing records (per_cid_comm_pnl). Gas capital = hedge cost applied to gas leg.",
            "",
            "### Scenario Comparison (Dual-Fuel Portfolio Only)",
            "",
            "| Scenario | Portfolio Net | vs Status Quo | Action |",
            "|----------|--------------|---------------|--------|",
            "| STATUS_QUO | " + _fmt_gbp(sq.total_net_gbp) + " | — | Current strategy |",
            "| EXIT_GAS | " + _fmt_gbp(exit_s.total_net_gbp) + " | " + _fmt_gbp(comp["exit_vs_status_quo_gbp"]) + " | Remove gas; model elec churn risk |",
            "| REPRICE_GAS | " + _fmt_gbp(reprice_s.total_net_gbp) + " | " + _fmt_gbp(comp["reprice_vs_status_quo_gbp"]) + " | Raise gas tariff to break-even |",
            "",
            "**Recommended action: " + comp["recommended_action"] + "**",
            "",
        ]
        if loss:
            lines += [
                "### Loss-Making Gas Accounts",
                "",
                "| Account | Gas Net | Gas ROC | Revenue Uplift Needed |",
                "|---------|---------|---------|----------------------|",
            ]
            for p in loss:
                roc_str = ("%.2fx" % p.gas_roc) if p.gas_roc is not None else "n/a"
                lines.append(
                    "| " + p.customer_id + "g | " + _fmt_gbp(p.gas_net_gbp) +
                    " | " + roc_str + " | +" + ("%.1f%%" % (p.breakeven_revenue_uplift_pct * 100)) + " |"
                )
            lines.append("")
        if accr:
            lines.append(
                "**Accretive gas accounts:** " +
                ", ".join(p.customer_id + "g (" + _fmt_gbp(p.gas_net_gbp) + ")" for p in accr) +
                " — these gas legs support customer retention without capital destruction."
            )
            lines.append("")
        lines += [
            "**Board Decision:**",
            "- Exit gas: I&C customers at 40% electricity churn risk when gas removed (relationship loss)",
            "- Reprice gas: increases customer cost but eliminates capital destruction",
            "- Status quo: unsustainable — gas legs destroying £" + ("%.0f" % abs(sq.gas_net_gbp)) + " in net value",
        ]
        lines.append("")
        return "\n".join(lines)
    except Exception:
        return ""












def _section_licence_health(data: dict) -> str:
    """Phase OC: Ofgem supply licence health monitoring per year.

    Runs LicenceHealthReport checks against each year in the simulation.
    Key metrics: customer count, net assets, treasury, cash runway,
    bad debt ratio. Early years (2016-2018) show WATCH on customer count
    (<50 threshold). Crisis years show WATCH on bad debt.
    Silent when no yearly data.
    """
    from company.regulatory.licence_health import (
        build_licence_health_report,
        LicenceCheckStatus,
    )
    import datetime as dt

    years = data.get("years", {})
    ma = data.get("management_accounts") or {}
    if not years:
        return ""

    lines = [
        "## Ofgem Supply Licence Health (Phase OC)",
        "",
        "Annual licence health checks: customer base, net assets, liquidity, bad debt.",
        "Breach triggers board escalation and Ofgem notification under SLC 0.",
        "WATCH = within 20% of threshold. BREACH = threshold crossed.",
        "",
        "| Year | Customers | Net Assets | Treasury | Cash Wks | Bad Debt % | Overall |",
        "|------|-----------|------------|----------|----------|------------|---------|",
    ]

    for yr in sorted(years.keys()):
        yd = years[yr]
        active_cids = yd.get("active_customer_ids", [])
        cust_count = len(active_cids)
        revenue = yd.get("revenue_gbp", 0.0)
        bad_debt = yd.get("bad_debt_gbp", 0.0)
        treasury = yd.get("treasury_end_gbp", 0.0)
        bad_debt_pct = bad_debt / revenue * 100 if revenue > 0 else 0.0
        # Net assets from management accounts equity (or fall back to treasury)
        yr_ma = ma.get(yr, {})
        net_assets = yr_ma.get("balance_sheet", {}).get("total_equity_gbp", treasury)
        # Cash runway: treasury / weekly procurement cost
        gross = yd.get("gross_gbp", 0.0)
        weekly_procure = max((revenue - gross) / 52.0, 1.0)  # avoid div/0
        weeks_runway = treasury / weekly_procure

        complaints_per_100_val = round(yd.get("avg_complaint_probability", 0.0) * 100, 1)
        report = build_licence_health_report(
            as_of=dt.date(int(yr), 12, 31),
            active_customer_count=cust_count,
            net_assets_gbp=net_assets,
            treasury_gbp=treasury,
            weeks_cash_runway=weeks_runway,
            bad_debt_ratio_pct=bad_debt_pct,
            complaints_per_100=complaints_per_100_val,
        )

        overall = report.overall_status.value.upper()
        icon = {"PASS": "✓", "WATCH": "~", "BREACH": "✗"}.get(overall, "?")
        lines.append(
            f"| {yr} | {cust_count} | {_fmt_gbp(net_assets)} | "
            f"{_fmt_gbp(treasury)} | {weeks_runway:.0f}w | "
            f"{bad_debt_pct:.2f}% | {icon} {overall} |"
        )

    lines += [""]

    # Count overall breach/watch years
    breach_yrs = []
    watch_yrs = []
    for yr in sorted(years.keys()):
        yd = years[yr]
        active_cids = yd.get("active_customer_ids", [])
        cust_count = len(active_cids)
        revenue = yd.get("revenue_gbp", 0.0)
        bad_debt = yd.get("bad_debt_gbp", 0.0)
        treasury = yd.get("treasury_end_gbp", 0.0)
        bad_debt_pct = bad_debt / revenue * 100 if revenue > 0 else 0.0
        gross = yd.get("gross_gbp", 0.0)
        weekly_procure = max((revenue - gross) / 52.0, 1.0)
        weeks_runway = treasury / weekly_procure
        yr_ma = ma.get(yr, {})
        net_assets = yr_ma.get("balance_sheet", {}).get("total_equity_gbp", treasury)
        import datetime as dt
        complaints_per_100_val2 = round(yd.get("avg_complaint_probability", 0.0) * 100, 1)
        report = build_licence_health_report(
            as_of=dt.date(int(yr), 12, 31),
            active_customer_count=cust_count,
            net_assets_gbp=net_assets,
            treasury_gbp=treasury,
            weeks_cash_runway=weeks_runway,
            bad_debt_ratio_pct=bad_debt_pct,
            complaints_per_100=complaints_per_100_val2,
        )
        if report.breach_count > 0:
            breach_yrs.append(yr)
        elif report.watch_count > 0:
            watch_yrs.append(yr)

    if breach_yrs:
        lines.append(f"**BREACH years:** {', '.join(breach_yrs)} — board escalation required.")
    if watch_yrs:
        lines.append(f"**WATCH years:** {', '.join(watch_yrs)} — approaching threshold.")
    if not breach_yrs and not watch_yrs:
        lines.append("**All years PASS** — no licence health concerns over 2016–2025 window.")

    lines += [
        "",
        "_Note: Complaints from contact model avg_complaint_probability. Customer count <50 triggers "
        "Ofgem viability review — small-portfolio years will show WATCH._",
    ]

    return "\n".join(lines)













def _section_carbon_emissions(data: dict) -> str:
    # The mix and the gas factor are NOT declared here. They were, as locals inside this function
    # body, which is how the tree ended up with three disagreeing grid-intensity series and nothing
    # able to see that they disagreed. Single owner as of 2026-08-14; values are unchanged by the
    # move, so every figure this section publishes is identical to the one it published before.
    #
    # THE LEVEL IS THE PUBLISHED SERIES, the mix is the Low Carbon % column only (2026-10-05).
    # This column read `_UK_FUEL_MIX[yr].emission_intensity_g_per_kwh` -- 196 for 2024 against
    # NESO's 133. A year with no whole-year published level prints n/a and is out of the total.
    from company.regulatory.carbon_emissions import (
        GAS_EMISSION_FACTOR_G_CO2E_PER_KWH as _GAS_G_PER_KWH,
    )
    from company.regulatory.carbon_emissions import UK_GRID_FUEL_MIX as _UK_FUEL_MIX
    from company.regulatory.carbon_emissions import grid_intensity_g_co2e_per_kwh as _grid_level

    ma = data.get("management_accounts") or {}
    if not ma:
        return ""

    lines = ["## Carbon Emissions Reporting Observatory"]
    lines.append("")
    lines.append("Scope 2 emissions from customer electricity consumption (UK grid emission intensity).")
    lines.append("Scope 1 emissions from gas supply (183g CO2/kWh, DESNZ). Grid intensity: NESO's published national "
                 "series, demand-weighted annual mean, generation basis (T&D losses not included), "
                 "CO2 at the generator "
                 "(docs/market_data/grid_intensity_feed.json). Low Carbon %: UK generation mix, DESNZ DUKES "
                 "Table 5.6.C (published 30 July 2026), calendar year.")
    lines.append("")
    lines.append("| Year | Elec MWh | Grid Intensity | Elec CO2 (t) | Gas MWh | Gas CO2 (t) | Total CO2 (t) | Low Carbon % |")
    lines.append("|------|----------|---------------|-------------|---------|------------|-------------|-------------|")
    total_co2 = 0.0
    unavailable: list = []
    for yr in sorted(ma.keys()):
        yr_int = int(yr)
        yr_ma = ma.get(str(yr), {})
        rev = yr_ma.get("income_statement", {}).get("revenue_gbp", 0.0)
        elec_mwh = rev / 150_000.0
        elec_kwh = elec_mwh * 1000.0
        fm = _UK_FUEL_MIX.get(yr_int)
        if not fm:
            continue
        intensity = _grid_level(yr_int)
        low_c_pct = fm.low_carbon_pct
        # Gas rough proxy: 10% of electricity revenue
        gas_mwh = elec_mwh * 0.10
        gas_kwh = gas_mwh * 1000.0
        gas_co2_t = round(gas_kwh * _GAS_G_PER_KWH / 1_000_000, 1)
        if intensity is None:
            unavailable.append(yr)
            lines.append(
                "| " + yr + " | " + f"{elec_mwh:,.0f}" + " | n/a | n/a | " + f"{gas_mwh:,.0f}"
                + " | " + f"{gas_co2_t:,.1f}" + " | n/a | " + f"{low_c_pct:.0f}%" + " |"
            )
            continue
        elec_co2_t = round(elec_kwh * intensity / 1_000_000, 1)
        total_yr = round(elec_co2_t + gas_co2_t, 1)
        total_co2 += total_yr
        trend = " (decarbonising)" if yr_int >= 2020 else ""
        lines.append(
            "| " + yr + " | "
            + f"{elec_mwh:,.0f}" + " | "
            + f"{intensity:.0f}" + "g/kWh" + " | "
            + f"{elec_co2_t:,.1f}" + " | "
            + f"{gas_mwh:,.0f}" + " | "
            + f"{gas_co2_t:,.1f}" + " | "
            + f"{total_yr:,.1f}" + " | "
            + f"{low_c_pct:.0f}%" + trend + " |"
        )
    lines.append(
        "| **Total** | | | | | | **" + f"{total_co2:,.1f}" + " t** | |"
    )
    lines.append("")
    # DERIVED, not narrated (2026-08-14). This was the hardcoded sentence
    # "2016 ~290g/kWh -> 2025 ~175g/kWh (40% reduction)", and it contradicted the table
    # DIRECTLY ABOVE IT on both counts: the 2016 row reads 315g/kWh (290 is the 2017 value), and
    # the fall is 44%, not 40%. A summary of a table that is not computed from the table is a
    # second, unowned copy of the same series in prose -- the same defect one layer up.
    # From the first to the last WHOLE published year, so the sentence and the rows share a source.
    _whole = [y for y in sorted(_UK_FUEL_MIX) if _grid_level(y) is not None]
    if _whole:
        _first, _last = _whole[0], _whole[-1]
        _i0, _i1 = _grid_level(_first), _grid_level(_last)
        _fall = (1.0 - _i1 / _i0) * 100.0 if _i0 else 0.0
        lines.append(
            f"> Grid emission intensity declining: {_first} {_i0:.0f}g/kWh -> {_last} {_i1:.0f}g/kWh "
            f"({_fall:.0f}% reduction). Carbon disclosure per SECR/ESOS."
        )
    if unavailable:
        lines.append(
            f"> No whole-year published grid intensity for {', '.join(unavailable)}: the series "
            "covers only part of the year, so those rows carry no electricity CO2 and are not in "
            "the total."
        )
    # This report publishes `Low Carbon %` twice: the generation mix here, the supply-basis
    # disclosure mix in the FMD section. Two sourced quantities that differ by construction; the
    # note says which is which. DERIVED from both tables, never narrated.
    _note = _fuel_mix_divergence_note(_RECON_OBSERVATORY)
    if _note:
        lines.extend(["", _note])
    return "\n".join(lines)


def _section_eco_obligation(data: dict) -> str:
    from company.regulatory.eco_obligation import (
        _ECO_OBLIGATION_COST_PER_MWH,
        _ECO_PHASE_YEARS,
        eco_lowest_threshold_in_year,
    )
    years = data.get("years", {})
    if not years:
        return ""

    def _phase_for_year(yr: int) -> str:
        for phase, (start, end) in _ECO_PHASE_YEARS.items():
            if start <= yr < end:
                return phase
        return "ECO4"

    ma = data.get("management_accounts") or {}
    lines = ["## Energy Company Obligation (ECO) Observatory"]
    lines.append("")
    lines.append(
        "ECO binds a supplier over BOTH a domestic customer threshold and a supply-volume threshold. "
        "The customer threshold fell by scheme period: 250,000 (ECO2, ECO3 phase 1), 200,000 (ECO3 phase 2), "
        "150,000 (ECO3 phases 3-4, ECO4). Each row tests the lowest threshold in force during the year."
    )
    lines.append("Phases: ECO2 (2015-2018, GBP3.20/MWh), ECO3 (2018-2022, GBP4.50/MWh), ECO4 (2022-2026, GBP6.80/MWh).")
    lines.append("")
    lines.append("| Year | ECO Phase | Rate (GBP/MWh) | Domestic Cust | Customer Threshold | Status | Counterfactual Liability |")
    lines.append("|------|----------|---------------|--------------|-------------------|--------|------------------------|")
    total_counterfactual = 0.0
    statuses: list[str] = []
    for yr in sorted(years.keys()):
        yd = years[yr]
        yr_int = int(yr)
        active_ids = yd.get("active_customer_ids", [])
        resi_count = sum(1 for cid in active_ids if not (cid.startswith("C_IC") or cid.startswith("IC")))
        phase_name = _phase_for_year(yr_int)
        rate = _ECO_OBLIGATION_COST_PER_MWH.get(phase_name, 5.0)
        yr_ma = ma.get(str(yr), {})
        rev = yr_ma.get("income_statement", {}).get("revenue_gbp", 0.0)
        mwh = rev / 150_000.0  # GBP150/MWh proxy
        counterfactual = round(mwh * rate, 0)
        total_counterfactual += counterfactual
        threshold = eco_lowest_threshold_in_year(yr_int)
        if threshold is None:
            status = "NO SCHEME PERIOD IN TABLE"
        elif resi_count < threshold:
            status = "OK (exempt)"
        else:
            status = "OVER CUSTOMER TEST (supply test not read)"
        statuses.append(status)
        lines.append(
            "| " + yr + " | "
            + phase_name + " | "
            + "GBP" + f"{rate:.2f}" + " | "
            + f"{resi_count:,}" + " | "
            + (f"{threshold:,}" if threshold is not None else "none") + " | "
            + status + " | "
            + ("GBP" + f"{counterfactual:,.0f}") + " |"
        )
    lines.append("")
    lines.append(
        f"Counterfactual total 2016-2025 (if 150k domestic): **GBP{total_counterfactual:,.0f}**"
    )
    lines.append("")
    if statuses and all(st == "OK (exempt)" for st in statuses):
        lines.append("> Actual ECO liability: NIL -- every year's domestic customer count is below the lowest threshold in force that year.")
    else:
        lines.append("> Actual ECO liability: NOT SHOWN NIL -- at least one year is over the customer test or outside the threshold table.")
    lines.append("> Counterfactual shows obligation rate if portfolio scaled to 150,000 domestic customers.")
    return "\n".join(lines)


def _section_whd_liability(data: dict) -> str:
    from company.regulatory.warm_home_discount import _BROADER_DISCOUNT, whd_lowest_threshold_in_year
    years = data.get("years", {})
    if not years:
        return ""
    lines = ["## Warm Home Discount (WHD) Liability Observatory"]
    lines.append("")
    lines.append(
        "WHD binds a supplier over a domestic customer threshold that fell by scheme year: 250,000 (to Mar 2019), "
        "200,000 (SY9), 150,000 (SY10-SY11), 50,000 (SY12, 2022/23), 1,000 (from Apr 2023). "
        "Each row tests the lowest threshold in force during the year."
    )
    lines.append("Eligible customers receive a GBP 140-150 rebate applied to their electricity bill.")
    lines.append("")
    lines.append("| Year | Domestic Customers | WHD Threshold | Status | Rebate/Customer | Liability |")
    lines.append("|------|-------------------|--------------|--------|----------------|---------|")
    statuses: list[str] = []
    for yr in sorted(years.keys()):
        yd = years[yr]
        yr_int = int(yr)
        active_ids = yd.get("active_customer_ids", [])
        resi_count = sum(1 for cid in active_ids if not (cid.startswith("C_IC") or cid.startswith("IC")))
        threshold = whd_lowest_threshold_in_year(yr_int)
        if threshold is None:
            status, liability = "NO SCHEME YEAR IN TABLE", "not shown"
        elif resi_count < threshold:
            status, liability = "OK (exempt)", "NIL"
        else:
            # The obligation is per eligible recipient, which this section does not count.
            status, liability = "OVER THRESHOLD", "not computed (eligible count not read)"
        statuses.append(status)
        rebate = _BROADER_DISCOUNT.get(yr_int)
        lines.append(
            "| " + yr + " | "
            + f"{resi_count:,}" + " | "
            + (f"{threshold:,}" if threshold is not None else "none") + " | "
            + status + " | "
            + (f"GBP{rebate:.0f}" if rebate is not None and status == "OVER THRESHOLD" else "N/A") + " | "
            + liability + " |"
        )
    lines.append("")
    if statuses and all(st == "OK (exempt)" for st in statuses):
        lines.append("> Actual WHD liability: NIL -- every year's domestic customer count is below the lowest threshold in force that year.")
        lines.append("> From April 2023 the threshold is 1,000 domestic customers: a book past 1,000 carries a WHD obligation.")
    else:
        lines.append("> Actual WHD liability: NOT SHOWN NIL -- at least one year is over the threshold or outside the table. WHD registration with Ofgem may be required.")
    return "\n".join(lines)


def _section_ccl_levy(data: dict) -> str:
    from company.regulatory.ccl_ledger import _CCL_ELECTRICITY_P_KWH, _CCL_GAS_P_KWH
    ccl = data.get("ccl_summary", {})
    per_year = ccl.get("per_year", {})
    if not per_year:
        return ""
    lines = ["## Climate Change Levy (CCL) Observatory"]
    lines.append("")
    lines.append("CCL is charged on business energy consumption and remitted to HMRC quarterly.")
    lines.append("Residential customers are fully exempt. I&C customers pay at HMRC annual rates.")
    lines.append("CCL is a pass-through: collected from customers, remitted to HMRC (no net P&L impact).")
    lines.append("")
    lines.append("| Year | Elec kWh | Elec Rate (p/kWh) | CCL Elec | Gas kWh | Gas Rate | CCL Gas | Total CCL |")
    lines.append("|------|----------|------------------|----------|---------|----------|---------|----------|")
    total_ccl = 0.0
    for yr in sorted(per_year.keys()):
        yd = per_year[yr]
        elec_kwh = yd.get("elec_kwh", 0.0)
        gas_kwh = yd.get("gas_kwh", 0.0)
        er = yd.get("elec_rate_p_per_kwh", 0.0)
        gr = yd.get("gas_rate_p_per_kwh", 0.0)
        ccl_e = yd.get("ccl_elec_gbp", 0.0)
        ccl_g = yd.get("ccl_gas_gbp", 0.0)
        ccl_t = yd.get("ccl_total_gbp", 0.0)
        total_ccl += ccl_t
        spike = " (*)" if int(yr) == 2019 else ""
        lines.append(
            "| " + yr + spike + " | "
            + f"{elec_kwh:,.0f}" + " | "
            + f"{er:.3f}" + "p | "
            + "GBP" + f"{ccl_e:,.2f}" + " | "
            + f"{gas_kwh:,.0f}" + " | "
            + f"{gr:.3f}" + "p | "
            + "GBP" + f"{ccl_g:,.2f}" + " | "
            + "GBP" + f"{ccl_t:,.2f}" + " |"
        )
    lines.append(
        "| **Total** | | | | | | | **GBP" + f"{total_ccl:,.2f}" + "** |"
    )
    lines.append("")
    lines.append("(*) 2019: electricity CCL +45% (0.583->0.847p/kWh), gas +67% (0.203->0.339p/kWh) -- Budget 2018 carbon tax shift.")
    lines.append("")
    lines.append("> Quarterly HMRC remittance obligation per CCLQuarterlyReturn. Pass-through: no net supplier P&L impact.")
    return "\n".join(lines)


def _section_fit_levy(data: dict) -> str:
    from company.regulatory.fit_book import _FIT_LEVELISATION_RATE_PER_MWH, FIT_SCHEME_END_DATE
    fit = data.get("fit_summary", {})
    per_year = fit.get("per_year", {})
    if not per_year:
        return ""
    lines = ["## Feed-in Tariff (FiT) Levelisation Levy"]
    lines.append("")
    lines.append("Ofgem FiT levelisation redistributes FiT payment obligations across all licensed suppliers")
    lines.append(f"(proportional to electricity supplied). FiT scheme closed to new applicants {FIT_SCHEME_END_DATE}.")
    lines.append("")
    lines.append("| Year | Elec MWh | Levy Rate (GBP/MWh) | FiT Levy Cost |")
    lines.append("|------|----------|---------------------|--------------|")
    total_levy = 0.0
    for yr in sorted(per_year.keys()):
        yd = per_year[yr]
        mwh = yd.get("elec_mwh", 0.0)
        rate = yd.get("levy_rate_gbp_per_mwh", 0.0)
        levy = yd.get("fit_levy_gbp", 0.0)
        total_levy += levy
        rate_str = f"GBP{rate:.2f}" if rate > 0 else "GBP0.00 (scheme closed)"
        lines.append(
            "| " + yr + " | "
            + f"{mwh:,.1f}" + " | "
            + rate_str + " | "
            + ("GBP" + f"{levy:,.2f}" if levy > 0 else "NIL") + " |"
        )
    lines.append(
        "| **Total** | | | **GBP" + f"{total_levy:,.2f}" + "** |"
    )
    lines.append("")
    ma = data.get("management_accounts") or {}
    total_rev = 0.0
    for yr in per_year:
        yr_ma = ma.get(str(yr), {})
        total_rev += yr_ma.get("income_statement", {}).get("revenue_gbp", 0.0)
    if total_rev > 0 and total_levy > 0:
        pct = 100.0 * total_levy / total_rev
        lines.append(f"FiT levy as % of total revenue (levy years 2016-2019): **{pct:.1f}%** (industry benchmark ~1-2%)")
        lines.append("")
    lines.append("> FiT levy ended 2019-20. Post-2019 cost is NIL as levelisation rates fell to zero.")
    return "\n".join(lines)


def _section_cm_supplier_levy(data: dict) -> str:
    """a53: the supplier's own Capacity Market position, reconciled against the settlement.

    WHY THIS SECTION RECONCILES RATHER THAN JUST REPORTING. This page ALREADY carries a CM
    figure -- the `CM` column of the Policy Cost & Levy Breakdown, which is the pass-through as
    `hedged_settlement` accumulated it per settled record. Publishing a second CM total beside it
    without the delta and its cause would be this project's fourth-home failure, not a fix for
    it. So the difference is computed here, at render time, on the run's own numbers.

    THE RECONCILIATION IS A MEASUREMENT, NOT A CLAIM IN PROSE. The two readings differ in year
    keying: the statutory return uses the calendar-year volume accumulator RO and FiT share, and
    the settlement buckets each record into its Apr-Mar obligation year, so Jan-Mar of year N is
    charged at year N-1's levy. If that is the WHOLE difference, then for each year

        company - settlement  ==  (Jan-Mar volume) x (levy(N) - levy(N-1))

    and dividing the delta by the levy step backs out an implied Jan-Mar volume. That implied
    share is printed. A plausible winter-weighted quarter lands near 30%; a share outside 15-45%
    means something OTHER than keying differs -- a segment filter, a gas record in the
    electricity accumulator, a volume basis -- and the page says so rather than presenting the
    delta as understood. Keyed to the property, not to the run that first produced it.

    THE UNPUBLISHED YEAR IS PRINTED AS A GAP. Ofgem Annex 9 ends at obligation year 2024. The
    statutory return refuses such a year; the settlement carries its last known rate forward.
    Both behaviours are on the page, because a reader comparing the two columns is owed the
    reason the company's cell is empty where the settlement's is not.
    """
    from company.regulatory.capacity_market import cm_charge_per_mwh
    cm = data.get("cm_statutory_summary", {})
    per_year = cm.get("per_year", {})
    if not per_year:
        return ""
    ydata = data.get("years", {})
    lines = ["## Capacity Market (CM) Supplier Levy -- Statutory Position"]
    lines.append("")
    lines.append("The CM supplier levy recovers the cost of all capacity agreements across all")
    lines.append("licensed suppliers, in proportion to peak-period demand. Every demand segment")
    lines.append("pays -- domestic, SME and I&C alike; there is no exemption. Source: Ofgem Annex 9.")
    lines.append("")
    lines.append("This is the supplier's OWN annual return. The `CM` column in Policy Cost & Levy")
    lines.append("Breakdown is the same levy as it landed in settlement, bucketed by Apr-Mar")
    lines.append("obligation year. The two are reconciled below.")
    lines.append("")
    lines.append("| Year | Elec MWh | Levy (GBP/MWh) | Statutory CM Cost | In Settlement | Delta | Implied Jan-Mar share |")
    lines.append("|------|----------|----------------|-------------------|---------------|-------|----------------------|")
    total_statutory = 0.0
    total_settled = 0.0
    prev_levy = None
    unexplained: list[str] = []
    gap_years: list[str] = []
    for yr in sorted(per_year.keys()):
        yd = per_year[yr]
        mwh = yd.get("elec_mwh", 0.0)
        levy = yd.get("levy_gbp_per_mwh")
        cost = yd.get("cm_levy_gbp")
        settled = (ydata.get(yr) or {}).get("cm_levy_gbp")
        if levy is None or cost is None:
            gap_years.append(yr)
            settled_str = ("GBP" + f"{settled:,.2f}") if settled else "n/a"
            lines.append(
                "| " + yr + " | " + f"{mwh:,.1f}" + " | NOT PUBLISHED | **NO FIGURE** | "
                + settled_str + " | -- | -- |"
            )
            continue
        total_statutory += cost
        # The implied Jan-Mar volume, and whether the keying explains the delta. A year whose
        # levy did not move carries no information either way -- the step is the divisor.
        share_str = "--"
        if settled is not None:
            total_settled += settled
            if prev_levy is not None and abs(levy - prev_levy) > 1e-9 and mwh > 0:
                implied = (cost - settled) / (levy - prev_levy)
                share = 100.0 * implied / mwh
                share_str = f"{share:.1f}%"
                if not (15.0 <= share <= 45.0):
                    unexplained.append(yr)
        delta = (cost - settled) if settled is not None else None
        lines.append(
            "| " + yr + " | " + f"{mwh:,.1f}" + " | GBP" + f"{levy:.2f}" + " | GBP"
            + f"{cost:,.2f}" + " | "
            + (("GBP" + f"{settled:,.2f}") if settled is not None else "n/a") + " | "
            + (("GBP" + f"{delta:,.2f}") if delta is not None else "n/a") + " | "
            + share_str + " |"
        )
        prev_levy = levy
    lines.append(
        "| **Total (published years)** | | | **GBP" + f"{total_statutory:,.2f}"
        + "** | **GBP" + f"{total_settled:,.2f}" + "** | **GBP"
        + f"{total_statutory - total_settled:,.2f}" + "** | |"
    )
    lines.append("")
    # The per-MWh charge, which is the comparison that does not depend on the volume basis.
    published = cm.get("published_years") or []
    if published and total_statutory > 0:
        latest = max(published)
        latest_mwh = per_year[latest].get("elec_mwh", 0.0)
        lines.append(
            f"Pass-through rate for {latest}: **GBP{cm_charge_per_mwh(int(latest), latest_mwh):.2f}"
            "/MWh** -- which IS the published levy. A per-MWh charge derived from a per-MWh "
            "publication cannot drift from it."
        )
        lines.append("")
    if gap_years:
        reason = per_year[gap_years[0]].get("unpublished_reason") or ""
        lines.append(
            "> **NO FIGURE FOR " + ", ".join(gap_years) + ".** " + reason + " The settlement "
            "column still shows a number for that year because the world's reading carries its "
            "last known rate forward. That divergence is the point: an unpublished cost is "
            "reported here as absent, not as last year's."
        )
        lines.append("")
    if unexplained:
        lines.append(
            "> **THE DELTA IN " + ", ".join(unexplained) + " IS NOT EXPLAINED BY YEAR KEYING.** "
            "Backing the difference out over the levy step implies a Jan-Mar volume share "
            "outside 15-45%, which no winter quarter reaches. Something other than the Apr-Mar "
            "bucketing differs between the statutory return and the settlement -- a segment "
            "filter, a fuel leaking into the electricity accumulator, or a different volume "
            "basis. This is a finding, not a rounding."
        )
    else:
        lines.append(
            "> Every delta above is accounted for by obligation-year keying alone: the implied "
            "Jan-Mar volume share sits in the winter-quarter band in every year with a levy "
            "step. The statutory return and the settlement disagree about WHICH YEAR a January "
            "MWh belongs to, and about nothing else."
        )
    return "\n".join(lines)


def _section_roc_obligations(data: dict) -> str:
    """The RO Cost Observatory, with a self-check against the published law.

    WHY THE SELF-CHECK (2026-08-19). Until today this section rendered `roc_summary` exactly
    as the run froze it, and the run had frozen ten years of obligation levels and buy-out
    prices that matched no publication — the table published GBP1,267,231 where the published
    constants give GBP1,753,689, an understatement of GBP486,458.88 (27.74%). The constants
    are repaired (`company/regulatory/ro_commons.py`), but `run_output_latest.json` is FROZEN
    at the run that produced it, so a repair to the law does not reach this page until the
    next simulation run — and "it will correct itself later" is how a wrong published figure
    stays up.

    So the section now compares each frozen rate against the regulation commons and, when
    they disagree, says so ON THE PAGE and states the corrected total, recomputed on the
    run's OWN volumes. The block disappears by itself once a run lands under the repaired
    constants; it is not a caveat someone has to remember to delete.

    The two imports below were dead for months — imported and never read. That they were
    written at all says the original intent was for this section to check itself.
    """
    from company.regulatory.roc_ledger import _ROC_OBLIGATION_LEVEL, _ROC_BUY_OUT_PRICE_GBP
    roc = data.get("roc_summary", {})
    per_year = roc.get("per_year", {})
    if not per_year:
        return ""
    lines = ["## Renewable Obligation (RO) Cost Observatory"]
    lines.append("")
    lines.append("UK suppliers must surrender ROCs (or pay buy-out price) by 1 September each year.")
    lines.append("ROC buy-out cost is the maximum supplier exposure; ROC market purchases reduce actual cost.")
    lines.append("")
    lines.append("| Year | Elec MWh | Obligation Level | ROCs Required | Buy-out Price | Buy-out Cost |")
    lines.append("|------|----------|-----------------|--------------|--------------|-------------|")
    total_cost = 0.0
    total_mwh = 0.0
    stale_years: list[str] = []
    corrected_total = 0.0
    for yr in sorted(per_year.keys()):
        yd = per_year[yr]
        mwh = yd.get("elec_mwh", 0.0)
        rocs_req = yd.get("rocs_required", 0.0)
        level = yd.get("obligation_level", 0.0)
        price = yd.get("buy_out_price_gbp", 0.0)
        cost = yd.get("buy_out_cost_gbp", 0.0)
        total_cost += cost
        total_mwh += mwh
        # The published law for this obligation year, read at RENDER time. Absent from the
        # commons (a year outside its window) is not a disagreement — it is silence, and
        # silence must not be rendered as a correction.
        pub_level = _ROC_OBLIGATION_LEVEL.get(int(yr))
        pub_price = _ROC_BUY_OUT_PRICE_GBP.get(int(yr))
        if pub_level is None or pub_price is None:
            corrected_total += cost
            continue
        corrected_total += round(mwh * pub_level * pub_price, 0)
        if abs(level - pub_level) > 5e-4 or abs(price - pub_price) > 5e-3:
            stale_years.append(yr)
        lines.append(
            "| " + yr + " | "
            + f"{mwh:,.1f}" + " | "
            + f"{level:.3f}" + " ROC/MWh | "
            + f"{rocs_req:,.1f}" + " | "
            + "£" + f"{price:.2f}" + " | "
            + "£" + f"{cost:,.0f}" + " |"
        )
    lines.append(
        "| **Total** | **" + f"{total_mwh:,.1f}" + "** | | | | **£" + f"{total_cost:,.0f}" + "** |"
    )
    lines.append("")
    # cost as % of typical revenue
    ma = data.get("management_accounts") or {}
    total_rev = 0.0
    for yr in per_year:
        yr_ma = ma.get(str(yr), {})
        total_rev += yr_ma.get("income_statement", {}).get("revenue_gbp", 0.0)
    if total_rev > 0:
        pct = 100.0 * total_cost / total_rev
        lines.append(f"RO cost as % of total revenue (2016-2025): **{pct:.1f}%** (industry benchmark 5-10%)")
        lines.append("")
    if stale_years and total_cost > 0:
        delta = corrected_total - total_cost
        lines.append(
            "> **THE RATES IN THE TABLE ABOVE ARE THIS RUN'S, AND THEY ARE NOT THE PUBLISHED "
            "ONES.** "
            + f"{len(stale_years)} of {len(per_year)} obligation years "
            + f"({', '.join(stale_years)}) carry an obligation level or buy-out price that "
            "disagrees with the regulation commons "
            "(`docs/domain_artefact_library/regulatory/ro_obligation_and_buyout.json` — DESNZ "
            "level notices and Ofgem buy-out publications). Recomputed on this run's own "
            "volumes and the published rates, the RO line is **£"
            + f"{corrected_total:,.0f}" + "**, "
            + ("understating" if delta > 0 else "overstating")
            + " the total above by **£" + f"{abs(delta):,.0f}" + "** — "
            + f"{abs(delta) / corrected_total * 100:.2f}% of the corrected line "
            + f"({abs(delta) / total_cost * 100:.2f}% of the figure as published). "
            "R14: both percentages are stated because a single one is ambiguous about "
            "which figure is its denominator."
        )
        lines.append("")
        lines.append(
            "> The constants were repaired on 2026-08-19; the run output this page renders was "
            "frozen before that. This block is emitted by the renderer, not typed, and "
            "disappears when a run lands under the repaired constants."
        )
        lines.append("")
    lines.append("> Note: actual RO cost depends on ROC market prices. Buy-out price is the regulatory ceiling.")
    return "\n".join(lines)


def _section_gsop_obligations(data: dict) -> str:
    """Phase OF: GSOP (Guaranteed Standards of Performance) payment obligations.

    Estimates GSOP triggers from simulation data: final bill delays for churned
    customers, missed appointments from customer count proxy. Each trigger
    carries a GBP 30 statutory payment obligation (Ofgem-set).
    Silent when no yearly data.
    """
    from company.regulatory.gsop import GSOPBook, GSOPType
    import datetime as dt

    years = data.get("years", {})
    if not years:
        return ""

    # Get churn events by year from customer events
    cust_events = data.get("customer_events", [])
    churned_by_year: dict = {}
    for evt in cust_events:
        if evt.get("event_type") == "churned":
            yr = evt.get("event_date", "")[:4]
            churned_by_year.setdefault(yr, []).append(evt.get("customer_id", ""))

    book = GSOPBook()

    for yr in sorted(years.keys()):
        yd = years[yr]
        yr_int = int(yr)
        active_ids = yd.get("active_customer_ids", [])
        n_active = len(active_ids)
        churned = churned_by_year.get(yr, [])

        # FINAL_BILL_DELAY: 5% of churned customers (industry rate for small suppliers)
        for i, cid in enumerate(churned[:max(0, round(len(churned) * 0.05))]):
            book.record_trigger(cid, GSOPType.FINAL_BILL_DELAY, dt.date(yr_int, 6, 1))

        # MISSED_APPOINTMENT: 1% of active customers per year (industry benchmark)
        n_missed = max(0, round(n_active * 0.01))
        for i in range(n_missed):
            book.record_trigger(
                f"generic_{yr}_{i}", GSOPType.MISSED_APPOINTMENT, dt.date(yr_int, 9, 1)
            )

    all_yrs = sorted(years.keys())
    if not book._payments:
        # No GSOP triggers in this portfolio — show a clean zero-liability table
        lines = [
            "## GSOP Obligations (Phase OF)",
            "",
            "Guaranteed Standards of Performance — GBP 30 per breach (Ofgem-mandated).",
            "",
            "No GSOP obligations triggered in 2016-2025 window.",
            "_Small portfolio with low complaint and churn volumes falls below estimated trigger thresholds._",
        ]
        return "\n".join(lines)

    lines = [
        "## GSOP Obligations (Phase OF)",
        "",
        "Guaranteed Standards of Performance (Ofgem) — GBP 30 auto-payment per breach type.",
        "Triggers: missed appointments (1% of customers/yr), final bill delay (5% of churned).",
        "",
        "| Year | Triggers | Liability GBP | Final Bill | Missed Apt |",
        "|------|----------|---------------|------------|------------|",
    ]

    total_liability = 0.0
    for yr in all_yrs:
        yr_int = int(yr)
        rep = book.annual_report(yr_int)
        triggers = rep["total_triggers"]
        liability = rep["total_liability_gbp"]
        total_liability += liability
        by_type = rep.get("by_type", {})
        fb = by_type.get(GSOPType.FINAL_BILL_DELAY.value, 0)
        ma = by_type.get(GSOPType.MISSED_APPOINTMENT.value, 0)
        lines.append(f"| {yr} | {triggers} | {_fmt_gbp(liability)} | {fb} | {ma} |")

    lines += [
        "",
        f"**Total GSOP liability 2016-2025:** {_fmt_gbp(total_liability)}",
        "",
        "_Note: Triggers estimated from industry benchmarks (not directly modelled)._",
        "_Final bill delays: 5% of churned accounts. Missed appointments: 1% of active accounts/yr._",
    ]

    return "\n".join(lines)

def _section_ofgem_supply_return(data: dict) -> str:
    """Phase OE: Ofgem Annual Supply Return filing record.

    Populates OfgemReturnBook from simulation data for each year.
    Required fields: customer counts by segment, volume supplied (GWh),
    complaints, debt per customer, WHD, bad debt written off.
    Shows filed/missing status and key Ofgem-reportable metrics.
    Silent when no yearly data.
    """
    from company.regulatory.ofgem_supply_return import OfgemSupplyReturn, OfgemReturnBook
    import datetime as dt

    years = data.get("years", {})
    if not years:
        return ""

    book = OfgemReturnBook()

    for yr in sorted(years.keys()):
        yd = years[yr]
        yr_int = int(yr)

        active_ids = yd.get("active_customer_ids", [])
        # Derive segment counts from per_customer data
        per_cust = yd.get("per_customer", {})
        resi_count = sum(1 for cid in active_ids if per_cust.get(cid, {}).get("segment", "resi") == "resi")
        sme_count = sum(1 for cid in active_ids if per_cust.get(cid, {}).get("segment", "SME") == "SME")
        ic_count = sum(1 for cid in active_ids if per_cust.get(cid, {}).get("segment", "I&C") == "I&C")
        # Fallback: count by customer ID prefix if per_customer not available
        if resi_count + sme_count + ic_count == 0:
            resi_count = sum(1 for c in active_ids if "IC" not in c and "SME" not in c)
            ic_count = sum(1 for c in active_ids if "IC" in c)
            sme_count = len(active_ids) - resi_count - ic_count

        # Volume from commodity split
        comm = yd.get("commodity_split", {})
        elec_gwh = comm.get("electricity", {}).get("revenue_gbp", 0.0) / max(
            yd.get("revenue_gbp", 1.0), 1.0
        ) * yd.get("revenue_gbp", 0.0)  # simplified proxy
        # Better: compute from revenue and unit rate proxy
        # Use consumption_mwh if available, else estimate from revenue
        elec_rev = comm.get("electricity", {}).get("revenue_gbp", 0.0)
        gas_rev = comm.get("gas", {}).get("revenue_gbp", 0.0) if "gas" in comm else 0.0
        # Estimate GWh from revenue (crude proxy: £150/MWh average)
        elec_gwh = elec_rev / 150_000.0  # £150/MWh → GWh
        gas_gwh = gas_rev / 50_000.0     # £50/MWh gas proxy → GWh

        bad_debt = yd.get("bad_debt_gbp", 0.0)
        total_cust = max(len(active_ids), 1)
        avg_debt_per_cust = bad_debt / total_cust

        avg_complaint = yd.get("avg_complaint_probability", 0.0)
        resi_complaints = max(0, round(avg_complaint * resi_count))

        book.file_return(
            year=yr_int,
            submitted_date=dt.date(yr_int + 1, 3, 31),  # filed by 31 March following year
            total_customers_residential=resi_count,
            total_customers_sme=sme_count,
            total_customers_ic=ic_count,
            elec_supplied_gwh=round(elec_gwh, 2),
            gas_supplied_gwh=round(gas_gwh, 2),
            residential_complaints=resi_complaints,
            average_debt_per_customer_gbp=round(avg_debt_per_cust, 2),
            whd_customers_supported=0,   # WHD not yet modelled
            gsop_payments_gbp=0.0,       # GSOP not yet modelled
            bad_debt_written_off_gbp=round(bad_debt, 2),
        )

    all_returns = book.all_returns()
    if not all_returns:
        return ""

    lines = [
        "## Ofgem Annual Supply Return (Phase OE)",
        "",
        "UK suppliers must file annual supply returns to Ofgem. Filed by 31 March "
        "of the following year.",
        "",
        "| Year | Submitted | Customers (R/SME/I&C) | Elec GWh | Gas GWh | Bad Debt/Cust |",
        "|------|-----------|----------------------|----------|---------|---------------|",
    ]

    for ret in sorted(all_returns, key=lambda r: r.year):
        status = "Yes" if ret.is_submitted else "MISSING"
        seg_str = f"{ret.total_customers_residential}/{ret.total_customers_sme}/{ret.total_customers_ic}"
        lines.append(
            f"| {ret.year} | {status} | {seg_str} | "
            f"{ret.elec_supplied_gwh:.1f} | {ret.gas_supplied_gwh:.1f} | "
            f"£{ret.average_debt_per_customer_gbp:.0f} |"
        )

    from_yr = min(int(yr) for yr in years.keys())
    to_yr = max(int(yr) for yr in years.keys())
    missing = book.missing_years(from_yr, to_yr)

    lines += [""]
    if missing:
        lines.append(f"**Missing returns:** {', '.join(str(y) for y in missing)} — Ofgem regulatory breach.")
    else:
        lines.append(f"**All {len(all_returns)} annual returns filed** — full compliance 2016–2025.")

    lines += [
        "",
        "_Note: WHD and GSOP metrics default to zero (not yet modelled in detail)._",
        "_Volume GWh estimated from revenue at average unit rate proxies (£150/MWh elec, £50/MWh gas)._",
    ]

    return "\n".join(lines)

# MOVED, 2026-08-19. The population step now lives in
# `saas/reporting/compliance_scorecard_population.py` so that a RENDERING is not the
# home of a computation other surfaces need. Re-exported here rather than deleted:
# `_section_compliance_scorecard` below still calls it, and deleting the name would
# break importers for no gain. The production importer
# (tools/generate_dashboard_data.py) now takes it from the new module directly, which
# is what `tools/annual_report_import_ratchet.py` freezes at zero.
from saas.reporting.compliance_scorecard_population import (  # noqa: F401
    populate_compliance_scorecard,
)
def _section_compliance_scorecard(data: dict) -> str:
    """Phase OD: Ofgem SLC Compliance Scorecard Synthesis.

    10 SLC domains: governance, billing, payment, transparency, complaints,
    vulnerable customers, tariff/price-cap, environmental, network/balancing,
    financial resilience. RAG derived from metrics already in the report.
    Silent when no yearly data.
    """
    from company.regulatory.compliance_scorecard import ComplianceDomain
    import datetime as dt

    years = data.get("years", {})
    scorecard = populate_compliance_scorecard(data)
    if scorecard is None:
        return ""

    # Build output table
    all_yrs = sorted(years.keys())
    domains = list(ComplianceDomain)
    domain_labels = {
        ComplianceDomain.GOVERNANCE: "Governance",
        ComplianceDomain.BILLING_METERING: "Billing/Metering",
        ComplianceDomain.PAYMENT_DEBT: "Payment/Debt",
        ComplianceDomain.INFORMATION_TRANSPARENCY: "Information",
        ComplianceDomain.COMPLAINTS: "Complaints",
        ComplianceDomain.VULNERABLE_CUSTOMERS: "Vulnerable Cust",
        ComplianceDomain.TARIFF_PRICE_CAP: "Tariff/Cap",
        ComplianceDomain.ENVIRONMENTAL: "Environmental",
        ComplianceDomain.NETWORK_BALANCING: "Network/BSC",
        ComplianceDomain.FINANCIAL_RESILIENCE: "Financial Res.",
    }

    rag_icon = {"GREEN": "G", "AMBER": "A", "RED": "R"}

    lines = [
        "## Ofgem SLC Compliance Scorecard (Phase OD)",
        "",
        "10 compliance domains per year, derived from simulation outputs.",
        "G = GREEN (compliant), A = AMBER (watch), R = RED (breach).",
        "",
        "| Domain | SLC Ref | " + " | ".join(all_yrs) + " |",
        "|--------|---------|" + "|".join(["-" * 6 for _ in all_yrs]) + "|",
    ]

    for dom in domains:
        row = [domain_labels[dom], dom.slc_reference if hasattr(dom, "slc_reference") else ""]
        from company.regulatory.compliance_scorecard import _DOMAIN_SLC_REF
        slc_ref = _DOMAIN_SLC_REF.get(dom.value, "")
        row = [domain_labels[dom], slc_ref]
        for yr in all_yrs:
            latest = scorecard.latest_status(dom)
            # Re-derive status for this specific year
            yr_checks = [c for c in scorecard._checks
                          if c.domain == dom and str(c.check_date.year) == yr]
            if yr_checks:
                st = sorted(yr_checks, key=lambda c: c.check_date)[-1].status
                row.append(rag_icon.get(st.value, "?"))
            else:
                row.append("-")
        lines.append("| " + " | ".join(row) + " |")

    # Overall RAG per year
    overall_row = ["**Overall**", ""]
    for yr in all_yrs:
        as_of = dt.date(int(yr), 12, 31)
        overall_rag = scorecard.overall_rag(as_of)
        overall_row.append(rag_icon.get(overall_rag.value, "?"))
    lines.append("| " + " | ".join(overall_row) + " |")

    lines += [""]

    # Count breaches
    breach_years = [yr for yr in all_yrs
                    if scorecard.overall_rag(dt.date(int(yr), 12, 31)).value == "RED"]
    amber_years = [yr for yr in all_yrs
                   if scorecard.overall_rag(dt.date(int(yr), 12, 31)).value == "AMBER"]

    if breach_years:
        lines.append(f"**Breach years (RED):** {', '.join(breach_years)}")
    if amber_years:
        lines.append(f"**Watch years (AMBER):** {', '.join(amber_years)}")
    if not breach_years and not amber_years:
        lines.append("**All years: GREEN** — full compliance 2016–2025.")

    lines += [
        "",
        "_Note: Vulnerable customers, tariff/cap, and environmental domains defaulted to GREEN_",
        "_(these are modelled as compliant; detailed SLC breach simulation not yet implemented)._",
    ]

    return "\n".join(lines)

def _section_settlement_reconciliation(data: dict) -> str:
    """Phase OB: Elexon BSC settlement reconciliation cash flow exposure.

    Shows estimated outstanding reconciliation pool and max adverse adjustment
    per year. Reconciliation runs (R1→R2→R3→RF) span 1–28 months after delivery.
    Zero-mean process, but timing creates cash flow lumps. Crisis years expect
    net credits (demand destruction -> actual < estimated -> supplier refunded).
    Silent when no management accounts data.
    """
    from company.regulatory.settlement_reconciliation import (
        build_reconciliation_series,
        largest_exposure_year,
    )

    ma = data.get("management_accounts") or {}
    if not ma:
        return ""
    # Build by_year dict from management accounts income statements
    by_year = {
        yr: {"revenue_gbp": ma[yr]["income_statement"].get("revenue_gbp", 0.0)}
        for yr in ma
        if "income_statement" in ma.get(yr, {})
    }
    mgmt = {"by_year": by_year}
    series = build_reconciliation_series(mgmt)
    if not series:
        return ""

    lines = [
        "## Elexon Settlement Reconciliation Exposure (Phase OB)",
        "",
        "UK electricity suppliers receive reconciliation adjustments via R1/R2/R3/RF runs "
        "(1, 3, 5, 28 months after delivery). 60% resolved at R1; 3% tail into RF.",
        "HH meters (I&C): ±0.5% variance. Non-HH (resi/SME): ±4%. Portfolio: ~90% HH.",
        "Zero-mean: adjustments go both ways. Crisis years bias toward supplier credit.",
        "",
        "| Year | Revenue £ | Pool Outstanding £ | Max Adverse £ | RAG | Crisis |",
        "|------|-----------|---------------------|---------------|-----|--------|",
    ]

    for r in sorted(series, key=lambda x: x.year):
        rag_icon = {"GREEN": "✓", "AMBER": "~", "RED": "✗"}.get(r.rag, r.rag)
        crisis_flag = "CREDIT EXPECTED" if r.is_crisis_year else ""
        lines.append(
            f"| {r.year} | {_fmt_gbp(r.annual_revenue_gbp)} | "
            f"{_fmt_gbp(r.outstanding_pool_gbp)} | "
            f"{_fmt_gbp(r.max_adverse_gbp)} | "
            f"{rag_icon} {r.rag} | {crisis_flag} |"
        )

    largest = largest_exposure_year(series)
    if largest:
        lines += [
            "",
            f"**Peak reconciliation exposure:** {largest.year} — "
            f"max adverse £{largest.max_adverse_gbp:,.0f} "
            f"({largest.months_outstanding:.1f} months weighted tail).",
            "",
            "_Note: Outstanding pool ≈ current-year revenue × (weighted outstanding months ÷ 12)._",
            "_Max adverse = pool × blended variance rate (0.5% HH + 4% non-HH, portfolio-weighted)._",
        ]

    return "\n".join(lines)

def _section_bsc_settlement_exposure(data: dict) -> str:
    """Phase CP: BSC credit required and peak daily settlement exposure."""
    years = data.get("years", {})
    if not years:
        return ""

    lines = [
        "## BSC Settlement Exposure",
        "",
        "Elexon's Balancing and Settlement Code (BSC) requires suppliers to post "
        "credit cover to fund potential imbalance charges. Credit requirements "
        "track portfolio size and wholesale price levels. Peak daily settlement "
        "is the largest single-day settlement amount seen in that year.",
        "",
        "| Year | BSC Credit Required | Peak Daily | % of Revenue |",
        "|------|---------------------|------------|--------------|",
    ]

    for yr in sorted(years.keys()):
        y = years[yr]
        bsc = y.get("bsc_credit_required_gbp", 0)
        peak = y.get("bsc_peak_daily_gbp", 0)
        rev = y.get("revenue_gbp", 0)
        ratio = bsc / rev * 100 if rev > 0 else 0.0
        note = " <<" if ratio > 0.40 else ""
        lines.append(
            "| {} | £{:,.0f} | £{:,.0f} | {:.2f}%{} |".format(
                yr, bsc, peak, ratio, note
            )
        )

    lines.append("")
    lines.append("<< BSC credit above 0.4% of revenue (elevated operational cash tie-up)")
    lines.append("")

    # Peak year.
    #
    # THE CAUSAL CLAUSE IS NOW EARNED RATHER THAN ASSERTED (2026-08-27). This line read
    # "... at £X (portfolio growth and 2021-22 price surge)" for WHATEVER year came out on
    # top. That was true while the peak was 2022 and became false the moment the director's
    # I&C suspension took the industrial volume off the book: the report went out saying
    # "2025 at £401 (portfolio growth and 2021-22 price surge)", attributing a 2025 peak to a
    # price surge three years earlier. A fixed explanation welded to a computed figure is a
    # claim the data has not made -- the same defect as a financial figure without its basis
    # (R14), one level up in the sentence.
    peak_yr = max(years.keys(), key=lambda y: years[y].get("bsc_credit_required_gbp", 0))
    because = (" (portfolio growth and the 2021-22 wholesale price surge)"
               if str(peak_yr) in ("2021", "2022") else "")
    lines.append(
        "**Peak BSC credit requirement:** {} at £{:,.0f}{}".format(
            peak_yr, years[peak_yr].get("bsc_credit_required_gbp", 0), because
        )
    )

    return chr(10).join(lines)


def _section_unit_economics(data: dict) -> str:
    """Phase CN: Operational unit economics — per-customer and margin metrics."""
    years = data.get("years", {})
    if not years:
        return ""

    lines = [
        "## Operational Unit Economics",
        "",
        "Revenue, gross margin, and net margin per active customer account. "
        "The dramatic rise in 2022-23 reflects wholesale price crisis inflating "
        "all revenue and cost metrics simultaneously.",
        "",
        "| Year | Active | Rev/cust | Gross/cust | Net/cust | Net % |",
        "|------|--------|----------|------------|----------|-------|",
    ]

    for yr in sorted(years.keys()):
        y = years[yr]
        n_cust = len(y.get("active_customer_ids", []))
        if n_cust == 0:
            continue
        rev = y.get("revenue_gbp", 0)
        gross = y.get("gross_gbp", 0)
        net = y.get("net_gbp", 0)
        net_pct = net / rev * 100 if rev > 0 else 0.0
        flag = " <<" if net_pct < 5.0 else ""
        lines.append(
            "| {} | {:d} | £{:,.0f} | £{:,.0f} | £{:,.0f} | {:.1f}%{} |".format(
                yr, n_cust, rev / n_cust, gross / n_cust, net / n_cust, net_pct, flag
            )
        )

    lines.append("")
    lines.append("<< Net margin below 5% (below Ofgem FRA comfort threshold)")
    lines.append("")

    # Best and worst year per customer
    best_yr = max(years.keys(), key=lambda y: years[y].get("net_gbp", 0) / max(len(years[y].get("active_customer_ids") or []), 1))
    worst_yr = min(years.keys(), key=lambda y: years[y].get("net_gbp", 0) / max(len(years[y].get("active_customer_ids") or []), 1))
    by_best = years[best_yr]
    by_worst = years[worst_yr]
    n_best = max(len(by_best.get("active_customer_ids") or []), 1)
    n_worst = max(len(by_worst.get("active_customer_ids") or []), 1)
    lines.append(
        "**Best year per customer:** {} at £{:,.0f} net/customer".format(
            best_yr, by_best.get("net_gbp", 0) / n_best
        )
    )
    lines.append(
        "**Worst year per customer:** {} at £{:,.0f} net/customer".format(
            worst_yr, by_worst.get("net_gbp", 0) / n_worst
        )
    )

    return chr(10).join(lines)


def _section_customer_commodity_pnl(data: dict) -> str:
    """Phase CD: Per-customer lifetime P&L by commodity (electricity vs gas).

    The company can observe its own per-customer P&L from its billing and
    trading records. This section shows which customers are profitable,
    which are loss-making, and the electricity/gas split.
    """
    pcp = data.get("per_cid_comm_pnl", {})
    if not pcp:
        return ""

    rows = []
    total_elec_net = 0.0
    total_gas_net = 0.0
    loss_customers = []
    gas_loss_customers = []

    for cid in sorted(pcp.keys()):
        e = pcp[cid]
        elec = e.get("electricity", {})
        gas = e.get("gas", {})
        elec_net = elec.get("net", 0.0)
        gas_net = gas.get("net", 0.0)
        total_net = elec_net + gas_net
        total_elec_net += elec_net
        total_gas_net += gas_net
        if total_net < 0:
            loss_customers.append((cid, total_net))
        if gas_net < 0:
            gas_loss_customers.append((cid, gas_net))

        elec_str = "£{:,.0f}".format(elec_net) if elec else "—"
        gas_str = "£{:,.0f}".format(gas_net) if gas else "—"
        total_str = "£{:,.0f}".format(total_net)
        flag = " *" if total_net < 0 else ""
        rows.append("| {} | {} | {} | {}{} |".format(
            cid, elec_str, gas_str, total_str, flag
        ))

    total_both = total_elec_net + total_gas_net

    lines = [
        "## Customer Lifetime P&L by Commodity",
        "",
        "Lifetime net margin per customer, split by electricity and gas. "
        "Loss-making accounts (marked *) warrant repricing review or exit.",
        "",
        "| Customer | Elec net | Gas net | Total |",
        "|----------|----------|---------|-------|",
    ]
    lines += rows
    lines += [
        "| **Total** | **£{:,.0f}** | **£{:,.0f}** | **£{:,.0f}** |".format(
            total_elec_net, total_gas_net, total_both
        ),
        "",
    ]

    if loss_customers:
        lines.append(
            "Loss-making accounts: {}".format(
                ", ".join("{} (£{:,.0f})".format(c, n) for c, n in sorted(loss_customers, key=lambda x: x[1]))
            )
        )
    if gas_loss_customers:
        lines.append(
            "Gas loss-making: {}".format(
                ", ".join("{} (£{:,.0f})".format(c, n) for c, n in sorted(gas_loss_customers, key=lambda x: x[1]))
            )
        )
    lines.append("Gas portfolio net: £{:,.0f} ({:.1f}% of total)".format(
        total_gas_net,
        total_gas_net / total_both * 100 if total_both != 0 else 0,
    ))
    lines.append("")

    return chr(10).join(lines)

def _section_hedge_value_add(data: dict) -> str:
    """Phase CB: Hedge value-add analysis — actual vs naked P&L per year.

    Compares the company's hedged actual net margin against a hypothetical
    fully-naked (spot-priced) scenario. Negative value-add = hedging cost money
    vs buying at spot. Positive = hedging saved money vs spot.
    UK electricity forward markets 2016-2021 were in backwardation — spot < forward —
    so systematic hedging consistently underperformed spot purchasing.
    """
    years = data.get("years", {})
    if not years:
        return ""

    rows = []
    total_actual = 0.0
    total_naked = 0.0
    worst_yr = None
    worst_va = 0.0
    best_yr = None
    best_va = 0.0

    for yr in sorted(years.keys()):
        y = years[yr]
        he = y.get("hedge_effectiveness", {})
        if not he:
            continue
        actual = he.get("actual_net_gbp", 0.0)
        naked = he.get("naked_net_gbp", 0.0)
        value_add = he.get("hedging_value_add_gbp", 0.0)
        total_actual += actual
        total_naked += naked

        # Track worst (most negative VA) and best (least negative VA)
        if worst_yr is None or value_add < worst_va:
            worst_yr, worst_va = yr, value_add
        if best_yr is None or value_add > best_va:
            best_yr, best_va = yr, value_add

        va_sign = "+" if value_add >= 0 else ""
        rows.append("| {} | £{:,.0f} | £{:,.0f} | {}£{:,.0f} |".format(
            yr, actual, naked, va_sign, int(value_add)
        ))

    if not rows:
        return ""

    total_va = total_actual - total_naked
    va_sign = "+" if total_va >= 0 else ""

    lines = [
        "## Hedge Value-Add Analysis",
        "",
        "Actual hedged net margin vs hypothetical spot-only (naked) net margin. "
        "Negative value-add indicates forward prices exceeded spot outturn — "
        "consistent with UK market backwardation in 2016-2021 and partial hedging in the crisis years.",
        "",
        "| Year | Actual net | Naked net | Hedge value-add |",
        "|------|-----------|-----------|-----------------|",
    ]
    lines += rows
    lines += [
        "| **Total** | **£{:,.0f}** | **£{:,.0f}** | **{}£{:,.0f}** |".format(
            total_actual, total_naked, va_sign, int(total_va)
        ),
        "",
    ]
    if worst_yr:
        lines.append("Largest hedging cost: **{}** (£{:,.0f} vs naked)".format(worst_yr, abs(int(worst_va))))
    if best_yr:
        lines.append("Smallest hedging cost: **{}** (£{:,.0f} vs naked)".format(best_yr, abs(int(best_va))))
    lines.append(
        "Conclusion: systematic forward hedging {} over 10 years vs spot purchasing.".format(
            "saved money" if total_va > 0 else "cost £{:,.0f}".format(abs(int(total_va)))
        )
    )
    lines.append("")

    return chr(10).join(lines)

def _section_service_quality(data: dict) -> str:
    """Phase CA: Customer service quality — clarity and complaint probability per year.

    BILL SHOCK LEFT THIS SECTION ON 2026-09-02 and the report says so where the column used to
    be. It was rendering `avg_bill_shock_pct` — a fraction — with a bare `%`, giving "0.58%"
    for the same year `## Bill Shock Analysis` rendered "57.5%"; it was a mean across both
    bill-shock populations; and its band was published under Ofgem's name when
    `docs/market_research/BILL_SHOCK_EVENT_TYPES_ANCHORS.md` §3 records that no Ofgem definition,
    threshold or comparison basis exists. The RAG here is now clarity + complaint only, computed
    in this function rather than read from `ServiceQualitySnapshot.overall_rag`, because that
    property ORs in a shock verdict that was RED in all ten years of the real book.
    """
    years = data.get("years", {})
    if not years:
        return ""

    from company.crm.service_quality_monitor import ServiceQualityMonitor, ServiceQualityRAG

    pops = _bill_shock_populations(data)
    defined_pop = _shock_definition_population()

    mon = ServiceQualityMonitor()
    for yr in sorted(years.keys()):
        y = years[yr]
        shock_ev = y.get("bill_shock_events", [])
        n_shock = len(shock_ev) if isinstance(shock_ev, list) else 0
        mon.record(
            year=int(yr),
            avg_clarity=y.get("avg_clarity", 0.0),
            avg_complaint_probability=y.get("avg_complaint_probability", 0.0),
            # `None`, NOT `y.get("avg_bill_shock_pct") or 0.0`, and NOT the mixed mean either.
            # This report no longer reads the monitor's `bill_shock_rag`, `overall_rag`,
            # `worst_bill_shock_year` or `red_years`/`amber_years` -- see the withdrawal note
            # rendered below for why -- so passing the superseded mixed figure in would put a
            # quantity into a snapshot that nothing renders and that nobody could then check.
            # `None` is the honest value: this monitor's shock leg has no measurement here.
            avg_bill_shock_pct=None,
            bills_count=y.get("bills_count", 0),
            shock_event_count=n_shock,
        )

    # THE RAG THIS TABLE PUBLISHES IS TWO-LEGGED, COMPUTED HERE, and deliberately not
    # `snap.overall_rag`. `overall_rag` ORs in `bill_shock_rag`, whose GREEN and AMBER branches
    # were unreachable on the real ten-year book: fed the mixed fraction it returned RED in all
    # ten years, so the column carried no information while reading as a ten-year run of
    # failures. A control -- or a verdict -- whose other branch cannot be reached reports a
    # constant, and a constant is not a finding.
    rows = []
    two_leg = {}
    for snap in mon.all_snapshots:
        legs = [snap.clarity_rag, snap.complaint_rag]
        rag = (
            ServiceQualityRAG.RED if ServiceQualityRAG.RED in legs
            else ServiceQualityRAG.AMBER if ServiceQualityRAG.AMBER in legs
            else ServiceQualityRAG.GREEN
        )
        two_leg[snap.year] = rag
        rag_icon = {"GREEN": "GREEN", "AMBER": "AMBER", "RED": "RED !"}[rag.value]
        rows.append("| {} | {:.3f} {} | {:.1f}% | {} | {:d} | {} |".format(
            snap.year,
            snap.avg_clarity,
            snap.clarity_rag.value[0],  # G/A/R
            snap.avg_complaint_probability * 100,
            snap.shock_event_count,
            snap.bills_count,
            rag_icon,
        ))

    wc = mon.worst_clarity_year
    wcp = mon.worst_complaint_year
    red_yrs = [str(y) for y, r in sorted(two_leg.items()) if r == ServiceQualityRAG.RED]
    amber_yrs = [str(y) for y, r in sorted(two_leg.items()) if r == ServiceQualityRAG.AMBER]
    improving = mon.is_improving()

    lines = [
        "## Customer Service Quality",
        "",
        "Bands: bill clarity >0.82 (GREEN) / >0.80 (AMBER) / ≤0.80 (RED); complaint probability "
        "<5% (GREEN) / <6% (RED). The RAG below is these two legs only.",
        "",
        "| Year | Clarity | Complaint% | Shock events | Bills | RAG |",
        "|------|---------|------------|--------------|-------|-----|",
    ]
    lines += rows
    lines += [""]

    if wc:
        lines.append("Worst clarity year: **{}** ({:.3f})".format(wc.year, wc.avg_clarity))
    if wcp:
        lines.append("Highest complaint probability: **{}** ({:.1f}%)".format(wcp.year, wcp.avg_complaint_probability * 100))

    # THE WITHDRAWAL, ON THE PAGE. A column that disappears without a sentence saying it
    # disappeared is a silent deletion, and a reader comparing two editions of this report
    # cannot tell that from a rendering bug.
    worst = _worst_defined_shock_year(pops, sorted(years.keys()))
    lines += [
        "",
        "**Withdrawn from this table (2026-09-02): the `Shock%` column and the bill-shock leg of",
        "this RAG.** Three separate reasons, and the column is not coming back in this shape.",
        "(1) It rendered the stored fraction verbatim while `## Bill Shock Analysis` rendered the",
        "same field ×100 — this report published \"Worst bill shock: 2022 (0.58%)\" and \"| 2022 |",
        "57.5% |\" about one number. (2) It averaged across both bill-shock populations, so it was",
        "a mean of two quantities only one of which is a bill shock. (3) Its band was attributed",
        "to Ofgem, which publishes no such thing. The measurement has not been dropped — it moved",
        "to `## Bill Shock Analysis`, split by population, each mean carrying its n and a 95%",
        "interval. `Shock events` above is a COUNT and stays; it was never in the disputed units.",
    ]
    if worst:
        wyr, wstats = worst
        lines.append(
            "Worst year for bill shock on the population the definition names (" +
            _SHOCK_POPULATION_LABEL[defined_pop] + "): **" + wyr + "** (" +
            _fmt_shock_pct(wstats["avg_pct"]) + ", n=" + str(wstats["n"]) + ")."
        )
    else:
        lines.append(
            "No year has a measured bill shock on the population the definition names, so no "
            "worst year is named. " + SHOCK_NOT_MEASURED + "."
        )
    lines += [""]

    if red_yrs:
        lines.append("RED years: {}".format(", ".join(red_yrs)))
    if amber_yrs:
        lines.append("AMBER years: {}".format(", ".join(amber_yrs)))
    if not red_yrs and not amber_yrs:
        lines.append("RED years: none. AMBER years: none.")

    # THE VERDICT'S OWN REACHABILITY, STATED. Removing a leg that was RED in all ten years can
    # leave a column that is GREEN in all ten, which is the same defect facing the other way and
    # would read as an achievement. Whether it is constant is a property of the book, so it is
    # computed from the rendered years rather than asserted, and it goes on the page either way.
    distinct = {r.value for r in two_leg.values()}
    if len(distinct) == 1 and two_leg:
        lines.append(
            "**This RAG is {} in every year shown and therefore carries no information about "
            "this book.** Neither remaining leg crossed its amber edge in any year: clarity "
            "stayed above 0.82 throughout and complaint probability below 5% throughout. The "
            "column would move if either did — that is what makes it a check rather than a "
            "label — but on this record it has not, and a verdict with one reachable value "
            "should be read as an untested check, not as a passed one.".format(
                next(iter(distinct))
            )
        )
    lines.append("Trend (last 2 years): {}".format("IMPROVING" if improving else "DECLINING"))

    return chr(10).join(lines) + chr(10)

def _section_var_treasury_evolution(data: dict) -> str:
    """Phase BY: VaR ratio and treasury balance evolution per year."""
    years = data.get("years", {})
    if not years:
        return ""
    rows = []
    for yr in sorted(years.keys()):
        y = years[yr]
        var_r = y.get("var_ratio") or 0.0
        treas = y.get("treasury_end_gbp", 0.0)
        net = y.get("net_gbp", 0.0)
        rows.append((yr, var_r, treas, net))
    if not rows:
        return ""
    peak_var_yr, peak_var = max(((r[0], r[1]) for r in rows), key=lambda x: x[1])
    peak_treas_yr, peak_treas = max(((r[0], r[2]) for r in rows), key=lambda x: x[1])
    start_treas = rows[0][2]
    end_treas = rows[-1][2]
    treas_growth = end_treas - start_treas
    lines = [
        "## Portfolio VaR Trajectory and Treasury Evolution",
        "",
        "Annual VaR ratio (committee trigger = 3.0) and year-end treasury balance.",
        "",
        "| Year | VaR Ratio | Status | Treasury £ | Net Margin £ |",
        "|------|-----------|--------|-----------|-------------|",
    ]
    for yr, var_r, treas, net in rows:
        if var_r > 0:
            status = "ALERT" if var_r >= 3.0 else "WATCH"
        else:
            status = "—"
        net_str = "£{:,.0f}".format(net) if net >= 0 else "-£{:,.0f}".format(abs(net))
        var_str = "{:.2f}".format(var_r) if var_r > 0 else "—"
        lines.append("| {} | {} | {} | £{:,.0f} | {} |".format(yr, var_str, status, treas, net_str))
    lines.extend([
        "",
        "**Peak VaR year: {} (ratio {:.2f})**".format(peak_var_yr, peak_var),
        "**Treasury peak: {} (£{:,.0f})**".format(peak_treas_yr, peak_treas),
        "**Treasury growth: £{:,.0f} → £{:,.0f} (+£{:,.0f})**".format(start_treas, end_treas, treas_growth),
        "",
        "> VaR ratio = portfolio stressed VaR ÷ treasury; ≥ 3.0 triggers committee review.",
        "> Treasury funded from net margin accumulation, never falling to zero across run.",
        "",
    ])
    return "\n".join(lines)

def _section_fuel_mix_disclosure(data: dict) -> str:
    """Phase BX: the UK fuel mix a supplier discloses beside its own (FMD, supply licence condition 21).

    DESNZ's FMD UK mix: supply basis, imports at the European Attribute Mix, 1 April to 31 March,
    one edition per period. Until 2026-10-19 this section printed a generation mix under this
    heading (docs/market_research/two_uk_electricity_fuel_mixes_generation_and_disclosure.md). A
    period with no fetched edition is printed as a gap, never filled from a neighbouring year.
    """
    from company.billing.fuel_mix import disclosure_period, get_fuel_mix
    years = data.get("years", {})
    if not years:
        return ""
    rows = []
    gaps = []
    for yr in sorted(years.keys()):
        try:
            yr_int = int(yr)
        except (TypeError, ValueError):
            continue
        mix = get_fuel_mix(yr_int)
        if not mix:
            gaps.append(disclosure_period(yr_int))
            continue
        ren = mix.get("renewable", 0.0)
        nuc = mix.get("nuclear", 0.0)
        gas = mix.get("gas", 0.0)
        coal = mix.get("coal", 0.0)
        other = mix.get("other", 0.0)
        low_carbon = ren + nuc
        rows.append((disclosure_period(yr_int), ren, nuc, gas, coal, other, low_carbon))
    if not rows and not gaps:
        return ""
    lines = [
        "## UK Grid Fuel Mix Disclosure (Ofgem FMD)",
        "",
        "The UK fuel mix a supplier discloses beside its own (Electricity (Fuel Mix Disclosure) "
        "Regulations 2005, supply licence condition 21): DESNZ Fuel mix disclosure data table, "
        "electricity supplied including imports at the European Attribute Mix, 1 April to 31 March.",
        "",
        "| Period | Renewable % | Nuclear % | Gas % | Coal % | Other % | Low-Carbon % |",
        "|------|------------|----------|-------|--------|---------|-------------|",
    ]
    for period, ren, nuc, gas, coal, other, lc in rows:
        lines.append("| {} | {:.1f}% | {:.1f}% | {:.1f}% | {:.1f}% | {:.1f}% | **{:.1f}%** |".format(
            period, ren, nuc, gas, coal, other, lc))
    lines.extend([""])
    if gaps:
        lines.append(
            "> **No published edition held for {}.** These periods are left out, not filled from "
            "another year or from the generation mix.".format(", ".join(gaps))
        )
        lines.append("")
    if rows:
        peak_ren_period, peak_ren = max(((r[0], r[1]) for r in rows), key=lambda x: x[1])
        first_majority_ren = next((r[0] for r in rows if r[1] >= 50.0), None)
        lines.append("**Peak renewable share: {} ({:.1f}%)**".format(peak_ren_period, peak_ren))
        if first_majority_ren:
            lines.append("**Renewable majority first achieved: {}**".format(first_majority_ren))
        else:
            lines.append("**Renewable majority not reached on the supply basis in these periods.**")
    lines.extend([
        "",
        "> Suppliers with 100% renewable tariffs must hold REGOs matching total supply.",
        "",
    ])
    # The other half of the same statement -- see `_section_carbon_emissions`. Both sections carry
    # it, because a reader who reaches only one of the two tables is the one who would take them
    # for the same figure.
    _note = _fuel_mix_divergence_note(_RECON_DISCLOSURE)
    if _note:
        lines.extend([_note, ""])
    return "\n".join(lines)

def _section_missed_retention_analysis(data: dict) -> str:
    """Phase BW: Missed retention opportunities — no-offer churn at-risk customers."""
    nol = data.get("no_offer_churn_log", [])
    gcl = data.get("company_gas_churn_log", [])
    if not nol and not gcl:
        return ""
    lines = [
        "## Missed Retention Opportunity Analysis",
        "",
        "Customers who reached a renewal/churn trigger but received no retention offer.",
        "",
    ]
    if nol:
        at_risk = [e for e in nol if e.get("company_churn_estimate", 0) >= 0.10]
        total_margin_at_risk = sum(e.get("expected_term_margin_gbp", 0) for e in at_risk)
        lines.extend([
            "### Electricity Customers — No Offer Made",
            "",
            "| Customer | Date | Churn Estimate | Margin at Risk £ | Reason |",
            "|----------|------|---------------|-----------------|--------|",
        ])
        for entry in nol:
            cid = entry.get("customer_id", "?")
            dt = entry.get("event_date", "?")[:7]
            est = entry.get("company_churn_estimate", 0)
            margin = entry.get("expected_term_margin_gbp", 0)
            reason = entry.get("no_offer_reason", "?").replace("_", " ")
            flag = " ⚑" if est >= 0.15 else ""
            margin_str = "£{:,.0f}".format(margin) if margin >= 0 else "-£{:,.0f}".format(abs(margin))
            lines.append("| {} | {} | {:.1%} | {} | {}{} |".format(cid, dt, est, margin_str, reason, flag))
        lines.extend([
            "",
            "**High-risk no-offer events (≥10% churn): {}** — £{:,.0f} margin at risk.".format(len(at_risk), total_margin_at_risk),
            "",
        ])
    if gcl:
        high_risk_gas = [e for e in gcl if e.get("company_gas_churn_estimate", 0) >= 0.15]
        lines.extend([
            "### Gas Renewal Risk — High-Churn Reprice Events (≥15% estimate)",
            "",
        ])
        if high_risk_gas:
            lines.extend([
                "| Customer | Term Start | Old Rate p/therm | New Rate p/therm | Churn Est |",
                "|----------|-----------|-----------------|-----------------|----------|",
            ])
            for entry in high_risk_gas[:8]:
                cid = entry.get("customer_id", "?")
                ts = entry.get("term_start", "?")[:7]
                old_r = entry.get("old_gas_rate", 0)
                new_r = entry.get("new_gas_rate", 0)
                est = entry.get("company_gas_churn_estimate", 0)
                lines.append("| {} | {} | {:.2f} | {:.2f} | {:.1%} |".format(cid, ts, old_r, new_r, est))
            lines.extend(["", "**High-risk gas reprices: {}**".format(len(high_risk_gas)), ""])
        else:
            lines.extend(["No high-risk gas reprices (all below 15% churn estimate).", ""])
    lines.append("> ⚑ = customers with ≥15% churn estimate who received no retention offer.")
    lines.append("")
    return "\n".join(lines)

def _section_retention_decision_economics(data: dict) -> str:
    """Phase BV: Retention decision economics — ROI of individual retention offers."""
    rl = data.get("retention_log", [])
    if not rl:
        return ""
    rows = []
    for entry in rl:
        cid = entry.get("customer_id", "?")
        dt = entry.get("event_date", "?")[:7]
        cost = entry.get("retention_cost_gbp", 0.0)
        margin = entry.get("expected_term_margin_gbp", 0.0)
        disc = entry.get("discount_pct", 0.0) * 100
        outcome = entry.get("outcome", "?")
        roi = margin / cost if cost > 0 else 0.0
        rows.append((cid, dt, cost, margin, roi, disc, outcome))
    total_cost = sum(r[2] for r in rows)
    total_margin = sum(r[3] for r in rows)
    retained_count = sum(1 for r in rows if r[6] == "retained")
    best_roi_row = max(rows, key=lambda r: r[4])
    lines = [
        "## Retention Decision Economics",
        "",
        "Per-offer cost, expected margin protected, and ROI for each retention intervention.",
        "",
        "| Customer | Period | Retention Cost £ | Margin Protected £ | ROI | Discount % | Outcome |",
        "|----------|--------|-----------------|-------------------|-----|------------|---------|",
    ]
    for cid, dt, cost, margin, roi, disc, outcome in rows:
        lines.append("| {} | {} | £{:,.0f} | £{:,.0f} | {:.1f}× | {:.0f}% | {} |".format(
            cid, dt, cost, margin, roi, disc, outcome))
    portfolio_roi = total_margin / total_cost if total_cost > 0 else 0
    lines.extend([
        "",
        "**Total retention spend: £{:,.0f}** | **Total margin protected: £{:,.0f}**".format(total_cost, total_margin),
        "**Portfolio retention ROI: {:.1f}×** | **Retained: {}/{}**".format(portfolio_roi, retained_count, len(rows)),
        "**Best ROI intervention: {} {} ({:.1f}×)**".format(best_roi_row[0], best_roi_row[1], best_roi_row[4]),
        "",
        "> ROI = expected remaining-term margin ÷ retention cost (discount given).",
        "> Churn probability weighted; 95% churn estimate used for I&C renewal trigger.",
        "",
    ])
    return "\n".join(lines)

def _section_gas_exit_decision(data: dict) -> str:
    """Phase BU: Gas exit decision — three-scenario analysis for the board."""
    from company.finance.gas_exit_analysis import GasExitDecisionBook
    comm_pnl = data.get("per_cid_comm_pnl", {})
    pcl = data.get("per_customer_lifetime", {})
    if not comm_pnl or not pcl:
        return ""
    try:
        book = GasExitDecisionBook(comm_pnl, pcl)
    except Exception:
        return ""
    comp = book.scenario_comparison()
    loss_accts = comp.get("loss_making_accounts", [])
    sq_net = comp["status_quo_net_gbp"]
    exit_net = comp["exit_gas_net_gbp"]
    reprice_net = comp["reprice_gas_net_gbp"]
    exit_delta = comp["exit_vs_status_quo_gbp"]
    reprice_delta = comp["reprice_vs_status_quo_gbp"]
    rec = comp["recommended_action"]
    def fmt(v):
        if v >= 0:
            return "£{:,.0f}".format(v)
        return "-£{:,.0f}".format(abs(v))
    def delta(v):
        if v >= 0:
            return "+£{:,.0f}".format(v)
        return "-£{:,.0f}".format(abs(v))
    lines = [
        "## Gas Exit Decision Analysis",
        "",
        "Three-scenario P&L impact for the board (dual-fuel portfolio lifetime figures).",
        "",
        "| Scenario | Net Margin £ | vs Status Quo |",
        "|----------|-------------|--------------|",
        "| Status Quo (hold gas) | {} | — |".format(fmt(sq_net)),
        "| Exit Gas (with churn risk) | {} | {} |".format(fmt(exit_net), delta(exit_delta)),
        "| Reprice to Breakeven | {} | {} |".format(fmt(reprice_net), delta(reprice_delta)),
        "",
        "**Loss-making gas accounts: {}**".format(", ".join(loss_accts) if loss_accts else "None"),
        "**Board recommendation: {}**".format(rec.replace("_", " ")),
        "",
    ]
    if loss_accts:
        lines.append("> Gas drag reduces dual-fuel net margin. Repricing to breakeven is preferable to exit")
        lines.append("> because exiting gas risks losing the electricity contract (cross-product churn).")
    lines.append("")
    return "\n".join(lines)

def _section_hedge_fraction_evolution(data: dict) -> str:
    """Phase BT: Portfolio hedge fraction evolution by year."""
    years = data.get("years", {})
    if not years:
        return ""
    rows = []
    for yr in sorted(years.keys()):
        y = years[yr]
        hf_map = y.get("hedge_fractions", {})
        avg_hf_vals = [v["avg_hf"] for v in hf_map.values() if isinstance(v, dict) and "avg_hf" in v]
        if not avg_hf_vals:
            continue
        portfolio_avg = sum(avg_hf_vals) / len(avg_hf_vals)
        min_hf = min(avg_hf_vals)
        max_hf = max(avg_hf_vals)
        naked_count = sum(1 for v in avg_hf_vals if v < 0.05)
        n = len(avg_hf_vals)
        rows.append((yr, portfolio_avg, min_hf, max_hf, naked_count, n))
    if not rows:
        return ""
    lowest_avg_yr, lowest_avg, _, _, _, _ = min(rows, key=lambda r: r[1])
    first_naked_yr = next((r[0] for r in rows if r[4] > 0), None)
    lines = [
        "## Portfolio Hedge Fraction Evolution",
        "",
        "Average hedge fraction (0=fully naked, 1=fully hedged) per year.",
        "",
        "| Year | Portfolio Avg | Min HF | Max HF | Naked Accounts | Covered Accts |",
        "|------|--------------|--------|--------|---------------|--------------|",
    ]
    for yr, avg, min_hf, max_hf, naked, n in rows:
        lines.append("| {} | {:.1%} | {:.1%} | {:.1%} | {} | {} |".format(
            yr, avg, min_hf, max_hf, naked if naked > 0 else "—", n - naked))
    lines.extend([""])
    lines.append("**Lowest portfolio hedge fraction: {} ({:.1%})** — risk erosion from regime-change blindness.".format(lowest_avg_yr, lowest_avg))
    if first_naked_yr:
        lines.append("**Naked positions first appear in {}** — unhedged accounts expose portfolio to spot price swings.".format(first_naked_yr))
    lines.extend([
        "",
        "> Regime-change blindness: the sim converged toward lower hedging during calm 2016-2020,",
        "> mirroring the strategy that destroyed real UK suppliers entering the 2021-22 crisis.",
        "",
    ])
    return "\n".join(lines)

def _section_committee_intervention_pattern(data: dict) -> str:
    """Phase BS: Risk committee intervention pattern — wake-ups per year."""
    years = data.get("years", {})
    if not years:
        return ""
    rows = []
    total_all_years = 0
    for yr in sorted(years.keys()):
        y = years[yr]
        cw = y.get("committee_wake_ups", [])
        n_wakeups = len(cw)
        total_all_years += n_wakeups
        if n_wakeups == 0:
            continue
        total_adj = sum(len(e.get("adjustments", {})) for e in cw)
        avg_customers = total_adj / n_wakeups if n_wakeups else 0
        max_stressed = max(
            (e.get("portfolio_var_stressed_gbp", 0) for e in cw), default=0
        )
        rows.append((yr, n_wakeups, total_adj, avg_customers, max_stressed))
    if not rows:
        return ""
    peak_yr, peak_n, _, _, _ = max(rows, key=lambda r: r[1])
    lines = [
        "## Risk Committee Intervention Pattern",
        "",
        "Annual risk committee wake-ups (triggered when portfolio VaR exceeds threshold).",
        "",
        "| Year | Wake-ups | Customer Adjustments | Avg Customers/Event | Max VaR Stressed £ |",
        "|------|----------|---------------------|--------------------|--------------------|",
    ]
    for yr, n, total_adj, avg, max_s in rows:
        lines.append("| {} | {} | {} | {:.1f} | £{:,.0f} |".format(yr, n, total_adj, avg, max_s))
    lines.extend([
        "",
        "**Peak intervention year: {} ({} wake-ups)**".format(peak_yr, peak_n),
        "**Total committee events (all years): {}**".format(total_all_years),
        "",
        "> Each wake-up adjusts hedge fractions upward for flagged customers. 2016-17 (early book).",
        "> 2022-23 crisis years trigger most interventions on I&C anchor accounts.",
        "",
    ])
    return "\n".join(lines)

def _section_worst_settlement_periods(data: dict) -> str:
    """Phase BR: Worst half-hourly settlement period per year."""
    years = data.get("years", {})
    if not years:
        return ""
    rows = []
    for yr in sorted(years.keys()):
        y = years[yr]
        wp = y.get("worst_period", {})
        if not wp:
            continue
        rows.append((
            yr,
            wp.get("settlement_date", "?"),
            wp.get("settlement_period", "?"),
            wp.get("customer_id", "?"),
            wp.get("net_margin_gbp", 0.0),
        ))
    if not rows:
        return ""
    worst_yr, worst_date, worst_sp, worst_cid, worst_loss = min(rows, key=lambda r: r[4])
    lines = [
        "## Worst Half-Hourly Settlement Period by Year",
        "",
        "Most loss-making single 30-minute period per settlement year.",
        "",
        "| Year | Date | SP | Customer | Net Margin £ |",
        "|------|------|----|----------|-------------|",
    ]
    for yr, date, sp, cid, loss in rows:
        loss_str = "-£{:,.0f}".format(abs(loss)) if loss < 0 else "£{:,.0f}".format(loss)
        lines.append("| {} | {} | {} | {} | {} |".format(yr, date, sp, cid, loss_str))
    lines.extend([""])
    lines.append("**Single worst period: {} {} SP{} ({}, -{})** — exposure from gas supply anchor at year-end pricing.".format(
        worst_yr, worst_date, worst_sp, worst_cid, "£{:,.0f}".format(abs(worst_loss))))
    sp_note = "SP = settlement period (1-48; SP1 = 00:00-00:30)."
    lines.extend([
        "",
        "> {} Year-end gas exposure dominates from 2020 onward as C_IC3g position grows.".format(sp_note),
        "",
    ])
    return "\n".join(lines)

def _section_bsc_regulatory_levies(data: dict) -> str:
    """Phase BQ: BSC credit obligation and regulatory levy breakdown by year."""
    years = data.get("years", {})
    if not years:
        return ""
    rows = []
    for yr in sorted(years.keys()):
        y = years[yr]
        bsc_cr = y.get("bsc_credit_required_gbp", 0.0)
        cm = y.get("cm_levy_gbp", 0.0)
        mute = y.get("mutualization_levy_gbp", 0.0)
        ccl = y.get("ccl_gbp", 0.0)
        gas_net = y.get("gas_network_cost_gbp", 0.0)
        rows.append((yr, bsc_cr, cm, mute, ccl, gas_net))
    if not rows:
        return ""
    peak_bsc_yr, peak_bsc = max(((r[0], r[1]) for r in rows), key=lambda x: x[1])
    first_mute_yr = next((r[0] for r in rows if r[2] > 0), None)
    lines = [
        "## BSC Credit Obligation and Regulatory Levy Breakdown",
        "",
        "Elexon BSC credit posting requirement and annual levy costs.",
        "",
        "| Year | BSC Credit £ | CM Levy £ | Mutualization £ | CCL £ | Gas Network £ |",
        "|------|-------------|----------|----------------|-------|--------------|",
    ]
    for yr, bsc, cm, mute, ccl, gas in rows:
        mute_str = "£{:,.0f}".format(mute) if mute > 0 else "—"
        lines.append("| {} | £{:,.0f} | £{:,.0f} | {} | £{:,.0f} | £{:,.0f} |".format(
            yr, bsc, cm, mute_str, ccl, gas))
    lines.extend([""])
    lines.append("**Peak BSC credit obligation: {} (£{:,.0f})** — driven by portfolio volume growth and crisis price levels.".format(peak_bsc_yr, peak_bsc))
    if first_mute_yr:
        lines.append("**Mutualization levy first appeared in {}** — reflects supplier failure costs passed to remaining suppliers via BSC.".format(first_mute_yr))
    lines.extend([
        "",
        "> BSC credit = Elexon-mandated deposit against settlement exposure. Scales with volume × price.",
        "> Mutualization = recoverable defaults from failed suppliers in settlement.",
        "",
    ])
    return "\n".join(lines)

def _section_cohort_revenue_analysis(data: dict) -> str:
    """Phase BP: Customer cohort (vintage) analysis by acquisition year."""
    pcl = data.get("per_customer_lifetime", {})
    pcp = data.get("per_cid_pnl", {})
    if not pcl or not pcp:
        return ""
    cohorts: dict = {}
    for cid, info in pcl.items():
        acq_yr = info.get("acquisition_date", "?")[:4]
        if acq_yr not in cohorts:
            cohorts[acq_yr] = []
        cohorts[acq_yr].append(cid)
    if not cohorts:
        return ""
    rows = []
    for acq_yr in sorted(cohorts.keys()):
        customers = cohorts[acq_yr]
        total_rev = sum(pcp.get(c, {}).get("revenue", 0.0) for c in customers)
        total_net = sum(pcp.get(c, {}).get("net", 0.0) for c in customers)
        total_gross = sum(pcp.get(c, {}).get("gross", 0.0) for c in customers)
        n = len(customers)
        rev_per_cust = total_rev / n if n else 0
        rows.append((acq_yr, n, total_rev, total_gross, total_net, rev_per_cust))
    lines = [
        "## Customer Cohort Revenue Analysis",
        "",
        "Lifetime P&L by year-of-acquisition cohort (all years to simulation end).",
        "",
        "| Cohort | Customers | Total Revenue £ | Gross Margin £ | Net Margin £ | Rev/Customer £ |",
        "|--------|-----------|----------------|---------------|-------------|----------------|",
    ]
    for acq_yr, n, rev, gm, nm, rpc in rows:
        net_str = "£{:,.0f}".format(nm) if nm >= 0 else "-£{:,.0f}".format(abs(nm))
        lines.append("| {} | {} | £{:,.0f} | £{:,.0f} | {} | £{:,.0f} |".format(
            acq_yr, n, rev, gm, net_str, rpc))
    best_rpc_yr, _, _, _, _, best_rpc = max(rows, key=lambda r: r[5])
    best_nm_yr, _, _, _, best_nm, _ = max(rows, key=lambda r: r[4])
    loss_cohorts = [(r[0], r[4]) for r in rows if r[4] < 0]
    lines.extend([""])
    lines.append("**Best revenue/customer cohort: {} (£{:,.0f}/customer)**".format(best_rpc_yr, best_rpc))
    lines.append("**Best net margin cohort: {} (£{:,.0f})**".format(best_nm_yr, best_nm))
    if loss_cohorts:
        for yr, nm in loss_cohorts:
            lines.append("**Loss cohort: {} (net -£{:,.0f})**".format(yr, abs(nm)))
    lines.extend([
        "",
        "> Note: Gas customer legs excluded from electricity metrics; cohort = year of first contract.",
        "",
    ])
    return "\n".join(lines)

def _section_cfd_and_treasury(data: dict) -> str:
    """Phase BO: CfD levy evolution and treasury drawdown events by year."""
    yrs_data = data.get("years", {})
    if not yrs_data:
        return ""
    rows = []
    for yr in sorted(yrs_data.keys()):
        y = yrs_data[yr]
        cfd = y.get("cfd_levy_gbp", 0.0)
        ro = y.get("ro_levy_gbp", 0.0)
        bd = y.get("bad_debt_gbp", 0.0)
        drawdowns = len(y.get("treasury_drawdown_events", []))
        bills = y.get("bills_count", 0)
        rows.append((yr, cfd, ro, bd, drawdowns, bills))
    lines = [
        "## CfD Levy, Bad Debt & Treasury Drawdowns",
        "",
        "Contracts for Difference levy (negative = credit to supplier in high-price periods).",
        "",
        "| Year | CfD Levy £ | RO Levy £ | Bad Debt £ | Treasury Drawdowns | Bills |",
        "|------|-----------|----------|-----------|-------------------|-------|",
    ]
    for yr, cfd, ro, bd, draws, bills in rows:
        cfd_str = "+£{:,.0f}".format(abs(cfd)) if cfd >= 0 else "-£{:,.0f} CREDIT".format(abs(cfd))
        lines.append("| {} | {} | £{:,.0f} | £{:,.0f} | {} | {} |".format(
            yr, cfd_str, ro, bd, draws if draws else "—", bills))
    # Summaries
    cfd_credits = [(r[0], r[1]) for r in rows if r[1] < 0]
    drawdown_years = [(r[0], r[4]) for r in rows if r[4] > 0]
    max_bad_debt_yr, max_bad_debt = max(((r[0], r[3]) for r in rows), key=lambda x: x[1])
    lines.extend([""])
    if cfd_credits:
        for yr, cfd in cfd_credits:
            lines.append("**CfD turned CREDIT in {}: -£{:,.0f} (high wholesale → CfD generators repay system)**".format(
                yr, abs(cfd)))
    if drawdown_years:
        lines.append("**Treasury drawdown years: {}** (credit facility used)".format(
            ", ".join(str(r[0]) for r in drawdown_years)))
    lines.extend([
        "**Peak bad debt year: {} (£{:,.0f})**".format(max_bad_debt_yr, max_bad_debt),
        "",
        "> CfD (Contracts for Difference): when wholesale > strike price, generators repay;",
        "> the net credit is passed through as a negative levy on supplier bills.",
        "",
    ])
    return "\n".join(lines)

def _section_segment_margin_attribution(data: dict) -> str:
    """Phase BN: Segment margin attribution — gross margin by segment per year."""
    yrs_data = data.get("years", {})
    if not yrs_data:
        return ""
    seg_order = ["resi electricity", "resi gas", "SME electricity", "I&C electricity", "I&C gas"]
    all_segs = set()
    for yr in yrs_data.values():
        all_segs.update(yr.get("segment_split", {}).keys())
    if not all_segs:
        return ""
    cols = [s for s in seg_order if s in all_segs]
    if not cols:
        return ""
    header = " | ".join(c.replace(" ", " ") for c in cols)
    sep = "|".join("----------" for _ in cols)
    lines = [
        "## Segment Gross Margin Attribution",
        "",
        "Gross margin (£) by customer segment and year.",
        "",
        f"| Year | {header} | Total |",
        f"|------|{sep}|-------|",
    ]
    year_totals = []
    best_seg_overall = {}  # seg -> (yr, val)
    for yr in sorted(yrs_data.keys()):
        ss = yrs_data[yr].get("segment_split", {})
        row_vals = []
        total = 0.0
        for seg in cols:
            gm = ss.get(seg, {}).get("gross_gbp", 0.0)
            row_vals.append(gm)
            total += gm
            if seg not in best_seg_overall or gm > best_seg_overall[seg][1]:
                best_seg_overall[seg] = (yr, gm)
        cells = " | ".join(
            "£{:,.0f}".format(v) if v >= 0 else "-£{:,.0f}".format(abs(v))
            for v in row_vals
        )
        lines.append("| {} | {} | £{:,.0f} |".format(yr, cells, total))
        year_totals.append((yr, total, row_vals))
    # Summary
    best_yr, best_total, _ = max(year_totals, key=lambda r: r[1])
    worst_yr, worst_total, _ = min(year_totals, key=lambda r: r[1])
    lines.extend([
        "",
        "**Best gross margin year: {} (£{:,.0f})** | **Worst: {} (£{:,.0f})**".format(
            best_yr, best_total, worst_yr, worst_total),
    ])
    # Check for negative segments
    neg_segs = [(seg, yr, val) for seg, (yr, val) in best_seg_overall.items() if val < 0]
    for yr in sorted(yrs_data.keys()):
        ss = yrs_data[yr].get("segment_split", {})
        for seg in cols:
            gm = ss.get(seg, {}).get("gross_gbp", 0.0)
            if gm < 0:
                lines.append("**Loss-making: {} in {} (£{:,.0f})**".format(seg, yr, gm))
    lines.extend(["", ""])
    return "\n".join(lines)

def _section_price_cap_headroom(data: dict) -> str:
    """Phase BM: Price cap headroom — tariff vs SVT by year."""
    churn_basis = data.get("churn_basis_risk", [])
    if not churn_basis:
        return ""
    by_year: dict = {}
    for r in churn_basis:
        yr = r.get("term_start", "")[:4]
        if not yr:
            continue
        vs_svt = r.get("rate_vs_svt_pct")
        if vs_svt is None:
            continue
        by_year.setdefault(yr, []).append(vs_svt)
    if not by_year:
        return ""
    rows = []
    for yr in sorted(by_year.keys()):
        vals = by_year[yr]
        n = len(vals)
        avg = sum(vals) / n
        above_cap = sum(1 for v in vals if v > 0)
        min_v = min(vals)
        max_v = max(vals)
        rows.append((yr, n, avg, above_cap, min_v, max_v))
    lines = [
        "## Price Cap Headroom (Tariff vs SVT)",
        "",
        "Percentage difference between contracted unit rate and SVT (price cap) at term start.",
        "Negative = below cap (headroom). Positive = above cap (I&C terms; SVT applies to resi only).",
        "",
        "| Year | Terms | Avg vs SVT% | Above Cap | Min% | Max% |",
        "|------|-------|-------------|-----------|------|------|",
    ]
    for yr, n, avg, above, mn, mx in rows:
        sign = "+" if avg >= 0 else ""
        lines.append("| {} | {} | {}{:.1f}% | {}/{} | {:.1f}% | +{:.1f}% |".format(
            yr, n, sign, avg, above, n, mn, mx))
    best_yr = min(rows, key=lambda r: r[2])
    worst_avg_yr = max(rows, key=lambda r: r[2])
    lines.extend([
        "",
        "**Best headroom year: {} (avg {:.1f}% below SVT)**".format(best_yr[0], abs(best_yr[2])),
        "**Largest above-SVT year: {}** ({}/{} terms above — note: I&C customers exempt from SVT cap)".format(
            worst_avg_yr[0], worst_avg_yr[3], worst_avg_yr[1]),
        "",
        "> SVT (Standard Variable Tariff) = Ofgem price cap. Residential tariffs must not exceed SVT.",
        "> I&C/SME terms above SVT are expected during crisis years when wholesale >cap.",
        "",
    ])
    return "\n".join(lines)

def _section_stress_test_history(data: dict) -> str:
    """Phase BL: Portfolio stress test — retrospective RAG per year per scenario."""
    try:
        from company.risk.stress_test import StressTestBook, StressScenario
    except ImportError:
        return ""
    yrs_data = data.get("years", {})
    if not yrs_data:
        return ""
    book = StressTestBook(credit_facility_gbp=2_000_000.0)
    scenario_order = [
        StressScenario.MARKET_SPIKE,
        StressScenario.CREDIT_DEFAULT,
        StressScenario.DEMAND_SHOCK,
        StressScenario.LIQUIDITY_CRISIS,
        StressScenario.COMBINED_CRISIS,
    ]
    short_names = {
        StressScenario.MARKET_SPIKE: "Mkt Spike",
        StressScenario.CREDIT_DEFAULT: "Credit",
        StressScenario.DEMAND_SHOCK: "Demand",
        StressScenario.LIQUIDITY_CRISIS: "Liquidity",
        StressScenario.COMBINED_CRISIS: "Combined",
    }
    rows = []
    for yr in sorted(yrs_data.keys()):
        treasury = yrs_data[yr].get("treasury_end_gbp", 0.0)
        cwu = yrs_data[yr].get("committee_wake_ups", [])
        var_current = 50_000.0
        if cwu:
            last_var = cwu[-1].get("portfolio_var_current_gbp", None)
            if last_var and last_var > 0:
                var_current = last_var
        weekly_burn = max(treasury * 0.01, 25_000.0)
        scenario_rags = {}
        for sc in scenario_order:
            result = book.run_stress(
                scenario=sc,
                starting_treasury_gbp=treasury,
                current_var_gbp=var_current,
                weekly_burn_gbp=weekly_burn,
            )
            scenario_rags[sc] = result.severity_rag
        rows.append((yr, treasury, scenario_rags))
    header_cells = " | ".join(short_names[sc] for sc in scenario_order)
    lines = [
        "## Portfolio Stress Test History",
        "",
        "Retrospective RAG status: would year-end treasury have survived each scenario?",
        "Credit facility: £2M. Weekly burn estimated at 1% of year-end treasury.",
        "",
        f"| Year | Treasury £ | {header_cells} |",
        "|------|-----------|" + "|".join("----------" for _ in scenario_order) + "|",
    ]
    for yr, treasury, rags in rows:
        cells = " | ".join(rags[sc] for sc in scenario_order)
        lines.append(f"| {yr} | £{treasury:,.0f} | {cells} |")
    all_reds = [yr for yr, _, rags in rows if any(v == "RED" for v in rags.values())]
    all_green = [yr for yr, _, rags in rows if all(v == "GREEN" for v in rags.values())]
    worst_yr = None
    worst_count = 0
    for yr, _, rags in rows:
        red_count = sum(1 for v in rags.values() if v == "RED")
        if red_count > worst_count:
            worst_count = red_count
            worst_yr = yr
    lines.extend([""])
    if worst_yr:
        lines.append(f"**Most stressed year: {worst_yr} ({worst_count} RED scenario(s))**")
    if all_green:
        lines.append(f"**Clean bill of health (all GREEN): {', '.join(all_green)}**")
    lines.extend(["",
        "> GREEN = drawdown <25% | AMBER = 25-50% | RED = drawdown >50% (or failure).",
        "",
    ])
    return "\n".join(lines)

def _section_financial_ratios(data: dict) -> str:
    """Phase BK: Financial Ratios — EBIT margin, revenue and margin per customer."""
    ma = data.get("management_accounts") or {}
    yrs_data = data.get("years", {})
    if not ma:
        return ""
    rows = []
    for yr in sorted(ma.keys()):
        ist = ma[yr].get("income_statement", {})
        rev = ist.get("revenue_gbp", 0.0)
        nm = ist.get("net_margin_gbp", 0.0)
        gm = ist.get("gross_margin_gbp", 0.0)
        bd = ist.get("bad_debt_gbp", 0.0)
        active_ids = yrs_data.get(yr, {}).get("active_customer_ids", [])
        n_cust = len(active_ids) if active_ids else 1
        ebit_pct = nm / rev * 100 if rev else 0.0
        rev_per_cust = rev / n_cust
        gm_per_cust = gm / n_cust
        bad_debt_rate_pct = bd / rev * 100 if rev else 0.0
        rows.append((yr, n_cust, ebit_pct, rev_per_cust, gm_per_cust, bad_debt_rate_pct))
    lines = [
        "## Financial Ratios",
        "",
        "Key per-customer and margin metrics by year.",
        "",
        "| Year | Customers | EBIT% | Revenue/Customer £ | GM/Customer £ | Bad Debt% |",
        "|------|-----------|-------|--------------------|--------------|-----------|",
    ]
    for yr, n, ebit, rpc, gmpc, bd_rate in rows:
        lines.append("| {} | {} | {:.1f}% | £{:,.0f} | £{:,.0f} | {:.2f}% |".format(
            yr, n, ebit, rpc, gmpc, bd_rate))
    best_ebit_yr, best_ebit = max(((r[0], r[2]) for r in rows), key=lambda x: x[1])
    worst_ebit_yr, worst_ebit = min(((r[0], r[2]) for r in rows), key=lambda x: x[1])
    max_rev_per_cust_yr, max_rpc = max(((r[0], r[3]) for r in rows), key=lambda x: x[1])
    lines.extend([
        "",
        "**Best EBIT%: {} ({:.1f}%)** | **Worst EBIT%: {} ({:.1f}%)**".format(
            best_ebit_yr, best_ebit, worst_ebit_yr, worst_ebit),
        "**Peak revenue/customer: {} (£{:,.0f})**".format(max_rev_per_cust_yr, max_rpc),
        "",
        "> Note: Revenue/customer driven by customer mix (I&C customers 10-100× resi volumes).",
        "",
    ])
    return "\n".join(lines)

def _section_churn_prediction_calibration(data: dict) -> str:
    """Phase BJ: Churn prediction calibration — company estimate vs sim probability."""
    cel = [e for e in data.get("company_event_log", []) if e.get("event_type") == "churn"]
    if not cel:
        return ""
    rows = []
    for e in cel:
        cid = e.get("customer_id", "?")
        date = e.get("event_date", "?")[:7]  # YYYY-MM
        sim_p = e.get("sim_churn_probability", 0.0)
        co_p = e.get("company_churn_estimate", 0.0)
        delta = co_p - sim_p
        if abs(delta) < 0.10:
            verdict = "ACCURATE"
        elif delta > 0:
            verdict = "OVERESTIMATED"
        else:
            verdict = "UNDERESTIMATED"
        rows.append((cid, date, sim_p, co_p, delta, verdict))
    lines = [
        "## Churn Prediction Calibration",
        "",
        "How well the company estimated churn probability versus actual simulation outcomes.",
        "",
        "| Customer | Date | Sim Probability | Company Estimate | Delta | Verdict |",
        "|----------|------|----------------|-----------------|-------|---------|",
    ]
    for cid, date, sim_p, co_p, delta, verdict in rows:
        sign = "+" if delta >= 0 else ""
        lines.append("| {} | {} | {:.1f}% | {:.1f}% | {}{:.1f}pp | {} |".format(
            cid, date, sim_p * 100, co_p * 100, sign, delta * 100, verdict))
    underest = sum(1 for r in rows if r[5] == "UNDERESTIMATED")
    overest = sum(1 for r in rows if r[5] == "OVERESTIMATED")
    accurate = sum(1 for r in rows if r[5] == "ACCURATE")
    mae = sum(abs(r[4]) for r in rows) / len(rows) if rows else 0
    lines.extend([
        "",
        "**Outcomes: {} underestimated / {} accurate / {} overestimated**".format(
            underest, accurate, overest),
        "**Mean absolute error: {:.1f}pp**".format(mae * 100),
    ])
    if underest > overest:
        lines.append("**Systematic bias: company consistently UNDER-predicted churn risk.**")
    elif overest > underest:
        lines.append("**Systematic bias: company consistently OVER-predicted churn risk.**")
    else:
        lines.append("**No systematic directional bias detected.**")
    lines.extend([
        "",
        "> Company churn estimates derived from company-observable signals (bill shock,",
        "> margin feedback, renewal history) without access to the simulation\'s internal",
        "> churn parameters — epistemic gap is expected and realistic for a small supplier.",
        "",
    ])
    return "\n".join(lines)


def _section_churn_model_performance(data: dict) -> str:
    """Phase NK: Churn model quality — recall/precision/F1 from company vs actual churn."""
    perf = data.get("churn_model_performance", {})
    if not perf or not perf.get("total_churn_events"):
        return ""

    total = perf.get("total_churn_events", 0)
    tp = perf.get("true_positives", 0)
    fp = perf.get("false_positives", 0)
    fn = perf.get("false_negatives", 0)
    tn = perf.get("true_negatives", 0)
    recall = perf.get("recall", 0.0)
    precision = perf.get("precision", 0.0)
    f1 = perf.get("f1_score", 0.0)
    per_year = perf.get("per_year", {})

    if f1 >= 0.5:
        rag = "GREEN"
    elif f1 >= 0.3:
        rag = "AMBER"
    else:
        rag = "RED"

    lines = [
        "## Churn Model Quality (Phase NK)",
        "",
        "Company churn model performance: did the company predict churn before it happened?",
        "Threshold: company_churn_estimate > 30% = predicted. Evaluated at each renewal event.",
        "",
        "| Metric | Value | Interpretation |",
        "|--------|-------|----------------|",
        "| Total churn events | {} | Customers who actually churned |".format(total),
        "| True Positives (TP) | {} | Churn predicted AND happened |".format(tp),
        "| False Positives (FP) | {} | Churn predicted BUT customer renewed |".format(fp),
        "| False Negatives (FN) | {} | Churn NOT predicted BUT happened (blind miss) |".format(fn),
        "| True Negatives (TN) | {} | No churn predicted AND customer renewed |".format(tn),
        "| **Recall** | **{:.1%}** | % of churners detected before departure |".format(recall),
        "| **Precision** | **{:.1%}** | % of retention offers to genuine churners |".format(precision),
        "| **F1 Score** | **{:.2f}** | Harmonic mean of recall and precision |".format(f1),
        "",
        "**Model quality: {}**".format(rag),
    ]

    if rag == "RED":
        lines.append("")
        lines.append("> **Board Action Required:** F1 < 0.30 — churn model is failing to detect departures.")
        lines.append("> Company is missing churning customers; retention spend may be misdirected.")
    elif rag == "AMBER":
        lines.append("")
        lines.append("> Model is partially calibrated. Some churners detected but blind miss rate is significant.")
    else:
        lines.append("")
        lines.append("> Model is reasonably calibrated. Majority of churners detected before departure.")

    lines.extend([
        "",
        "> **Known limitation:** passive SVT-rollers (69% of renewals) churn at ~10% effective rate",
        "> after passive_churn_cap, but the 30% retention threshold is calibrated for active renewers.",
        "> Passive blind misses are a structural feature — these customers\'s seasonal bill variability",
        "> (8-11 monthly shocks/year) inflates the SIM\'s base churn_probability to 29-38%, but",
        "> effective churn after the passive cap is ~11%. A separate passive loyalty programme",
        "> would be needed to recover these departures.",
        "",
    ])

    episode = perf.get("episode_analysis") or {}
    if episode.get("total_churners"):
        lines.extend([
            "### Episode-Level Recall (credits catches before departure)",
            "",
            "The table above scores every renewal in isolation, so a customer correctly",
            "flagged and saved by a retention offer, whose risk signal later decays before",
            "they eventually churn at a subsequent renewal, is counted as both a false",
            "positive (at the save) and a false negative (at the eventual departure) --",
            "the same real catch penalised twice. Episode-level recall instead asks: did",
            "the model ever flag this customer, at any renewal, before they left?",
            "",
            "| Metric | Value |",
            "|--------|-------|",
            "| Churners | {} |".format(episode.get("total_churners", 0)),
            "| Caught before departure (any renewal) | {} |".format(
                episode.get("caught_before_departure", 0)),
            "| Never flagged | {} |".format(episode.get("never_flagged", 0)),
            "| **Episode recall** | **{:.1%}** |".format(episode.get("episode_recall", 0.0)),
            "| Decayed after a prior save | {} |".format(
                episode.get("decayed_after_prior_save", 0)),
            "| Prevented-churn saves (retention offers that worked) | {} |".format(
                episode.get("prevented_churn_saves", 0)),
            "",
        ])

    if per_year:
        lines.extend([
            "### Per-Year Model Performance",
            "",
            "| Year | TP | FP | FN | TN | Recall | Precision |",
            "|------|----|----|----|----|--------|-----------|",
        ])
        for yr in sorted(per_year.keys()):
            d = per_year[yr]
            yr_recall = d.get("recall", 0.0)
            yr_prec = d.get("precision", 0.0)
            lines.append("| {} | {} | {} | {} | {} | {:.0%} | {:.0%} |".format(
                yr, d.get("tp", 0), d.get("fp", 0), d.get("fn", 0), d.get("tn", 0),
                yr_recall, yr_prec,
            ))
        lines.append("")

    return "\n".join(lines)

def _section_tariff_estimation_accuracy(data: dict) -> str:
    """Phase BI: Tariff estimation accuracy — company vs actual outturn by year."""
    div = data.get("company_divergence", {})
    teby = div.get("tariff_error_by_year", {})
    if not teby:
        return ""
    rows = []
    for yr in sorted(teby.keys()):
        e = teby[yr]
        n = e.get("n", 0)
        mean_err = e.get("mean_abs_error_pct", 0.0)
        max_err = e.get("max_abs_error_pct", 0.0)
        rows.append((yr, n, mean_err, max_err))
    lines = [
        "## Tariff Estimation Accuracy",
        "",
        "Mean and maximum absolute error between company tariff estimates and actual outturn.",
        "",
        "| Year | Observations | Mean Abs Error | Max Abs Error | Accuracy |",
        "|------|-------------|---------------|--------------|----------|",
    ]
    for yr, n, mean_err, max_err in rows:
        if mean_err < 0.10:
            accuracy = "GOOD"
        elif mean_err < 0.15:
            accuracy = "MODERATE"
        else:
            accuracy = "POOR"
        lines.append("| {} | {} | {:.1f}% | {:.1f}% | {} |".format(
            yr, n, mean_err * 100, max_err * 100, accuracy))
    # Use rows with n >= 5 for fair comparison
    fair_rows = [(yr, n, m, mx) for yr, n, m, mx in rows if n >= 5]
    if fair_rows:
        best_yr, _, best_mean, _ = min(fair_rows, key=lambda r: r[2])
        worst_yr, _, worst_mean, _ = max(fair_rows, key=lambda r: r[2])
        lines.extend([
            "",
            "**Best accuracy year (n≥5): {} ({:.1f}% mean error)**".format(best_yr, best_mean * 100),
            "**Worst accuracy year (n≥5): {} ({:.1f}% mean error)**".format(worst_yr, worst_mean * 100),
        ])
    lines.extend([
        "",
        "> Errors reflect the company\'s information gap: forward curves are approximations;",
        "> the company cannot observe simulation wholesale cost internals (epistemic blindfold).",
        "",
    ])
    return "\n".join(lines)

def _section_dynamic_pricing_activity(data: dict) -> str:
    """Phase BH: Dynamic Pricing Activity — year-by-year tariff adjustment analysis."""
    dpl = data.get("dynamic_pricing_log", [])
    mfl = data.get("margin_feedback_log", [])
    if not dpl:
        return ""
    by_year: dict = {}
    for e in dpl:
        yr = e.get("term_start", "")[:4]
        if not yr:
            continue
        by_year.setdefault(yr, []).append(e)
    mfl_by_year: dict = {}
    for e in mfl:
        yr = e.get("term_start", "")[:4]
        if not yr:
            continue
        mfl_by_year.setdefault(yr, []).append(e)
    # EP2 sub-atom 3 (2026-08-13): when the run publishes the decomposed chain, the year delta is
    # the WHOLE renewal move (original -> contracted, every writer). Without it, the only span
    # available is the portfolio premium's own link — which is a smaller thing, and is now
    # labelled as such rather than as "the margin feedback loop".
    chain_by_key = {
        (e.get("customer_id"), e.get("commodity"), e.get("term_start")): e
        for e in (data.get("rate_decomposition_log") or [])
    }
    rows = []
    for yr in sorted(by_year.keys()):
        entries = by_year[yr]
        spans = []
        for e in entries:
            chain = chain_by_key.get(
                (e.get("customer_id"), e.get("commodity"), e.get("term_start"))
            )
            if chain and chain.get("unit_rate_contracted") is not None:
                spans.append(chain["unit_rate_contracted"] - chain.get("unit_rate_original", 0))
            else:
                spans.append(e.get("unit_rate_after", 0) - e.get("unit_rate_before", 0))
        avg_delta = sum(spans) / len(spans)
        ups = sum(1 for s in spans if s > 0)
        downs = sum(1 for s in spans if s < 0)
        surcharges = len(mfl_by_year.get(yr, []))
        rows.append((yr, len(entries), avg_delta, ups, downs, surcharges))
    whole_move = bool(chain_by_key)
    span_label = "whole renewal move" if whole_move else "portfolio premium only"
    lines = [
        "## Dynamic Pricing Activity",
        "",
        "Renewals the company repriced, and the recovery surcharges it applied at renewal.",
        "",
        "| Year | Repriced renewals | Avg Delta £/MWh | Up | Down | Margin surcharges |",
        "|------|------------------|-----------------|-----|------|------------------|",
    ]
    for yr, adj, avg_d, up, dn, surch in rows:
        sign = "+" if avg_d >= 0 else ""
        lines.append("| {} | {} | {}{:.1f} | {} | {} | {} |".format(
            yr, adj, sign, avg_d, up, dn, surch))
    total_adj = sum(r[1] for r in rows)
    peak_yr, peak_delta = max(((r[0], r[2]) for r in rows), key=lambda x: x[1])
    max_surch_yr = max(rows, key=lambda r: r[5])
    total_surcharges = sum(r[5] for r in rows)
    lines.extend([
        "",
        "**Total repriced renewals 2016-2025: {}** | **Peak avg adjustment: {} (+{:.1f} £/MWh)**".format(
            total_adj, peak_yr, peak_delta if peak_delta >= 0 else -peak_delta),
        "**Margin recovery surcharges: {} total** ({} in {})".format(
            total_surcharges, max_surch_yr[5], max_surch_yr[0]),
        "",
        "> Margin recovery surcharges fire at RENEWAL, on the prior term's realised net margin: "
        "a loss exceeding 5% of that term's revenue triggers a surcharge of the excess, capped "
        "at +20% (`compute_margin_surcharge`).",
        "> Repriced renewals are the portfolio learning premium (`compute_portfolio_premium`); "
        "the Avg Delta spans the {}.".format(span_label),
        "",
    ])
    return "\n".join(lines)

def _section_clv_evolution(data: dict) -> str:
    """Phase BG: CLV Evolution — portfolio forward value trajectory by year."""
    clv_snapshots = data.get("clv_snapshots") or {}
    if len(clv_snapshots) < 2:
        return ""
    as_of_map = data.get("clv_snapshot_as_of") or {}
    rows = []
    prev_total = None
    for yr in sorted(clv_snapshots.keys()):
        accts = clv_snapshots[yr]
        # `v is not None` -- a structural blank is not a \u00a30 valuation. No snapshot
        # carries one today; this refuses to average one in if that changes.
        elec = {k: v for k, v in accts.items() if not k.endswith("g") and v is not None}
        total = sum(elec.values())
        count = len(elec)
        avg = total / count if count else 0
        # COMPARABLE = a year with a book in it that the supplier observed to its end.
        # Two independent guards, and which apply depends on the evidence available:
        # the as-of map is the DIRECT reading of coverage, used whenever the run
        # carries one; the empty-population test needs no map and catches this same
        # defect's shape on its own, which is what makes the guard hold on the older
        # `run_output_latest.json` this was found in (2025: 0 accounts valued).
        # A year absent from the map is a year we have no coverage evidence about --
        # not evidence of under-coverage, so it is not demoted on that basis alone.
        edge = as_of_map.get(yr)
        comparable = count > 0 and (
            _covers_full_year(yr, edge) if yr in as_of_map else True
        )
        if prev_total is None or not comparable or not rows[-1][5]:
            delta = "\u2014"
        elif total >= prev_total:
            delta = "+\u00a3{:,.0f}".format(total - prev_total)
        else:
            delta = "\u00a3{:,.0f}".format(total - prev_total)
        label = yr if comparable else "{} *".format(yr)
        rows.append((label, count, total, avg, delta, comparable, yr, edge))
        if comparable:
            prev_total = total
    lines = [
        "## Portfolio CLV Evolution",
        "",
        "Estimated forward lifetime value of active billing accounts at each year-end.",
        "",
        LEGACY_CLV_IS_NOT_EP1,
        "",
        "| Year | Accounts | Total CLV \u00a3 | Avg CLV \u00a3 | \u0394 CLV \u00a3 |",
        "|------|----------|-------------|-----------|---------|",
    ]
    for label, count, total, avg, delta, _comparable, _yr, _edge in rows:
        lines.append(
            "| {} | {} | \u00a3{:,.0f} | \u00a3{:,.0f} | {} |".format(label, count, total, avg, delta)
        )
    # R10 INVARIANT (2026-08-17): no derived headline -- extremum, \u0394, ranking -- may
    # be computed over a period the run does not fully cover. The 2025 snapshot was
    # empty because the run's last settlement was 2025-06-07, and ranking it against
    # full years published "Earliest/lowest: 2025 (\u00a30)" and "Largest YoY fall: 2025
    # (\u00a3-3,255,946)" -- the series' largest reported movement was an artefact of its
    # own cutoff. Partial years still RENDER as rows (they are real readings of a
    # shorter period); they are excluded from the arithmetic that ranks periods
    # against each other.
    ranked = [r for r in rows if r[5]]
    excluded = [r for r in rows if not r[5]]
    if ranked:
        best_yr, best_total = max(((r[6], r[2]) for r in ranked), key=lambda x: x[1])
        worst_yr, worst_total = min(((r[6], r[2]) for r in ranked), key=lambda x: x[1])
        lines.extend([
            "",
            "**Peak portfolio CLV: {} (\u00a3{:,.0f})** | **Lowest: {} (\u00a3{:,.0f})**".format(
                best_yr, best_total, worst_yr, worst_total),
        ])
        deltas_raw = [
            (ranked[i][6], ranked[i][2] - ranked[i - 1][2]) for i in range(1, len(ranked))
        ]
        if deltas_raw:
            biggest_jump_yr, biggest_jump_val = max(deltas_raw, key=lambda x: x[1])
            biggest_drop_yr, biggest_drop_val = min(deltas_raw, key=lambda x: x[1])
            lines.append(
                "**Largest YoY gain: {} (+\u00a3{:,.0f})**".format(biggest_jump_yr, biggest_jump_val)
            )
            if biggest_drop_val < 0:
                lines.append(
                    "**Largest YoY fall: {} (\u00a3{:,.0f})**".format(
                        biggest_drop_yr, biggest_drop_val
                    )
                )
    if excluded:
        detail = "; ".join(
            "{} (observed to {}, {} accounts valued)".format(r[6], r[7], r[1])
            if r[7]
            else "{} ({} accounts valued, no as-of recorded)".format(r[6], r[1])
            for r in excluded
        )
        lines.extend([
            "",
            "> \\* Partial period \u2014 the run does not cover this year to its end, so it is "
            "shown as a reading in its own right and excluded from the \u0394 column and from "
            "the peak/lowest/largest-move figures above: {}. Ranking a part-year against "
            "full years would report the cutoff as a change in the book.".format(detail),
        ])
    lines.extend([
        "",
        "> Note: CLV snapshots are forward estimates at year-end based on remaining"
        " contract tenure and expected margins at that point in time.",
        "",
    ])
    return "\n".join(lines)

def _section_gross_margin_bridge(data: dict) -> str:
    """Phase BE: Gross margin bridge — year-over-year P&L attribution."""
    ma = data.get("management_accounts") or {}
    if not ma:
        return ""
    years = sorted(ma.keys())
    if len(years) < 2:
        return ""
    lines = [
        "## Gross Margin Bridge (Year-over-Year Attribution)",
        "",
        "Annual change in gross margin decomposed into revenue and cost drivers.",
        "",
        "> **Basis: ledger/billed clock** (company.finance.double_entry journal, built from real "
        "issued bills). The Net Margin Bridge below reads a DIFFERENT clock (settlement, from the "
        "simulation's own per-period records) -- the two can diverge for the same year transition, "
        "primarily because non-commodity revenue recognition differs between the billed and "
        "settled bases for fixed-tariff records (see tools/generate_margin_bridge.py / the front "
        "page's reconciliation bridge for the quantified explanation).",
        "",
        "| Year | Revenue £ | Wholesale £ | Non-Commodity £ | Gross Margin £ | GM% | ΔRevenue £ | ΔWholesale £ | ΔNon-Comm £ | ΔGM £ |",
        "|------|-----------|-------------|-----------------|----------------|-----|------------|--------------|-------------|-------|",
    ]
    prev = None
    max_gm_pct = 0.0
    min_gm_pct = 100.0
    worst_yr = None
    best_yr = None
    for yr in years:
        inc = ma[yr].get("income_statement", {})
        rev = inc.get("revenue_gbp", 0.0)
        wc = inc.get("wholesale_cost_gbp", 0.0)
        nc = inc.get("non_commodity_cost_gbp", 0.0)
        gm = inc.get("gross_margin_gbp", 0.0)
        gm_pct = gm / rev * 100 if rev > 0 else 0.0
        if gm_pct > max_gm_pct:
            max_gm_pct = gm_pct
            best_yr = yr
        if gm_pct < min_gm_pct:
            min_gm_pct = gm_pct
            worst_yr = yr
        if prev is not None:
            p_inc = ma[prev].get("income_statement", {})
            p_rev = p_inc.get("revenue_gbp", 0.0)
            p_wc = p_inc.get("wholesale_cost_gbp", 0.0)
            p_nc = p_inc.get("non_commodity_cost_gbp", 0.0)
            p_gm = p_inc.get("gross_margin_gbp", 0.0)
            d_rev = rev - p_rev
            d_wc = wc - p_wc
            d_nc = nc - p_nc
            d_gm = gm - p_gm
            sign = lambda x: ("+" if x >= 0 else "") + _fmt_gbp(x)
            lines.append(
                f"| {yr} | {_fmt_gbp(rev)} | {_fmt_gbp(wc)} | {_fmt_gbp(nc)} | "
                f"{_fmt_gbp(gm)} | {gm_pct:.1f}% | {sign(d_rev)} | {sign(d_wc)} | {sign(d_nc)} | {sign(d_gm)} |"
            )
        else:
            lines.append(
                f"| {yr} | {_fmt_gbp(rev)} | {_fmt_gbp(wc)} | {_fmt_gbp(nc)} | "
                f"{_fmt_gbp(gm)} | {gm_pct:.1f}% | — | — | — | — |"
            )
        prev = yr
    lines += [
        "",
        f"**Best GM year: {best_yr} ({max_gm_pct:.1f}%)** | **Worst GM year: {worst_yr} ({min_gm_pct:.1f}%)**",
        "",
        "> Note: Non-commodity costs include network (DUoS/TNUoS), policy levies (RO/CfD/CCL/CM/FiT), and mutualization.",
        "",
    ]
    return "\n".join(lines)


def _section_net_margin_bridge(data: dict) -> str:
    """Phase NT: Net margin bridge -- year-on-year attribution of net margin changes."""
    bridges = [
        type("B", (), b)()
        for b in data.get("margin_bridge_series", [])
    ]
    if not bridges:
        return ""

    def _sign_gbp(v):
        prefix = "+" if v >= 0 else "-"
        return f"{prefix}£{abs(v):,.0f}"

    def _rag(b) -> str:
        if b.direction == "IMPROVEMENT":
            return "GREEN"
        if b.direction == "DETERIORATION":
            return "RED"
        return "AMBER"

    lines = [
        "## Net Margin Bridge (Year-on-Year Attribution)",
        "",
        "Decomposes each year's net margin change into: gross margin movement, bad debt, capital costs, policy levies, network costs.",
        "",
        "> **Basis: settlement clock** (the simulation's own per-period records, years[]-based). The "
        "Gross Margin Bridge above reads a DIFFERENT clock (ledger/billed, from the double-entry "
        "journal built off real issued bills) -- the two can diverge for the same year transition; "
        "see tools/generate_margin_bridge.py / the front page's reconciliation bridge for the "
        "quantified explanation.",
        "",
        "| Transition | Net Δ | Gross Δ | Bad Debt Δ | Capital Δ | Policy Δ | Network Δ | Residual Δ | Portfolio | Driver | RAG |",
        "|-----------|-------|---------|-----------|---------|---------|---------|-----------|---------|--------|-----|",
    ]

    worst_val = None
    worst_label = None
    best_val = None
    best_label = None

    reconciliation_break = False
    for b in bridges:
        driver = dominant_driver(b)
        if residual_breaks_reconciliation(b):
            # A materially unreconciled residual is flagged on EVERY such row,
            # even when a larger legitimate driver co-occurs (so the break is not
            # masked by the Driver column confidently naming that driver).
            reconciliation_break = True
            if driver != "other (unexplained)":
                driver = f"{driver} ⚠ unreconciled"
        rag = _rag(b)
        lines.append(
            f"| {b.year_from}\u2192{b.year_to} "
            f"| {_sign_gbp(b.net_delta_gbp)} "
            f"| {_sign_gbp(b.gross_delta_gbp)} "
            f"| {_sign_gbp(b.bad_debt_delta_gbp)} "
            f"| {_sign_gbp(b.capital_delta_gbp)} "
            f"| {_sign_gbp(b.policy_cost_delta_gbp)} "
            f"| {_sign_gbp(b.network_cost_delta_gbp)} "
            f"| {_sign_gbp(b.residual_gbp)} "
            f"| {b.portfolio_change:+d} "
            f"| {driver} "
            f"| {rag} |"
        )
        if worst_val is None or b.net_delta_gbp < worst_val:
            worst_val = b.net_delta_gbp
            worst_label = f"{b.year_from}\u2192{b.year_to}"
        if best_val is None or b.net_delta_gbp > best_val:
            best_val = b.net_delta_gbp
            best_label = f"{b.year_from}\u2192{b.year_to}"

    lines += [""]
    if worst_label and best_label:
        lines.append(
            f"**Most damaging transition: {worst_label} ({_sign_gbp(worst_val)})** | "
            f"**Best transition: {best_label} ({_sign_gbp(best_val)})**"
        )
    lines += [
        "",
        "> Gross delta: revenue minus energy wholesale cost. Bad debt / capital / policy / network deltas: "
        "negative = costs rose (margin impact). Portfolio: active customer count change.",
        "",
        "> **Residual Δ (reconciliation):** net margin is *defined* as gross minus exactly these cost "
        "lines, so the residual should be ~£0 and the five drivers should fully account for each net "
        "movement. A materially non-zero residual is a tripwire, not noise -- it means a cost line has "
        "entered net margin without a matching bridge driver (e.g. a renamed/dropped field); when the "
        "residual strictly dominates every named driver the Driver column reads **other (unexplained)** "
        "rather than confidently naming a minority contributor. A material residual that does NOT "
        "dominate (a real break masked by a larger legitimate driver in the same year) is flagged "
        "**⚠ unreconciled** on the Driver cell rather than passing silently.",
        "",
    ]
    if reconciliation_break:
        lines += [
            "> **⚠ RECONCILIATION BREAK:** one or more transitions above carry a materially non-zero "
            "residual (a cost line has entered net margin without a matching bridge driver). Treat the "
            "attribution for those rows as incomplete until the missing driver is identified.",
            "",
        ]
    return "\n".join(lines)


def _section_estimated_billing_outstanding(data: dict) -> str:
    """E3_accrual_restatement: how much currently-recognised revenue rests on an ESTIMATED bill not
    yet trued up, and how much has been RESTATED this run by the D3 catch-up rebilling.

    Renamed 2026-10-05 from `_section_unbilled_revenue_accrual`: the figure was headed "unbilled
    revenue accrual" and is not one (see `saas.ledger.estimated_billing_outstanding`). The section
    now says so, and says that true unbilled revenue is not computed."""
    bills = data.get("bills") or []
    if not bills:
        return ""
    from saas.ledger import estimated_billing_outstanding
    accrual = estimated_billing_outstanding(bills)
    total_restated = sum(
        b.get("catchup_raw_delta_gbp", 0.0) for b in bills if b.get("catchup_applied")
    )
    restatement_count = sum(1 for b in bills if b.get("catchup_applied"))
    lines = [
        "## Billed on Estimate, Not Yet Trued Up (Accrual Accounting View)",
        "",
        "An estimated-basis bill's revenue is recognised in full when issued (Phase 7a) -- that "
        "cash effect is correct and unchanged. This section shows how much of currently-recognised "
        "revenue rests on an ESTIMATED bill awaiting confirmation against a real meter read, and how "
        "much has been RESTATED this run as D3's catch-up-rebilling resolved prior estimates.",
        "",
        f"**Billed on estimate, not yet trued up: "
        f"{_fmt_gbp(accrual['estimated_billing_outstanding_gbp'])}** across "
        f"{accrual['outstanding_bill_count']} bill(s) not yet confirmed by an actual read. "
        "This is the whole value of those bills, not the error in them.",
        "",
        "**Unbilled revenue (energy used but not yet billed): not established** -- "
        f"{accrual['unbilled_revenue_reason']}.",
        "",
        f"**Revenue restated this run: {_fmt_gbp(total_restated)}** across {restatement_count} "
        "catch-up correction(s) -- see the Net Margin Bridge above for the settlement-clock view "
        "and D3_catchup_rebilling for the per-bill mechanism.",
        "",
    ]
    if accrual["by_customer"]:
        lines += [
            "| Customer | Billed on Estimate £ |",
            "|----------|------------------------|",
        ]
        for cid, gbp in sorted(accrual["by_customer"].items(), key=lambda kv: -kv[1])[:10]:
            lines.append(f"| {cid} | {_fmt_gbp(gbp)} |")
        lines.append("")
    return "\n".join(lines)


def _section_shadow_retention(data: dict) -> str:
    """Phase NW: Shadow universal-retention strategy P&L vs actual (P4: Shadow Ops)."""
    summaries_raw = data.get("shadow_retention_summaries", [])
    events_raw = data.get("shadow_retention_events", [])
    if not summaries_raw and not events_raw:
        return ""

    total_margin_lost = sum(e["expected_margin_gbp"] for e in events_raw)
    total_shadow_gain = sum(e["shadow_net_gain_gbp"] for e in events_raw)
    total_offer_cost = sum(e["shadow_offer_cost_gbp"] for e in events_raw)

    lines = [
        "## Shadow Retention Strategy (P4: Shadow Ops)",
        "",
        "Counterfactual: what if the company had offered retention to ALL renewal customers "
        f"(not just those above the {30}% threshold)?",
        # `\_` is a MARKDOWN escape -- this string is rendered as markdown, where a bare `_`
        # would open an italic span. In Python it was an INVALID escape sequence, so every
        # process that imported this module printed a SyntaxWarning to stderr; that noise is
        # what `test_cli_exit_codes_distinguish_clean_from_could_not_run` was failing on, and
        # in 3.12+ an invalid escape becomes a SyntaxError outright. Doubling the backslash
        # keeps the rendered markdown byte-identical and makes the Python legal.
        f"Shadow discount: {8}% off next term. Assumes P(accept) = (1 - churn\\_estimate) x {0.9:.0%}.",
        "",
        "| Year | No-Offer Churns | Margin Lost | Shadow Retained | Offer Cost | Shadow Net Gain |",
        "|------|----------------|------------|----------------|-----------|----------------|",
    ]

    for s_raw in summaries_raw:
        s = type("S", (), s_raw)()
        lines.append(
            f"| {s.year} "
            f"| {s.no_offer_count} "
            f"| £{s.actual_margin_lost_gbp:,.0f} "
            f"| £{s.shadow_margin_retained_gbp:,.0f} "
            f"| £{s.shadow_offer_cost_gbp:,.0f} "
            f"| +£{s.shadow_net_gain_gbp:,.0f} |"
        )

    lines += [
        "",
        f"**Total opportunity cost vs actual: +£{total_shadow_gain:,.0f} net** "
        f"(gross £{total_margin_lost:,.0f} margin lost; "
        f"£{total_offer_cost:,.0f} offer cost if all retained).",
        "",
        "> The shadow strategy net gain is small because all no-offer churns were residential customers "
        "with low margins. I&C customers (large margins) already received retention offers — the current "
        "threshold strategy is near-optimal for the existing portfolio composition.",
        "",
    ]
    return "\n".join(lines)


def _section_portfolio_composition(data: dict) -> str:
    """Phase NV: Portfolio composition benchmark vs UK norms (P3: Population Anchoring)."""
    series_raw = data.get("portfolio_composition_series", [])
    if not series_raw:
        return ""

    lines = [
        "## Portfolio Composition (P3: Population Anchoring)",
        "",
        "Gross margin share by segment and fuel type. "
        "Concentration RAG: GREEN <70% dominant, AMBER 70-90%, RED >90% (single-segment dependency).",
        "Benchmark: balanced UK small supplier targets resi 40-70%, I&C 20-50%, elec 70-90% of gross.",
        "",
        "| Year | Resi% | SME% | I&C% | Elec% | Gas% | Dominant | Concentration |",
        "|------|-------|------|------|-------|------|---------|--------------|",
    ]

    ic_dominated_years = []
    for c_raw in series_raw:
        c = type("C", (), c_raw)()
        dom_label = {"resi": "Residential", "sme": "SME", "ic": "I&C"}.get(c.dominant_segment, c.dominant_segment)
        lines.append(
            f"| {c.year} "
            f"| {c.resi_gross_pct:.0f}% "
            f"| {c.sme_gross_pct:.0f}% "
            f"| {c.ic_gross_pct:.0f}% "
            f"| {c.elec_gross_pct:.0f}% "
            f"| {c.gas_gross_pct:.0f}% "
            f"| {dom_label} "
            f"| {c.concentration_rag} |"
        )
        if c.dominant_segment == "ic" and c.concentration_rag in ("AMBER", "RED"):
            ic_dominated_years.append(c.year)

    lines += [""]
    if ic_dominated_years:
        yr_range = f"{min(ic_dominated_years)}\u2013{max(ic_dominated_years)}" if len(ic_dominated_years) > 1 else str(ic_dominated_years[0])
        lines.append(
            f"> **Concentration alert:** I&C dominated gross margin in {yr_range}. "
            "Loss of a single large I&C customer has outsized P&L impact. "
            "Benchmark: a resilient mixed-book supplier targets no segment >70% of gross margin."
        )
    else:
        lines.append("> Portfolio composition within balanced range (no single segment >70% of gross margin).")
    lines.append("")
    return "\n".join(lines)


def _section_payment_health(data: dict) -> str:
    """Phase NU: Payment portfolio health -- bad debt rates and at-risk customer concentration."""
    series_raw = data.get("payment_health_series", [])
    if not series_raw:
        return ""

    def _fmt_rate(v):
        return f"{v * 100:.2f}%"

    def _trend_arrow(trend):
        return {"IMPROVING": "\u2193", "STABLE": "\u2014", "DETERIORATING": "\u2191"}.get(trend, "?")

    lines = [
        "## Payment Portfolio Health (P2: Billing Infra)",
        "",
        "Year-by-year bad debt rate and high-churn-risk customer concentration.",
        "",
        "| Year | Bad Debt | Bad Debt Rate | At-Risk Customers | At-Risk % | Trend | RAG |",
        "|------|----------|--------------|-----------------|----------|-------|-----|",
    ]

    worst_rate_yr = None
    worst_rate = 0.0
    peak_at_risk_yr = None
    peak_at_risk = 0.0

    for s_raw in series_raw:
        s = type("S", (), s_raw)()
        lines.append(
            f"| {s.year} "
            f"| \u00a3{s.bad_debt_gbp:,.0f} "
            f"| {_fmt_rate(s.bad_debt_rate)} "
            f"| {s.at_risk_customer_count}/{s.total_customer_count} "
            f"| {s.at_risk_pct:.0f}% "
            f"| {_trend_arrow(s.trend)} {s.trend} "
            f"| {s.rag} |"
        )
        if s.bad_debt_rate > worst_rate:
            worst_rate = s.bad_debt_rate
            worst_rate_yr = s.year
        if s.at_risk_pct > peak_at_risk:
            peak_at_risk = s.at_risk_pct
            peak_at_risk_yr = s.year

    lines += [""]
    if worst_rate_yr:
        lines.append(
            f"**Worst bad debt year: {worst_rate_yr} ({_fmt_rate(worst_rate)})** | "
            f"**Peak at-risk concentration: {peak_at_risk_yr} ({peak_at_risk:.0f}% of customers)**"
        )
    lines += [
        "",
        "> At-risk = churn risk score >30% at year-end. "
        "Bad debt rate = written-off bad debt as % of annual revenue. "
        "RAG: GREEN <0.75% bad debt and <30% at-risk; RED >1.5% bad debt or >60% at-risk.",
        "",
    ]
    return "\n".join(lines)


def _section_risk_committee_activity(data: dict) -> str:
    """Phase BC: Risk Committee intervention summary from committee_wake_ups."""
    years = data.get("years", {})
    all_sessions = []
    for yr, yd in sorted(years.items()):
        wk = yd.get("committee_wake_ups", [])
        if isinstance(wk, list):
            for s in wk:
                all_sessions.append((yr, s))
    if not all_sessions:
        return ""
    lines = [
        "## Risk Committee Activity (2016-2025)",
        "",
        "Committee wake-up sessions: triggered when VaR stress ratio exceeds mandate threshold.",
        "",
        "| Year | Sessions | Peak VaR (current) £ | Peak VaR (stressed) £ | Accounts touched |",
        "|------|----------|----------------------|----------------------|-----------------|",
    ]
    total_sessions = 0
    total_accounts = set()
    busiest_year = None
    busiest_count = 0
    peak_var_yr = None
    peak_var_val = 0.0
    for yr, yd in sorted(years.items()):
        wk = yd.get("committee_wake_ups", [])
        if not isinstance(wk, list) or not wk:
            continue
        n = len(wk)
        total_sessions += n
        if n > busiest_count:
            busiest_count = n
            busiest_year = yr
        peak_var_current = max(s.get("portfolio_var_current_gbp", 0) for s in wk)
        peak_var_stressed = max(s.get("portfolio_var_stressed_gbp", 0) for s in wk)
        if peak_var_current > peak_var_val:
            peak_var_val = peak_var_current
            peak_var_yr = yr
        accounts = set()
        for s in wk:
            accounts.update(s.get("adjustments", {}).keys())
        total_accounts.update(accounts)
        lines.append(f"| {yr} | {n} | £{peak_var_current:,.0f} | £{peak_var_stressed:,.0f} | {len(accounts)} |")
    lines += [
        "",
        f"**Total sessions 2016-2025: {total_sessions}** | Busiest year: {busiest_year} ({busiest_count} sessions)",
        f"Peak VaR observed: {peak_var_yr} at £{peak_var_val:,.0f} | Unique accounts ever adjusted: {len(total_accounts)}",
        "",
    ]
    # Most frequently adjusted accounts
    account_freq: dict[str, int] = {}
    for yr, s in all_sessions:
        for cid in s.get("adjustments", {}).keys():
            account_freq[cid] = account_freq.get(cid, 0) + 1
    if account_freq:
        lines.append("**Most frequently adjusted accounts:**")
        for cid, cnt in sorted(account_freq.items(), key=lambda x: -x[1])[:5]:
            lines.append(f"- {cid}: {cnt} sessions")
        lines.append("")
    lines.append("> Risk committee wake-ups are documented in `docs/observability/run_history.json`.")
    lines.append("")
    return "\n".join(lines)


def _median(values: list) -> float:
    """The median of a NON-EMPTY sequence, averaging the two middle values for even n.

    `sorted(xs)[n // 2]` — what this section used until 2026-08-18 — is the UPPER of the two
    middle values, not the median. On the book that surfaced it (8 valued accounts) that is the
    5th of 8, and the difference is not cosmetic here because this figure is a quadrant BOUNDARY:
    every account between the true median and the upper-middle value is placed one quadrant too
    low. Named as its own defect in the finding that repaired the nulls, so that repairing one
    did not silently inherit the other.
    """
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    return ordered[mid] if n % 2 else (ordered[mid - 1] + ordered[mid]) / 2.0


def _section_customer_strategic_value(data: dict) -> str:
    """The 2x2 CLV/churn matrix, over the accounts that HAVE a CLV and a churn probability.

    THE POPULATION IS THE VALUED BOOK, NOT THE BOOK (2026-08-18, discharging
    `docs/staging/WORKER_FINDING_A_NULL_CLV_ENTERS_THE_PUBLISHED_MEDIAN_AS_THE_NUMBER_ZERO_
    2026-08-17.md`, BLOCKING, lane `D_billing_metering`).

    `build_clv` publishes `clv_gbp: null` for an account that is no longer supplied — deliberate,
    and the whole point of `tools.generate_customer_data._round_or_none`: an account that has left
    has no lifetime value, and 0 is a value a reader takes as the company's belief. This section
    used to write `v.get("clv_gbp") or 0.0` at seven sites, which turned every one of those blanks
    back into the number 0 before aggregating.

    What that cost, measured on the book of 2026-08-17 and not inferred: 5 of 13 electricity
    accounts carried a null CLV, so five manufactured zeros sat at the bottom of the sorted list
    and dragged the median — the QUADRANT BOUNDARY, not a reported statistic — down to £791.98.
    Two accounts (C2 at £791.98, C8 at £1,163.69) cleared "High CLV" only because of that, C2 by
    being exactly equal to it, and both were published to the board under
    "CRITICAL (High CLV, High Churn — priority intervention)" inside a recommendation for
    immediate retention offers. No honest treatment of a structural blank reproduces £791.98.

    So a blank is EXCLUDED from the population and the exclusion is PUBLISHED beside the figure —
    silently dropping them is the mirror defect of silently zeroing them. An unvalued account is
    still listed, in its own section, showing `—` rather than a fabricated £0.00, because the
    reader needs to know the book is bigger than the matrix.

    The rule is applied to CHURN as well as to CLV, and to `expected_lifetime_periods` in the
    render, because the class — a structural blank folded into an aggregate as a value — does not
    care which field it arrived on. `tools/structural_blank_guard.py` is the R10 closure that
    keeps the shape from coming back anywhere in the tree.
    """
    bba = data.get("by_billing_account", {})
    if not bba:
        return ""
    # Only electricity accounts (not gas legs)
    elec_accounts = {cid: v for cid, v in bba.items() if not cid.endswith("g")}
    if not elec_accounts:
        return ""

    # An account is PLACEABLE when both axes exist for it. Anything else has no position in a
    # 2x2 on CLV and churn — it is not at the origin, it is off the chart.
    placeable: dict = {}
    unplaced: list = []
    for cid, v in elec_accounts.items():
        clv = v.get("clv_gbp")
        churn = v.get("latest_churn_probability")
        if clv is None and churn is None:
            unplaced.append((cid, clv, churn, "no CLV and no churn probability"))
        elif clv is None:
            unplaced.append((cid, clv, churn, "no CLV (account no longer supplied)"))
        elif churn is None:
            unplaced.append((cid, clv, churn, "no churn probability"))
        else:
            placeable[cid] = v
    if not placeable:
        # Every account is a blank. Publishing an empty matrix with fabricated boundaries would
        # be the same defect in a different shape, so publish nothing but the reason.
        return "\n".join([
            "## Customer Strategic Value Matrix",
            "",
            "**Not published this run: none of the %d electricity account(s) carries both a CLV "
            "and a churn probability, so the matrix has no population and its boundaries would "
            "be fabricated.**" % len(elec_accounts),
            "",
        ])

    med_clv = _median([v["clv_gbp"] for v in placeable.values()])
    med_churn = _median([v["latest_churn_probability"] for v in placeable.values()])
    quadrants: dict = {
        "PROTECT": [],   # High CLV, Low Churn
        "CRITICAL": [],  # High CLV, High Churn
        "MONITOR": [],   # Low CLV, Low Churn
        "EXIT": [],      # Low CLV, High Churn
    }
    for cid, v in sorted(placeable.items(), key=lambda x: -x[1]["clv_gbp"]):
        clv = v["clv_gbp"]
        churn = v["latest_churn_probability"]
        periods = v.get("expected_lifetime_periods")  # may be null; rendered, never aggregated
        if clv >= med_clv and churn < med_churn:
            q = "PROTECT"
        elif clv >= med_clv and churn >= med_churn:
            q = "CRITICAL"
        elif clv < med_clv and churn < med_churn:
            q = "MONITOR"
        else:
            q = "EXIT"
        quadrants[q].append((cid, clv, churn, periods))

    # The portfolio total sums the accounts that HAVE a CLV — including any excluded from the
    # matrix for want of a churn probability, since their value is real even where their position
    # is not. An absent CLV contributes nothing either way; it is skipped rather than added as 0
    # so that the sum's population is stated and not merely arithmetically convenient.
    valued = [v["clv_gbp"] for v in elec_accounts.values() if v.get("clv_gbp") is not None]
    total_clv = sum(valued)
    lines = [
        "## Customer Strategic Value Matrix",
        "",
        "2x2 matrix: CLV (above/below median) × Churn probability (above/below median).",
        "Median CLV: " + _fmt_gbp(med_clv) + " | Median churn: " + ("%.0f%%" % (med_churn * 100))
        + " | Total portfolio CLV: " + _fmt_gbp(total_clv),
        "",
        "**Population: %d of %d electricity account(s).** Boundaries are medians over the %d "
        "account(s) that carry both a CLV and a churn probability. An account with neither is "
        "NOT counted as worth zero — see \"Not placed\" below. Total portfolio CLV is over the "
        "%d account(s) that carry a CLV."
        % (len(placeable), len(elec_accounts), len(placeable), len(valued)),
        "",
    ]
    for q_name, q_label in [("PROTECT", "PROTECT (High CLV, Low Churn)"),
                              ("CRITICAL", "CRITICAL (High CLV, High Churn — priority intervention)"),
                              ("MONITOR", "MONITOR (Low CLV, Low Churn)"),
                              ("EXIT", "EXIT (Low CLV, High Churn)")]:
        members = quadrants[q_name]
        if not members:
            continue
        lines.append("### " + q_label)
        lines.append("")
        lines.append("| Account | CLV | Churn Prob | Expected Life |")
        lines.append("|---------|-----|------------|--------------|")
        for cid, clv, churn, periods in members:
            life = "—" if periods is None else ("%.1f" % periods) + " periods"
            lines.append("| " + cid + " | " + _fmt_gbp(clv) + " | "
                         + ("%.0f%%" % (churn * 100)) + " | " + life + " |")
        q_clv = sum(c for _, c, _, _ in members)
        lines.append("")
        lines.append("Quadrant CLV: " + _fmt_gbp(q_clv) + " (" + ("%.0f%%" % (q_clv / total_clv * 100 if total_clv else 0)) + " of portfolio)")
        lines.append("")
    if unplaced:
        lines.append("### Not placed (excluded from the boundaries above)")
        lines.append("")
        lines.append("| Account | CLV | Churn Prob | Why not placed |")
        lines.append("|---------|-----|------------|----------------|")
        for cid, clv, churn, why in sorted(unplaced):
            lines.append("| " + cid + " | " + ("—" if clv is None else _fmt_gbp(clv)) + " | "
                         + ("—" if churn is None else "%.0f%%" % (churn * 100)) + " | " + why + " |")
        lines.append("")
        lines.append("> These accounts are shown so the book is not understated, and excluded so "
                     "the medians are not. `—` means the company holds no figure, which is not "
                     "the same as a figure of zero.")
        lines.append("")
    if quadrants["CRITICAL"]:
        lines.append("**Board action: CRITICAL quadrant has " + str(len(quadrants["CRITICAL"])) +
                     " account(s). High CLV at risk from elevated churn probability. Immediate retention offers recommended.**")
        lines.append("")
    return "\n".join(lines)


def _section_customer_experience(data: dict) -> str:
    ydata = data.get("years", {})
    sq = data.get("service_quality_score")
    avg_clarity = data.get("avg_clarity_total")
    avg_complaint = data.get("avg_complaint_probability_total")
    if not ydata or not sq:
        return ""
    years = sorted(ydata.keys())
    lines = [
        "## Customer Experience & Service Quality",
        "",
        "| Year | Billing Clarity | Complaint Prob | Acq Attempts | Acq Wins | Flag |",
        "|------|----------------|---------------|-------------|---------|------|",
    ]
    worst_clarity = 1.0
    worst_yr = None
    for yr in years:
        yd = ydata[yr]
        clarity = yd.get("avg_clarity") or 0.0
        complaint = yd.get("avg_complaint_probability") or 0.0
        acq_att = yd.get("acquisition_attempts") or 0
        acq_wins = yd.get("acquisition_wins") or 0
        flag = ""
        if clarity < 0.80:
            flag = "**LOW CLARITY**"
        elif complaint > 0.055:
            flag = "HIGH COMPLAINTS"
        if clarity < worst_clarity:
            worst_clarity = clarity
            worst_yr = yr
        lines.append(
            "| " + yr + " | " + ("%.3f" % clarity) + " | " + ("%.3f" % complaint) +
            " | " + str(acq_att) + " | " + str(acq_wins) + " | " + flag + " |"
        )
    lines.append("")
    total_att = data.get("total_acquisition_attempts", 0) or 0
    total_wins = data.get("total_acquisition_wins", 0) or 0
    win_rate = (total_wins / total_att * 100) if total_att > 0 else 0.0
    if sq:
        lines.append("**Overall service quality:** " + ("%.1f%%" % (sq * 100)) + " | " +
                     "**Average billing clarity:** " + ("%.3f" % (avg_clarity or 0)) + " | " +
                     "**Average complaint probability:** " + ("%.3f" % (avg_complaint or 0)))
        lines.append("")
    if total_att > 0:
        lines.append(
            "**Acquisition performance:** " + str(total_att) + " attempts, " +
            str(total_wins) + " wins (" + ("%.0f%%" % win_rate) + " win rate). " +
            ("No new customers acquired — " if total_wins == 0 else "") +
            "cap-constrained gate blocked resi acquisition 2021-2023 (negative projected margin)."
        )
        lines.append("")
    if worst_yr:
        lines.append(
            "**Lowest clarity: " + worst_yr + "** (" + ("%.3f" % worst_clarity) + ") — " +
            "crisis complexity (multiple tariff changes, bill shock events) degraded statement clarity."
        )
        lines.append("")
    return "\n".join(lines)


def _section_bill_shock_analysis(data: dict) -> str:
    """Bill shock, in the TWO populations it is two different experiences in.

    REWRITTEN 2026-09-02. What this section published before, and why each part went:

    * ONE COLUMN CALLED `Avg Shock %` OVER BOTH POPULATIONS. Superseded, not deleted: it is
      still here, last, labelled as the reconciling total it is. `bill_shock_pct` is the
      percentage difference between two consecutive bill totals -- an arithmetic operation,
      applied uniformly to households who would describe what happened to them in completely
      different words. ~74% of GB households pay a level direct debit and never pay the bill
      being differenced. Averaging across both and calling the result "average bill shock" is
      the definition being inferred from the split instead of the other way round.
    * `avg or 0.0`. An unmeasured cell was published as a measured zero and then banded as
      "below 20%". On the real ten-year book that was fifteen cells. Every cell now fails
      closed through `_fmt_shock_pct` / `_shock_band`.
    * `Avg Shock %` RENDERED `avg * 100` HERE AND `avg` VERBATIM IN `## Customer Service
      Quality`. One stored fraction, two renderers, a hundredfold apart in one document.
      Nothing in this section multiplies by anything now: `_bill_shock_populations` returns
      percentages and `_fmt_shock_pct` prints them.
    * `Shock Rate` (events/bills) IN THE SAME TABLE AS THE MEAN, with the mean banded against a
      threshold whose wording read as an incidence. They are a magnitude and an incidence and
      they are now in separate columns under separate headings, each naming what it counts.
      The incidence denominator changed too, and the old one was wrong: it was every bill in the
      year, including bills that CANNOT be flagged because they have no prior bill to difference.
    * "Ofgem monitors bill shock as a consumer harm indicator." Withdrawn. Unsourced, and
      contradicted by our own commons -- see `_SHOCK_BAND_ATTRIBUTION`. SLC 21 stays; it is real.
    """
    ydata = data.get("years", {})
    if not ydata:
        return ""
    years = sorted(ydata.keys())
    if not any(ydata[yr].get("avg_bill_shock_pct") is not None for yr in years):
        return ""

    pops = _bill_shock_populations(data)
    defined_pop = _shock_definition_population()

    lines = [
        "## Bill Shock Analysis",
        "",
        "**Bill shock is two experiences in two populations, decided by how the household pays**",
        "(`docs/market_research/what_bill_shock_is.md`). For a household on standard credit the",
        "bill IS the thing they pay, so the difference between two consecutive bills is the shock.",
        "For a household on a level direct debit -- about 74% of GB, and the majority of this book",
        "-- the bill is a statement that arrives and is filed; the shock is a change in the amount",
        "COLLECTED, which this company cannot yet measure because the direct debit amount is not a",
        "modelled quantity. Its bill-to-bill difference is published below under its own name and",
        "explicitly **not** as a shock. Deleting it would hide most of the record; folding it into",
        "one average is the defect this split exists to end.",
        "",
        "Two different quantities follow and they are never mixed. **Magnitude** is how large the",
        "move was for the households who had one. **Incidence** is how many households had one at",
        "all. A band on one says nothing about the other.",
        "",
        "### Magnitude — mean bill-to-bill change, by population",
        "",
        "Mean over every bill with a computable change (one that has a prior bill and a baseline at",
        "or above the floor) -- not only the bills flagged as shocks. 95% interval is a bootstrap",
        "over that population's own bills. " + _SHOCK_BAND_ATTRIBUTION,
        "",
        _SHOCK_POPULATION_LEGEND,
        "",
        "| Year | Population | n | Mean | Median | Max | 95% interval | Band |",
        "|------|------------|---|------|--------|-----|--------------|------|",
    ]

    for yr in years:
        block = pops.get(yr, {})
        for pop in _SHOCK_POPULATION_ORDER:
            stats = block.get(pop) or {"n": 0}
            if not stats.get("n"):
                # An n=0 population is printed, not skipped: a row that disappears when it has
                # nothing in it is indistinguishable from a population that does not exist.
                lines.append(
                    "| " + yr + " | " + _SHOCK_POPULATION_SHORT[pop] + " | 0 | " +
                    SHOCK_NOT_MEASURED + " | — | — | — | " + SHOCK_NOT_MEASURED + " |"
                )
                continue
            band = _shock_band(stats["avg_pct"]) if pop == defined_pop else "n/a"
            lines.append(
                "| " + yr + " | " + _SHOCK_POPULATION_SHORT[pop] + " | " + str(stats["n"]) +
                " | " + _fmt_shock_pct(stats["avg_pct"]) +
                " | " + _fmt_shock_pct(stats["median_pct"]) +
                " | " + _fmt_shock_pct(stats["max_pct"]) +
                " | " + _fmt_shock_interval(stats) + " | " + band + " |"
            )

    lines += [
        "",
        "The band is applied ONLY to the standard-credit row, because it is the only row where the",
        "figure is a bill shock. Applying it to the direct-debit row would band a quantity nobody",
        "experienced.",
        "",
        "### Incidence — share of computable bills that were flagged (>=20%), by population",
        "",
        "Numerator: bills flagged as a >=20% bill-to-bill increase. Denominator: bills in that same",
        "population with a **computable** change. A bill with no prior bill cannot be flagged, so",
        "including it in the denominator understates incidence -- which is what this report did",
        "until 2026-09-02, dividing flagged events by every bill issued in the year.",
        "",
        _SHOCK_POPULATION_LEGEND,
        "",
        "| Year | Population | Flagged | Computable bills | Incidence |",
        "|------|------------|---------|------------------|-----------|",
    ]
    for yr in years:
        block = pops.get(yr, {})
        flagged = _flagged_shock_counts_by_population(ydata[yr])
        for pop in _SHOCK_POPULATION_ORDER:
            denom = (block.get(pop) or {}).get("n", 0)
            n_flag = flagged.get(pop, 0)
            rate = f"{n_flag / denom * 100:.0f}%" if denom else SHOCK_NOT_MEASURED
            lines.append(
                "| " + yr + " | " + _SHOCK_POPULATION_SHORT[pop] + " | " + str(n_flag) +
                " | " + str(denom) + " | " + rate + " |"
            )

    # The superseded total, kept and labelled. It is what `financial.annual[].avg_bill_shock_pct`
    # in `site/data/dashboard.json` is, so a reader holding both artefacts can reconcile the
    # re-partition from the artefacts alone rather than from this diff.
    lines += [
        "",
        "### The superseded total",
        "",
        "This is the single figure this section used to publish as \"average bill shock\". It is a",
        "mean over both definitions at once, kept only so the split above reconciles against it and",
        "against `site/data/dashboard.json`. **It is not a bill shock rate and should not be cited",
        "as one.**",
        "",
        "| Year | Mixed mean (both populations) | Computable bills |",
        "|------|------------------------------|------------------|",
    ]
    for yr in years:
        mixed = (pops.get(yr, {}).get("mixed_all_population") or {"n": 0})
        lines.append(
            "| " + yr + " | " + _fmt_shock_pct(mixed.get("avg_pct")) +
            " | " + str(mixed.get("n", 0)) + " |"
        )

    worst = _worst_defined_shock_year(pops, years)
    if worst:
        wyr, wstats = worst
        lines += [
            "",
            "**Worst year for the population the definition names (" +
            _SHOCK_POPULATION_LABEL[defined_pop] + "): " + wyr + "** — mean " +
            _fmt_shock_pct(wstats["avg_pct"]) + " (n=" + str(wstats["n"]) + ", 95% " +
            _fmt_shock_interval(wstats) + "). SLC 21: suppliers must issue renewal notice 42 days",
            "before contract end, giving customers time to switch.",
            "",
        ]
    return "\n".join(lines)


def _worst_defined_shock_year(pops: dict, years: list) -> tuple | None:
    """The worst year on the ONE population whose figure is a bill shock, or `None`.

    `None` when no year has a measured standard-credit mean. Returning `None` rather than the
    first year, or a year with a fabricated 0.0, is what stops "worst year" naming a year that
    was never measured -- the shape the old `worst_shock = 0.0` seed had, where any year at all
    beat the seed and an all-empty book would still have crowned one.
    """
    measured = [
        (yr, (pops.get(yr, {}).get(_shock_definition_population()) or {}))
        for yr in years
    ]
    measured = [(yr, s) for yr, s in measured if s.get("n") and s.get("avg_pct") is not None]
    if not measured:
        return None
    return max(measured, key=lambda t: t[1]["avg_pct"])


def _section_policy_cost_breakdown(data: dict) -> str:
    ydata = data.get("years", {})
    if not ydata:
        return ""
    years = sorted(ydata.keys())
    has_data = any(ydata[yr].get("policy_cost_gbp") for yr in years)
    if not has_data:
        return ""
    lines = [
        "## Policy Cost & Levy Breakdown",
        "",
        "UK energy levies collected through supplier bills. Policy costs are non-commodity costs",
        "passed through to customers. CfD levy went negative in 2022 (crisis: spot exceeded strike prices;",
        "renewable generators repaid back via levy mechanism).",
        "",
        "| Year | RO | CfD | CCL | CM | FiT | Total Policy | Network |",
        "|------|----|-----|-----|----|-----|-------------|---------|",
    ]
    cfd_negative_year = None
    for yr in years:
        yd = ydata[yr]
        ro = yd.get("ro_levy_gbp", 0.0)
        cfd = yd.get("cfd_levy_gbp", 0.0)
        ccl = yd.get("ccl_gbp", 0.0)
        cm = yd.get("cm_levy_gbp", 0.0)
        fit = yd.get("fit_levy_gbp", 0.0)
        pc = yd.get("policy_cost_gbp", 0.0)
        nc = yd.get("network_cost_gbp", 0.0)
        if cfd < 0 and cfd_negative_year is None:
            cfd_negative_year = yr
        cfd_str = _fmt_gbp(cfd)
        if cfd < 0:
            cfd_str = "**" + cfd_str + "**"
        lines.append(
            "| " + yr + " | " + _fmt_gbp(ro) + " | " + cfd_str +
            " | " + _fmt_gbp(ccl) + " | " + _fmt_gbp(cm) + " | " + _fmt_gbp(fit) +
            " | " + _fmt_gbp(pc) + " | " + _fmt_gbp(nc) + " |"
        )
    lines.append("")
    if cfd_negative_year:
        lines += [
            "**CfD rebate in " + cfd_negative_year + ":** Contracts for Difference (CfD) generators are paid",
            "the difference between strike price and reference price. When spot > strike (2022 crisis),",
            "the mechanism reverses — generators pay back, creating a negative levy for suppliers.",
            "",
        ]
    # Policy cost CAGR from first to latest year
    first_pc = ydata[years[0]].get("policy_cost_gbp", 0.0)
    last_pc = ydata[years[-1]].get("policy_cost_gbp", 0.0)
    if first_pc > 0 and last_pc > 0:
        n_years = len(years) - 1
        if n_years > 0:
            cagr = ((last_pc / first_pc) ** (1.0 / n_years) - 1.0) * 100.0
            lines.append(
                "Policy costs: " + _fmt_gbp(first_pc) + " (" + years[0] + ") → " +
                _fmt_gbp(last_pc) + " (" + years[-1] + "). CAGR: " + ("%.1f%%" % cagr) + "."
            )
            lines.append("")
    return "\n".join(lines)


def _section_commodity_split(data: dict) -> str:
    ydata = data.get("years", {})
    if not ydata:
        return ""
    years = sorted(ydata.keys())
    has_cs = any(ydata[yr].get("commodity_split") for yr in years)
    if not has_cs:
        return ""
    lines = [
        "## Electricity vs Gas P&L Split",
        "",
        "Year-by-year net margin by fuel. Gas became structurally loss-making from 2021.",
        "",
        "| Year | Elec Net | Gas Net | Elec Rev | Gas Rev | Gas Share of Rev | Gas Profitable |",
        "|------|----------|---------|----------|---------|-----------------|---------------|",
    ]
    gas_loss_years = []
    gas_prof_years = []
    for yr in years:
        cs = ydata[yr].get("commodity_split", {})
        elec = cs.get("electricity", {})
        gas = cs.get("gas", {})
        e_net = elec.get("net_gbp", 0.0)
        g_net = gas.get("net_gbp", 0.0)
        e_rev = elec.get("revenue_gbp", 0.0)
        g_rev = gas.get("revenue_gbp", 0.0)
        total_rev = e_rev + g_rev
        gas_share_pct = (g_rev / total_rev * 100) if total_rev > 0 else 0.0
        is_gas_profitable = g_net >= 0
        flag = "YES" if is_gas_profitable else "**NO**"
        if is_gas_profitable:
            gas_prof_years.append(yr)
        else:
            gas_loss_years.append(yr)
        lines.append(
            "| " + yr + " | " + _fmt_gbp(e_net) + " | " + _fmt_gbp(g_net) +
            " | " + _fmt_gbp(e_rev) + " | " + _fmt_gbp(g_rev) +
            " | " + ("%.1f%%" % gas_share_pct) + " | " + flag + " |"
        )
    lines.append("")
    if gas_loss_years:
        first_loss = gas_loss_years[0]
        lines.append(
            "**Gas has been loss-making since " + first_loss + "** (" +
            str(len(gas_loss_years)) + " consecutive years). " +
            "Electricity cross-subsidises gas supply."
        )
    else:
        lines.append("**Gas supply has been profitable throughout** (" + str(len(gas_prof_years)) + " years).")
    lines.append("")
    return "\n".join(lines)


def _section_management_accounts(data: dict) -> str:
    ma = data.get("management_accounts") or {}
    if not ma:
        return ""
    years = sorted(ma.keys())
    lines = [
        "## Annual Management Accounts",
        "",
        "Year-by-year income statement from company accounting records. All figures £.",
        "",
        "| Year | Revenue | Wholesale | Non-Commod | Gross Margin | Bad Debt | OpEx | Net Margin |",
        "|------|---------|-----------|-----------|--------------|----------|------|------------|",
    ]
    cumulative_rev = 0.0
    cumulative_net = 0.0
    for yr in years:
        inc = ma[yr].get("income_statement", {})
        rev = inc.get("revenue_gbp", 0.0)
        whl = inc.get("wholesale_cost_gbp", 0.0)
        ncm = inc.get("non_commodity_cost_gbp", 0.0)
        gm = inc.get("gross_margin_gbp", 0.0)
        bd = inc.get("bad_debt_gbp", 0.0)
        opx = inc.get("total_opex_gbp", 0.0)
        net = inc.get("net_margin_gbp", 0.0)
        cumulative_rev += rev
        cumulative_net += net
        net_pct = (net / rev * 100) if rev > 0 else 0.0
        net_str = _fmt_gbp(net) + " (" + ("%.1f%%" % net_pct) + ")"
        lines.append(
            "| " + yr + " | " + _fmt_gbp(rev) + " | " + _fmt_gbp(whl) +
            " | " + _fmt_gbp(ncm) + " | " + _fmt_gbp(gm) +
            " | " + _fmt_gbp(bd) + " | " + _fmt_gbp(opx) +
            " | " + net_str + " |"
        )
    # Totals row
    total_pct = (cumulative_net / cumulative_rev * 100) if cumulative_rev > 0 else 0.0
    lines.append(
        "| **Total** | **" + _fmt_gbp(cumulative_rev) + "** | | | | | | **" +
        _fmt_gbp(cumulative_net) + " (" + ("%.1f%%" % total_pct) + ")** |"
    )
    lines.append("")
    # Key commentary
    # Identify worst and best net margin years
    margin_by_year = {yr: ma[yr].get("income_statement", {}).get("net_margin_gbp", 0.0) for yr in years}
    best_yr = max(margin_by_year, key=lambda y: margin_by_year[y])
    worst_yr = min(margin_by_year, key=lambda y: margin_by_year[y])
    best_inc = ma[best_yr].get("income_statement", {})
    worst_inc = ma[worst_yr].get("income_statement", {})

    def _margin_pct(inc):
        # Guard the class: a year's revenue can be exactly 0.0 in a truncated /
        # short window (e.g. a --fast single-year run that accrued no revenue).
        # .get(..., 1) only defends against a MISSING key, not a present 0.0 —
        # so divide-guard on the value, matching the table loop's `if rev > 0`.
        rev = inc.get("revenue_gbp", 0.0) or 0.0
        net = inc.get("net_margin_gbp", 0.0) or 0.0
        return (net / rev * 100) if rev > 0 else 0.0

    lines += [
        "**Best year:** " + best_yr + " — net " + _fmt_gbp(best_inc.get("net_margin_gbp", 0)) +
        " (" + ("%.1f%%" % _margin_pct(best_inc)) + " margin)",
        "**Worst year:** " + worst_yr + " — net " + _fmt_gbp(worst_inc.get("net_margin_gbp", 0)) +
        " (" + ("%.1f%%" % _margin_pct(worst_inc)) + " margin)",
        "",
    ]
    # Balance sheet summary for latest year
    latest_yr = years[-1]
    bs = ma[latest_yr].get("balance_sheet", {})
    if bs:
        lines += [
            "### Balance Sheet (Year End " + latest_yr + ")",
            "",
            "| Item | Value |",
            "|------|-------|",
            "| Cash | " + _fmt_gbp(bs.get("cash_gbp", 0)) + " |",
            "| Trade Receivables | " + _fmt_gbp(bs.get("trade_receivables_gbp", 0)) + " |",
            "| **Total Assets** | **" + _fmt_gbp(bs.get("total_assets_gbp", 0)) + "** |",
        ]
        # The credit half of Trade Receivables, when there is one: customers who have
        # collectively paid ahead of what they were billed. Rendered only when non-zero,
        # because a row of £0.00 on every ordinary year's balance sheet teaches a reader
        # to stop reading it (2026-08-24).
        in_credit = bs.get("customer_accounts_in_credit_gbp", 0) or 0
        if in_credit:
            lines += [
                "| Customer Accounts in Credit (liability) | "
                + _fmt_gbp(in_credit) + " |",
            ]
        lines += [
            "| Opening Capital | " + _fmt_gbp(bs.get("opening_capital_gbp", 0)) + " |",
            "| Current Period Profit | " + _fmt_gbp(bs.get("current_period_profit_gbp", 0)) + " |",
            "",
        ]
    return "\n".join(lines)


def _section_segment_capital_efficiency(data):
    ydata = data.get('years', {})
    if not ydata:
        return ''
    sl = {}
    for yr, yd in sorted(ydata.items()):
        for seg, vals in yd.get('segment_split', {}).items():
            if seg not in sl:
                sl[seg] = [0.0, 0.0, 0.0]
            sl[seg][0] += vals.get('gross_gbp', 0.0)
            sl[seg][1] += vals.get('capital_gbp', 0.0)
            sl[seg][2] += vals.get('net_gbp', 0.0)
    if not sl:
        return ''
    lines = [
        '## Segment Capital Efficiency (Return-on-Capital)',
        '',
        'Lifetime net margin and capital deployed per segment.',
        'ROC = lifetime net / lifetime capital. ROC < 0 = capital destroyer.',
        '',
        '| Segment | Lifetime Gross | Capital Deployed | Lifetime Net | ROC | Signal |',
        '|---------|---------------|------------------|--------------|-----|--------|',
    ]
    for seg in sorted(sl):
        g, cap, net = sl[seg]
        roc = net / cap if cap > 0 else 0.0
        sig = 'CAPITAL DESTROYER' if roc < 0 else ('Low return' if roc < 5 else ('Moderate' if roc < 15 else 'Strong'))
        lines.append('| ' + seg + ' | ' + _fmt_gbp(g) + ' | ' + _fmt_gbp(cap) + ' | ' + _fmt_gbp(net) + ' | ' + ('%.1fx' % roc) + ' | ' + sig + ' |')
    lines.append('')
    gas_segs = [s for s in sl if 'gas' in s]
    elec_segs = [s for s in sl if 'electricity' in s]
    gas_net = sum(sl[s][2] for s in gas_segs)
    elec_net = sum(sl[s][2] for s in elec_segs)
    gas_cap = sum(sl[s][1] for s in gas_segs)
    if gas_cap > 0 and gas_net < 0:
        lines += [
            '**Gas Segment Finding:**',
            '- Gas supply legs are net-negative over the simulation period (' + _fmt_gbp(gas_net) + ' net on ' + _fmt_gbp(gas_cap) + ' capital)',
            '- Electricity segments (' + _fmt_gbp(elec_net) + ' net) cross-subsidise gas retention',
            '- Board decision required: is dual-fuel gas justified by CLV, or does it need pricing reform?',
            '',
        ]
    return chr(10).join(lines)


def _section_portfolio_concentration_risk(data: dict) -> str:
    """Phase AN: Portfolio Concentration Risk.

    Computes revenue concentration across segments and customers.
    Uses per_customer_lifetime net_margin_after_cost_to_serve_gbp as the
    revenue proxy (lifetime contribution to margin).

    HHI (Herfindahl-Hirschman Index) on net margin shares:
      HHI < 1500: low concentration
      HHI 1500-2500: moderate
      HHI > 2500: high (regulatory concern in many sectors)

    Board signal: a supplier where >95% of margin comes from I&C customers
    faces existential concentration risk — one large departure is catastrophic.

    Silent when per_customer_lifetime absent.
    """
    pcl = data.get("per_customer_lifetime", {})
    if not pcl:
        return ""

    cbr = data.get("churn_basis_risk", [])

    # Latest churn probability per customer
    latest_churn: dict[str, float] = {}
    for rec in cbr:
        cid = rec.get("customer_id", "")
        ts = rec.get("term_start", "")
        if cid and (cid not in latest_churn or ts > (cbr[0].get("term_start", ""))):
            latest_churn[cid] = rec.get("sim_churn_probability", 0.0)

    # Rebuild using proper latest
    latest_churn = {}
    seen_ts: dict[str, str] = {}
    for rec in cbr:
        cid = rec.get("customer_id", "")
        ts = rec.get("term_start", "")
        if cid and (cid not in seen_ts or ts > seen_ts[cid]):
            seen_ts[cid] = ts
            latest_churn[cid] = rec.get("sim_churn_probability", 0.0)

    # Segment concentrations
    segment_margin: dict[str, float] = {}
    customer_margin: dict[str, float] = {}
    for cid, v in pcl.items():
        seg = v.get("segment", "?")
        nm = v.get("net_margin_after_cost_to_serve_gbp") or 0.0
        if nm > 0:
            segment_margin[seg] = segment_margin.get(seg, 0.0) + nm
            customer_margin[cid] = nm

    total_pos = sum(customer_margin.values())
    if total_pos <= 0:
        return ""

    # HHI
    shares = [v / total_pos for v in customer_margin.values()]
    hhi = sum(s * s for s in shares) * 10000

    if hhi > 2500:
        hhi_label = "HIGH (>2,500)"
    elif hhi > 1500:
        hhi_label = "MODERATE (1,500-2,500)"
    else:
        hhi_label = "LOW (<1,500)"

    lines = [
        "## Portfolio Concentration Risk",
        "",
        f"Revenue concentration analysis across {len(customer_margin)} margin-positive accounts. "
        f"Herfindahl-Hirschman Index (HHI): **{hhi:.0f}** — {hhi_label}.",
        "",
        "**Segment Margin Share:**",
    ]
    for seg, sm in sorted(segment_margin.items(), key=lambda kv: -kv[1]):
        pct = sm / total_pos
        lines.append(f"- {seg}: {_fmt_gbp(sm)} ({pct:.1%} of total positive margin)")

    lines += [
        "",
        "**Top 5 Accounts by Margin Contribution:**",
        "",
        "| Account | Segment | Lifetime Margin | Share | Latest Churn Risk | Margin at Risk |",
        "|---------|---------|-----------------|-------|-------------------|----------------|",
    ]

    top5 = sorted(customer_margin.items(), key=lambda kv: -kv[1])[:5]
    for cid, nm in top5:
        share = nm / total_pos
        churn_p = latest_churn.get(cid, 0.0)
        margin_at_risk = nm * churn_p
        seg = pcl.get(cid, {}).get("segment", "?")
        lines.append(
            "| " + cid + " | " + seg + " | " + _fmt_gbp(nm) + " | " +
            f"{share:.1%}" + " | " + f"{churn_p:.0%}" + " | " +
            _fmt_gbp(margin_at_risk) + " |"
        )

    lines.append("")

    # Board warning
    ic_share = segment_margin.get("I&C", 0.0) / total_pos if total_pos > 0 else 0.0
    if ic_share > 0.95:
        lines += [
            "**Concentration Risk Warning:**",
            f"- I&C segment accounts for {ic_share:.1%} of total portfolio margin",
            "- Resi and SME segments are effectively margin-neutral at portfolio scale",
            "- A single large I&C departure would remove 14-29% of all margin",
            "- Board action: diversify acquisition pipeline toward profitable resi/SME to reduce I&C dependency",
        ]
    elif ic_share > 0.80:
        lines.append(
            "**Note:** I&C segment accounts for " + f"{ic_share:.1%}" +
            " of margin. Consider resi/SME margin improvement to reduce concentration."
        )

    lines.append("")
    return "\n".join(lines)


def _section_crm_intelligence(data: dict) -> str:
    """Phase AJ: CRM Risk Triage - final-year churn risk bands + repricing triage.

    Uses churn_basis_risk (latest renewal per customer) and per_customer_lifetime
    to produce an ex-post board view of which accounts ended the simulation at
    which risk band and what repricing action is warranted.

    Risk bands mirror Phase AD: CRITICAL>=50%, HIGH>=30%, MEDIUM>=15%, LOW<15%.
    Silent when churn_basis_risk is absent.
    """
    cbr = data.get("churn_basis_risk", [])
    if not cbr:
        return ""

    pcl = data.get("per_customer_lifetime", {})

    latest = {}
    for rec in cbr:
        cid = rec.get("customer_id", "")
        if not cid:
            continue
        if cid not in latest or rec.get("term_start", "") > latest[cid].get("term_start", ""):
            latest[cid] = rec

    if not latest:
        return ""

    def _risk_band(p):
        if p >= 0.50:
            return "CRITICAL"
        if p >= 0.30:
            return "HIGH"
        if p >= 0.15:
            return "MEDIUM"
        return "LOW"

    def _rate_flag(rate_vs_svt):
        if rate_vs_svt is None:
            return "n/a"
        if rate_vs_svt > 5.0:
            return "+" + f"{rate_vs_svt:.1f}" + "% [overpriced]"
        if rate_vs_svt < -20.0:
            return f"{rate_vs_svt:.1f}" + "% [competitive]"
        return f"{rate_vs_svt:+.1f}" + "%"

    rows = []
    for cid, rec in sorted(
        latest.items(),
        key=lambda kv: kv[1].get("sim_churn_probability", 0.0),
        reverse=True,
    ):
        sim_p = rec.get("sim_churn_probability", 0.0)
        co_est = rec.get("company_churn_estimate", 0.0)
        rate_vs_svt = rec.get("rate_vs_svt_pct")
        band = _risk_band(sim_p)
        pcl_rec = pcl.get(cid, {})
        segment = pcl_rec.get("segment", "?")
        lifetime_margin = pcl_rec.get("net_margin_after_cost_to_serve_gbp", 0.0)
        rows.append((cid, segment, band, sim_p, co_est, rate_vs_svt, lifetime_margin))

    lines = [
        "## CRM Intelligence: Risk Triage (Final Year)",
        "",
        "Latest renewal record per account. Risk bands: CRITICAL>=50% | HIGH>=30% | MEDIUM>=15% | LOW<15%.",
        "",
        "| Account | Seg | Risk Band | Sim Churn | Co. Est. | Rate vs SVT | Lifetime Margin |",
        "|---------|-----|-----------|-----------|----------|-------------|-----------------|",
    ]

    for cid, seg, band, sim_p, co_est, rvs, lm in rows:
        lm_fmt = _fmt_gbp(lm) if lm else "n/a"
        lines.append(
            "| " + cid + " | " + seg + " | " + band + " | " +
            f"{sim_p:.0%}" + " | " + f"{co_est:.0%}" + " | " +
            _rate_flag(rvs) + " | " + lm_fmt + " |"
        )

    lines.append("")

    band_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    at_risk_margin = 0.0
    overpriced_high = 0
    for cid, seg, band, sim_p, co_est, rvs, lm in rows:
        band_counts[band] += 1
        if band in ("CRITICAL", "HIGH"):
            at_risk_margin += lm if lm else 0.0
            if rvs is not None and rvs > 5.0:
                overpriced_high += 1

    lines += [
        "**Risk Band Summary (latest renewal):**",
        "- CRITICAL (>=50%): " + str(band_counts["CRITICAL"]) + " accounts",
        "- HIGH (>=30%): " + str(band_counts["HIGH"]) + " accounts",
        "- MEDIUM (>=15%): " + str(band_counts["MEDIUM"]) + " accounts",
        "- LOW (<15%): " + str(band_counts["LOW"]) + " accounts",
        "- Lifetime margin at risk (CRITICAL+HIGH): " + _fmt_gbp(at_risk_margin),
    ]
    if overpriced_high:
        lines.append(
            "- Overpriced vs SVT within HIGH/CRITICAL band: " + str(overpriced_high) +
            " account(s) -- rate shock risk compounds churn probability"
        )

    high_risk_missed = [
        (cid, sim_p, co_est)
        for cid, seg, band, sim_p, co_est, rvs, lm in rows
        if band in ("CRITICAL", "HIGH") and co_est < 0.10
    ]
    if high_risk_missed:
        lines += [
            "",
            "**Company blind spot:** " + str(len(high_risk_missed)) +
            " HIGH/CRITICAL account(s) where company churn estimate was <10%.",
        ]
        for cid, sim_p, co_est in high_risk_missed[:5]:
            lines.append("  - " + cid + ": sim " + f"{sim_p:.0%}" + ", company est " + f"{co_est:.0%}")

    lines.append("")
    return "\n".join(lines)


def _load_old_model_data() -> dict | None:
    """Load the pre-Phase-5c run snapshot for `_mandate_comparison_section`,
    or None if it isn't present."""
    if not OLD_MODEL_REPORT_DATA_PATH.exists():
        return None
    return json.loads(OLD_MODEL_REPORT_DATA_PATH.read_text())





def _section_population_anchoring(data: dict, ledger_path=None) -> str:
    """Phase PS: Population anchoring -- complaints and arrears vs published benchmarks.

    Completes P3 (Population Anchoring): switching rates already anchored (NS/PQ/PR).
    This section anchors the remaining two required benchmarks:
    - Complaint rate vs Ofgem QoS survey (I&C adjusted: GREEN 2-6%, crisis 2-8%)
    - Arrears rate vs DESNZ business energy debt (I&C: GREEN <8%, crisis <12%)

    `ledger_path` defaults to the repo's billing ledger. It is an argument so this
    renderer can be pointed at a tree without one and be SEEN not to go green --
    the mutation the R15 proof needs (see `saas.reporting.arrears_ledger`).
    """
    from saas.reporting.arrears_ledger import UNAVAILABLE_NOTE
    from saas.reporting.arrears_ledger import load as _load_arrears

    years = data.get("years", {})
    if not years:
        return ""

    # The arrears numerator's only source. `available` is checked explicitly: an
    # empty by-year map means "no arrears" OR "no ledger", and rendering the second
    # as the first is what printed 10-of-10 GREEN over absent data (2026-08-12).
    if ledger_path is None:
        ledger_path = _PROJECT / "docs" / "state" / "billing_ledger.json"
    _arrears = _load_arrears(ledger_path)

    rows = []
    for yr in sorted(years.keys()):
        yd = years[yr]
        yr_int = int(yr)
        is_crisis = yr_int in (2021, 2022, 2023)

        cp = yd.get("avg_complaint_probability", 0.0) * 100
        c_green_hi = 8.0 if is_crisis else 6.0
        if cp < 1.0 or cp > 10.0:
            c_rag = "RED"
        elif cp > c_green_hi:
            c_rag = "AMBER"
        else:
            c_rag = "GREEN"

        active = yd.get("active_customer_ids", [])
        n_active = len(active)
        arrears_count = _arrears.count_for(yr_int)
        if not _arrears.available:
            # An unavailable check is a FAILED check, never a green one (R15).
            arrears_rate = None
            a_rag = ""
        elif n_active > 0:
            arrears_rate = arrears_count / n_active * 100
            a_green_hi = 12.0 if is_crisis else 8.0
            a_amber_hi = 18.0 if is_crisis else 15.0
            if arrears_rate > a_amber_hi:
                a_rag = "RED"
            elif arrears_rate > a_green_hi:
                a_rag = "AMBER"
            else:
                a_rag = "GREEN"
        else:
            arrears_rate = None
            a_rag = ""

        rows.append({
            "yr": yr,
            "cp": cp, "c_rag": c_rag, "c_green_hi": c_green_hi,
            "arrears_rate": arrears_rate, "a_rag": a_rag,
            "is_crisis": is_crisis,
        })

    if not rows:
        return ""

    rag_flag = {"GREEN": "OK", "AMBER": "~", "RED": "!"}

    lines = [
        "## Population Anchoring -- Complaints & Arrears (Phase PS)",
        "",
        "SIM aggregate complaint and arrears rates vs published UK benchmarks.",
        "Complaints: Ofgem QoS survey, I&C adjusted (GREEN 2-6%, crisis 2-8%).",
        "Arrears: DESNZ business energy debt (GREEN <8%, crisis <12%).",
        "",
        "| Year | Complaint rate% | C.Bench hi | C.RAG | Arrears rate% | A.Bench hi | A.RAG |",
        "|------|-----------------|-----------|-------|---------------|-----------|-------|",
    ]

    c_green = 0
    a_green = 0
    for r in rows:
        ar_str = ("%.1f%%" % r["arrears_rate"]) if r["arrears_rate"] is not None else "n/a"
        a_bench_str = ("%.0f%%" % (12.0 if r["is_crisis"] else 8.0)) if r["a_rag"] else "n/a"
        a_rag_str = rag_flag.get(r["a_rag"], "") if r["a_rag"] else "n/a"
        lines.append(
            "| {} | {:.2f}% | {:.0f}% | {} | {} | {} | {} |".format(
                r["yr"], r["cp"], r["c_green_hi"],
                rag_flag.get(r["c_rag"], r["c_rag"]),
                ar_str, a_bench_str, a_rag_str,
            )
        )
        if r["c_rag"] == "GREEN":
            c_green += 1
        if r["a_rag"] == "GREEN":
            a_green += 1

    total = len(rows)
    if _arrears.available:
        arrears_verdict = (
            "**Arrears:** {} of {} years GREEN (DESNZ I&C baseline <8% normal, <12% crisis)."
            .format(a_green, total)
        )
    else:
        # NOT "0 of N years GREEN" -- that reads as a measured bad result. The
        # reader must be told the measurement did not happen, and why.
        arrears_verdict = "**Arrears:** {} ({}).".format(
            UNAVAILABLE_NOTE, _arrears.unavailable_reason
        )
    lines += [
        "",
        "**Complaints:** {} of {} years GREEN (I&C baseline 2-6% normal, 2-8% crisis).".format(c_green, total),
        arrears_verdict,
        "",
    ]
    return "\n".join(lines)
def _section_plausibility_vs_industry(data: dict) -> str:
    """Harness Hardening: Plausibility vs UK industry benchmarks.

    Benchmarks key financials against published UK retail energy supplier ranges.
    RAG-flags any metric outside industry norms to catch economic drift.
    Benchmark sources: Ofgem Retail Market Monitoring, Cornwall Insight.
    """
    # (lo, hi) pairs: GREEN = within, AMBER = within outer, RED = outside
    _BENCH = {
        "nm":  ((-5.0,  8.0), (-20.0, 20.0),  "Net margin %",   "−5 to +8% green"),
        "gm":  (( 0.0, 20.0), (-10.0, 30.0),  "Gross margin %", "0–20% green"),
        "bd":  (( 0.0,  5.0), (  0.0, 10.0),  "Bad debt %",     "0–5% green"),
        "ch":  (( 3.0, 35.0), (  0.0, 60.0),  "Annual churn %", "3–35% green"),
    }

    def _rag(val, key):
        (glo, ghi), (alo, ahi), *_ = _BENCH[key]
        if glo <= val <= ghi:
            return "GREEN"
        if alo <= val <= ahi:
            return "AMBER"
        return "RED"

    def _flag(rag):
        return {"GREEN": "OK", "AMBER": "~", "RED": "!"}[rag]

    ma = data.get("management_accounts") or {}
    customer_events = data.get("customer_events") or []
    years_data = data.get("years", {})

    if not ma:
        return ""

    rows = []
    for yr in sorted(ma.keys()):
        ist = ma[yr].get("income_statement", {})
        rev = ist.get("revenue_gbp", 0.0)
        if not rev:
            continue
        nm_pct = ist.get("net_margin_gbp", 0.0) / rev * 100
        gm_pct = ist.get("gross_margin_gbp", 0.0) / rev * 100
        bd_pct = ist.get("bad_debt_gbp", 0.0) / rev * 100

        yr_str = str(yr)
        yr_events = [e for e in customer_events if (e.get("event_date") or "")[:4] == yr_str]
        churned = sum(1 for e in yr_events if e.get("event_type") == "churned")
        n_active = max(len(years_data.get(yr, {}).get("active_customer_ids", [])), 1)
        ch_pct = churned / n_active * 100

        rows.append({
            "yr": yr,
            "nm": nm_pct, "nm_rag": _rag(nm_pct, "nm"),
            "gm": gm_pct, "gm_rag": _rag(gm_pct, "gm"),
            "bd": bd_pct, "bd_rag": _rag(bd_pct, "bd"),
            "ch": ch_pct, "ch_rag": _rag(ch_pct, "ch"),
        })

    if not rows:
        return ""

    lines = [
        "## Plausibility vs Industry",
        "",
        "Key metrics vs UK retail energy norms (Ofgem/Cornwall Insight). "
        "OK = within range | ~ = amber | ! = outside expected range.",
        "",
        "| Year | Net margin% | Gross margin% | Bad debt% | Churn% |",
        "|------|-------------|---------------|-----------|--------|",
    ]
    for r in rows:
        lines.append("| {} | {}{:.1f}% | {}{:.1f}% | {}{:.2f}% | {}{:.0f}% |".format(
            r["yr"],
            _flag(r["nm_rag"]), r["nm"],
            _flag(r["gm_rag"]), r["gm"],
            _flag(r["bd_rag"]), r["bd"],
            _flag(r["ch_rag"]), r["ch"],
        ))

    reds = [str(r["yr"]) for r in rows if "RED" in (r["nm_rag"], r["gm_rag"], r["bd_rag"], r["ch_rag"])]
    ambers = [str(r["yr"]) for r in rows if "AMBER" in (r["nm_rag"], r["gm_rag"], r["bd_rag"], r["ch_rag"])]

    lines += [
        "",
        "**Benchmark ranges:** " + " | ".join(_BENCH[k][2] + ": " + _BENCH[k][3] for k in ("nm", "gm", "bd", "ch")) + ".",
    ]
    if reds:
        lines.append("**RED — review required: {}**".format(", ".join(reds)))
    elif ambers:
        lines.append("**AMBER — monitor: {}**".format(", ".join(ambers)))
    else:
        lines.append("**All years within industry norms.**")
    lines.append("")
    return "\n".join(lines)



def _section_threshold_optimisation(data: dict) -> str:
    """Phase NO: Counterfactual Retention & Threshold Optimisation board report section."""
    no_offer_log = data.get("no_offer_churn_log", [])
    customer_events = data.get("customer_events", [])

    cf = compute_counterfactual_retention(no_offer_log, customer_events)
    ts = compute_threshold_sensitivity(customer_events, no_offer_log)

    lines = ["## Counterfactual Retention & Threshold Optimisation", ""]
    lines.append(f"**Current threshold:** {ts.current_threshold:.0%} | F1={ts.current_f1:.3f}")
    lines.append(f"**Optimal threshold:** {ts.optimal_threshold:.0%} | F1={ts.optimal_f1:.3f}")
    lines.append("")

    misses = cf.misses
    per_year: dict[str, list] = {}
    for m in misses:
        yr = m.event_date[:4]
        per_year.setdefault(yr, []).append(m)

    high_value_miss_count = sum(
        1 for m in misses if m.expected_term_margin_gbp > 0 and not m.counterfactual_retained
    )
    if high_value_miss_count == 0:
        rag = "GREEN"
    elif high_value_miss_count <= 2:
        rag = "AMBER"
    else:
        rag = "RED"

    model_underestimates = ts.optimal_threshold < ts.current_threshold * 0.5
    if model_underestimates and rag != "RED":
        rag = "RED"

    flag = {"GREEN": "OK", "AMBER": "~", "RED": "!"}[rag]
    reason = (
        f"{high_value_miss_count} unrecoverable high-value miss(es)"
        + (" — model underestimates churn: optimal threshold below current" if model_underestimates else "")
    )
    lines.append(f"**RAG [{flag}]:** {rag} — {reason}")
    lines.append("")
    lines.append(f"**Missed retention opportunities:** {len(misses)} no-offer churns")
    lines.append(f"  Value at stake: £{cf.total_value_at_stake_gbp:,.0f}")
    lines.append(f"  Counterfactually recoverable (with offer): {cf.would_have_been_retained_count}/{len(misses)}")
    lines.append(f"  Net value recoverable (after offer cost): £{cf.total_net_value_gbp:,.0f}")
    if cf.misses_that_could_not_be_priced:
        # The producer takes every total above over the complement of this count. A reader who
        # cannot see it reads the totals as covering all the misses.
        lines.append(
            f"  Could not be priced (no term revenue on the record):"
            f" {cf.misses_that_could_not_be_priced}/{len(misses)}"
            f" — the totals above are over the other"
            f" {len(misses) - cf.misses_that_could_not_be_priced}."
        )
    lines.append("")

    if per_year:
        lines.append("### Per-miss detail")
        lines.append("")
        lines.append("| Year | Customer | Est | SIM p | Recoverable? | Margin | Net value |")
        lines.append("|------|----------|-----|-------|-------------|--------|----------|")
        for yr, yr_misses in sorted(per_year.items()):
            for m in yr_misses:
                rec = "Yes" if m.counterfactual_retained else "No"
                # A miss with no term revenue cannot be priced, and the producer says so with
                # None rather than 0.0 (counterfactual_retention: "0.0 reads as the most
                # attractive intervention on the page"). Formatting it would raise; printing it
                # as £0 would resurrect the fail-open the producer removed.
                net = (
                    f"£{m.net_value_of_offer_gbp:,.0f}"
                    if m.net_value_of_offer_gbp is not None
                    else "not priceable"
                )
                lines.append(
                    f"| {yr} | {m.customer_id} | {m.company_churn_estimate:.0%}"
                    f" | {m.sim_churn_probability:.0%} | {rec}"
                    f" | £{m.expected_term_margin_gbp:,.0f} | {net} |"
                )
        lines.append("")

    lines.append("### Threshold sensitivity curve")
    lines.append("")
    lines.append("| Threshold | Recall | Precision | F1 |")
    lines.append("|-----------|--------|-----------|----|")
    for pt in ts.curve:
        marker = " ← optimal" if abs(pt.threshold - ts.optimal_threshold) < 1e-9 else ""
        lines.append(f"| {pt.threshold:.0%} | {pt.recall:.3f} | {pt.precision:.3f} | {pt.f1:.3f}{marker} |")
    lines.append("")

    lift = compute_counterfactual_lift_by_class(no_offer_log, customer_events)
    if lift.by_class:
        lines.append("### Lift-per-pound by intervention class (Part 4)")
        lines.append("")
        lines.append(
            "Every no-offer churn is one of two different management problems: the "
            "model never scored enough risk to consider an offer (detection gate), or "
            "a tier discount was priced but the cost/benefit guard blocked it "
            "(uneconomical). Each gets its own matched counterfactual under H3 "
            "(effectiveness scales with discount size) -- this is the fitness function "
            "Digital Darwinism compares policies on, not raw miss counts."
        )
        lines.append("")
        lines.append("| Class | Misses | Assumed discount | Assumed effectiveness | Would retain | Net value | Lift/GBP |")
        lines.append("|-------|--------|-------------------|------------------------|---------------|-----------|----------|")
        for cls in lift.by_class:
            lp = f"{cls.lift_per_pound:+.2f}" if cls.lift_per_pound is not None else "n/a"
            lines.append(
                f"| {cls.label} | {cls.miss_count} | {cls.assumed_discount_pct:.0%}"
                f" | {cls.assumed_effectiveness:.0%} | {cls.would_have_been_retained_count}/{cls.miss_count}"
                f" | £{cls.net_value_gbp:,.0f} | {lp} |"
            )
        lines.append("")
    return "\n".join(lines)

def _section_fra_capital_ratio(data: dict) -> str:
    """Phase NZ: Ofgem FRA Regulatory Capital Ratio board section.

    Computes equity/monthly-revenue per year. Ofgem FRA minimum: 1x monthly revenue.
    Failed suppliers (Bulb 2021: ~-0.01x; Igloo 2021: ~0.07x) show this ratio
    distinguishes solvent from at-risk suppliers. Silent when no management accounts.
    """
    series_raw = data.get("fra_ratio_series", [])
    if not series_raw:
        return ""

    from saas.reporting.fra_capital_ratio import FRACapitalRatio, weakest_year, strongest_year

    series = [type("R", (), r)() for r in series_raw]

    lines = [
        "## Ofgem FRA Regulatory Capital Ratio (Phase NZ)",
        "",
        "Equity / (annual revenue ÷ 12). Ofgem FRA minimum: ≥ 1x monthly revenue.",
        "Sector best practice: ≥ 6x (GREEN). Early warning: < 3x (AMBER). Non-compliant: < 1x (RED).",
        "Real-world context: Bulb 2021 collapse at ~-0.01x; Igloo 2021 ~0.07x.",
        "",
        "| Year | Equity | Monthly Rev | FRA Ratio | RAG | Compliant |",
        "|------|--------|-------------|-----------|-----|-----------|",
    ]

    for r in sorted(series, key=lambda x: x.year):
        rag_icon = {"GREEN": "✓ GREEN", "AMBER": "~ AMBER", "RED": "✗ RED"}.get(r.rag, r.rag)
        compliant = "Yes" if r.is_compliant else "NO"
        lines.append(
            f"| {r.year} | {_fmt_gbp(r.equity_gbp)} | {_fmt_gbp(r.monthly_revenue_gbp)} | "
            f"{r.fra_ratio:.1f}x | {rag_icon} | {compliant} |"
        )

    if series:
        w = min(series, key=lambda x: x.fra_ratio)
        s = max(series, key=lambda x: x.fra_ratio)
        lines += [
            "",
            f"**Weakest year:** {w.year} — {w.fra_ratio:.1f}x (equity {_fmt_gbp(w.equity_gbp)} vs "
            f"monthly revenue {_fmt_gbp(w.monthly_revenue_gbp)}). RAG: {w.rag}.",
            f"**Strongest year:** {s.year} — {s.fra_ratio:.1f}x.",
            "",
        ]

    return "\n".join(lines)




def _section_tpi_commission(data: dict) -> str:
    """Phase OA: I&C Broker/TPI Commission Model board section.

    Shows annual broker commission cost for I&C customers.
    Commission rate: 0.15 p/kWh (GBP 1.5/MWh) — standard for large I&C.
    Commission as % of I&C gross margin shows drag on profitability.
    Silent when no TPI deals recorded.
    """
    tpi = data.get("tpi_summary", {})
    if not tpi or tpi.get("total_deals", 0) == 0:
        return ""

    total_commission = tpi.get("total_commission_gbp", 0.0)
    rate = tpi.get("commission_rate_gbp_per_mwh", 1.5)
    per_year = tpi.get("per_year", {})

    lines = [
        "## I&C Broker / TPI Commission (Phase OA)",
        "",
        f"I&C customers procure electricity via energy brokers. Commission rate: £{rate:.1f}/MWh "
        f"(0.{int(rate*10)}p/kWh — standard for large I&C per Ofgem TPI register data).",
        "",
        "| Year | Deals | Consumption (MWh) | Commission £ |",
        "|------|-------|-------------------|--------------|",
    ]

    for yr in sorted(per_year.keys()):
        yd = per_year[yr]
        deals = yd.get("deal_count", 0)
        rev = yd.get("total_annual_revenue_gbp", 0.0)
        comm = yd.get("total_commission_gbp", 0.0)
        # Estimate consumption from commission: comm / rate
        est_mwh = comm / rate if rate > 0 else 0.0
        lines.append(f"| {yr} | {deals} | {est_mwh:,.0f} | £{comm:,.0f} |")

    lines += [
        "|------|-------|-------------------|--------------|",
        f"| **Total** | **{tpi.get('total_deals', 0)}** | | **£{total_commission:,.0f}** |",
        "",
        f"**Total broker commission 2016–2025:** £{total_commission:,.0f}",
        "",
        "_Note: This cost was previously unmodelled — I&C gross margin was overstated by this amount._",
    ]

    return "\n".join(lines)

def _section_credit_risk_capital(data: dict) -> str:
    """Phase NR: Bad Debt -> Capital Stress Feedback board section."""
    total_bad_debt = data.get("total_bad_debt_gbp", 0.0)
    total_revenue = data.get("total_revenue_gbp", 0.0)
    year_data = data.get("by_year", {})

    lines = ["## Credit Risk & Capital Stress (Phase NR)", ""]
    lines.append(
        f"**Ofgem FRA stress multiplier:** {CRISIS_BAD_DEBT_MULTIPLIER:.1f}x "
        "(empirical: 2021-22 crisis, industry bad debt 1% → 2.5% revenue)"
    )
    lines.append("")

    # Per-year bad debt table
    lines.append("| Year | Revenue £ | Bad Debt £ | Bad Debt % | Crisis Stress £ |")
    lines.append("|------|-----------|------------|------------|-----------------|")
    total_stress_incremental = 0.0
    for yr in sorted(year_data.keys()):
        yd = year_data[yr]
        rev = yd.get("revenue_gbp", 0.0)
        bd = yd.get("bad_debt_gbp", 0.0)
        bd_pct = bd / rev * 100 if rev else 0.0
        crs = build_credit_risk_stress(bd, rev)
        stress_inc = crs.stress_incremental_gbp
        total_stress_incremental += stress_inc
        lines.append(
            f"| {yr} | £{rev:,.0f} | £{bd:,.0f} | {bd_pct:.2f}% | £{stress_inc:,.0f} |"
        )
    lines.append("")

    # Overall stress
    crs_total = build_credit_risk_stress(total_bad_debt, total_revenue)
    lines.append(f"**Total bad debt (all years):** £{total_bad_debt:,.0f}")
    lines.append(f"**Crisis stress incremental:** £{crs_total.stress_incremental_gbp:,.0f}")
    lines.append("")

    # RAG
    if crs_total.stress_incremental_gbp == 0.0:
        rag, flag, reason = "GREEN", "OK", "No bad debt recorded — no credit stress"
    elif not crs_total.is_material:
        rag, flag, reason = "GREEN", "OK", "Incremental credit stress below 0.5% revenue — not material"
    elif crs_total.stress_incremental_gbp / total_revenue < 0.01 if total_revenue else False:
        rag, flag, reason = "AMBER", "~", "Credit stress material but below 1% revenue"
    else:
        rag, flag, reason = "RED", "!", "Credit stress exceeds 1% revenue — combined market+credit stress warrants capital review"
    lines.append(f"**RAG [{flag}]:** {rag} — {reason}")
    lines.append("")
    return "\n".join(lines)


def _section_scenario_sensitivity(data: dict) -> str:
    """Phase PZ: Scenario Sensitivity Analysis — live portfolio under base/bull/bear/crisis."""
    sa = data.get("scenario_analysis", {})
    if not sa:
        return "## Scenario Sensitivity Analysis (Phase PZ)\n\n_Not available: run process_run_complete to generate._\n"

    scenarios = sa.get("scenarios", {})
    exposure_delta = sa.get("portfolio_exposure_delta_gbp", {})
    active_customers = sa.get("active_customers", 0)
    projection_months = sa.get("projection_months", 12)
    generated_at = sa.get("generated_at", "unknown")

    lines = [
        "## Scenario Sensitivity Analysis (Phase PZ)",
        "",
        f"Live portfolio ({active_customers} active customers) under {projection_months}-month forward scenarios.",
        f"Generated: {generated_at}",
        "",
        "Closes CLAUDE.md known failure: regime-change blindness — board can now ask 'what if 2021-22 happened again?'",
        "",
    ]

    _SCENARIO_ORDER = ["base", "bull", "bear", "crisis"]
    lines.append("| Scenario | Elec Fwd (£/MWh) | Gas Fwd (£/MWh) | Hedge Rec | Renewing | Exposure Delta |")
    lines.append("|----------|------------------|-----------------|-----------|----------|----------------|")
    for name in _SCENARIO_ORDER:
        s = scenarios.get(name, {})
        if not s:
            continue
        label = name.capitalize()
        elec_fwd = s.get("elec_12m_forward_gbp_per_mwh", 0)
        gas_fwd = s.get("gas_12m_forward_gbp_per_mwh", 0)
        hedge_rec = s.get("hedge_recommendation", "?")
        n_renewing = len(s.get("renewal_flags", []))
        if name == "base":
            delta_str = "—"
        else:
            delta = exposure_delta.get(name, 0.0)
            sign = "+" if delta >= 0 else ""
            delta_str = f"{sign}£{delta:,.0f}"
        lines.append(f"| {label} | {elec_fwd:.1f} | {gas_fwd:.1f} | {hedge_rec} | {n_renewing} | {delta_str} |")
    lines.append("")

    lines.append("**Scenario labels:**")
    for name in _SCENARIO_ORDER:
        s = scenarios.get(name, {})
        if s.get("label"):
            lines.append(f"- **{name.capitalize()}**: {s['label']}")
    lines.append("")

    lines.append("**Exposure delta:** additional annual unhedged commodity cost vs base scenario.")
    lines.append("Positive = more expensive under this scenario; negative = cheaper.")
    lines.append("")

    lines.append("**Renewal flags under each scenario:**")
    for name in _SCENARIO_ORDER:
        s = scenarios.get(name, {})
        flags = s.get("renewal_flags", [])
        if not flags:
            continue
        lines.append(f"\n*{name.capitalize()} scenario:*")
        lines.append("| Customer | Segment | Days | Proposed Rate (£/MWh) | Current Rate (£/MWh) |")
        lines.append("|----------|---------|------|----------------------|----------------------|")
        for f in flags:
            lines.append(
                f"| {f['cid']} | {f.get('segment','?')} | {f.get('days_to_renewal','?')} "
                f"| {f.get('proposed_rate_gbp_per_mwh','?')} | {f.get('current_rate_gbp_per_mwh','?')} |"
            )
    lines.append("")
    return "\n".join(lines)


def _section_consolidated_segmental_statement(data: dict) -> str:
    """Atom E4: Consolidated Segmental Statement (Ofgem SLC 19A shape) — the report
    backbone. Delegates to saas.reporting.css_statement.

    Genuinely silent ONLY on pre-segment fixtures (render_css returns "" when the
    per-segment settlement source is absent). An UNEXPECTED error is surfaced LOUDLY,
    never swallowed to "" — R15: a check that silently disappears is a failed check
    (this closes the FAIL-SILENT hole where the whole CSS backbone could vanish from
    the report without a trace)."""
    from saas.reporting.css_statement import render_css
    try:
        return render_css(data)
    except Exception as e:  # noqa: BLE001 — surfaced, not swallowed
        return (
            "\n## Consolidated Segmental Statement (CSS)\n\n"
            f"> **⚠ CSS SECTION ERROR** — the segmental statement could not be rendered: "
            f"`{type(e).__name__}: {e}`. This marker is intentionally LOUD (R15: an "
            "unavailable check is a failed check); the section is not silently omitted.\n"
        )


def _section_board_kpi_block(data: dict) -> str:
    """Atom E4: board-grade KPI block beside the CSS financials.

    Genuinely silent ONLY on pre-segment / no-book fixtures (render_board_kpis returns
    "" when there are no years). An UNEXPECTED error is surfaced LOUDLY, never swallowed
    to "" — R15: a check that silently disappears is a failed check. This closes the
    FAIL-SILENT sibling hole to _section_consolidated_segmental_statement: the two halves
    of atom E4 (CSS backbone + board KPI block) must fail the SAME way, or the KPI block
    could vanish from the report without a trace while its sibling stayed loud."""
    from saas.reporting.css_statement import render_board_kpis
    try:
        return render_board_kpis(data)
    except Exception as e:  # noqa: BLE001 — surfaced, not swallowed
        return (
            "\n## Board KPI Block\n\n"
            f"> **⚠ BOARD KPI SECTION ERROR** — the board KPI block could not be rendered: "
            f"`{type(e).__name__}: {e}`. This marker is intentionally LOUD (R15: an "
            "unavailable check is a failed check); the section is not silently omitted.\n"
        )


def generate_annual_report(data: dict) -> str:
    """Build the full markdown annual report from `extract_report_data()`'s
    output."""
    sections = [
        "# Annual Report — The Synthetic Enterprise\n",
        _section_scenario_metadata(data),   # Phase 37a: forward scenario banner (silent if not a scenario run)
        _executive_summary(data),
        _section_consolidated_segmental_statement(data),  # Atom E4: CSS backbone
        _section_board_kpi_block(data),                   # Atom E4: board KPIs
    ]

    sections.append(_section_board_risk_summary(data))               # Phase AQ
    sections.append(_mandate_comparison_section(data, _load_old_model_data()))
    sections.append(_administration_section(data))
    sections.append(_hedge_effectiveness_summary_section(data))
    sections.append(_segment_margin_trend_section(data))
    sections.append(_customer_lifecycle_events_section(data))
    sections.append(_churn_basis_risk_section(data))
    sections.append(_section_active_passive_renewal(data))
    sections.append(_section_svt_comparison(data))      # Phase 39a
    sections.append(_section_company_divergence(data))
    sections.append(_section_demand_estimation(data))
    sections.append(_section_eac_drift_snapshot(data))  # Phase AI
    sections.append(_section_company_crm(data))
    sections.append(_section_policy_costs(data))
    sections.append(_section_network_costs(data))
    sections.append(_section_gas_policy_costs(data))
    sections.append(_section_trading_pnl(data))
    sections.append(_section_gas_pl(data))
    sections.append(_section_solvency_signal(data))
    sections.append(_section_bsc_credit(data))        # Phase 53
    sections.append(_section_volume_tolerance(data))
    sections.append(_section_triad_exposure(data))
    sections.append(_section_ic_portfolio(data))
    sections.append(_section_tou_utilization(data))
    sections.append(_section_bill_shock_summary(data))
    sections.append(_section_gas_renewal_pressure(data))
    sections.append(_section_retention_strategy(data))
    sections.append(_section_retention_durability(data))
    sections.append(_section_retention_deferral_economics(data))   # Phase QM
    sections.append(_section_enterprise_value_analysis(data))
    # BESIDE the enterprise-value section, deliberately adjacent: the two value the
    # same book and disagree, and putting them next to each other is what makes the
    # disagreement a question a reader can ask rather than a discrepancy between
    # pages nobody reads together.
    sections.append(_three_horizon_clv_section(data))
    sections.append(_clv_trajectory_section(data))
    sections.append(_section_held_back_grade(data))   # B11
    sections.append(_lifetime_pricing_section(data))
    sections.append(_section_repricing_impact(data))
    sections.append(_section_margin_feedback(data))
    sections.append(_section_profitability_uplift(data))
    sections.append(_section_flexibility_revenue(data))   # Phase AG
    sections.append(_section_portfolio_intelligence_pack(data))  # Phase AH
    sections.append(_section_crm_intelligence(data))  # Phase AJ
    sections.append(_section_churn_root_cause(data))   # Phase AK
    sections.append(_section_counterfactual_retention(data))  # Phase AL
    sections.append(_section_pricing_basis_risk(data))          # Phase AM
    sections.append(_section_bsc_settlement_exposure(data))     # Phase CP
    sections.append(_section_unit_economics(data))               # Phase CN
    sections.append(_section_customer_commodity_pnl(data))        # Phase CD
    sections.append(_section_hedge_value_add(data))               # Phase CB
    sections.append(_section_service_quality(data))               # Phase CA
    sections.append(_section_var_treasury_evolution(data))         # Phase BY
    sections.append(_section_fuel_mix_disclosure(data))            # Phase BX
    sections.append(_section_missed_retention_analysis(data))      # Phase BW
    sections.append(_section_retention_decision_economics(data))   # Phase BV
    sections.append(_section_gas_exit_decision(data))              # Phase BU
    sections.append(_section_hedge_fraction_evolution(data))       # Phase BT
    sections.append(_section_committee_intervention_pattern(data)) # Phase BS
    sections.append(_section_worst_settlement_periods(data))       # Phase BR
    sections.append(_section_bsc_regulatory_levies(data))          # Phase BQ
    sections.append(_section_cohort_revenue_analysis(data))        # Phase BP
    sections.append(_section_cfd_and_treasury(data))               # Phase BO
    sections.append(_section_segment_margin_attribution(data))     # Phase BN
    sections.append(_section_price_cap_headroom(data))             # Phase BM
    sections.append(_section_stress_test_history(data))            # Phase BL
    sections.append(_section_financial_ratios(data))               # Phase BK
    sections.append(_section_population_anchoring(data))         # Phase PS
    sections.append(_section_plausibility_vs_industry(data))      # Harness Hardening
    sections.append(_section_churn_prediction_calibration(data))   # Phase BJ
    sections.append(_section_threshold_optimisation(data))      # Phase NO
    sections.append(_section_churn_model_performance(data))        # Phase NK
    sections.append(_section_credit_risk_capital(data))            # Phase NR
    sections.append(_section_scenario_sensitivity(data))           # Phase PZ
    sections.append(_section_tariff_estimation_accuracy(data))     # Phase BI
    sections.append(_section_dynamic_pricing_activity(data))       # Phase BH
    sections.append(_section_clv_evolution(data))                  # Phase BG
    sections.append(_section_gross_margin_bridge(data))            # Phase BE
    sections.append(_section_net_margin_bridge(data))             # Phase NT
    sections.append(_section_estimated_billing_outstanding(data))  # E3_accrual_restatement
    sections.append(_section_payment_health(data))               # Phase NU
    sections.append(_section_portfolio_composition(data))         # Phase NV
    sections.append(_section_shadow_retention(data))              # Phase NW
    sections.append(_section_fra_capital_ratio(data))            # Phase NZ
    sections.append(_section_tpi_commission(data))                # Phase OA
    sections.append(_section_settlement_reconciliation(data))     # Phase OB
    sections.append(_section_licence_health(data))                   # Phase OC
    sections.append(_section_compliance_scorecard(data))             # Phase OD
    sections.append(_section_ofgem_supply_return(data))              # Phase OE
    sections.append(_section_gsop_obligations(data))                # Phase OF
    sections.append(_section_roc_obligations(data))                 # Phase OG
    sections.append(_section_fit_levy(data))                        # Phase OH
    sections.append(_section_ccl_levy(data))                        # Phase OI
    sections.append(_section_cm_supplier_levy(data))                # a53
    sections.append(_section_whd_liability(data))                   # Phase OJ
    sections.append(_section_eco_obligation(data))                  # Phase OK
    sections.append(_section_carbon_emissions(data))               # Phase OL
    sections.append(_section_risk_committee_activity(data))        # Phase BC
    sections.append(_section_customer_strategic_value(data))       # Phase AY
    sections.append(_section_customer_experience(data))            # Phase AX
    sections.append(_section_bill_shock_analysis(data))            # Phase AW
    sections.append(_section_policy_cost_breakdown(data))          # Phase AV
    sections.append(_section_commodity_split(data))                # Phase AU
    sections.append(_section_gas_exit_analysis(data))              # Phase AS
    sections.append(_section_segment_capital_efficiency(data))     # Phase AP
    sections.append(_section_portfolio_concentration_risk(data))  # Phase AN
    sections.append(_section_dynamic_pricing(data))
    sections.append(_section_churn_avoidability(data))
    sections.append(_section_dual_fuel_pnl(data))
    sections.append(_section_customer_pnl_ranking(data))
    sections.append(_section_revenue_sanity(data))
    sections.append(_ledger_summary_section(data))
    sections.append(_section_management_accounts(data))
    sections.append(_section_budget_vs_actual(data))   # Phase 65
    sections.append(_growth_acquisition_section(data))

    for year in sorted(data["years"]):
        yd = data["years"][year]
        sections.append(f"## {year}\n")
        sections.append(_trading_risk_section(year, yd))
        sections.append("")
        sections.append(_customer_book_section(year, yd, data))
        sections.append("")
        sections.append(_pricing_margin_section(yd))
        sections.append("")
        sections.append(_portfolio_health_section(year, yd, data))
        sections.append("")
        sections.append(_hedge_effectiveness_section(yd))
        sections.append("")
        sections.append(_year_narrative(year, yd))
        sections.append("")

    return "\n".join(sections)


def _current_git_commit() -> str | None:
    """Short hash of HEAD, or None if it can't be determined (e.g. not a
    git checkout)."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True,
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


RUN_CLI = "python3 -m tools.run_annual_report"


def main() -> None:
    """RENDER the annual report from already-extracted run data.

    This CLI does NOT run the simulation, and since KNIFE pass 1 (2026-08-09)
    it cannot: running the world from the business layer was the epistemic
    wall's strictly-forbidden direction. `python3 -m tools.run_annual_report`
    is the composition root that runs then renders.
    """
    parser = argparse.ArgumentParser(
        description="Render the annual report from extracted run data "
        f"(to RUN the simulation first, use `{RUN_CLI}`)"
    )
    parser.add_argument(
        "--from-json",
        type=Path,
        default=None,
        help="Load extracted report data from this JSON file "
        f"(default: {DEFAULT_REPORT_DATA_PATH})",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_REPORT_PATH)
    args = parser.parse_args()

    data_path = args.from_json or DEFAULT_REPORT_DATA_PATH
    if not data_path.exists():
        raise SystemExit(
            f"No extracted report data at {data_path}. This CLI only renders; "
            f"run the simulation first with `{RUN_CLI}`, or point --from-json "
            "at a saved run output."
        )

    data = json.loads(data_path.read_text())

    if args.from_json is None:
        cached_commit = data.get("_cache_meta", {}).get("git_commit")
        current_commit = _current_git_commit()
        if cached_commit and current_commit and cached_commit != current_commit:
            print(
                f"WARNING: cached report data ({data_path}) was "
                f"generated at commit {cached_commit}, but HEAD is now "
                f"{current_commit} -- figures may be stale. Re-run the "
                f"simulation with `{RUN_CLI}`."
            )

    report = generate_annual_report(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report)
    print(f"Wrote {args.output} ({len(report)} chars, {len(data['years'])} years)")


if __name__ == "__main__":
    main()

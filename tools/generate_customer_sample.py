#!/usr/bin/env python3
"""Generate site/data/customer_sample.json -- consolidated per-customer ground truth.

Pulls from run output: financial summary, annual P&L, renewal events, basis risk,
and churn accuracy.  Behavioral trajectory fields (income_stress, life_events,
satisfaction, payment_behaviour) are null until run_phase2b emits them.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

# The SINGLE landed form of "round a figure that may legitimately be None"
# (W2_17, 2026-08-17). `round(d.get(k, 0), n)` handles a MISSING key but not a
# key PRESENT AND NULL, so it raised TypeError on every publish for four days
# once build_clv began recording `clv_gbp: null` for no-longer-supplied
# accounts -- and, separately, would have published 0 (a figure a reader takes
# as the company's belief) where the company computed nothing. Imported rather
# than re-declared: this shape must not be patched twice.
# See docs/staging/done/WORKER_FINDING_THE_PUBLISH_PATH_SWALLOWED_199_GENERATOR_CRASHES_2026-08-17.md
from tools.closing_estimate_run_money import cos_read_settlement
from tools.generate_customer_data import _round_or_none, meter_types_billed

PROJECT = Path(__file__).resolve().parent.parent
RUN_OUTPUT = PROJECT / "docs" / "reports" / "run_output_latest.json"
OUT_PATH = PROJECT / "site" / "data" / "customer_sample.json"


def _base_id(cid):
    if cid.endswith("g") and len(cid) > 1:
        return cid[:-1]
    return cid


def _occupancy_band(people_count):
    """The household-size band of a simulated headcount; None where the run recorded none."""
    if people_count is None:
        return None
    from simulation.household_physical_layer import band_for_headcount
    return band_for_headcount(int(people_count)).value


def _per_year(run, cid, settlement=None):
    """`cos_read_settlement_gbp` sits beside gross, never inside it: gross stays the world's margin
    on true demand, and the entry is what settlement at an estimated closing read takes off it
    (`tools.closing_estimate_run_money.cos_read_settlement`). Written only where it is non-zero."""
    out = []
    for yr in sorted(run.get("years", {}).keys()):
        ydata = run["years"][yr]
        cdata = ydata.get("per_customer", {}).get(cid)
        if cdata:
            row = {
                "year": int(yr),
                "gross_gbp": round(cdata.get("gross_gbp", 0), 2),
                "net_gbp": round(cdata.get("net_gbp", 0), 2),
                "tariff_min_gbp_per_mwh": round(cdata.get("tariff_min_gbp_per_mwh", 0), 2),
                "tariff_max_gbp_per_mwh": round(cdata.get("tariff_max_gbp_per_mwh", 0), 2),
            }
            moved = round((settlement or {}).get((cid, int(yr)), 0.0), 2)
            if moved:
                row["cos_read_settlement_gbp"] = moved
            out.append(row)
    return out


def _resolve_book():
    """Resolve the customer book through the single ``live_population()`` seam.

    Generator draw-wiring (PRODUCT-FIRST item 2, report-lookup generator):
    BYTE-IDENTICAL to the static ``CUSTOMERS`` literal while the
    director-reserved ``SE_DRAW_POPULATION`` flag is off (the seam returns
    ``list(CUSTOMERS)``); additively carries the SYN acquisition cohort when
    the flag is on. Extracted so the wiring is R15-testable both ways
    (tests/tools/test_generate_customer_sample_population_seam.py). The seam
    omits the hidden ground-truth ``cohort`` by construction (epistemic wall).
    """
    from simulation.live_population import live_population
    return live_population()


def generate(run_json_path=None, out_path=None, state_path=None):
    import re
    from datetime import datetime, timezone
    path = Path(run_json_path) if run_json_path else RUN_OUTPUT
    run = json.loads(path.read_text())

    cache_meta = run.get("_cache_meta", {})
    # fall back to extracting commit hash from filename (run_output_<hash>_<ts>.json)
    stem = path.stem
    m = re.search(r"run_output_([0-9a-f]{8})_", stem)
    git_commit = cache_meta.get("git_commit", m.group(1) if m else "unknown")
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    pcl = run.get("per_customer_lifetime", {})
    settlement = cos_read_settlement(run) if run.get("bills") else {}
    bba = run.get("by_billing_account", {})

    events_by_cid = defaultdict(list)
    for e in run.get("customer_events", []):
        events_by_cid[e["customer_id"]].append({
            "event_date": e["event_date"],
            "commodity": e["commodity"],
            "event_type": e["event_type"],
            "sim_churn_probability": e.get("realized_churn_probability", e.get("churn_probability")),
            "company_churn_estimate": e.get("company_churn_estimate"),
            "churn_estimate_error_pct": e.get("churn_estimate_error_pct"),
            "retention_offered": e.get("retention_offered"),
            "is_active_renewal": e.get("is_active_renewal"),
            "unit_rate_gbp_per_mwh": e.get("unit_rate_gbp_per_mwh"),
        })

    basis_by_cid = defaultdict(list)
    for t in run.get("basis_risk_terms", []):
        basis_by_cid[t["customer_id"]].append({
            "commodity": t["commodity"],
            "term_start": t["term_start"],
            "company_fwd_gbp_per_mwh": round(t.get("company_fwd_gbp_per_mwh") or 0, 4),
            "sim_fwd_gbp_per_mwh": round(t.get("sim_fwd_gbp_per_mwh") or 0, 4),
            "tariff_error_pct": round(t.get("tariff_error_pct") or 0, 4),
        })

    churn_acc_by_cid = defaultdict(list)
    for r in run.get("churn_basis_risk", []):
        churn_acc_by_cid[r["customer_id"]].append({
            "term_start": r.get("term_start"),
            "sim_churn_probability": r.get("sim_churn_probability"),
            "company_churn_estimate": r.get("company_churn_estimate"),
            "churn_estimate_error_pct": r.get("churn_estimate_error_pct"),
            "is_active_renewal": r.get("is_active_renewal"),
            "unit_rate_gbp_per_mwh": r.get("unit_rate_gbp_per_mwh"),
            "rate_vs_svt_pct": r.get("rate_vs_svt_pct"),
        })

    behavioral = run.get("per_customer_behavioral", {})
    _people_by_household = (run.get("people_count_by_household") or {}).get("households", {})

    # Phase RU: solicited feedback survey engine (FEEDBACK_AND_REPUTATION.md Layer 1).
    # Dispatched once per electricity renewal term, keyed by billing_account (== cid
    # for electricity legs -- see saas/customer_reaction.py::_billing_account_id).
    feedback_by_cid = defaultdict(list)
    for e in run.get("feedback_survey_log", []):
        feedback_by_cid[e["customer_id"]].append({
            "term_start": e["term_start"],
            "true_satisfaction": e.get("true_satisfaction"),
            "csat_responded": e.get("csat_responded"),
            "csat_score_0_10": e.get("csat_score_0_10"),
            "nps_responded": e.get("nps_responded"),
            "nps_score_0_10": e.get("nps_score_0_10"),
        })
    reputation_events_by_cid = defaultdict(list)
    for e in run.get("reputation_events_log", []):
        reputation_events_by_cid[e["customer_id"]].append({
            "date": e["date"],
            "event_type": e["event_type"],
            "days_to_resolve": e.get("days_to_resolve"),
        })

    # Nudge Physics Layer 1 (NUDGE_PHYSICS.md): SIM-side hidden companion log --
    # framing_type is company-observable (its own comms-cohort choice), but
    # susceptibility/effectiveness_multiplier are ground truth the company
    # never reads. Exposed here only for Sim-tab / Customer-360 verification.
    nudge_physics_by_cid = defaultdict(list)
    for e in run.get("nudge_physics_log", []):
        nudge_physics_by_cid[e["customer_id"]].append({
            "event_date": e["event_date"],
            "framing_type": e.get("framing_type"),
            "susceptibility": e.get("susceptibility"),
            "effectiveness_multiplier": e.get("effectiveness_multiplier"),
            "outcome": e.get("outcome"),
        })

    # Layer 2 "model-complexity flavour" evidence (2026-07-10, director page
    # comment on /sim/: "No info on smart meters. Duel fuel. House type.
    # Business type consumption"). The book is resolved through the SINGLE
    # `live_population()` seam (generator draw-wiring, PRODUCT-FIRST item 2,
    # report-lookup generator) rather than importing the static CUSTOMERS
    # literal directly: BYTE-IDENTICAL while `SE_DRAW_POPULATION` is off, and
    # when the director-reserved flag is on the lookup ADDITIVELY carries the
    # SYN acquisition cohort, so a SYN customer appearing in the run's
    # per_customer_lifetime resolves its saas-shaped observables (segment/
    # commodity) here instead of the `{}`-default. This is SIM-side generation
    # data (same basis as the household_segments archetypes below), MUST NEVER
    # be read by company/** code; the seam omits the hidden ground-truth
    # `cohort` by construction (epistemic wall).
    _RAW_CUSTOMERS = _resolve_book()
    _customer_by_id = {c["customer_id"]: c for c in _RAW_CUSTOMERS}
    _billed_meter = meter_types_billed(run)
    _bases_with_leg = defaultdict(set)
    for _cid in pcl.keys():
        _bases_with_leg[_base_id(_cid)].add(
            _customer_by_id.get(_cid, {}).get("commodity", "electricity")
        )

    sample = {}
    for cid, cdata in sorted(pcl.items()):
        base = _base_id(cid)
        is_gas = cid.endswith("g") and cid != base
        clv_data = bba.get(base, {}) if not is_gas else {}
        _beh = behavioral.get(cid) or {}

        _segment = cdata.get("segment", "resi")
        _commodity = cdata.get("commodity", "electricity")
        _payment_channel = None
        _fuel_poverty = None
        _tenure = None
        _occupancy = None
        _raw = _customer_by_id.get(cid, {})
        _home_type = _raw.get("home_type")
        # From the reads the run billed, the one home the customer page's meter label uses too.
        # The book above carries no smart flag for a drawn household, so this printed "Smart
        # meter: No" on 56 households billed on smart reads (129e7de698 book). None: no read.
        _smart_meter = ({"smart": True, "traditional": False}.get(_billed_meter[cid])
                        if cid in _billed_meter else None)
        _dual_fuel = len(_bases_with_leg.get(base, set())) >= 2
        # Engagement archetype (Phase 33/CORE_FIDELITY_PHASES.md Layer 1) drives
        # active/passive renewal in run_phase2b.py for EVERY segment (billing_account
        # is looked up unconditionally there, not resi-gated) -- unlike
        # fuel_poverty/tenure/occupancy below, this is not resi-specific. SIM-internal
        # ground truth, evidence-surface purpose only: MUST NEVER be read by
        # company/** code.
        from simulation.household_segments import engagement_level_for_customer
        _engagement_level = engagement_level_for_customer(base).value
        if _segment == "resi":
            # Layer 2 dimensions 1-4 (2026-07-09/10): SIM-internal ground truth
            # (payment channel / fuel poverty / tenure / occupancy archetype),
            # shown here for the SIM tab's own evidence-surface purpose only --
            # MUST NEVER be read by company/** code.
            from simulation.household_segments import (
                fuel_poverty_for_customer,
                payment_channel_for_customer,
                tenure_for_customer,
            )
            _channel = payment_channel_for_customer(cid, _commodity)
            _payment_channel = _channel.value
            _fuel_poverty = fuel_poverty_for_customer(cid, _channel)
            # Tenure/occupancy are household-level (not per-fuel) traits --
            # keyed on `base` (the billing_account), matching how
            # simulation/customer_events.py / run_phase2b.py apply them.
            _tenure = tenure_for_customer(base).value
            # The headcount the run simulated, never a second draw. `occupancy_for_customer` was
            # one, and agreed with the run's band for 107 of 388 households (2026-12-12). A run
            # that did not record it publishes None.
            _occupancy = _occupancy_band(_people_by_household.get(base))

        sample[cid] = {
            "account_id": cid,
            "base_account_id": base,
            "segment": _segment,
            "commodity": _commodity,
            "engagement_level": _engagement_level,
            "payment_channel": _payment_channel,
            "fuel_poverty": _fuel_poverty,
            "tenure": _tenure,
            "occupancy": _occupancy,
            "home_type": _home_type,
            "smart_meter": _smart_meter,
            "dual_fuel": _dual_fuel,
            "acquisition_date": cdata.get("acquisition_date"),
            "lifetime_revenue_gbp": round(cdata.get("revenue_gbp", 0), 2),
            "lifetime_gross_gbp": round(cdata.get("gross_gbp", 0), 2),
            "lifetime_net_gbp": round(cdata.get("net_gbp", 0), 2),
            "cost_to_serve_gbp": round(cdata.get("cost_to_serve_gbp", 0), 2),
            "lifetime_net_after_cts_gbp": round(
                cdata.get("net_margin_after_cost_to_serve_gbp", 0), 2
            ),
            # Forward-looking BILLING-ACCOUNT figures: null (never 0) where this
            # record carries none -- an account no longer supplied has no CLV,
            # and 0 would read as "the company believes this customer is worth
            # nothing". Same doctrine as generate_customer_data.py.
            "clv_gbp": _round_or_none(clv_data.get("clv_gbp"), 2),
            "latest_churn_probability": _round_or_none(
                clv_data.get("latest_churn_probability"), 4
            ),
            "expected_lifetime_periods": _round_or_none(
                clv_data.get("expected_lifetime_periods"), 2
            ),
            "annual_pnl": _per_year(run, cid, settlement),
            "renewal_events": events_by_cid.get(cid, []),
            "basis_risk_by_term": basis_by_cid.get(cid, []),
            "churn_accuracy_by_renewal": churn_acc_by_cid.get(cid, []),
            "income_stress_trajectory": _beh.get("income_stress_trajectory"),
            "life_event_history": _beh.get("life_event_history"),
            "satisfaction_score_trajectory": _beh.get("satisfaction_score_trajectory") or None,
            "payment_behaviour_analytics": {
                "score": _beh.get("payment_behaviour_score"),
                "metrics": _beh.get("payment_behaviour_metrics"),
            } if _beh else None,
            "payment_miss_trajectory": _beh.get("payment_miss_trajectory") or [],
            "bill_shock_history": _beh.get("bill_shock_history") or [],
            # Phase RU: solicited feedback survey engine. Dispatched on the electricity
            # leg only (dual-fuel gas legs share the same household -- see base_account_id).
            "feedback_survey_history": [] if is_gas else feedback_by_cid.get(cid, []),
            "reputation_events": [] if is_gas else reputation_events_by_cid.get(cid, []),
            "nudge_physics_history": [] if is_gas else nudge_physics_by_cid.get(cid, []),
            "data_status": {
                "financial": "complete",
                "renewal_events": "complete",
                "basis_risk": "complete",
                "churn_accuracy": "complete",
                "income_stress_trajectory": "complete" if _beh else "pending_sim_emission",
                "life_event_history": "complete" if _beh else "pending_sim_emission",
                "satisfaction_score_trajectory": "complete" if _beh.get("satisfaction_score_trajectory") else "pending_sim_emission",
                "payment_behaviour_analytics": "complete" if _beh else "pending_sim_emission",
                "payment_miss_trajectory": "complete" if _beh.get("payment_miss_trajectory") else "pending_sim_emission",
                "bill_shock_history": "complete" if _beh else "pending_sim_emission",
                # Phase RU: complaints infrastructure (company/crm/complaints.py) is now
                # wired live via simulation/feedback_survey.py's dispatch_complaint_and_resolution
                # -- a customer with zero entries in reputation_events genuinely had no
                # complaint this run, not a missing-data gap.
                "feedback_survey_history": "complete" if not is_gas else "see_electricity_account",
                "complaint_history": "complete" if not is_gas else "see_electricity_account",
                "nudge_physics_history": "complete" if not is_gas else "see_electricity_account",
            },
        }

    meta = {
        "generated_at": generated_at,
        "git_commit": git_commit,
        "customer_count": len(sample),
        "note": (
            "Consolidated per-customer ground truth. Fields marked pending_sim_emission "
            "will be populated once run_phase2b emits behavioral trajectories."
        ),
    }

    out = {"meta": meta, "customers": sample}
    _out_path = Path(out_path) if out_path else OUT_PATH
    _out_path.parent.mkdir(parents=True, exist_ok=True)
    out_text = json.dumps(out, indent=2)
    _out_path.write_text(out_text)
    # Also publish to site/state/ for stable URL (poesys.net/state/customer_sample.json)
    _state_path = Path(state_path) if state_path else (PROJECT / "site" / "state" / "customer_sample.json")
    _state_path.parent.mkdir(parents=True, exist_ok=True)
    _state_path.write_text(out_text)
    print(f"Generated {_out_path} ({len(sample)} customers)")
    return _out_path


if __name__ == "__main__":
    generate(sys.argv[1] if len(sys.argv) > 1 else None)

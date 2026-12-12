"""Tests for tools/generate_customer_sample.py -- focused on the 2026-07-09
payment_channel/fuel_poverty fields added for Layer 2 dimensions 1-2
(CORE_FIDELITY_BEFORE_LOOPS Phase 2).

All tests pass explicit out_path/state_path (tmp_path-based) -- generate()
writes to the real site/data + site/state paths by default, and a first
version of this file that omitted these overrides clobbered the real,
committed customer_sample.json with test fixture data.
"""
import json

from tools.generate_customer_sample import generate


def _minimal_run(tmp_path, customers, meter_read_log=(), people=None):
    run = {
        "meter_read_log": list(meter_read_log),
        "per_customer_lifetime": customers,
        "by_billing_account": {},
        "customer_events": [],
        "basis_risk_by_billing_account": {},
        "churn_accuracy_by_billing_account": {},
        "per_customer_behavioral": {},
        "years": {},
        "feedback_survey_log": [],
        "reputation_events_log": [],
        "nudge_physics_log": [],
    }
    if people is not None:
        run["people_count_by_household"] = {"data_regime": "synthetic", "households": people}
    run_json = tmp_path / "run.json"
    run_json.write_text(json.dumps(run))
    return run_json


def _generate(tmp_path, customers, meter_read_log=()):
    run_json = _minimal_run(tmp_path, customers, meter_read_log)
    out_path = tmp_path / "customer_sample.json"
    state_path = tmp_path / "state_customer_sample.json"
    generate(str(run_json), out_path=str(out_path), state_path=str(state_path))
    return json.loads(out_path.read_text())


def test_resi_customer_gets_payment_channel_and_fuel_poverty_fields(tmp_path):
    customers = {
        "C1": {"segment": "resi", "commodity": "electricity", "acquisition_date": "2020-01-01",
               "revenue_gbp": 100.0, "gross_gbp": 50.0, "net_gbp": 20.0},
    }
    out = _generate(tmp_path, customers)
    c1 = out["customers"]["C1"]
    assert c1["payment_channel"] in ("direct_debit", "standard_credit")
    assert isinstance(c1["fuel_poverty"], bool)
    assert c1["tenure"] in ("owner_occupier", "private_renter", "social_renter")
    # The fixture run records no headcount, so there is no occupancy to publish.
    assert c1["occupancy"] is None


def test_ic_customer_has_null_payment_channel_and_fuel_poverty(tmp_path):
    """Payment-channel/fuel-poverty/tenure archetypes are a resi-only concept
    (I&C/SME use bacs/chaps, not a household DD-vs-standard-credit split)."""
    customers = {
        "C_IC1": {"segment": "I&C", "commodity": "electricity", "acquisition_date": "2020-01-01",
                  "revenue_gbp": 100000.0, "gross_gbp": 5000.0, "net_gbp": 2000.0},
    }
    out = _generate(tmp_path, customers)
    ic = out["customers"]["C_IC1"]
    assert ic["payment_channel"] is None
    assert ic["fuel_poverty"] is None
    assert ic["tenure"] is None
    assert ic["occupancy"] is None


def test_resi_customer_gets_engagement_level(tmp_path):
    """2026-07-10, C1_segment_layers self-refill draw: engagement_level
    (simulation/household_segments.py, drives active/passive renewal for
    EVERY segment in run_phase2b.py) was computed but never surfaced
    anywhere on the SIM tab -- a real gap, now fixed."""
    customers = {
        "C1": {"segment": "resi", "commodity": "electricity", "acquisition_date": "2020-01-01",
               "revenue_gbp": 100.0, "gross_gbp": 50.0, "net_gbp": 20.0},
    }
    out = _generate(tmp_path, customers)
    assert out["customers"]["C1"]["engagement_level"] in ("active", "passive", "disengaged")


def test_ic_customer_also_gets_engagement_level(tmp_path):
    """Unlike payment_channel/fuel_poverty/tenure/occupancy, engagement_level
    is NOT resi-gated -- run_phase2b.py looks it up unconditionally for
    every billing_account regardless of segment."""
    customers = {
        "C_IC1": {"segment": "I&C", "commodity": "electricity", "acquisition_date": "2020-01-01",
                  "revenue_gbp": 100000.0, "gross_gbp": 5000.0, "net_gbp": 2000.0},
    }
    out = _generate(tmp_path, customers)
    assert out["customers"]["C_IC1"]["engagement_level"] in ("active", "passive", "disengaged")


def test_engagement_level_deterministic_and_shared_across_dual_fuel_legs(tmp_path):
    """engagement_level_for_customer() is keyed on the household base_id
    (billing_account), matching run_phase2b.py's own lookup -- a dual-fuel
    household's gas leg must resolve to the SAME engagement level as its
    electricity leg."""
    customers = {
        "C1": {"segment": "resi", "commodity": "electricity", "acquisition_date": "2020-01-01",
               "revenue_gbp": 100.0, "gross_gbp": 50.0, "net_gbp": 20.0},
        "C1g": {"segment": "resi", "commodity": "gas", "acquisition_date": "2020-01-01",
                "revenue_gbp": 50.0, "gross_gbp": 20.0, "net_gbp": 10.0},
    }
    out = _generate(tmp_path, customers)
    assert out["customers"]["C1"]["engagement_level"] == out["customers"]["C1g"]["engagement_level"]


def test_gas_twin_gets_same_tenure_and_occupancy_as_electricity_leg(tmp_path):
    """Tenure/occupancy are household-level (not per-fuel) traits -- a
    dual-fuel household's gas leg must resolve to the SAME tenure/occupancy
    as its electricity leg (both keyed on base_account_id), unlike
    payment_channel/fuel_poverty which are legitimately fuel-specific."""
    customers = {
        "C1": {"segment": "resi", "commodity": "electricity", "acquisition_date": "2020-01-01",
               "revenue_gbp": 100.0, "gross_gbp": 50.0, "net_gbp": 20.0},
        "C1g": {"segment": "resi", "commodity": "gas", "acquisition_date": "2020-01-01",
                "revenue_gbp": 50.0, "gross_gbp": 20.0, "net_gbp": 8.0},
    }
    out = _generate(tmp_path, customers)
    assert out["customers"]["C1"]["tenure"] == out["customers"]["C1g"]["tenure"]
    assert out["customers"]["C1"]["occupancy"] == out["customers"]["C1g"]["occupancy"]


def test_payment_channel_deterministic_across_regeneration(tmp_path):
    customers = {
        "C7": {"segment": "resi", "commodity": "electricity", "acquisition_date": "2019-06-01",
               "revenue_gbp": 200.0, "gross_gbp": 80.0, "net_gbp": 30.0},
    }
    out1 = _generate(tmp_path, customers)
    out2 = _generate(tmp_path, customers)
    assert out1["customers"]["C7"]["payment_channel"] == out2["customers"]["C7"]["payment_channel"]
    assert out1["customers"]["C7"]["fuel_poverty"] == out2["customers"]["C7"]["fuel_poverty"]


# --- smart_meter / home_type / dual_fuel (2026-07-10, director page comment
# on /sim/: "No info on smart meters. Duel fuel. House type. Business type
# consumption") -- sourced from saas/customers.py, real per-customer_id data ---

def test_home_type_sourced_from_raw_customer_record(tmp_path):
    customers = {
        "C1": {"segment": "resi", "commodity": "electricity", "acquisition_date": "2016-01-01",
               "revenue_gbp": 100.0, "gross_gbp": 50.0, "net_gbp": 20.0},
    }
    out = _generate(tmp_path, customers)
    assert out["customers"]["C1"]["home_type"] == "urban_flat"


def test_smart_meter_is_the_meter_the_run_billed_on_not_the_roster_flag(tmp_path):
    """The roster carries no smart flag for a drawn household, so reading it printed "Smart meter:
    No" on 56 households the run billed on smart reads (129e7de698 book). C3's roster says not
    smart and C1's says smart; the reads say the opposite of each, so a roster read fails both."""
    customers = {
        cid: {"segment": "resi", "commodity": "electricity", "acquisition_date": "2016-01-01",
              "revenue_gbp": 100.0, "gross_gbp": 50.0, "net_gbp": 20.0}
        for cid in ("C1", "C3", "C4")
    }
    reads = [{"customer_id": "C1", "period_end": "2016-01-31", "meter_type": "traditional"},
             {"customer_id": "C3", "period_end": "2016-01-31", "meter_type": "smart"}]
    out = _generate(tmp_path, customers, reads)["customers"]
    assert out["C1"]["smart_meter"] is False
    assert out["C3"]["smart_meter"] is True
    assert out["C4"]["smart_meter"] is None, "no read: we cannot tell, and must not say No"


def test_business_customer_home_type_is_the_business_premises_type(tmp_path, monkeypatch):
    """home_type doubles as the "business type" signal for I&C/SME accounts
    (no separate field exists in saas/customers.py -- same key, segment-aware
    label on the rendering side).

    SERVES I&C EXPLICITLY (2026-08-27). This is a CAPABILITY test: it asks whether the renderer
    can label an industrial account, not whether the company currently has one. The director
    suspended I&C on 2026-08-24, so `_resolve_book()` -- which the generator reads its roster
    from -- no longer carries C_IC1, and `home_type` came back None. The curriculum rules this
    case in as many words: "a supplier that has never onboarded an I&C customer still has to be
    able to." The override is read at CALL time by `served_segments()`, so setting it here is
    enough; no module reload is needed, unlike the run_phase2b rosters that bind at import.
    """
    monkeypatch.setenv("SE_SERVED_SEGMENTS", "resi,SME,I&C")
    customers = {
        "C_IC1": {"segment": "I&C", "commodity": "electricity", "acquisition_date": "2016-01-01",
                  "revenue_gbp": 100000.0, "gross_gbp": 5000.0, "net_gbp": 2000.0},
    }
    out = _generate(tmp_path, customers)
    assert out["customers"]["C_IC1"]["home_type"] == "warehouse_unit"


def test_dual_fuel_true_when_both_legs_present(tmp_path):
    customers = {
        "C1": {"segment": "resi", "commodity": "electricity", "acquisition_date": "2016-01-01",
               "revenue_gbp": 100.0, "gross_gbp": 50.0, "net_gbp": 20.0},
        "C1g": {"segment": "resi", "commodity": "gas", "acquisition_date": "2016-01-01",
                "revenue_gbp": 50.0, "gross_gbp": 20.0, "net_gbp": 8.0},
    }
    out = _generate(tmp_path, customers)
    assert out["customers"]["C1"]["dual_fuel"] is True
    assert out["customers"]["C1g"]["dual_fuel"] is True


def test_dual_fuel_false_when_only_one_leg_present(tmp_path):
    customers = {
        "C7": {"segment": "resi", "commodity": "electricity", "acquisition_date": "2019-06-01",
               "revenue_gbp": 200.0, "gross_gbp": 80.0, "net_gbp": 30.0},
    }
    out = _generate(tmp_path, customers)
    assert out["customers"]["C7"]["dual_fuel"] is False


# --- The four-day publish freeze (2026-08-13..17) -------------------------------
#
# `WORKER_FINDING_THE_PUBLISH_PATH_SWALLOWED_199_GENERATOR_CRASHES_2026-08-17.md`, BLOCKING.
# Once `build_clv` began recording `clv_gbp: null` for accounts no longer supplied (correct
# behaviour -- an account that has left has no lifetime value), every publish raised
# `TypeError: type NoneType doesn't define __round__ method` here, because
# `round(d.get(k, 0), n)` handles a MISSING key and not a key PRESENT AND NULL. 100 of the
# 199 crashes were this generator. Nothing in this file could see it: every fixture above
# passes `by_billing_account: {}`, so no test ever put a null CLV in front of it.

def _run_with_billing_accounts(tmp_path, customers, by_billing_account):
    run = {
        "per_customer_lifetime": customers,
        "by_billing_account": by_billing_account,
        "customer_events": [],
        "basis_risk_by_billing_account": {},
        "churn_accuracy_by_billing_account": {},
        "per_customer_behavioral": {},
        "years": {},
        "feedback_survey_log": [],
        "reputation_events_log": [],
        "nudge_physics_log": [],
    }
    run_json = tmp_path / "run_bba.json"
    run_json.write_text(json.dumps(run))
    out_path = tmp_path / "customer_sample_bba.json"
    state_path = tmp_path / "state_customer_sample_bba.json"
    generate(str(run_json), out_path=str(out_path), state_path=str(state_path))
    return json.loads(out_path.read_text())


_LEFT = {"segment": "resi", "commodity": "electricity", "acquisition_date": "2016-01-01",
         "revenue_gbp": 100.0, "gross_gbp": 50.0, "net_gbp": 20.0}


def test_a_null_clv_does_not_crash_the_generator(tmp_path):
    """MUTATION: restore `round(clv_data.get("clv_gbp", 0), 2)` and this raises TypeError --
    the exact exception that froze site/data/customer_sample.json for four days."""
    out = _run_with_billing_accounts(
        tmp_path, {"C1": dict(_LEFT)},
        {"C1": {"clv_gbp": None, "latest_churn_probability": None,
                "expected_lifetime_periods": None}})
    assert "C1" in out["customers"]


def test_a_null_clv_publishes_null_and_never_the_number_zero(tmp_path):
    """The second half of the same defect, and the reason the fix is `_round_or_none` rather
    than `or 0`: 0 is a value a reader takes as the company's belief about this customer's
    worth. Same doctrine as tools/generate_customer_data.py."""
    out = _run_with_billing_accounts(
        tmp_path, {"C1": dict(_LEFT)},
        {"C1": {"clv_gbp": None, "latest_churn_probability": None,
                "expected_lifetime_periods": None}})
    rec = out["customers"]["C1"]
    assert rec["clv_gbp"] is None
    assert rec["latest_churn_probability"] is None
    assert rec["expected_lifetime_periods"] is None


def test_a_populated_clv_still_rounds(tmp_path):
    """The fix must not turn every figure into None -- the control has to be able to fail in
    the other direction too."""
    out = _run_with_billing_accounts(
        tmp_path, {"C1": dict(_LEFT)},
        {"C1": {"clv_gbp": 2840.4567, "latest_churn_probability": 0.123456,
                "expected_lifetime_periods": 7.891}})
    rec = out["customers"]["C1"]
    assert rec["clv_gbp"] == 2840.46
    assert rec["latest_churn_probability"] == 0.1235
    assert rec["expected_lifetime_periods"] == 7.89


def test_the_landed_rounding_helper_is_imported_not_re_declared(tmp_path):
    """Closure item 3 of the finding: this shape must not be patched twice. If a local copy
    of `_round_or_none` ever appears here, the two will drift."""
    import tools.generate_customer_data as gcd
    import tools.generate_customer_sample as gcs
    assert gcs._round_or_none is gcd._round_or_none


def test_occupancy_is_the_band_of_the_headcount_the_run_simulated(tmp_path):
    """The published occupancy is the run's own headcount, never a second draw of household size.

    The defect (2026-12-12): it was `household_segments.occupancy_for_customer`, a coin on its own
    stream, and agreed with the run's band for 107 of 388 households. Forty homes of six would
    all come out `five_plus_person` from the run's count; the coin gives that band about 7% of the
    time, so reverting to it fails here."""
    ids = [f"SYN-OCC-{i:03d}" for i in range(40)]
    customers = {cid: {"segment": "resi", "commodity": "electricity",
                       "acquisition_date": "2020-01-01", "revenue_gbp": 1.0,
                       "gross_gbp": 1.0, "net_gbp": 1.0} for cid in ids}
    people = {cid: 6 for cid in ids}
    people[ids[0]] = 1
    run_json = _minimal_run(tmp_path, customers, people=people)
    out_path = tmp_path / "customer_sample.json"
    generate(str(run_json), out_path=str(out_path), state_path=str(tmp_path / "s.json"))
    out = json.loads(out_path.read_text())["customers"]
    assert out[ids[0]]["occupancy"] == "one_person"
    assert {out[cid]["occupancy"] for cid in ids[1:]} == {"five_plus_person"}

"""C30: the SVT letter goes only where a twin run's holdout says it does not lower the stay share.

The rule is the company's (`contact_programme.UpliftEvidence`): its own coin-drawn holdout on a twin
run, read back by cell of what it knew at the send, cut at the date it decides on. The partition is
checked on the door, where every leg is one call; one short real run checks that the run loop asks
it, that it can both send and withhold, and that a run without it writes nothing new.
"""
from __future__ import annotations

import json
from dataclasses import replace

import pytest

from company.interfaces.contact_programme import UpliftEvidence, contact_features
from company.policy.decision_policy import CURRENT_POLICY, policy_scope


def _twin(n=20, *, treated_leave_none=True, dated="2014-01-01", leave_on="2014-06-01"):
    """A twin's rows: payment-record-less accounts lose their treated half; payers lose nobody."""
    rows = []
    for i in range(n):
        band = None if i % 2 else "GOOD"
        arm = "treated" if (i // 2) % 2 else "holdout"
        cid = f"T-{i}"
        first = {"customer_id": cid, "event_date": dated, "event_type": "stayed",
                 "contact_arm": arm, "company_payment_behaviour": band,
                 "company_trailing_bill_gbp": 600.0 + i, "company_tenure_years": 1.0 + i / 10,
                 "sim_p_depart_uncontacted": 0.99}
        rows.append(first)
        if band is None and arm == "treated" and treated_leave_none:
            rows.append({**first, "event_date": leave_on, "event_type": "churned",
                         "contact_arm": arm})
    return rows


_NONE = {"company_payment_behaviour": None, "company_trailing_bill_gbp": None,
         "company_tenure_years": None}
_PAYS = {"company_payment_behaviour": "EXCELLENT", "company_trailing_bill_gbp": 700.0,
         "company_tenure_years": 3.0}


def test_the_door_can_send_withhold_and_fall_back_to_the_flat_rule():
    """DEFECT: the uplift sender never withholds (it is the flat rule under a new name), or never
    sends (every reach test passes on a sender that withholds everything), or withholds where it
    knows nothing. MUTATION: `uplift >= 0.0` -> `uplift > 0.0` reds the payers' send (their uplift
    is exactly 0); `return {"send": True ...}` -> False on no evidence reds the third leg."""
    ev = UpliftEvidence(_twin())
    withheld = ev.decide(_NONE, "2016-01-01")
    sent = ev.decide(_PAYS, "2016-01-01")
    blind = ev.decide(_PAYS, "2014-06-01")
    assert sent["send"] and not withheld["send"] and blind["send"]
    assert withheld["uplift"] < 0 and sent["uplift"] == 0.0
    assert blind["level"] == "no evidence by this date"


def test_evidence_is_read_only_once_its_window_has_closed():
    """DEFECT: the sender reads a twin outcome dated after its own decision (the twin's 2022 deciding
    a 2017 send). MUTATION: dropping `a["end"] <= until` lets a decision on 2014-12-31 read windows
    that close 2015-01-01, and it withholds."""
    ev = UpliftEvidence(_twin())
    assert ev.decide(_NONE, "2014-12-31")["send"]
    assert not ev.decide(_NONE, "2015-01-01")["send"]


def test_a_cell_with_one_arm_backs_off_to_its_payment_band_then_the_whole_twin():
    """DEFECT: a cell with no holdout is read as an uplift of the treated share alone, or sends by
    default where the band has evidence. MUTATION: dropping the payment-band level leaves a payer whose
    cell lacks an arm reading the whole twin; the at-risk account, with no band rows, must."""
    ev = UpliftEvidence(_twin())
    risky = {"company_payment_behaviour": "POOR", "company_trailing_bill_gbp": 700.0,
             "company_tenure_years": 3.0}
    assert ev.decide(risky, "2016-01-01")["level"] == "whole twin"
    assert ev.decide(_PAYS, "2016-01-01")["level"] in ("cell", "payment band")


def test_the_evidence_reads_no_world_field():
    """DEFECT: a twin row's `sim_*` truth reaches the company's evidence. MUTATION: reading the row
    whole instead of `_EVIDENCE_FIELDS` puts `sim_p_depart_uncontacted` in an account's features."""
    ev = UpliftEvidence(_twin())
    assert not any(k.startswith("sim_") for a in ev.accounts for k in a["features"])


def test_features_read_only_bills_settled_before_the_send():
    """DEFECT: the bill or tenure the company decides on includes a bill it had not yet raised.
    MUTATION: dropping `if d >= start: continue` adds the 2016-02 bill to the 2016-01 send."""
    recs = [{"settlement_date": "2015-03-01", "revenue_gbp": 50.0},
            {"settlement_date": "2015-12-01", "revenue_gbp": 70.0},
            {"settlement_date": "2016-02-01", "revenue_gbp": 999.0}]
    f = contact_features(recs, "2016-01-01", "GOOD")
    assert f["company_trailing_bill_gbp"] == 120.0
    assert f["company_tenure_years"] == round(306 / 365.25, 3)
    assert contact_features([], "2016-01-01", None)["company_trailing_bill_gbp"] is None


@pytest.fixture(scope="module")
def _runs(tmp_path_factory):
    from simulation.run_phase2b import main
    evidence = tmp_path_factory.mktemp("twin") / "twin.json"
    evidence.write_text(json.dumps({"svt_decisions": _twin(40)}))
    base = replace(CURRENT_POLICY, name="svt_once_per_stint_uplift_off",
                   svt_contact_instrument="cmoc_letter", svt_contact_once_per_stint=True)
    on = replace(base, name="svt_once_per_stint_uplift_on",
                 svt_contact_uplift_evidence=str(evidence))
    out = {}
    for key, policy in (("off", base), ("on", on)):
        with policy_scope(policy):
            out[key] = main(report_end="2017-02-28", policy=policy,
                            gap_ledger_path=tmp_path_factory.mktemp("gap") / "gap.json",
                            )["svt_decisions"]
    return out


def test_the_run_sends_where_the_twin_says_and_withholds_where_it_does_not(_runs):
    """DEFECT: the run loop ignores the evidence (sends to every first segment) or withholds from
    all. MUTATION: dropping `_svt_contact_choice["send"]` from the send's guard sends to the
    payment-record-less accounts; forcing it False sends to nobody."""
    chosen = [r for r in _runs["on"] if "company_uplift_choice" in r]
    sent = [r for r in chosen if r["company_uplift_choice"]["send"]]
    held = [r for r in chosen if not r["company_uplift_choice"]["send"]]
    assert sent and held, f"{len(sent)} sent, {len(held)} withheld: one side of the rule never ran"
    assert all(r["contact_instrument"] == "cmoc_letter" for r in sent)
    assert not any(r["contact_instrument"] == "cmoc_letter" for r in held)
    # The twin's payers lose nobody, so no payer is withheld. An at-risk account has no band rows
    # and reads the whole twin, which the record-less band drags below zero: withheld too.
    assert not any(r["company_payment_behaviour"] in ("EXCELLENT", "GOOD", "FAIR") for r in held)
    assert any(r["company_payment_behaviour"] is None for r in held)


def test_a_run_without_the_evidence_writes_nothing_new(_runs):
    """DEFECT: the switch off still computes and writes the company's features or a choice, so every
    standing run's rows move. MUTATION: dropping the `holdout or uplift` guard writes features on
    every send."""
    new = {"company_uplift_choice", "company_trailing_bill_gbp", "company_tenure_years"}
    assert _runs["off"] and not any(new & r.keys() for r in _runs["off"])

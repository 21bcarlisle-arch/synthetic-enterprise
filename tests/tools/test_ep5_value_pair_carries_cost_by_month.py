"""The in-tree EP5 value pair refuses a pair that cannot be graded.

Defects this catches: an `ep5` block written without `ep5_cost_by_month` (S2-b and the one-account 2022
table then cannot be read, and nothing outside this module forces the copy), and a member file and a
control file produced under different pins (the pair would difference two trees).
"""
import pytest

from tools.ep5_value_pair import Refused, arm_keep, check_pins, ep5_block

_CBM = {"booked_by_month": [{"month": "2025-04", "booked_run": "II", "booked_cost_gbp": 10.0,
                             "records_cost_gbp": 9.5}],
        "runs_by_month": {}, "cost_by_account_month": {}}


def _res(with_cbm=True):
    res = {"ledger_meta": {"settlement_position": {"booked_cost_gbp": 10.0}},
           "phase2b": {"all_records": [{"settlement_date": "2025-04-01", "wholesale_cost_gbp": 9.5}]}}
    if with_cbm:
        res["ep5_cost_by_month"] = _CBM
    return res


def test_the_ep5_block_carries_cost_by_month_beside_the_settlement_position():
    block = ep5_block(_res(), None)
    assert block["ep5_cost_by_month"] == _CBM
    assert block["settlement_position"] == {"booked_cost_gbp": 10.0}
    assert block["records_elec_wholesale_cost_by_month"] == {"2025-04": 9.5}


@pytest.mark.parametrize("cbm", [None, {}, {"booked_by_month": []}])
def test_an_arm_without_cost_by_month_is_refused(cbm):
    res = _res(with_cbm=False)
    if cbm is not None:
        res["ep5_cost_by_month"] = cbm
    with pytest.raises(Refused, match="ep5_cost_by_month"):
        ep5_block(res, None)


_PIN = {"base": "abc", "diff_sha256": "e3b0"}


def test_a_pair_under_one_pin_passes():
    # The control over the partition: a matching pair must be able to pass, or every refusal below is vacuous.
    assert check_pins({"tree_patch": dict(_PIN)},
                      {"13131": {"tree_patch": dict(_PIN)}, "14141": {"tree_patch": dict(_PIN)}}) == _PIN


@pytest.mark.parametrize("other", [{"base": "abc", "diff_sha256": "ffff"}, {"base": "def", "diff_sha256": "e3b0"},
                                   {}])
def test_member_and_control_under_different_pins_are_refused(other):
    with pytest.raises(Refused):
        check_pins({"tree_patch": dict(_PIN)},
                   {"13131": {"tree_patch": dict(_PIN)}, "14141": {"tree_patch": other}})


def test_a_member_without_a_pin_is_refused():
    with pytest.raises(Refused, match="no tree_patch"):
        check_pins({}, {"13131": {"tree_patch": dict(_PIN)}})


def test_an_arm_keeps_the_chain_decomposition_with_writer_1_and_writer_2_named():
    # Defect: arm_keep drops phase2b's rate_decomposition_log, so writer 1 (portfolio_premium) on a control
    # renewal with no writer 2 cannot be read from a pair file (61101/61102 prereg section 6 GAP).
    comps = [{"cause": "portfolio_premium", "basis": "gbp_per_mwh", "magnitude": 1.5,
              "rate_before": 100.0, "rate_after": 101.5},
             {"cause": "margin_surcharge", "basis": "gbp_per_mwh", "magnitude": 2.0,
              "rate_before": 101.5, "rate_after": 103.5}]
    entry = {"customer_id": "C1", "billing_account": "BA1", "commodity": "electricity",
             "term_start": "2023-04-01", "unit_rate_original": 100.0, "unit_rate_contracted": 103.5,
             "components": comps, "not_kept": "x"}
    res = _res()
    res["phase2b"]["rate_decomposition_log"] = [entry]
    kept = arm_keep(res, None)["rate_decomposition_log"]
    assert kept == [{k: v for k, v in entry.items() if k != "not_kept"}]
    assert [c["cause"] for c in kept[0]["components"]] == ["portfolio_premium", "margin_surcharge"]


def test_an_arm_without_a_decomposition_log_keeps_an_empty_list():
    assert arm_keep(_res(), None)["rate_decomposition_log"] == []

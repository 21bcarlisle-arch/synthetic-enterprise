"""The pound-keying pair (SEAT_PREREG_B8_CORRECTION_IN_POUNDS_2026-12-02.md) is two probe runs
that differ in ONE switch, set on the reference run's booking and on every learned arm together.

The defect each leg names: a right arm whose learned policy is still percent-keyed runs the left
arm twice and grades nothing; a right arm whose REFERENCE run still books per percent applies a
slope learned per percent to a move in pounds, the mismatch the switch exists to remove.
"""
from __future__ import annotations

import dataclasses

from tools import decision_probe as dp


def _differing(a, b) -> set[str]:
    return {f.name for f in dataclasses.fields(a) if getattr(a, f.name) != getattr(b, f.name)}


def test_both_keyings_are_reachable_and_differ_only_in_the_switch():
    left, right = dp.learned_arm_policies(False), dp.learned_arm_policies(True)
    assert not any(p.learn_price_response_in_pounds for p in left)
    assert all(p.learn_price_response_in_pounds for p in right), (
        "the pounds arm, its capped sibling and the reference run's booking must all be pound-keyed")
    for pct, lbs in zip(left, right):
        assert _differing(pct, lbs) <= {"learn_price_response_in_pounds", "name"}
        assert "learn_price_response_in_pounds" in _differing(pct, lbs)


def test_the_learned_arms_learn_and_the_reference_run_never_applies_what_it_books():
    reference, learned, capped_learned = dp.learned_arm_policies(True)
    assert learned.learn_price_response and capped_learned.learn_price_response
    assert not reference.learn_price_response


def _row(kwh, true_stay, believed_stay):
    return {"commodity": "electricity", "annual_mwh": kwh / 1000.0,
            "true_p_retain": {"value_learned": true_stay},
            "believed_p_retain_learned": believed_stay}


def test_the_grade_bins_by_size_and_reads_the_learned_beliefs_error_in_each_band():
    rows = [_row(1500, 0.90, 0.88), _row(2500, 0.90, 0.90), _row(5000, 0.85, 0.90),
            _row(12000, 0.70, 0.90), {**_row(5000, 0.5, 0.9), "rides_on": "X"}]
    g = dp.learned_residual_by_size_band(rows)
    assert [g[b]["n"] for b in ("low", "medium", "high", "above_cap")] == [1, 1, 1, 1]
    assert g["low"]["residual"] == -0.02 and g["high"]["residual"] == 0.05
    assert g["high_minus_low"] == 0.07
    assert g["expected_brier"] is not None

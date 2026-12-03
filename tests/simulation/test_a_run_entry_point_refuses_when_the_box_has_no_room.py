"""A run entry point refuses to start when MemAvailable is below the run's budgeted peak.

The director's ask, 2026-10-07, after the box fell to 1.6 GB of 24 GB free at 11:52Z with two runs
started by `setsid` around `launch_long_job`'s admission door. So the refusal is asserted at the
entry points themselves: `python3 -m simulation.run_phase2b` and `tools.run_value_cycle_ab`'s
ordinary A/B. Each side is tested at the live price +/- 1 MB, so the control follows the curve and
the budget rather than a number copied out of them today.
"""
from __future__ import annotations

import ast
import inspect

import pytest

from simulation import run_phase2b
from tools import run_value_cycle_ab as rvca


def _box(available_mb):
    return lambda: {"available_mb": available_mb, "total_mb": 24032.1, "swap_free_mb": 0.0}


def _price():
    peak, basis = run_phase2b.budgeted_run_peak_mb()
    assert peak is not None, f"the run's peak could not be priced: {basis}"
    return peak


def _main_block_calls():
    """The calls the module's `if __name__ == "__main__":` block makes, by name."""
    tree = ast.parse(inspect.getsource(run_phase2b))
    block = next(node for node in tree.body if isinstance(node, ast.If)
                 and "__main__" in ast.unparse(node.test))
    return {ast.unparse(call.func) for node in block.body for call in ast.walk(node)
            if isinstance(call, ast.Call)}


def test_the_phase2b_entry_point_REFUSES_below_the_budgeted_peak(monkeypatch):
    """Fires on: the check removed from `cli`; `__main__` calling `main()` around `cli`; or the
    comparison keyed to anything looser than the budgeted peak. The default sampler is the one
    patched, so the production read is the one exercised."""
    import background.resource_headroom as rh

    monkeypatch.setattr(rh, "sample", _box(_price() - 1))
    started = []
    assert run_phase2b.cli(main_fn=lambda: started.append(True)) == 2
    assert started == []
    calls = _main_block_calls()
    assert "cli" in calls and "main" not in calls, (
        f"`python3 -m simulation.run_phase2b` must start through cli(); its block calls {calls}")


def test_the_phase2b_entry_point_STILL_STARTS_with_room():
    """Fires on a guard that refuses everything, or one keyed above the budgeted peak."""
    started = []
    rc = run_phase2b.cli(main_fn=lambda: started.append(True), sample_fn=_box(_price() + 1))
    assert (rc, started) == (0, [True])


def test_an_unpriced_run_is_refused_and_says_why():
    reason = run_phase2b.entry_headroom_refusal(
        sample_fn=_box(10**6), peak_fn=lambda: (None, "no curve on disk"))
    assert reason and "no curve on disk" in reason


class _Started(Exception):
    pass


def _ab(monkeypatch, tmp_path, available_mb):
    monkeypatch.setattr(rvca, "_headroom_sample", _box(available_mb))
    monkeypatch.setattr(rvca, "running_floor_legs", lambda: [])

    def started(**kwargs):
        raise _Started

    monkeypatch.setattr(rvca, "run_value_cycle_ab", started)
    return rvca.main(["--level-arm", "--out", str(tmp_path / "ab.json")])


def test_the_ordinary_ab_REFUSES_below_its_measured_peak(monkeypatch, tmp_path):
    """Fires on: the ordinary A/B branch losing its check (it had none until 2026-10-07)."""
    assert _ab(monkeypatch, tmp_path, rvca.FLOOR_RUN_PEAK_MB - 1) == 2


def test_the_ordinary_ab_STILL_STARTS_with_room(monkeypatch, tmp_path):
    with pytest.raises(_Started):
        _ab(monkeypatch, tmp_path, rvca.FLOOR_RUN_PEAK_MB + 1)


def test_a_budget_below_the_curves_anchor_is_priced_at_the_class_weight(monkeypatch):
    """Defect: at settlement budget 0 the curve extrapolates to a NEGATIVE peak (-1,995 MB on
    24 Oct), the queue reads it as an undeclared weight and refuses the run for ever. Off the
    curve the class weight prices it; a priced budget still declares its own peak."""
    from background import live_ledger_guard, resource_headroom
    seen = []
    monkeypatch.setattr(live_ledger_guard, "in_test_process", lambda: False)
    monkeypatch.setattr(resource_headroom, "queued", lambda job, weight_mb, log: seen.append(weight_mb))
    monkeypatch.setattr(run_phase2b, "budgeted_run_peak_mb", lambda: (-1995.0, "below the anchor"))
    run_phase2b._box_admission()
    monkeypatch.setattr(run_phase2b, "budgeted_run_peak_mb", lambda: (5000.0, "on the curve"))
    run_phase2b._box_admission()
    assert seen == [None, 5000.0], f"declared weights {seen}: a negative peak must fall back"
    assert resource_headroom.weight_for("sim_run", None) > 0, "the fallback has no class weight"


def test_a_budget_ABOVE_the_curves_measured_range_is_off_the_curve(monkeypatch):
    """Keyed to the curve's own top, not to today's numbers: at the top the curve prices the run,
    one customer-year past it the curve declines. Defect: seed_family's all_wins budget (1e9)
    was extrapolated to 998,567,889 MB on 2 Dec."""
    import simulation.net_new_acquisition as nna
    from simulation.premise_population import load_whole_run_rss_curve
    top = load_whole_run_rss_curve()["top_customer_years"]
    monkeypatch.setattr(nna, "SETTLEMENT_CUSTOMER_YEAR_BUDGET", top)
    on, basis = run_phase2b.budgeted_run_peak_mb()
    assert on is not None and on > 0, f"the top of the measured range was not priced: {basis}"
    monkeypatch.setattr(nna, "SETTLEMENT_CUSTOMER_YEAR_BUDGET", top + 1)
    off, basis = run_phase2b.budgeted_run_peak_mb()
    assert off is None and "above the curve's measured range" in basis, (off, basis)


def test_a_40_founder_all_wins_member_is_ADMITTED_on_an_empty_box(monkeypatch, tmp_path):
    """The leg that proves the branch can be taken: the weight `_box_admission` declares for a
    seed_family all_wins member, put to the real `admit` on an empty 24 GB box, is admitted -- and
    three of them (one wave) fit the box's budget together."""
    import simulation.net_new_acquisition as nna
    from background import live_ledger_guard, resource_headroom
    from tools.seed_family import SHAPES
    monkeypatch.setattr(nna, "SETTLEMENT_CUSTOMER_YEAR_BUDGET", SHAPES["all_wins"]["budget"])
    assert SHAPES["all_wins"]["founders"] == 40
    seen = []
    monkeypatch.setattr(live_ledger_guard, "in_test_process", lambda: False)
    monkeypatch.setattr(resource_headroom, "queued", lambda job, weight_mb, log: seen.append(weight_mb))
    run_phase2b._box_admission()
    weight = resource_headroom.weight_for("sim_run", seen[0])
    meminfo = tmp_path / "meminfo"
    meminfo.write_text("MemTotal: 24611840 kB\nMemAvailable: 24000000 kB\n")
    decision = resource_headroom.admit("sim_run", weight_mb=weight,
                                       reservations_path=tmp_path / "ledger.json",
                                       launch_records_path=tmp_path / "lr.json", residents=[],
                                       meminfo_path=meminfo)
    assert decision["admitted"], decision["reason"]
    assert 3 * weight <= decision["budget_mb"], f"a wave of three at {weight} MB cannot fit"

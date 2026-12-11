"""`--marks` records RSS and VmHWM at every term fold and never walks the heap.

Defect named: a peak read beside a census walk is the walk's peak. At 400 founders every in-loop
VmHWM step fell on the fold right after a census, in both spill arms, so the "transient" the
30 Nov prereg chased was the instrument. A marks-only mode that still walks, or that stops
writing marks, puts the curve's slope back on the census.
"""
import sys
import types

import tools.settlement_ceiling_probe as probe


def _fake_phase_modules(monkeypatch):
    rp = types.ModuleType("simulation.run_phase2b")
    rp.fold_to_days = lambda records: records
    r4c = types.ModuleType("simulation.run_phase4c_on_phase2b")
    r4c.run_phase2b = lambda *a, **kw: {}
    monkeypatch.setitem(sys.modules, "simulation.run_phase2b", rp)
    monkeypatch.setitem(sys.modules, "simulation.run_phase4c_on_phase2b", r4c)
    import simulation
    monkeypatch.setattr(simulation, "run_phase2b", rp, raising=False)
    monkeypatch.setattr(simulation, "run_phase4c_on_phase2b", r4c, raising=False)
    # Above the census's 512 MB floor and growing, so a walking census fires on every fold.
    kb = iter(range(10**6, 10**9, 10**6))
    monkeypatch.setattr(probe, "_vm_kb", lambda field: next(kb))
    return rp


def _fold_three_terms(rp):
    def _main():
        held = list(range(1000))  # noqa: F841 -- a local for the census to find
        for _ in range(3):
            rp.fold_to_days([])
    _main()


def test_walking_and_marks_only_split_on_the_census_alone(monkeypatch, tmp_path):
    rows_by_walk = {}
    for walk in (True, False):
        rp = _fake_phase_modules(monkeypatch)
        spill = tmp_path / f"w{walk}" / "point_1.census.json"
        spill.parent.mkdir()
        rows: list = []
        probe._install_census(rows, spill=spill, walk=walk)
        _fold_three_terms(rp)
        marks = probe.read_rows(spill.with_name("point_1.folds.jsonl"))
        assert len(marks) == 3, (walk, marks)
        rows_by_walk[walk] = rows
    # The control over the partition: the walking arm CAN census here, so an empty marks-only
    # arm is the mode working and not a fixture that never reaches the census.
    assert rows_by_walk[True] and rows_by_walk[True][0]["at"].startswith("phase2b term fold")
    assert rows_by_walk[False] == []


def test_the_child_is_told_marks_only(monkeypatch, tmp_path):
    seen = {}

    class _Stop(Exception):
        pass

    def popen(argv, **kw):
        seen["argv"] = argv
        raise _Stop

    monkeypatch.setattr(probe.subprocess, "Popen", popen)
    try:
        probe.measure(10.0, tmp_path, marks=True)
    except _Stop:
        pass
    assert "--marks" in seen["argv"] and "--census" not in seen["argv"]


def test_each_post_loop_phase_boundary_is_marked_in_call_order(monkeypatch, tmp_path):
    """Defect named: a boundary the marks miss leaves the post-loop transient (P26: 0.31 MB/cy,
    after the last fold) with no phase to be charged to."""
    calls = []
    r4c = types.ModuleType("simulation.run_phase4c_on_phase2b")
    r4c.run_phase2b = lambda *a, **kw: calls.append("2b") or {}
    r4c.build_monthly_bills = lambda *a, **kw: calls.append("bills") or []
    r4c.helper_not_a_step = lambda: None

    def run_4c(**kw):
        r4c.run_phase2b()
        r4c.build_monthly_bills()
        r4c.helper_not_a_step()
        return {}
    rar = types.ModuleType("tools.run_annual_report")
    rar.run_phase4c_on_phase2b = run_4c
    rar.extract_report_data = lambda out: calls.append("extract") or {}
    monkeypatch.setitem(sys.modules, "simulation.run_phase4c_on_phase2b", r4c)
    monkeypatch.setitem(sys.modules, "tools.run_annual_report", rar)
    import simulation
    import tools
    monkeypatch.setattr(simulation, "run_phase4c_on_phase2b", r4c, raising=False)
    monkeypatch.setattr(tools, "run_annual_report", rar, raising=False)
    monkeypatch.setattr(probe, "_vm_kb", lambda field: 1024)

    rp = types.ModuleType("simulation.run_phase2b")
    rp.fold_to_days = lambda records: records
    monkeypatch.setitem(sys.modules, "simulation.run_phase2b", rp)
    monkeypatch.setattr(simulation, "run_phase2b", rp, raising=False)

    spill = tmp_path / "point_1.phases.jsonl"
    probe._install_phase_marks(spill)
    rar.extract_report_data(rar.run_phase4c_on_phase2b())

    labels = [row[0] for row in probe.read_rows(spill)]
    assert calls == ["2b", "bills", "extract"]  # the wrapped steps still ran
    assert labels == ["4c start", "2b start", "2b end", "4c:build_monthly_bills start",
                      "4c:build_monthly_bills end", "4c end", "extraction start",
                      "extraction end"]

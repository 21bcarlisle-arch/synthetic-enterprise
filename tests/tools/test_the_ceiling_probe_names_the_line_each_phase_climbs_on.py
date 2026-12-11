"""`--marks` names the line each post-loop interval climbs on, marks 4c only when 4c runs, and
writes each spill row once.

Defects named, one per test:
- P28's spill rewrote its whole row list at every mark: 225,510 marks, a 12.9 MB list, about
  1.4 TB of JSON, and a 10,600 s point took 43,000 s.
- 2b's in-loop DD review calls `build_monthly_bills` through 4c's module name, so 112,736 rows
  labelled `4c:` ran inside 2b and buried the boundaries.
- P28 left two of its three intervals unmarked inside (2b's tail: 1,313 MB, extraction: 1,511 MB).
  Only a sample of the running line under each says where those rises happen.
"""
import sys
import threading
import types
from pathlib import Path

import tools.settlement_ceiling_probe as probe


def _fake_modules(monkeypatch, *, in_loop_bills: bool, hooks: dict):
    import simulation
    import tools
    rp = types.ModuleType("simulation.run_phase2b")
    rp.fold_to_days = lambda records: records
    r4c = types.ModuleType("simulation.run_phase4c_on_phase2b")
    r4c.build_monthly_bills = lambda *a, **kw: []
    r4c.close_the_books = lambda *a, **kw: hooks.get("close", lambda: None)()

    def run_2b():
        for _ in range(3):
            rp.fold_to_days([])
            if in_loop_bills:
                r4c.build_monthly_bills()      # the in-loop DD review's call
        hooks.get("tail", lambda: None)()      # 2b's post-loop tail
        return {}
    r4c.run_phase2b = run_2b

    def run_4c(**kw):
        r4c.run_phase2b()
        r4c.build_monthly_bills()
        r4c.close_the_books()
        return {}
    rar = types.ModuleType("tools.run_annual_report")
    rar.run_phase4c_on_phase2b = run_4c
    rar.extract_report_data = lambda out: hooks.get("extract", lambda: None)() or {}
    for name, mod in (("simulation.run_phase2b", rp), ("simulation.run_phase4c_on_phase2b", r4c),
                      ("tools.run_annual_report", rar)):
        monkeypatch.setitem(sys.modules, name, mod)
    monkeypatch.setattr(simulation, "run_phase2b", rp, raising=False)
    monkeypatch.setattr(simulation, "run_phase4c_on_phase2b", r4c, raising=False)
    monkeypatch.setattr(tools, "run_annual_report", rar, raising=False)
    monkeypatch.setattr(probe, "_vm_kb", lambda field: 2048)
    return rar


def test_a_4c_step_called_from_inside_2b_is_not_marked(monkeypatch, tmp_path):
    labels_by_arm = {}
    for in_loop in (False, True):
        rar = _fake_modules(monkeypatch, in_loop_bills=in_loop, hooks={})
        spill = tmp_path / f"{in_loop}.phases.jsonl"
        probe._install_phase_marks(spill)
        rar.extract_report_data(rar.run_phase4c_on_phase2b())
        labels_by_arm[in_loop] = [r[0] for r in probe.read_rows(spill)]
    # The control: 4c's own call of the same step IS marked, so an unmarked in-loop call is the
    # guard working, not a wrapper that marks nothing.
    assert "4c:build_monthly_bills start" in labels_by_arm[True]
    assert labels_by_arm[True] == labels_by_arm[False]
    assert labels_by_arm[True].count("4c:build_monthly_bills start") == 1


def test_each_spill_row_is_written_once(monkeypatch, tmp_path):
    """Bytes written to the spill equal its final size: no row is ever written twice."""
    rar = _fake_modules(monkeypatch, in_loop_bills=False, hooks={})
    spill = tmp_path / "p.phases.jsonl"
    written = {"bytes": 0}
    real_open, real_write_text = Path.open, Path.write_text

    class _Count:
        def __init__(self, fh):
            self.fh = fh

        def write(self, text):
            written["bytes"] += len(text.encode())
            return self.fh.write(text)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.fh.close()

    def counting_open(self, mode="r", *a, **kw):
        fh = real_open(self, mode, *a, **kw)
        return _Count(fh) if self == spill and "r" not in mode else fh

    def counting_write_text(self, data, *a, **kw):
        if self == spill:
            written["bytes"] += len(data.encode())
        return real_write_text(self, data, *a, **kw)
    monkeypatch.setattr(Path, "open", counting_open)
    monkeypatch.setattr(Path, "write_text", counting_write_text)
    probe._install_phase_marks(spill)
    rar.extract_report_data(rar.run_phase4c_on_phase2b())
    rows = probe.read_rows(spill)
    assert len(rows) >= 8
    assert written["bytes"] == spill.stat().st_size


def test_the_sampler_reads_the_line_under_each_scope_and_only_2bs_quiet_tail(monkeypatch, tmp_path):
    state: dict = {}
    monkeypatch.setattr(probe, "FOLD_QUIET_S", 0.0)

    # Each hook samples from ANOTHER thread, as in a run, and waits on it in its own frame: the
    # main thread's innermost repo frame is then the hook, which is the line the sampler must name.
    def tail_climbs_here():
        th = threading.Thread(target=state["sample_once"]); th.start(); th.join()  # noqa: E702

    def close_climbs_here():
        th = threading.Thread(target=state["sample_once"]); th.start(); th.join()  # noqa: E702

    def extract_climbs_here():
        th = threading.Thread(target=state["sample_once"]); th.start(); th.join()  # noqa: E702
    rar = _fake_modules(monkeypatch, in_loop_bills=False, hooks={
        "tail": tail_climbs_here, "close": close_climbs_here, "extract": extract_climbs_here})
    lines = tmp_path / "p.lines.jsonl"
    state.update(probe._install_phase_marks(tmp_path / "p.phases.jsonl", lines=lines))
    state["stop"].set()      # the thread's own ticks would add rows this test does not order
    state["sample_once"]()   # outside every scope: no row
    rar.extract_report_data(rar.run_phase4c_on_phase2b())
    rows = probe.read_rows(lines)
    assert [r[1] for r in rows] == ["2b", "4c:close_the_books", "extraction"], rows
    assert [r[5].split()[-1] for r in rows] == [
        "tail_climbs_here", "close_climbs_here", "extract_climbs_here"]
    assert all(r[5].startswith("tests/tools/") for r in rows)


def test_the_sampler_is_silent_inside_2b_while_terms_still_fold(monkeypatch, tmp_path):
    state: dict = {}
    monkeypatch.setattr(probe, "FOLD_QUIET_S", 3600.0)
    rar = _fake_modules(monkeypatch, in_loop_bills=False, hooks={
        "tail": lambda: state["sample_once"](), "extract": lambda: state["sample_once"]()})
    lines = tmp_path / "p.lines.jsonl"
    state.update(probe._install_phase_marks(tmp_path / "p.phases.jsonl", lines=lines))
    state["stop"].set()
    rar.extract_report_data(rar.run_phase4c_on_phase2b())
    # The control: extraction still samples, so a silent 2b is the fold clock, not a dead sampler.
    assert [r[1] for r in probe.read_rows(lines)] == ["extraction"]

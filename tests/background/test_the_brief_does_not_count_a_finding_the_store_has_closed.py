"""The brief counts a finding as BLOCKING only while the item store holds it open.

The defect: since the 21 Nov cut-over a finding is closed in the store and its document stays in
the staging root, but `findings_now()` read the root alone. On 1 Dec it named five done findings
and one parked one as BLOCKING, and `_substantive_reason` woke the seat on them every three hours.

Mutations: drop the `name in closed` skip -> red (the closed document is counted). Make
`_findings_closed_in_store` ignore the flag -> red (flag-off leg). Make it close everything -> red
(the open document vanishes).
"""
from pathlib import Path

from background import delivery_seat, work_items

BLOCK = "**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`\n\n# x\n"


def _world(tmp_path, monkeypatch, mode):
    root = tmp_path / "staging"
    root.mkdir()
    for name in ("OPEN_FINDING_2026-12-01.md", "DONE_FINDING_2026-12-01.md",
                 "PARKED_FINDING_2026-12-01.md"):
        (root / name).write_text(BLOCK)
    monkeypatch.setattr(delivery_seat, "STAGING_DIR", root)
    monkeypatch.setattr(work_items, "cutover_mode", lambda *a, **k: mode)
    monkeypatch.setattr(work_items, "stored_items", lambda *a, **k: [
        {"source": "finding", "state": s, "evidence": [f"docs/staging/{n}"]}
        for n, s in (("OPEN_FINDING_2026-12-01.md", "open"),
                     ("DONE_FINDING_2026-12-01.md", "done"),
                     ("PARKED_FINDING_2026-12-01.md", "parked"))])


def test_a_finding_closed_in_the_store_leaves_the_blocking_list_and_an_open_one_stays(
        tmp_path, monkeypatch):
    _world(tmp_path, monkeypatch, "on")
    f = delivery_seat.findings_now()
    assert f["available"], f
    # The partition, both sides: the skip CAN be taken, and it does not take everything.
    assert f["closed_in_store"] == {"done": 1, "parked": 1}
    assert f["blocking"] == ["OPEN_FINDING_2026-12-01.md"]


def test_with_the_flag_off_the_root_is_still_the_record(tmp_path, monkeypatch):
    _world(tmp_path, monkeypatch, "shadow")
    f = delivery_seat.findings_now()
    assert len(f["blocking"]) == 3 and f["closed_in_store"] == {}

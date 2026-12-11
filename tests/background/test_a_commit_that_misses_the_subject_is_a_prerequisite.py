"""A commit that touches none of the paths an item asks to be changed is not that item's landing.

THE DEFECT (2026-12-11). The tick that drew `ep5-driver-in-the-tree-and-the-next-pair-queued`
landed a prerequisite, `0694921c7` (a coupled gap ledger refill), and `--landed` wrote event
`landed` and the draw ledger's landing tombstone for it. The driver itself, `tools/ep5_value_pair.py`,
sat refused and untracked; the ledger read the item as done.

THE PROPERTY, not the instance: with readable prose naming a subject, a commit that misses all of it
is `prerequisite` and leaves no landing tombstone; a commit touching any of it is `landed`; prose
naming no subject keeps the old answer, `landed`. All three in one statement, so neither a binder
that calls everything a prerequisite nor one that calls everything a landing passes.

MUTATIONS (each fires the partition test):
  (a) `landing_event` returns "landed" unconditionally -- the miss leg reds;
  (b) it returns "prerequisite" whenever the subject is non-empty (drop the intersection) -- the
      hit leg reds;
  (c) it returns "prerequisite" when the subject is empty (drop `subject and`) -- the no-subject
      leg reds;
  (d) `record_landing` writes the tombstone whatever the event -- the miss leg's ledger check reds.
"""
from __future__ import annotations

import json

from background import delivery_lane as dl
from background import seat_work_in_hand as claims_mod

FOCUS_ID = "the-driver-lands"
DRAWN_AT = 1_700_000_000.0
SUBJECT = "tools/the_driver.py"  # untracked on purpose: a new module is the common subject
PREREQ = "docs/observability/a_ledger.json"
#: The prerequisite is named under a READ verb. An UNGOVERNED mention would count as subject:
#: `_path_roles` folds ungoverned paths into the subject so the ledger fails by under-crediting.
PROSE = ("Land {} and its test. The earlier attempt was refused on the window it reads from "
         "docs/observability/a_ledger.json.").format(SUBJECT)


def _bind(monkeypatch, tmp_path, touched, prose):
    tmp_path.mkdir(parents=True, exist_ok=True)
    store = tmp_path / "claims.json"
    claims_mod.claim(FOCUS_ID, "doing the thing", paths=[], path=store, now=DRAWN_AT)
    monkeypatch.setattr(dl, "_commit_facts", lambda commit, since=None: (DRAWN_AT + 60, touched))
    monkeypatch.setattr(dl, "_is_liveness_only", lambda paths, surface: False)
    monkeypatch.setattr(dl, "_liveness_surface_or_raise", lambda: set())
    monkeypatch.setattr(dl, "_seat_record_surface", lambda: set())
    monkeypatch.setattr(dl, "_item_text", lambda fid: prose)
    monkeypatch.setattr(dl, "_tracked_files", lambda: {PREREQ})
    bound = dl.record_landing(FOCUS_ID, commit="abc123", path=store)
    costs = dl._cost_ledger(store)
    events = [json.loads(line)["event"] for line in costs.read_text().splitlines()
              if line.strip()] if costs.exists() else []
    return bound, events, dl.last_landing(FOCUS_ID, path=store)[0]


def test_THE_PARTITION_a_miss_is_a_prerequisite_a_hit_and_an_unnamed_subject_are_landings(
        monkeypatch, tmp_path):
    miss = _bind(monkeypatch, tmp_path / "miss", [PREREQ], PROSE)
    hit = _bind(monkeypatch, tmp_path / "hit", [SUBJECT, PREREQ], PROSE)
    unnamed = _bind(monkeypatch, tmp_path / "unnamed", [PREREQ], "Finish the thing.")

    # Every branch is reachable in one reading: both events occur.
    assert {miss[1][-1], hit[1][-1], unnamed[1][-1]} == {"prerequisite", "landed"}
    # A prerequisite still binds the claim (the tick is working) but leaves no landing tombstone.
    assert miss[0] == [PREREQ] and miss[1] == ["prerequisite"] and miss[2] == 0.0, miss
    assert hit[1] == ["landed"] and hit[2] > 0.0, hit
    assert unnamed[1] == ["landed"] and unnamed[2] > 0.0, unnamed


def test_a_path_named_only_to_read_is_not_the_subject(monkeypatch, tmp_path):
    """The subject is what the prose asks to CHANGE (`_path_roles`), so a commit touching only a
    path the item named to read from is still a prerequisite."""
    prose = "Land {}. See docs/observability/a_ledger.json for the window.".format(SUBJECT)
    assert _bind(monkeypatch, tmp_path, [PREREQ], prose)[1] == ["prerequisite"]

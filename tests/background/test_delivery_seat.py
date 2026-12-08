"""R15 contract for the delivery seat — the periodic session that ORIENTS instead of executing.

Design: `docs/design/THE_DELIVERY_SEAT.md`. Director, 2026-08-25: *"What you don't have is
anything that orients ... My advisor and I have been doing that in a chat window, by hand. That's
the most expensive way it could possibly be done and it stops now."*

WHAT THESE TESTS ARE ACTUALLY GUARDING. A thing that decides what the machine works on is exactly
the shape of component that goes wrong quietly. Three failure modes, and every test below is one
of them:

  1. IT STARTS WRITING CODE. Then it is a second writer on a tree that already documents three,
     and the cheap-to-correct output (direction) has become the expensive kind.
  2. IT STARTS SETTING TARGETS. Then the work bends toward a number the machine chose for itself,
     which is R12's entire subject and the inversion this project exists to avoid.
  3. IT STOPS BITING, AND NOTHING SAYS SO. `d7d36b46a` records two soft guards composing into a
     no-op while an atom sat through 1,307 unchanged draws. A steer that quietly does nothing is
     indistinguishable, from outside, from one that was taken.

The fourth mode — it gates the draw and empties the feasible set — is a Rule-0 violation and is
prevented by construction rather than by policy: direction MULTIPLIES weights and the multiplier
is never below 1.0.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from background import delivery_seat as seat
from background import direction as d

NOW = datetime(2026, 8, 25, 12, 0, tzinfo=timezone.utc)


def _record(**over) -> dict:
    base = {
        "version": 1,
        "oriented_at": NOW.isoformat(),
        "thesis_read": "the belief is finally load-bearing and the baseline is not yet credible",
        "focus": [{"id": "C1_pricing", "what": "a credible flat control", "why": "the arm cannot"
                                                                                " be scored against a straw man"}],
        "not_now": [{"what": "wiring the value arm", "why": "it would be scored against a control"
                                                            " that is not average behaviour"}],
    }
    base.update(over)
    return base


def _write(tmp_path, record) -> "object":
    import yaml
    path = tmp_path / "DIRECTION.yaml"
    path.write_text(yaml.safe_dump(record), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- #
# Mode 3 (and Rule 0): a weight, never a gate                                  #
# --------------------------------------------------------------------------- #

def test_direction_can_NEVER_make_an_atom_harder_to_draw():
    """THE RULE-0 PROPERTY, and the reason this is a weight rather than a filter. An empty
    feasible set is a defect in the dials; a filter is a dial that can empty one. A multiplier
    that is always >= 1.0 cannot.

    MUTATION (must fire): return anything below 1.0 for a non-focus atom.
    """
    focus = ("A", "B", "C", "D", "E")
    for atom in ("A", "B", "C", "D", "E", "Z", ""):
        assert d.focus_multiplier(atom, focus) >= 1.0


def test_direction_cannot_shorten_the_candidate_list():
    """The supervisor builds `candidates` and THEN asks for weights, so this function is
    structurally unable to change who is eligible. Pinned anyway, because the obvious
    'improvement' to this design is to filter."""
    candidates = [{"id": "A"}, {"id": "B"}, {"id": "C"}]
    weights = [1.0, 5.0, 2.0]

    assert len(d.focus_weights(candidates, weights)) == len(candidates)


def test_a_named_atom_actually_becomes_more_likely_and_the_steer_BITES(tmp_path):
    """A steer too polite to change a draw is the failure mode of this whole design. Rank 1 is
    four times its dial, which is enough to beat a one-dial difference and not enough to make the
    rest of the map unreachable.

    MUTATION (must fire): set every multiplier to 1.0 ("neutral"), which is what a cautious edit
    would do and would leave a mechanism that runs and does nothing.
    """
    path = _write(tmp_path, _record(focus=[{"id": "B", "what": "x", "why": "y"}]))
    candidates = [{"id": "A"}, {"id": "B"}]
    biased = d.focus_weights(candidates, [3.0, 1.0], path=path, now=NOW)

    assert biased[0] == 3.0, "an atom the direction does not name must keep its own weight exactly"
    assert biased[1] > 3.0, "the named atom is not preferred over a higher-dialled one"


def test_focus_that_was_never_DRAWN_is_reported_rather_than_assumed():
    """THE CONTROL ON THE CONTROL. Every orientation records whether the previous one's focus
    reached the draw, because a steer that silently does nothing looks identical to one that was
    followed.

    MUTATION (must fire): return `steered: True` unconditionally.
    """
    missed = d.focus_was_drawn(("A", "B"), ["C1", "D2"])
    hit = d.focus_was_drawn(("A", "B"), ["A", "D2"])

    assert missed["steered"] is False and "NONE of it was drawn" in missed["note"]
    assert hit["steered"] is True and hit["drawn"] == ["A"]


def test_a_LANE_0_SLUG_CAN_REACH_the_drawn_set_at_all(tmp_path, monkeypatch):
    """THE NULL CONTROL THAT DID NOT EXIST, and it reds against the shipped code. Both existing
    cases above use ids that CAN be in `drawn_ids`' key space, so they prove the set arithmetic
    and never the subject.

    `atoms_drawn_since` reads the atom stall tracker, keyed by maturity-map atom id; a Lane 0
    focus id is by construction not an atom. So for the half of focus the delivery lane exists to
    serve, `steered` could only ever be False -- and it read True anyway, every cycle, carried by
    the two perennial atoms beside it.

    MUTATION (must fire): make `focus_drawn_since` return `atoms_drawn_since` alone, or go back
    to `atoms_drawn_since(since)` at the `build_brief` call site -- the second is pinned below,
    because a channel that exists and is not the one the control reads is the same blindness.
    """
    import inspect

    from background import delivery_lane
    from background import seat_work_in_hand as claims_mod

    claims = tmp_path / "claims.json"
    since = datetime(2026, 8, 28, 17, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(claims_mod, "guard_live_ledger_write", lambda *a, **k: None)
    monkeypatch.setattr(delivery_lane, "CLAIMS_FILE", claims)

    delivery_lane.record_draw("a-lane-0-slug", (since + timedelta(minutes=28)).timestamp())

    drawn = seat.focus_drawn_since(since)

    assert "a-lane-0-slug" in drawn, (
        "a Lane 0 slug still cannot appear in the drawn set, so the steer-effectiveness control "
        "reports on the atoms in focus and is structurally blind to everything else in it"
    )
    assert delivery_lane.drawn_since((since + timedelta(hours=1)).timestamp()) == [], (
        "the channel answers regardless of the window, which would make it a constant PASS "
        "instead of a measurement"
    )
    call = " ".join(inspect.getsource(seat.build_brief).split())
    assert "focus_was_drawn( prev_focus, focus_drawn_since(since)" in call, (
        "the union exists but the steer-effectiveness verdict is still computed from the atom "
        "tracker alone"
    )


def test_the_verdict_is_SPLIT_so_one_dead_channel_cannot_hide_behind_the_other():
    """A disjunction over a mixed subject reports the OR, and the OR is exactly what hid this for
    11 cycles. With one atom drawn and three Lane 0 slugs not, the top-line `steered` is True --
    correctly, something was steered -- and the per-class row has to say the other half was not.

    MUTATION (must fire): compute `by_class` from `drawn` alone, or fold it back into `steered`.
    """
    verdict = d.focus_was_drawn(
        ("EP1_clv_three_horizon", "slug-one", "slug-two"),
        ["EP1_clv_three_horizon"],
        atom_ids={"EP1_clv_three_horizon", "B10_competitor_switching_response"},
    )

    assert verdict["steered"] is True
    assert verdict["by_class"]["atom"]["steered"] is True
    assert verdict["by_class"]["lane_0"] == {
        "focus": ["slug-one", "slug-two"], "drawn": [], "steered": False}, (
        "the Lane 0 class reads as steered because an ATOM was drawn -- the mask that made this "
        "control report PASS every cycle while its Lane 0 half was unreachable"
    )
    assert "by_class" not in d.focus_was_drawn(("A",), ["A"]), (
        "the split is reported without the map's id set, so the classification is a guess"
    )


# --------------------------------------------------------------------------- #
# Fail-soft: advice that goes missing must not touch the draw                  #
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("payload", [
    "",                                   # empty file
    "this: [is: not: yaml",               # malformed
    "version: 1\nfocus: []\nnot_now: []", # structurally invalid
    "- a\n- list\n- not\n- a\n- mapping",
])
def test_a_BROKEN_direction_record_leaves_the_draw_byte_identical(tmp_path, payload):
    """DELIBERATELY THE OPPOSITE OF THE REST OF THIS TREE. Most controls here fail CLOSED because
    an unavailable check is a failed check. Direction is not a check -- it is advice -- and advice
    that wedges the draw when it goes missing is worse than no advice.

    MUTATION (must fire): raise instead of returning the original weights.
    """
    path = tmp_path / "DIRECTION.yaml"
    path.write_text(payload, encoding="utf-8")
    weights = [1.0, 7.0, 3.0]

    assert d.focus_weights([{"id": "A"}, {"id": "B"}, {"id": "C"}], weights, path=path) == weights
    assert d.current_focus(path) == ()


def test_a_MISSING_record_is_not_an_error(tmp_path):
    missing = tmp_path / "nothing-here.yaml"

    assert d.read_direction(missing) is None
    assert d.current_focus(missing) == ()


def test_direction_EXPIRES_so_stale_advice_stops_steering_on_its_own(tmp_path):
    """Stale direction is worse than none: it points at what mattered yesterday with all the
    confidence of what matters now. It has to expire by itself, because the failure mode is
    precisely that nobody is watching.

    MUTATION (must fire): drop the age check from `current_focus`.
    """
    old = NOW - timedelta(hours=d.FOCUS_MAX_AGE_HOURS + 1)
    path = _write(tmp_path, _record(oriented_at=old.isoformat()))

    assert d.current_focus(path, now=NOW) == ()
    assert d.focus_weights([{"id": "C1_pricing"}], [2.0], path=path, now=NOW) == [2.0]

    fresh = _write(tmp_path, _record())
    assert d.current_focus(fresh, now=NOW) == ("C1_pricing",)


# --------------------------------------------------------------------------- #
# Mode 2: it may say what to work on, never what counts as success             #
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("key", sorted(d.FORBIDDEN_KEYS))
def test_a_record_carrying_a_TARGET_is_refused_whatever_it_is_called(key):
    """THE ONE DISTINCTION THE DESIGN HANGS OFF (THE_DELIVERY_SEAT.md section 2). Priority is a
    judgement about attention and is what a delivery seat is for. A target is a number the work
    then bends toward, which is R12.

    MUTATION (must fire): empty `FORBIDDEN_KEYS`, or check only the top level.
    """
    problems = d.validate(_record(focus=[{"id": "A", "what": "x", "why": "y", key: 12}]))

    assert any("target-shaped" in p for p in problems), problems


def test_the_refusal_reaches_ARBITRARY_depth():
    nested = _record(stretch_reviewed={"since": "x", "detail": {"nested": {"kpi": 3}}})

    assert any("target-shaped" in p for p in d.validate(nested))


def test_a_measurement_quoted_in_a_WHY_is_not_a_target():
    """The check is on the KEY, not the prose. Forbidding numbers outright would only buy vagueness,
    and a `why` that cites what was measured is exactly what good direction looks like."""
    assert d.validate(_record(focus=[
        {"id": "A", "what": "credible control",
         "why": "the belief error is +0.5pp and the control charges GBP 6.20/yr"}])) == []


def test_a_direction_that_REJECTED_NOTHING_is_refused():
    """The director's own instruction, made mechanical: *"record the options you considered and
    why you chose as you did. That record is what I review, and it's what makes it safe for you
    not to ask."* A record listing only what was chosen hides the judgement it exists to expose.

    MUTATION (must fire): accept an empty `not_now`.
    """
    problems = d.validate(_record(not_now=[]))

    assert any("rejected nothing" in p for p in problems), problems


def test_a_direction_that_NAMES_NO_WORK_is_refused():
    assert any("names no work" in p for p in d.validate(_record(focus=[])))


def test_the_refusal_says_WHY_rather_than_returning_a_boolean():
    """A control that refuses and cannot say why is the fail-silent shape this project keeps
    finding in its own controls. The seat pages with these strings and the page prints them."""
    problems = d.validate({"version": 1})

    assert len(problems) >= 3 and all(isinstance(p, str) and p for p in problems)


# --------------------------------------------------------------------------- #
# Mode 1: it may not write code                                                #
# --------------------------------------------------------------------------- #

def test_the_write_scope_is_CLOSED_and_holds_no_code_path():
    """`git add` takes this tuple and nothing else, so anything the orienting session touched
    outside it is simply not in its commit. The pathspec is the mechanism -- the same reason
    CLAUDE.md gives for committing by pathspec under concurrent writers.

    MUTATION (must fire): add a code path to `WRITE_SCOPE`.
    """
    assert set(d.WRITE_SCOPE) == {
        "docs/direction/DIRECTION.yaml",
        "docs/direction/decisions.jsonl",
        "docs/direction/wrong_triage.yaml",
        "site/data/delivery.json",
    }
    for path in d.WRITE_SCOPE:
        assert not path.endswith(".py")
        assert not path.startswith(("company/", "saas/", "simulation/", "sim/", "tests/",
                                    "background/", "tools/"))


def test_the_seat_COMMITS_only_its_write_scope():
    """Source-level, because the alternative is running a commit inside a test. The defect this
    guards is a session that edits code and a seat that then sweeps it up -- the exact
    cross-lane sweep CLAUDE.md documents three separate times.

    MUTATION (must fire): replace the pathspec with `git add -A`.
    """
    import inspect

    source = inspect.getsource(seat.commit_direction)

    assert "direction_mod.WRITE_SCOPE" in source
    assert "-A" not in source and "--all" not in source


def test_the_direction_LANDS_through_the_landing_door_and_every_outcome_is_REACHABLE(
        tmp_path, monkeypatch):
    """2026-10-03: 10 of the 11 direction commits that failed with a logged reason since 09-30 were
    contention, and a bare `git commit` retried neither. The landing door re-gates when the race is
    lost; since 2026-10-04 it lands onto origin (`test_the_direction_record_lands_on_origin.py`).

    The whole partition at once: unchanged, landed, refused -- a commit_direction that returned one
    verdict for every input passes any single leg.

    MUTATIONS (must fire): read the content from anywhere but the scope's own bytes; return `True`
    on a refusal; skip the unchanged check.
    """
    from tools import surgical_land

    monkeypatch.setattr(seat, "PROJECT_DIR", tmp_path)
    monkeypatch.setattr(seat.direction_mod, "WRITE_SCOPE", ("docs/direction/DIRECTION.yaml",))
    monkeypatch.setattr(seat, "SEAT_WRITTEN", ("docs/status/SEAT_STRETCH_LOG.md",))
    (tmp_path / "docs/direction").mkdir(parents=True)
    (tmp_path / "docs/direction/DIRECTION.yaml").write_bytes(b"focus: []\n")
    # SEAT_STRETCH_LOG.md is deliberately absent: a missing scope path is not landed.

    calls = []

    def door(root, paths, message, content, deadline_s):
        calls.append({"root": root, "paths": paths, "deadline_s": deadline_s, "content": content})
        if refuse:
            raise surgical_land.LandingRefused("HEAD moved under the gate on all 2 attempt(s)")
        return "abcdef1234567"

    monkeypatch.setattr(seat, "_git", lambda *a: "")
    refuse = False
    unchanged = seat.commit_direction(lander=door)
    assert unchanged == (True, "nothing changed in the write scope") and not calls

    monkeypatch.setattr(seat, "_git", lambda *a: "docs/direction/DIRECTION.yaml\n")
    landed = seat.commit_direction(lander=door)
    refuse = True
    refused = seat.commit_direction(lander=door)

    assert landed[0] is True and "abcdef123" in landed[1]
    assert refused[0] is False and "HEAD moved under the gate" in refused[1]
    assert len(calls) == 2
    assert calls[0]["paths"] == ["docs/direction/DIRECTION.yaml"]
    assert calls[0]["content"] == {"docs/direction/DIRECTION.yaml": b"focus: []\n"}
    assert calls[0]["deadline_s"] >= 0


def test_out_of_scope_writes_are_REPORTED_and_never_reverted():
    """Reverting would stamp on whatever concurrent lane is legitimately mid-edit, which is the
    second-writer problem one worse rather than solved."""
    import inspect

    source = inspect.getsource(seat.out_of_scope_writes)

    assert "checkout" not in source and "reset --hard" not in source and "clean" not in source


# --------------------------------------------------------------------------- #
# Severance: the draw reads a file, never the thing that wrote it              #
# --------------------------------------------------------------------------- #

def test_the_supervisor_reads_DIRECTION_and_never_the_SEAT():
    """`background/daily_self_note.py` carries a HARD LAW that a self-measurement may never touch
    the draw. This seat touches the draw on purpose, so the severance it keeps is a different one:
    the draw imports the READ side and has no path to the session that writes it.

    MUTATION (must fire): import `delivery_seat` in the supervisor for convenience.
    """
    import re
    from pathlib import Path

    source = Path(seat.PROJECT_DIR / "background" / "supervisor.py").read_text(encoding="utf-8")
    # IMPORT LINES ONLY. A bare substring search reds on the comment that EXPLAINS the severance,
    # which would make documenting the rule break the rule -- the same shape as the site lane's
    # `_strip_comments` lesson (a commented-out call must not count as wiring, and a comment
    # naming a module must not count as importing it).
    imports = [ln for ln in source.splitlines()
               if re.match(r"\s*(import |from )", ln)]

    assert "from background import direction as _direction" in source
    assert not [ln for ln in imports if "delivery_seat" in ln], (
        "the supervisor imports the session that WRITES direction; it may only read the record"
    )


def test_EVERY_weighted_draw_reads_direction_not_just_the_build_lane():
    """R10: a class fix, not an instance fix. There are three dial-weighted draws -- the two idle
    DISCOVER/FRAME lanes and SITE (the BUILD draw was deleted after the 1 Dec cut-over) -- and
    direction that steered only one of them would be a steering wheel connected to one wheel.

    MUTATION (must fire): wire only one draw.
    """
    from pathlib import Path

    source = Path(seat.PROJECT_DIR / "background" / "supervisor.py").read_text(encoding="utf-8")

    assert source.count("_direction.focus_weights(candidates, weights)") == 3
    assert source.count('weights = [max(1, a.get("dial_inherited", 1)) for a in candidates]') == 3


# --------------------------------------------------------------------------- #
# The skip rule                                                                #
# --------------------------------------------------------------------------- #

def _brief(**over) -> dict:
    base = {
        "substantive_count": 0, "levels_moved": {}, "director_inputs": [],
        "findings": {"available": True, "blocking": []},
        "live_direction_age_hours": 1.0,
    }
    base.update(over)
    return base


def test_a_QUIET_stretch_is_SKIPPED_and_the_skip_says_why():
    """R5: state transitions, not heartbeats. Orienting over a stretch with nothing in it produces
    a confident restatement of the last direction with a fresh timestamp, which reads downstream
    exactly like a decision. The skip is recorded with its reason, never silent.

    MUTATION (must fire): always orient.
    """
    material, why = seat.is_material(_brief())

    assert material is False
    assert "nothing this stretch to orient on" in why


@pytest.mark.parametrize("brief,expected", [
    (_brief(substantive_count=3), "substantive commit"),
    (_brief(levels_moved={"A": [1, 2]}), "level(s) moved"),
    (_brief(director_inputs=["from_rich_x.md"]), "the director spoke"),
    (_brief(findings={"available": True, "blocking": ["x.md"]}), "BLOCKING"),
    (_brief(live_direction_age_hours=None), "no live direction"),
    (_brief(live_direction_age_hours=99.0), "expired"),
])
def test_every_material_change_WAKES_it(brief, expected):
    material, why = seat.is_material(brief)

    assert material is True and expected in why


def test_an_EXPIRED_direction_is_itself_a_reason_to_orient():
    """Otherwise the steer disarms silently: the record ages out, the draw quietly reverts to
    unbiased, and nothing ever says the seat stopped steering."""
    assert seat.is_material(_brief(live_direction_age_hours=99.0))[0] is True


# --------------------------------------------------------------------------- #
# The record                                                                   #
# --------------------------------------------------------------------------- #

def test_the_drawn_atom_check_reads_the_DRAWS_OWN_TRACKER_not_commit_subjects(monkeypatch, tmp_path):
    """THE CONTROL ALMOST BECAME THE DEFECT IT WATCHES FOR. The first version of this took the
    first word of each commit subject as an atom id -- on this project that is "company:" or
    "world:" and never an atom id, so the steer-effectiveness check would have reported "focus
    never drawn" every single time, and the one control designed to catch a no-op steer would
    itself have been one.

    `docs/observability/.atom_stall_tracker.json` already carries `last_drawn_at` per atom because
    the anti-livelock guard needs it, so nothing new is measured for this.

    MUTATION (must fire): infer drawn atoms from commit subjects again.
    """
    import json as _json

    from background import supervisor

    tracker = tmp_path / ".atom_stall_tracker.json"
    now = datetime(2026, 8, 25, 12, 0, tzinfo=timezone.utc)
    tracker.write_text(_json.dumps({
        "RECENT": {"last_drawn_at": (now - timedelta(minutes=30)).timestamp()},
        "OLD": {"last_drawn_at": (now - timedelta(days=9)).timestamp()},
        "MALFORMED": "not a row",
    }), encoding="utf-8")
    monkeypatch.setattr(supervisor, "ATOM_STALL_STATE_FILE", tracker)

    assert seat.atoms_drawn_since(now - timedelta(hours=2)) == ["RECENT"]


def test_a_MISSING_draw_tracker_reports_nothing_drawn_rather_than_crashing(monkeypatch, tmp_path):
    """It under-reports rather than over-reports, which is the safe direction for a control whose
    job is to notice a steer that is NOT biting: a missing tracker makes the seat MORE likely to
    say the steer failed, never less."""
    from background import supervisor

    monkeypatch.setattr(supervisor, "ATOM_STALL_STATE_FILE", tmp_path / "absent.json")

    assert seat.atoms_drawn_since(NOW) == []


def test_the_decision_log_is_APPEND_ONLY(tmp_path):
    path = tmp_path / "decisions.jsonl"
    d.append_decision({"at": "1", "outcome": "skipped"}, path)
    d.append_decision({"at": "2", "outcome": "oriented"}, path)

    assert len(path.read_text(encoding="utf-8").strip().splitlines()) == 2
    assert [r["at"] for r in d.read_decisions(path=path)] == ["2", "1"]


def test_a_CORRUPT_line_does_not_blank_the_record(tmp_path):
    """A page that shows nothing because one line is malformed reads, to a director, exactly like
    a machine that did nothing."""
    path = tmp_path / "decisions.jsonl"
    path.write_text('{"at": "1"}\nnot json at all\n{"at": "2"}\n', encoding="utf-8")

    assert [r["at"] for r in d.read_decisions(path=path)] == ["2", "1"]


def test_the_brief_assembles_from_REAL_state_without_spawning_anything():
    """`--dry-run` must be genuinely dry: it reads git, the staging root and the map, decides
    whether it WOULD orient, and spawns nothing.

    MUTATION (must fire): let the dry run reach `run_session`.
    """
    import inspect

    source = inspect.getsource(seat.orient)
    dry_branch = source[source.index("if dry_run:"):source.index("before =")]

    assert "run_session" not in dry_branch
    assert "would-orient" in dry_branch


def test_the_page_answers_the_DIRECTORS_FOUR_QUESTIONS_and_not_a_fifth():
    """*"I want to open one page and know what the machine did, what it decided, what it got
    wrong, and what it's doing next."* Four questions, four keys, in that order.

    MUTATION (must fire): rename or drop one, or bolt a fifth panel onto the feed.
    """
    from tools.generate_delivery_page import build

    payload = build()
    keys = [k for k in payload if k.startswith("what")]

    assert keys == ["what_it_did", "what_it_decided", "what_it_got_wrong", "what_next"]


def test_an_empty_wrong_panel_says_WHICH_kind_of_empty_it_is():
    """A machine reporting no mistakes is either not looking or not saying, and both read
    identically from outside."""
    from tools.generate_delivery_page import what_it_got_wrong

    panel = what_it_got_wrong()

    assert "entries" in panel
    if not panel["entries"]:
        assert panel["empty_means"], "an empty panel that does not say why it is empty"


def test_the_page_generator_DERIVES_nothing_and_reads_the_record():
    """A generator that computes its own numbers becomes a second opinion, and the first time it
    disagrees with the record nobody can tell which is wrong."""
    import inspect

    from tools import generate_delivery_page as page

    source = inspect.getsource(page)

    assert "read_decisions" in source and "read_direction" in source
    assert "_is_substantive_file" in source, (
        "the commit split must reuse the daily self-note's classifier rather than growing a "
        "second one that will disagree with it"
    )


def test_the_seat_is_DECLARED_in_the_schedule_manifest():
    """IaC, and R15's fail-silent pattern: an orienting seat nobody schedules is the chat window
    it replaces. Reconstruct-from-repo-alone is the test.

    MUTATION (must fire): ship the units without declaring them, and the drift reconciler flags
    them as undeclared instead.
    """
    import yaml

    manifest = yaml.safe_load(
        (seat.PROJECT_DIR / "background" / "schedule_manifest.yaml").read_text(encoding="utf-8"))
    units = {u["name"]: u for u in manifest["systemd_units"]}

    assert "delivery-seat.timer" in units and units["delivery-seat.timer"]["active"] is True
    assert "delivery-seat.service" in units
    for name in ("delivery-seat.service", "delivery-seat.timer"):
        assert (seat.PROJECT_DIR / units[name]["unit_file"]).exists()


def test_the_charter_carries_the_directors_words_and_not_a_paraphrase():
    """The seat's brief is a standing duty stated by the director. A summary of it drifts; the
    verbatim text cannot."""
    flat = " ".join(seat.CHARTER.split())
    for phrase in ("translating direction into priorities",
                   "When priorities conflict, you decide rather than ask",
                   "That record is what I review",
                   "The advantage must come from INFERENCE, never from ACCESS"):
        assert phrase in flat


def test_the_charter_FORBIDS_code_edits_in_words_as_well_as_in_the_pathspec():
    """Belt and brace, and they fail differently: the pathspec stops the commit, the charter stops
    the work being done at all. Neither alone is enough -- a session told nothing would waste a
    turn writing code that is silently dropped."""
    assert "DOES NOT WRITE CODE" in seat.CHARTER
    assert "docs/direction/DIRECTION.yaml" in seat.CHARTER


def test_orientation_is_never_tiered_down_to_a_cheaper_model():
    """CLAUDE.md's routing rule puts judgement on the OPUS tier. Orientation is judgement about
    what matters; it runs on a timer, which is exactly the property that would tempt someone to
    class it as mechanical volume."""
    from background import model_tier
    # Keyed to the TIER, not to a model name: a literal went stale the day the tier moved to 5.5.
    assert seat.MODEL == model_tier.OPUS


# --------------------------------------------------------------------------- #
# The seat's own first correction of itself (2026-08-25)                       #
# --------------------------------------------------------------------------- #

def test_level_moves_are_read_from_the_LEDGER_and_not_diffed_from_the_map(monkeypatch, tmp_path):
    """R16: THE LEDGER IS THE RECORD, and this is the seat correcting a defect IT reported.

    Its first orientation wrote, under `wrong`: *"This seat's own orienting brief reported no
    level movement in the window while `gate_authorizations.jsonl` records five self-certified
    moves -- the instrument reads the map file rather than the ledger R16 makes the record."*

    That is exactly right, and it is a fail-silent of the worst kind for an orienting seat: the
    map has no history, so a diff against a previous snapshot reads as EMPTY on the very first
    run -- the run with no previous snapshot to diff against, and the one whose judgement sets
    the direction everything else follows.

    MUTATION (must fire): go back to diffing map levels between orientations.
    """
    import json as _json

    ledger = tmp_path / "gate_authorizations.jsonl"
    now = datetime(2026, 8, 25, 12, 0, tzinfo=timezone.utc)
    ledger.write_text("\n".join([
        _json.dumps({"atom": "OLD", "action": "LEVEL_UP_SELF_CERTIFIED", "level": 2,
                     "ts": (now - timedelta(days=4)).timestamp()}),
        _json.dumps({"atom": "RECENT", "action": "LEVEL_UP_SELF_CERTIFIED", "level": 2,
                     "ts": (now - timedelta(hours=1)).timestamp(), "provenance": "because"}),
        _json.dumps({"atom": "NOT_A_LEVEL_MOVE", "action": "SOMETHING_ELSE",
                     "ts": (now - timedelta(hours=1)).timestamp()}),
        "not json at all",
    ]) + "\n", encoding="utf-8")
    monkeypatch.setattr(seat, "PROJECT_DIR", tmp_path)
    (tmp_path / "docs" / "observability").mkdir(parents=True, exist_ok=True)
    (tmp_path / "docs" / "observability" / "gate_authorizations.jsonl").write_text(
        ledger.read_text(encoding="utf-8"), encoding="utf-8")

    rows = seat.levels_recorded_since(now - timedelta(hours=6))

    assert [r["atom"] for r in rows] == ["RECENT"], (
        "the ledger read is not filtering by time, by action, or is dying on a malformed line"
    )
    assert rows[0]["why"] == "because", "the reason a level moved is what an orienting seat needs"


def test_a_recorded_level_move_WAKES_the_seat():
    """A stretch in which a level moved is never a quiet stretch, and the map diff could not see
    it. Before this, five self-certified moves in a window could all read as 'nothing happened'."""
    assert seat.is_material(_brief(levels_recorded=[{"atom": "A", "level": 2}]))[0] is True


def test_the_MAP_diff_is_kept_beside_the_ledger_rather_than_replaced_by_it():
    """The two answer different questions and disagreeing is information: a level that moved in
    the map with NO ledger entry is an unrecorded move, which is what the level-promotion gate
    exists to refuse.

    MUTATION (must fire): delete `map_levels` from the brief once the ledger read exists.
    """
    import inspect

    source = inspect.getsource(seat.build_brief)

    assert "levels_recorded" in source and "map_levels()" in source


# ==========================================================================
# The absence of a level move that the evidence already supports
# ==========================================================================

def test_the_brief_carries_rows_that_say_ZERO_while_their_own_controls_PASS(monkeypatch):
    """`levels_moved` and `levels_recorded` both need a level to have CHANGED. The absence of a
    move the evidence already supports is invisible to both -- which is how PB4 and PB6 sat at
    `level_current: 0` with their modules landed and their tests green, while
    `tools/lane_formation.py` kept reading them as buildable and the draw kept paying for them.

    MUTATION (must fire): drop `self_contradicting_levels` from `build_brief`.
    """
    import inspect

    assert "self_contradicting_levels()" in inspect.getsource(seat.build_brief)


def test_an_unavailable_check_is_REPORTED_and_never_read_as_no_contradictions(monkeypatch):
    """The fail-silent shape this would otherwise take: the check raises, the key is absent or
    empty, and the orienting session reads a clean map. `available: False` with the reason is a
    fact the seat can act on; a silently missing row is not."""
    from tools import level_zero_contradicted_by_its_own_controls as lz

    def boom(*a, **k):
        raise RuntimeError("the map could not be read")

    monkeypatch.setattr(lz, "assess", boom)
    out = seat.self_contradicting_levels()

    assert out["available"] is False
    assert "could not be read" in out["why"]
    assert "contradicted" not in out, (
        "an unavailable check must not also present an empty contradiction list -- that is the "
        "reading it is trying to prevent"
    )


def test_the_contradicted_rows_reach_the_brief_as_IDS_not_a_count(monkeypatch):
    """A count is a number the seat cannot act on. The ids are the rows to go and move.

    This is also the poison round for the wiring: it proves the seat surfaces a NON-EMPTY
    contradiction list at all, which every other leg here would pass over in silence.
    """
    from tools import level_zero_contradicted_by_its_own_controls as lz

    monkeypatch.setattr(lz, "assess", lambda *a, **k: (
        [{"id": "PB4_shape"}, {"id": "PB6_shape"}],
        [{"id": n, "reason": lz.NO_CONTROL_NAMED} for n in ("X", "Y", "Z")]))
    out = seat.self_contradicting_levels()

    assert out["contradicted"] == ["PB4_shape", "PB6_shape"]
    assert out["ungradable_count"] == 3


def test_a_row_whose_LANE_is_blocked_does_not_reach_the_brief_as_something_to_go_and_move(
        monkeypatch):
    """The brief's job is to name work the seat can start. Both of the map's real contradictions
    -- SITE4 in `H_harness`, PB4 in `W2_customer_generator` -- sit in lanes holding live BLOCKING
    findings, so OPS11 refuses the very recording this list was asking for, and a flat list sent
    the seat to discover that itself, three hours at a time.

    ONE ASSERTION OVER BOTH GROUPS, because a split that put everything on one side would pass
    either half read alone: the movable row must still arrive, and the frozen one must arrive
    NAMING ITS BLOCKERS -- the lane is the work, and the finding names are what identify it.
    """
    from tools import level_zero_contradicted_by_its_own_controls as lz

    monkeypatch.setattr(lz, "assess", lambda *a, **k: (
        [{"id": "MOVABLE_ROW", "frozen_by": []},
         {"id": "FROZEN_ROW", "frozen_by": ["FINDING_X.md", "FINDING_Y.md"]}], []))
    out = seat.self_contradicting_levels()

    assert out["contradicted"] == ["MOVABLE_ROW"]
    assert out["contradicted_but_frozen"] == {
        "FROZEN_ROW": ["FINDING_X.md", "FINDING_Y.md"]}
    assert "FROZEN_ROW" not in out["contradicted"], (
        "a row whose recording OPS11 refuses must not be handed to the seat as a level to move")


def test_the_orientation_check_is_bounded_so_a_slow_row_cannot_wedge_the_BRIEF(monkeypatch):
    """The seat runs three-hourly and a brief that does not arrive is worse than one missing a
    row. `KNIFE3_wall_crossing_paydown` names twelve architecture suites and a full pass costs
    minutes, so the per-atom timeout handed to the check must be a TIGHT one -- not the module's
    own 900s default, which would let one row hold the orientation for a quarter of an hour."""
    from tools import level_zero_contradicted_by_its_own_controls as lz

    seen = {}
    monkeypatch.setattr(lz, "assess",
                        lambda atoms, **kw: seen.update(kw) or ([], []))
    seat.self_contradicting_levels()

    assert seen["timeout_s"] == seat._LEVEL_ZERO_TIMEOUT_S
    assert seat._LEVEL_ZERO_TIMEOUT_S < lz.DEFAULT_TIMEOUT_S


def test_a_row_the_BOUND_cost_us_is_named_and_not_folded_into_the_ungradable_count(monkeypatch):
    """NO SILENT CAP. `ungradable_count` cannot distinguish "names no control" from "has a
    control and I ran out of time" -- and only the second means the seat is being told less than
    the check could have told it.

    This is the leg that would have caught the 120s budget: it returned zero contradictions with
    every row unreached, which reads identically to a clean map.
    """
    from tools import level_zero_contradicted_by_its_own_controls as lz

    monkeypatch.setattr(lz, "assess", lambda *a, **k: ([], [
        {"id": "NO_CONTROL", "reason": lz.NO_CONTROL_NAMED},
        {"id": "RAN_OUT_OF_BUDGET", "reason": lz.BUDGET_EXHAUSTED},
        {"id": "TIMED_OUT", "reason": lz.RUN_UNAVAILABLE},
    ]))
    out = seat.self_contradicting_levels()

    assert out["bounded_out"] == ["RAN_OUT_OF_BUDGET", "TIMED_OUT"]
    assert "NO_CONTROL" not in out["bounded_out"], (
        "a row that names no control was not lost to the bound -- folding it in here would make "
        "the cap look more expensive than it is and hide the rows that actually cost us")


def _ungradable(aid, reason, *causes):
    """An ungradable row shaped the way `lz.assess` returns one, with its causes attached.

    A HELPER RATHER THAN SEVEN LITERALS, because the load-bearing part of every fixture below is
    the causes list, and a dict literal repeated seven times is where one of them silently loses
    the key the assertion turns on.
    """
    return {"id": aid, "reason": reason,
            "causes": [{"cause": c, "paths": [], "repair": "-"} for c in causes]}


def test_EVERY_ungradable_row_reaches_the_brief_by_NAME_and_not_only_as_a_count(monkeypatch):
    """THE DEFECT: `ungradable_count` said 29 and named none of them. The majority of the
    partition this check speaks about was anonymous in the only place the check is read, so a row
    ungradable for a FIXABLE reason -- a stale path, a scope where a control belongs -- could not
    be told apart from the ones that are honestly unbuilt. A count is a coverage limit; it is not
    the thing that was skipped.

    ONE ASSERTION OVER THE WHOLE PARTITION, not a leg per group. A per-group leg passes on a
    function that names one group and drops the rest, and that is precisely the failure: every
    cause here has a different repair, so any group that goes missing takes real work with it.
    The set equality is the property; the grouping is how it is presented.

    AND THE UNRECOGNISED CAUSE IS IN THE FIXTURE ON PURPOSE. It is the leg that separates
    "grouped by whatever arrived" from "grouped into the branches someone wrote down": a
    hard-coded vocabulary passes every other row here and silently drops the new one the day the
    producer learns a cause it does not yet have.
    """
    from tools import level_zero_contradicted_by_its_own_controls as lz

    rows = [
        # `CONTROL_UNNAMED` since 2026-09-25, and the fixture is changed rather than left because
        # a world the producer cannot reach is not a world this grouping needs to handle: a row
        # whose REASON is "names no control" cannot also be told its named control was never
        # written. The unrecognised-cause row below is what covers a vocabulary this list lacks.
        _ungradable("NAMES_NOTHING", lz.NO_CONTROL_NAMED, lz.CONTROL_UNNAMED),
        _ungradable("STALE_PATH", lz.NAMED_CONTROL_ABSENT, lz.POINTER_ROT),
        _ungradable("OLDER_THAN_ITS_ROW", lz.CONTROL_PREDATES_ROW, lz.NOTHING_IN_THE_ROW),
        _ungradable("UNDATABLE", lz.PROVENANCE_UNKNOWN, lz.CAUSE_UNDECIDABLE),
        _ungradable("NEVER_REACHED", lz.BUDGET_EXHAUSTED, lz.NOTHING_IN_THE_ROW),
        _ungradable("SCOPE_ONLY", lz.NO_CONTROL_NAMED, lz.NAMES_ONLY_A_SCOPE),
        _ungradable("UNBUILT", lz.NO_CONTROL_NAMED, lz.HONESTLY_UNBUILT),
        _ungradable("A_CAUSE_NOBODY_HAS_WRITTEN_A_BRANCH_FOR", lz.RUN_UNAVAILABLE,
                    "invented after this test"),
    ]
    monkeypatch.setattr(lz, "assess", lambda *a, **k: ([], rows))
    out = seat.self_contradicting_levels()

    named = ({aid for ids in out["ungradable_by_cause"].values() for aid in ids}
             | set(out["ungradable_owing_no_repair"]))
    assert named == {r["id"] for r in rows}, (
        "a row the check could not grade left the brief without being named -- which is the "
        "silent skip this field exists to end, and it reads on the page as a check that found "
        "almost nothing wrong"
    )
    assert out["ungradable_count"] == len(rows), (
        "the headline count and the named rows must be the same partition; two numbers that can "
        "disagree is how a reader learns to trust neither")
    # The cause travels WITH the row, because the causes carry different REPAIRS: a rotted
    # pointer is repointed, a scope-only row is given a control, a row whose scope is fine is
    # re-run and never edited. A flat list of ids would name every row and tell the seat nothing
    # about what to do with any of them.
    assert out["ungradable_by_cause"][lz.POINTER_ROT] == ["STALE_PATH"]


def test_the_brief_groups_by_CAUSE_and_not_by_the_REASON_SHAPE_FIELD(monkeypatch):
    """THE DEFECT THIS LANDS: `ungradable_causes` made the split in the producer and the brief --
    its only consumer -- was still bucketing on `u["reason"]`, so the reader got the
    undifferentiated count the split was built to end. A repair in the producer that never
    reaches the reader is this project's most-repeated shape.

    THE FIXTURE IS THE PROOF. Three rows share ONE reason and carry THREE different causes, with
    three different repairs. Grouped by reason they are one group of three and the brief says
    nothing actionable; grouped by cause they are three groups of one. A control that did not
    make the two groupings disagree would pass on the defect.

    MUTATION (must fire): key `_by_cause` on `u.get("reason")` and this collapses to one group.
    """
    from tools import level_zero_contradicted_by_its_own_controls as lz

    rows = [
        _ungradable("REPOINT_ME", lz.NAMED_CONTROL_ABSENT, lz.POINTER_ROT),
        _ungradable("WRITE_THE_TEST", lz.NAMED_CONTROL_ABSENT, lz.CONTROL_NEVER_WRITTEN),
        _ungradable("NOT_A_DEFECT", lz.NAMED_CONTROL_ABSENT, lz.HONESTLY_UNBUILT),
    ]
    monkeypatch.setattr(lz, "assess", lambda *a, **k: ([], rows))
    out = seat.self_contradicting_levels()

    assert lz.NAMED_CONTROL_ABSENT not in out["ungradable_by_cause"], (
        "the brief is still grouping by the reason SHAPE field -- three rows with three "
        "different repairs are back under one heading")
    assert out["ungradable_by_cause"] == {
        lz.POINTER_ROT: ["REPOINT_ME"],
        lz.CONTROL_NEVER_WRITTEN: ["WRITE_THE_TEST"],
    }


def test_the_rows_owing_NO_repair_are_reported_APART_from_the_ones_that_do(monkeypatch):
    """The part of the census that was never a defect. A row naming no file that exists is RIGHT
    to read zero: nothing in it needs repairing until someone builds the atom or closes it.
    Counting those alongside the rotted pointers is why the number did not move for twelve
    briefs -- it read as a stuck census rather than as a mixed class.

    BOTH DIRECTIONS ASSERTED. Reporting them apart is only half the property; the other half is
    that the remaining count actually EXCLUDES them, and a field that lists them while the count
    still carries them is the reassuring version of the same defect.

    MUTATION (must fire): drop the `CAUSES_OWING_NO_REPAIR` filter and the count goes to 3.
    """
    from tools import level_zero_contradicted_by_its_own_controls as lz

    rows = [
        _ungradable("REPOINT_ME", lz.NAMED_CONTROL_ABSENT, lz.POINTER_ROT),
        _ungradable("UNBUILT_A", lz.NO_CONTROL_NAMED, lz.HONESTLY_UNBUILT),
        _ungradable("UNBUILT_B", lz.NO_CONTROL_NAMED, lz.HONESTLY_UNBUILT),
    ]
    monkeypatch.setattr(lz, "assess", lambda *a, **k: ([], rows))
    out = seat.self_contradicting_levels()

    assert out["ungradable_owing_no_repair"] == ["UNBUILT_A", "UNBUILT_B"]
    assert lz.HONESTLY_UNBUILT not in out["ungradable_by_cause"], (
        "a row owing no repair is in the repair split as well as beside it, so it is counted "
        "twice by any reader who adds the two up")
    assert out["ungradable_owing_repair_count"] == 1, (
        "the count the census exists to move must exclude the rows that owe nothing -- it is "
        "reported apart precisely so it can be subtracted, not so it can be listed twice")
    # And the headline is UNCHANGED: the coverage limit is still three rows the check could not
    # grade. Netting the unbuilt rows out of `ungradable_count` would be a smaller number nobody
    # could check against the check's own output.
    assert out["ungradable_count"] == 3


def test_a_row_with_TWO_causes_appears_under_BOTH_and_is_counted_ONCE(monkeypatch):
    """`A51` is the real row: a subject path that moved AND a control nobody wrote. Filing it
    under a single primary cause sends the reader to repoint the pointer and call it repaired.

    AND THE COUNT IS OVER ROWS, NOT REPAIRS, which is the leg that is easy to get wrong in the
    flattering direction: summing the group sizes makes the census look worse than it is and the
    number then moves by two when one row is fixed.

    MUTATION (must fire): count `sum(len(v) for v in by_cause.values())` and this reads 2.
    """
    from tools import level_zero_contradicted_by_its_own_controls as lz

    rows = [_ungradable("A51", lz.NAMED_CONTROL_ABSENT,
                        lz.POINTER_ROT, lz.CONTROL_NEVER_WRITTEN)]
    monkeypatch.setattr(lz, "assess", lambda *a, **k: ([], rows))
    out = seat.self_contradicting_levels()

    assert out["ungradable_by_cause"] == {lz.POINTER_ROT: ["A51"],
                                          lz.CONTROL_NEVER_WRITTEN: ["A51"]}
    assert out["ungradable_owing_repair_count"] == 1


def test_an_ungradable_row_carrying_NO_cause_is_still_named(monkeypatch):
    """The fail-silent shape the fix could reintroduce in its own reporting: a row arrives without
    the key that decides its group, and the grouping quietly has nowhere to put it.

    `ungradable_causes` is total as of 2026-09-16 so this should be unreachable in the live tree
    -- which is exactly why the leg is here. The producer growing a branch that returns nothing
    must show up as a named group, not as a row that left the brief.

    MUTATION (must fire): drop the `or [NO_CAUSE_RECORDED]` fallback in `_by_cause`.
    """
    from tools import level_zero_contradicted_by_its_own_controls as lz

    monkeypatch.setattr(lz, "assess", lambda *a, **k: ([], [{"id": "NO_CAUSES_FIELD"}]))
    out = seat.self_contradicting_levels()

    named = {aid for ids in out["ungradable_by_cause"].values() for aid in ids}
    assert named == {"NO_CAUSES_FIELD"}
    assert all(isinstance(k, str) and k for k in out["ungradable_by_cause"]), (
        "a group key must be a string a reader can read -- None as a key is the row being lost "
        "in the JSON the brief is serialised to")
    assert out["ungradable_owing_repair_count"] == 1, (
        "a row whose cause the producer could not give is not thereby a row owing no repair -- "
        "reading an absent cause as 'nothing to do' is the fail-open version of this field")


def test_the_budget_is_large_enough_to_reach_the_rows_that_ANSWER(monkeypatch):
    """Measured: four of the six gradable rows resolve in ~19s between them and produce every
    verdict this check exists for; two exceed any sane cap and merely consume it. A budget that
    the two expensive rows can exhaust before the four cheap ones are reached returns 'no
    contradictions' -- indistinguishable from a healthy map.

    The property, not today's number: the budget must fund more than the two expensive rows.
    """
    assert seat._LEVEL_ZERO_BUDGET_S > 2 * seat._LEVEL_ZERO_TIMEOUT_S, (
        "the two rows that always time out can spend the whole budget, starving every row that "
        "would actually answer")


def test_the_brief_says_WHETHER_A_RUNNER_RAN_and_never_infers_it_from_an_empty_verdict_list(
        monkeypatch):
    """THE DEFECT, live on 2026-09-26: every field in this brief is about the ROW, so a pass in
    which no control was executed at all is indistinguishable from one that weighed rows and
    found nothing wrong. Both print `contradicted: []`. Three lanes read the second and the
    census was the first.

    BOTH ARMS IN ONE TEST, because a brief that reported 0 unconditionally would satisfy the
    honest arm on its own -- and 0 is what the live map returns, so that mutation would have
    shipped green.

    THE SILENCED ROW IS THE THIRD FIXTURE and it is the load-bearing one: it is in NEITHER
    returned list, so a count built by subtracting `ungradable` from the partition would call it
    reached. It was not -- the HEAD-red register answered for it and no suite ran."""
    from tools import level_zero_contradicted_by_its_own_controls as lz

    def _assess(legs):
        def fake(atoms, **kwargs):
            log = kwargs.get("leg_log")
            if log is not None:
                log.extend({"id": aid, "leg": leg} for aid, leg in legs)
            return [], [{"id": aid, "reason": lz.NO_CONTROL_NAMED}
                        for aid, leg in legs if leg == lz.NO_CONTROL_NAMED]
        return fake

    # ARM 1 -- the instrument ran: one row weighed, one stopped by the budget, one silenced at
    # HEAD without a run, one that names no control.
    monkeypatch.setattr(lz, "assess", _assess([
        ("WEIGHED", lz.REACHED_THE_RUNNER),
        ("OVER_BUDGET", lz.BUDGET_EXHAUSTED),
        ("SILENCED", lz.SILENCED_AT_HEAD),
        ("NO_CONTROL", lz.NO_CONTROL_NAMED),
    ]))
    ran = seat.self_contradicting_levels()
    assert ran["reached_the_runner"] == 1, ran
    assert ran["clears_every_cheap_leg"] == 2, (
        "a row the budget stopped is still a runner's to weigh -- this is the number that must "
        "not move when the budget does: {}".format(ran))

    # ARM 2 -- the live shape: nothing reached a runner, and `contradicted` is empty in both.
    monkeypatch.setattr(lz, "assess", _assess([
        ("SILENCED", lz.SILENCED_AT_HEAD),
        ("NO_CONTROL", lz.NO_CONTROL_NAMED),
    ]))
    idle = seat.self_contradicting_levels()
    assert idle["contradicted"] == ran["contradicted"] == [], (
        "the two arms must be indistinguishable on the OLD fields, or this test is not about "
        "the defect")
    assert (idle["reached_the_runner"], idle["clears_every_cheap_leg"]) == (0, 0), (
        "a pass where no control was executed reported that one had been: {}".format(idle))


def test_a_RETIRED_continuation_reaches_the_brief_as_finished_and_never_as_queued(
        monkeypatch, tmp_path):
    """The orientation must read the handoff queue through `live()`, not the raw store.

    On 2026-10-04 the orienting session had no brief key for this store, hand-rolled
    `seat_continuation._load()`, and read two rows retired at 12:58Z and 13:46Z as queued work.
    The control is over the whole partition: one live row IS offered (so an empty reader cannot
    pass), one retired row is not offered and IS reported finished.

    MUTATION (must fire): build `offered` from `seat_continuation._load()` instead of `live()`.
    """
    from background import seat_continuation

    now = datetime(2026, 10, 4, 14, 23, tzinfo=timezone.utc)
    since = datetime(2026, 10, 4, 11, 23, tzinfo=timezone.utc)
    t = now.timestamp()
    store = tmp_path / "continuations.json"
    store.write_text(json.dumps([
        {"id": "still-queued", "what": "w", "written_at": t - 3600},
        {"id": "spent-and-retired", "what": "w", "written_at": t - 7200,
         "retired_at": t - 1800},
    ]))
    monkeypatch.setattr(seat_continuation, "STORE", store)

    queue = seat._continuation_queue(now, since)
    offered = [r["id"] for r in queue["offered"]]
    retired = [r["id"] for r in queue["retired_this_stretch"]]
    assert offered == ["still-queued"]
    assert retired == ["spent-and-retired"]

    said = seat._render_continuation_queue(queue)
    queued_part = said.split("RETIRED THIS STRETCH")[0]
    assert "still-queued" in queued_part and "spent-and-retired" not in queued_part
    assert "spent-and-retired" in said.split("RETIRED THIS STRETCH")[1]


def test_a_brief_over_the_kernels_per_argument_limit_still_reaches_the_session(tmp_path,
                                                                                monkeypatch):
    """A REAL spawn, so the kernel is the judge: Linux refuses any one argv string over 131072
    bytes (E2BIG), which killed the 11:24Z 2026-10-07 orientation. The stand-in `claude` writes
    what it was handed on stdin. MUTATION (must fire): put `_prompt(brief)` back in argv."""
    out = tmp_path / "got"
    fake = tmp_path / "session_stand_in"
    fake.write_text(f"#!/bin/sh\ncat > {out}\n")
    fake.chmod(0o755)
    prompt = "x" * 200_000
    monkeypatch.setattr(seat, "_resolve_claude", lambda: str(fake))
    monkeypatch.setattr(seat, "_prompt", lambda brief: prompt)
    ran, detail = seat.run_session({})
    assert ran, detail
    assert out.read_text() == prompt


def test_a_focus_row_is_dated_when_written_and_keeps_its_date_while_unchanged(tmp_path):
    """THE PARTITION, ONE CONTROL: new, unchanged, reworded and undatable rows in one stamp, and
    the stamp read back by `delivery_lane._stale_copy`'s age leg through the record the draw reads.

    MUTATION (must fire): stamp every row `now` (no carry) -- the unchanged row loses its date and
    a live holder's write before the restamp grades stale.
    MUTATION (must fire): carry every row's stamp, new or not -- the new row has no date.
    MUTATION (must fire): drop the `why` comparison -- the row reworded only in its `why` keeps
    its old date.
    """
    import yaml

    from background import delivery_lane as dl

    def row(rid, what, why="because", **over):
        return {"id": rid, "what": f"Edit simulation/{rid}.py: {what}", "why": why, **over}

    prior = _record(focus=[row("kept", "a", written_at=1000.0), row("reworded", "b",
                           written_at=1000.0), row("undated", "c")])
    after = _record(focus=[row("kept", "a"), row("reworded", "b", why="a new reason"),
                           row("undated", "c"), row("new", "d")])
    path = _write(tmp_path, after)

    stamped = seat.stamp_focus_written_at(yaml.safe_dump(prior).encode(), path, now=5000.0)

    assert stamped == ["reworded", "new"]
    dated = {i["id"]: i.get("written_at") for i in d.unreachable_focus([], path=path, now=NOW)}
    assert dated == {"kept": 1000.0, "reworded": 5000.0, "undated": None, "new": 5000.0}
    assert d.validate(yaml.safe_load(path.read_text())) == []
    # An unchanged record is not rewritten.
    before = path.read_bytes()
    assert seat.stamp_focus_written_at(before, path, now=9000.0) == []
    assert path.read_bytes() == before

    # The age leg reads it: a copy written at 3000 is stale against the reworded row (5000) and
    # live against the kept one (1000). The undated row cannot be graded by age and still refuses.
    focus = {i["id"]: i for i in d.unreachable_focus([], path=path, now=NOW)}
    def holder(rid):
        return {"holder": "w", "names": {"/wt/x"}, "paths": {f"simulation/{rid}.py"},
                "identifiers": set(), "copies": {f"simulation/{rid}.py": {
                    "untracked": False, "origin_tracks": False, "mtime": 3000.0}}}
    assert dl.held_by(focus["reworded"], [holder("reworded")]) is None
    assert dl.held_by(focus["kept"], [holder("kept")]) is not None
    assert dl.held_by(focus["undated"], [holder("undated")]) is not None


def test_a_site_lane_refusal_names_its_red_test_in_the_journal():
    """The 03:54 14 Nov refusal journalled 'SITE TESTS FAILED' and no test: the pytest node
    lines print BEFORE the site lane's ❌ banner, and the verdict was cut at the ❌."""
    from background.delivery_seat import refusal_verdict
    text = ("GATE RED on the resulting tree (rc=1). This is the tree the commit WOULD create.\n"
            "  gate stdout (the verdict, and the tail the refusing gate wrote):\n"
            "[site-lane] running whole site/ suite\n"
            "FAILED site/tests/test_example_door.py::test_the_door_renders - AssertionError\n"
            "1 failed, 900 passed in 150.00s\n"
            "\n[site-lane] ❌ SITE TESTS FAILED -- COMMIT REFUSED.\n"
            "[site-lane] Fix the site test, then commit.\n")
    said = refusal_verdict(text)
    assert "site/tests/test_example_door.py::test_the_door_renders" in said
    assert "SITE TESTS FAILED" in said
    assert said.startswith("GATE RED")


def test_a_site_lane_refusal_keeps_the_line_that_says_why_the_suite_ran():
    """The 03:54 14 Nov record could not say why a direction landing ran the whole site suite: the
    selection line prints before the ❌ and was cut. It was the seat's own `site/data/delivery.json`."""
    from background.delivery_seat import refusal_verdict
    text = ("GATE RED on the resulting tree (rc=1).\n"
            "[site-lane] running whole site/ suite (broad trigger: site/data/delivery.json)\n"
            "FAILED site/x/test_door.py::test_it - AssertionError\n"
            "\n[site-lane] ❌ SITE TESTS FAILED -- COMMIT REFUSED.\n")
    assert "broad trigger: site/data/delivery.json" in refusal_verdict(text)


def test_a_site_lane_refusal_names_the_page_and_the_hole_the_sweep_found():
    """Six direction records on 15 Nov said the empty-field sweep went red and never which page or
    text: those are only in pytest's `E ` lines, above the ❌, and the verdict kept FAILED nodes only."""
    from background.delivery_seat import refusal_verdict
    text = ("GATE RED on the resulting tree (rc=1).\n"
            "[site-lane] running whole site/ suite (broad trigger: site/data/delivery.json)\n"
            "E       AssertionError: 1 published page(s) show a reader an empty field:\n"
            "E           http://127.0.0.1:8000/harness/index.html\n"
            "E             director_inputs since 13 Nov 00:00Z reads []\n"
            "FAILED site/test_no_published_page_renders_an_empty_field.py::test_x - A...\n"
            "1 failed, 900 passed in 150.00s\n"
            "\n[site-lane] ❌ SITE TESTS FAILED -- COMMIT REFUSED.\n"
            "[site-lane] " + "boilerplate " * 40 + "\n")
    said = refusal_verdict(text)
    assert "harness/index.html" in said and "reads []" in said
    assert "SITE TESTS FAILED" in said

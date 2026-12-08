"""R15 contract for LANE 0 — the wire that makes the delivery seat's decisions DRAWABLE.

Director, 2026-08-25, lifting his own constraint: *"When I asked for the delivery seat I said it
must decide and write direction rather than code, so it could never be a second writer on the
tree. That was a defence against a problem you have since solved ... The result was that orienting
became autonomous while the actual building stayed gated on my keypress, which is the opposite of
what I wanted."*

THE DEFECT, MEASURED ON THE SEAT'S FIRST RECORD. Four of five focus items were ids the map had
never heard of, and `direction.focus_weights` only multiplies the weight of an atom the draw was
already considering — so those four biased nothing at all, and the two that got built that day
were built by hand in an interactive session. The steering wheel was connected only to roads
already on the map.

AND THE MAP HAD RUN OUT OF ROADS, in the supervisor's own log the same evening: *"all 24 idle
atom(s) are OVER THE PASS CEILING ... every one of them is now a decision (promote to build, or
close)"*. A dial-weighted draw cannot make a decision. That is what a delivery seat is for.

WHAT THESE TESTS GUARD, and none of them is about the happy path:

  1. THE LANE SILENTLY STOPS BITING. The failure mode of every soft steer in this repo
     (`d7d36b46a`: two soft guards composing into a no-op for 1,307 draws).
  2. THE LANE PRE-EMPTS THE OTHERS. THREE_LANES.md exists because a cascade that returned on the
     first non-empty tier left SITE and DISCOVERY permanently idle. A new tier at the top is that
     regression waiting to happen.
  3. TWO TICKS TAKE THE SAME ITEM, or one takes it and dies holding it forever.
  4. IT DOUBLE-COUNTS. An item that IS an atom is already reached by the weight bias; offering it
     here as well would hand out the same work twice by two routes.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timedelta, timezone

import pytest
import yaml

from background import delivery_lane as dl
from background import direction as d
from background import seat_continuation as sc
from background import seat_work_in_hand as claims_mod

# THE CLOCK IS RELATIVE, NOT FIXED (2026-08-26). A frozen `NOW` was a time bomb: the record it
# stamps has a liveness window (`Direction.is_live` / FOCUS_MAX_AGE_HOURS) that every function
# under test consults against the REAL clock, since none of them takes a `now` for that check.
# So this file passed on the day it was written and every one of its eight draw tests went red
# a day later, for a reason that had nothing to do with the code they cover -- an expired
# fixture reads exactly like a lane that stopped drawing. Anchoring on the wall clock keeps the
# record inside its own window whenever the suite runs, and the claim arithmetic below stays
# self-consistent because it is all derived from the same instant.
NOW = datetime.now(timezone.utc)
NOW_EPOCH = NOW.timestamp()


def _record(focus, **over) -> dict:
    base = {
        "version": 1,
        "oriented_at": NOW.isoformat(),
        "focus": focus,
        "not_now": [{"what": "something", "why": "it loses to the above"}],
    }
    base.update(over)
    return base


@pytest.fixture()
def tree(tmp_path, monkeypatch):
    """A direction record, a map, a claims store AND a continuation store, all under tmp_path.

    THE CONTINUATION STORE IS ISOLATED HERE FOR THE SAME REASON AS THE OTHER THREE, and it was
    added a turn late (2026-08-31). When `next_item` gained `seat_continuation` as a source ahead
    of `focus`, this fixture kept isolating only what the lane had read the day before -- so every
    test below read the REAL `docs/observability/.seat_continuation.json`, and the moment an
    interactive session wrote a genuine handoff into it, twelve of these went red describing a
    delivery lane that was working correctly. `next_item` takes a `path` for the CLAIMS store only;
    the continuation source has no parameter, so the module attribute is the only seam.
    """
    direction_path = tmp_path / "DIRECTION.yaml"
    map_path = tmp_path / "maturity_map.yaml"
    claims_path = tmp_path / "claims.json"
    continuation_path = tmp_path / ".seat_continuation.json"
    # A BUILD-stage atom below target: the only kind the draw classifies, so the only kind Lane 0
    # leaves to the biased draw (`_atom_ids`).
    map_path.write_text(yaml.safe_dump([
        {"id": "EP1_real_atom", "level_current": 1, "level_target": 3, "loop_stage": "build"},
        {"id": "PB8_idle_atom", "level_current": 1, "level_target": 3, "loop_stage": "idle"},
    ]), encoding="utf-8")
    monkeypatch.setattr(dl, "MATURITY_MAP", map_path)
    monkeypatch.setattr(d, "DIRECTION_PATH", direction_path)
    monkeypatch.setattr(sc, "STORE", continuation_path)
    # The held-work probe asks the REAL systemd and the real worktrees; a test item must not be
    # refused because this machine happens to be running a job. The held-work tests set their own.
    monkeypatch.setattr(dl, "_live_holders", lambda: [])
    # The correctness stretch is read from the live priority order unless a test writes its own.
    from background import supervisor
    monkeypatch.setattr(supervisor, "PRIORITY_ORDER_PATH", tmp_path / "priority_order.yaml")
    # W1's stop condition reads the live commit record unless a test writes its own reading.
    from background import learning_loop
    monkeypatch.setattr(learning_loop, "measures", lambda *a, **k: {"by_area": {}})

    def _write(focus):
        direction_path.write_text(yaml.safe_dump(_record(focus)), encoding="utf-8")

    return {"write": _write, "claims": claims_path, "map": map_path,
            "continuation": continuation_path}


def _item(key, what="do the thing", why="because"):
    return {"id": key, "what": what, "why": why}


# --------------------------------------------------------------------------- #
# 1. It bites: a decision the draw could not reach becomes work                #
# --------------------------------------------------------------------------- #

def test_a_focus_item_with_NO_ATOM_becomes_drawable_work(tree):
    """THE WHOLE POINT. Before this, `flat-control-credible-average-player` could be the seat's
    single highest judgement and no draw on the machine could reach it.

    MUTATION (must fire): return None from `next_item` for a non-atom id -- which is exactly what
    the machine did before this landed.
    """
    tree["write"]([_item("harness-lane-prune", "read the 117 H_harness atoms")])

    item = dl.next_item(now=NOW_EPOCH, path=tree["claims"])

    assert item is not None and item["id"] == "harness-lane-prune"
    assert "read the 117" in dl.doorbell(item)


def test_an_item_that_IS_an_atom_is_NOT_offered_here(tree):
    """It is already reached by `direction.focus_weights`, which multiplies its dial weight in the
    ordinary draw. Offering it here as well hands the same work out twice by two routes, and the
    second route has no file_scope, no disjointness check and no anti-livelock backoff.

    MUTATION (must fire): drop the atom-id filter.
    """
    tree["write"]([_item("EP1_real_atom"), _item("not-an-atom")])

    item = dl.next_item(now=NOW_EPOCH, path=tree["claims"])

    assert item["id"] == "not-an-atom"


def test_a_focus_atom_the_draw_cannot_classify_is_LANE_0s_and_a_drawable_one_is_not(tree):
    """BOTH BRANCHES, one control. PB8 sat in focus for two stretches as an atom the classifier
    never named (idle stage), so the weight bias multiplied nothing and Lane 0 skipped it for being
    an atom -- reached by neither route, and only the brief's `draw: unclassified` line said so.

    MUTATION (must fire): `_atom_ids` returns every map id again -> the idle atom is not offered.
    MUTATION (must fire): `_atom_ids` returns nothing -> the DRAWABLE atom is offered twice.
    """
    from background.supervisor import build_atom_hold_reasons
    atoms = dl.map_store.load_atoms(tree["map"])
    # The premise, asked of the supervisor's own classifier rather than assumed.
    assert build_atom_hold_reasons(atoms).get("EP1_real_atom") == "DRAWABLE"
    assert "PB8_idle_atom" not in build_atom_hold_reasons(atoms)

    tree["write"]([_item("EP1_real_atom"), _item("PB8_idle_atom", "what the seat wrote")])

    # The DRAWABLE atom is FIRST in the seat's order, so offering it would return it here.
    item = dl.next_item(now=NOW_EPOCH, path=tree["claims"])
    assert item is not None and item["id"] == "PB8_idle_atom"
    assert "what the seat wrote" in dl.doorbell(item)


def test_a_focus_atom_in_a_held_step_is_refused_naming_the_ruling_and_lifts_at_the_exit(tree):
    """The director's 26 Oct ruling reached by Lane 0's route: PB8 is unclassified, so Lane 0 is
    the only route to it, and a step-6 PB8 is feature work the stretch holds back.

    MUTATION (must fire): drop `_stretched` from `_focus` -> PB8 is drawn with the stretch present.
    MUTATION (must fire): ignore `exit_met` -> PB8 is never drawn again."""
    from background import supervisor
    order = supervisor.PRIORITY_ORDER_PATH
    stretch = ("correctness_stretch: {ruling: THE_RULING.md, ahead_of_steps: [6]%s}\n"
               "steps:\n  6: {atoms: [PB8_idle_atom]}\n")
    tree["write"]([_item("PB8_idle_atom"), _item("not-an-atom")])

    order.write_text(stretch % "", encoding="utf-8")
    item = dl.next_item(now=NOW_EPOCH, path=tree["claims"])
    assert item["id"] == "not-an-atom"
    assert "THE_RULING.md" in dl.stretch_note(list(dl.LAST_STRETCH_SKIPS))
    assert "`PB8_idle_atom`" in dl.stretch_note(list(dl.LAST_STRETCH_SKIPS))

    order.write_text(stretch % ", exit_met: READING.md", encoding="utf-8")
    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"] == "PB8_idle_atom"
    assert dl.LAST_STRETCH_SKIPS == []

    # 11 Nov ruling: with a feature share set, the seat spends it through its own focus.
    # MUTATION (must fire): drop the share check in `_stretch_refusals` -> PB8 is refused here.
    order.write_text(stretch % ", feature_share: 0.33", encoding="utf-8")
    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"] == "PB8_idle_atom"


def test_a_fix_in_a_stopped_area_waits_for_its_map_and_is_drawn_once_the_map_is_on_origin(
        tree, monkeypatch):
    """W1's stop condition built into the draw (THE_LEARNING_LOOP_ON_HOW_WE_WORK.md §7, §9).

    The partition first, in one control: the same fix is refused (stop met, no map), drawn (stop
    met, map on origin) and drawn (stop not met). A stop that always or never refuses fails here.

    MUTATION (must fire): drop `_stop_filtered` from the source loop -> drawn while stopped.
    MUTATION (must fire): drop the `_map_on_origin` check in `_area_stops` -> never drawn.
    MUTATION (must fire): ignore `stop_condition_met` -> refused when the stop is not met.
    MUTATION (must fire): skip-only (return False instead of the map item) -> `unrelated` is drawn.
    """
    from background import learning_loop
    maps: dict[str, str] = {}
    monkeypatch.setattr(dl, "_map_on_origin", lambda area, rev="origin/main": maps.get(area))

    def reading(met: bool):
        monkeypatch.setattr(learning_loop, "measures", lambda *a, **k: {
            "rev": "origin/main", "window_days": 7, "by_area": {
                "repayment-posting": {"code_or_reader": 3 if met else 2,
                                      "stop_condition_met": met}}})

    fix = _item("s6b-money-in-out-by-cash-day", "read money_in_out by the cash day",
                "the Repayment Posting map's s.7 names it")
    tree["write"]([fix, _item("unrelated")])

    reading(True)
    taken = {"stopped": dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"]}
    note = dl.area_stop_note(list(dl.LAST_AREA_STOP_SKIPS))
    maps["repayment-posting"] = "docs/design/REPAYMENT_POSTING_AREA_MAP_2026-11-14.md"
    taken["mapped"] = dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"]
    maps.clear()
    reading(False)
    taken["not_met"] = dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"]

    assert taken == {"stopped": "repayment-posting-area-map", "mapped": fix["id"],
                     "not_met": fix["id"]}
    assert "AREA STOP" in note and fix["id"] in note and "AREA_MAP" in note


def test_a_queued_map_item_is_offered_in_the_fixs_place_and_never_ahead_of_other_areas(tree,
                                                                                       monkeypatch):
    """The map takes the first refused fix's slot: a queued map item is preferred to the one the
    draw would word itself, and an item ahead of the fix in another area stays ahead.

    MUTATION (must fire): drop `_queued_map` -> the synthesized id is offered, not the queued one.
    MUTATION (must fire): `is_map_item` false for every item -> the queued map is refused as a fix.
    """
    from background import learning_loop
    monkeypatch.setattr(dl, "_map_on_origin", lambda area, rev="origin/main": None)
    monkeypatch.setattr(learning_loop, "measures", lambda *a, **k: {"by_area": {
        "level-dd": {"code_or_reader": 15, "stop_condition_met": True}}})
    queued = _item("map-it", "Write docs/design/LEVEL_DD_AREA_MAP.md: the area map")
    fix = _item("level-dd-fix", "fix the level DD walk")
    tree["write"]([_item("other-area-first"), fix, _item("tail"), queued])

    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"] == "other-area-first"
    claims_mod.claim("other-area-first", note="", paths=[], path=tree["claims"], now=NOW_EPOCH)
    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"] == "map-it"


def test_THE_SEATS_ORDER_IS_THE_DRAW_ORDER(tree):
    """`focus` is ordered and its first entry is what the seat judged mattered most. Sorting or
    re-ranking it here would quietly overrule the judgement this mechanism exists to carry."""
    tree["write"]([_item("zzz-first-by-the-seat"), _item("aaa-second")])

    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"] == "zzz-first-by-the-seat"


def test_a_LIVE_CONTINUATION_is_offered_AHEAD_of_focus_and_a_STALE_one_is_not(tree):
    """The source `next_item` gained on 2026-08-31, which landed with no test at this level.

    WHY IT OUTRANKS `focus`: a continuation is minutes old and written by a session holding the
    whole context; a focus item is up to three hours old and re-derived from the tree. Freshness
    is the whole argument for the ordering, so the SAME argument bounds it -- past
    `STALE_AFTER_SECONDS` the continuation is no longer fresher than anything and must stop
    pre-empting the seat's own ranked list.

    MUTATION (must fire), two of them: (a) move the continuation loop BELOW the `focus` loop in
    `next_item` -- the first assertion goes red; (b) drop `live()`'s cutoff (return `_load(path)`)
    -- the second goes red, and without it this test would pass on a store that pre-empts `focus`
    forever, which is the failure the window exists to prevent.
    """
    tree["write"]([_item("the-seats-three-hour-old-judgement")])
    sc.hand_off("minutes-old-handoff", "finish the thing", "the session knew why",
                "the band control reads its live subject", now=NOW_EPOCH)

    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"] == "minutes-old-handoff"

    # The same store, read past its window: focus is what is left, not nothing.
    stale = NOW_EPOCH + sc.STALE_AFTER_SECONDS + 1
    assert dl.next_item(now=stale, path=tree["claims"])["id"] == "the-seats-three-hour-old-judgement"


def test_the_doorbell_carries_the_WHY_and_says_what_DONE_means(tree):
    """A focus item has no exit test -- that is what makes it direction rather than an atom. A
    doorbell that handed over the work without saying so would get a tick looking for an exit
    criterion that was never written.

    MUTATION (must fire): ship the `what` alone.
    """
    tree["write"]([_item("x", "calibrate the control", "the baseline is the whole meaning")])

    bell = dl.doorbell(dl.next_item(now=NOW_EPOCH, path=tree["claims"]))

    assert "calibrate the control" in bell
    assert "the baseline is the whole meaning" in bell
    assert "NOT AN ATOM" in bell and "decide what done means" in bell
    assert "LAND it" in bell, "a decision that is not landed has not been carried out"
    assert "re-orients every three hours" in bell


def test_the_doorbell_states_the_sweep_deadline_the_lane_actually_enforces(tree):
    """The brief used to end *"When you judge it finished: `--release`. You do not have to: the
    seat re-orients every three hours and drops what is done, which is the real acceptance test."*
    That sentence was FALSE BY ARITHMETIC and it cost two consecutive invocations.

    `CLAIM_STALE_SECONDS` is 100 minutes; the seat re-orients at 180. So a finished-but-unreleased
    claim is ALWAYS swept back into the pool ~80 minutes before the seat could drop it, and the
    "real acceptance test" the brief pointed at never gets the chance to run. This is the same
    arithmetic `retire_continuation` already records against the 360-minute continuation window --
    the doorbell, which is the copy every tick actually reads, said the opposite.

    MEASURED, 2026-09-15, on `restore-the-groups-parameter-to-the-working-copy-of-fit-weights`:
    the tick that finished it filed and landed its RESULT, bound no paths and released nothing
    because the brief said it need not, and the item was swept and redrawn into the next tick.

    KEYED TO THE CONSTANT, NOT TO THE SENTENCE. The figure the brief quotes is derived from
    `CLAIM_STALE_SECONDS`, so raising the sweep moves the prose instead of rotting it. An
    assertion that the old wording is ABSENT would be unfalsifiable the moment anyone reworded it
    again, which is the failure this project has already paid for -- so both legs here are
    positive.

    MUTATION (must fire): hardcode `100` in the doorbell and change `CLAIM_STALE_SECONDS`.
    """
    tree["write"]([_item("x", "calibrate the control", "the baseline is the whole meaning")])

    bell = dl.doorbell(dl.next_item(now=NOW_EPOCH, path=tree["claims"]))

    assert "--release x" in bell, "the tick is never told the command that discharges it"
    assert f"{dl.CLAIM_STALE_SECONDS // 60} minutes" in bell, (
        "the brief must quote the deadline this lane enforces, not a literal that can drift "
        "away from CLAIM_STALE_SECONDS")


# --------------------------------------------------------------------------- #
# 2. It never pre-empts the lanes that already work                            #
# --------------------------------------------------------------------------- #

@pytest.fixture()
def quiet_supervisor_log(tmp_path, monkeypatch):
    """`_self_refill_draw` LOGS when the delivery lane returns something, and the log is a
    production surface. Any test that drives it to a non-empty delivery item must send that write
    to tmp or `production_surface_guard` refuses it -- which reads as "the draw is broken" and is
    really "the test wrote to `docs/observability/`". The two tests that hit it are the two that
    stub `_delivery_lane_draw` to a truthy value.
    """
    from background import supervisor as sup

    monkeypatch.setattr(sup, "LOG_FILE", tmp_path / "supervisor-log.md")
    return sup


def test_LANE_0_is_PREPENDED_to_the_ladder_and_never_returned_instead_of_it(quiet_supervisor_log, monkeypatch):
    """THREE_LANES.md exists because a cascade that RETURNED on the first non-empty tier left SITE
    and DISCOVERY permanently idle while BUILD had work. A new tier at the top of that ladder is
    that regression wearing a delivery seat's clothes.

    THE FIRST VERSION OF THIS DID EXACTLY THAT, and three R17 tests caught it inside the hour:
    with the map lanes gated, `PROPOSE-HALF` and `FORWARD-DISCOVERY` stopped firing because the
    delivery item returned above them -- and forward-discovery is the always-drawable floor R17
    exists to protect. It took a delivery seat about forty minutes to build the regression its own
    design doc warns about.

    MUTATION (must fire): return the delivery item instead of combining it with the ladder.
    """
    from background import supervisor as sup

    monkeypatch.setattr(sup, "_delivery_lane_draw", lambda: "DELIVERY-ITEM")
    monkeypatch.setattr(sup, "_self_refill_draw_ladder", lambda: "LADDER-ITEM")

    combined = sup._self_refill_draw()

    assert "DELIVERY-ITEM" in combined
    assert "LADDER-ITEM" in combined, (
        "the ladder's own draw was discarded, so every rung below LANE 0 -- open-campaign, "
        "declared-defect, propose-half, forward-discovery, HARDEN -- is starved whenever the "
        "seat has a decision"
    )
    assert combined.index("DELIVERY-ITEM") < combined.index("LADDER-ITEM"), (
        "the seat's judgement is not first, so a worker reads it after a page of lanes"
    )


def test_an_empty_delivery_lane_leaves_the_draw_BYTE_IDENTICAL(monkeypatch):
    """No live direction, every item an atom, or all of them claimed -- the common case for most
    of any day. The draw must be exactly what it was before this existed.

    MUTATION (must fire): return a wrapper string even when the lane is empty.
    """
    from background import supervisor as sup

    monkeypatch.setattr(sup, "_delivery_lane_draw", lambda: None)
    monkeypatch.setattr(sup, "_self_refill_draw_ladder", lambda: "LADDER-ITEM")

    assert sup._self_refill_draw() == "LADDER-ITEM"

    monkeypatch.setattr(sup, "_self_refill_draw_ladder", lambda: None)

    assert sup._self_refill_draw() is None


def test_the_delivery_item_stands_alone_when_the_ladder_is_empty(quiet_supervisor_log, monkeypatch):
    """The state this lane was built for: the supervisor's own log on 2026-08-25 read *"all 24
    idle atom(s) are OVER THE PASS CEILING ... every one of them is now a decision"*. A decision is
    what the seat produces, so an empty ladder is the lane's ordinary case, not an edge one."""
    from background import supervisor as sup

    monkeypatch.setattr(sup, "_delivery_lane_draw", lambda: "DELIVERY-ITEM")
    monkeypatch.setattr(sup, "_self_refill_draw_ladder", lambda: None)

    assert sup._self_refill_draw() == "DELIVERY-ITEM"


def test_the_ladder_itself_is_UNTOUCHED_by_this_change():
    """The ladder keeps its own name, its own body and its own map-lane message (the byte-preserved
    single-BUILD-atom message went with the BUILD lane after the 1 Dec cut-over). The wrapper is the only thing that knows about delivery, so a reader auditing the
    ladder reads what was there before.

    MUTATION (must fire): reach back into the ladder and special-case delivery inside it, which is
    how the first version starved the rungs below.
    """
    from pathlib import Path

    source = Path(dl.PROJECT_DIR / "background" / "supervisor.py").read_text(encoding="utf-8")
    ladder = source[source.index("def _self_refill_draw_ladder"):
                    source.index("def _priority_zero_active() -> bool:")]

    assert "delivery" not in ladder.lower(), (
        "the ladder knows about the delivery lane; the whole point of the wrapper is that it "
        "does not"
    )
    assert "self-refill from maturity map" in ladder, (
        "the ladder's own map-lane message is gone from the ladder"
    )


def test_a_lane_that_cannot_import_or_read_returns_NOTHING_rather_than_raising(monkeypatch):
    """This sits inside `_self_refill_draw`. A lane that can throw takes every other lane with it,
    and an empty feasible set is a defect in the dials (Rule 0) -- a crashing lane is the worst
    possible way to produce one.

    MUTATION (must fire): let the exception out of `draw`.
    """
    def _boom(*a, **k):
        raise RuntimeError("no")

    monkeypatch.setattr(dl, "next_item", _boom)

    assert dl.draw() is None


def test_an_unreadable_map_does_not_HIDE_the_seats_decisions(tmp_path, monkeypatch):
    """FAIL TOWARD OFFERING THE WORK. An unreadable map yields an empty atom set, so every focus
    item reads as unreachable -- noisy, and the safe direction. The opposite error would silently
    swallow the seat's decisions whenever the map hiccuped, which is the failure being repaired.
    """
    monkeypatch.setattr(dl, "MATURITY_MAP", tmp_path / "gone.yaml")

    assert dl._atom_ids() == set()


# --------------------------------------------------------------------------- #
# 3. Claims: one taker, and a stalled item comes back                          #
# --------------------------------------------------------------------------- #

def test_a_CLAIMED_item_is_not_offered_to_a_second_tick(tree):
    """Two ticks doing the same piece of work is the fork-thrash this project has already paid for
    twice (`SITE_EH1` minted a rival implementation inside one hour).

    MUTATION (must fire): stop consulting the claims store.
    """
    tree["write"]([_item("first"), _item("second")])

    assert dl.draw(now=NOW_EPOCH, path=tree["claims"]) is not None
    nxt = dl.next_item(now=NOW_EPOCH, path=tree["claims"])

    assert nxt["id"] == "second", "the claimed head was offered again"


def test_a_claimed_HEAD_does_not_block_the_TAIL(tree):
    """A single in-flight item must not stall the lane: the seat named five things, not one."""
    tree["write"]([_item("a"), _item("b"), _item("c")])
    for expected in ("a", "b", "c"):
        item = dl.next_item(now=NOW_EPOCH, path=tree["claims"])
        assert item["id"] == expected
        claims_mod.claim(item["id"], path=tree["claims"], now=NOW_EPOCH)

    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"]) is None


def test_a_claim_that_LANDS_NOTHING_goes_back_in_the_pool(tree, monkeypatch):
    """A tick that dies holding an item would strand it forever, and the whole subject here is
    CONTINUITY of work. The deadline is the mechanism `seat_work_in_hand` was built around for the
    interactive seat; this is the same primitive with its own store and its own deadline.

    MUTATION (must fire): drop the sweep from `next_item`.
    """
    tree["write"]([_item("stranded")])
    monkeypatch.setattr(claims_mod, "_last_commit_time_touching", lambda paths: 0.0)
    claims_mod.claim("stranded", path=tree["claims"], now=NOW_EPOCH)

    assert dl.next_item(now=NOW_EPOCH + 60, path=tree["claims"]) is None, "released far too early"

    later = NOW_EPOCH + dl.CLAIM_STALE_SECONDS + 1

    assert dl.next_item(now=later, path=tree["claims"])["id"] == "stranded"


def test_the_delivery_deadline_is_LONGER_than_the_interactive_seats_and_SHORTER_than_a_tick():
    """Longer than 45 minutes because this is the multi-hour class of work by design -- the whole
    point of the lane -- and a 45-minute deadline would thrash a claim rather than catch a stall.
    Shorter than the tick's own 2-hour ceiling so a dead invocation cannot hold an item past its
    own lifetime.
    """
    assert claims_mod.STALE_AFTER_SECONDS < dl.CLAIM_STALE_SECONDS < 2 * 60 * 60


def test_the_shared_claim_primitive_is_UNCHANGED_for_the_interactive_seat(tmp_path, monkeypatch):
    """`stale_after` was added so one implementation can serve two subjects. Its default must
    reproduce the interactive seat's behaviour byte-for-byte, or this change moved a mechanism
    that was working.

    MUTATION (must fire): change the default.
    """
    store = tmp_path / "c.json"
    monkeypatch.setattr(claims_mod, "_last_commit_time_touching", lambda paths: 0.0)
    claims_mod.claim("w", path=store, now=NOW_EPOCH)
    just_under = NOW_EPOCH + claims_mod.STALE_AFTER_SECONDS - 1
    just_over = NOW_EPOCH + claims_mod.STALE_AFTER_SECONDS + 1

    assert claims_mod.stale_claims(path=store, now=just_under) == []
    assert [w for w, _, _ in claims_mod.stale_claims(path=store, now=just_over)] == ["w"]


# --------------------------------------------------------------------------- #
# 4. Stale direction must not hand out work either                             #
# --------------------------------------------------------------------------- #

def test_EXPIRED_direction_offers_NOTHING(tree):
    """Stale direction stops steering the weights on its own; it must not keep handing out work
    through the other route. Two paths out of one record have to expire together, or the fix for
    one is a hole in the other.

    MUTATION (must fire): drop the liveness check from `unreachable_focus`.
    """
    old = NOW - timedelta(hours=d.FOCUS_MAX_AGE_HOURS + 1)
    tree["write"]([_item("too-old")])
    import pathlib
    path = pathlib.Path(d.DIRECTION_PATH)
    record = yaml.safe_load(path.read_text(encoding="utf-8"))
    record["oriented_at"] = old.isoformat()
    path.write_text(yaml.safe_dump(record), encoding="utf-8")

    assert d.unreachable_focus({"EP1_real_atom"}, now=NOW) == []
    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"]) is None


def test_a_MISSING_or_BROKEN_record_offers_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "DIRECTION_PATH", tmp_path / "absent.yaml")

    assert d.unreachable_focus({"a"}) == []

    broken = tmp_path / "broken.yaml"
    broken.write_text("this: [is not: yaml", encoding="utf-8")
    monkeypatch.setattr(d, "DIRECTION_PATH", broken)

    assert d.unreachable_focus({"a"}) == []


def test_the_release_CLI_frees_a_claim(tree, capsys):
    """A tick that finishes early should not sit on a claim until the deadline. It does not HAVE
    to release -- the seat's next orientation drops what is done, which is the real acceptance
    test -- but the tick is told the command, so the command has to work."""
    tree["write"]([_item("finished")])
    dl.draw(now=NOW_EPOCH, path=tree["claims"])

    assert dl.held(tree["claims"]) == {"finished"}

    claims_mod.release("finished", path=tree["claims"])

    assert dl.held(tree["claims"]) == set()


def test_the_lane_is_reachable_from_the_supervisors_own_draw():
    """A mechanism nobody invokes is the fix that isn't. The lane exists to be drawn, and the
    draw is the only caller that matters.

    MUTATION (must fire): define `_delivery_lane_draw` and never call it.
    """
    from pathlib import Path

    source = Path(dl.PROJECT_DIR / "background" / "supervisor.py").read_text(encoding="utf-8")

    assert source.count("_delivery_lane_draw()") >= 2, (
        "the delivery lane is defined but the draw never calls it"
    )


def test_an_EMERGENCY_is_the_whole_message_and_never_carries_a_delivery_item(monkeypatch):
    """RUNGS 1/1b/1d ARE PRIORITY ZERO BY RULING. A wedged publish gate, a dead producer or a
    persistent operational red each stop the project outright. Handing a worker two things to do
    with the urgent one second is exactly the dilution those rungs exist to prevent, and
    `test_producer_starvation_draw.py` asserts the equality that catches it -- it caught this.

    The delivery seat AGREES, which is the reassuring part: its own second focus item on the day
    this landed was `publish-path-lands`. A seat that decides what matters puts the outage first
    too.

    MUTATION (must fire): prepend the delivery item unconditionally.
    """
    from background import supervisor as sup

    monkeypatch.setattr(sup, "_delivery_lane_draw", lambda: "DELIVERY-ITEM")
    monkeypatch.setattr(sup, "_self_refill_draw_ladder", lambda: "PRODUCER STARVATION self-refill")
    monkeypatch.setattr(sup, "_priority_zero_active", lambda: True)

    assert sup._self_refill_draw() == "PRODUCER STARVATION self-refill"


def test_the_emergency_check_FAILS_TOWARD_the_emergency(monkeypatch):
    """The harmful mistake is handing a worker a delivery item alongside a dead pipeline. The
    harmless one is delaying a delivery item by one thirty-minute tick. So any error in the check
    reads as "yes, something is wrong".

    MUTATION (must fire): return False on error.
    """
    from background import supervisor as sup

    def _boom(*a, **k):
        raise RuntimeError("the state file is unreadable")

    monkeypatch.setattr(sup, "_publish_gate_wedge_active", _boom)

    assert sup._priority_zero_active() is True


# --------------------------------------------------------------------------- #
# 5. The progress signal: it must be able to PASS, and it must be able to FIRE  #
# --------------------------------------------------------------------------- #
# THE DEFECT, 2026-08-26. Every claim above was recorded with `paths=[]`, and
# `seat_work_in_hand._last_commit_time_touching([])` short-circuits to 0.0, so the
# "this work is moving" branch was unreachable for this whole store: every Lane 0
# claim was swept at 100 minutes regardless of what landed, and each sweep filed an
# alarm reading "Nothing has landed in the tree since it was claimed". Twelve such
# documents exist; at least five had subjects sitting in `docs/staging/done/` at HEAD.
#
# R15 calls a control that cannot fail worse than none. This was one turn over: a
# control whose PASS branch could not be reached, so its verdict was a constant. The
# test that did not exist -- and whose absence is why it shipped -- is the NULL
# CONTROL: same age, same deadline, same real commit landing after the claim, only
# the path binding varies.


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    """A REAL git repo. Both halves of this signal are answers from `git show` and `git log`,
    so a mock would test the mock: the 2026-08-21 and 2026-08-26 defects were both about what
    git actually says on a shared tree, and neither would have been visible against a stub."""
    root = tmp_path / "repo"
    root.mkdir()
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

    def git(*args, **kw):
        out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                             env={**os.environ, **env, **kw.pop("env", {})})
        assert out.returncode == 0, out.stderr
        return out.stdout.strip()

    git("init", "-q")
    (root / "seed.txt").write_text("seed\n")
    git("add", "seed.txt")
    git("commit", "-q", "-m", "seed")
    monkeypatch.setattr(dl, "PROJECT_DIR", root)
    monkeypatch.setattr(claims_mod, "PROJECT_DIR", root)
    return {"root": root, "git": git, "claims": tmp_path / "claims.json"}


def _land(repo, relpath: str, body: str = "x\n") -> float:
    """Commit a real file and return the commit's own timestamp."""
    target = repo["root"] / relpath
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body)
    repo["git"]("add", relpath)
    repo["git"]("commit", "-q", "-m", f"land {relpath}")
    return float(repo["git"]("log", "-1", "--format=%ct"))


def test_THE_NULL_CONTROL_a_claim_that_landed_a_commit_SURVIVES_the_sweep(repo):
    """THE TEST THAT DID NOT EXIST. A claim one minute older than a commit that landed against
    its paths, swept one second past the 100-minute deadline: it must be left alone, because it
    moved 99 minutes ago.

    MUTATION (must fire): go back to `paths=[]` at the claim site — that is the shipped code, and
    it sweeps this claim.
    """
    landed_at = _land(repo, "background/thing.py")
    claimed_at = landed_at - 60
    claims_mod.claim("focus-item", "doing the thing", paths=[], path=repo["claims"],
                     now=claimed_at)

    bound = dl.record_landing("focus-item", path=repo["claims"])

    assert bound == ["background/thing.py"], "the landing bound the wrong scope"

    now = claimed_at + dl.CLAIM_STALE_SECONDS + 1
    stale = claims_mod.stale_claims(path=repo["claims"], now=now,
                                    stale_after=dl.CLAIM_STALE_SECONDS)

    assert stale == [], (
        "a Lane 0 claim that landed a real commit against its own paths was swept anyway -- "
        "the pass branch is still unreachable and the verdict is still a constant"
    )


def test_THE_MUTATION_a_claim_that_landed_NOTHING_is_still_swept(repo):
    """The other half of the pair, and the property the deadline exists for. Identical claim,
    identical age, identical busy tree -- a commit DID land, just not against this claim -- and
    it must go back in the pool.

    This is also the 2026-08-21 defect's guard: the commit below is real and newer than the
    claim, so an unscoped `head > claimed_at` would credit this stalled claim with it.
    """
    claimed_at = float(repo["git"]("log", "-1", "--format=%ct")) - 60
    claims_mod.claim("focus-item", "said it was doing the thing", paths=[],
                     path=repo["claims"], now=claimed_at)
    _land(repo, "some/other/lane.py")            # the tree moves; this claim does not

    now = claimed_at + dl.CLAIM_STALE_SECONDS + 1
    stale = claims_mod.stale_claims(path=repo["claims"], now=now,
                                    stale_after=dl.CLAIM_STALE_SECONDS)

    assert [w for w, _, _ in stale] == ["focus-item"]


def test_the_deadline_is_RESTARTED_by_a_landing_and_not_ABOLISHED_by_it(repo):
    """The opposite failure, and the one the old `continue` had: one commit at minute two bought
    the claim eternity. A tick that lands an increment and then dies would strand the item
    forever — the stall this machinery exists to catch, wearing a receipt.

    MUTATION (must fire): restore `if moved > claimed_at: continue`.
    """
    landed_at = _land(repo, "background/thing.py")
    claims_mod.claim("focus-item", "", paths=[], path=repo["claims"], now=landed_at - 60)
    dl.record_landing("focus-item", path=repo["claims"])

    just_inside = landed_at + dl.CLAIM_STALE_SECONDS - 1
    just_outside = landed_at + dl.CLAIM_STALE_SECONDS + 1

    assert claims_mod.stale_claims(path=repo["claims"], now=just_inside,
                                   stale_after=dl.CLAIM_STALE_SECONDS) == []
    assert [w for w, _, _ in claims_mod.stale_claims(path=repo["claims"], now=just_outside,
                                                     stale_after=dl.CLAIM_STALE_SECONDS)
            ] == ["focus-item"], "a single landing made the claim permanent"


def test_the_bound_paths_are_GITS_and_the_caller_cannot_widen_them(repo):
    """The 2026-08-21 hole, closed by construction rather than by instruction. If a tick could
    name its own scope it would eventually name `docs/` or `background/`, and four other lanes
    committing there would certify it as moving — 'the seat certified by everyone else'.

    MUTATION (must fire): accept a `paths` argument from the caller and bind it.
    """
    import inspect

    assert "paths" not in inspect.signature(dl.record_landing).parameters, (
        "record_landing takes a path list from its caller, so a claim can be credited with "
        "any lane's commits by naming a wide enough directory"
    )

    landed_at = _land(repo, "a/one.py")
    claims_mod.claim("f", "", paths=[], path=repo["claims"], now=landed_at - 60)

    assert dl.record_landing("f", path=repo["claims"]) == ["a/one.py"]

    _land(repo, "a/two.py", "y\n")

    assert dl.record_landing("f", path=repo["claims"]) == ["a/one.py", "a/two.py"], (
        "each landing must ADD its own files: an increment that re-binds only the newest "
        "commit throws away the scope of everything landed before it, so the deadline stops "
        "watching the earlier work"
    )


def test_record_landing_REFUSES_a_commit_that_is_not_newer_than_the_claim(repo):
    """Otherwise the call is a heartbeat with extra steps: a tick that landed nothing could bind
    its own pre-claim work, or somebody else's, and restart the deadline on it forever.

    MUTATION (must fire): drop the `when <= since` check.
    """
    landed_at = _land(repo, "background/thing.py")
    claims_mod.claim("f", "", paths=[], path=repo["claims"], now=landed_at + 60)

    assert dl.record_landing("f", path=repo["claims"]) == []
    assert claims_mod._load(repo["claims"])["f"]["paths"] == []


def test_record_landing_binds_NOTHING_when_there_is_no_claim_or_no_commit(repo):
    """FAIL TOWARD THE POOL. An unavailable check is a failed check (R15), and the failure that
    costs least is the claim going back in the draw."""
    _land(repo, "background/thing.py")

    assert dl.record_landing("never-claimed", path=repo["claims"]) == []

    claims_mod.claim("f", "", paths=[], path=repo["claims"], now=0.0)

    assert dl.record_landing("f", commit="nope-not-a-ref", path=repo["claims"]) == []
    assert dl.record_landing("f", commit="", path=repo["claims"]) == []


def test_the_TICK_IS_TOLD_to_bind_its_landings(tree):
    """A mechanism nobody invokes is the fix that isn't, and the only caller here is a worker
    tick reading a doorbell. MAKE_IT_STICK: the command has to be IN the handover, next to the
    instruction to land, or this becomes the class of rule that decays.

    MUTATION (must fire): leave the doorbell as it was.
    """
    tree["write"]([_item("the-key")])

    bell = dl.doorbell(dl.next_item(now=NOW_EPOCH, path=tree["claims"]))

    assert "--landed the-key" in bell
    assert "AFTER EACH COMMIT" in bell


# --------------------------------------------------------------------------- #
# 6. A RE-ISSUED claim, and the evidence that is out of reach of the check      #
# --------------------------------------------------------------------------- #
# THE DEFECT, 2026-08-28. Nothing in this lane marks an item complete -- done is
# derived, and the seat only re-derives it every three hours -- so a released item
# is re-offered from the same live focus list in the meantime. `record_landing`
# compared against `claimed_at`, which the re-draw rewrites, so from that instant
# the commit that SATISFIED the item was unbindable by anyone, forever. The claim
# then reads `paths: []`, the sweep reports NO PATHS WERE EVER BOUND, and the next
# tick re-implements finished work on top of itself. Sprung twice this stretch
# (`0850eadcd`, re-drawn 8m39s after it landed; the household column at 16:56) and
# once on 2026-08-27, on a claim whose commit subject IS its own slug.
#
# The progress reading was zero because the EVIDENCE WAS OUT OF REACH OF THE CHECK.
# The three tests below are one control in three parts, and the middle and last are
# what stop the repair from becoming the fail-open it replaced.


def _claim_and_draw(repo, focus_id, when, note=""):
    """Claim exactly as `draw()` does -- claim, then ledger the draw at the claim's instant."""
    claims_mod.claim(focus_id, note, paths=[], path=repo["claims"], now=when)
    dl.record_draw(focus_id, when, path=repo["claims"])


def test_a_RE_ISSUED_claim_CAN_BE_CREDITED_with_the_commit_that_already_satisfied_it(repo):
    """THE FIX. Draw an id, land its work, release it, and let the same id come round again --
    which is what the seat does for three hours after the work is done. The commit that satisfied
    it must still bind.

    MUTATION (must fire): compare against `rec["claimed_at"]` instead of the first draw -- that is
    the shipped code, and it returns `[]` here.
    """
    first_drawn = float(repo["git"]("log", "-1", "--format=%ct")) - 600
    _claim_and_draw(repo, "focus-item", first_drawn, "do the thing")

    satisfied_at = _land(repo, "background/thing.py")          # the work lands under claim #1
    assert satisfied_at > first_drawn

    claims_mod.release("focus-item", path=repo["claims"])
    _claim_and_draw(repo, "focus-item", satisfied_at + 519, "do the thing")   # re-issued

    bound = dl.record_landing("focus-item", path=repo["claims"])

    assert bound == ["background/thing.py"], (
        "a re-drawn id cannot be credited with the commit that satisfied it, so its progress "
        "reads zero for want of evidence the check can reach -- and permanently, because every "
        "re-draw moves the comparison instant forward again"
    )


def test_a_FIRST_draw_still_REFUSES_a_commit_older_than_ITSELF(repo):
    """THE OTHER SIDE, and the reason the test above cannot be satisfied by deleting the guard.
    On a first draw an older commit genuinely is somebody else's work, or this tick's own earlier
    work, and crediting it would make `--landed` a heartbeat with extra steps.

    The ledger is populated here, exactly as `draw()` populates it, so this is not passing merely
    because the new lookup found nothing.

    MUTATION (must fire): drop the `when <= since` check, or seed `first_drawn_at` from anything
    earlier than the first claim.
    """
    landed_at = _land(repo, "background/thing.py")
    _claim_and_draw(repo, "f", landed_at + 60)

    assert dl.record_landing("f", path=repo["claims"]) == []
    assert claims_mod._load(repo["claims"])["f"]["paths"] == []

    ledger = claims_mod._load(dl._ledger_path(repo["claims"]))
    assert ledger["f"]["first_drawn_at"] == landed_at + 60, (
        "the first draw was not recorded, so the test above would pass against an empty ledger "
        "rather than against the mechanism"
    )


def test_reaching_back_gives_the_deadline_a_SUBJECT_and_does_NOT_restart_it(repo):
    """THE BOUND ON THE FIX. Reaching back is how the record is made to agree with git; it must
    not become a way for a stalled re-issue to buy time it did not earn. `last_progress` is
    `max(claimed_at, moved)`, so a commit predating the re-draw scopes the claim without moving
    its clock, and the claim is still swept on its own schedule.

    MUTATION (must fire): make `last_progress` return `moved` when paths are bound.
    """
    first_drawn = float(repo["git"]("log", "-1", "--format=%ct")) - 600
    _claim_and_draw(repo, "focus-item", first_drawn)
    _land(repo, "background/thing.py")
    claims_mod.release("focus-item", path=repo["claims"])

    reissued_at = first_drawn + 4000
    _claim_and_draw(repo, "focus-item", reissued_at)
    assert dl.record_landing("focus-item", path=repo["claims"]) == ["background/thing.py"]

    just_inside = reissued_at + dl.CLAIM_STALE_SECONDS - 1
    just_outside = reissued_at + dl.CLAIM_STALE_SECONDS + 1

    assert claims_mod.stale_claims(path=repo["claims"], now=just_inside,
                                   stale_after=dl.CLAIM_STALE_SECONDS) == []
    assert [w for w, _, _ in claims_mod.stale_claims(path=repo["claims"], now=just_outside,
                                                     stale_after=dl.CLAIM_STALE_SECONDS)
            ] == ["focus-item"], (
        "binding a commit older than the re-draw bought the claim immunity from its own "
        "deadline -- history is now a receipt a stall can hide behind"
    )


def test_the_first_draw_instant_SURVIVES_the_release_that_ends_the_claim(repo):
    """The claims store is what is IN HAND and is emptied by `--release`; the ledger is what has
    ever been HANDED OUT and must not be. If release cleared it, the re-issue would look like a
    first draw and the trap would spring exactly as before.

    MUTATION (must fire): clear the ledger entry in `release`.
    """
    _claim_and_draw(repo, "focus-item", 1000.0)
    dl.record_draw("focus-item", 5000.0, path=repo["claims"])     # re-drawn later
    claims_mod.release("focus-item", path=repo["claims"])

    row = claims_mod._load(dl._ledger_path(repo["claims"]))["focus-item"]

    assert row["first_drawn_at"] == 1000.0, "a re-draw moved the first-draw instant forward"
    assert row["last_drawn_at"] == 5000.0
    assert dl.drawn_since(4000.0, path=repo["claims"]) == ["focus-item"]
    assert dl.drawn_since(6000.0, path=repo["claims"]) == []


def test_the_ledger_is_DERIVED_from_the_claims_store_so_a_test_never_writes_the_live_one(repo):
    """Every test in this module passes its own claims path. A ledger read from a module constant
    would have them all reading -- and writing -- the real seat's record of what it has drawn.

    MUTATION (must fire): make the ledger functions read `DRAW_LEDGER_FILE` directly.
    """
    assert dl._ledger_path(repo["claims"]).parent == repo["claims"].parent
    assert dl._ledger_path(dl.CLAIMS_FILE) == dl.DRAW_LEDGER_FILE

    dl.record_draw("focus-item", 1000.0, path=repo["claims"])

    assert claims_mod._load(dl._ledger_path(repo["claims"])) != {}
    assert "focus-item" not in claims_mod._load(dl.DRAW_LEDGER_FILE)


def test_an_UNREADABLE_ledger_leaves_the_ORIGINAL_guard_in_force(repo):
    """R15: an unavailable check is a FAILED check. With no ledger the comparison falls back to
    `claimed_at`, which refuses -- the cost is one wasted re-verification, not a credited stall.

    MUTATION (must fire): return `first` unconditionally from `_binding_instant` -- an absent
    entry is `0.0`, which accepts any commit in the repo's history.
    """
    landed_at = _land(repo, "background/thing.py")
    claims_mod.claim("f", "", paths=[], path=repo["claims"], now=landed_at + 60)
    dl._ledger_path(repo["claims"]).write_text("{ not json", encoding="utf-8")

    assert dl._binding_instant("f", {"claimed_at": landed_at + 60}, repo["claims"]) \
        == landed_at + 60
    assert dl.record_landing("f", path=repo["claims"]) == []


def test_the_emergency_check_asks_the_RUNGS_OWN_predicates_not_the_message(monkeypatch):
    """A string test would break the first time a rung reworded itself, and would break SILENTLY,
    in the direction of diluting an emergency."""
    import inspect

    from background import supervisor as sup

    source = inspect.getsource(sup._priority_zero_active)

    # `_publish_gate_wedge_draw` is rung 1 as the ladder asks it since the 18 Nov ruling: the
    # detector, held quiet only behind a declared wait (background/declared_wait.py).
    for predicate in ("_publish_gate_wedge_draw", "_producer_starved_active",
                      "_operational_red_persistent_draw"):
        assert predicate in source, f"{predicate} is not consulted, so its rung can be diluted"
    assert "startswith" not in source and "in ladder" not in source


def test_the_REFUSAL_NAMES_WHICH_of_its_causes_fired(repo):
    """A refusal reciting all four of its causes names none of them. Two of these mean STOP AND
    LOOK -- an unreadable commit, an id whose claim was swept out from under a working tick --
    and one is the ordinary reading after a --release. The caller cannot act on a disjunction,
    and on the run that motivated this, telling `wire-the-sourced-acquisition-and-retention-costs`
    apart from a stale-commit refusal took opening the claims store by hand.

    Keyed to the PROPERTY (the causes are mutually distinguishable), not to today's wording, so
    it stays green when the prose is improved and red when the cases collapse into each other.

    MUTATION (must fire): return one constant string for every cause -- i.e. the shipped
    disjunction -- and the three reasons stop being distinct.
    """
    landed_at = _land(repo, "background/thing.py")

    unclaimed = dl.refusal_reason("never-claimed", path=repo["claims"])

    _claim_and_draw(repo, "f", landed_at + 60)
    stale = dl.refusal_reason("f", path=repo["claims"])
    unreadable = dl.refusal_reason("f", commit="nope-not-a-ref", path=repo["claims"])

    assert len({unclaimed, stale, unreadable}) == 3, (
        f"the refusal cannot separate its causes: {unclaimed!r} / {stale!r} / {unreadable!r} -- "
        "a caller reading one of these still has to open the store to learn which happened"
    )

    # Each reason must be ABOUT its own cause, or three distinct strings is just three spellings
    # of the same non-answer.
    assert "NOT CLAIMED" in unclaimed
    assert "OLDER" in stale and "nope-not-a-ref" not in stale
    assert "UNREADABLE" in unreadable and "nope-not-a-ref" in unreadable

    # And the reason is only ever consulted where the bind genuinely refused.
    assert dl.record_landing("f", path=repo["claims"]) == []


def test_the_reason_NEVER_OUTRANKS_the_refusal_it_explains(repo, monkeypatch):
    """`record_landing` declines to raise because it is called from a tick that has just
    committed. A reason that blew up would lose that refusal at exactly the moment the caller
    needs it, so a store that cannot be read must still yield a string.

    THE FIRST VERSION OF THIS TEST COULD NOT FAIL, and the mutation is what said so. It fed
    `refusal_reason` a corrupt JSON file and asserted a string came back -- but
    `seat_work_in_hand._load` already swallows `ValueError` and returns `{}`, so the fixture
    landed in the NOT-CLAIMED branch and never reached the guard it named. Letting the `except`
    propagate changed nothing and 37 tests stayed green. A control whose subject is unreachable
    reports a constant verdict (R15's fourth shape), so the fixture has to MAKE something raise
    rather than hope the store does.

    MUTATION (must fire): let `refusal_reason` propagate instead of naming the failure.
    """
    _land(repo, "background/thing.py")
    claims_mod.claim("f", "", paths=[], path=repo["claims"], now=0.0)

    def _explode(*a, **kw):
        raise RuntimeError("git went away mid-refusal")

    monkeypatch.setattr(dl, "_commit_facts", _explode)

    reason = dl.refusal_reason("f", path=repo["claims"])

    assert isinstance(reason, str) and reason, "the refusal lost its explanation"
    assert "RuntimeError" in reason, (
        "the reason must NAME what went wrong -- 'could not be derived' with no cause is the "
        "same non-answer this whole function exists to replace"
    )
    # And the thing it explains still refuses rather than raising into the tick.
    assert dl.record_landing("f", path=repo["claims"]) == []


# ═════════════════════════════════════════════════════════════════════════════════════════════
# A FOCUS ITEM BECOMES A CONTINUATION — the half that was missing (2026-08-31)
# ═════════════════════════════════════════════════════════════════════════════════════════════
#
# `seat_executor.run_once` stands down on a RE-DERIVED focus item while an interactive seat is
# live, and takes a CONTINUATION instead. That is right: nobody handed the focus item over and the
# live seat may be part-way through it with nothing claimed. But nothing anywhere turned the first
# into the second, so the store the executor reads was permanently empty while the queue beside it
# held three items -- and zero of three were ever drawn. The stand-down was never the defect.

def test_a_focus_item_can_be_handed_off_and_is_then_drawable_beside_a_live_seat(
        tmp_path, monkeypatch):
    """THE LOOP, end to end, on the store the executor actually reads."""
    from background import delivery_lane as dl
    from background import seat_continuation

    store = tmp_path / "continuations.json"
    monkeypatch.setattr(seat_continuation, "STORE", store)
    monkeypatch.setattr(dl, "_atom_ids", lambda: set())
    monkeypatch.setattr(
        dl.direction_mod, "unreachable_focus",
        lambda _ids, **kw: [{"id": "wire-the-thing", "what": "WHAT the seat wrote",
                             "why": "WHY it matters"}])

    # NULL CONTROL: the store must be empty first, or the assertion below proves only that
    # something else once wrote a continuation.
    assert seat_continuation.live(path=store) == []

    dl.hand_off_focus("wire-the-thing", "a failing assertion and a commit")

    live = seat_continuation.live(path=store)
    assert [i["id"] for i in live] == ["wire-the-thing"]
    # The prose the seat already wrote is CARRIED, not restated -- that is what removes the
    # friction that stopped this happening by hand.
    assert live[0]["what"] == "WHAT the seat wrote"
    assert live[0]["why"] == "WHY it matters"
    assert live[0]["done_means"] == "a failing assertion and a commit"


def test_handing_off_something_the_draw_can_already_reach_is_refused(tmp_path, monkeypatch):
    """A focus item with an atom is reached by the weight bias; handing it off too would make a
    SECOND route to one piece of work, which is the duplication the path-keyed guard exists to
    refuse. `unreachable_focus` already excludes atoms, so this is the leg that proves the
    refusal is keyed to that and not merely to a typo'd id."""
    from background import delivery_lane as dl
    from background import seat_continuation

    store = tmp_path / "continuations.json"
    monkeypatch.setattr(seat_continuation, "STORE", store)
    monkeypatch.setattr(dl, "_atom_ids", lambda: {"already-an-atom"})
    monkeypatch.setattr(
        dl.direction_mod, "unreachable_focus",
        lambda ids, **kw: [i for i in [{"id": "already-an-atom", "what": "w", "why": "y"}]
                           if i["id"] not in ids])

    try:
        dl.hand_off_focus("already-an-atom", "done means something")
    except KeyError:
        pass
    else:
        raise AssertionError("an atom-backed focus item was handed off, creating a second route")
    assert seat_continuation.live(path=store) == []


def test_a_handoff_without_done_means_is_refused_rather_than_stored_as_a_topic(
        tmp_path, monkeypatch):
    """The refusal `seat_continuation.hand_off` already carries must survive being reached
    through this new door. A focus item has `id`, `what` and `why` and NO done-means -- so if
    this path defaulted the missing field, it would hand a tick a topic, and a tick handed a
    topic writes a confident restatement of it."""
    from background import delivery_lane as dl
    from background import seat_continuation

    store = tmp_path / "continuations.json"
    monkeypatch.setattr(seat_continuation, "STORE", store)
    monkeypatch.setattr(dl, "_atom_ids", lambda: set())
    monkeypatch.setattr(
        dl.direction_mod, "unreachable_focus",
        lambda _ids, **kw: [{"id": "wire-the-thing", "what": "w", "why": "y"}])

    try:
        dl.hand_off_focus("wire-the-thing", "   ")
    except ValueError:
        pass
    else:
        raise AssertionError("a continuation was stored with no done-means")
    assert seat_continuation.live(path=store) == []


# --------------------------------------------------------------------------- #
# The draw refuses work a live job or an owned worktree already holds          #
# --------------------------------------------------------------------------- #

#: The fourth PB4 draw's own prose, verbatim from DIRECTION.yaml at 2026-10-01T14:24Z. It names no
#: path the held worktree holds; what ties it to the held work is `_bill_shock_base`.
_REMINTED = _item(
    "run-pb4s-swap-with-the-read-error-named-on-the-hazard",
    "Land step 3 of docs/staging/SEAT_CONTINUATION_SWAP_THE_WORLDS_BILL_SHOCK_BASE_ONTO_THE_"
    "EXPERIENCED_SHOCK_2026-10-01.md. Move the world's _bill_shock_base onto the experienced shock "
    "and re-fit its level to the published band.",
    "Every company ranking is graded against retention gradients that still come from a count "
    "which reads 0 in year one.")

_FLOOR_JOB = {
    "holder": "longjob-pb4-floor-d-s123.service",
    "artefact": "/home/rich/wt-pb4-land/docs/observability/value_cycle_ab_s1_noise_floor_20261001.json",
    "names": {"longjob-pb4-floor-d-s123", "pb4-floor-d-s123", "/home/rich/wt-pb4-land"},
    "paths": {"simulation/customer_events.py", "/home/rich/wt-pb4-land/simulation/customer_events.py"},
    "identifiers": {"_bill_shock_base", "sim_experienced_bill_shock"},
}


def test_a_reminted_duplicate_of_held_work_is_refused_and_an_unheld_item_is_still_offered(
        tree, monkeypatch):
    """THE 2026-10-01 CASE. Both branches in one control: the re-minted item is walked past with
    its holder and artefact named, and the ordinary item behind it is offered and claimed.

    MUTATION (must fire): drop `and not _held(item)` from `_focus` -- the re-minted item is drawn.
    MUTATION (must fire): drop the identifier leg from `held_by` -- nothing ties it to the job.
    """
    tree["write"]([_REMINTED, _item("unrelated-ordinary-work", "read the DD opening rule")])
    monkeypatch.setattr(dl, "_live_holders", lambda: [_FLOOR_JOB])

    text = dl.draw(now=NOW_EPOCH, path=tree["claims"])

    assert text and "unrelated-ordinary-work" in text.split("HELD-WORK CHECK")[0]
    assert "HELD-WORK CHECK" in text
    assert "longjob-pb4-floor-d-s123.service" in text and "noise_floor_20261001.json" in text
    assert "_bill_shock_base" in text
    taken = dl.held(tree["claims"])
    assert "unrelated-ordinary-work" in taken
    assert _REMINTED["id"] not in taken, "a refused item is never claimed, so never released"


def test_with_no_holder_the_same_item_is_offered(tree, monkeypatch):
    """The refusal can be NOT taken: the identical prose is drawn when nothing holds it."""
    tree["write"]([_REMINTED, _item("unrelated-ordinary-work")])
    monkeypatch.setattr(dl, "_live_holders", lambda: [])

    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"] == _REMINTED["id"]
    assert dl.LAST_HELD_SKIPS == []


def test_the_holders_own_handoff_is_offered_while_the_job_runs(tree, monkeypatch):
    """`promote-pb4-world-d-value-arms-and-land-the-swap` names the worktree and the job, and is
    MEANT to be drawn while the floor runs. Naming the holder is what tells a hand-off from a
    re-mint.

    MUTATION (must fire): drop the `names` skip in `held_by` -- the hand-off is refused.
    """
    handoff = _item("promote-pb4-world-d-value-arms-and-land-the-swap",
                    "The jobs are running from /home/rich/wt-pb4-land. pb4-floor-d-s123 will "
                    "probably still be running. Move _bill_shock_base in simulation/customer_events.py.")
    tree["write"]([handoff])
    monkeypatch.setattr(dl, "_live_holders", lambda: [_FLOOR_JOB])

    assert dl.next_item(now=NOW_EPOCH, path=tree["claims"])["id"] == handoff["id"]


def test_a_path_the_holder_holds_refuses_and_a_dotted_module_name_does_not():
    """The path leg, and the instruction-not-subject exclusion: `tools.surgical_land` in an item is
    how to land, not what to change."""
    holder = dict(_FLOOR_JOB, identifiers={"surgical_land"})
    by_path = dl.held_by(_item("x", "edit simulation/customer_events.py"), [holder])
    assert by_path and "simulation/customer_events.py" in by_path[1]
    assert dl.held_by(_item("y", "land it with python3 -m tools.surgical_land"), [holder]) is None


#: 2026-10-09's refused focus item, the clauses that name paths verbatim from DIRECTION.yaml at
#: bd189e491. Its work was in background/delivery_seat.py; it named the direction file only as the
#: thing that had failed to land, and /var/tmp/se-conc held a modified copy of that file.
_DIRECTION_RECORD_ITEM = _item(
    "the-seats-direction-record-reaches-origin",
    "The delivery seat's 17:23 record was committed as 167d583a4 in /var/tmp/se-direction-seat at "
    "17:44Z and is on no remote. Origin's docs/direction/DIRECTION.yaml is still the 14:20 record, "
    "with rows grafted in by 95c1193cb and b6860aaf1. (1) From the delivery-seat journal "
    "(2026-10-09 17:23-17:46Z) and the landing path in background/delivery_seat.py, establish why "
    "it never promoted.")

_SE_CONC = {"holder": "live worktree /var/tmp/se-conc", "artefact": "/var/tmp/se-conc",
            "names": {"/var/tmp/se-conc"}, "paths": {"docs/direction/DIRECTION.yaml"},
            "identifiers": set()}


def test_a_context_only_mention_is_drawn_and_a_path_it_asks_to_change_is_still_refused(
        tree, monkeypatch):
    """THE PARTITION, ONE CONTROL. The 2026-10-09 item names the held file as context and is drawn,
    with the holder named beside it; an item that asks to EDIT the same held file is refused.

    MUTATION (must fire): in `held_grade`, refuse on every shared path (`asked = set(shared_paths)`)
    -- the context-only item is refused again, which is the 21:28Z defect.
    MUTATION (must fire): `asked = set()` -- the justified refusal no longer fires.
    """
    editor = _item("rewrite-the-direction-record",
                   "Rewrite docs/direction/DIRECTION.yaml so its focus carries the new rows.")
    tree["write"]([editor, _DIRECTION_RECORD_ITEM])
    monkeypatch.setattr(dl, "_live_holders", lambda: [_SE_CONC])

    text = dl.draw(now=NOW_EPOCH, path=tree["claims"])

    assert [i["id"] for i, _h, _r in dl.LAST_HELD_SKIPS] == ["rewrite-the-direction-record"]
    assert "rewrite-the-direction-record" not in dl.held(tree["claims"])
    assert _DIRECTION_RECORD_ITEM["id"] in dl.held(tree["claims"])
    assert text and "CONTEXT ONLY, NOT REFUSED" in text and "/var/tmp/se-conc" in text


#: 2026-10-10's false hold: an idle agent worktree, its lease kept fresh, holding an UNTRACKED copy
#: of a path origin tracks, last written 2026-10-05.
_STRAY = {"holder": "live worktree /wt/agent-a5cc99fa24f34feed", "artefact": "/wt/agent-a5cc99",
          "names": {"/wt/agent-a5cc99fa24f34feed"},
          "paths": {"docs/market_research/debt_and_collections.md"}, "identifiers": set(),
          "copies": {"docs/market_research/debt_and_collections.md": {
              "untracked": True, "origin_tracks": True, "mtime": NOW_EPOCH - 5 * 86400}}}
#: A live holder mid-edit: a MODIFIED tracked copy written after the item was.
_EDITING = {"holder": "live worktree /wt/editing", "artefact": "/wt/editing",
            "names": {"/wt/editing"}, "paths": {"simulation/arrears_engine.py"},
            "identifiers": set(),
            "copies": {"simulation/arrears_engine.py": {
                "untracked": False, "origin_tracks": False, "mtime": NOW_EPOCH - 60}}}


def test_a_stale_sibling_copy_is_drawn_and_named_and_a_live_modified_copy_still_refuses(
        tree, monkeypatch):
    """THE PARTITION, ONE CONTROL: both branches of `_stale_copy` are reached in one walk.

    The stray untracked copy does not refuse its item, and the doorbell names it as a STALE copy;
    a live holder's modified tracked copy still refuses; a modified copy older than the item's own
    `written_at` is stale by age and does not.

    MUTATION (must fire): `_stale_copy` returns "" always (refuse-always) -- the 2026-10-10 item
    is refused again.
    MUTATION (must fire): `_stale_copy` returns a reason always (refuse-never) -- the live edit is
    drawn over its holder.
    """
    stray_item = _item("the-arrears-like-for-like-is-a-tracked-tool",
                       "Rewrite docs/market_research/debt_and_collections.md beside the tool.")
    live_item = _item("edit-the-arrears-engine", "Edit simulation/arrears_engine.py's dice.")
    tree["write"]([live_item, stray_item])
    monkeypatch.setattr(dl, "_live_holders", lambda: [_STRAY, _EDITING])

    text = dl.draw(now=NOW_EPOCH, path=tree["claims"])

    assert [i["id"] for i, _h, _r in dl.LAST_HELD_SKIPS] == ["edit-the-arrears-engine"]
    assert stray_item["id"] in dl.held(tree["claims"])
    assert text and "STALE copy of docs/market_research/debt_and_collections.md" in text
    assert "untracked copy of a path origin/main tracks" in text
    # The age leg: written an hour ago, the copy after it refuses and a copy a day old does not.
    later = dict(live_item, written_at=NOW_EPOCH - 3600)
    assert dl.held_by(later, [_EDITING]) is not None
    aged = dict(_EDITING, copies={"simulation/arrears_engine.py": dict(
        _EDITING["copies"]["simulation/arrears_engine.py"], mtime=NOW_EPOCH - 86400)})
    assert dl.held_by(later, [aged]) is None


#: 2026-10-10's third home-mover draw, the item's id verbatim; `/var/tmp/se-mover` held none of the
#: paths it named and changed none of its identifiers, but had CREATED the files below.
_MOVER_ITEM = _item("home-mover-retention-is-the-companys-decision-at-the-move-out-notice",
                    "Read docs/market_research/home_moves.md. Replace the flat home_move_won roll.")
#: A ledger big enough to pass `_VOCABULARY_FLOOR`, in which `move` and `notice` are rare.
_VOCABULARY = ({"move": 2, "notice": 1, "out": 3}, 400)


def _creating(path, mtime, untracked=True):
    return {"holder": "live worktree /wt/se-mover", "artefact": "/wt/se-mover",
            "names": {"/wt/se-mover"}, "paths": {path}, "identifiers": set(),
            "copies": {path: {"untracked": untracked, "origin_tracks": False, "mtime": mtime}}}


def test_a_holder_creating_files_named_for_the_item_refuses_it_and_an_idle_or_shared_one_does_not():
    """THE PARTITION, ONE CONTROL: the new-files leg refuses, and each of its three exclusions
    draws the same item.

    MUTATION (must fire): `_new_files_naming` returns [] -- the live build is drawn over (the
    2026-10-10 defect, three times).
    MUTATION (must fire): drop the `mtime < since` exclusion -- the idle holder refuses.
    MUTATION (must fire): drop the `_informative` exclusion -- the staging file refuses.
    """
    building = _creating("simulation/move_out_notice_feed.py", NOW_EPOCH - 600)
    hit = dl.held_by(_MOVER_ITEM, [building], now=NOW_EPOCH, vocabulary=_VOCABULARY)
    assert hit and "simulation/move_out_notice_feed.py" in hit[1] and "notice" in hit[1]

    idle = _creating("simulation/move_out_notice_feed.py",
                     NOW_EPOCH - dl.CLAIM_STALE_SECONDS - 60)
    staging = _creating("docs/staging/SEAT_NOTE_MOVE_OUT_NOTICE.md", NOW_EPOCH - 600)
    modified = _creating("simulation/move_out_notice_feed.py", NOW_EPOCH - 600, untracked=False)
    for holder in (idle, staging, modified):
        assert dl.held_by(_MOVER_ITEM, [holder], now=NOW_EPOCH, vocabulary=_VOCABULARY) is None


def test_the_draw_walks_past_the_item_a_holder_is_creating_files_for(tree, monkeypatch):
    """Wired into `next_item`, not only graded: the build's item is skipped with its holder named.

    The draw is asked a day back, because `NOW_EPOCH` IS the wall clock and a draw at it cannot
    tell its own `now` from `time.time()`.

    MUTATION (must fire): drop `now=now` from `_held`'s `held_grade` call -- against the wall clock
    the file written ten minutes before the draw is a day old, reads idle, and the item is drawn.
    """
    then = NOW_EPOCH - 86400
    tree["write"]([_MOVER_ITEM, _item("unrelated-ordinary-work")])
    monkeypatch.setattr(dl, "_live_holders", lambda: [
        _creating("simulation/move_out_notice_feed.py", then - 600)])
    monkeypatch.setattr(dl, "_ledger_vocabulary", lambda _p=None: _VOCABULARY)

    assert dl.next_item(now=then, path=tree["claims"])["id"] == "unrelated-ordinary-work"
    assert [i["id"] for i, _h, _r in dl.LAST_HELD_SKIPS] == [_MOVER_ITEM["id"]]


def test_a_held_work_refusal_reaches_the_seats_brief(tree, monkeypatch):
    """A refusal is written beside the draw ledger with its holder and contested path, read back
    for the stretch, and printed in the orientation prompt next to 'did the focus reach the draw'.

    MUTATION (must fire): drop `record_held_refusals` from `draw` -- the store stays empty.
    MUTATION (must fire): drop the `previous_focus_refused` block from `delivery_seat._prompt`.
    """
    from background import delivery_seat as ds

    editor = _item("rewrite-the-direction-record",
                   "Rewrite docs/direction/DIRECTION.yaml so its focus carries the new rows.")
    tree["write"]([editor])
    monkeypatch.setattr(dl, "_live_holders", lambda: [_SE_CONC])

    assert dl.draw(now=NOW_EPOCH, path=tree["claims"]) is None
    dl.draw(now=NOW_EPOCH + 60, path=tree["claims"])

    rows = dl.held_refusals_since(NOW_EPOCH - 1, path=tree["claims"])
    assert [r["id"] for r in rows] == ["rewrite-the-direction-record"]
    assert rows[0]["holder"] == "live worktree /var/tmp/se-conc" and rows[0]["times"] == 2
    assert "docs/direction/DIRECTION.yaml" in rows[0]["contested"]
    assert dl.held_refusals_since(NOW_EPOCH + 61, path=tree["claims"]) == []

    prompt_text = ds._prompt({"previous_focus_drawn": {"focus": [], "drawn": [], "window": "w"},
                              "previous_focus_refused": rows})
    assert "THE DRAW REFUSED THESE" in prompt_text
    assert "rewrite-the-direction-record -- live worktree /var/tmp/se-conc" in prompt_text


def test_a_running_jobs_worktree_diff_is_its_subject(tmp_path, monkeypatch):
    """The probe end to end over a real git worktree: a running unit whose artefact is written into
    a worktree holds the identifiers that worktree's diff changes, and a stale owner pid holds
    nothing.

    MUTATION (must fire): harvest identifiers from context instead of +/- lines, or drop the
    artefact-home join -- `_bill_shock_base` is no longer held.
    """
    from background import launch_liveness

    repo = tmp_path / "repo"
    repo.mkdir()
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    for args in (["init", "-q"], ["config", "core.hooksPath", "/dev/null"]):
        subprocess.run(["git", *args], cwd=repo, check=True, env=env)
    (repo / "events.py").write_text("def unrelated_context_name():\n    return 1\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True, env=env)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True, env=env)
    (repo / "events.py").write_text("def unrelated_context_name():\n    return _bill_shock_base()\n")
    (repo / ".se_worktree_owner").write_text("999999999\n")

    monkeypatch.setattr(launch_liveness, "live_units", lambda: ["longjob-floor.service"])
    monkeypatch.setattr(launch_liveness, "load", lambda path=None: [
        {"job": "floor", "unit": "longjob-floor", "artefact": str(repo / "out.json"), "claim": "live"}])
    real_git = dl._git
    monkeypatch.setattr(dl, "_git", lambda *a, cwd=None: (
        f"worktree {repo}\nHEAD 0\n" if a[:2] == ("worktree", "list") else real_git(*a, cwd=cwd)))

    holders = dl._live_holders()

    assert [h["holder"] for h in holders] == ["longjob-floor.service"], "a dead owner holds nothing"
    assert "_bill_shock_base" in holders[0]["identifiers"]
    assert "unrelated_context_name" not in holders[0]["identifiers"]
    assert "events.py" in holders[0]["paths"]


def test_retirement_reads_the_orientation_once_however_many_continuations_retired(monkeypatch):
    """`current_orientation()` re-reads and validates the direction record. Called per retired entry
    it made one draw 431s on 2026-10-08 (847 entries, 4,210 map parses). The entries do match, so the
    rare branch is reachable: all fifty retire under the one orientation read."""
    calls = []
    monkeypatch.setattr(dl, "current_orientation", lambda: calls.append(1) or "O1")
    monkeypatch.setattr(sc, "retired", lambda: [
        {"id": f"w{n}", "retired_at_orientation": "O1"} for n in range(50)])
    monkeypatch.setattr(sc, "superseded", lambda: [])
    assert dl._retired_ids() == {f"w{n}" for n in range(50)}
    assert len(calls) == 1



def _fit(points_per_session: float) -> dict:
    c = {"median": points_per_session, "low": points_per_session, "high": points_per_session}
    return {"classes": {"harness": c, "record": c}, "pooled_median": points_per_session,
            "sessions_per_step": {"median": 2.0, "low": 1.0, "high": 4.0}}


def test_a_landing_bound_to_a_drawn_item_is_written_beside_the_estimate_the_draw_wrote(repo, monkeypatch):
    """The director's 24 Oct "record its actual cost beside its estimate": the draw writes the
    estimate before any work is spent, the bind writes the landing, one ledger beside the store.
    MUTATION (must fire): drop either `cost.record` call."""
    from tools import work_cost_estimate as cost
    monkeypatch.setattr(cost, "load_fit", lambda path=None: _fit(1.0))
    landed_at = _land(repo, "background/thing.py")
    claims_mod.claim("focus-item", "doing the thing", paths=[], path=repo["claims"], now=landed_at - 60)
    dl._record_estimate({"id": "focus-item", "what": "fix tools/x.py"}, landed_at - 60, repo["claims"])
    assert dl.record_landing("focus-item", path=repo["claims"]) == ["background/thing.py"]
    rows = [json.loads(x) for x in dl._cost_ledger(repo["claims"]).read_text().splitlines()]
    assert [r["event"] for r in rows] == ["drawn", "landed"]
    assert rows[0]["estimate"] == {"class": "harness", "points": 2.0, "low": 1.0, "high": 4.0}
    assert rows[1]["id"] == "focus-item" and rows[1]["at"] == landed_at


def test_the_doorbell_flags_an_item_above_a_tenth_of_a_week_and_only_that_item(monkeypatch):
    """Both sides of the 10-point line are reachable: a guard that flags everything passes a test
    that only asks whether the big item is flagged."""
    from tools import work_cost_estimate as cost
    item = {"id": "x", "what": "rebuild tools/a.py", "why": "w"}
    monkeypatch.setattr(cost, "load_fit", lambda path=None: _fit(6.0))   # 12 points
    big = dl.doorbell(item)
    monkeypatch.setattr(cost, "load_fit", lambda path=None: _fit(4.0))   # 8 points
    small = dl.doorbell(item)
    assert big.startswith("COST FLAG") and "12 points" in big and "Split it" in big
    assert "COST FLAG" not in small

"""The interactive seat's next piece must reach a tick, and must not outlive the tree it read.

Director, 2026-08-31: the seat cannot self-advance (measured: `surgical_land` cannot commit from a
worktree, so an isolated seat has no sanctioned door), so the class of work moves into the ticks
instead. `background/seat_continuation.py` is the handoff; `delivery_lane.next_item` reads it ahead
of the periodic seat's focus list.

WHAT EACH LEG NAMES AS ITS OWN DEFECT:

* the handoff never reaches the draw — the continuation is written and the tick never sees it,
  which is the whole drag restated with more machinery;
* a STALE continuation is offered — reasoning about a tree that has moved, arriving with the
  authority of a decision and none of its context. C3's measurement was taken on 465 renewal
  decisions and a landing cut the book to 144: the numbers survived and described nothing;
* an INCOMPLETE handoff is stored — a tick handed a topic writes a confident restatement of it;
* the store breaking takes the DRAW down — `delivery_lane.draw` documents that a lane which can
  throw takes every other lane with it, so a handoff store must cost the seat its continuation and
  never the machine its tick;
* an expired item is swept SILENTLY — a continuation nobody took is the drag itself, and it has to
  be visible or this module hides the thing it was built to remove.
"""
from __future__ import annotations

import json
import time

import pytest

from background import delivery_lane, seat_continuation


@pytest.fixture
def store(tmp_path):
    return tmp_path / "continuation.json"


def _hand(store, work_id="next-piece", *, now=1_000_000.0, **over):
    fields = {
        "what": "union the two departure routes in measure_departure_level",
        "why": "the band control is green on a pre-C1b artefact",
        "done_means": "both routes in one reading on a declared denominator",
    }
    fields.update(over)
    return seat_continuation.hand_off(work_id, now=now, path=store, **fields)


def test_a_written_continuation_REACHES_the_draw_ahead_of_the_periodic_focus_list(
    store, monkeypatch, tmp_path
):
    """The whole point: a tick takes the seat's next piece without the director in the loop.

    MUTATION: remove the `seat_continuation.live()` loop from `delivery_lane.next_item` and this
    fires — the continuation is written, fresh, unclaimed, and never offered.
    """
    _hand(store, "the-next-piece")
    monkeypatch.setattr(seat_continuation, "STORE", store)
    # A periodic focus list that would otherwise win, so "ahead of" is what is being tested.
    monkeypatch.setattr(
        delivery_lane.direction_mod, "unreachable_focus",
        lambda *a, **k: [{"id": "older-periodic-item", "what": "something else", "why": "..."}],
    )
    item = delivery_lane.next_item(now=1_000_100.0, path=tmp_path / "claims.json")
    assert item is not None, "the seat's continuation never reached the draw"
    assert item["id"] == "the-next-piece", (
        f"the draw offered {item['id']!r} — the periodic re-derivation beat the live continuation, "
        "which is backwards: a continuation is minutes old and written with the whole context, a "
        "focus item is up to three hours old and re-derived from the tree"
    )


def test_a_STALE_continuation_is_NOT_offered(store, monkeypatch, tmp_path):
    """Reasoning about a tree that has moved must stop competing with fresher judgement.

    MUTATION: drop the cutoff from `live()` and this fires.
    """
    _hand(store, "written-long-ago", now=1_000_000.0)
    monkeypatch.setattr(seat_continuation, "STORE", store)
    monkeypatch.setattr(delivery_lane.direction_mod, "unreachable_focus", lambda *a, **k: [])

    later = 1_000_000.0 + seat_continuation.STALE_AFTER_SECONDS + 1
    assert seat_continuation.live(now=later, path=store) == []
    assert delivery_lane.next_item(now=later, path=tmp_path / "claims.json") is None, (
        "a continuation past its window was still handed to a tick"
    )
    assert [i["id"] for i in seat_continuation.expired(now=later, path=store)] == ["written-long-ago"]


def test_an_expired_continuation_is_REPORTED_and_not_silently_dropped(store):
    """A piece the seat judged worth doing and nothing took IS the drag. It must stay visible.

    MUTATION: make `expired()` return `[]`, or have `live()` delete what it filters, and this
    fires — the store would then look tidy in exactly the case that means it is not working.
    """
    _hand(store, "nobody-took-it", now=1_000_000.0)
    later = 1_000_000.0 + seat_continuation.STALE_AFTER_SECONDS + 1
    assert seat_continuation.expired(now=later, path=store), (
        "an expired continuation vanished instead of being reported"
    )
    assert json.loads(store.read_text()), "the record was deleted rather than aged out"


def test_an_INCOMPLETE_handoff_is_REFUSED_and_names_what_is_missing(store):
    """A tick handed a topic writes a restatement of it.

    MUTATION: drop the `missing` check from `hand_off` and this fires.
    """
    for empty in ("what", "why", "done_means"):
        with pytest.raises(ValueError) as exc:
            _hand(store, "incomplete", **{empty: "   "})
        assert empty in str(exc.value), "the refusal must name which field is missing"
    assert not store.exists() or json.loads(store.read_text()) == [], (
        "a refused handoff was stored anyway"
    )


def test_an_embargo_the_draw_CANNOT_READ_is_refused_at_hand_off_and_one_it_can_is_stored(store):
    """The draw fails open on an unreadable embargo, so the hand-off is the only place to catch it.

    MUTATION: drop the `unresolved_embargoes` check from `hand_off` and the brace glob is stored.
    """
    with pytest.raises(ValueError) as exc:
        _hand(store, "glob", what="DO NOT DRAW BEFORE /var/tmp/o/{A,B}_1.json ALL EXIST. Grade.")
    assert "{A,B}" in str(exc.value), "the refusal must quote the phrase it could not read"
    with pytest.raises(ValueError):
        _hand(store, "until", what="DO NOT DRAW until origin/main carries the landing of x. Grade.")
    with pytest.raises(ValueError):  # MUTATION: drop `_EMBARGO_TAIL` and this is stored
        _hand(store, "tail", what="DO NOT DRAW BEFORE /var/tmp/o/A_1.json EXISTS, "
                                  "and not before 2026-12-15T12:00Z. Grade.")
    for i, readable in enumerate((
        "DO NOT DRAW BEFORE /var/tmp/o/A_1.json EXISTS. DO NOT DRAW BEFORE /var/tmp/o/B_1.json EXISTS.",
        "DO NOT DRAW BEFORE 10:45 on 2026-09-18, then grade.",
        "the grammar is `DO NOT DRAW BEFORE <path> EXISTS` -- quoted, not given",
    )):
        _hand(store, f"ok-{i}", what=readable)
    stored = {e["id"] for e in json.loads(store.read_text())}
    assert stored == {"ok-0", "ok-1", "ok-2"}, f"a readable embargo was refused: {stored}"


def test_EVERY_FIELD_DECLARED_REQUIRED_IS_THE_ONE_THE_WRITER_DEMANDS(store):
    """`REQUIRED_FIELDS` and `hand_off`'s enforcement must not be able to disagree.

    THE DEFECT THIS NAMES: until 2026-09-22 the module DECLARED its required fields in a tuple that
    nothing read, and ENFORCED them from a second literal inside `hand_off`. Narrowing
    `REQUIRED_FIELDS` to `("id",)` and widening it with `note` each left all 113 tests in the
    delivery-lane family green -- the shared definition could be cut under three call sites and no
    leg anywhere could tell. That is the `_ITEM_PROSE_KEYS` shape (0b1898452, 14dc33969) in a
    sibling module.

    KEYED TO `hand_off`'s SIGNATURE AND NOT TO TODAY'S FOUR NAMES. The signature is the independent
    witness: a parameter with no default is a field the caller MUST supply, and the tuple is the
    module's statement of the same fact. Deriving the expectation from `REQUIRED_FIELDS` itself
    would be the constant vouching for its own value, which is the control that cannot fail.

    MUTATION: narrow `REQUIRED_FIELDS`, or restore the separate literal in `hand_off`, and the
    blank-field leg below fires; widen it with a name `hand_off` has no argument for and the
    happy-path leg fires, because an unsuppliable name reads as missing on every call.
    """
    import inspect

    #: `hand_off(work_id, ...)` writes the field as `id`; every other parameter keeps its name.
    as_field = {"work_id": "id"}
    demanded = [as_field.get(p.name, p.name)
                for p in inspect.signature(seat_continuation.hand_off).parameters.values()
                if p.kind is p.POSITIONAL_OR_KEYWORD and p.default is inspect.Parameter.empty]

    assert set(seat_continuation.REQUIRED_FIELDS) == set(demanded), (
        "the declared required fields and the fields `hand_off` demands have drifted apart: "
        f"declared {seat_continuation.REQUIRED_FIELDS}, signature demands {demanded}"
    )

    # THE HAPPY PATH IS A LEG AND NOT A SETUP LINE. A widening this function cannot supply makes
    # EVERY hand-off raise, and a file of refusal tests passes that mutation unanimously.
    assert _hand(store, "complete")["id"] == "complete", (
        "a hand-off supplying every declared field was refused"
    )

    for field in demanded:
        blank = "work_id" if field == "id" else field
        kwargs = {"work_id": "  "} if field == "id" else {blank: "   "}
        with pytest.raises(ValueError) as exc:
            if field == "id":
                seat_continuation.hand_off("   ", "w", "y", "d", now=1_000_000.0, path=store)
            else:
                _hand(store, "incomplete", **kwargs)
        assert field in str(exc.value), (
            f"`{field}` is declared required and blanking it was accepted, or the refusal did not "
            f"name it"
        )


def test_re_recording_the_same_id_REPLACES_it_rather_than_competing(store):
    """A session that refines what it is handing over must not leave two versions in the queue.

    MUTATION: append without filtering and this fires.
    """
    _hand(store, "same-id", what="first draft")
    _hand(store, "same-id", what="refined", now=1_000_500.0)
    items = json.loads(store.read_text())
    assert len(items) == 1
    assert items[0]["what"] == "refined"
    assert items[0]["written_at"] == 1_000_500.0, "the clock was not restamped on replacement"


def test_a_BROKEN_store_costs_the_seat_its_handoff_and_never_the_machine_its_tick(
    store, monkeypatch, tmp_path
):
    """`delivery_lane.draw` documents that a lane which can throw takes every other lane down.

    MUTATION: let `_load` raise on malformed JSON, or remove the `try/except` around the
    continuation loop in `next_item`, and this fires.
    """
    store.write_text("{ this is not json")
    monkeypatch.setattr(seat_continuation, "STORE", store)
    assert seat_continuation.live(path=store) == []

    monkeypatch.setattr(
        delivery_lane.direction_mod, "unreachable_focus",
        lambda *a, **k: [{"id": "periodic", "what": "w", "why": "y"}],
    )
    item = delivery_lane.next_item(now=1_000_100.0, path=tmp_path / "claims.json")
    assert item is not None and item["id"] == "periodic", (
        "an unreadable continuation store stopped the draw reaching the periodic focus list — "
        "the handoff must degrade to nothing, never to a broken lane"
    )


def test_a_CLAIMED_continuation_is_not_handed_out_twice(store, monkeypatch, tmp_path):
    """Two ticks on one piece is the duplication this whole lane exists to avoid.

    MUTATION: stop consulting `taken` before offering a continuation and this fires.
    """
    _hand(store, "claimed-already")
    monkeypatch.setattr(seat_continuation, "STORE", store)
    monkeypatch.setattr(delivery_lane.direction_mod, "unreachable_focus", lambda *a, **k: [])
    claims = tmp_path / "claims.json"

    first = delivery_lane.next_item(now=1_000_100.0, path=claims)
    assert first["id"] == "claimed-already"
    delivery_lane.claims_mod.claim("claimed-already", paths=[], path=claims, now=1_000_100.0)

    assert delivery_lane.next_item(now=1_000_200.0, path=claims) is None, (
        "the same continuation was offered to a second tick while the first still held it"
    )


# ── AN EXPIRY AFTER A DRAW IS THE MECHANISM WORKING (2026-08-31) ─────────────────────────────────
# The seat executor's first unattended turn took `union-the-departure-routes-and-declare-the-
# denominator`, did it, and landed b8e6ba32d on origin. Hours later `--list` printed that id under
# "written and never taken; that is the drag, visible". The one surface built to say whether the
# handoff works was reporting its only success as its defining failure.
#
# `delivery_lane.DRAW_LEDGER_FILE` had recorded `first_drawn_at` for that id the whole time. This is
# not new information; it is a join nobody had made.

def test_an_expiry_after_a_draw_is_reported_as_done(tmp_path, monkeypatch):
    """MUTATION: drop the `drawn_at` join from `expired()` and this fires."""
    import json as _json

    from background import delivery_lane
    from background import seat_continuation as sc

    store = tmp_path / "continuations.json"
    ledger = tmp_path / "draws.json"
    monkeypatch.setattr(sc, "STORE", store)
    monkeypatch.setattr(delivery_lane, "DRAW_LEDGER_FILE", ledger)

    old = time.time() - sc.STALE_AFTER_SECONDS - 60
    sc.hand_off("taken-and-done", what="w", why="y", done_means="d", now=old)
    sc.hand_off("nobody-came", what="w", why="y", done_means="d", now=old)
    ledger.write_text(_json.dumps({"taken-and-done": {"first_drawn_at": old + 300,
                                                      "last_drawn_at": old + 300}}))

    by_id = {i["id"]: i for i in sc.expired()}
    assert by_id["taken-and-done"]["drawn_at"], "a drawn handoff must not read as never taken"
    assert by_id["nobody-came"]["drawn_at"] is None, (
        "an undrawn handoff must still report the drag -- that is the whole point of the surface"
    )


def test_an_unreadable_draw_ledger_reports_the_drag_rather_than_hiding_it(tmp_path, monkeypatch):
    """FAIL TOWARD THE UNCOMFORTABLE ANSWER. If the ledger cannot be read, the honest report is
    'nothing took this', not 'something probably did' -- the second would let a broken ledger
    quietly certify a mechanism that had stopped working."""
    from background import delivery_lane
    from background import seat_continuation as sc

    monkeypatch.setattr(sc, "STORE", tmp_path / "continuations.json")
    monkeypatch.setattr(delivery_lane, "DRAW_LEDGER_FILE", tmp_path / "does-not-exist.json")

    old = time.time() - sc.STALE_AFTER_SECONDS - 60
    sc.hand_off("cannot-tell", what="w", why="y", done_means="d", now=old)
    assert sc.expired()[0]["drawn_at"] is None


def test_the_live_list_is_untouched_by_the_join(tmp_path, monkeypatch):
    """Blast radius: `live()` answers a different question and must not grow a draw column.

    A continuation inside its window is offerable whether or not a tick has already looked at it;
    folding draw state into `live()` would stop re-offering work a tick started and abandoned.
    """
    from background import seat_continuation as sc

    monkeypatch.setattr(sc, "STORE", tmp_path / "continuations.json")
    sc.hand_off("fresh", what="w", why="y", done_means="d")
    assert [i["id"] for i in sc.live()] == ["fresh"]
    assert "drawn_at" not in sc.live()[0]


# ── A REFINEMENT UNDER A NEW ID LEFT THE REFUTED VERSION WINNING (2026-09-03) ────────────────────
# `hand_off` promised that a session refining its handoff "does not leave two versions competing".
# The guard is keyed to the ID STRING, so it only fires when the refinement reuses the id.
#
# On 2026-09-03 the seat wrote `land-the-live-world-undecomposed-floor-leg` ("the file already
# exists at <path>, the only thing standing between this and done is a git add"). Its artefact was
# then deleted by `ensure_worktree`'s `git clean -qfd` and the measurement relaunched, so the seat
# wrote the correction as a NEW id, `pick-up-the-relaunched-undecomposed-floor-leg`. Both stayed
# live, `live()` returns oldest first, and the 16:23 tick was handed the REFUTED one --
# deterministically, not by luck. It spent its orientation proving the cited file did not exist.
#
# So supersession is DECLARED. Nothing infers subject overlap: an inferred supersession would bury
# a live instruction, which is worse than the defect it fixes.

def test_a_refinement_under_a_NEW_id_RETIRES_the_refuted_one_rather_than_LOSING_to_it(
    store, monkeypatch, tmp_path
):
    """The refuted entry must not be offered, and oldest-first means it does not merely tie.

    MUTATION: drop the `_superseded_ids` filter from `live()` and this fires — the refuted entry
    comes back and, being older, is returned FIRST and drawn by the tick.
    """
    _hand(store, "land-the-artefact", what="the file already exists; just git add it")
    _hand(store, "pick-up-the-relaunch", what="the artefact was deleted; the re-run is in flight",
          now=1_000_500.0, supersedes=["land-the-artefact"])

    ids = [i["id"] for i in seat_continuation.live(now=1_000_600.0, path=store)]
    assert "land-the-artefact" not in ids, (
        "the refuted instruction is still offerable; a tick will be told to git add a file that "
        "no longer exists"
    )
    assert ids == ["pick-up-the-relaunch"]

    # And the draw itself, because `live()` being right is not the property that matters.
    monkeypatch.setattr(seat_continuation, "STORE", store)
    monkeypatch.setattr(delivery_lane.direction_mod, "unreachable_focus", lambda *a, **k: [])
    item = delivery_lane.next_item(now=1_000_600.0, path=tmp_path / "claims.json")
    assert item is not None and item["id"] == "pick-up-the-relaunch", (
        f"the tick was handed {item and item['id']!r} — the correction must reach the draw, not "
        "the instruction it corrected"
    )


def test_a_retired_entrys_FOCUS_TWIN_is_not_offered_once_the_CORRECTION_is_CLAIMED(
    store, monkeypatch, tmp_path
):
    """The refuted instruction came back through the OTHER store, and a claim is what unmasks it.

    `seat_executor` promotes a continuation into `focus` at derivation, so a refuted entry exists
    TWICE: once in the continuation store, where `live()` retires it, and once in `focus`, which
    never learned about supersession. `next_item` walks `focus` exactly when the continuation loop
    declines — and it declines when the correction is CLAIMED, i.e. for precisely as long as the
    corrected work is actually being done.

    The leg above cannot see this: it stubs `unreachable_focus` to `[]`, deleting the store the
    twin lives in, and leaves the correction unclaimed so the first loop answers. Both conditions
    are inverted in production. Measured 2026-09-03 17:59 — with the relaunched floor run in
    flight, the tick was handed `land-the-live-world-undecomposed-floor-leg`, whose text instructs
    it to `git add` an artefact `git clean -qfd` had deleted at 15:35.

    MUTATION: drop `and item["id"] not in retired` from the `focus` loop in `next_item` and this
    fires, returning the refuted twin.
    """
    _hand(store, "land-the-artefact", what="the file already exists; just git add it")
    _hand(store, "pick-up-the-relaunch", what="the artefact was deleted; the re-run is in flight",
          now=1_000_500.0, supersedes=["land-the-artefact"])

    monkeypatch.setattr(seat_continuation, "STORE", store)
    # The twin, exactly as `seat_executor` promotes it -- same id, no idea it was refuted.
    monkeypatch.setattr(
        delivery_lane.direction_mod, "unreachable_focus",
        lambda *a, **k: [{"id": "land-the-artefact",
                          "what": "the file already exists; just git add it",
                          "why": "promoted into focus at derivation"}],
    )

    claims = tmp_path / "claims.json"
    # The correction is CLAIMED -- a seat is doing the corrected work right now. Claiming is an
    # explicit act (`draw` does it, `next_item` does not), so reading the item is not enough to
    # reach the `focus` loop: without this the first loop keeps answering and the twin stays
    # unreachable, which is how the leg above passes while production fails.
    first = delivery_lane.next_item(now=1_000_600.0, path=claims)
    assert first is not None and first["id"] == "pick-up-the-relaunch"
    delivery_lane.claims_mod.claim("pick-up-the-relaunch", paths=[], path=claims, now=1_000_600.0)

    item = delivery_lane.next_item(now=1_000_650.0, path=claims)
    assert item is None or item["id"] != "land-the-artefact", (
        f"the tick was handed {item and item['id']!r} — the refuted instruction returned through "
        "`focus` the moment its correction was claimed, so every tick taken while the corrected "
        "work is in flight is told to do the thing the seat already disproved"
    )


def test_a_RESTAMP_of_the_superseding_entry_does_not_RESURRECT_what_it_retired(store):
    """Refreshing an instruction's FACTS must not withdraw its JUDGEMENT.

    `_superseded_ids` promises "once superseded, always superseded", but it derives that from the
    entries PRESENT in the store — so it holds only while the declaring entry keeps declaring it.
    `hand_off` replaces by id, so a re-stamp that omits `supersedes` erases the retirement.

    OBSERVED LIVE, 2026-09-03 18:20, doing exactly this: re-stamping
    `pick-up-the-relaunched-undecomposed-floor-leg` to correct which service was running flipped the
    refuted `land-the-live-world-undecomposed-floor-leg` from RETIRED back to LIVE — minutes after
    `c9032443b` landed to stop that entry reaching a tick. Re-stamping is the ONE thing the id-keyed
    dedup exists to encourage, so the trap is on the sanctioned path.

    MUTATION: drop the `inherited` union from `hand_off` and this fires — the refuted entry is live
    again and, being older, is offered first.
    """
    _hand(store, "refuted", what="git add the file that already exists")
    _hand(store, "correction", what="the artefact was deleted; the re-run is in flight",
          now=1_000_500.0, supersedes=["refuted"])
    assert [i["id"] for i in seat_continuation.superseded(path=store)] == ["refuted"]

    # The re-stamp: same id, corrected facts, and NO --supersedes -- the natural way to do it.
    _hand(store, "correction", what="the re-run is launch 4, not launch 3", now=1_000_900.0)

    assert [i["id"] for i in seat_continuation.superseded(path=store)] == ["refuted"], (
        "re-stamping the correction erased the retirement it declared; the refuted instruction is "
        "offerable again because a session corrected a FACT in the entry that retired it"
    )
    ids = [i["id"] for i in seat_continuation.live(now=1_001_000.0, path=store)]
    assert ids == ["correction"], (
        f"live() offers {ids} — the resurrected instruction is older, so it is drawn FIRST"
    )


def test_a_RETIRED_entry_is_REPORTED_and_not_silently_filtered(store):
    """A record dropped from every surface is indistinguishable from a lost write.

    A superseded entry inside its window is in neither `live()` nor `expired()`. If it printed
    nowhere, this module would hide a retirement exactly as it once hid a success.

    MUTATION: make `superseded()` return `[]`, or drop its loop in `main()`, and this fires.
    """
    _hand(store, "refuted")
    _hand(store, "correction", now=1_000_500.0, supersedes=["refuted"])

    assert [i["id"] for i in seat_continuation.live(now=1_000_600.0, path=store)] == ["correction"]
    assert [i["id"] for i in seat_continuation.expired(now=1_000_600.0, path=store)] == []

    retired = seat_continuation.superseded(path=store)
    assert [i["id"] for i in retired] == ["refuted"], (
        "a retired continuation appears on no surface at all — a supersession now reads exactly "
        "like the store having lost a write"
    )
    assert retired[0]["superseded_by"] == ["correction"], (
        "the retirement does not name what retired it, so a reader cannot check the judgement"
    )


def test_an_EXPIRED_correction_does_not_RESURRECT_the_instruction_it_retired(store):
    """Supersession is a fact about the SUBJECT, not about the clock.

    The realistic path: `seat_executor` promotes focus items to continuations automatically, so a
    retired id can be RE-STAMPED fresh by a derivation that never knew it was refuted. If the
    retirement were keyed to the correction still being live, the refuted instruction would return
    the moment its correction aged out — and it would return as the OLDEST live entry, i.e. first.

    MUTATION: filter `_superseded_ids` to entries inside the window and this fires.
    """
    _hand(store, "correction", now=1_000_000.0, supersedes=["refuted"])
    # The auto-promoter re-derives the refuted item from the tree and stamps it fresh, hours later.
    _hand(store, "refuted", now=1_000_000.0 + 7 * 3600)
    now = 1_000_000.0 + 7 * 3600 + 60

    assert seat_continuation.live(now=now, path=store) == [], (
        "a refuted instruction came back to life because its correction aged out — the retirement "
        "must outlive the entry that recorded it"
    )
    assert [i["id"] for i in seat_continuation.expired(now=now, path=store)] == ["correction"], (
        "the correction should age out as an ordinary continuation; only the RETIRED entry is "
        "excluded from the drag report"
    )


def test_an_entry_naming_ITSELF_is_still_offered(store):
    """A self-reference must be ignored, not honoured.

    Otherwise a single mistyped id erases the seat's own judgement and `superseded()` reports the
    entry as retired by itself, which explains nothing to the reader.

    MUTATION: remove the `dead != item.get("id")` guard from `_superseded_ids` and this fires.
    """
    _hand(store, "only-item", supersedes=["only-item"])
    assert [i["id"] for i in seat_continuation.live(now=1_000_100.0, path=store)] == ["only-item"], (
        "an entry naming its own id deleted itself from the queue"
    )
    assert seat_continuation.superseded(path=store) == []


def test_a_handoff_with_no_supersedes_stores_NO_such_key(store):
    """Blast radius: the store is read by `delivery_lane` and printed to the director.

    MUTATION: always write `supersedes` and this fires — every historical entry grows an empty
    field and the diff on a live observability ledger stops being readable.
    """
    item = _hand(store, "plain")
    assert "supersedes" not in item
    assert "supersedes" not in json.loads(store.read_text())[0]


# ── FINISHING THE WORK DID NOT TAKE IT OUT OF THE OFFER (2026-09-05) ─────────────────────────
# Two stores hold one id: the claims store is what is IN HAND, this one is what is OFFERED, and
# `--release` discharged only the first. So a continuation whose work was finished and landed kept
# being handed out for the rest of its six-hour window. The claim was not the brake either --
# `next_item` hides an id only while a claim is alive, and a claim goes stale at 100 minutes
# against a 360-minute offer, so the sweep returned finished work straight to the pool.
#
# Measured on the occasion that produced this fix: the reconcile-watch continuation was written at
# 07:57:15Z, satisfied in full by 83beb429d + 0f64b3a7e (controls included, on origin/main), and
# handed to a fresh tick at 10:41Z, which spent its whole invocation re-deriving that.


def _released(work_id, store, claims):
    """Run the operator surface exactly as a tick does, returning (exit code, printed lines)."""
    import contextlib
    import io

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = delivery_lane.main(["--release", work_id])
    return code, buf.getvalue()


@pytest.mark.parametrize("in_offer,in_hand,expect_code,expect_retired", [
    (True, True, 0, True),      # the ordinary finish: both stores discharged
    (True, False, 0, True),     # THE DEFECT'S OWN CASE -- claim already swept, offer still standing
    (False, True, 0, False),    # a focus item that was never a continuation: unchanged behaviour
    (False, False, 1, False),   # neither store knows it -- the one reading that IS a refusal
])
def test_release_discharges_the_offer_and_the_claim_over_the_whole_partition(
    store, monkeypatch, tmp_path, in_offer, in_hand, expect_code, expect_retired
):
    """ONE CONTROL OVER THE PARTITION, and BOTH ANSWERS OCCUR: a discharge that retires NOTHING
    fails the two `in_offer` rows, and one that claims to retire EVERYTHING fails all four. A
    discharge that fires on everything passes every test of a discharge, which is this project's
    most-repeated control defect.

    The exit code is in the partition on purpose: row 2 is the shape a finished continuation
    actually arrives in, and reporting it as a refusal would train the next tick to ignore the one
    message that does mean "the lane cannot see your work".

    MUTATIONS RUN, with what each actually killed rather than what was expected of it:
      * `retired = False` (the call deleted) -> rows 1 and 2 red, rows 3 and 4 GREEN, which is the
        asymmetry that makes this a partition rather than four copies of one assertion;
      * `retired = True` (fires on everything) -> ALL FOUR red. Rows 3 and 4 go on the message and
        the exit code as designed; rows 1 and 2 go on the `next_item` assertion below, because
        claiming the retirement without performing it leaves the offer standing. The first draft of
        this docstring predicted two, and the extra two are the reason the property is asserted
        against the DRAW and not against the printed line.
    """
    # Origin evidence is its own rule (test_a_continuation_retires_only_with_its_work_on_origin).
    monkeypatch.setattr(delivery_lane, "focus_tombstone_refusal", lambda *a, **k: None)
    claims = tmp_path / "claims.json"
    monkeypatch.setattr(seat_continuation, "STORE", store)
    monkeypatch.setattr(delivery_lane, "CLAIMS_FILE", claims)
    if in_offer:
        _hand(store, "the-finished-piece")
    if in_hand:
        delivery_lane.claims_mod.claim("the-finished-piece", note="n", paths=[], path=claims)

    code, out = _released("the-finished-piece", store, claims)

    assert code == expect_code, f"exit {code} on offer={in_offer} hand={in_hand}: {out!r}"
    assert ("retired the continuation" in out) is expect_retired, out
    # THE LOAD-BEARING PROPERTY, asserted against the draw rather than the store: what the defect
    # cost was a tick, and a tick sees `next_item`, not a JSON file.
    monkeypatch.setattr(delivery_lane.direction_mod, "unreachable_focus", lambda *a, **k: [])
    offered = delivery_lane.next_item(now=1_000_100.0, path=claims)
    assert offered is None or offered.get("id") != "the-finished-piece", (
        "a finished item is still being offered to the next tick"
    )


def test_an_UNFINISHED_continuation_is_still_offered_after_a_sweep(store, monkeypatch, tmp_path):
    """THE OPPOSITE LEG, and the reason the wire is on `--release` and not on `--sweep`.

    Abandonment must NOT retire the offer: a tick that ran out of time returns its claim to the
    pool and the work has to stay drawable. If this ever goes green by the offer disappearing, the
    fix above has become a way to lose work rather than a way to stop re-offering finished work.

    MUTATION: wire `retire_continuation` into `--sweep` as well and this fires.
    """
    claims = tmp_path / "claims.json"
    monkeypatch.setattr(seat_continuation, "STORE", store)
    monkeypatch.setattr(delivery_lane, "CLAIMS_FILE", claims)
    monkeypatch.setattr(delivery_lane.direction_mod, "unreachable_focus", lambda *a, **k: [])
    # Handed at the REAL clock, because the sweep below reads the real one and `live()` would
    # otherwise drop this entry as six hours expired and "not offered" would again mean nothing.
    _hand(store, "the-abandoned-piece", now=time.time())
    # STALE BY CONSTRUCTION, or `--sweep` frees nothing and this test passes for the wrong reason:
    # a live claim hides the id from `next_item` via `taken`, so "not offered" would say nothing
    # about whether the offer was retired. Caught by writing the first draft without it.
    stale = time.time() - (delivery_lane.CLAIM_STALE_SECONDS + 600)
    delivery_lane.claims_mod.claim("the-abandoned-piece", note="n", paths=[], path=claims,
                                   now=stale)

    assert delivery_lane.main(["--sweep"]) == 0
    assert not delivery_lane.claims_mod.held(path=claims), "the sweep did not free the claim"

    offered = delivery_lane.next_item(path=claims)
    assert offered is not None and offered["id"] == "the-abandoned-piece", (
        "an abandoned continuation stopped being offered -- a sweep is not a finish"
    )


# A HANDOFF IS NOT DISCHARGED BEFORE ITS ARTEFACT EXISTS (2026-10-27). The live row's own words:
# the tick that launched the run released at 04:00Z and DONE.json arrived at 04:47Z, ungraded.
_GRADE_WHAT = ("Grade the fresh default-book run (job fresh-default-book-871f674a2, out {out}, "
               "~60 min from 2026-10-27 04:00Z): run the grader.")


def _grade_row(store, out):
    seat_continuation._save([{"id": "grade", "what": _GRADE_WHAT.format(out=out), "why": "w",
                              "done_means": "table appended", "written_at": 1.0}], store)


def test_a_continuation_RETIRES_when_its_artefact_exists_and_is_HELD_naming_it_when_not(
        store, tmp_path, monkeypatch):
    """The whole partition in one control: retirable when present, held on a missing path, held on
    a running job -- and the hold names what holds it. A hold that refused everything fails leg 1."""
    # Origin evidence is its own rule (test_a_continuation_retires_only_with_its_work_on_origin).
    monkeypatch.setattr(delivery_lane, "focus_tombstone_refusal", lambda *a, **k: None)
    out = tmp_path / "run" / "DONE.json"
    ended, running = (lambda job: False), (lambda job: True)

    _grade_row(store, out)
    assert seat_continuation.retire("grade", path=store, job_running=ended) is False
    reason = seat_continuation.held_reason("grade", path=store, job_running=ended)
    assert str(out) in reason and "does not exist" in reason
    assert json.loads(store.read_text())[0]["retire_held"]["reason"] == reason
    assert not seat_continuation.retired(store)

    out.parent.mkdir()
    out.write_text("{}")
    held_on_job = seat_continuation.held_reason("grade", path=store, job_running=running)
    assert "fresh-default-book-871f674a2" in held_on_job and str(out) not in held_on_job
    assert seat_continuation.retire("grade", path=store, job_running=running) is False

    assert seat_continuation.retire("grade", path=store, job_running=ended) is True
    assert [i["id"] for i in seat_continuation.retired(store)] == ["grade"]


def test_the_artefact_reader_takes_paths_and_jobs_and_not_patterns_or_prose():
    paths, jobs = seat_continuation.named_artefacts({
        "what": "read /var/tmp/a-b/DONE.json. Then the job is done; see https://x.org/y/z, "
                "docs/staging/x.md and /var/tmp/fresh-*/x, --job w2-36-seed1",
        "done_means": "",
    })
    assert paths == ["/var/tmp/a-b/DONE.json"]
    assert jobs == ["w2-36-seed1"]


def test_a_path_the_item_says_to_REMOVE_is_not_an_artefact_but_one_it_says_to_read_still_is():
    # Defect: an item asking for /var/tmp/x to be removed was held "until it exists". Both legs in
    # one assertion, so a reader that drops EVERY path (which passes the removal leg) reds here.
    paths, _ = seat_continuation.named_artefacts({
        "what": "Read /var/tmp/run-9/DONE.json. 204e1 is left in /var/tmp/se-seat. "
                "Then unlock and remove /var/tmp/se-seat as disposable.",
        "done_means": "",
    })
    assert paths == ["/var/tmp/run-9/DONE.json"]


def test_a_FAILURE_MARKER_named_as_the_other_branch_is_not_awaited_but_the_output_still_is():
    # Defect: a succeeded run's continuation was held forever on "if .../FAILED exists instead".
    # Both legs in one assertion, so a reader that drops every path reds here too.
    paths, _ = seat_continuation.named_artefacts({
        "what": "DO NOT DRAW BEFORE /var/tmp/r-1/ANNUAL_REPORT.md EXISTS. If /var/tmp/r-1/FAILED "
                "exists instead, read run.log and re-run.",
        "done_means": "",
    })
    assert paths == ["/var/tmp/r-1/ANNUAL_REPORT.md"]


def test_a_probe_that_cannot_answer_HOLDS_rather_than_retiring(store, tmp_path):
    out = tmp_path / "DONE.json"
    out.write_text("{}")
    _grade_row(store, out)

    def broken(job):
        raise OSError("no systemctl")
    assert "has not ended" in seat_continuation.held_reason("grade", path=store, job_running=broken)


def test_the_replay_counts_a_row_retired_BEFORE_its_artefact_was_written_and_not_one_after(
        store, tmp_path):
    out = tmp_path / "DONE.json"
    out.write_text("{}")
    written = out.stat().st_mtime
    rows = [{"id": i, "what": f"read {out}", "why": "w", "done_means": "d", "written_at": 1.0,
             "retired_at": at} for i, at in (("early", written - 60), ("after", written + 60))]
    rows.append({"id": "gone", "what": f"read {tmp_path}/never.json", "why": "w",
                 "done_means": "d", "written_at": 1.0, "retired_at": written})
    seat_continuation._save(rows, store)
    replay = seat_continuation.replay_retired(store)
    assert [r["id"] for r in replay["late"]] == ["early"]
    assert [r["id"] for r in replay["gone"]] == ["gone"]


def test_a_path_that_EXISTED_at_hand_off_does_not_hold_retirement_once_gone_but_an_output_still_does(
        tmp_path):
    # Defect: the N29 salvage item named its worktree as an input and asked for "the worktree" to be
    # removed a sentence later; once removed, the hold read "does not exist yet" for ever. Both legs
    # in one assertion, so dropping every missing path (which passes the input leg) reds here.
    store = tmp_path / "store.json"
    salvage = tmp_path / "salvage"
    salvage.mkdir()
    out = tmp_path / "run" / "DONE.json"
    seat_continuation.hand_off("x", f"Port the salvage at {salvage}, then read {out}. Remove the "
                               "worktree.", "w", "landed", path=store)
    salvage.rmdir()
    item = json.loads(store.read_text())[0]
    hold = seat_continuation.retirement_hold(item, job_running=lambda job: False)
    assert hold is not None and str(out) in hold and str(salvage) not in hold


def test_a_GUEST_OUTAGE_does_not_age_a_ripe_row_and_six_hours_of_uptime_still_expires_it(
    store, monkeypatch
):
    """7 Dec: two grades with their held files on disk expired, undrawn, while the guest was down.

    One row ripens 1 h before an 8 h outage. One hour after boot it has 2 h of uptime and must still
    be live. With the same outage, 6 h of uptime after ripening must still expire it, and with no
    outage at all it expires at its wall-clock window: the branch can still be taken.

    MUTATION: drop the `guest_down_spans` loop from `_running_age` and the first leg fires;
    subtract the outage twice and the second fires (both run 8 Dec).
    """
    t0 = 1_000_000.0
    _hand(store, "ripe-before-the-outage", now=t0)
    down = (t0 + 3600, t0 + 9 * 3600)
    monkeypatch.setattr(seat_continuation, "guest_down_spans", lambda: [down])
    after_boot = down[1] + 3600
    assert [i["id"] for i in seat_continuation.live(now=after_boot, path=store)] == [
        "ripe-before-the-outage"], "the outage hours aged the row out while nothing could draw it"
    six_hours_up = down[1] + seat_continuation.STALE_AFTER_SECONDS - 3600 + 1
    assert seat_continuation.live(now=six_hours_up, path=store) == [], (
        "six hours of uptime did not expire the row: the outage discount swallowed the expiry")
    monkeypatch.setattr(seat_continuation, "guest_down_spans", lambda: [])
    assert seat_continuation.live(now=after_boot, path=store) == [], (
        "with no outage the row survived 10 h of wall clock: expiry cannot fire")

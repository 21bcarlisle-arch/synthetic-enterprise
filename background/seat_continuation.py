"""The interactive seat's NEXT PIECE, written down so a tick can take it without the director.

Director, 2026-08-31 (console): *"CLAUDE.md line 47 says finishing a piece of work is where the
next one starts. This seat is built not to self-advance... Both are right and they contradict —
and since the heaviest work happens in this seat, the contradiction resolves onto me pressing
enter. That has been the biggest single drag on this project for a fortnight."*

WHAT THIS IS. One store, written by the interactive seat when it finishes a piece and knows what
comes next, and read by `background/delivery_lane.next_item` AHEAD of the periodic seat's focus
list. The tick does the work. Nothing here writes code, opens a socket or starts a process.

WHY THIS AND NOT A SELF-ADVANCING SEAT, AND THE ANSWER WAS MEASURED RATHER THAN ARGUED
--------------------------------------------------------------------------------------
The obvious resolution is to let the seat continue on its own in an isolated worktree, landing
through `tools/surgical_land` — every control preserved, and the shared working tree (which is
where all six of 2026-08-31's collisions actually happened) removed as a collision surface.

**That was tested before anything was built on it, and it does not work.** `surgical_land` cannot
land from a `git worktree` at all:

    [surgical-land] REFUSED: git read-tree <sha> failed rc=128:
    error: unable to normalize alternate object path: .../seat-wt/.git/objects
    fatal: failed to unpack tree object <sha>

A linked worktree's `.git` is a FILE pointing at the real gitdir, and the door builds its
would-be tree assuming a normal repo layout. So an isolated seat has no sanctioned way to commit —
and `--no-verify` is a wall, not a judgement call. A self-advancing seat would therefore have to
be a second writer **on the shared tree**, which is the exact configuration that caused the damage
the restriction exists to prevent. Filed as
`WORKER_FINDING_THE_SANCTIONED_COMMIT_DOOR_CANNOT_BE_USED_FROM_A_WORKTREE_2026-08-31.md`; when it
is fixed, the other answer becomes available and this module's reason for existing weakens.

SO THE WORK MOVES TO THE TICKS INSTEAD, WHICH TAKES NO NEW WRITER AT ALL
------------------------------------------------------------------------
The pipeline already exists end to end: the periodic seat writes `focus` into `DIRECTION.yaml`,
`delivery_lane.next_item` offers the first unclaimed one, and a worker tick does the code and
lands it. `delivery_lane` says so in its own words — *"It is NOT the delivery seat writing code…
what changed is that the TICKS, which have landed real work all day every day, can now be handed
the seat's judgement."*

**The gap is only that the INTERACTIVE seat's judgement never enters that pipeline.** The periodic
seat re-derives focus from the state of the tree every three hours; it does not inherit what the
session that just did four hours of work already knew. So the continuation dies at the turn
boundary and the director restarts it by hand. One store closes that, and it is the smallest thing
that does.

WHY NOT JUST WRITE `DIRECTION.yaml`
-----------------------------------
It is the periodic seat's write scope, and two writers on one file is the problem in miniature.
A separate store also keeps the PROVENANCE legible: an item here is a live continuation from a
session that held the whole context, and an item in `focus` is a periodic re-derivation from the
tree. A reader should be able to tell those apart, and after a merge nobody can.

CONTINUATIONS EXPIRE, AND THAT IS THE LOAD-BEARING PROPERTY
------------------------------------------------------------
A continuation is reasoning about a tree, and the tree moves. Measured the same day: C3's
measurement was taken on a book of 465 renewal decisions and a landing in between cut it to 144, a
different and SELECTED population — the numbers survived and described nothing. A stale
continuation is worse than no continuation, because it arrives with the authority of a decision and
none of its context. So an unclaimed item older than `STALE_AFTER_SECONDS` stops being offered, and
the expiry is not a tidy-up: it is the mechanism that stops a tick acting on reasoning whose
subject has moved.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Mapping

from background.episode_prior import (
    ABSENT,
    READABLE,
    UNREADABLE,
    preserve_unreadable,
    prior_unreadable,
)
from background.live_ledger_guard import guard_live_ledger_write

PROJECT_DIR = Path(__file__).resolve().parent.parent


def shared_tree_dir(project_dir: Path | None = None) -> Path:
    """The MAIN worktree, which is the only tree a tick ever reads.

    A HAND-OFF WRITTEN FROM AN ISOLATED WORKTREE WENT TO A STORE NOBODY READS (2026-09-04).
    `STORE` was `PROJECT_DIR / ...`, and `PROJECT_DIR` is this FILE's parent — so in a linked
    worktree it resolved to the worktree's own copy. The store is **untracked**, so it is not
    carried by a commit either: `--hand-off` there created a second file, in a tree that is
    deleted when the turn ends, and `delivery_lane.next_item` went on reading the shared one.

    MEASURED, not inferred: `/home/rich/synthetic-enterprise/docs/observability/
    .seat_continuation.json` — 14 KB, written the same day — while the executor worktree had **no
    such file at all**. The failure is silent in the worst possible way: `--hand-off` reports
    success, the JSON is valid, and the next piece of work simply never arrives. This is the exact
    continuity the mechanism was built to provide, and the seats that most need it (the isolated
    executor turns) are the only ones structurally unable to get it.

    RESOLVING BEATS TRACKING, which was the other option. Tracking the store would make every
    hand-off a committed file three lanes merge, and it would still not help: a worktree's commit
    is invisible to a tick until it lands AND the shared tree fast-forwards, which nothing does
    automatically. The store is runtime state; it should be written where its reader looks.

    FAIL-CLOSED TO TODAY'S BEHAVIOUR. Every uncertainty — a normal repo, an unreadable `.git`, a
    pointer that does not name a `.git` directory, a resolved tree that does not look like this
    project — returns `project_dir` unchanged, so the worst case is the behaviour that already
    exists rather than a hand-off written somewhere new and wrong.
    """
    base = project_dir or PROJECT_DIR
    dot_git = base / ".git"
    try:
        if not dot_git.is_file():
            return base                      # a normal checkout IS the shared tree
        pointer = dot_git.read_text(encoding="utf-8").strip()
    except OSError:
        return base
    if not pointer.startswith("gitdir:"):
        return base
    gitdir = Path(pointer.split(":", 1)[1].strip())
    # `.../<main tree>/.git/worktrees/<name>` -> `<main tree>`
    for parent in gitdir.parents:
        if parent.name == ".git":
            main = parent.parent
            return main if (main / "docs" / "observability").is_dir() else base
    return base


STORE = shared_tree_dir() / "docs" / "observability" / ".seat_continuation.json"

#: How long a written continuation stays offerable. Six hours: long enough to survive a session
#: ending and a couple of tick cycles, short enough that it cannot outlive the tree it reasoned
#: about. The periodic seat re-orients every three hours, so a continuation that is still unclaimed
#: after two of those cycles has been passed over twice and should stop competing with fresher
#: judgement rather than sit at the head of the queue forever.
STALE_AFTER_SECONDS = 6 * 3600

#: How long a FILE-HELD continuation (`DO NOT DRAW BEFORE /abs/path EXISTS`) waits for its file.
#: Until the file appears the row is live whatever its age; once it appears it gets the ordinary
#: `STALE_AFTER_SECONDS` from the file's mtime. ORIGIN, measured on this store 2026-11-24: of 55
#: file holds, 38 had their file on disk; the latest single-write file landed 28.0 h after its row
#: was written (`the-0-12-cut-replication-grade`), and the two later ones are not appearances (a
#: directory, and a status log rewritten every pass, 104 h and 233 h by mtime). 72 h is that 28 h
#: tail with room for one more overnight queue; past it the producer is presumed dead and
#: `expired()` says so by name rather than letting the hold stand for ever. A stated belief,
#: range 28-104 h on this evidence; re-measure if a real run's file ever lands later.
FILE_HOLD_LIMIT_SECONDS = 72 * 3600

#: A continuation must say what DONE means, because a focus item has no exit test — that is what
#: makes it direction rather than an atom (`delivery_lane` §"DONE IS DERIVED"). The seat holding
#: the context is the only one that can say it, and if it will not, the item is not ready to hand
#: over.
#:
#: UNTIL 2026-09-22 THIS TUPLE WAS READ BY NOTHING BUT ITS OWN ERROR MESSAGE. `hand_off` built a
#: second literal — `{"id": ..., "what": ..., "why": ..., "done_means": ...}` — and checked THAT,
#: and the test that proves the refusal works held a third copy of the same four names. Narrowing
#: this tuple to `("id",)` and widening it with `note` both left 113 tests green, because the
#: declaration and the enforcement were separate objects that happened to agree. `hand_off` now
#: reads it, so the two cannot drift apart silently; the leg that keys this to `hand_off`'s own
#: SIGNATURE rather than to today's four names is
#: `test_seat_continuation.py::test_EVERY_FIELD_DECLARED_REQUIRED_IS_THE_ONE_THE_WRITER_DEMANDS`.
REQUIRED_FIELDS = ("id", "what", "why", "done_means")


def _load(path: Path | None = None) -> list[dict]:
    """Every recorded continuation, newest last. Unreadable reads as EMPTY and says so.

    Fail-quiet is correct here and only here: this store's consumer is a draw, and
    `delivery_lane.draw` documents that a lane which can throw takes every other lane down with it.
    An unreadable continuation store must cost the seat its handoff, never the machine its tick.
    """
    return _load_with_verdict(path)[0]


def _load_with_verdict(path: Path | None = None) -> tuple[list[dict], str]:
    """The entries, and whether the store was ABSENT, READABLE or present-but-UNREADABLE.

    THE READER DEGRADING TO `[]` IS RIGHT AND IS NOT WHAT WAS WRONG (2026-09-04). What was wrong is
    that `[]` was the whole answer, so `hand_off` -- which is `_load()`, append, `_save()` -- could
    not tell "nothing was ever handed over" from "I could not read what was handed over", and
    wrote a one-entry store over the second. Measured against a prior holding two live entries:

        LIVE PRIOR (control)  -> _load=2 live=2  after hand_off: ['alpha', 'beta', 'gamma']
        missing file          -> _load=0 live=0  after hand_off: ['gamma']   (correct)
        corrupt / null        -> _load=0 live=0  after hand_off: ['gamma']   (two DESTROYED)
        [1, 2, 3]             -> AttributeError: 'int' object has no attribute 'get'

    THE LAST LINE IS THIS FILE'S OWN `isinstance` CHECK BEING TOO SHALLOW: a JSON list of
    non-mappings IS a list, so it passed, and `live()` then called `.get` on an int. A store is a
    list OF MAPPINGS or it is unreadable, and checking only the outer type is what let a shape the
    module cannot use through as if it were data.
    """
    store = path or STORE
    try:
        raw = json.loads(store.read_text())
    except FileNotFoundError:
        return [], ABSENT
    except (OSError, ValueError):
        return [], UNREADABLE
    if not isinstance(raw, list) or not all(isinstance(i, Mapping) for i in raw):
        return [], UNREADABLE
    return [dict(i) for i in raw], READABLE


def _save(items: list[dict], path: Path | None = None) -> None:
    # THE STORE IS A LIVE OBSERVABILITY RECORD, so a test process may not write the real one --
    # `background/live_ledger_guard` is the choke point and this is its 17th caller. A test that
    # genuinely exercises the write passes `path=tmp_path / "continuations.json"`, which every
    # test of this module already does.
    store = guard_live_ledger_write(path or STORE, writer="seat_continuation._save")
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps(items, indent=1) + "\n")


def _preserve_unreadable_store(path: Path | None = None) -> str | None:
    """Move an unreadable store aside so the next hand-off does not write over it. Where it went.

    Through `guard_live_ledger_write` for the same reason `_save` is: renaming the live store is a
    write to it, and a test process must not do that to the real one. Never overwrites an earlier
    preserved copy -- the FIRST loss is the one that still has the entries in it -- and it is
    best-effort, because a hand-off that cannot keep the old bytes is still better than no hand-off.
    """
    store = guard_live_ledger_write(path or STORE, writer="seat_continuation._preserve")
    return preserve_unreadable(store)


def _superseded_ids(items: list[dict]) -> set[str]:
    """Every id some other entry declares it replaces.

    ONCE SUPERSEDED, ALWAYS SUPERSEDED -- this does not ask whether the superseding entry is itself
    still live. Supersession is a fact about the SUBJECT ("that instruction was refuted"), not a
    fact about the clock, and keying it to the clock would resurrect a refuted instruction the
    moment its correction aged out. That is the "key a control to the property, not to today's
    answer" rule applied to this store.

    A self-reference is IGNORED rather than honoured: an entry naming its own id would otherwise
    erase itself and the seat's judgement would vanish with no record of why.
    """
    out: set[str] = set()
    for item in items:
        raw = item.get("supersedes") or ()
        if isinstance(raw, str):  # a single id written unwrapped, not a set of characters
            raw = [raw]
        for dead in raw:
            if dead and dead != item.get("id"):
                out.add(str(dead))
    return out


def _lane_work_in_hand() -> list[str]:
    """Delivery-lane items claimed right now, or `[]` if there are none or we cannot tell.

    IMPORTED LAZILY because `delivery_lane` imports THIS module at module level, and the pair
    would not load at all otherwise. The path is not rebuilt here on purpose: `delivery_lane`
    resolves its own store (and the shared-tree rule that goes with it), and a second copy of that
    path would drift the first time either moved.

    NEVER RAISES, AND EMPTY IS THE SAFE ANSWER. `[]` reads as "not self-issued", which can only
    SHORTEN a chain and leave the continuation source consulted first -- today's behaviour. The
    opposite error would credit a chain to a store it could not open and defer the seat's
    continuations behind focus for no reason.
    """
    try:
        from background import delivery_lane
        from background import seat_work_in_hand as claims_mod

        return sorted(str(k) for k in claims_mod._load(delivery_lane.claims_file()))
    except Exception:
        return []


def hand_off(
    work_id: str,
    what: str,
    why: str,
    done_means: str,
    *,
    supersedes: tuple[str, ...] | list[str] | str = (),
    lane: str | None = None,
    now: float | None = None,
    path: Path | None = None,
) -> dict:
    """Record the next piece, so the tick that runs after this session can take it.

    `lane` is optional and names a maturity-map lane. It is what `tick_mode`'s product-only reads
    first: an item that declares no lane is classified from the atoms and paths its prose names,
    and prose-only analysis names neither.

    REFUSES AN INCOMPLETE HANDOFF rather than storing a fragment. A continuation missing its
    `done_means` is a topic, and a tick handed a topic produces a confident restatement of it --
    the same failure `delivery_seat`'s skip rule exists to prevent one level up.

    Re-recording the same `work_id` REPLACES it and restamps the clock, so a session that refines
    what it is handing over does not leave two versions competing.

    THAT LAST SENTENCE WAS WRONG FOR AS LONG AS IT STOOD ALONE, AND IT COST A TICK (2026-09-03).
    The de-duplication is keyed to the ID STRING, so it only fires when the refinement reuses the
    id. A session that refines the SAME SUBJECT under a NEW id -- which is the natural thing to do
    when the new instruction is a different act, e.g. `land-the-...-floor-leg` superseded by
    `pick-up-the-relaunched-...-floor-leg` -- leaves exactly the two competing versions this
    promised to prevent. And `live()` returns them oldest first, so the REFUTED one is drawn first,
    deterministically. The 16:23 tick was handed an instruction to `git add` an artefact that
    `ensure_worktree` had deleted at 15:35 and whose re-run was already in flight; it spent its
    orientation establishing that, having been told the file "already exists".

    So the replacement is now DECLARED rather than inferred from the id: `supersedes` names the
    ids this entry retires. Nothing here guesses at subject overlap -- an inferred supersession
    would silently bury a live instruction, which is worse than the defect.

    AND A RE-STAMP INHERITS WHAT IT RETIRED, because the id-keyed replacement above is exactly what
    would otherwise erase it -- see the note at the union below.
    """
    # THE DECLARATION IS THE ENFORCEMENT, and it was not until 2026-09-22 -- see `REQUIRED_FIELDS`.
    # `fields` still names the parameters because only this function knows which argument carries
    # which field; what it no longer does is decide WHICH of them are required. A name declared and
    # not supplied reads as missing on every call rather than passing unchecked, which is the side
    # a widening should fail on.
    fields = {"id": work_id, "what": what, "why": why, "done_means": done_means}
    missing = [k for k in REQUIRED_FIELDS if not (fields.get(k) or "").strip()]
    if missing:
        raise ValueError(
            f"a continuation must carry {', '.join(REQUIRED_FIELDS)}; missing or empty: "
            f"{', '.join(missing)}. A tick handed a topic writes a restatement of it."
        )
    from background import delivery_lane  # lazily: delivery_lane imports this module

    unread = delivery_lane.unresolved_embargoes(" ".join(fields.values()))
    if unread:
        raise ValueError(
            f"the draw cannot read this embargo and would hand the item out at once: {unread[0]!r}. "
            "Write `DO NOT DRAW BEFORE HH:MM on YYYY-MM-DD` or `DO NOT DRAW BEFORE /abs/path "
            "EXISTS`, one phrase per path -- globs and braces are not paths. A condition on another "
            "item's landing has no grammar: hand this off FROM that landing instead."
        )
    if lane:
        known = _map_lanes()
        if known and lane not in known:
            raise ValueError(f"lane {lane!r} is not a lane on the maturity map ({', '.join(sorted(known))})")
        fields["lane"] = lane
    if isinstance(supersedes, str):
        supersedes = [supersedes]
    retires = [str(i) for i in supersedes if str(i).strip()]
    stamped = time.time() if now is None else now
    loaded, verdict = _load_with_verdict(path)
    if prior_unreadable(verdict):
        # THE WRITE IS WHERE ABSENT AND UNREADABLE STOP BEING THE SAME DECISION. `_load` is right
        # to hand a reader `[]` either way; what it must not do is let this function write that
        # `[]` back. Over nothing, one entry is the store. Over a store we could not parse, one
        # entry DESTROYS however many live continuations were in it -- and this is the only copy.
        # So the bytes are moved aside first and the handoff still records: the seat keeps its
        # hand-off, nothing is deleted, and where it went is on the entry.
        kept = _preserve_unreadable_store(path)
        if kept is not None:
            fields["prior_store_unreadable_kept_at"] = kept
    items = [i for i in loaded if i.get("id") != work_id]
    # A RE-STAMP INHERITS WHAT THE ENTRY IT REPLACES RETIRED (2026-09-03).
    # `_superseded_ids` says "once superseded, always superseded", but it derives that fact from the
    # entries PRESENT in the store, so it only holds while the declaring entry keeps declaring it.
    # Re-recording the same id drops the old entry, and a re-stamp that does not repeat
    # `--supersedes` therefore ERASES the retirement and RESURRECTS the refuted instruction.
    #
    # Observed live at 18:20, re-stamping `pick-up-the-relaunched-...` to correct which service was
    # running: the refuted `land-the-...` entry went from RETIRED straight back to LIVE, minutes
    # after a fix landed specifically to stop it being offered. Refreshing an instruction's FACTS is
    # not a withdrawal of its JUDGEMENT, so the union is the honest reading of the intent.
    #
    # A retirement is never REVOKED here. That is deliberate and matches `_superseded_ids`'s own
    # rule: if a superseded instruction becomes right again it is a NEW piece of work with a new
    # id, not a resurrection of the text a seat already disproved.
    inherited = [
        str(d) for i in loaded if i.get("id") == work_id
        for d in (
            [i["supersedes"]] if isinstance(i.get("supersedes"), str) else (i.get("supersedes") or ())
        )
    ]
    retires = [d for d in dict.fromkeys([*inherited, *retires]) if d != work_id]
    entry = {**fields, "written_at": stamped}
    # A PATH THAT EXISTED AT HAND-OFF IS AN INPUT, NOT THE ITEM'S OUTPUT (2026-11-12). The N29 salvage
    # item named /var/tmp/se-n29-walk as where the work sat and asked, a sentence later, for "the
    # worktree" to be removed; the work landed, the worktree went, and the hold read the absence as
    # "does not exist yet" forever. Recorded here because existence at write time is unrecoverable.
    present = [p for p in named_artefacts(entry)[0] if os.path.exists(p)]
    if present:
        entry["present_at_hand_off"] = present
    # WHO WROTE THIS, stamped at WRITE TIME because it cannot be recovered afterwards. A tick holds
    # a delivery-lane claim while it works; the interactive seat claims in a different store and
    # holds none. So "a delivery-lane item was in hand when this was written" IS the operational
    # test for a lane feeding itself, and `delivery_lane._self_issued_chain` reads nothing else.
    # Its previous, purely temporal, test could not tell a backlog from a batch -- see that
    # function for the six-draw run it counted as one.
    held = _lane_work_in_hand()
    if held:
        entry["written_while_holding"] = held
    if retires:
        entry["supersedes"] = retires
    # THE LANDING DOOR, ASKED AT THE THIRD AND LAST PLACE PROSE REACHES THE DRAW (2026-09-22).
    # `delivery_lane.path_note` closed the READER's half and `direction_path_check` (95035ad29) the
    # ORIENTATION's. This is the door a seat uses at the END of a turn, when it knows least about
    # what the next lane will have landed by the time the item is drawn -- measured on the live
    # record, two of the six reverts focus item 1 named were fixed by another lane between 07:40
    # and 08:10, which is exactly the window a hand-off lives in.
    #
    # STORED AS A STAMPED MEASUREMENT AND NOT AS A VERDICT. The draw grades the tree fresh; a
    # second opinion kept from hours earlier would rot into a stale literal beside a live one. What
    # these rows buy is the DIFFERENCE -- `direction_path_check.drift_note` is their only reader
    # and it reports what MOVED, which no reader of the tree alone can compute.
    #
    # NEVER REFUSES AND NEVER RAISES: `hand_off_reading` returns `{}` on an unanswerable tree, and
    # a hand-off that cannot be graded is still worth far more than no hand-off.
    try:
        from background import direction_path_check
        reading = direction_path_check.hand_off_reading(entry, now=stamped)
        if reading:
            entry["path_reading"] = reading
    except Exception:
        pass
    items.append(entry)
    _save(items, path)
    return items[-1]


def _file_hold(item: Mapping) -> tuple[list[str], float]:
    """(held paths still absent, when the hold was last satisfied or lifted -- 0.0 if never).

    Satisfied means every held file exists, dated by the newest mtime. Lifted means sim-runner
    declared the file will never come (`awaits_unwritten_run`), dated by that flag. Never raises.
    """
    try:
        from background import delivery_lane  # lazily: delivery_lane imports this module
        held = delivery_lane.held_paths(dict(item))
        absent = [p for p in held if not os.path.exists(p)]
        opened = 0.0
        if held and not absent:
            opened = max(os.path.getmtime(p) for p in held)
        dead = item.get("awaits_unwritten_run")
        if isinstance(dead, Mapping):
            opened = max(opened, float(dead.get("at") or 0.0))
        return absent, opened
    except Exception:
        return [], 0.0


def _window_opens(item: Mapping, now: float | None = None) -> float:
    """When this continuation's offer window starts: when it was written, or a later embargo.

    An item embargoed past its own six hours could never be drawn (2026-11-08): `read-the-monday-
    status-line-against-the-gate` was written at 23:53 Sat for the 04:00 Mon publish, had no stamp,
    and was drawn 28 hours early; with a stamp it would have expired 22 hours before it lifted.
    The window measures freshness of judgement, and judgement about Monday is fresh on Monday.

    A FILE HOLD HAD NO WINDOW OF ITS OWN (2026-11-24). `DO NOT DRAW BEFORE /path EXISTS` kept a
    row from being drawn but not from expiring, so `s12g-rankq-is-graded-when-it-ends` -- the
    reader of the thesis's live test -- fell off the queue six hours after it was written with its
    run still going. Now: while the file is absent the window is open NOW (live, held), up to
    `FILE_HOLD_LIMIT_SECONDS` after writing; once it appears the window opens at its mtime.
    """
    written = float(item.get("written_at") or 0.0)
    at = time.time() if now is None else now
    try:
        from background import delivery_lane  # lazily: delivery_lane imports this module
        until = delivery_lane.embargoed_until(dict(item), dated_only=True)
    except Exception:
        until = None
    opens = max(written, until or 0.0)
    absent, satisfied = _file_hold(item)
    if absent and _running_age(written, at) < FILE_HOLD_LIMIT_SECONDS:
        return max(opens, at)
    # An mtime is the LAST write, not the appearance: a held directory or a rewritten log keeps
    # moving it (`launch-the-retention-netting-pair-when-m7-exits`, held on /var/tmp/b11m7, read
    # 236 h old and "fresh"). So a satisfaction dated past the outer limit counts as at the limit.
    return max(opens, min(satisfied, written + FILE_HOLD_LIMIT_SECONDS))


def _running_age(since: float, at: float) -> float:
    """Seconds from `since` to `at` that the machine was RUNNING: tick mode `off` does not count.

    A PAUSE THE DIRECTOR ASKS FOR MUST NOT SILENTLY CANCEL THE WORK IT PAUSED (2026-11-30). Tick
    mode was `off` for 61 h from Fri 27 Nov; `s2-gasq-read-the-off-rerun-determinism` and
    `fix0-2021-anchor-land-with-its-own-capture` had their held files land 2 h into it, and their
    six hours ran out while nothing could draw them, so Monday's restart found the thesis
    comparison's readers gone with every input on disk. Freshness is a measure of how far the tree
    has moved under a judgement, and a paused tree does not move.

    A POWERED-OFF TREE DOES NOT MOVE EITHER (2026-12-07). The guest was down 13:31Z-21:56Z;
    `renewal-belief-p2-probe-pair-grade` and `s8-win-leg-pair-grade` had their held files on disk
    before it went down and expired during it, undrawn, and no brief named them. Outage spans come
    from `guest_down_spans` and are subtracted like the off spans, without counting twice the
    hours that were both.
    """
    from background import tick_mode
    off = tick_mode.off_seconds(since, at)
    down = both = 0.0
    for lo, hi in guest_down_spans():
        lo, hi = max(lo, since), min(hi, at)
        if hi > lo:
            down += hi - lo
            both += tick_mode.off_seconds(lo, hi)
    return (at - since) - off - down + both


_DOWN_CACHE: tuple[float, list[tuple[float, float]]] = (0.0, [])


def guest_down_spans() -> list[tuple[float, float]]:
    """[(last journal entry of boot k, first entry of boot k+1)], in epoch seconds.

    `journalctl --list-boots` is the record the machine already writes; on 7 Dec it bracketed the
    outage to the second (13:31:27Z / 21:56:34Z). A gap between boots is time nothing could draw.
    Never raises: no journal reads as no outage, which is the behaviour before this existed.
    Cached for a minute because `live()` asks once per row.
    """
    global _DOWN_CACHE
    now = time.time()
    if now - _DOWN_CACHE[0] < 60:
        return _DOWN_CACHE[1]
    spans: list[tuple[float, float]] = []
    try:
        import subprocess
        out = subprocess.run(["journalctl", "--list-boots", "-o", "json", "--no-pager"],
                             capture_output=True, text=True, timeout=10).stdout
        boots = sorted((b["first_entry"] / 1e6, b["last_entry"] / 1e6) for b in json.loads(out))
        spans = [(a[1], b[0]) for a, b in zip(boots, boots[1:]) if b[0] > a[1]]
    except Exception:
        spans = []
    _DOWN_CACHE = (now, spans)
    return spans


def _age(item: Mapping, at: float) -> float:
    """How long this row has been offerable, in running time (see `_running_age`)."""
    return _running_age(_window_opens(item, at), at)


def _at(now) -> float:
    if isinstance(now, Mapping):
        # 30 Nov: `expired(row)` and `live(row)` raised `dict - int` from inside the cutoff, which
        # read as a bug in `expiry_reason`. The row is `expiry_reason`'s argument, not these.
        raise TypeError("live()/expired() take a timestamp as `now`, not a row; "
                        "for one row's reason call expiry_reason(row)")
    return time.time() if now is None else float(now)


def expiry_reason(item: Mapping, now: float | None = None) -> str:
    """Why an expired row expired: a file hold that never fired, or its window simply closed."""
    absent, _ = _file_hold(item)
    if absent:
        return f"held on {absent[0]}, never appeared"
    return "window closed"


def live(now: float | None = None, path: Path | None = None) -> list[dict]:
    """Continuations still inside their window and not superseded, in the order they were written.

    Order is the seat's order for the same reason `delivery_lane.next_item` walks `focus` in
    order: the session that wrote them knew which mattered first, and re-sorting here would
    substitute this module's judgement for the seat's.

    A SUPERSEDED ENTRY IS NOT OFFERED, and that is the same property the expiry carries rather
    than a second one: an instruction whose subject has moved must stop competing with the
    judgement that moved it. Expiry catches the tree moving under a continuation; supersession
    catches the SEAT ITSELF refuting one. Both were needed -- see `hand_off` for the tick this
    cost. Because order is oldest-first, a refuted entry left in the store does not merely compete,
    it WINS.

    A RETIRED ENTRY IS NOT OFFERED EITHER, and that is a THIRD reason rather than a restatement of
    the other two. Expiry catches the tree moving under a continuation; supersession catches the
    seat refuting one; retirement catches the tick that DID IT saying so. Only the third can fire
    inside the window on an entry nobody has replaced, which is the commonest finished-continuation
    shape there is -- see `retire`.
    """
    at = _at(now)
    items = _load(path)
    dead = _superseded_ids(items)
    return [
        i for i in items
        if _age(i, at) <= STALE_AFTER_SECONDS
        and i.get("id") not in dead
        and not i.get("retired_at")
    ]


def expired(now: float | None = None, path: Path | None = None) -> list[dict]:
    """The ones that timed out. Reported, never silently dropped — and each says whether it was TAKEN.

    A continuation that expires UNTAKEN is the seat having judged something worth doing next and
    nothing having done it, which is exactly the drag this module exists to remove. One that expires
    after a tick drew it is the opposite: the mechanism worked and the record simply outlived the
    work.

    THIS TOLD ME THE WRONG ONE ON ITS FIRST REAL DAY (2026-08-31). The seat executor's first
    unattended turn took `union-the-departure-routes-and-declare-the-denominator`, did it, and
    landed `b8e6ba32d` on origin. Hours later `--list` printed that same id under
    *"written and never taken; that is the drag, visible"* — because nothing here had ever asked
    whether it was drawn. The one surface built to say whether the handoff works was reporting its
    only success as its defining failure.

    `delivery_lane` already knew. `DRAW_LEDGER_FILE` records `first_drawn_at` per id and has since
    it was built; nothing read it from this side. So this is not new information, it is a join
    nobody had made — the shape the end-to-end canon exists for.

    A SUPERSEDED ENTRY IS NOT REPORTED HERE, for that same reason one level on: it aged out because
    the seat had already replaced it, so printing it as "written and never taken" would report a
    correction as a drag. `superseded()` is where it goes instead.
    """
    at = _at(now)
    items = _load(path)
    dead = _superseded_ids(items)
    stale = [
        i for i in items
        if _age(i, at) > STALE_AFTER_SECONDS
        and i.get("id") not in dead
        and not i.get("retired_at")
    ]
    return [dict(i, drawn_at=_first_drawn(i.get("id")), expiry_reason=expiry_reason(i, at))
            for i in stale]


def superseded(path: Path | None = None) -> list[dict]:
    """The entries another continuation declares it replaced, each naming WHICH one replaced it.

    THIS EXISTS SO THE FILTER CANNOT BE SILENT. A superseded entry is dropped from `live()` and
    from `expired()`, and one that is superseded while still inside its window would otherwise
    appear in NEITHER -- a record vanishing from every surface that reports on it. This store's own
    history is the argument: the one surface built to say whether the handoff works spent a day
    reporting its only success as its defining failure, and that was a JOIN nobody had made rather
    than new information. A retired instruction is a fact about the seat's reasoning and it stays
    readable.
    """
    items = _load(path)
    by_id: dict[str, list[str]] = {}
    for item in items:
        raw = item.get("supersedes") or ()
        if isinstance(raw, str):
            raw = [raw]
        for dead in raw:
            if dead and dead != item.get("id"):
                by_id.setdefault(str(dead), []).append(str(item.get("id")))
    return [
        dict(i, superseded_by=by_id[str(i.get("id"))])
        for i in items if str(i.get("id")) in by_id
    ]


def undeclared_successors(work_id: str, now: float | None = None,
                          path: Path | None = None) -> list[dict]:
    """Live continuations written while `work_id` was in hand that do NOT declare they replace it.

    THE DEFECT, measured on this store on 2026-09-18 and costing a whole invocation plus very
    nearly sixteen CPU-hours. `re-run-the-noise-floor-over-the-09-18-book-...` was written at
    15:53. The tick that took it launched the twelve-seed floor as a detached systemd job at
    16:13, and at 16:41 handed the REMAINDER off as `publish-the-floor-at-18327d977-...`, with a
    correct `DO NOT DRAW BEFORE 2026-09-19 09:30` stamp on the successor. Two minutes later the
    draw handed out the PREDECESSOR, whose text still reads "Re-run the noise floor over the 09-18
    book NOW" -- an instruction to launch a second copy of the run that was already running, into
    the same output filename.

    NOTHING WAS BROKEN; THE DECLARATION WAS SIMPLY NEVER MADE. `hand_off(supersedes=...)` exists
    for exactly this and its own help text predicts the consequence of omitting it -- *"live()
    offers oldest first, so the refuted entry is drawn FIRST"*. The embargo went on the successor,
    which is the item that READS the artefact and is harmless early; the predecessor, which is the
    item that CREATES it and is the expensive one, carried no stamp and no retirement. Guarding the
    reader and leaving the writer drawable is the wrong way round.

    THE JOIN IS ALREADY IN THE STORE, which is why this is a reader and not a new field.
    `written_while_holding` is stamped at write time by `hand_off` and records the delivery-lane
    claims the authoring tick held. A successor that names `work_id` there was, by construction,
    written by the tick doing `work_id`. That is not proof it replaces it -- see below -- but it is
    the only evidence in the record that the two are one thread, and nothing had ever read it.

    THIS IS A NOTE'S EVIDENCE, NOT A REFUSAL'S, and the asymmetry is deliberate. A tick holding A
    may legitimately hand off B as genuinely NEW work while A remains worth doing, and that shape
    is indistinguishable here from a continuation. So this answers "was a successor written by the
    tick that held this, without saying it replaces it" and leaves "is it the same thread" to the
    reader who can see both texts. Auto-superseding on this evidence would withhold live work
    silently, which is the failure `embargoed_until` chose its own fail-open direction to avoid.

    NEVER RAISES is NOT claimed here and must not be: this is a pure read over `live()`, and its
    caller `delivery_lane.successor_note` is the layer that swallows. Burying an unreadable store
    twice would make the note's silence mean both "nothing to say" and "could not tell".
    """
    wanted = str(work_id)
    out = []
    for item in live(now=now, path=path):
        if str(item.get("id")) == wanted:
            continue
        held = item.get("written_while_holding") or ()
        if isinstance(held, str):
            held = [held]
        if wanted not in {str(h) for h in held}:
            continue
        declared = item.get("supersedes") or ()
        if isinstance(declared, str):
            declared = [declared]
        if wanted in {str(d) for d in declared}:
            continue
        out.append(item)
    return out


def _first_drawn(work_id) -> float | None:
    """When a tick first drew this id, or None. Never raises: an unreadable ledger reads as
    NOT DRAWN, which is the conservative direction -- it reports the drag rather than hiding it
    behind a file it could not open."""
    if not work_id:
        return None
    try:
        from background import delivery_lane

        raw = json.loads(delivery_lane.DRAW_LEDGER_FILE.read_text())
        entry = raw.get(work_id) or {}
        drawn = entry.get("first_drawn_at")
        return float(drawn) if drawn else None
    except Exception:  # noqa: BLE001 - the draw ledger must never cost a caller its answer
        return None


# WHAT A CONTINUATION NAMES AS ITS ARTEFACT. An absolute path is the shape a run's output takes in
# prose (`/var/tmp/<run>/DONE.json`); a repo-relative path is almost always source the work edits,
# and its existence says nothing about whether the work is done. A path followed by a glob or brace
# is a pattern, not a file, and is left alone rather than read as a missing one.
_ARTEFACT_PATH = re.compile(r"(?<![\w.~/:])(/(?:[\w.@+-]+/)+[\w.@+-]+)(?![\w.@+*?{\[/-])")
# Only where runs write. `/model/world` in prose is a site route, `/docs/...` a repo path with its
# root stripped; read as artefacts, each would hold its row until the six-hour expiry.
_ARTEFACT_ROOTS = ("/var/tmp/", "/tmp/", "/home/")
# `launch_long_job` names a job by `--job <name>` and prose says `job <name>`. Only a name carrying
# a hyphen or a digit is taken: "the job is" must not become a question to systemd about `is`.
_NAMED_JOB = re.compile(r"(?:--job|\bjob)[\s=:]+`?([A-Za-z0-9][\w.-]*[A-Za-z0-9])")
# A path the item tells the tick to REMOVE is the opposite of an artefact: its absence is the done
# state. `the-seats-direction-record-reaches-origin-again` said "unlock and remove
# /var/tmp/se-direction-seat", the tick removed it, and the release was held on that very path
# "not existing yet" -- a hold that could only clear by undoing the work. A removal verb earlier in
# the same sentence as any mention marks the path as a target to remove, and it is not read.
_REMOVAL_VERB = re.compile(r"\b(?:remove|delete|rm|prune|tear down|clean up)\b", re.I)


def _is_removal_target(text: str, path: str) -> bool:
    for m in re.finditer(re.escape(path), text):
        sentence_start = max(text.rfind(". ", 0, m.start()), text.rfind("\n", 0, m.start())) + 1
        if _REMOVAL_VERB.search(text, sentence_start, m.start()):
            return True
    return False


# A FAILURE MARKER IS THE OTHER BRANCH, NOT AN OUTPUT (2026-12-11). `ep1-expert-hour-rewalk-walk`
# named its report and, as the fallback, "if /var/tmp/ep1-rewalk-out/FAILED exists instead". The run
# succeeded, so FAILED can never appear, and the release was held on it with no way to clear. A run
# that ends writes its output OR its marker, so the marker is never awaited; a run still computing is
# held by its missing output and its named job.
_FAILURE_MARKER = re.compile(r"/FAILED(?:\.\w+)?$", re.I)


def named_artefacts(item: Mapping) -> tuple[list[str], list[str]]:
    """The absolute paths and `launch_long_job` job names a continuation's `what`/`done_means` name."""
    text = " ".join(str(item.get(k) or "") for k in ("what", "done_means"))
    paths = list(dict.fromkeys(m.rstrip(".") for m in _ARTEFACT_PATH.findall(text)
                               if m.startswith(_ARTEFACT_ROOTS)
                               and not _FAILURE_MARKER.search(m.rstrip("."))
                               and not _is_removal_target(text, m.rstrip("."))))
    jobs = list(dict.fromkeys(j for j in _NAMED_JOB.findall(text)
                              if re.search(r"[-\d]", j)))
    return paths, jobs


def _job_running(job: str) -> bool:
    """Whether systemd still holds `job`'s unit. UNKNOWN READS AS RUNNING -- `name_is_held`'s own
    direction, and the right one here: a wrong "ended" retires the grade of a run still computing."""
    from background import launch_long_job
    return launch_long_job.name_is_held(launch_long_job.unit_name(job))


def retirement_hold(item: Mapping, *, exists=os.path.exists, job_running=None) -> str | None:
    """Why `item` cannot be retired yet, naming the path or job, or None if nothing holds it.

    A HANDOFF IS NOT DISCHARGED BEFORE ITS ARTEFACT EXISTS (2026-10-27). `the-fresh-run-is-graded-
    by-the-blind-suite` named `/var/tmp/fresh-run-out-871f674a2/DONE.json` and the job
    `fresh-default-book-871f674a2` in its own text. The seat-executor tick that LAUNCHED the run
    released its claim at 04:00Z, the discharge retired the grade, and DONE.json was written at
    04:47Z with nothing left to read it -- the exit test lost about three hours. Releasing a claim
    is the tick's judgement that ITS work is finished; a continuation that waits on a run's output
    is not finished by the tick that started the run, and the store can see that without asking.
    """
    job_running = job_running or _job_running
    paths, jobs = named_artefacts(item)
    inputs = set(item.get("present_at_hand_off") or ())
    missing = [p for p in paths if p not in inputs and not exists(p)]
    live_jobs = []
    for job in jobs:
        try:
            if job_running(job):
                live_jobs.append(job)
        except Exception:  # noqa: BLE001 -- a probe that cannot answer holds, it does not pass
            live_jobs.append(job)
    if not missing and not live_jobs:
        return None
    parts = []
    if missing:
        parts.append(f"the artefact it names does not exist yet: {', '.join(missing)}")
    if live_jobs:
        parts.append(f"the launch_long_job job it names has not ended: {', '.join(live_jobs)}")
    return "; ".join(parts)


def origin_refusal(item: Mapping, items: list[dict], *, origin_evidence=None) -> str | None:
    """Why `item` may not retire on the releasing tick's word, or None when origin holds its work.

    A RELEASE IS A BELIEF; ORIGIN IS THE FACT (N16, 2026-11). A tick ran `--release` after its
    `surgical_land` died, nothing reached origin/main, and the continuation retired anyway -- so the
    N15/N16 rows sat stranded on the shared tree through the outage with no offer left to redraw
    them. Three instances in two stretches. `delivery_lane.focus_tombstone_refusal` already asks the
    right question of focus rows (a commit ON ORIGIN that binds the id, or a premise recorded
    spent), so this asks it of continuations too rather than keeping a second definition.

    THE OTHER WAY OUT is a successor that holds the rest: an entry whose `supersedes` names this id
    (`_superseded_ids`). Its work is then carried on, so retiring the predecessor loses nothing.
    """
    if str(item.get("id")) in _superseded_ids(items):
        return None
    if origin_evidence is None:
        from background import delivery_lane  # lazy: delivery_lane imports this module
        origin_evidence = delivery_lane.focus_tombstone_refusal
    try:
        reason = origin_evidence(str(item.get("id")))
    except Exception as exc:  # noqa: BLE001 -- a probe that cannot answer holds, it does not pass
        reason = f"origin could not be asked ({exc})"
    if not reason:
        return None
    return (f"origin/main holds no commit that binds it and no successor declares it replaces it: "
            f"{reason}; or hand the rest off with --supersedes {item.get('id')}")


def held_reason(work_id: str, path: Path | None = None, **probes) -> str | None:
    """Why the LIVE (unretired) continuation `work_id` cannot retire, or None if nothing holds it."""
    origin_evidence = probes.pop("origin_evidence", None)
    items = _load(path)
    for item in items:
        if item.get("id") == work_id and not item.get("retired_at"):
            return (retirement_hold(item, **probes)
                    or origin_refusal(item, items, origin_evidence=origin_evidence))
    return None


def flag_waiters_on_unwritten_run(out_path: str | os.PathLike, reason: str, *,
                                  path: Path | None = None, now: float | None = None) -> list[str]:
    """Mark every live row embargoed on `out_path` as waiting on a run that ended without writing
    it. Returns the ids flagged; never raises (the caller is sim-runner's failure branch).

    A GRADE HELD ON A DEAD FILE WAITS FOR EVER (2026-11-22, twice in one day). `d48-grade-the-
    first-book-built-with-the-blend-at-0-5` said `DO NOT DRAW BEFORE …/run_output_35316f9395_…json
    EXISTS`; the book died at extract_report_data on the roster KeyError and the row would have sat
    unoffered until its window closed. The producer is the only thing that knows the file will never
    come, so it says so here: the flag lifts the path embargo (`delivery_lane.awaited_paths`) and
    the row's `what` is prefixed with the death, so the next draw re-arms it on the next book.
    Matched by file NAME: a run_output name carries its sha and second, so it is unique.
    """
    try:
        from background import delivery_lane  # lazy: delivery_lane imports this module
        name = os.path.basename(os.fspath(out_path))
        items = _load(path)
        dead = _superseded_ids(items)
        stamp = time.time() if now is None else now
        flagged = []
        for item in items:
            if item.get("retired_at") or item.get("id") in dead or item.get("awaits_unwritten_run"):
                continue
            hits = [p for p in delivery_lane.awaited_paths(item) if os.path.basename(p) == name]
            if not hits:
                continue
            item["awaits_unwritten_run"] = {"at": stamp, "path": hits[0], "reason": reason}
            item["what"] = (f"THE RUN THIS WAITS ON ENDED WITHOUT WRITING {name} ({reason}); it "
                            f"never will. Re-arm this row on the next book before anything else. "
                            + str(item.get("what") or ""))
            flagged.append(str(item.get("id")))
        if flagged:
            _save(items, path)
        return flagged
    except Exception:  # noqa: BLE001 -- a run's failure branch must not die on its bookkeeping
        return []


def replay_retired(path: Path | None = None, *, mtime=os.path.getmtime,
                   isfile=os.path.isfile) -> dict:
    """The retired rows `retirement_hold` would have held when they were retired, by evidence grade.

    Nothing recorded what existed at a past `retired_at`, so the replay reads mtimes and says how
    good each reading is. `late`: a FILE the row names exists now and was last written after the
    retirement, or the named job's `/var/tmp/longjob-<slug>.log` was -- a file rewritten later
    reads as late too, so this is an upper bound. `gone`: a named path is absent now, so whether it
    existed then cannot be told. A directory's mtime moves with its contents and is not read.
    """
    from background import launch_long_job
    late, gone = [], []
    for item in _load(path):
        at = item.get("retired_at")
        if not at or item.get("focus_row_tombstone"):
            continue
        paths, jobs = named_artefacts(item)
        logs = [f"/var/tmp/{launch_long_job.unit_name(j)}.log" for j in jobs]
        try:
            written_after = [p for p in dict.fromkeys([*paths, *logs]) if isfile(p) and mtime(p) > float(at)]
        except OSError:
            written_after = []
        absent = [p for p in paths if not os.path.exists(p)]
        if written_after:
            late.append({"id": item.get("id"), "retired_at": at, "written_after": written_after})
        elif absent:
            gone.append({"id": item.get("id"), "retired_at": at, "absent_now": absent})
    return {"late": late, "gone": gone}


def retire(work_id: str, *, orientation: str | None = None, now: float | None = None,
           path: Path | None = None, premise_spent: Mapping | None = None, **probes) -> bool:
    """Mark a continuation FINISHED so it stops being offered, and remember WHICH ORIENTATION.

    A MARK RATHER THAN A DELETION, AND THE ORIENTATION IS THE WHOLE POINT (2026-09-06).
    `delivery_lane.retire_continuation` used `drop`, which removes the entry -- and removing it is
    what let the machine put it straight back. `seat_executor._promote_to_handoff` re-derives the
    seat's focus list every time it stands down and promotes any row NOT currently live here, so a
    dropped entry is simply absent and gets re-promoted minutes later with a fresh `written_at`.

    MEASURED ON THIS TURN'S OWN DOORBELL. `seat-focus-is-outranked-by-a-lane-that-hands-off-to-
    itself` was promoted at 09:06:25, drawn at 09:19:28, delivered by `9210d8153` at 09:49:03,
    released -- and re-promoted at 10:06 and handed to the NEXT tick at 10:19:20 with the prose
    unchanged, which still opened *"another lane holds `background/delivery_lane.py` dirty with
    111 uncommitted lines"* about a file that had been clean and committed for twenty minutes. The
    re-stamp also restarts the six-hour window, so the expiry that exists to stop a continuation
    outliving the tree it reasoned about cannot fire on a re-promoted one either: the clock is
    reset every hour on prose nobody has re-read.

    KEYED TO THE PROPERTY, NOT TO A CLOCK. The retirement is spent when the seat NEXT ORIENTS and
    still names the id -- which is exactly what `seat_executor.AUTO_PROMOTION_DONE_MEANS` already
    promises the reader ("done is when the seat's next orientation stops naming it") and what the
    machine never implemented. So what is stored is the `oriented_at` the retirement was made
    under, and `delivery_lane.hand_off_focus` refuses a re-promotion only while the record still
    carries that same stamp. A timer here would have to guess how long a seat takes to re-orient;
    this asks the seat.

    AN ORIENTATION WE COULD NOT READ IS RECORDED AS NONE, and `hand_off_focus` then allows the
    promotion -- today's behaviour. Fail-open is right for this one and only because of what the
    two errors cost: allowing costs one repeated offer, which is the defect we already have and can
    see; refusing on an unreadable direction file would silently starve the promotion route the
    director named as the biggest single drag on the project.

    RE-RETIRING IS A NO-OP returning False, so the FIRST retirement -- the one whose orientation
    describes when the work was actually finished -- is never overwritten by a later release.

    A ROW WHOSE ARTEFACT IS ABSENT IS HELD, NOT RETIRED, and returns False -- see
    `retirement_hold`. The hold is written onto the row (`retire_held`) so the refusal is on disk
    with its reason, and `held_reason` lets a caller print it. So is a row whose work origin/main
    does not hold -- see `origin_refusal`.

    `premise_spent` IS THE ONE THING THAT PASSES BOTH HOLDS, because it answers both questions
    already: `delivery_lane.note_premise_spent` only records one after git says the spender is an
    ancestor of origin/main (origin's question), and its claim is that nothing was left to
    deliver -- so an artefact the prose names is some OTHER item's output, not this one's
    (`the-box-runs-the-skip-pair-before-another-book`, 2026-11-18: held on the skip pair's control
    files, which the separate grading item reads, and offered for its whole window after the
    ledger had recorded it spent by c18067646). The disposition is written on the row.
    """
    origin_evidence = probes.pop("origin_evidence", None)
    items = _load(path)
    hit = False
    held = False
    stamp = time.time() if now is None else now
    for item in items:
        if item.get("id") == work_id and not item.get("retired_at"):
            hold = None if premise_spent else (
                retirement_hold(item, **probes)
                or origin_refusal(item, items, origin_evidence=origin_evidence))
            if hold:
                item["retire_held"] = {"at": stamp, "reason": hold}
                held = True
                continue
            item["retired_at"] = stamp
            if orientation:
                item["retired_at_orientation"] = str(orientation)
            if premise_spent:
                item["retired_by_premise_spent"] = dict(premise_spent)
            hit = True
    # A SPENT PREMISE WITH NO ENTRY TO MARK still retires the id (2026-12-12). `_focus` reads
    # DIRECTION.yaml directly, so a focus row can be drawn and spent without ever being promoted;
    # marking nothing left the next stand-down free to promote it. Still False: no continuation ran.
    if premise_spent and not hit and not any(i.get("id") == work_id for i in items):
        items.append({**_tombstone(work_id, "a focus row whose premise was recorded spent; a "
                                            "tombstone, not a continuation that ran",
                                   orientation, now),
                      "retired_by_premise_spent": dict(premise_spent)})
        held = True
    if hit or held:
        _save(items, path)
    return hit


def retire_focus_row(work_id: str, *, orientation: str | None = None,
                     now: float | None = None, path: Path | None = None) -> bool:
    """Record that a FOCUS ROW nobody handed over was finished. True if a tombstone was written.

    THE HALF OF THE DISCHARGE THAT DID NOT EXIST, and `delivery_lane._retired_ids` names the hole
    in its own docstring: "a focus id that was never handed over carries none, and `--release` on
    one of those still leaves it offerable". It then says the live population is covered because
    "every id that reaches Lane 0 through the promoter has an entry". THAT SECOND SENTENCE IS
    FALSE, and it is false of the WHOLE live population rather than an edge of it — measured
    2026-09-15 against `direction.unreachable_focus`, all FOUR currently-offerable focus rows have
    no entry in this store, because `delivery_lane._focus` reads `DIRECTION.yaml` DIRECTLY and the
    promoter is not the only route to a draw. So `--release` retired nothing for any of them.

    WHAT IT COST, measured on the item that produced this function. `the-blind-envelope-the-reader-
    gets-is-the-one-the-arms-were-re-run-for` was delivered by `5421e028e`, released, and redrawn
    ~45 minutes later; that tick re-derived the work as already done, filed a result saying so,
    released again — and it was redrawn a THIRD time ~25 minutes after that, carrying the same
    pre-land measurement frozen as a present-tense fact. Two full invocations spent establishing
    that a landed thing had landed. The drawn item's own closing paragraph predicts this failure
    and prescribes `--release` as the cure; the lane could not actually execute that cure.

    A TOMBSTONE SAYS WHAT IT IS, which is why this is a second function and not a widening of
    `retire`. `retire`'s subject is a continuation ENTRY and it must keep returning False when
    there is none — `retire_continuation`'s contract is "whether a live continuation was retired",
    and a version that answered True for an id no continuation ever held would report work it did
    not do. That is the objection `_retired_ids` raises against exactly this repair, and it is an
    objection to the NAMING, not to the mechanism: the fix is a record that says "a focus row was
    finished under this orientation", carrying `focus_row_tombstone` so no reader can mistake it
    for a handed-over continuation that ran.

    IT CAN NEVER BECOME OFFERABLE, and by two independent legs rather than one. `retired_at` is
    set, which `live()` and `expired()` both exclude on; and `written_at` is 0.0, which fails
    `live()`'s window test on its own. One leg would do — the second is here because a tombstone
    that leaked back into `live()` would hand a finished instruction out as fresh work, which is
    the precise defect this repair exists to end, and it would do it through the store built to
    stop it.

    KEYED TO THE ORIENTATION, exactly as `retire` is, so the finish is spent when the seat next
    orients and still names the row. A tombstone is not a veto over the director's focus list: if
    he still wants it after re-orienting, it comes straight back.

    RE-RETIRING IS A NO-OP returning False, for `retire`'s reason — the FIRST finish is the one
    whose orientation describes when the work was actually done.
    """
    items = _load(path)
    for item in items:
        if item.get("id") == work_id and item.get("retired_at"):
            return False
    items.append(_tombstone(work_id, "a DIRECTION.yaml focus row finished by the tick that drew "
                                     "it; this is a tombstone, not a continuation that was handed "
                                     "over and run", orientation, now))
    _save(items, path)
    return True


def _tombstone(work_id: str, what: str, orientation: str | None, now: float | None) -> dict:
    """A retirement with no continuation behind it. Never offerable: `retired_at` set, `written_at` 0."""
    return {
        "id": work_id,
        "what": what,
        "focus_row_tombstone": True,
        "written_at": 0.0,
        "retired_at": time.time() if now is None else now,
        **({"retired_at_orientation": str(orientation)} if orientation else {}),
    }


def retirement_is_focus_row_tombstone(work_id: str, path: Path | None = None) -> bool:
    """Whether `work_id`'s retirement is a FOCUS-ROW TOMBSTONE rather than a finished continuation.

    So the discharge can say which of the two it did. `_retired_ids`' objection to tombstones is
    that one must not report "retired the continuation" about an id no continuation ever held, and
    the answer is a caller that can tell them apart -- read off the record rather than re-derived
    beside it, because two places deciding what a discharge did is how the message and the store
    drift.

    False when the id is not retired at all, which is the direction that keeps the plainer sentence
    as the default: an unreadable or missing record reports the continuation wording, which is what
    every caller printed before tombstones existed.
    """
    for item in _load(path):
        if item.get("id") == work_id and item.get("retired_at"):
            return bool(item.get("focus_row_tombstone"))
    return False


def retired(path: Path | None = None) -> list[dict]:
    """The entries a tick declared finished. Reported for the reason `superseded()` is.

    A retired entry is in neither `live()` nor `expired()`, and this module's own history is the
    argument for why that must not be silent: the one surface built to say whether the handoff
    works spent a day reporting its only success as its defining failure. A finish is the good
    outcome and it should be the one the operator surface says most plainly.
    """
    return [dict(i) for i in _load(path) if i.get("retired_at")]


def retirement_orientation(work_id: str, path: Path | None = None) -> str | None:
    """The `oriented_at` this id was retired under, or None if it is not retired (or was retired
    before the orientation could be read). None means "do not refuse" to every caller -- see
    `retire` on why fail-open is the right direction for this one specifically."""
    for item in _load(path):
        if item.get("id") == work_id and item.get("retired_at"):
            stamp = item.get("retired_at_orientation")
            return str(stamp) if stamp else None
    return None


def drop(work_id: str, path: Path | None = None, *, orientation: str | None = None,
         now: float | None = None) -> bool:
    """Remove one unfinished continuation and leave a retirement in its place. Whether one was there.

    A DELETION IS THE ONE STATE THE STAND-DOWN READS AS "NOT YET HANDED OVER" (2026-12-12).
    `ep5-is-the-arm-gain-a-dropped-premium` was spent, held on release by a DO NOT DRAW BEFORE file
    (46a013727), removed with `--drop`, re-promoted from the same focus row by the next stand-down
    and drawn a third time (c0a13ff83). So the removed entry is replaced by a tombstone keyed to the
    orientation in force -- read from the shared tree when the caller passes none -- which
    `hand_off_focus` and `_retired_ids` both honour until the seat orients again. A session that
    means to re-issue the id still can: `hand_off` replaces every entry of the id, tombstone too.

    An entry that is already retired is kept as it is: its orientation dates the real finish.
    """
    items = _load(path)
    kept = [i for i in items if i.get("id") != work_id or i.get("retired_at")]
    if len(kept) == len(items):
        return False
    if not any(i.get("id") == work_id for i in kept):
        if orientation is None:
            try:
                from background import delivery_lane  # lazy: delivery_lane imports this module
                orientation = delivery_lane.current_orientation()
            except Exception:  # noqa: BLE001 -- unreadable reads as None, today's fail-open
                orientation = None
        kept.append(_tombstone(work_id, "dropped by hand (--drop); kept as a retirement so the "
                                        "stand-down cannot re-promote it under this orientation",
                               orientation, now))
    _save(kept, path)
    return True


def _map_lanes() -> set:
    """The lanes on the live map, or an empty set when the map cannot be read (the lane is then
    stored unchecked rather than the hand-off lost)."""
    try:
        from tools import maturity_map_store
        return {a.get("lane") for a in maturity_map_store.load_live_atoms()
                if isinstance(a, dict) and a.get("lane")}
    except Exception:
        return set()


def main(argv=None) -> int:  # pragma: no cover - operator surface
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hand-off", nargs=4, metavar=("ID", "WHAT", "WHY", "DONE_MEANS"),
                    help="record the next piece for a tick to take")
    ap.add_argument("--list", action="store_true", help="print live and expired continuations")
    ap.add_argument("--drop", metavar="ID", help="remove one continuation")
    ap.add_argument("--supersedes", nargs="*", default=[], metavar="ID",
                    help="ids this handoff RETIRES. Use this whenever the new instruction refutes "
                         "an earlier one under a different id -- the id-equality replacement in "
                         "--hand-off cannot see that, and live() offers oldest first, so the "
                         "refuted entry is drawn FIRST.")
    ap.add_argument("--lane", default=None, metavar="LANE",
                    help="the maturity-map lane this work is on; tick_mode product-only reads it")
    args = ap.parse_args(argv)

    if args.hand_off:
        try:
            item = hand_off(*args.hand_off, supersedes=args.supersedes, lane=args.lane)
        except ValueError as exc:
            print(f"REFUSED: {exc}", file=sys.stderr)
            return 2
        print(f"handed off {item['id']}")
        if item.get("supersedes"):
            print(f"  retires {', '.join(item['supersedes'])}")
        # PRINTED TO THE SEAT THAT IS STILL HERE. This is the only moment the prose can still be
        # corrected for free: the seat has the context, the tree is in front of it, and a re-stamp
        # under the same id replaces the entry. Once the turn ends nobody can do it but the tick
        # that has to spend its orientation working out what was meant.
        from background import direction_path_check
        print(direction_path_check.hand_off_note(item, now=item.get("written_at")))
        return 0
    if args.drop:
        print("dropped; a retirement under the current orientation stays in its place"
              if drop(args.drop) else "not found (or already retired, which already holds it)")
        return 0

    for item in live():
        age = (time.time() - float(item["written_at"])) / 3600.0
        print(f"  LIVE     {item['id']}  ({age:.1f}h old)\n           {item['what'][:110]}")
    for item in retired():
        # NOT SILENT, same reason as the block below and one more besides: this is the store's only
        # record that a tick ever FINISHED anything, and the orientation on it is what says when
        # the entry becomes promotable again.
        under = item.get("retired_at_orientation") or "an orientation that could not be read"
        print(f"  FINISHED {item['id']}  — retired by the tick that did it, under {under}; "
              "not offered again until the seat re-orients and still names it")
    for item in superseded():
        # NOT SILENT. This entry is in neither live() nor expired(); if it printed nowhere, a
        # retired instruction would simply disappear and nobody could tell a supersession from a
        # store that had lost a write.
        print(f"  RETIRED  {item['id']}  — superseded by "
              f"{', '.join(item['superseded_by'])}; not offered")
    for item in expired():
        # TWO OUTCOMES, NOT ONE. An expiry after a draw is the mechanism working; an expiry with
        # no draw is the drag. Printing both as the second turned this module's only success into
        # its defining failure on the day it first worked.
        if item.get("drawn_at"):
            age = (time.time() - float(item["drawn_at"])) / 3600.0
            print(f"  DONE     {item['id']}  — drawn by a tick {age:.1f}h ago and aged out; "
                  "the handoff worked")
        else:
            print(f"  EXPIRED  {item['id']}  — written and never taken ({item['expiry_reason']}); "
                  "that is the drag, visible")
    return 0


if __name__ == "__main__":  # pragma: no cover
    from background._seat import refuse_if_foreign  # seat guard, FIRST act

    refuse_if_foreign("seat_continuation")
    raise SystemExit(main())

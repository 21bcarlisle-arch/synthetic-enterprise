"""The seam above `episode_monotonic`: ABSENT and PRESENT-BUT-UNREADABLE are opposite facts.

`background/episode_monotonic.py` argues the distinction at length and turns on it in code -- a
prior that is not a Mapping is *present and unreadable*, data the guard cannot know, so it degrades;
`None` is *absent*, nothing came off disk, so nothing can be an echo. On 2026-09-04 that door was
fixed twice by two lanes and was still half a fix after both, because `prev=None` had been grouped
with a non-Mapping prior above the loops.

THIS MODULE EXISTS BECAUSE THE SAME CONFLATION WAS ONE LEVEL UP, IN EVERY CARRIER, AND THERE IT WAS
NOT HALF A FIX BUT A WHOLE ONE MISSING. Measured across the whole partition of prior states, five of
the eight paths the self-clearing-alarm census calls `real` answered a corrupt or truncated state
file exactly as they answered no state file at all:

    sim_runner.record_run_outcome(ok=False)      missing file -> streak=1 outage=0.00h
                                                 truncated    -> streak=1 outage=0.00h
                                                 OPEN EPISODE -> streak=8 outage=10.00h
    background_worker._check_zero_progress       missing file -> cycles=1
                                                 truncated    -> cycles=1
                                                 OPEN EPISODE -> cycles=9
    ntfy_utils.record_delivery_outcome(False)    missing file -> failures=1 deaf_for=0.00h
                                                 truncated    -> failures=1 deaf_for=0.00h
                                                 OPEN EPISODE -> failures=6

A ten-hour open episode collapsing to a fresh one because its own state file could not be read is
the 2026-08-09 shape verbatim -- the failure silencing its own alarm -- and it is the shape the
whole census was built to enumerate. `sim_runner`'s guard comment names "a truncated read" as
precisely what its `guard_episode` call protects against. Measured, it does not and cannot: the
loader had already flattened the truncated read to an absent prior one level above the guard, so
the guard's argued degrade door is not reachable from that call site at all. A branch that is
mutation-proved and unreachable in production is R15's own subject.

AND FOUR MEMBERS OF THE PARTITION DID NOT REACH A GUARD AT ALL, THEY RAISED. `json.loads` accepts
`null` and `[1, 2, 3]`, so both sail straight through an `except (json.JSONDecodeError, OSError)`
and out of a loader annotated `-> dict`. The next line is `state.get(...)`:

    supervisor._record_atom_draw_and_check_stall   json null -> AttributeError
    background_worker._check_zero_progress         json null -> AttributeError
    ntfy_utils.record_delivery_outcome             json null -> AttributeError

Those run on the supervisor's tick, the run-marker sweep, and EVERY ntfy send -- including the send
that carries the failure notification. The alarm's own writer crashed on the state it keeps its
alarm in.

WHAT THIS MODULE DOES, AND THE ONE THING IT DELIBERATELY DOES NOT. It classifies, once, and hands
the caller both halves: a mapping it can index without crashing, and the verdict on where that
mapping came from. It does NOT choose an escalation. What a given alarm should DO about a lost
episode memory is a per-control judgement -- the same judgement PW4 refused to make by reflex when
it chose close conditions one at a time -- and guessing it here would produce five controls that
escalate for a reason nobody picked. What the caller MUST NOT do is what all five did: record a
fresh episode, silently, on evidence it never had.

The verdicts are the partition, and they are exhaustive by construction (`classify_prior` returns
one of exactly these three for every input, which is what `test_episode_prior_partition.py` pins):

    ABSENT      -- no file on disk. Nothing was ever recorded; a new episode genuinely starts here.
    READABLE    -- a mapping came off disk. Today's behaviour, unchanged.
    UNREADABLE  -- the file EXISTS and its contents cannot be trusted: empty, unparseable, or
                   parsed to something that is not a mapping (`null` and `[1, 2, 3]` are both in
                   here -- they parse, which is exactly why they escaped every except-clause).

Pure classification plus one file read, and no imports from any module it serves: the census audits
those, and `episode_monotonic` states the same independence for the same reason.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

__all__ = ["ABSENT", "READABLE", "UNREADABLE", "PRIOR_VERDICTS",
           "classify_prior", "load_episode_prior", "prior_unreadable",
           "classify_list_prior", "load_list_prior", "screen_list_value",
           "preserve_unreadable"]

ABSENT = "absent"
READABLE = "readable"
UNREADABLE = "unreadable"

#: Exhaustive. A fourth verdict added without a partition row is the silent narrowing this whole
#: sweep is about, so the control asserts the instrument covers exactly this set.
PRIOR_VERDICTS = (ABSENT, READABLE, UNREADABLE)


def classify_prior(raw: str | None) -> tuple[dict[str, Any], str]:
    """Classify the raw bytes of a state file. `raw is None` means NO FILE EXISTS.

    Returns `(state, verdict)`. `state` is always a plain dict, so a caller that ignores the
    verdict gets today's behaviour rather than an AttributeError three lines later -- the crash
    half of this fix is in that sentence. It is `{}` for both ABSENT and UNREADABLE **and the two
    are still told apart by the verdict**, which is the whole point: laundering them into one
    return value is how the distinction was lost the first time.

    Why an EMPTY file is unreadable and not absent: a zero-length file is what a truncated or
    interrupted write leaves behind, and the file existing is the evidence that something was
    there to truncate.
    """
    if raw is None:
        return {}, ABSENT
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return {}, UNREADABLE
    if not isinstance(parsed, Mapping):
        # `null` and `[1, 2, 3]` land here. They PARSE -- which is why an except-clause never saw
        # them -- and a `-> dict` annotation is not enforcement.
        return {}, UNREADABLE
    return dict(parsed), READABLE


def load_episode_prior(path: Path | str) -> tuple[dict[str, Any], str]:
    """`classify_prior` over a path. An existing file that cannot be READ is UNREADABLE, not absent.

    The `exists()`/`read_text()` split is deliberate and is the only place the two OSError readings
    are separable: a missing file raises the same `FileNotFoundError` as a vanished one, and
    collapsing them is the conflation this module is named after. A file that disappears between
    the two calls is reported ABSENT, which is what it now is.
    """
    p = Path(path)
    try:
        if not p.exists():
            return {}, ABSENT
    except OSError:
        return {}, UNREADABLE       # cannot even stat it: present for all we can tell
    try:
        return classify_prior(p.read_text())
    except FileNotFoundError:
        return {}, ABSENT           # raced away between exists() and read: absent now
    except OSError:
        return {}, UNREADABLE       # permissions, I/O error, a directory: present, unreadable


def classify_list_prior(raw: str | None, item_type: type = str) -> tuple[list[Any], str]:
    """`classify_prior` for a state file whose record is a JSON ARRAY, not an object.

    THE SAME PARTITION, THE SAME THREE VERDICTS, AND A FOURTH WAY IN. A mapping-shaped loader
    screens with `isinstance(parsed, Mapping)`; a list-shaped one that screens only
    `isinstance(parsed, list)` still admits a list whose ITEMS are wrong, and that is not a
    theoretical member -- `["id1", 2]` is the shape that made `ntfy_utils.was_sent_by_us` answer
    True off a record already known to be corrupt, and the shape that made
    `staging_watcher.load_seen` return `{1, 2, 3}` and resume from it. So the item type is
    screened too, and a list that is PARTLY right is UNREADABLE, not READABLE-with-some-junk:
    a record we cannot fully account for cannot answer "was this one in it".

    Added 2026-09-04 for the three list-shaped carriers the census had only asked about
    one at a time: `.staging_watcher_seen.json`, `.sent_ntfy_ids.json`, and any successor.
    `[]` is READABLE and empty -- an empty record is a fact, unlike an empty FILE.
    """
    if raw is None:
        return [], ABSENT
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return [], UNREADABLE
    screened = screen_list_value(parsed, item_type)
    if screened is None:
        return [], UNREADABLE
    return screened, READABLE


def screen_list_value(value: Any, item_type: type = str) -> list[Any] | None:
    """`classify_list_prior`'s SHAPE screen over an already-parsed value. `None` means unreadable.

    Split out of that function 2026-09-05, unchanged, for the first carrier whose record is a list
    NESTED INSIDE a mapping: `.reconcile_watch_state.json` is `{"drift": [...], "at": ...}`, so it
    goes through `load_episode_prior` for the file and then still owes its `drift` field the item
    screen a top-level list gets for free. The alternative there was `isinstance(drift, list)`
    written out a second time -- and the bool exclusion below is exactly the kind of repair such a
    copy silently declines to carry.
    """
    if not isinstance(value, list):
        return None
    # `isinstance(True, int)` is True, so a bool would pass an `item_type=int` screen. Every
    # caller here wants str, but the exclusion is written once rather than left as a trap.
    if not all(isinstance(i, item_type) and not isinstance(i, bool) for i in value):
        return None
    return list(value)


def load_list_prior(path: Path | str, item_type: type = str) -> tuple[list[Any], str]:
    """`classify_list_prior` over a path, with `load_episode_prior`'s exact OSError readings.

    Deliberately a sibling rather than a flag on `load_episode_prior`: the two return different
    empty values (`{}` vs `[]`) and a caller that got the wrong one would find out at the next
    index, not here.
    """
    p = Path(path)
    try:
        if not p.exists():
            return [], ABSENT
    except OSError:
        return [], UNREADABLE
    try:
        return classify_list_prior(p.read_text(), item_type)
    except FileNotFoundError:
        return [], ABSENT
    except OSError:
        return [], UNREADABLE


def prior_unreadable(verdict: str) -> bool:
    """Named rather than inlined as `== UNREADABLE`, so every carrier asks the question one way and
    a grep for the question finds all of them."""
    return verdict == UNREADABLE


#: How many preserved copies of one state file we will keep before giving up on the next loss.
#: Bounded because the alternative is an unbounded litter of sidecars beside a live state file;
#: 10 is enough that a repeating corruption is obvious in a directory listing.
MAX_PRESERVED_COPIES = 10


def preserve_unreadable(path: Path | str, *, keep_original: bool = False) -> str | None:
    """Move an unreadable state file aside so the rebuild that follows cannot destroy it.

    `keep_original=True` COPIES instead of moving, leaving the original path in place. Added
    2026-09-05 for `agent_status.update_agent_status`, and the reason is specific rather than a
    preference: that caller holds an `fcntl` lock on the file's own open handle, and a `replace`
    moves the inode the lock is on -- so the rebuild that followed would land at a path nothing
    was holding, and every other daemon writes this same file. Whether the original survives is a
    per-carrier property (a corrupt seen-set should go, a locked register must stay), and it
    belongs as a flag here rather than as a sixth hand-rolled loop out there.

    Returns the name it went to, or `None` if the bytes could not be kept. BEST-EFFORT ON PURPOSE:
    every caller of this is a daemon that must still start, and a carrier that refuses to run
    because it could not archive a corrupt file has turned a lost suppression into an outage --
    which is the failure the whole sweep is about, one level up.

    NEVER OVERWRITES AN EARLIER PRESERVED COPY. The FIRST loss is the one that still holds the
    real record; a second corruption an hour later would otherwise write over the only evidence of
    the first.

    CENTRALISED 2026-09-04, AND THE COUNT IS THE REASON. Five modules had hand-written this same
    loop -- `ntfy_utils._preserve_unreadable_sent_ids`, `dispatcher._preserve_unreadable_seen`,
    `staging_watcher._preserve_unreadable_seen`, `seat_continuation._preserve_unreadable_store`,
    `weekly_rhythm._preserve_unreadable_baton` -- each written beside a different loader repair,
    each correct, and every one of them a place a future fix has to be remembered separately. A
    sixth copy for `ntfy_responder` was the point at which the copies cost more than the seam, so
    the loop lives here, beside the classification it always follows, and the five keep their own
    names as thin wrappers because their docstrings carry per-carrier judgement this cannot.

    A COPY ALREADY HOLDING THESE EXACT BYTES IS THE ANSWER, NOT A REASON TO SPEND A SLOT. A
    `keep_original` caller on a cadence (`launch_liveness.check`, every deadman cycle) re-preserves
    the same standing corruption each time; counting those as new losses filled all ten slots in
    ~50 minutes, after which a DIFFERENT later corruption had nowhere to go and was lost.
    """
    source = Path(path)
    try:
        held = source.read_bytes()
    except OSError:
        held = None
    for suffix in ("", *(f".{n}" for n in range(1, MAX_PRESERVED_COPIES))):
        target = source.with_name(f"{source.name}.unreadable{suffix}")
        if target.exists():
            try:
                same = held is not None and target.read_bytes() == held
            except OSError:
                same = False
            if same:
                if not keep_original:
                    try:
                        source.unlink()
                    except OSError:
                        return None
                return target.name
            continue
        try:
            if keep_original:
                target.write_bytes(source.read_bytes())
            else:
                source.replace(target)
        except OSError:
            return None
        return target.name
    return None
